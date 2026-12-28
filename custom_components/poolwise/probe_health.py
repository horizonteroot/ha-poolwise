"""Probe health on Home Assistant: calibrations, references and warnings."""

from __future__ import annotations

import asyncio
from datetime import date, datetime, timedelta
from functools import partial
import logging
from typing import TYPE_CHECKING, Any

from homeassistant.core import Event, EventStateChangedData, HomeAssistant, callback
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.event import async_track_state_change_event
from homeassistant.util import dt as dt_util

from .const import (
    CALIBRATION_ACCEPT_KEYS,
    CALIBRATION_BUTTON_KEYS,
    CONF_CHECK_MAX_DAYS,
    CONF_CHECK_START_DAYS,
    CONF_FLAT_HOURS,
    CONF_KIT_CHLORINE_UNCERTAINTY,
    CONF_KIT_PH_UNCERTAINTY,
    CONF_ORP_KIT_TOLERANCE,
    CONF_PROBE_WARNING_DAYS,
    CONF_SECONDARY_CHLORINE_SENSOR,
    CONF_SECONDARY_HOURS,
    CONF_VALIDATION_CHECKS,
    CONF_VALIDATION_DAYS,
    DOMAIN,
    PROBE_INSTALLED_KEYS,
    PROBE_LIFE_KEYS,
    PROBE_PRODUCT,
    PROBE_RECALIBRATION_KEYS,
    PROBE_SENSOR_KEYS,
    PROBE_TYPE_KEYS,
    PROBES,
    PRODUCT_ACID,
    PRODUCT_PROBE,
    REFERENCE_TOLERANCE_KEYS,
    SECONDARY_SENSOR_KEYS,
    SECONDARY_THRESHOLD_KEYS,
)
from .inputs import INVALID_STATES, read_float
from .lifecycle import (
    BIG_CORRECTION_REFERENCE,
    CHECK_KIT,
    CHECK_STANDARD,
    LifecycleSettings,
    ProbeLifecycle,
)
from .messages import number, text
from .model.alerts import Alerts
from .model.calibration import (
    HEALTH_UNKNOWN,
    HEALTHS,
    POINT_FAILED,
    Assessment,
    PointReading,
    assess,
    check_max_days,
    combined_tolerance,
    near,
)
from .model.probes import (
    CALIBRATION_CLEAR,
    CALIBRATION_HIGH,
    CALIBRATION_LOW,
    CALIBRATION_MID,
    CALIBRATION_SINGLE,
    CONFIDENCE_HIGH,
    CONFIDENCE_LOW,
    ORP_DEFAULTS,
    PH_DEFAULTS,
    PROBE_ORP,
    PROBE_PH,
    RESULT_FAIL,
    RESULT_WARN,
    TEST_MODEL,
    TEST_SECONDARY,
    TEST_SIGNAL,
    UNRELIABLE_CALIBRATING,
    UNRELIABLE_VALIDATING,
    WEAR_CALIBRATION,
    WEAR_MANUAL,
    WEAR_REASSESSED,
    ProbeHealth,
    ProbeSettings,
    calibration_kind,
)

if TYPE_CHECKING:
    from .coordinator import PoolWiseCoordinator

_LOGGER = logging.getLogger(__name__)

REFERENCE_FREE_CHLORINE = "free_chlorine"
REFERENCE_MAX_AGE = timedelta(minutes=30)  # of the probe reading compared
KIT_MAX_AGE = timedelta(hours=24)  # a manual reading stands in for a probe
# A manual reading entered without flow waits this long for a valid reading.
COMPARE_WINDOW = timedelta(hours=3)
# A reading logged from a photo that was not good counts for less when a
# probe is judged: the doubt of the kit is this many times larger.
DOUBTFUL_DOUBT = 2.0
COMPARISON_PENDING = "pending"
COMPARISON_DONE = "compared"
COMPARISON_DOSED = "skipped_dose"
COMPARISON_NO_READING = "skipped_no_reading"
COMPARISON_NO_PH = "skipped_no_ph"
BUTTON_PRESS_MAX_AGE = timedelta(minutes=5)
VERIFY_INTERVAL = 5.0  # s between readings of the guided check
VERIFY_STABLE_SAMPLES = 12  # readings that must agree (one minute)
VERIFY_TIMEOUT = 300.0  # s
VERIFY_HOLD = timedelta(minutes=10)  # dosing stays paused after the check
VERIFY_TOLERANCE = {PROBE_PH: 0.02, "orp": 3.0}
NO_DELAY = timedelta(0)
# Kind of the calibration of one pH point, by its standard.
POINT_KINDS = {7.0: CALIBRATION_MID, 4.0: CALIBRATION_LOW, 10.0: CALIBRATION_HIGH}


def point_kind(probe: str, standard: float) -> str:
    """Kind of the calibration that sets one point."""
    if probe != PROBE_PH:
        return CALIBRATION_SINGLE
    return POINT_KINDS.get(float(standard), CALIBRATION_SINGLE)


