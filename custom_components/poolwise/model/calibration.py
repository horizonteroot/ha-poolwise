"""Probe life cycle: the health a calibration reveals, when to calibrate again
and when to check a probe against a reference.

Pure Python.

A calibration is the best moment to see how a probe is doing. Before each
point is set, the probe reads a standard solution of a known value:

* the **offset**: what it reads in the midpoint (pH 7, or the ORP standard)
  less the value of the standard;
* the **slope**: how much of the ideal answer it gives between the midpoint,
  once it is set, and each of the other points, in percent (a new pH probe
  gives 95-100 %, a worn one less than 80 %);
* the **response time**: how long the reading takes to settle in a
  solution (a worn junction is slow).

From those the probe is good, fair or worn. Only the points that can be
relied on count: one that never settled, one set by hand or one whose
calibration did not take says nothing about the probe, for better or worse.

The interval to the next
calibration starts from the type of the probe and follows what the checks
against a reference show: shorter when the probe drifts, longer when it
stays put. The checks themselves are asked for only when there is a reason,
with an interval that doubles while the probe keeps agreeing.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
import math
from typing import Any

from .probes import PROBE_PH, TYPE_ATLAS_INDUSTRIAL, TYPE_ATLAS_LAB

HEALTH_GOOD = "good"
HEALTH_FAIR = "fair"
HEALTH_WORN = "worn"
HEALTH_UNKNOWN = "unknown"
HEALTHS = [HEALTH_GOOD, HEALTH_FAIR, HEALTH_WORN, HEALTH_UNKNOWN]

# What became of a point of a calibration.
POINT_OK = "ok"  # set, and the reading afterwards is at the standard
POINT_FAILED = "failed"  # the reading afterwards stayed away from the standard
POINT_STATUSES = [POINT_OK, POINT_FAILED]

INTERVAL_TYPE = "type"
INTERVAL_DRIFT = "drift"
INTERVAL_STABLE = "stable"
INTERVAL_HEALTH = "health"
INTERVAL_REASONS = [INTERVAL_TYPE, INTERVAL_DRIFT, INTERVAL_STABLE, INTERVAL_HEALTH]

PH_MIDPOINT = 7.0
ORP_STANDARD = 225.0  # mV, the usual ORP calibration solution
LONGEST_FACTOR = 1.5  # a steady probe may go this much past its usual interval
SHORTEST_DAYS = 14.0  # never asks to calibrate sooner than this from drift
DRIFT_MIN_DAYS = 3.0  # a check this soon after a calibration says little of drift

# Checks against a reference, asked for only when needed.
CHECK_START_DAYS = 14.0
CHECK_MAX_DAYS_LAB = 60.0  # a laboratory or industrial probe
CHECK_MAX_DAYS = 30.0  # any other

# pH increaser: grams (millilitres for a liquid) for 10 m3 that raise the pH
# by 0.2, by product.
INCREASER_CARBONATE = "sodium_carbonate"
INCREASER_SESQUICARBONATE = "sodium_sesquicarbonate"
INCREASER_BICARBONATE = "sodium_bicarbonate"
# A concentrated alkaline solution (sodium hydroxide, typically): poured as
# it is, never dissolved, and caustic.
INCREASER_LIQUID = "liquid_alkaline"
INCREASER_TYPES = [
    INCREASER_CARBONATE,
    INCREASER_SESQUICARBONATE,
    INCREASER_BICARBONATE,
    INCREASER_LIQUID,
]
INCREASER_GRAMS: dict[str, float] = {
    INCREASER_CARBONATE: 200.0,
    INCREASER_SESQUICARBONATE: 300.0,
    INCREASER_BICARBONATE: 500.0,
    INCREASER_LIQUID: 350.0,  # mL
}
INCREASER_STEP = 0.2  # pH units the label dose is given for
INCREASER_MAX_STEP = 0.3  # pH raised at a time, then measure again


@dataclass(frozen=True)
class HealthThresholds:
    """Limits between a good, a fair and a worn probe."""

    slope_good: float = 90.0  # %
    slope_fair: float = 80.0  # %
    response_good: float = 60.0  # s
    response_fair: float = 180.0  # s


@dataclass
class PointReading:
    """What the probe read in one standard solution."""

    standard: float
    before: float  # settled reading before the point was set
    response_s: float  # time the reading took to settle
    after: float | None = None  # reading once the point was set
    slow: bool = False  # it never settled within the time allowed
    status: str = POINT_OK
    manual: bool = False  # set by hand with the button of the controller

    @property
    def solid(self) -> bool:
        """Whether the reading before the point was set can be relied on."""
        return self.status == POINT_OK and not self.slow and not self.manual

    def as_dict(self) -> dict[str, Any]:
        """Serialise."""
        return {
            "standard": self.standard,
            "before": round(self.before, 3),
            "after": None if self.after is None else round(self.after, 3),
            "response_s": round(self.response_s, 1),
            "slow": self.slow,
            "status": self.status,
            "manual": self.manual,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> PointReading:
        """Restore."""
        return cls(
            standard=float(data["standard"]),
            before=float(data["before"]),
            response_s=float(data.get("response_s") or 0.0),
            after=None if data.get("after") is None else float(data["after"]),
            slow=bool(data.get("slow", False)),
            status=str(data.get("status") or POINT_OK),
            manual=bool(data.get("manual", False)),
        )


@dataclass
class Assessment:
    """Health of a probe worked out from a calibration or a check."""

    health: str
    offset: float | None  # reading less standard at the midpoint
    slope: float | None  # % of the ideal answer between two points (pH)
    response_s: float | None  # slowest settling of the points

    def as_dict(self) -> dict[str, Any]:
        """Serialise."""
        return {
            "health": self.health,
            "offset": None if self.offset is None else round(self.offset, 3),
            "slope": None if self.slope is None else round(self.slope, 1),
            "response_s": None if self.response_s is None else round(self.response_s),
        }


def stable(samples: list[float], tolerance: float) -> bool:
    """Whether a run of readings agrees within a tolerance."""
    return len(samples) >= 2 and max(samples) - min(samples) <= tolerance


def settled(
    samples: list[tuple[float, float, Any]],
    window: float,
    tolerance: float,
    min_reports: int,
) -> bool:
    """Whether a reading has stopped moving.

    ``samples`` are (seconds, value, report) with ``report`` whatever tells
    one report of the sensor from the next (the time it last reported). The
    readings of the last ``window`` seconds must span the whole window,
    stay within ``tolerance`` from the lowest to the highest and come from
    at least ``min_reports`` different reports: a sensor that has not
    reported since looks perfectly stable, and says nothing.
    """
    if not samples:
        return False
    end = samples[-1][0]
    if end - samples[0][0] < window:
        return False
    recent = [sample for sample in samples if end - sample[0] <= window]
    values = [value for _, value, _ in recent]
    if len(values) < 2 or max(values) - min(values) > tolerance:
        return False
    return len({report for _, _, report in recent}) >= min_reports


def near(reading: float | None, standard: float, tolerance: float) -> bool:
    """Whether a reading is at its standard once the point is set."""
    return reading is not None and abs(reading - standard) <= tolerance


def _midpoint(points: list[PointReading]) -> PointReading | None:
    return next((p for p in points if abs(p.standard - PH_MIDPOINT) < 0.5), None)


def ph_slope(points: list[PointReading]) -> float | None:
    """Slope of a pH probe in %: its answer between two standards over the ideal.

    The points are set one after the other, the midpoint first, so each of
    the other readings is taken with the midpoint already at its standard:
    the answer is measured from what the midpoint reads once set, not from
    what it read before (that would count the offset as a lack of slope).
    Each side has its own slope; the lowest one is the slope of the probe.
    None with one point, or when the midpoint did not take.
    """
    mid = _midpoint(points)
    if mid is None or mid.status != POINT_OK:
        return None
    reference = mid.standard if mid.after is None else mid.after
    slopes = [
        100.0 * (point.before - reference) / (point.standard - mid.standard)
        for point in points
        if point is not mid
        and point.solid
        and abs(point.standard - mid.standard) >= 1.0
    ]
    return min(slopes, default=None)


def classify(
    slope: float | None, response_s: float | None, thresholds: HealthThresholds
) -> str:
    """Good, fair or worn from the slope and the response time.

    The worse of both decides.
    """
    marks: list[str] = []
    if slope is not None:
        if slope >= thresholds.slope_good:
            marks.append(HEALTH_GOOD)
        elif slope >= thresholds.slope_fair:
            marks.append(HEALTH_FAIR)
        else:
            marks.append(HEALTH_WORN)
    if response_s is not None:
        if response_s < thresholds.response_good:
            marks.append(HEALTH_GOOD)
        elif response_s < thresholds.response_fair:
            marks.append(HEALTH_FAIR)
        else:
            marks.append(HEALTH_WORN)
    if not marks:
        return HEALTH_UNKNOWN
    for health in (HEALTH_WORN, HEALTH_FAIR):
        if health in marks:
            return health
    return HEALTH_GOOD


def assess(
    probe: str,
    points: list[PointReading],
    thresholds: HealthThresholds,
    *,
    new_probe: bool = False,
    raw: bool = True,
) -> Assessment:
    """Health of a probe from the points of a calibration that can be relied on.

    ``new_probe``: the first calibration of a probe. A probe out of its
    storage solution takes a while to wake up, so the time its first point
    took only counts when it was short. ``raw``: whether the readings
    before each point describe this probe. They do not when the controller
    still held the calibration of the probe before it: then neither the
    offset nor the slope is worked out, and the health comes from how fast
    the probe answers.
    """
    solid = [point for point in points if point.solid]
    if not solid:
        return Assessment(HEALTH_UNKNOWN, None, None, None)
    times = [
        point.response_s
        for point in solid
        if not (
            new_probe
            and point is points[0]
            and point.response_s >= thresholds.response_good
        )
    ]
    response = max(times, default=None)
    offset: float | None = None
    slope: float | None = None
    if raw:
        if probe == PROBE_PH:
            mid = _midpoint(solid)
            offset = None if mid is None else mid.before - mid.standard
            slope = ph_slope(points)
        else:
            offset = solid[0].before - solid[0].standard
    return Assessment(classify(slope, response, thresholds), offset, slope, response)


def recalibration_interval(
    base_days: float,
    health: str,
    checks: list[tuple[float, float]],
    tolerance: float,
) -> tuple[float, str]:
    """Days between calibrations, and why.

    ``checks`` holds the checks against a reference made since the last
    calibration, as (days since it, deviation). A probe that drifts is
    calibrated before its drift reaches the tolerance; one whose checks all
    stay within half of it may go up to half again its usual interval; a fair
    or worn probe is calibrated more often.
    """
    days, reason = base_days, INTERVAL_TYPE
    # Deviations under half the tolerance are the noise of the checks
    # themselves, not a drift.
    rates = [
        abs(deviation) / elapsed
        for elapsed, deviation in checks
        if elapsed >= DRIFT_MIN_DAYS and abs(deviation) >= tolerance / 2
    ]
    rate = max(rates, default=0.0)
    if rate > 0 and tolerance > 0:
        reach = 0.8 * tolerance / rate
        if reach < base_days:
            days, reason = max(reach, min(SHORTEST_DAYS, base_days)), INTERVAL_DRIFT
    if (
        reason == INTERVAL_TYPE
        and len(checks) >= 2
        and all(abs(deviation) < tolerance / 2 for _, deviation in checks)
        and max(elapsed for elapsed, _ in checks) >= base_days / 4
    ):
        days, reason = base_days * LONGEST_FACTOR, INTERVAL_STABLE
    factor = {HEALTH_WORN: 0.5, HEALTH_FAIR: 0.75}.get(health)
    if factor is not None and base_days * factor < days:
        days, reason = base_days * factor, INTERVAL_HEALTH
    return days, reason


def check_max_days(probe_type: str) -> float:
    """Longest interval between checks for a type of probe."""
    if probe_type in (TYPE_ATLAS_LAB, TYPE_ATLAS_INDUSTRIAL):
        return CHECK_MAX_DAYS_LAB
    return CHECK_MAX_DAYS


def next_check_interval(
    current: float, agreed: bool, start: float, longest: float
) -> float:
    """Interval to the next routine check: doubled while the probe agrees."""
    if not agreed:
        return start
    return min(max(current, start) * 2.0, longest)


def combined_tolerance(probe: float, kit: float) -> float:
    """Deviation that is still agreement once the doubt of the kit is added."""
    return math.hypot(probe, kit)


def increaser_liquid(product_type: str) -> bool:
    """Whether a pH increaser is a liquid, measured in millilitres."""
    return product_type == INCREASER_LIQUID


def increaser_unit(product_type: str) -> str:
    """The unit a pH increaser is measured in: g, or mL for a liquid."""
    return "mL" if increaser_liquid(product_type) else "g"


def increaser_amount(
    volume_m3: float,
    ph: float,
    target: float,
    product_type: str,
    per_10m3: float | None,
    max_step: float = INCREASER_MAX_STEP,
) -> float:
    """Amount of a pH increaser for this pool, at most ``max_step`` at a time.

    Grams rounded to 10 g for a powder, millilitres rounded to 50 mL for a
    liquid; 0 when the pH is already at the target.
    """
    rise = min(target - ph, max_step)
    if volume_m3 <= 0 or rise <= 0:
        return 0.0
    label = per_10m3 or INCREASER_GRAMS[product_type]
    amount = label * (volume_m3 / 10.0) * (rise / INCREASER_STEP)
    step = 50.0 if increaser_liquid(product_type) else 10.0
    return max(round(amount / step) * step, step)


def days_between(start: datetime, end: datetime) -> float:
    """Days from one moment to another."""
    return (end - start).total_seconds() / 86400.0
