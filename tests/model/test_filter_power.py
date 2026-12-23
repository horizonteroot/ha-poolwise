"""The filter in the power of the pump: one baseline for each suction."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from custom_components.poolwise.model.filter_power import (
    EVENT_CLOGGED,
    EVENT_POWER_UP,
    FILTER_CLOGGED,
    FILTER_DIRTY,
    FILTER_LEARNING,
    FILTER_OK,
    SUCTION_CLEANER,
    SUCTION_SKIMMERS,
    FilterMonitor,
    FilterSettings,
)

START = datetime(2026, 12, 20, 12, 0, tzinfo=UTC)


def _run(
    monitor: FilterMonitor,
    start: datetime,
    powers: list[float] | float,
    *,
    minutes: int = 60,
    fine: bool = False,
    stop: bool = True,
) -> tuple[datetime, list[str]]:
    """A run, one reading a minute; ``powers`` goes from the first value to
    the last in a straight line over the steady part."""
    if isinstance(powers, (int, float)):
        powers = [float(powers), float(powers)]
    first, last = powers
    events: list[str] = []
    now = start
    for minute in range(minutes + 1):
        now = start + timedelta(minutes=minute)
        share = max(minute - 5, 0) / max(minutes - 5, 1)
        # The start of the motor draws more: it must never count.
        power = first * 1.4 if minute < 2 else first + (last - first) * share
        events += monitor.feed(now, True, power, fine=fine)
    if stop:
        now += timedelta(minutes=1)
        events += monitor.feed(now, False, 0.0)
    return now, events


def _real_series(monitor: FilterMonitor) -> datetime:
    """A filter cleaned on a windy week: 531 W just cleaned, 518 to 513 W
    the day after, 506 W the next, in six hours of filtration."""
    now, _ = _run(monitor, START, [531.0, 524.0], minutes=60)
    now, _ = _run(monitor, now + timedelta(hours=20), [518.0, 513.0], minutes=180)
    now, _ = _run(monitor, now + timedelta(hours=20), [510.0, 506.0], minutes=120)
    return now


def test_the_baseline_is_the_first_stable_minutes_after_a_cleaning() -> None:
    monitor = FilterMonitor(position=SUCTION_CLEANER)
    monitor.cleaned()
    assert monitor.state == FILTER_LEARNING
    _real_series(monitor)
    # 531 W and 518 W just cleaned can never give 501 W.
    assert 518.0 <= monitor.baseline <= 532.0
    assert monitor.baseline == pytest.approx(531.0, abs=1.5)
    assert monitor.state != FILTER_LEARNING


def test_the_baseline_is_known_within_the_first_run() -> None:
    monitor = FilterMonitor()
    now = START
    for minute in range(14):
        monitor.feed(now + timedelta(minutes=minute), True, 750.0)
    assert monitor.baseline is None and monitor.state == FILTER_LEARNING
    for minute in range(14, 22):
        monitor.feed(now + timedelta(minutes=minute), True, 750.0)
    assert monitor.baseline == pytest.approx(750.0)
    assert monitor.state == FILTER_OK
    assert monitor.deviation == pytest.approx(0.0, abs=0.1)


def test_what_was_measured_before_a_cleaning_never_reaches_the_baseline() -> None:
    monitor = FilterMonitor()
    now, _ = _run(monitor, START, 450.0, minutes=40, stop=False)
    # Cleaned with the run still open (the valve was on backwash meanwhile).
    monitor.pause(now)
    monitor.cleaned()
    now, _ = _run(monitor, now + timedelta(minutes=10), 531.0, minutes=40)
    assert monitor.baseline == pytest.approx(531.0, abs=1.0)
    assert [run["position"] for run in monitor.runs] == [SUCTION_SKIMMERS]


def test_trend_and_hours_to_saturation_with_the_real_series() -> None:
    monitor = FilterMonitor(position=SUCTION_CLEANER)
    _real_series(monitor)
    assert monitor.hours == pytest.approx(6.0, abs=0.1)
    assert monitor.deviation == pytest.approx(-4.6, abs=0.6)
    trend = monitor.trend_per_hour()
    # About 25 W in six hours of filtration: 0.7 to 0.9 % an hour.
    assert trend == pytest.approx(-0.8, abs=0.2)
    left = monitor.hours_to_saturation()
    assert left is not None and 2.0 <= left <= 7.0
    # Leaves on the way: twice as fast, half the hours.
    assert monitor.hours_to_saturation(2.0) == pytest.approx(left / 2.0)
    assert monitor.state == FILTER_DIRTY


def test_no_trend_no_estimate() -> None:
    monitor = FilterMonitor()
    assert monitor.hours_to_saturation() is None
    _run(monitor, START, 750.0, minutes=40)
    assert monitor.trend_per_hour() is None
    assert monitor.hours_to_saturation() is None
    # A filter that is not loading up has no hours left to count.
    now = START + timedelta(hours=2)
    for _ in range(4):
        now, _ = _run(monitor, now + timedelta(hours=20), 750.0, minutes=90)
    assert monitor.trend_per_hour() == pytest.approx(0.0, abs=0.01)
    assert monitor.hours_to_saturation() is None


def test_a_change_of_position_is_not_a_dirty_filter() -> None:
    monitor = FilterMonitor()
    now = START
    for _ in range(3):
        now, _ = _run(monitor, now + timedelta(hours=20), 750.0, minutes=40)
    assert monitor.state == FILTER_OK
    # The cleaner moves less water: 12 % less power.
    monitor.set_position(now, SUCTION_CLEANER)
    assert monitor.state == FILTER_LEARNING
    assert monitor.deviation is None
    events: list[str] = []
    for _ in range(4):
        now, new = _run(monitor, now + timedelta(hours=20), 660.0, minutes=40)
        events += new
    assert events == []
    assert monitor.state == FILTER_OK
    assert monitor.baselines[SUCTION_CLEANER]["value"] == pytest.approx(660.0, abs=1)
    assert monitor.baselines[SUCTION_SKIMMERS]["value"] == pytest.approx(750.0, abs=1)
    # Back to the skimmers: its own baseline is still there.
    monitor.set_position(now, SUCTION_SKIMMERS)
    assert monitor.baseline == pytest.approx(750.0, abs=1)
    now, new = _run(monitor, now + timedelta(hours=1), 750.0, minutes=40)
    assert new == [] and monitor.state == FILTER_OK


def test_a_position_first_used_with_a_dirty_filter() -> None:
    monitor = FilterMonitor()
    now, _ = _run(monitor, START, 750.0, minutes=40)
    now, _ = _run(monitor, now + timedelta(hours=20), 705.0, minutes=40)
    assert monitor.deviation == pytest.approx(-6.0, abs=0.3)
    monitor.set_position(now, SUCTION_CLEANER)
    now, _ = _run(monitor, now + timedelta(hours=1), 620.0, minutes=40)
    # 620 W with a filter that had lost 6 %: clean it would be about 660 W.
    assert monitor.baseline == pytest.approx(660.0, abs=3.0)
    assert monitor.deviation == pytest.approx(-6.0, abs=0.5)


def test_a_cleaning_starts_every_position_again() -> None:
    monitor = FilterMonitor()
    now, _ = _run(monitor, START, 750.0, minutes=40)
    monitor.set_position(now, SUCTION_CLEANER)
    now, _ = _run(monitor, now + timedelta(hours=1), 660.0, minutes=40)
    monitor.cleaned()
    assert monitor.baselines == {}
    assert monitor.relearn == {SUCTION_SKIMMERS, SUCTION_CLEANER}
    assert monitor.hours == 0.0
    now, _ = _run(monitor, now + timedelta(hours=1), 670.0, minutes=40)
    assert monitor.baseline == pytest.approx(670.0, abs=1)
    assert monitor.relearn == {SUCTION_SKIMMERS}


def test_a_filter_that_loads_up_within_one_run() -> None:
    monitor = FilterMonitor(position=SUCTION_CLEANER)
    now, _ = _run(monitor, START, 531.0, minutes=30)
    # Ten percent down in one long run: told the usual way after an hour...
    now, events = _run(
        monitor, now + timedelta(hours=1), [531.0, 478.0], minutes=30, stop=False
    )
    start = now
    for minute in range(1, 45):
        events += monitor.feed(start + timedelta(minutes=minute), True, 478.0)
    assert EVENT_CLOGGED not in events
    for minute in range(45, 80):
        events += monitor.feed(start + timedelta(minutes=minute), True, 478.0)
    assert events.count(EVENT_CLOGGED) == 1
    assert monitor.state == FILTER_CLOGGED
    assert monitor.hours_to_saturation() == 0.0


def test_watched_closely_it_is_told_sooner() -> None:
    monitor = FilterMonitor(position=SUCTION_CLEANER)
    now, _ = _run(monitor, START, 531.0, minutes=30)
    now, events = _run(
        monitor,
        now + timedelta(hours=1),
        [531.0, 478.0],
        minutes=30,
        stop=False,
        fine=True,
    )
    for minute in range(1, 30):
        events += monitor.feed(now + timedelta(minutes=minute), True, 478.0, fine=True)
    assert events.count(EVENT_CLOGGED) == 1


def test_everything_survives_a_restart() -> None:
    monitor = FilterMonitor(position=SUCTION_CLEANER)
    _real_series(monitor)
    restored = FilterMonitor()
    restored.load(monitor.as_dict())
    assert restored.position == SUCTION_CLEANER
    assert restored.baseline == monitor.baseline
    assert restored.trend_per_hour() == pytest.approx(monitor.trend_per_hour())
    assert restored.hours_to_saturation() == pytest.approx(
        monitor.hours_to_saturation()
    )


def test_the_baseline_of_an_older_version_is_learned_again() -> None:
    monitor = FilterMonitor()
    monitor.load(
        {
            "baseline": 501.0,
            "baseline_runs": 2,
            "runs": [{"at": START.isoformat(), "mean": 489.0, "samples": 50}],
            "no_flow": False,
            "high_power": False,
            "notified": [],
        }
    )
    assert monitor.baseline is None
    assert monitor.runs == []
    assert monitor.state == FILTER_LEARNING


# --- cleaned without telling ------------------------------------------------
def _loaded(monitor: FilterMonitor) -> datetime:
    """A filter that was cleaned and has loaded up since: 520 W to 498 W."""
    now, _ = _run(monitor, START, [520.0, 516.0], minutes=120)
    now, _ = _run(monitor, now + timedelta(hours=20), [514.0, 506.0], minutes=180)
    now, events = _run(monitor, now + timedelta(hours=20), [505.0, 498.0], minutes=180)
    assert EVENT_POWER_UP not in events
    return now


def test_a_clear_rise_after_a_stop_asks_whether_it_was_cleaned() -> None:
    monitor = FilterMonitor(position=SUCTION_CLEANER)
    stopped = _loaded(monitor)
    start = stopped + timedelta(hours=20)
    # Someone washed the filter while the pump was stopped: 498 W to 524 W.
    now, events = _run(monitor, start, [524.0, 522.0], minutes=60, stop=False)
    assert events == [EVENT_POWER_UP]
    up = monitor.power_up
    assert up["at"] == start.isoformat()  # when the pump started
    assert up["percent"] == pytest.approx(5.2, abs=0.4)
    assert up["before"] == pytest.approx(498.0, abs=1.5)
    assert up["after"] == pytest.approx(524.0, abs=1.5)
    assert up["position"] == SUCTION_CLEANER
    # Once for that run.
    _, events = _run(monitor, now + timedelta(minutes=1), 522.0, minutes=30)
    assert EVENT_POWER_UP not in events


def test_a_small_rise_or_another_position_does_not_ask() -> None:
    # 2 % over the run before: the noise of two days.
    monitor = FilterMonitor(position=SUCTION_CLEANER)
    stopped = _loaded(monitor)
    _, events = _run(monitor, stopped + timedelta(hours=20), 508.0, minutes=60)
    assert EVENT_POWER_UP not in events
    assert monitor.power_up is None

    # The valves were moved during the stop: another flow, nothing to compare.
    monitor = FilterMonitor(position=SUCTION_CLEANER)
    stopped = _loaded(monitor)
    monitor.set_position(stopped + timedelta(hours=1), SUCTION_SKIMMERS)
    _, events = _run(monitor, stopped + timedelta(hours=20), 560.0, minutes=60)
    assert EVENT_POWER_UP not in events

    # Moved while the pump runs: the same.
    monitor = FilterMonitor(position=SUCTION_CLEANER)
    stopped = _loaded(monitor)
    start = stopped + timedelta(hours=20)
    now, _ = _run(monitor, start, 499.0, minutes=30, stop=False)
    monitor.set_position(now, SUCTION_SKIMMERS)
    _, events = _run(monitor, now + timedelta(minutes=1), 560.0, minutes=60)
    assert EVENT_POWER_UP not in events

    # And with the option at zero nobody is asked.
    monitor = FilterMonitor(FilterSettings(cleaned_rise=0.0), SUCTION_CLEANER)
    stopped = _loaded(monitor)
    _, events = _run(monitor, stopped + timedelta(hours=20), 530.0, minutes=60)
    assert EVENT_POWER_UP not in events


def test_a_pause_is_not_a_stop() -> None:
    """The cleaning mode ends a run with the pump on: what comes next did
    not start after a stop."""
    monitor = FilterMonitor(position=SUCTION_CLEANER)
    stopped = _loaded(monitor)
    start = stopped + timedelta(hours=20)
    now, _ = _run(monitor, start, 499.0, minutes=30, stop=False)
    monitor.pause(now + timedelta(minutes=1))
    _, events = _run(monitor, now + timedelta(minutes=10), 530.0, minutes=60)
    assert EVENT_POWER_UP not in events


def test_cleaned_then_keeps_what_was_measured_since() -> None:
    """Told a day late that the filter was washed during that stop: the
    baseline is the first stable minutes of the runs since, not what comes
    after the answer."""
    monitor = FilterMonitor(position=SUCTION_CLEANER)
    stopped = _loaded(monitor)
    start = stopped + timedelta(hours=20)
    now, _ = _run(monitor, start, [524.0, 521.0], minutes=120)
    hours_before = monitor.hours
    assert hours_before == pytest.approx(10.0, abs=0.3)
    now, _ = _run(monitor, now + timedelta(hours=20), [520.0, 517.0], minutes=120)

    monitor.cleaned(datetime.fromisoformat(monitor.power_up["at"]))
    assert monitor.power_up is None
    assert monitor.hours == pytest.approx(4.0, abs=0.2)  # the two runs since
    assert len(monitor.runs) == 2
    assert monitor.baseline == pytest.approx(522.0, abs=1.5)  # 524 and 520
    assert monitor.baseline_runs == 2
    assert monitor.state == FILTER_OK
    assert monitor.deviation == pytest.approx(-1.0, abs=0.6)
    # Its points start again at the cleaning.
    assert monitor.points[0]["hours"] < 1.0
    assert all(point["hours"] <= 4.1 for point in monitor.points)


def test_cleaned_then_with_the_run_under_way() -> None:
    monitor = FilterMonitor(position=SUCTION_CLEANER)
    stopped = _loaded(monitor)
    start = stopped + timedelta(hours=20)
    _, events = _run(monitor, start, [524.0, 522.0], minutes=40, stop=False)
    assert events == [EVENT_POWER_UP]
    monitor.cleaned(datetime.fromisoformat(monitor.power_up["at"]))
    # The run goes on, and its first stable minutes are the baseline.
    assert monitor.baseline == pytest.approx(524.0, abs=1.0)
    assert monitor.runs == []
    assert monitor.hours == pytest.approx(40 / 60, abs=0.05)
    assert monitor.deviation == pytest.approx(-0.3, abs=0.4)
    # Cleaned now, with no time: what the run measured is thrown away.
    monitor.cleaned()
    assert monitor.baseline is None
    assert monitor.hours == 0.0
    assert monitor.state == FILTER_LEARNING


def test_only_the_basket_keeps_the_baseline_and_restarts_the_trend() -> None:
    monitor = FilterMonitor(position=SUCTION_CLEANER)
    stopped = _loaded(monitor)
    baseline, hours = monitor.baseline, monitor.hours
    assert monitor.trend_per_hour() < -0.3
    start = stopped + timedelta(hours=20)
    _run(monitor, start, [520.0, 519.0], minutes=60, stop=False)
    monitor.basket_cleaned(datetime.fromisoformat(monitor.power_up["at"]))
    assert monitor.power_up is None
    assert monitor.baseline == baseline  # the filter is the same
    assert monitor.hours == pytest.approx(hours + 1.0, abs=0.1)  # and its hours
    assert len(monitor.runs) == 3
    # The trend no longer draws a line through the fall of before.
    assert all(datetime.fromisoformat(p["at"]) > start for p in monitor.points)
    assert monitor.trend_per_hour() is None
