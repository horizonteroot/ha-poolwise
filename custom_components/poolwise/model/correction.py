"""How long a correction takes with the pump hours of a day.

A product is only dosed while water flows, one dose at a time, and each dose
must mix and be measured before the next one. With few hours of filtration
(winter) only one or two doses fit in a day: a large correction then takes
days, or never ends when the natural drift asks for more than fits. This
module works that out, so that the filtration can be asked for more hours and
the user can be told when a manual dose is the sensible way.

Pure functions: nothing here knows about Home Assistant.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
import math
from typing import Any

HOURS_STEP = 0.5
# After the mixing time the reading must hold a plateau before the next dose.
SETTLE_MINUTES = 5.0
# A correction that takes longer than this is worth a manual dose.
SLOW_DAYS = 3.0


@dataclass(frozen=True)
class Correction:
    """What a pending correction needs and what the day gives."""

    # Product still to dose to reach the setpoint: what the reading asks
    # for, less the doses whose effect the reading does not show yet.
    needed_ml: float
    reading_ml: float  # what the last reading alone asks for
    mixing_ml: float  # dosed and not measured yet: under way or still mixing
    today_ml: float  # dosed today, whoever gave it (loop, controller, by hand)
    doses_today: int  # doses given today, likewise
    allowed_today_ml: float  # the part of needed_ml the daily limit still allows
    doses_left_today: int  # doses that part takes
    capacity_ml: float  # what fits in the pump hours left of the day
    hours_needed: float  # pump hours, from now, those doses take
    hours_left: float  # pump hours left of the day, without any extra
    extra_hours: float  # hours over the ones of the day that would be needed
    drift_ml_per_day: float  # product the natural drift asks for every day
    daily_ml: float  # what a whole day doses at this rate
    days: float | None  # days to the setpoint at this rate; None: never

    @property
    def fits(self) -> bool:
        """Whether today's part fits in the hours of the day."""
        return self.extra_hours <= 0

    @property
    def slow(self) -> bool:
        """Whether the loop alone would take too long."""
        return self.needed_ml > 0 and (self.days is None or self.days > SLOW_DAYS)

    @property
    def waiting(self) -> bool:
        """Whether a dose must be measured before anything else is decided."""
        return self.mixing_ml > 0

    def as_dict(self) -> dict[str, Any]:
        """For the attributes of the entities."""
        data = asdict(self)
        for key, value in data.items():
            if isinstance(value, float):
                data[key] = round(value, 1)
        return data


def cycle_minutes(dose_minutes: float, mixing_minutes: float) -> float:
    """Pump minutes from the start of a dose to the start of the next."""
    return max(dose_minutes, 0.0) + max(mixing_minutes, 0.0) + SETTLE_MINUTES


def doses_in(
    hours: float, cycle: float, dose_minutes: float, lead_minutes: float = 0.0
) -> int:
    """Doses that can be given in some pump hours.

    ``lead_minutes`` is the flow a reading needs before the first dose. The
    last dose only needs the time of the dose itself: it mixes later.
    """
    usable = hours * 60.0 - lead_minutes
    if usable < dose_minutes or usable <= 0 or cycle <= 0:
        return 0
    return 1 + int((usable - dose_minutes) // cycle)


def hours_for(
    doses: int, cycle: float, dose_minutes: float, lead_minutes: float = 0.0
) -> float:
    """Pump hours that a number of doses take."""
    if doses <= 0:
        return 0.0
    return (lead_minutes + dose_minutes + (doses - 1) * cycle) / 60.0


def _round_up(hours: float) -> float:
    return math.ceil(max(hours, 0.0) / HOURS_STEP - 1e-9) * HOURS_STEP


def plan(
    *,
    needed_ml: float,
    dose_ml: float,
    min_dose_ml: float,
    remaining_today_ml: float,
    daily_limit_ml: float,
    dose_minutes: float,
    mixing_minutes: float,
    lead_minutes: float,
    base_hours: float,
    filtered_hours: float,
    day_hours: float,
    drift_ml_per_day: float = 0.0,
    reading_ml: float | None = None,
    mixing_ml: float = 0.0,
    dosed_today_ml: float = 0.0,
    doses_given: int = 0,
) -> Correction | None:
    """Work out a correction; None when there is nothing to dose or wait for.

    ``needed_ml`` is what is still to dose, the doses not measured yet
    (``mixing_ml``) already taken out of what the reading asks for
    (``reading_ml``). ``base_hours`` are the hours of the day before any
    chemistry extra, ``filtered_hours`` the ones already done and
    ``day_hours`` the ones a whole day gets at this rate (the extra already
    granted included).
    """
    needed_ml = max(needed_ml, 0.0)
    mixing_ml = max(mixing_ml, 0.0)
    if dose_ml <= 0 or (needed_ml <= 0 and mixing_ml <= 0):
        return None
    cycle = cycle_minutes(dose_minutes, mixing_minutes)
    today = min(needed_ml, max(remaining_today_ml, 0.0))
    if today < min_dose_ml:
        today = 0.0
    doses = math.ceil(today / dose_ml - 1e-9) if today > 0 else 0
    left = max(base_hours - filtered_hours, 0.0)
    capacity = min(doses_in(left, cycle, dose_minutes, lead_minutes) * dose_ml, today)
    needed_hours = hours_for(doses, cycle, dose_minutes, lead_minutes)
    extra = 0.0
    if doses and capacity < today:
        extra = _round_up(max(filtered_hours, 0.0) + needed_hours - base_hours)
    drift = max(drift_ml_per_day, 0.0)
    daily = min(
        doses_in(day_hours, cycle, dose_minutes, lead_minutes) * dose_ml,
        daily_limit_ml,
    )
    net = daily - drift
    days = needed_ml / net if net > 0 else None
    if needed_ml <= 0:
        days = 0.0
    return Correction(
        needed_ml=needed_ml,
        reading_ml=needed_ml if reading_ml is None else reading_ml,
        mixing_ml=mixing_ml,
        today_ml=max(dosed_today_ml, 0.0),
        doses_today=doses_given,
        allowed_today_ml=today,
        doses_left_today=doses,
        capacity_ml=capacity,
        hours_needed=needed_hours,
        hours_left=left,
        extra_hours=extra,
        drift_ml_per_day=drift,
        daily_ml=daily,
        days=days,
    )
