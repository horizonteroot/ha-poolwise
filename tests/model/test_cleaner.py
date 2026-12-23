"""The pool cleaner in the power of the pump, and what the wind teaches."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from custom_components.poolwise.model.cleaner import (
    EVENT_AIR,
    EVENT_AIR_OVER,
    EVENT_RECOVERED,
    EVENT_STUCK,
    AirDetector,
    Fouling,
    StepDetector,
)

START = datetime(2026, 12, 22, 10, 0, tzinfo=UTC)


def _feed(detector, start: datetime, values: list[float], seconds: int = 60):
    events = []
    now = start
    for index, value in enumerate(values):
        now = start + timedelta(seconds=index * seconds)
        event = detector.feed(now, value)
        if event is not None:
            events.append(event)
    return now + timedelta(seconds=seconds), events


def test_a_step_that_stays_is_a_blocked_cleaner() -> None:
    step = StepDetector(drop=5.0, hold_minutes=5.0)
    now, events = _feed(step, START, [520.0] * 15)
    assert events == [] and step.level == pytest.approx(520.0)
    # Seven percent down from one minute to the next.
    now, events = _feed(step, now, [484.0] * 4)
    assert events == [] and not step.stuck  # not for long enough yet
    now, events = _feed(step, now, [484.0] * 3)
    assert events == [EVENT_STUCK]
    assert step.stuck and step.fall == pytest.approx(6.9, abs=0.2)
    # It is said once, however long it lasts.
    now, events = _feed(step, now, [483.0] * 30)
    assert events == []
    # Cleared of leaves: the power comes back and the matter closes itself.
    now, events = _feed(step, now, [519.0] * 4)
    assert events == [EVENT_RECOVERED]
    assert not step.stuck and step.fall is None


def test_a_dip_that_does_not_last_is_nothing() -> None:
    step = StepDetector(drop=5.0, hold_minutes=5.0)
    now, _ = _feed(step, START, [520.0] * 15)
    now, events = _feed(step, now, [480.0] * 3 + [520.0] * 10)
    assert events == [] and not step.stuck


def test_the_slow_fall_of_a_filter_is_not_a_step() -> None:
    step = StepDetector(drop=5.0, hold_minutes=5.0)
    # Ten percent down in six hours: the filter, not the cleaner.
    values = [531.0 - 53.0 * minute / 360.0 for minute in range(361)]
    _, events = _feed(step, START, values)
    assert events == [] and not step.stuck
    assert step.level == pytest.approx(478.0, abs=2.0)


def test_a_step_is_seen_across_a_stop_of_the_pump() -> None:
    step = StepDetector(drop=5.0, hold_minutes=5.0)
    now, _ = _feed(step, START, [520.0] * 15)
    step.new_run()
    # The next run starts lower: leaves got in while the pump was stopped.
    now, events = _feed(step, now + timedelta(hours=18), [486.0] * 7)
    assert events == [EVENT_STUCK]
    restored = StepDetector(drop=5.0, hold_minutes=5.0)
    restored.load(step.as_dict())
    assert restored.stuck and restored.level == pytest.approx(520.0)
    _, events = _feed(restored, now, [521.0] * 4)
    assert events == [EVENT_RECOVERED]


def test_swings_of_the_power_are_air_in_the_line() -> None:
    air = AirDetector(swing=10.0, window_minutes=5.0)
    now, events = _feed(air, START, [520.0] * 20, seconds=30)
    assert events == [] and not air.air
    # The hose out of the water: up and down by 20 %.
    swings = [520.0, 430.0, 530.0, 440.0, 515.0, 425.0, 525.0, 435.0, 520.0, 430.0]
    now, events = _feed(air, now, swings, seconds=30)
    assert events == [EVENT_AIR]
    assert air.air and air.spread >= 15.0
    now, events = _feed(air, now, swings, seconds=30)
    assert events == []  # once
    now, events = _feed(air, now, [520.0] * 14, seconds=30)
    assert events == [EVENT_AIR_OVER]
    assert not air.air


def test_one_step_is_not_air() -> None:
    air = AirDetector(swing=10.0, window_minutes=5.0)
    _, events = _feed(air, START, [520.0] * 10 + [450.0] * 20, seconds=30)
    assert events == [] and not air.air


def test_noise_is_not_air() -> None:
    air = AirDetector(swing=10.0, window_minutes=5.0)
    values = [520.0 * (1.02 if index % 2 else 0.98) for index in range(40)]
    _, events = _feed(air, START, values, seconds=30)
    assert events == [] and not air.air


def test_the_filter_loads_up_faster_after_wind() -> None:
    fouling = Fouling()
    assert fouling.ratio() is None
    for day in range(4):
        fouling.add(f"2026-12-0{day + 1}", 0.4, 2.0, False, None)
    assert fouling.pace(False) == pytest.approx(0.2)
    assert fouling.ratio() is None  # nothing known of windy days yet
    fouling.add("2026-12-20", 1.5, 2.0, True, 46.0)
    fouling.add("2026-12-21", 1.7, 2.0, True, 41.0)
    assert fouling.pace(True) == pytest.approx(0.8)
    assert fouling.ratio() == pytest.approx(4.0)
    assert fouling.days[-1] == {
        "day": "2026-12-21",
        "windy": True,
        "gust": 41.0,
        "drop": 1.7,
        "hours": 2.0,
    }
    restored = Fouling()
    restored.load(fouling.as_dict())
    assert restored.ratio() == pytest.approx(4.0)
    assert len(restored.days) == 6


def test_wind_never_makes_the_estimate_longer() -> None:
    fouling = Fouling()
    fouling.add("2026-12-01", 2.0, 4.0, False, None)
    fouling.add("2026-12-02", 1.0, 4.0, True, 40.0)
    assert fouling.ratio() == 1.0
