"""Filtration hours from the water temperature."""

from __future__ import annotations

from dataclasses import replace
from datetime import UTC, date, datetime, time, timedelta

import pytest

from custom_components.poolwise.model.filtration import (
    REASON_AWAY,
    REASON_CHEMISTRY,
    REASON_FALLBACK,
    REASON_MAXIMUM,
    REASON_MINIMUM,
    REASON_SMART,
    REASON_TEMPERATURE,
    REASON_WINTER,
    DailyTarget,
    FiltrationSettings,
    RuntimeCounter,
    WaterTemperature,
    basic_hours,
    deadline_datetime,
    filtration_day,
)

SETTINGS = FiltrationSettings()
T0 = datetime(2026, 7, 1, 10, 0, tzinfo=UTC)
DAY = date(2026, 7, 1)


@pytest.mark.parametrize(
    ("temperature", "hours", "reason"),
    [
        (8.0, 2.0, REASON_WINTER),
        (14.9, 2.0, REASON_WINTER),
        (15.0, 7.5, REASON_TEMPERATURE),
        (18.0, 9.0, REASON_TEMPERATURE),
        (21.0, 10.5, REASON_TEMPERATURE),
        (22.4, 11.0, REASON_TEMPERATURE),
        (23.6, 12.0, REASON_MAXIMUM),
        (24.0, 12.0, REASON_MAXIMUM),
        (30.0, 12.0, REASON_MAXIMUM),
    ],
)
def test_temperature_to_hours(temperature: float, hours: float, reason: str) -> None:
    assert basic_hours(temperature, SETTINGS) == (hours, reason)


def test_minimum_hours_and_divisor() -> None:
    settings = FiltrationSettings(divisor=4.0, min_hours=5.0, winter_temperature=10.0)
    assert basic_hours(16.0, settings) == (5.0, REASON_MINIMUM)
    assert basic_hours(28.0, settings) == (7.0, REASON_TEMPERATURE)


def test_reading_with_the_pump_stopped_is_ignored() -> None:
    water = WaterTemperature()
    min_run = timedelta(minutes=10)
    assert not water.update(T0, 31.0, None, min_run)
    assert water.value is None


def test_reading_needs_the_pump_running_long_enough() -> None:
    water = WaterTemperature()
    min_run = timedelta(minutes=10)
    assert not water.update(T0, 31.0, T0 - timedelta(minutes=9), min_run)
    assert water.value is None
    assert water.update(T0, 24.5, T0 - timedelta(minutes=10), min_run)
    assert water.value == 24.5
    assert water.measured_at == T0
    # The pump stops: the pipe warms up, the last valid reading is kept.
    assert not water.update(T0 + timedelta(hours=1), 35.0, None, min_run)
    assert water.value == 24.5


def test_reading_goes_stale() -> None:
    water = WaterTemperature()
    max_age = timedelta(hours=48)
    assert water.is_stale(T0, max_age)
    water.update(T0, 24.0, T0 - timedelta(hours=1), timedelta(minutes=10))
    assert not water.is_stale(T0 + timedelta(hours=48), max_age)
    assert water.is_stale(T0 + timedelta(hours=48, seconds=1), max_age)


def test_state_survives_a_restart() -> None:
    water = WaterTemperature()
    water.update(T0, 24.0, T0 - timedelta(hours=1), timedelta(minutes=10))
    restored = WaterTemperature.from_dict(water.as_dict())
    assert restored == water
    target = DailyTarget()
    target.freeze(DAY, 20.0, False, SETTINGS)
    assert DailyTarget.from_dict(target.as_dict()) == target


