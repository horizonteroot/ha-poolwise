"""Life cycle of the probes: history, health, validation and checks.

For each probe PoolWise keeps:

* its history: the probes fitted and retired, every calibration with the
  readings before each point, and every check against a reference (a test
  kit, a standard solution, a photo of the kit);
* its health from the last calibration (good, fair or worn), which lowers
  the confidence and shortens the interval to the next calibration;
* the validation of a new probe: nothing is dosed from it until it is
  calibrated and has agreed with a reference a few times;
* when it should be checked against a reference again, and why: only when
  there is a reason, never as a fixed routine.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Any

from .model.calibration import (
    CHECK_START_DAYS,
    HEALTH_UNKNOWN,
    HEALTH_WORN,
    INTERVAL_TYPE,
    days_between,
    next_check_interval,
    recalibration_interval,
)
from .model.probes import CALIBRATION_CLEAR, ProbeHealth

HISTORY_KEPT = 50

CHECK_KIT = "kit"
CHECK_STANDARD = "standard"
CHECK_PHOTO = "photo"
CHECK_SOURCES = [CHECK_KIT, CHECK_STANDARD, CHECK_PHOTO]

# Why a check against a reference is wanted.
CHECK_VALIDATION = "validation"  # a new probe, before it is trusted
CHECK_CALIBRATED = "calibrated"  # a calibration, to confirm it
CHECK_ANOMALY = "anomaly"  # something does not add up
CHECK_BIG_CORRECTION = "big_correction"  # before a large dose
CHECK_INTERVAL = "interval"  # long without a reference
CHECK_UNRELIABLE = "unreliable"  # the probe is not trusted and nothing replaces it
CHECK_REASONS = [
    CHECK_VALIDATION,
    CHECK_CALIBRATED,
    CHECK_ANOMALY,
    CHECK_BIG_CORRECTION,
    CHECK_INTERVAL,
    CHECK_UNRELIABLE,
]

BIG_CORRECTION_REFERENCE = timedelta(hours=24)
SNOOZE = timedelta(hours=12)  # a check marked as done without a reading


@dataclass(frozen=True)
class LifecycleSettings:
    """Parameters of the life cycle of the probes."""

    validation_checks: int = 2
    validation_days: float = 3.0
    check_start_days: float = CHECK_START_DAYS
    check_max_days: float | None = None  # None: by the type of probe


def _iso(value: datetime | None) -> str | None:
    return value.isoformat() if value else None


def _when(value: Any) -> datetime | None:
    return datetime.fromisoformat(value) if value else None


class ProbeLifecycle:
    """History, validation and checks of one probe."""

    def __init__(self, probe: str) -> None:
        """Initialise."""
        self.probe = probe
        self.installs: list[dict[str, Any]] = []
        self.retired: list[dict[str, Any]] = []
        self.calibrations: list[dict[str, Any]] = []
        self.checks: list[dict[str, Any]] = []
        self.validation: dict[str, Any] | None = None
        self.check_interval = CHECK_START_DAYS
        self.interval_reason = INTERVAL_TYPE
        self.anomaly_since: datetime | None = None
        self.calibrated_pending: datetime | None = None  # a check to confirm it
        self.snoozed: dict[str, str] = {}  # reason -> until
        # Since when the checks of this probe are followed (the update that
        # brought them, or the installation of the probe).
        self.tracked_since: datetime | None = None

    # --- persistence -------------------------------------------------------
    def as_dict(self) -> dict[str, Any]:
        """Serialise."""
        return {
            "installs": list(self.installs),
            "retired": list(self.retired),
            "calibrations": list(self.calibrations),
            "checks": list(self.checks),
            "validation": self.validation,
            "check_interval": self.check_interval,
            "interval_reason": self.interval_reason,
            "anomaly_since": _iso(self.anomaly_since),
            "calibrated_pending": _iso(self.calibrated_pending),
            "snoozed": dict(self.snoozed),
            "tracked_since": _iso(self.tracked_since),
        }

    def load(self, data: dict[str, Any] | None) -> None:
        """Restore."""
        if not data:
            return
        self.installs = list(data.get("installs", []))
        self.retired = list(data.get("retired", []))
        self.calibrations = list(data.get("calibrations", []))
        self.checks = list(data.get("checks", []))
        self.validation = data.get("validation") or None
        self.check_interval = float(data.get("check_interval") or CHECK_START_DAYS)
        self.interval_reason = str(data.get("interval_reason") or INTERVAL_TYPE)
        self.anomaly_since = _when(data.get("anomaly_since"))
        self.calibrated_pending = _when(data.get("calibrated_pending"))
        self.snoozed = dict(data.get("snoozed") or {})
        self.tracked_since = _when(data.get("tracked_since"))

    @staticmethod
    def _keep(items: list[dict[str, Any]]) -> None:
        del items[:-HISTORY_KEPT]

    # --- events ------------------------------------------------------------
    def new_probe(
        self,
        now: datetime,
        today: date,
        probe_type: str,
        model: str | None,
        previous: ProbeHealth,
        settings: LifecycleSettings,
    ) -> None:
        """A new probe was fitted: the old one is retired, the new one validated."""
        if previous.installed_on is not None or self.installs:
            last = previous.last_calibration
            self.retired.append(
                {
                    "on": today.isoformat(),
                    "installed_on": (
                        previous.installed_on.isoformat()
                        if previous.installed_on
                        else None
                    ),
                    "probe_type": previous.settings.probe_type,
                    "age_days": previous.age_days(today),
                    "health": previous.wear,
                    "last_calibration": last["at"] if last else None,
                }
            )
            self._keep(self.retired)
        self.installs.append(
            {"on": today.isoformat(), "probe_type": probe_type, "model": model}
        )
        self._keep(self.installs)
        self.validation = {"since": now.isoformat(), "checks": []}
        self.tracked_since = now
        self.check_interval = settings.check_start_days
        self.anomaly_since = None
        self.calibrated_pending = None
        self.snoozed = {}

    def calibrated(
        self,
        now: datetime,
        kind: str,
        source: str,
        details: dict[str, Any] | None = None,
    ) -> None:
        """A calibration was done (or cleared)."""
        entry: dict[str, Any] = {"at": now.isoformat(), "kind": kind, "source": source}
        if details:
            entry.update(details)
        self.calibrations.append(entry)
        self._keep(self.calibrations)
        if kind == CALIBRATION_CLEAR:
            return
        self.anomaly_since = None
        self.snoozed.pop(CHECK_CALIBRATED, None)
        if self.validation is not None:
            self.validation["calibrated_at"] = now.isoformat()
            self.validation["checks"] = []
        elif source != "assistant":
            # The assistant reads the probe after each point; a calibration
            # done elsewhere is confirmed with a check.
            self.calibrated_pending = now

    def checked(
        self,
        now: datetime,
        source: str,
        agreed: bool,
        deviation: float | None,
        value: float | None,
        reading: float | None,
        settings: LifecycleSettings,
        longest: float,
    ) -> str | None:
        """A check against a reference.

        Returns "validated" or "validation_failed" when it decided the
        validation of a new probe.
        """
        self.checks.append(
            {
                "at": now.isoformat(),
                "source": source,
                "value": value,
                "reading": None if reading is None else round(reading, 3),
                "deviation": None if deviation is None else round(deviation, 3),
                "agreed": agreed,
            }
        )
        self._keep(self.checks)
        self.check_interval = next_check_interval(
            self.check_interval, agreed, settings.check_start_days, longest
        )
        self.snoozed = {}
        if agreed:
            self.anomaly_since = None
            self.calibrated_pending = None
        validation = self.validation
        if validation is None:
            return None
        if not agreed:
            validation["checks"] = []
            return "validation_failed"
        if not validation.get("calibrated_at"):
            return None  # checks before the calibration do not count
        validation["checks"].append(now.isoformat())
        since = datetime.fromisoformat(validation["since"])
        if (
            len(validation["checks"]) >= settings.validation_checks
            and days_between(since, now) >= settings.validation_days - 0.01
        ):
            self.validation = None
            return "validated"
        return None

    def anomaly(self, now: datetime, present: bool) -> None:
        """Something about the readings does not add up (or no longer)."""
        if present:
            self.anomaly_since = self.anomaly_since or now
        else:
            self.anomaly_since = None

    def snooze(self, reason: str, now: datetime) -> None:
        """A check was marked as done without a reading: ask again later."""
        self.snoozed[reason] = (now + SNOOZE).isoformat()

    # --- derived -----------------------------------------------------------
    @property
    def validating(self) -> bool:
        """Whether the probe is new and not yet trusted."""
        return self.validation is not None

    @property
    def last_check(self) -> dict[str, Any] | None:
        """Last check against a reference."""
        return self.checks[-1] if self.checks else None

    def last_check_at(self) -> datetime | None:
        """When the probe was last checked against a reference."""
        last = self.last_check
        return _when(last["at"]) if last else None

    def last_calibration_details(self) -> dict[str, Any] | None:
        """Last calibration with its readings (a clear is skipped)."""
        for entry in reversed(self.calibrations):
            if entry["kind"] != CALIBRATION_CLEAR:
                return entry
        return None

    def checks_since(self, since: datetime) -> list[tuple[float, float]]:
        """Checks after a moment, as (days after it, deviation)."""
        found: list[tuple[float, float]] = []
        for entry in self.checks:
            at = datetime.fromisoformat(entry["at"])
            if at <= since or entry.get("deviation") is None:
                continue
            found.append((days_between(since, at), float(entry["deviation"])))
        return found

    def recalibration(
        self, health: ProbeHealth, base_days: float, tolerance: float
    ) -> tuple[float, str]:
        """Days between calibrations for this probe, and why."""
        last = health.last_calibration
        since: datetime | None = None
        if last is not None and last["kind"] != CALIBRATION_CLEAR:
            since = datetime.fromisoformat(last["at"])
        checks = self.checks_since(since) if since is not None else []
        return recalibration_interval(
            base_days, health.wear or HEALTH_UNKNOWN, checks, tolerance
        )

    def next_check(self, now: datetime) -> datetime | None:
        """When the next routine check is due (None: never checked)."""
        last = self.last_check_at()
        if last is None:
            return None
        return last + timedelta(days=self.check_interval)

    def _snoozed(self, reason: str, now: datetime) -> bool:
        until = _when(self.snoozed.get(reason))
        return until is not None and now < until

    def check_reason(
        self,
        now: datetime,
        health: ProbeHealth,
        big_correction: bool,
        unreliable: str | None,
        has_reference: bool,
    ) -> str | None:
        """Why the probe should be checked against a reference now; None: no need.

        ``has_reference`` says whether a reference newer than a day stands in
        for the probe (a kit reading, a standard check).
        """
        reasons: list[str] = []
        if self.validation is not None and self.validation.get("calibrated_at"):
            reasons.append(CHECK_VALIDATION)
        if self.calibrated_pending is not None:
            reasons.append(CHECK_CALIBRATED)
        last = self.last_check_at()
        if self.anomaly_since is not None and (
            last is None or last < self.anomaly_since
        ):
            reasons.append(CHECK_ANOMALY)
        if big_correction and not has_reference:
            reasons.append(CHECK_BIG_CORRECTION)
        if unreliable is not None and not has_reference and self.validation is None:
            reasons.append(CHECK_UNRELIABLE)
        due = self.next_check(now)
        if due is not None and now >= due:
            reasons.append(CHECK_INTERVAL)
        elif due is None and self.validation is None:
            # Never checked: the first one after the usual start interval,
            # counted from when the probe is followed.
            begin = self.tracked_since or now
            if health.installed_on is not None:
                installed = datetime.combine(
                    health.installed_on, datetime.min.time(), tzinfo=now.tzinfo
                )
                begin = max(begin, installed)
            if now - begin >= timedelta(days=self.check_interval):
                reasons.append(CHECK_INTERVAL)
        for reason in reasons:
            if not self._snoozed(reason, now):
                return reason
        return None

    def history_attributes(self) -> dict[str, Any]:
        """The most recent history, for the attributes of the health sensor."""
        install = self.installs[-1] if self.installs else None
        return {
            "installed": install,
            "last_calibrations": self.calibrations[-3:],
            "last_checks": self.checks[-5:],
            "retired": self.retired[-3:],
            "validation": self.validation,
            "check_interval_days": round(self.check_interval, 1),
        }

    def worn(self, health: ProbeHealth) -> bool:
        """Whether the last calibration found the probe worn."""
        return health.wear == HEALTH_WORN