def probe_settings(options: dict[str, Any], probe: str) -> ProbeSettings:
    """Health parameters of a probe from the options."""
    base = PH_DEFAULTS if probe == PROBE_PH else ORP_DEFAULTS
    life = options.get(PROBE_LIFE_KEYS[probe])
    recalibration = options.get(PROBE_RECALIBRATION_KEYS[probe])
    return ProbeSettings(
        probe=probe,
        probe_type=options[PROBE_TYPE_KEYS[probe]],
        life_months=float(life) if life else None,
        recalibration_months=float(recalibration) if recalibration else None,
        reference_tolerance=float(options[REFERENCE_TOLERANCE_KEYS[probe]]),
        secondary_threshold=float(options[SECONDARY_THRESHOLD_KEYS[probe]]),
        secondary_hours=float(options[CONF_SECONDARY_HOURS]),
        flat_hours=float(options[CONF_FLAT_HOURS]),
        resolution=base.resolution,
        noise=base.noise,
        trend_threshold=base.trend_threshold,
        trend_hours=base.trend_hours,
        trend_direction=base.trend_direction,
        settle_tolerance=base.settle_tolerance,
        warning_days=float(options[CONF_PROBE_WARNING_DAYS]),
    )


def lifecycle_settings(options: dict[str, Any]) -> LifecycleSettings:
    """Parameters of the life cycle of the probes from the options."""
    longest = options.get(CONF_CHECK_MAX_DAYS)
    return LifecycleSettings(
        validation_checks=int(options[CONF_VALIDATION_CHECKS]),
        validation_days=float(options[CONF_VALIDATION_DAYS]),
        check_start_days=float(options[CONF_CHECK_START_DAYS]),
        check_max_days=float(longest) if longest else None,
    )