def test_hours_are_frozen_for_the_day() -> None:
    target = DailyTarget()
    assert target.needs_recalculation(DAY, 20.0, False, False, SETTINGS)
    target.freeze(DAY, 20.0, False, SETTINGS)
    assert (target.guaranteed, target.maximum) == (10.0, 12.0)
    # Small changes do not move the hours.
    assert not target.needs_recalculation(DAY, 21.9, False, False, SETTINGS)
    assert not target.needs_recalculation(DAY, 18.1, False, False, SETTINGS)
    # A jump of 2 °C does, and so does a new day.
    assert target.needs_recalculation(DAY, 22.0, False, False, SETTINGS)
    assert target.needs_recalculation(DAY, 18.0, False, False, SETTINGS)
    assert target.needs_recalculation(
        DAY + timedelta(days=1), 20.0, False, False, SETTINGS
    )


def test_stale_temperature_uses_the_fallback() -> None:
    target = DailyTarget()
    target.freeze(DAY, None, False, SETTINGS)
    assert (target.guaranteed, target.reason) == (6.0, REASON_FALLBACK)
    # Still stale: nothing to recalculate. A valid reading recalculates.
    assert not target.needs_recalculation(DAY, None, False, False, SETTINGS)
    assert target.needs_recalculation(DAY, 20.0, False, False, SETTINGS)


def test_reading_going_stale_during_the_day_keeps_the_hours() -> None:
    target = DailyTarget()
    target.freeze(DAY, 20.0, False, SETTINGS)
    assert not target.needs_recalculation(DAY, None, False, False, SETTINGS)


def test_away_hours() -> None:
    target = DailyTarget()
    target.freeze(DAY, 26.0, True, SETTINGS)
    assert (target.guaranteed, target.maximum) == (2.0, 2.0)
    assert target.reason == REASON_AWAY
    assert target.needs_recalculation(DAY, 26.0, False, False, SETTINGS)


def test_smart_hours_stay_within_the_limits() -> None:
    target = DailyTarget()
    target.freeze(DAY, 22.0, False, SETTINGS, smart_hours=8.3)
    assert (target.guaranteed, target.reason) == (8.5, REASON_SMART)
    target.freeze(DAY, 22.0, False, SETTINGS, smart_hours=0.5)
    assert target.guaranteed == SETTINGS.min_hours
    target.freeze(DAY, 22.0, False, SETTINGS, smart_hours=30)
    assert target.guaranteed == SETTINGS.max_hours


def test_chemistry_asks_for_more_circulation() -> None:
    target = DailyTarget()
    target.freeze(DAY, 16.0, False, SETTINGS)
    assert target.guaranteed == 8.0
    # Hours still pending: nothing to add.
    assert not target.request_circulation(5.0, SETTINGS)
    assert target.request_circulation(8.0, SETTINGS)
    assert (target.guaranteed, target.reason) == (9.0, REASON_CHEMISTRY)
    assert not target.request_circulation(8.5, SETTINGS)
    assert target.request_circulation(9.2, SETTINGS)
    # Never over the extra hours chemistry may add in a day (2 by default).
    assert target.guaranteed == 10.0
    for done in (10.0, 11.5, 12.0, 12.5):
        assert not target.request_circulation(done, SETTINGS)
    assert target.guaranteed == 10.0
    # With a larger allowance, never above the maximum hours either.
    generous = replace(SETTINGS, chemistry_max_extra_hours=12.0)
    for done in (10.0, 11.5, 12.0, 12.5):
        target.request_circulation(done, generous)
    assert target.guaranteed == SETTINGS.max_hours
    # A new day starts clean.
    target.freeze(DAY + timedelta(days=1), 16.0, False, SETTINGS)
    assert (target.guaranteed, target.reason) == (8.0, REASON_TEMPERATURE)


def test_filtration_day_and_deadline() -> None:
    assert filtration_day(datetime(2026, 7, 2, 0, 30), time(0, 0)) == date(2026, 7, 2)
    assert filtration_day(datetime(2026, 7, 2, 5, 0), time(6, 0)) == date(2026, 7, 1)
    assert deadline_datetime(DAY, time(0, 0), time(17, 0), UTC) == datetime(
        2026, 7, 1, 17, 0, tzinfo=UTC
    )
    # A deadline before the day start belongs to the next calendar day.
    assert deadline_datetime(DAY, time(18, 0), time(9, 0), UTC) == datetime(
        2026, 7, 2, 9, 0, tzinfo=UTC
    )


