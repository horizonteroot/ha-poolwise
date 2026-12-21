"""Probe life cycle: the health a calibration reveals, when to calibrate again
and when to check a probe against a reference.

Pure Python.

A calibration is the best moment to see how a probe is doing. Before each
point is set, the probe reads a standard solution of a known value:

* the **offset**: what it reads in the midpoint (pH 7, or the ORP standard)
  less the value of the standard;
* the **slope**: how much of the ideal answer it gives between two points,
  in percent (a new pH probe gives 95-100 %, a worn one less than 80 %);
* the **response time**: how long the reading takes to settle in a
  solution (a worn junction is slow).

From those the probe is good, fair or worn. The interval to the next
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

    def as_dict(self) -> dict[str, Any]:
        """Serialise."""
        return {
            "standard": self.standard,
            "before": round(self.before, 3),
            "after": None if self.after is None else round(self.after, 3),
            "response_s": round(self.response_s, 1),
            "slow": self.slow,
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


def ph_slope(points: list[PointReading]) -> float | None:
    """Slope of a pH probe in %: its answer between two standards over the ideal.

    Between the midpoint and the point farthest from it; None with one point.
    """
    mid = next((p for p in points if abs(p.standard - PH_MIDPOINT) < 0.5), None)
    others = [p for p in points if p is not mid]
    if mid is None or not others:
        return None
    other = max(others, key=lambda p: abs(p.standard - mid.standard))
    ideal = other.standard - mid.standard
    if abs(ideal) < 1.0:
        return None
    return 100.0 * (other.before - mid.before) / ideal


def classify(
    slope: float | None, response_s: float | None, thresholds: HealthThresholds
) -> str:
    """Good, fair or worn from the slope and the response time.

    The worse of both decides; a probe that was too slow to settle is worn.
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
    probe: str, points: list[PointReading], thresholds: HealthThresholds
) -> Assessment:
    """Health of a probe from the readings before each point was set."""
    if not points:
        return Assessment(HEALTH_UNKNOWN, None, None, None)
    response = max(p.response_s for p in points)
    if any(p.slow for p in points):
        response = max(response, thresholds.response_fair)
    if probe == PROBE_PH:
        mid = next((p for p in points if abs(p.standard - PH_MIDPOINT) < 0.5), None)
        offset = None if mid is None else mid.before - mid.standard
        slope = ph_slope(points)
    else:
        offset = points[0].before - points[0].standard
        slope = None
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
) -> float:
    """Amount of a pH increaser for this pool, at most 0.3 units at a time.

    Grams rounded to 10 g for a powder, millilitres rounded to 50 mL for a
    liquid; 0 when the pH is already at the target.
    """
    rise = min(target - ph, INCREASER_MAX_STEP)
    if volume_m3 <= 0 or rise <= 0:
        return 0.0
    label = per_10m3 or INCREASER_GRAMS[product_type]
    amount = label * (volume_m3 / 10.0) * (rise / INCREASER_STEP)
    step = 50.0 if increaser_liquid(product_type) else 10.0
    return max(round(amount / step) * step, step)


def days_between(start: datetime, end: datetime) -> float:
    """Days from one moment to another."""
    return (end - start).total_seconds() / 86400.0
