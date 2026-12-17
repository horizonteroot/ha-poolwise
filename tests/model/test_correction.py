"""How long a correction takes with the pump hours of a day."""

from __future__ import annotations

from custom_components.poolwise.model.correction import (
    cycle_minutes,
    doses_in,
    hours_for,
    plan,
)

# A winter day of the real pool: 2 h of filtration, doses of 300 mL at
# 60 mL/min, 45 min of mixing, a reading valid after 15 min of flow.
WINTER = {
    "dose_ml": 300.0,
    "min_dose_ml": 50.0,
    "daily_limit_ml": 1000.0,
    "dose_minutes": 5.0,
    "mixing_minutes": 45.0,
    "lead_minutes": 15.0,
    "base_hours": 2.0,
    "filtered_hours": 0.0,
    "day_hours": 2.0,
}


def test_doses_that_fit_in_some_hours() -> None:
    cycle = cycle_minutes(5.0, 45.0)
    assert cycle == 55.0
    assert doses_in(0.0, cycle, 5.0, 15.0) == 0
    assert doses_in(0.3, cycle, 5.0, 15.0) == 0  # not even the first reading
    assert doses_in(0.5, cycle, 5.0, 15.0) == 1
    assert doses_in(2.0, cycle, 5.0, 15.0) == 2
    assert doses_in(4.0, cycle, 5.0, 15.0) == 5
    assert hours_for(0, cycle, 5.0, 15.0) == 0.0
    assert round(hours_for(4, cycle, 5.0, 15.0), 2) == 3.08


def test_a_large_correction_in_winter_needs_more_hours() -> None:
    """pH 8.54 with the setpoint at 7.4: 4590 mL of acid are missing."""
    correction = plan(
        needed_ml=4590.0,
        remaining_today_ml=1000.0,
        drift_ml_per_day=200.0,
        **WINTER,
    )
    assert correction is not None
    assert correction.allowed_today_ml == 1000.0  # the daily limit
    assert correction.doses_left_today == 4
    assert correction.capacity_ml == 600.0  # two doses fit in two hours
    assert not correction.fits
    assert correction.extra_hours == 1.5
    # 600 mL a day against a drift of 200: more than eleven days.
    assert correction.daily_ml == 600.0
    assert round(correction.days or 0) == 11
    assert correction.slow


def test_with_the_extra_hours_the_days_come_down() -> None:
    correction = plan(
        needed_ml=4590.0,
        remaining_today_ml=1000.0,
        drift_ml_per_day=200.0,
        **{**WINTER, "day_hours": 4.0},
    )
    assert correction is not None
    assert correction.daily_ml == 1000.0
    assert round(correction.days or 0, 1) == 5.7


def test_a_small_correction_fits() -> None:
    correction = plan(
        needed_ml=250.0, remaining_today_ml=1000.0, drift_ml_per_day=200.0, **WINTER
    )
    assert correction is not None
    assert correction.doses_left_today == 1
    assert correction.fits and correction.extra_hours == 0.0
    assert not correction.slow


def test_the_drift_can_outrun_the_doses() -> None:
    correction = plan(
        needed_ml=4590.0, remaining_today_ml=1000.0, drift_ml_per_day=700.0, **WINTER
    )
    assert correction is not None
    assert correction.days is None
    assert correction.slow


def test_the_hours_already_filtered_count() -> None:
    """Late in the day, with the hours done, everything left is extra."""
    correction = plan(
        needed_ml=900.0,
        remaining_today_ml=400.0,
        drift_ml_per_day=0.0,
        **{**WINTER, "filtered_hours": 2.0},
    )
    assert correction is not None
    assert correction.hours_left == 0.0
    assert correction.capacity_ml == 0.0
    assert correction.doses_left_today == 2
    # 2 h done + 1.25 h for two doses - 2 h of the day, in half hours.
    assert correction.extra_hours == 1.5


def test_the_daily_limit_reached_asks_for_nothing() -> None:
    correction = plan(
        needed_ml=4590.0, remaining_today_ml=20.0, drift_ml_per_day=0.0, **WINTER
    )
    assert correction is not None
    assert correction.allowed_today_ml == 0.0
    assert correction.fits  # more hours would dose nothing today
    assert correction.slow


def test_nothing_to_dose() -> None:
    assert plan(needed_ml=0.0, remaining_today_ml=1000.0, **WINTER) is None


def test_a_dose_not_measured_yet_is_reported_and_waited_for() -> None:
    correction = plan(
        needed_ml=2290.0,
        reading_ml=4590.0,
        mixing_ml=2300.0,
        dosed_today_ml=2300.0,
        doses_given=3,
        remaining_today_ml=0.0,
        **WINTER,
    )
    assert correction is not None
    assert (correction.today_ml, correction.doses_today) == (2300.0, 3)
    assert (correction.reading_ml, correction.mixing_ml) == (4590.0, 2300.0)
    assert correction.waiting
    # The daily limit is spent: nothing more today, whatever is missing.
    assert (correction.allowed_today_ml, correction.doses_left_today) == (0.0, 0)
    assert correction.fits


def test_nothing_left_to_dose_while_a_dose_mixes_is_still_a_correction() -> None:
    correction = plan(
        needed_ml=0.0,
        reading_ml=840.0,
        mixing_ml=1000.0,
        dosed_today_ml=1000.0,
        doses_given=1,
        remaining_today_ml=0.0,
        **WINTER,
    )
    assert correction is not None
    assert correction.waiting
    assert not correction.slow
    assert correction.days == 0.0
    assert correction.fits