def test_runtime_counts_only_while_running() -> None:
    runtime = RuntimeCounter()
    runtime.update(T0, DAY, True)
    runtime.update(T0 + timedelta(minutes=5), DAY, True)
    runtime.update(T0 + timedelta(minutes=10), DAY, False)
    runtime.update(T0 + timedelta(minutes=15), DAY, False)
    assert runtime.hours == pytest.approx(10 / 60)


def test_runtime_ignores_gaps_and_rolls_over() -> None:
    runtime = RuntimeCounter()
    runtime.update(T0, DAY, True)
    # Home Assistant was down for two hours: not counted.
    runtime.update(T0 + timedelta(hours=2), DAY, True)
    assert runtime.hours == 0
    runtime.update(T0 + timedelta(hours=2, minutes=6), DAY, True)
    assert runtime.hours == pytest.approx(0.1)
    restored = RuntimeCounter.from_dict(runtime.as_dict())
    restored.update(T0 + timedelta(hours=2, minutes=12), DAY + timedelta(days=1), True)
    assert restored.hours == 0
    assert restored.history == {"2026-07-01": 0.2}


def test_a_correction_that_does_not_fit_asks_for_hours_at_once() -> None:
    target = DailyTarget()
    target.freeze(DAY, 13.4, False, SETTINGS)
    assert (target.guaranteed, target.maximum) == (2.0, 4.0)
    # Nothing filtered yet: the hours are added now, not when the day is done.
    assert target.request_chemistry(1.9, SETTINGS)
    assert (target.guaranteed, target.reason) == (4.0, REASON_CHEMISTRY)
    assert target.maximum == 6.0
    # Never lowered during the day, never over the allowance.
    assert not target.request_chemistry(0.5, SETTINGS)
    assert not target.request_chemistry(9.0, SETTINGS)
    assert target.guaranteed == 4.0
    target.freeze(DAY + timedelta(days=1), 13.4, False, SETTINGS)
    assert target.guaranteed == 2.0


def test_chemistry_hours_only_with_surplus() -> None:
    settings = replace(SETTINGS, chemistry_grid=False)
    target = DailyTarget()
    target.freeze(DAY, 13.4, False, settings)
    assert target.request_chemistry(1.5, settings)
    # The guaranteed hours stay: the extra is only offered with surplus.
    assert (target.guaranteed, target.reason) == (2.0, REASON_WINTER)
    assert target.maximum == 5.5


def test_no_chemistry_hours_when_the_allowance_is_zero() -> None:
    settings = replace(SETTINGS, chemistry_max_extra_hours=0.0)
    target = DailyTarget()
    target.freeze(DAY, 13.4, False, settings)
    assert not target.request_chemistry(2.0, settings)
    assert not target.request_circulation(2.0, settings)
    assert (target.guaranteed, target.maximum) == (2.0, 4.0)


# --- the chemistry extra and the deadline ------------------------------------