class ProbeManager:
    """Health of the probes of one config entry."""

    def __init__(self, hass: HomeAssistant, coordinator: PoolWiseCoordinator) -> None:
        """Initialise."""
        self._hass = hass
        self._coordinator = coordinator
        self._options = coordinator.options
        self.health: dict[str, ProbeHealth] = {
            probe: ProbeHealth(probe_settings(self._options, probe)) for probe in PROBES
        }
        self.alerts = Alerts()
        self.lifecycle: dict[str, ProbeLifecycle] = {
            probe: ProbeLifecycle(probe) for probe in PROBES
        }
        self.lifecycle_settings = lifecycle_settings(self._options)
        self.interval_reasons: dict[str, str] = {}
        self.references: dict[str, dict[str, Any]] = {}
        self._installed_seen: dict[str, str | None] = {}
        self._button_seen: dict[str, str] = {}
        self._verifying_until: dict[str, datetime] = {}
        self._assessed_at: dict[str, str | None] = {}

    # --- persistence -------------------------------------------------------
    def as_dict(self) -> dict[str, Any]:
        """Serialise."""
        return {
            "probes": {probe: self.health[probe].as_dict() for probe in PROBES},
            "alerts": self.alerts.as_dict(),
            "references": dict(self.references),
            "installed_seen": dict(self._installed_seen),
            "button_seen": dict(self._button_seen),
            "lifecycle": {probe: self.lifecycle[probe].as_dict() for probe in PROBES},
        }

    def load(self, data: dict[str, Any] | None) -> None:
        """Restore; a new installation date in the options replaces the saved one."""
        data = data or {}
        self.alerts.load(data.get("alerts"))
        self.references = dict(data.get("references", {}))
        self._installed_seen = dict(data.get("installed_seen", {}))
        self._button_seen = dict(data.get("button_seen", {}))
        for probe in PROBES:
            self.lifecycle[probe].load(data.get("lifecycle", {}).get(probe))
            health = self.health[probe]
            health.load(data.get("probes", {}).get(probe))
            configured = self._options.get(PROBE_INSTALLED_KEYS[probe])
            if configured and configured != self._installed_seen.get(probe):
                try:
                    health.installed_on = date.fromisoformat(str(configured))
                except ValueError:
                    _LOGGER.warning("Invalid installation date: %s", configured)
            self._installed_seen[probe] = configured

    # --- calibration buttons -----------------------------------------------
    @callback
    def async_start(self) -> None:
        """Watch the calibration buttons of the controller."""
        entry = self._coordinator.config_entry
        for probe in PROBES:
            buttons = self._options.get(CALIBRATION_BUTTON_KEYS[probe]) or []
            if not buttons:
                continue
            for entity_id in buttons:
                state = self._hass.states.get(entity_id)
                if state is not None and state.state not in INVALID_STATES:
                    self._button_seen.setdefault(entity_id, state.state)
            entry.async_on_unload(
                async_track_state_change_event(
                    self._hass, list(buttons), partial(self._button_event, probe)
                )
            )

    @callback
    def _button_event(self, probe: str, event: Event[EventStateChangedData]) -> None:
        """A calibration button changed: its state is the time it was pressed."""
        new = event.data["new_state"]
        entity_id = event.data["entity_id"]
        if new is None or new.state in INVALID_STATES:
            return
        seen = self._button_seen.get(entity_id)
        self._button_seen[entity_id] = new.state
        if new.state == seen:
            return  # back from unavailable with the same press
        pressed = dt_util.parse_datetime(new.state)
        now = dt_util.utcnow()
        if pressed is not None and now - pressed > BUTTON_PRESS_MAX_AGE:
            return  # an old press, learned late
        kind = calibration_kind(probe, entity_id)
        if kind is None:
            return
        calibration = self._coordinator.calibration
        if calibration.expects(entity_id):
            return  # pressed by the calibration assistant, which logs it
        if calibration.manual_press(probe, kind):
            return  # a point of the assistant set by hand: it takes it in
        self.log_calibration(probe, kind, "button")
        self._coordinator.async_evaluate()

    # --- actions -----------------------------------------------------------
    @callback
    def log_calibration(
        self,
        probe: str,
        kind: str,
        source: str,
        details: dict[str, Any] | None = None,
        history: bool = True,
        points: list[float] | None = None,
    ) -> None:
        """A calibration was done.

        ``details`` carries what the calibration assistant measured: the
        readings of each point and the health they show. ``points`` are the
        standards that were set.
        """
        now = dt_util.utcnow()
        self.health[probe].log_calibration(now, kind, source, points)
        if history:
            self.lifecycle[probe].calibrated(now, kind, source, details)
        if details and details.get("health") not in (None, HEALTH_UNKNOWN):
            self.set_wear(probe, details["health"], WEAR_CALIBRATION)
        for key in ("calibration_due", "confidence_low"):
            self.alerts.update(f"{probe}_{key}", False, now, NO_DELAY)
        # Out of the water meanwhile, and it reads anew from now on.
        self._coordinator.flow_offset.on_calibrated(probe, now)
        if probe == PROBE_ORP:
            # Another probe as far as its curve goes: the next test of the
            # free chlorine places it again and is its new reference.
            self._coordinator.care.curve.recalibrated()
        if kind != CALIBRATION_CLEAR:
            self._coordinator.dosing.resume(PROBE_PRODUCT[probe])

    def set_wear(
        self, probe: str, wear: str | None, source: str, reason: str | None = None
    ) -> None:
        """Set the health of a probe and keep the change in its history."""
        health = self.health[probe]
        previous = health.wear
        health.set_wear(wear, source)
        self.lifecycle[probe].health_changed(
            dt_util.utcnow(), wear, source, reason, previous
        )

    def accept_tolerance(self, probe: str) -> float:
        """How near its standard a reading must be once a point is set."""
        return float(self._options[CALIBRATION_ACCEPT_KEYS[probe]])

    def measured_points(
        self, probe: str, entry: dict[str, Any]
    ) -> tuple[list[PointReading], bool, bool]:
        """The points of a calibration by the assistant as they can be
        judged now: the readings, whether it was the first calibration of
        the probe and whether its readings describe this probe.

        A calibration kept by an older version says nothing of how each
        point went: a point whose reading afterwards is away from its
        standard did not take, unless the same point was set by hand later
        (then it is set, and its readings say nothing of the probe).
        """
        lifecycle = self.lifecycle[probe]
        at = datetime.fromisoformat(entry["at"])
        tolerance = self.accept_tolerance(probe)
        later = {
            calibration["kind"]
            for calibration in self.health[probe].calibrations
            if calibration["source"] != "assistant"
            and datetime.fromisoformat(calibration["at"]) > at
        }
        points: list[PointReading] = []
        for data in entry.get("points") or []:
            point = PointReading.from_dict(data)
            if "status" not in data and not near(
                point.after, point.standard, tolerance
            ):
                if point_kind(probe, point.standard) in later:
                    point.manual = True
                else:
                    point.status = POINT_FAILED
            points.append(point)
        first = entry.get("new_probe")
        if first is None:
            first = lifecycle.first_calibration(entry)
        raw = not first or bool(entry.get("cleared"))
        return points, bool(first), raw

    def assess_entry(self, probe: str, entry: dict[str, Any]) -> Assessment:
        """Health a calibration by the assistant shows, as it is judged now."""
        points, first, raw = self.measured_points(probe, entry)
        return assess(
            probe,
            points,
            self._coordinator.calibration.thresholds(),
            new_probe=first,
            raw=raw,
        )

    @callback
    def reassess(
        self, probe: str, health: str | None = None, reason: str | None = None
    ) -> dict[str, Any]:
        """Work the health of a probe out again, or set it by hand.

        From the last calibration that kept its readings, counting only the
        points that can be relied on; the interval to the next calibration
        follows, with the checks against a reference made since. With
        ``health`` it is set as given, and the reason is kept in the history.
        """
        now = dt_util.utcnow()
        lifecycle = self.lifecycle[probe]
        current = self.health[probe]
        previous = current.wear
        result: dict[str, Any] = {
            "probe": probe,
            "previous": previous or HEALTH_UNKNOWN,
        }
        if health is not None:
            if health not in HEALTHS or health == HEALTH_UNKNOWN:
                raise ServiceValidationError(
                    translation_domain=DOMAIN, translation_key="reassess_health"
                )
            if not (reason or "").strip():
                raise ServiceValidationError(
                    translation_domain=DOMAIN, translation_key="reassess_reason"
                )
            self.set_wear(probe, health, WEAR_MANUAL, reason)
            result["source"] = WEAR_MANUAL
        else:
            entry = lifecycle.last_measured()
            found = HEALTH_UNKNOWN
            if entry is not None:
                assessment = self.assess_entry(probe, entry)
                points, first, _ = self.measured_points(probe, entry)
                entry.update(
                    {
                        "points": [point.as_dict() for point in points],
                        "new_probe": first,
                        **assessment.as_dict(),
                        "reassessed_at": now.isoformat(),
                    }
                )
                found = assessment.health
                result["calibration"] = entry["at"]
                result.update(assessment.as_dict())
            self.set_wear(
                probe, None if found == HEALTH_UNKNOWN else found, WEAR_REASSESSED
            )
            result["source"] = WEAR_REASSESSED
        today = dt_util.now().date()
        self._update_lifecycle(probe, current, now, today)
        result["health"] = current.wear or HEALTH_UNKNOWN
        result["interval_days"] = round(
            current.interval_days or current.settings.recalibration_days
        )
        result["interval_reason"] = self.interval_reasons.get(probe)
        _LOGGER.info(
            "Health of the %s probe: %s -> %s (%s)",
            probe,
            result["previous"],
            result["health"],
            result["source"],
        )
        return result

    @callback
    def set_info(self, probe: str, info: dict[str, Any]) -> dict[str, Any]:
        """Model, lot, date of manufacture and notes of the probe fitted."""
        health = self.health[probe]
        return dict(
            self.lifecycle[probe].set_info(
                info, health.installed_on, health.settings.probe_type
            )
        )

    @callback
    def acknowledge_worn(self, probe: str) -> None:
        """The user has seen that the probe is worn and keeps it for now."""
        if self.health[probe].wear == "worn":
            self.lifecycle[probe].acknowledge_worn(dt_util.utcnow())

    @callback
    def new_probe(
        self, probe: str, probe_type: str | None = None, model: str | None = None
    ) -> None:
        """A new probe was fitted: the old one goes to the history.

        The new one is validated before anything is dosed from it.
        """
        now = dt_util.utcnow()
        today = dt_util.now().date()
        health = self.health[probe]
        self.lifecycle[probe].new_probe(
            now,
            today,
            probe_type or health.settings.probe_type,
            model,
            health,
            self.lifecycle_settings,
        )
        health.new_probe(today)
        for key in ("calibration_due", "life_end", "confidence_low"):
            self.alerts.update(f"{probe}_{key}", False, now, NO_DELAY)
        self._coordinator.flow_offset.on_calibrated(probe, now)
        if probe == PROBE_ORP:
            self._coordinator.care.curve.recalibrated()
        self._coordinator.dosing.resume(PROBE_PRODUCT[probe])

    @callback
    def log_references(
        self,
        readings: dict[str, float],
        source: str = CHECK_KIT,
        doubtful: bool | list[str] = False,
    ) -> dict[str, Any]:
        """Manual readings from a kit or a photometer, with or without flow.

        ``source`` says where they come from: the kit read by eye, or a
        photo of it; ``doubtful`` that the photo was not a good one and the
        user logged it all the same, for every reading (True) or for the
        ones named. They are kept with their time at once.
        Those that check a probe are
        compared with its reading now when it is a valid one; else with the
        next valid one, see ``_compare_pending``. Returns what became of
        each check, and what the user should know when one checks nothing.
        """
        now = dt_util.utcnow()
        for kind, value in readings.items():
            entry: dict[str, Any] = {
                "value": value,
                "at": now.isoformat(),
                "source": source,
            }
            if doubtful is True or (doubtful and kind in doubtful):
                entry["doubtful"] = True
            if self._probe_checked(kind) is not None:
                entry["comparison"] = COMPARISON_PENDING
            self.references[kind] = entry
            if kind == REFERENCE_FREE_CHLORINE:
                self._coordinator.care.on_chlorine_test(
                    float(value), now, bool(entry.get("doubtful"))
                )
            if kind == PROBE_PH and not entry.get("doubtful"):
                # Before it is compared: the comparison is with the reading
                # corrected by the offset this test may move.
                self._coordinator.flow_offset.kit_sample(kind, float(value), now)
        # Once all of them are kept: the pH of the kit judges the ORP too.
        for kind in readings:
            probe = self._probe_checked(kind)
            if probe is None:
                continue
            # The corrected reading: with flow, or at rest once settled.
            last = self._coordinator.dosing.known(PROBE_PRODUCT[probe])
            if last is not None and now - last[1] <= REFERENCE_MAX_AGE:
                self._compare(kind, now, last[0])
        comparisons: dict[str, str] = {}
        notes: list[str] = []
        for kind in readings:
            probe = self._probe_checked(kind)
            if probe is None:
                continue
            status = self.references[kind].get("comparison")
            comparisons[kind] = status
            no_ph = kind == REFERENCE_FREE_CHLORINE and (
                status == COMPARISON_NO_PH
                or (status == COMPARISON_PENDING and self._reliable_ph(now) is None)
            )
            if no_ph:
                notes.append(text(self._hass, "test_note_no_ph"))
            elif status == COMPARISON_PENDING:
                notes.append(
                    text(
                        self._hass,
                        "test_note_pending",
                        probe=text(self._hass, f"probe_{probe}"),
                    )
                )
        return {"comparisons": comparisons, "notes": notes}

    def _unused(self, kind: str, why: str) -> None:
        """Tell the user, once, that a test checked nothing, and why."""
        probe = self._probe_checked(kind)
        if probe is None:
            return
        entry = self.references[kind]
        self._hass.async_create_task(
            self._coordinator.notifier.async_send(
                f"test_unused_{kind}",
                text(
                    self._hass,
                    "test_unused_title",
                    probe=text(self._hass, f"probe_{probe}"),
                ),
                text(
                    self._hass,
                    f"test_unused_{why}",
                    probe=text(self._hass, f"probe_{probe}"),
                    value=number(self._hass, float(entry["value"]), 1),
                ),
                # One key per kind; each test is a notice of its own.
                reason=f"{why}:{entry['at']}",
            )
        )

    def _probe_checked(self, kind: str) -> str | None:
        """The probe a manual reading is a check of, if it is fitted."""
        probe = PROBE_ORP if kind == REFERENCE_FREE_CHLORINE else kind
        if probe not in PROBE_PRODUCT or not self._options.get(
            PROBE_SENSOR_KEYS[probe]
        ):
            return None
        return probe

    def kit(
        self, kind: str, now: datetime, max_age: timedelta = KIT_MAX_AGE
    ) -> tuple[float, datetime] | None:
        """A manual reading that is still recent: its value and its time."""
        found = self.references.get(kind)
        if found is None:
            return None
        at = datetime.fromisoformat(found["at"])
        if now - at > max_age:
            return None
        return float(found["value"]), at

    def _reliable_ph(self, now: datetime) -> float | None:
        """A pH to judge the ORP with: of the kit, else of a trusted probe."""
        kit = self.kit(PROBE_PH, now)
        if kit is not None:
            return kit[0]
        if self.unreliable(PROBE_PH) is not None:
            return None
        last = self._coordinator.dosing.known(PRODUCT_ACID)
        if last is not None and now - last[1] <= REFERENCE_MAX_AGE:
            return last[0]
        return None

    def _compare(self, kind: str, now: datetime, reading: float) -> None:
        """Compare a manual reading with what its probe reads with flow."""
        entry = self.references[kind]
        value = float(entry["value"])
        source = entry.get("source") or CHECK_KIT
        doubtful = bool(entry.get("doubtful"))
        wider = DOUBTFUL_DOUBT if doubtful else 1.0
        entry["compared_at"] = now.isoformat()
        entry["reading"] = reading
        if kind != REFERENCE_FREE_CHLORINE:
            health = self.health[kind]
            tolerance = combined_tolerance(
                health.settings.reference_tolerance,
                float(self._options[CONF_KIT_PH_UNCERTAINTY]) * wider,
            )
            status = health.add_reference(now, value, reading, tolerance)
            entry["comparison"] = COMPARISON_DONE
            self._coordinator.flow_offset.on_kit(
                kind, status != RESULT_FAIL, value, reading
            )
            self.record_check(
                kind, source, status != RESULT_FAIL, reading - value, value, reading
            )
            return
        ph = self._reliable_ph(now)
        if ph is None:
            entry["comparison"] = COMPARISON_NO_PH
            self._unused(kind, "no_ph")
            return
        care = self._coordinator.care
        curve = care.curve
        age = care.anchor_age
        error = curve.error(reading, ph, value, now, age)
        judged = self._kit_error(curve, reading, ph, value, wider)
        if error is None or judged is None:
            # Little chlorine and a low ORP: as expected, and no more is known.
            entry["comparison"] = COMPARISON_DONE
            entry["error"] = None
            return
        tolerance = float(self._options[CONF_ORP_KIT_TOLERANCE])
        status = self.health[PROBE_ORP].add_kit_check(now, error, tolerance, judged)
        entry["comparison"] = COMPARISON_DONE
        entry["error"] = round(error, 1)
        entry["expected"] = round(reading - error, 1)
        self.record_check(
            PROBE_ORP, source, status != RESULT_FAIL, error, value, reading
        )
        trusted = not doubtful and self.unreliable(PROBE_ORP) is None
        if status != RESULT_FAIL and trusted:
            # A test taken while a trusted probe reads places its curve,
            # from the first one. It was compared with the curve as it was
            # before, so a probe that jumps is still told.
            at = datetime.fromisoformat(entry["at"])
            day = dt_util.as_local(at).date().isoformat()
            entry["anchored"] = curve.add(reading, ph, value, at, day)
            self._curve_drift(now, tolerance)

    def _curve_drift(self, now: datetime, tolerance: float) -> None:
        """Tell, once, that the curve has left its reference behind.

        Each test agrees with the curve of the test before, so a probe that
        drifts slowly drags its curve along. The first zero after the last
        calibration is the reference: further from it than the tolerance of
        a test, the probe is to be checked in a standard solution. The
        interval between calibrations is not made shorter for it.
        """
        curve = self._coordinator.care.curve
        drift = curve.drift(now, self._coordinator.care.anchor_age)
        if drift is None or abs(drift) <= tolerance:
            return
        if curve.drift_told:
            return
        curve.drift_told = True
        assert curve.reference is not None
        self._notify(
            PROBE_ORP,
            "orp_curve_drift",
            drift=number(self._hass, abs(drift), 0),
            reference=number(self._hass, float(curve.reference["zero"]), 0),
            zero=number(self._hass, drift + float(curve.reference["zero"]), 0),
            tolerance=number(self._hass, tolerance, 0),
        )

    def _kit_error(
        self,
        curve: Any,
        reading: float,
        ph: float,
        free_chlorine: float,
        wider: float = 1.0,
    ) -> float | None:
        """How far the ORP reads from what a kit reading stands for.

        The kit itself is only good to half a ppm or so: the error is the
        smallest one within that doubt (none when the doubt spans it).
        """
        doubt = float(self._options[CONF_KIT_CHLORINE_UNCERTAINTY]) * wider
        now, age = dt_util.utcnow(), self._coordinator.care.anchor_age
        errors = [
            curve.error(reading, ph, value, now, age)
            for value in (
                max(free_chlorine - doubt, 0.0),
                free_chlorine,
                free_chlorine + doubt,
            )
        ]
        if errors[1] is None:
            return None
        known = [error for error in errors if error is not None]
        if min(known) <= 0 <= max(known):
            return 0.0
        return min(known, key=abs)

    @callback
    def record_check(
        self,
        probe: str,
        source: str,
        agreed: bool,
        deviation: float | None,
        value: float | None,
        reading: float | None,
    ) -> None:
        """A check against a reference: history, validation and checks."""
        now = dt_util.utcnow()
        settings = self.lifecycle_settings
        health = self.health[probe]
        longest = settings.check_max_days or check_max_days(health.settings.probe_type)
        outcome = self.lifecycle[probe].checked(
            now, source, agreed, deviation, value, reading, settings, longest
        )
        name = text(self._hass, f"probe_{probe}")
        if outcome == "validated":
            self._notify(probe, "probe_validated", probe=name)
        elif outcome == "validation_failed":
            self._notify(
                probe,
                "probe_validation_failed",
                probe=name,
                deviation=(
                    "?"
                    if deviation is None
                    else number(self._hass, deviation, 2 if probe == PROBE_PH else 0)
                ),
            )

    def _dosed_since(self, probe: str, at: datetime) -> bool:
        """Whether something that moves a reading was added after a time."""
        coordinator = self._coordinator
        products = [PROBE_PRODUCT[probe]]
        if probe == PROBE_ORP:
            products.append(PRODUCT_ACID)  # the pH moves the ORP too
        for product in products:
            state = coordinator.dosing.controller.states[product]
            if state.active is not None:
                return True
            if state.last_end is not None and state.last_end > at:
                return True
        return coordinator.care.added_by_hand_since(probe, at)

    def _compare_pending(self, now: datetime) -> None:
        """Compare the readings entered without flow with the next valid one.

        Only within a few hours and with nothing dosed in between: later, or
        after a dose, the water is no longer the one that was tested.
        """
        dosing = self._coordinator.dosing
        for kind, entry in self.references.items():
            if entry.get("comparison") != COMPARISON_PENDING:
                continue
            probe = self._probe_checked(kind)
            if probe is None:
                entry.pop("comparison")
                continue
            at = datetime.fromisoformat(entry["at"])
            if self._dosed_since(probe, at):
                entry["comparison"] = COMPARISON_DOSED
                self._unused(kind, "dose")
            elif now - at > COMPARE_WINDOW:
                entry["comparison"] = COMPARISON_NO_READING
                self._unused(kind, "no_reading")
            else:
                reading = dosing.values.get(PROBE_PRODUCT[probe])
                if reading is not None:
                    self._compare(kind, now, reading)

    # --- guided check ------------------------------------------------------
    def verifying(self, probe: str) -> bool:
        """Whether the probe is out of the water for a guided check."""
        if self._coordinator.calibration.active(probe):
            return True
        until = self._verifying_until.get(probe)
        return until is not None and dt_util.utcnow() < until

    async def async_verify(self, probe: str, standard: float) -> dict[str, Any]:
        """Wait for a stable reading in a standard solution and judge it."""
        entity_id = self._options.get(PROBE_SENSOR_KEYS[probe])
        tolerance = VERIFY_TOLERANCE[probe]
        self._verifying_until[probe] = (
            dt_util.utcnow() + timedelta(seconds=VERIFY_TIMEOUT) + VERIFY_HOLD
        )
        self._coordinator.async_evaluate()
        samples: list[float] = []
        waited = 0.0
        reading: float | None = None
        while waited < VERIFY_TIMEOUT:
            await asyncio.sleep(VERIFY_INTERVAL)
            waited += VERIFY_INTERVAL
            value = read_float(self._hass, entity_id)
            if value is None:
                samples.clear()
                continue
            samples.append(value)
            del samples[:-VERIFY_STABLE_SAMPLES]
            if (
                len(samples) == VERIFY_STABLE_SAMPLES
                and max(samples) - min(samples) <= tolerance
            ):
                reading = sum(samples) / len(samples)
                break
        now = dt_util.utcnow()
        # Give the probe time to go back into the pipe and settle.
        self._verifying_until[probe] = now + VERIFY_HOLD
        if reading is None:
            return {"stable": False, "standard": standard}
        status = self.health[probe].add_verification(now, standard, reading)
        self.record_check(
            probe,
            CHECK_STANDARD,
            status != RESULT_FAIL,
            reading - standard,
            standard,
            reading,
        )
        self._coordinator.async_evaluate()
        return {
            "stable": True,
            "standard": standard,
            "reading": reading,
            "error": reading - standard,
            "status": status,
        }

    # --- evaluation --------------------------------------------------------
    @callback
    def on_dose_ended(self, product: str, now: datetime) -> None:
        """A dose ended: time how long the reading takes to settle."""
        probe = PRODUCT_PROBE[product]
        self.health[probe].settle.start(now)
        self.health[probe].product_dosed()
        if product == PRODUCT_ACID:
            # Acid raises the ORP: its trend starts again too.
            self.health["orp"].product_dosed()

    @callback
    def evaluate(self, now: datetime, today: date) -> None:
        """Feed the tests with the valid readings and send the warnings."""
        dosing = self._coordinator.dosing
        self._compare_pending(now)
        for probe in PROBES:
            product = PROBE_PRODUCT[probe]
            health = self.health[probe]
            value = dosing.values.get(product)
            state = dosing.controller.states[product]
            if value is None:
                health.settle.cancel()
            else:
                health.feed(now, value)
                secondary = read_float(
                    self._hass, self._options.get(SECONDARY_SENSOR_KEYS[probe])
                )
                health.feed_secondary(now, value, secondary)
            assessment = state.last_assessment
            if assessment and assessment["at"] != self._assessed_at.get(probe):
                self._assessed_at[probe] = assessment["at"]
                if assessment.get("own"):
                    health.dose_assessed(now, assessment["result"])
            if self.lifecycle[probe].tracked_since is None:
                self.lifecycle[probe].tracked_since = now
            self._update_lifecycle(probe, health, now, today)
            self._warn(probe, health, now, today)

    def _update_lifecycle(
        self, probe: str, health: ProbeHealth, now: datetime, today: date
    ) -> None:
        """Anomalies to check, and the interval to the next calibration."""
        lifecycle = self.lifecycle[probe]
        results = health.results(now, today)
        lifecycle.anomaly(
            now,
            any(
                results[test].status in (RESULT_WARN, RESULT_FAIL)
                for test in (TEST_MODEL, TEST_SIGNAL, TEST_SECONDARY)
            ),
        )
        base = health.settings.recalibration_days
        days, reason = lifecycle.recalibration(
            health, base, health.settings.reference_tolerance
        )
        health.interval_days = None if days == base else days
        self.interval_reasons[probe] = reason

    def water_since(self, probe: str) -> datetime | None:
        """Since when a probe reads the water as it does now.

        The latest of the day it was fitted, the moment a new one was
        logged and its last calibration: what it read before was another
        probe, or this one in a standard.
        """
        health = self.health[probe]
        moments: list[datetime] = []
        if health.installed_on is not None:
            moments.append(
                dt_util.as_utc(dt_util.start_of_local_day(health.installed_on))
            )
        installs = self.lifecycle[probe].installs
        if installs and installs[-1].get("at"):
            moments.append(datetime.fromisoformat(installs[-1]["at"]))
        for calibrations in (health.calibrations, self.lifecycle[probe].calibrations):
            if calibrations:
                moments.append(datetime.fromisoformat(calibrations[-1]["at"]))
        return max(moments) if moments else None

    def has_reference(self, probe: str, now: datetime) -> bool:
        """Whether a reading of a reference newer than a day stands in for it."""
        kind = REFERENCE_FREE_CHLORINE if probe == PROBE_ORP else probe
        if self.kit(kind, now, BIG_CORRECTION_REFERENCE) is not None:
            return True
        last = self.lifecycle[probe].last_check_at()
        return last is not None and now - last <= BIG_CORRECTION_REFERENCE

    def check_reason(self, probe: str, now: datetime) -> str | None:
        """Why a probe should be checked against a reference now; None: no need."""
        if not self._options.get(PROBE_SENSOR_KEYS[probe]):
            return None
        coordinator = self._coordinator
        return self.lifecycle[probe].check_reason(
            now,
            self.health[probe],
            coordinator.big_correction(PROBE_PRODUCT[probe])
            or probe in coordinator.care.big_by_hand,
            self.unreliable(probe),
            self.has_reference(probe, now),
        )

    def _warn(
        self, probe: str, health: ProbeHealth, now: datetime, today: date
    ) -> None:
        hass = self._hass
        name = text(hass, f"probe_{probe}")
        warning_days = health.settings.warning_days
        due = health.calibration_due_days(today)
        if self.alerts.update(
            f"{probe}_calibration_due",
            None if due is None else due <= warning_days,
            now,
            NO_DELAY,
        ):
            key = "calibration_overdue" if (due or 0) < 0 else "calibration_due"
            self._notify(probe, key, probe=name, days=round(abs(due or 0)))
        left = health.life_days_left(today)
        if self.alerts.update(
            f"{probe}_life_end",
            None if left is None else left <= warning_days,
            now,
            NO_DELAY,
        ):
            key = "life_ended" if (left or 0) < 0 else "life_ending"
            self._notify(probe, key, probe=name, days=round(abs(left or 0)))
        low = health.confidence(now, today) == CONFIDENCE_LOW
        if self.alerts.update(f"{probe}_confidence_low", low, now, NO_DELAY):
            reasons = [
                text(hass, f"probe_test_{test}")
                for test, result in health.results(now, today).items()
                if result.status in (RESULT_WARN, RESULT_FAIL)
            ]
            self._notify(
                probe,
                "confidence_low",
                probe=name,
                reasons=", ".join(reasons),
                product=text(hass, f"product_{PROBE_PRODUCT[probe]}"),
            )

    def notice_stands(self, key: str) -> bool | None:
        """Whether a notice about a probe is still true; None: not one of them.

        Asked before a notice that waited is sent: the probe may be
        trusted again, or calibrated, by then.
        """
        now, today = dt_util.utcnow(), dt_util.now().date()
        for probe in PROBES:
            if not key.startswith(f"{probe}_"):
                continue
            health = self.health[probe]
            what = key[len(probe) + 1 :]
            warning_days = health.settings.warning_days
            if what in ("confidence_low", "decalibrated"):
                return health.confidence(now, today) == CONFIDENCE_LOW
            if what in ("calibration_due", "calibration_overdue"):
                due = health.calibration_due_days(today)
                return due is not None and due <= warning_days
            if what in ("life_ending", "life_ended"):
                left = health.life_days_left(today)
                return left is not None and left <= warning_days
            if what == "probe_validated":
                return self.unreliable(probe) != UNRELIABLE_VALIDATING
        return None

    def _notify(self, key: str, message: str, /, **placeholders: Any) -> None:
        self._hass.async_create_task(
            self._coordinator.notifier.async_send(
                f"{key}_{message}",
                text(self._hass, f"{message}_title", **placeholders),
                text(self._hass, message, **placeholders),
            )
        )

    # --- derived state -----------------------------------------------------
    def confidence(self, probe: str) -> str:
        """Confidence in a probe now."""
        return self.health[probe].confidence(dt_util.utcnow(), dt_util.now().date())

    def confidences(self) -> dict[str, str]:
        """Confidence in the probe of each product."""
        return {PROBE_PRODUCT[probe]: self.confidence(probe) for probe in PROBES}

    def unreliable(self, probe: str) -> str | None:
        """Why no dose may be worked out from a probe; None when it may."""
        if not self._options.get(PROBE_SENSOR_KEYS[probe]):
            return None
        if self._coordinator.calibration.active(probe):
            return UNRELIABLE_CALIBRATING
        found = self.health[probe].unreliable(dt_util.utcnow(), dt_util.now().date())
        if found is None and self.lifecycle[probe].validating:
            return UNRELIABLE_VALIDATING
        return found

    def trusted(self, probe: str) -> bool:
        """Whether the readings of a probe can be learned from."""
        return self.confidence(probe) != CONFIDENCE_LOW

    def secondary_chlorine(self) -> float | None:
        """Free chlorine of the secondary probe, in ppm."""
        return read_float(self._hass, self._options.get(CONF_SECONDARY_CHLORINE_SENSOR))

    def test_attributes(self, probe: str) -> dict[str, Any]:
        """Result of every test, for the attributes of the confidence sensor."""
        now = dt_util.utcnow()
        results = self.health[probe].results(now, dt_util.now().date())
        attributes: dict[str, Any] = {}
        for test, result in results.items():
            attributes[test] = result.status
            if result.detail:
                attributes[f"{test}_detail"] = result.detail
            if result.value is not None:
                attributes[f"{test}_value"] = round(result.value, 3)
        attributes["unreliable"] = self.unreliable(probe)
        kinds = {"reference": probe}
        if probe == PROBE_ORP:
            kinds["free_chlorine"] = REFERENCE_FREE_CHLORINE
        for name, kind in kinds.items():
            entry = self.references.get(kind)
            if entry is None:
                continue
            attributes[f"{name}_reading"] = entry["value"]
            attributes[f"{name}_at"] = entry["at"]
            # compared, pending (waiting for a reading with flow) or why not.
            attributes[f"{name}_comparison"] = entry.get("comparison")
            if kind == REFERENCE_FREE_CHLORINE and entry.get("expected") is not None:
                attributes["free_chlorine_expected_orp"] = entry["expected"]
        last = self.health[probe].last_calibration
        attributes["last_calibration"] = last["at"] if last else None
        attributes["last_calibration_kind"] = last["kind"] if last else None
        return attributes

    def lifecycle_attributes(self, probe: str) -> dict[str, Any]:
        """Health, history and checks of a probe, for its health sensor."""
        now = dt_util.utcnow()
        lifecycle = self.lifecycle[probe]
        last = lifecycle.last_calibration_details() or {}
        measured = lifecycle.last_measured() or {}
        planned = lifecycle.next_check(now)
        health = self.health[probe]
        return {
            "offset": measured.get("offset"),
            "slope": measured.get("slope"),
            "response_s": measured.get("response_s"),
            "calibrated_at": last.get("at"),
            "health_source": health.wear_source,
            "replace": lifecycle.worn(health),
            "worn_acknowledged": lifecycle.worn_acknowledged is not None,
            "validating": lifecycle.validating,
            "check_reason": self.check_reason(probe, now),
            "next_check": planned.isoformat() if planned else None,
            **lifecycle.history_attributes(),
        }

    def describe(self, probe: str) -> str | None:
        """Sentence for the explanation when a probe is not fully trusted."""
        confidence = self.confidence(probe)
        if confidence == CONFIDENCE_HIGH:
            return None
        deviation = self.health[probe].deviation(dt_util.utcnow())
        return text(
            self._hass,
            f"probe_confidence_{confidence}",
            probe=text(self._hass, f"probe_{probe}"),
            deviation=(
                "?"
                if deviation is None
                else number(self._hass, deviation, 2 if probe == PROBE_PH else 0)
            ),
        )
