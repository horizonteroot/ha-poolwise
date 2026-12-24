"""Probes: life, calibrations and how far their readings can be trusted.

A pH or ORP probe wears out and drifts. ``ProbeHealth`` follows the age of a
probe and its calibrations, and combines five independent tests into one
confidence level:

1. ``reference``: a manual reading from a test kit or a photometer;
2. ``secondary``: a sustained difference with a second probe;
3. ``model``: doses that do not answer as expected, or trends that cannot be
   (a pH that falls with no acid dosed);
4. ``signal``: a flat or noisy reading, or one that takes longer and longer
   to settle after a dose (a worn probe is slow);
5. ``verification``: a guided check in a standard solution.

Plus the plain facts: a cleared or overdue calibration, and the end of life.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from statistics import median, pstdev
from typing import Any

PROBE_PH = "ph"
PROBE_ORP = "orp"

TYPE_ATLAS_CONSUMER = "atlas_consumer"
TYPE_ATLAS_LAB = "atlas_lab"
TYPE_ATLAS_INDUSTRIAL = "atlas_industrial"
TYPE_OTHER = "other"
PROBE_TYPES = [
    TYPE_ATLAS_CONSUMER,
    TYPE_ATLAS_LAB,
    TYPE_ATLAS_INDUSTRIAL,
    TYPE_OTHER,
]

# Typical life and recalibration interval, in months, by probe and type.
TYPICAL_MONTHS: dict[tuple[str, str], tuple[float, float]] = {
    (PROBE_PH, TYPE_ATLAS_CONSUMER): (15, 12),
    (PROBE_PH, TYPE_ATLAS_LAB): (30, 12),
    (PROBE_PH, TYPE_ATLAS_INDUSTRIAL): (48, 12),
    (PROBE_PH, TYPE_OTHER): (18, 6),
    (PROBE_ORP, TYPE_ATLAS_CONSUMER): (15, 3),
    (PROBE_ORP, TYPE_ATLAS_LAB): (24, 12),
    (PROBE_ORP, TYPE_ATLAS_INDUSTRIAL): (48, 12),
    (PROBE_ORP, TYPE_OTHER): (18, 6),
}
DAYS_PER_MONTH = 30.44

CONFIDENCE_HIGH = "high"
CONFIDENCE_MEDIUM = "medium"
CONFIDENCE_LOW = "low"
CONFIDENCES = [CONFIDENCE_HIGH, CONFIDENCE_MEDIUM, CONFIDENCE_LOW]

RESULT_OK = "ok"
RESULT_WARN = "warn"
RESULT_FAIL = "fail"
RESULT_UNKNOWN = "unknown"
RESULTS = [RESULT_OK, RESULT_WARN, RESULT_FAIL, RESULT_UNKNOWN]

TEST_REFERENCE = "reference"
TEST_SECONDARY = "secondary"
TEST_MODEL = "model"
TEST_SIGNAL = "signal"
TEST_VERIFICATION = "verification"
TEST_CALIBRATION = "calibration"
TEST_LIFE = "life"
TEST_WEAR = "wear"  # what the last calibration showed of the probe
TESTS = [
    TEST_REFERENCE,
    TEST_SECONDARY,
    TEST_MODEL,
    TEST_SIGNAL,
    TEST_VERIFICATION,
    TEST_CALIBRATION,
    TEST_LIFE,
    TEST_WEAR,
]

CALIBRATION_CLEAR = "clear"
CALIBRATION_LOW = "low"
CALIBRATION_MID = "mid"
CALIBRATION_HIGH = "high"
CALIBRATION_SINGLE = "single"
CALIBRATION_MANUAL = "manual"
# A whole calibration of a pH probe by the assistant, by its points.
CALIBRATION_TWO_POINT = "two_point"
CALIBRATION_THREE_POINT = "three_point"
CALIBRATION_KINDS = [
    CALIBRATION_LOW,
    CALIBRATION_MID,
    CALIBRATION_HIGH,
    CALIBRATION_SINGLE,
    CALIBRATION_MANUAL,
    CALIBRATION_TWO_POINT,
    CALIBRATION_THREE_POINT,
    CALIBRATION_CLEAR,
]

# Where the health of a probe comes from.
WEAR_CALIBRATION = "calibration"
WEAR_REASSESSED = "reassessed"
WEAR_MANUAL = "manual"
WEAR_SOURCES = [WEAR_CALIBRATION, WEAR_REASSESSED, WEAR_MANUAL]

# Why a probe is not fit to work a dose out from.
UNRELIABLE_DECALIBRATED = "decalibrated"
UNRELIABLE_LOW_CONFIDENCE = "low_confidence"
UNRELIABLE_OVERDUE = "calibration_overdue"
UNRELIABLE_VALIDATING = "validating"  # a new probe not yet confirmed
UNRELIABLE_CALIBRATING = "calibrating"  # out of the water for a calibration

CHECK_VALID_DAYS = 30  # a reference reading or a guided check counts this long
SECONDARY_VALID_DAYS = 7
MODEL_VALID_HOURS = 48
CALIBRATIONS_KEPT = 30
SETTLING_KEPT = 30
SETTLING_MIN_SAMPLES = 8
NOISE_SAMPLES = 20


def calibration_kind(probe: str, entity_id: str) -> str | None:
    """Kind of calibration a button of the controller does, from its name.

    None for buttons that calibrate nothing (verify, read, status...).
    """
    name = entity_id.lower()
    if "clear" in name:
        return CALIBRATION_CLEAR
    if "verify" in name or "status" in name or "read" in name:
        return None
    if probe == PROBE_ORP:
        return CALIBRATION_SINGLE
    for marker, kind in (
        ("_4", CALIBRATION_LOW),
        ("low", CALIBRATION_LOW),
        ("_7", CALIBRATION_MID),
        ("mid", CALIBRATION_MID),
        ("_10", CALIBRATION_HIGH),
        ("high", CALIBRATION_HIGH),
    ):
        if marker in name:
            return kind
    return CALIBRATION_SINGLE


@dataclass(frozen=True)
class ProbeSettings:
    """Parameters of the health of one probe."""

    probe: str
    probe_type: str = TYPE_ATLAS_CONSUMER
    life_months: float | None = None  # None: typical for the type
    recalibration_months: float | None = None
    reference_tolerance: float = 0.2  # deviation that means "decalibrated"
    secondary_threshold: float = 0.3
    secondary_hours: float = 2.0
    flat_hours: float = 24.0
    resolution: float = 0.01  # smallest change that is a real change
    noise: float = 0.15  # standard deviation of a noisy signal
    trend_threshold: float = 0.3  # impossible change with no product dosed
    trend_hours: float = 6.0
    trend_direction: int = 1  # +1: the reading cannot fall by itself (pH)
    settle_tolerance: float = 0.02
    warning_days: float = 14.0

    @property
    def life_days(self) -> float:
        """Life of the probe in days."""
        months = self.life_months or TYPICAL_MONTHS[(self.probe, self.probe_type)][0]
        return months * DAYS_PER_MONTH

    @property
    def recalibration_days(self) -> float:
        """Days between calibrations."""
        months = (
            self.recalibration_months
            or TYPICAL_MONTHS[(self.probe, self.probe_type)][1]
        )
        return months * DAYS_PER_MONTH


PH_DEFAULTS = ProbeSettings(probe=PROBE_PH)
ORP_DEFAULTS = ProbeSettings(
    probe=PROBE_ORP,
    reference_tolerance=50.0,
    secondary_threshold=60.0,
    resolution=1.0,
    noise=40.0,
    trend_threshold=150.0,
    trend_direction=-1,
    settle_tolerance=4.0,
)


@dataclass
class TestResult:
    """Outcome of one test."""

    __test__ = False  # not a pytest class

    status: str = RESULT_UNKNOWN
    detail: str | None = None  # machine-readable reason
    value: float | None = None
    at: datetime | None = None

    def as_dict(self) -> dict[str, Any]:
        """Serialise."""
        return {
            "status": self.status,
            "detail": self.detail,
            "value": self.value,
            "at": self.at.isoformat() if self.at else None,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any] | None) -> TestResult:
        """Restore."""
        if not data:
            return cls()
        at = data.get("at")
        return cls(
            status=data.get("status", RESULT_UNKNOWN),
            detail=data.get("detail"),
            value=data.get("value"),
            at=datetime.fromisoformat(at) if at else None,
        )


@dataclass
class SettleTracker:
    """Time a reading takes to become stable after a dose."""

    started_at: datetime | None = None
    samples: list[tuple[datetime, float]] = field(default_factory=list)

    window: timedelta = timedelta(minutes=10)
    give_up: timedelta = timedelta(hours=3)

    def start(self, now: datetime) -> None:
        """A dose just ended."""
        self.started_at = now
        self.samples = []

    def cancel(self) -> None:
        """Forget the dose (another one started, the pump stopped...)."""
        self.started_at = None
        self.samples = []

    def feed(self, now: datetime, value: float, tolerance: float) -> float | None:
        """Add a reading; returns the settling time in minutes when found."""
        if self.started_at is None:
            return None
        if now - self.started_at > self.give_up:
            self.cancel()
            return None
        self.samples.append((now, value))
        recent = [v for t, v in self.samples if now - t <= self.window]
        first = next(t for t, _ in self.samples if now - t <= self.window)
        covered = now - first
        if covered < self.window - timedelta(minutes=1.5) or len(recent) < 5:
            return None
        if max(recent) - min(recent) > tolerance:
            return None
        minutes = (first - self.started_at).total_seconds() / 60.0
        self.cancel()
        return max(minutes, 0.0)


class ProbeHealth:
    """Life, calibrations and confidence of one probe."""

    def __init__(self, settings: ProbeSettings) -> None:
        """Initialise."""
        self.settings = settings
        self._reset()

    def _reset(self) -> None:
        self.installed_on: date | None = None
        # Good, fair or worn, from the last calibration with its readings.
        self.wear: str | None = None
        self.wear_source: str | None = None
        # Days between calibrations worked out from the history; None: the
        # usual interval of the type.
        self.interval_days: float | None = None
        self.calibrations: list[dict[str, Any]] = []
        self.tests: dict[str, TestResult] = {
            name: TestResult()
            for name in (
                TEST_REFERENCE,
                TEST_SECONDARY,
                TEST_MODEL,
                TEST_SIGNAL,
                TEST_VERIFICATION,
            )
        }
        # Secondary probe.
        self._secondary_since: datetime | None = None
        self._secondary_diffs: list[float] = []
        # Signal.
        self._last_distinct: float | None = None
        self._flat_seconds = 0.0
        self._last_sample_at: datetime | None = None
        self._recent: list[float] = []
        self.settling: list[float] = []
        self.settle = SettleTracker()
        # Trend with no product dosed.
        self._trend_ref: tuple[datetime, float] | None = None

    # --- persistence -------------------------------------------------------
    def as_dict(self) -> dict[str, Any]:
        """Serialise."""
        return {
            "installed_on": self.installed_on.isoformat()
            if self.installed_on
            else None,
            "calibrations": list(self.calibrations),
            "tests": {name: result.as_dict() for name, result in self.tests.items()},
            "secondary_since": (
                self._secondary_since.isoformat() if self._secondary_since else None
            ),
            "last_distinct": self._last_distinct,
            "flat_seconds": self._flat_seconds,
            "settling": list(self.settling),
            "wear": self.wear,
            "wear_source": self.wear_source,
            "interval_days": self.interval_days,
        }

    def load(self, data: dict[str, Any] | None) -> None:
        """Restore."""
        if not data:
            return
        installed = data.get("installed_on")
        self.installed_on = date.fromisoformat(installed) if installed else None
        self.calibrations = list(data.get("calibrations", []))
        for name, result in data.get("tests", {}).items():
            if name in self.tests:
                self.tests[name] = TestResult.from_dict(result)
        since = data.get("secondary_since")
        self._secondary_since = datetime.fromisoformat(since) if since else None
        self._last_distinct = data.get("last_distinct")
        self._flat_seconds = float(data.get("flat_seconds", 0.0))
        self.settling = [float(v) for v in data.get("settling", [])]
        self.wear = data.get("wear")
        self.wear_source = data.get("wear_source") or (
            WEAR_CALIBRATION if self.wear else None
        )
        interval = data.get("interval_days")
        self.interval_days = float(interval) if interval else None

    # --- life and calibrations ---------------------------------------------
    def new_probe(self, today: date) -> None:
        """A new probe was fitted: everything known about the old one goes."""
        self._reset()
        self.installed_on = today

    def age_days(self, today: date) -> int | None:
        """Days since the probe was installed."""
        if self.installed_on is None:
            return None
        return max((today - self.installed_on).days, 0)

    def life_remaining(self, today: date) -> float | None:
        """Share of the life of the probe that is left, in percent."""
        age = self.age_days(today)
        if age is None:
            return None
        return max(100.0 * (1.0 - age / self.settings.life_days), 0.0)

    def life_days_left(self, today: date) -> float | None:
        """Days until the end of the typical life."""
        age = self.age_days(today)
        return None if age is None else self.settings.life_days - age

    @property
    def last_calibration(self) -> dict[str, Any] | None:
        """Last calibration logged (a clear is one too)."""
        return self.calibrations[-1] if self.calibrations else None

    @property
    def cleared(self) -> bool:
        """Whether the calibration was cleared and not done again."""
        last = self.last_calibration
        return last is not None and last["kind"] == CALIBRATION_CLEAR

    def calibrated_on(self) -> date | None:
        """Date of the last calibration, or of the installation without one."""
        for calibration in reversed(self.calibrations):
            if calibration["kind"] != CALIBRATION_CLEAR:
                return datetime.fromisoformat(calibration["at"]).date()
        return self.installed_on

    def calibration_due_days(self, today: date) -> float | None:
        """Days until the next calibration is due (negative: overdue)."""
        since = self.calibrated_on()
        if since is None:
            return None
        interval = self.interval_days or self.settings.recalibration_days
        return interval - (today - since).days

    def set_wear(self, wear: str | None, source: str | None) -> None:
        """The health of the probe, and where it comes from."""
        self.wear = wear
        self.wear_source = source if wear else None

    def log_calibration(
        self,
        now: datetime,
        kind: str,
        source: str,
        points: list[float] | None = None,
    ) -> None:
        """A calibration was done (or cleared)."""
        entry: dict[str, Any] = {"at": now.isoformat(), "kind": kind, "source": source}
        if points:
            entry["points"] = list(points)
        self.calibrations.append(entry)
        del self.calibrations[:-CALIBRATIONS_KEPT]
        # What was measured before no longer describes the probe.
        for name in (TEST_REFERENCE, TEST_VERIFICATION, TEST_SECONDARY, TEST_MODEL):
            self.tests[name] = TestResult()
        self._secondary_since = None
        self._secondary_diffs = []
        self._trend_ref = None

    # --- tests -------------------------------------------------------------
    def _check(self, error: float, tolerance: float | None = None) -> str:
        if tolerance is None:
            tolerance = self.settings.reference_tolerance
        if abs(error) > tolerance:
            return RESULT_FAIL
        if abs(error) > tolerance / 2:
            return RESULT_WARN
        return RESULT_OK

    def add_reference(
        self,
        now: datetime,
        reference: float,
        reading: float,
        tolerance: float | None = None,
    ) -> str:
        """Test 1: a manual reading against what the probe reads now.

        ``tolerance`` widens the one of the probe with the doubt of the kit.
        """
        error = reading - reference
        status = self._check(error, tolerance)
        self.tests[TEST_REFERENCE] = TestResult(status, "deviation", error, now)
        return status

    def add_kit_check(
        self,
        now: datetime,
        error: float,
        tolerance: float,
        judged: float | None = None,
    ) -> str:
        """Test 1 for an ORP probe: its reading against the ORP that the free
        chlorine and the pH of a test kit stand for.

        The curve between both is rough, so it only tells a probe that is far
        off: nothing in between is a warning.
        """
        # ``judged``: the error once the doubt of the kit is allowed for.
        status = (
            RESULT_FAIL
            if abs(error if judged is None else judged) > tolerance
            else RESULT_OK
        )
        self.tests[TEST_REFERENCE] = TestResult(status, "free_chlorine", error, now)
        return status

    def add_verification(self, now: datetime, standard: float, reading: float) -> str:
        """Test 5: the reading in a standard solution."""
        error = reading - standard
        status = self._check(error)
        self.tests[TEST_VERIFICATION] = TestResult(status, "deviation", error, now)
        return status

    def feed_secondary(
        self, now: datetime, reading: float | None, secondary: float | None
    ) -> None:
        """Test 2: compare with the second probe when both have data."""
        if reading is None or secondary is None:
            return
        settings = self.settings
        diff = reading - secondary
        if abs(diff) <= settings.secondary_threshold:
            self._secondary_since = None
            self._secondary_diffs = []
            self.tests[TEST_SECONDARY] = TestResult(RESULT_OK, "agrees", diff, now)
            return
        if self._secondary_since is None:
            self._secondary_since = now
        self._secondary_diffs.append(diff)
        del self._secondary_diffs[:-240]
        if now - self._secondary_since < timedelta(hours=settings.secondary_hours):
            return
        typical = median(self._secondary_diffs)
        status = (
            RESULT_FAIL
            if abs(typical) > 2 * settings.secondary_threshold
            else RESULT_WARN
        )
        self.tests[TEST_SECONDARY] = TestResult(status, "differs", typical, now)

    def dose_assessed(self, now: datetime, result: str) -> None:
        """Test 3: a dose asked for by PoolWise was checked."""
        if result == "effective":
            if self.tests[TEST_MODEL].detail == "dose_response":
                self.tests[TEST_MODEL] = TestResult(RESULT_OK, "dose_response", at=now)
        elif result in ("no_effect", "reversed"):
            self.tests[TEST_MODEL] = TestResult(RESULT_WARN, "dose_response", at=now)

    def product_dosed(self) -> None:
        """A product that moves this reading was dosed: the trend starts again."""
        self._trend_ref = None

    def feed(self, now: datetime, value: float) -> float | None:
        """A valid reading (taken with flow): tests 3 and 4.

        Returns the settling time, in minutes, when a dose has just settled.
        """
        self._feed_trend(now, value)
        self._feed_signal(now, value)
        settled = self.settle.feed(now, value, self.settings.settle_tolerance)
        if settled is not None:
            self.settling.append(settled)
            del self.settling[:-SETTLING_KEPT]
            self._judge_signal(now)
        return settled

    def _feed_trend(self, now: datetime, value: float) -> None:
        settings = self.settings
        if self._trend_ref is None:
            self._trend_ref = (now, value)
            return
        since, reference = self._trend_ref
        impossible = settings.trend_direction * (reference - value)
        if impossible <= 0:
            # It moved the way it naturally does: follow it.
            self._trend_ref = (now, value)
            return
        elapsed = now - since
        if elapsed > timedelta(hours=24):
            self._trend_ref = (now, value)
            return
        if (
            impossible > settings.trend_threshold
            and elapsed >= timedelta(hours=settings.trend_hours)
            and self.tests[TEST_MODEL].status != RESULT_WARN
        ):
            self.tests[TEST_MODEL] = TestResult(
                RESULT_WARN, "impossible_trend", -impossible, now
            )

    def _feed_signal(self, now: datetime, value: float) -> None:
        settings = self.settings
        elapsed = 0.0
        if self._last_sample_at is not None:
            gap = (now - self._last_sample_at).total_seconds()
            # Only time with flow counts: a long gap is the pump stopped.
            elapsed = gap if 0 < gap <= 600 else 0.0
        self._last_sample_at = now
        if (
            self._last_distinct is None
            or abs(value - self._last_distinct) >= settings.resolution
        ):
            self._last_distinct = value
            self._flat_seconds = 0.0
        else:
            self._flat_seconds += elapsed
        self._recent.append(value)
        del self._recent[:-NOISE_SAMPLES]
        self._judge_signal(now)

    def _judge_signal(self, now: datetime) -> None:
        settings = self.settings
        if self._flat_seconds >= settings.flat_hours * 3600:
            self.tests[TEST_SIGNAL] = TestResult(
                RESULT_FAIL, "flat", round(self._flat_seconds / 3600, 1), now
            )
            return
        if len(self._recent) >= NOISE_SAMPLES:
            spread = pstdev(self._recent)
            if spread > settings.noise:
                self.tests[TEST_SIGNAL] = TestResult(RESULT_WARN, "noisy", spread, now)
                return
        if len(self.settling) >= SETTLING_MIN_SAMPLES:
            recent = median(self.settling[-3:])
            usual = median(self.settling[:-3])
            if usual > 0 and recent > 2 * usual and recent - usual > 10:
                self.tests[TEST_SIGNAL] = TestResult(RESULT_WARN, "slow", recent, now)
                return
        if len(self._recent) >= NOISE_SAMPLES:
            self.tests[TEST_SIGNAL] = TestResult(RESULT_OK, "steady", at=now)

    # --- confidence --------------------------------------------------------
    def _expire(self, now: datetime) -> None:
        limits = {
            TEST_REFERENCE: timedelta(days=CHECK_VALID_DAYS),
            TEST_VERIFICATION: timedelta(days=CHECK_VALID_DAYS),
            TEST_SECONDARY: timedelta(days=SECONDARY_VALID_DAYS),
            TEST_MODEL: timedelta(hours=MODEL_VALID_HOURS),
        }
        for name, limit in limits.items():
            result = self.tests[name]
            if result.at is not None and now - result.at > limit:
                self.tests[name] = TestResult()

    def results(self, now: datetime, today: date) -> dict[str, TestResult]:
        """Every test, with the calibration and the life worked out now."""
        self._expire(now)
        results = dict(self.tests)
        due = self.calibration_due_days(today)
        if self.cleared:
            results[TEST_CALIBRATION] = TestResult(RESULT_FAIL, "cleared", at=now)
        elif due is None:
            results[TEST_CALIBRATION] = TestResult()
        elif due < 0:
            results[TEST_CALIBRATION] = TestResult(RESULT_WARN, "overdue", due, now)
        else:
            results[TEST_CALIBRATION] = TestResult(RESULT_OK, "in_date", due, now)
        left = self.life_days_left(today)
        if left is None:
            results[TEST_LIFE] = TestResult()
        elif left < 0:
            results[TEST_LIFE] = TestResult(RESULT_WARN, "expired", left, now)
        else:
            results[TEST_LIFE] = TestResult(RESULT_OK, "in_life", left, now)
        if self.wear == "worn":
            results[TEST_WEAR] = TestResult(RESULT_WARN, "worn", at=now)
        elif self.wear in ("good", "fair"):
            results[TEST_WEAR] = TestResult(RESULT_OK, self.wear, at=now)
        else:
            results[TEST_WEAR] = TestResult()
        return results

    def confidence(self, now: datetime, today: date) -> str:
        """How far the probe can be trusted: high, medium or low."""
        statuses = [result.status for result in self.results(now, today).values()]
        fails = statuses.count(RESULT_FAIL)
        warns = statuses.count(RESULT_WARN)
        if fails or warns >= 2:
            return CONFIDENCE_LOW
        if warns:
            return CONFIDENCE_MEDIUM
        return CONFIDENCE_HIGH

    def unreliable(self, now: datetime, today: date) -> str | None:
        """Why no dose may be worked out from this probe; None when it may.

        A probe of low confidence (decalibrated against a kit, a second probe
        or a standard, a cleared calibration, several warnings at once) and
        one whose calibration is overdue.
        """
        results = self.results(now, today)
        checks = (TEST_REFERENCE, TEST_VERIFICATION, TEST_SECONDARY)
        if any(results[name].status == RESULT_FAIL for name in checks):
            return UNRELIABLE_DECALIBRATED
        if self.confidence(now, today) == CONFIDENCE_LOW:
            return UNRELIABLE_LOW_CONFIDENCE
        if results[TEST_CALIBRATION].detail == "overdue":
            return UNRELIABLE_OVERDUE
        return None

    def deviation(self, now: datetime) -> float | None:
        """Best estimate of how far the probe reads from the truth."""
        self._expire(now)
        candidates = [
            self.tests[name]
            for name in (TEST_REFERENCE, TEST_VERIFICATION, TEST_SECONDARY)
            if self.tests[name].value is not None
            and self.tests[name].status != RESULT_UNKNOWN
        ]
        if not candidates:
            return None
        newest = max(candidates, key=lambda result: result.at or now)
        return newest.value

    def learned_mixing_minutes(self) -> float | None:
        """Mixing time from how long the reading takes to settle after a dose."""
        if len(self.settling) < 3:
            return None
        return min(max(median(self.settling) * 1.25 + 10.0, 20.0), 180.0)