def test_urgency_late_in_the_day_guarantees_only_what_fits() -> None:
    """A real day: winter rule of 2 h, deadline at 17:00, urgency at 15:37.

    2 h were filtered and 1.38 h were left: the 1.5 h the chemistry asked
    for did not fit. Raising the guaranteed hours to 3.5 made the day end
    unmet with 3.38 h, the pump having run all the time that was left.
    """
    target = DailyTarget()
    target.freeze(DAY, 13.4, False, SETTINGS)
    assert (target.guaranteed, target.maximum) == (2.0, 4.0)
    assert target.request_chemistry(1.5, SETTINGS, filtered=1.99, hours_left=1.38)
    # 1 h fits before the deadline (with a margin); 0.5 h goes to the maximum.
    assert (target.guaranteed, target.reason) == (3.0, REASON_CHEMISTRY)
    assert (target.chemistry_guaranteed, target.chemistry_to_maximum) == (1.0, 0.5)
    assert target.maximum == 5.5
    # The pump runs to the deadline: the day is met.
    assert target.guaranteed <= 3.38
    # After the deadline the chemistry still needs flow: only the maximum grows.
    assert target.request_circulation(3.38, SETTINGS, hours_left=-0.12)
    assert target.guaranteed == 3.0
    assert (target.chemistry_guaranteed, target.chemistry_to_maximum) == (1.0, 1.0)
    assert target.maximum == 6.0


def test_urgency_in_the_morning_raises_the_guaranteed_hours() -> None:
    target = DailyTarget()
    target.freeze(DAY, 13.4, False, SETTINGS)
    assert target.request_chemistry(1.5, SETTINGS, filtered=0.0, hours_left=8.0)
    assert (target.guaranteed, target.reason) == (3.5, REASON_CHEMISTRY)
    assert (target.chemistry_guaranteed, target.chemistry_to_maximum) == (1.5, 0.0)
    assert target.maximum == 5.5
    # Fixed with time ahead: it stays, even if the afternoon goes by.
    assert not target.request_chemistry(1.5, SETTINGS, filtered=0.5, hours_left=1.0)
    assert target.guaranteed == 3.5


def test_urgency_after_the_deadline_only_raises_the_maximum() -> None:
    target = DailyTarget()
    target.freeze(DAY, 13.4, False, SETTINGS)
    assert target.request_chemistry(1.5, SETTINGS, filtered=2.6, hours_left=-0.5)
    assert (target.guaranteed, target.reason) == (2.0, REASON_WINTER)
    assert (target.chemistry_guaranteed, target.chemistry_to_maximum) == (0.0, 1.5)
    assert target.maximum == 5.5


def test_urgency_with_no_room_left_never_lowers_the_rule() -> None:
    target = DailyTarget()
    target.freeze(DAY, 13.4, False, SETTINGS)
    # Half an hour filtered and half an hour left: not even the rule fits.
    assert target.request_chemistry(2.0, SETTINGS, filtered=0.5, hours_left=0.5)
    assert (target.guaranteed, target.reason) == (2.0, REASON_WINTER)
    assert target.maximum == 6.0


def test_hours_already_filtered_count_as_fitting() -> None:
    target = DailyTarget()
    target.freeze(DAY, 13.4, False, SETTINGS)
    # 3.2 h done with sun and ten minutes left: 1 h of the extra is done.
    assert target.request_chemistry(1.5, SETTINGS, filtered=3.2, hours_left=0.17)
    assert target.guaranteed == 3.0
    assert target.chemistry_to_maximum == 0.5


def test_a_later_bigger_urgency_keeps_what_was_guaranteed() -> None:
    target = DailyTarget()
    target.freeze(DAY, 13.4, False, SETTINGS)
    assert target.request_chemistry(1.0, SETTINGS, filtered=0.0, hours_left=6.0)
    assert target.guaranteed == 3.0
    assert target.request_chemistry(2.0, SETTINGS, filtered=2.0, hours_left=0.5)
    assert target.guaranteed == 3.0  # not lowered, not raised over what fits
    assert target.maximum == 6.0


def test_target_saved_by_an_older_version_keeps_its_guaranteed_hours() -> None:
    target = DailyTarget()
    target.freeze(DAY, 13.4, False, SETTINGS)
    target.request_chemistry(1.5, SETTINGS)
    saved = target.as_dict()
    del saved["chemistry_fit"]
    restored = DailyTarget.from_dict(saved)
    restored._apply(SETTINGS)
    assert (restored.guaranteed, restored.maximum) == (3.5, 5.5)
    assert restored.chemistry_fit == 1.5
