"""Product bottles."""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta

import pytest

from custom_components.poolwise.model.bottles import (
    DECISION_CAPPED,
    DECISION_REBASE,
    DECISION_RESTART,
    REASON_DAYS,
    REASON_PERCENT,
    Bottle,
    FlowRate,
)

TODAY = date(2026, 7, 10)
NOW = datetime(2026, 7, 10, 15, 0, tzinfo=UTC)


def test_increments_of_the_counter() -> None:
    bottle = Bottle(capacity_ml=20000)
    assert bottle.update(1000, TODAY) == 0  # first reading: only a reference
    assert bottle.update(1150, TODAY) == 150
    assert bottle.update(1150, TODAY) == 0
    assert bottle.consumed_ml == 150
    assert bottle.remaining_ml == 19850


def test_counter_restart() -> None:
    bottle = Bottle(capacity_ml=20000)
    bottle.update(5000, TODAY)
    bottle.update(5200, TODAY)
    # The controller restarts: the counter goes back to zero and grows again.
    assert bottle.update(0, TODAY) == 0
    assert bottle.update(120, TODAY) == 120
    assert bottle.consumed_ml == 320
    # It restarted and dosed before the next reading.
    bottle.update(900, TODAY)
    assert bottle.update(80, TODAY) == 80
    assert bottle.consumed_ml == 1180


def test_unavailable_counter_is_ignored() -> None:
    bottle = Bottle(capacity_ml=20000)
    bottle.update(5000, TODAY)
    assert bottle.update(None, TODAY) == 0
    assert bottle.update(5100, TODAY) == 100


def test_migration_of_the_current_consumption() -> None:
    bottle = Bottle(capacity_ml=20000)
    bottle.replace(TODAY, 18617)
    assert bottle.remaining_ml == 1383
    assert bottle.remaining_percent == pytest.approx(6.915)
    assert bottle.is_low(TODAY, 10, 7)
    # The migrated volume is not part of the daily average.
    assert bottle.daily_average(TODAY) is None
    assert bottle.days_remaining(TODAY) is None


def test_days_remaining() -> None:
    bottle = Bottle(capacity_ml=20000)
    bottle.update(0, TODAY - timedelta(days=9))
    counter = 0
    for offset in range(9, -1, -1):
        counter += 400
        bottle.update(counter, TODAY - timedelta(days=offset))
    assert bottle.daily_average(TODAY) == pytest.approx(400)
    assert bottle.days_remaining(TODAY) == pytest.approx(16000 / 400)
    assert not bottle.is_low(TODAY, 10, 7)
    assert bottle.is_low(TODAY, 10, 45)


def test_average_uses_the_last_fourteen_days() -> None:
    bottle = Bottle(capacity_ml=20000)
    bottle.daily = {
        (TODAY - timedelta(days=20)).isoformat(): 5000.0,
        (TODAY - timedelta(days=13)).isoformat(): 700.0,
        TODAY.isoformat(): 700.0,
    }
    assert bottle.daily_average(TODAY) == pytest.approx(100)


def test_new_bottle_and_restore() -> None:
    bottle = Bottle(capacity_ml=20000)
    bottle.update(0, TODAY)
    bottle.update(20500, TODAY)
    assert bottle.empty
    assert bottle.remaining_ml == 0
    bottle.low_notified = bottle.empty_notified = True
    bottle.replace(TODAY)
    assert bottle.remaining_ml == 20000
    assert not bottle.low_notified
    assert not bottle.empty_notified
    assert bottle.total_ml == 20500
    assert Bottle.from_dict(bottle.as_dict(), 20000) == bottle


def _at(seconds: float) -> datetime:
    return NOW + timedelta(seconds=seconds)


def test_restart_of_the_controller_counts_what_was_dosed_after() -> None:
    bottle = Bottle(capacity_ml=20000)
    bottle.update(5000, TODAY, _at(0))
    # The controller restarts and the counter is back at about zero.
    assert bottle.update(0.4, TODAY, _at(60)) == pytest.approx(0.4)
    assert bottle.update(35.0, TODAY, _at(120)) == pytest.approx(34.6)
    assert bottle.consumed_ml == pytest.approx(35.0)
    assert [jump["decision"] for jump in bottle.jumps] == [DECISION_RESTART]
    assert bottle.jumps[0]["previous"] == 5000
    assert bottle.jumps[0]["new"] == 0.4
    assert bottle.jumps[0]["at"] == _at(60).isoformat()


def test_partial_drop_of_the_counter_is_not_a_restart() -> None:
    """Seen on a real doser: 800.0, then 729.65 and growing 14.3 mL per 10 s."""
    bottle = Bottle(capacity_ml=20000)
    bottle.update(800.0, TODAY, _at(0))
    # The first reading of the new dose: far more than ten seconds can dose.
    assert bottle.update(729.65, TODAY, _at(10)) == 0
    counter = 729.65
    for step in range(1, 26):
        counter += 14.3
        bottle.update(counter, TODAY, _at(10 + 10 * step))
    # Only what was dosed after the jump is counted: 25 x 14.3 mL.
    assert bottle.consumed_ml == pytest.approx(357.5)
    assert len(bottle.jumps) == 1
    jump = bottle.jumps[0]
    assert jump["decision"] == DECISION_REBASE
    assert (jump["previous"], jump["new"], jump["counted"]) == (800.0, 729.65, 0.0)


def test_several_drops_in_one_day() -> None:
    bottle = Bottle(capacity_ml=20000)
    bottle.update(800.0, TODAY, _at(0))
    bottle.update(729.65, TODAY, _at(60))  # new base
    bottle.update(1029.65, TODAY, _at(360))  # 300 mL in five minutes
    bottle.update(0.0, TODAY, _at(420))  # restart
    bottle.update(50.0, TODAY, _at(480))
    bottle.update(650.0, TODAY, _at(540))  # jumps up: taken as dosed
    bottle.update(410.0, TODAY, _at(600))  # and down again: new base
    bottle.update(440.0, TODAY, _at(660))
    assert bottle.consumed_ml == pytest.approx(300 + 50 + 600 + 30)
    assert [jump["decision"] for jump in bottle.jumps] == [
        DECISION_REBASE,
        DECISION_RESTART,
        DECISION_REBASE,
    ]
    assert bottle.daily[TODAY.isoformat()] == pytest.approx(980)


def test_the_limit_of_a_restart_follows_the_flow_rate_and_the_time() -> None:
    # 105 mL/min for one minute, with its margin: 150 mL can be a restart.
    bottle = Bottle(capacity_ml=20000)
    bottle.update(900.0, TODAY, _at(0))
    assert bottle.update(150.0, TODAY, _at(60)) == 150.0
    # A slower pump cannot have dosed that.
    slow = Bottle(capacity_ml=20000)
    slow.update(900.0, TODAY, _at(0))
    assert slow.update(150.0, TODAY, _at(60), max_rate=30.0) == 0
    # Without the time of the last reading one minute is assumed.
    untimed = Bottle(capacity_ml=20000)
    untimed.update(900.0, TODAY)
    assert untimed.update(729.65, TODAY) == 0


def test_total_is_capped_by_the_time_the_pump_ran() -> None:
    bottle = Bottle(capacity_ml=20000)
    bottle.update(1000.0, TODAY, _at(0), pump_seconds=0)
    # One minute of pump (plus the slack of two): at most 105 x 3 x 1.2 mL.
    counted = bottle.update(3000.0, TODAY, _at(60), pump_seconds=60)
    assert counted == pytest.approx(105 * 3 * 1.2)
    assert bottle.consumed_ml == pytest.approx(378)
    jump = bottle.jumps[-1]
    assert jump["decision"] == DECISION_CAPPED
    assert jump["counted"] == pytest.approx(378)
    # What fits in the pump time is counted whole.
    assert bottle.update(3100.0, TODAY, _at(120), pump_seconds=60) == 100
    # Without a pump state there is no cap.
    free = Bottle(capacity_ml=20000)
    free.update(1000.0, TODAY, _at(0))
    assert free.update(3000.0, TODAY, _at(60)) == 2000


def test_a_restart_is_bounded_with_the_learned_flow_rate() -> None:
    bottle = Bottle(capacity_ml=20000)
    bottle.update(5000.0, TODAY, _at(0), pump_seconds=0)
    # Ten seconds of pump at a learned 30 mL/min cannot leave 140 mL behind.
    counted = bottle.update(140.0, TODAY, _at(60), pump_seconds=10, learned_rate=30.0)
    assert counted == pytest.approx(30 * (130 / 60) * 1.2)
    assert [jump["decision"] for jump in bottle.jumps] == [
        DECISION_RESTART,
        DECISION_CAPPED,
    ]


def test_flow_rate_learned_from_the_doses() -> None:
    flow = FlowRate()
    assert flow.typical is None
    assert flow.maximum is None
    assert flow.bound(105.0) == 105.0
    assert flow.add(2.0, 60.0) is None  # too little to tell
    assert flow.add(300.0, 10.0) is None  # too short
    assert flow.add(300.0, 600.0) == pytest.approx(30.0)
    flow.add(310.0, 600.0)
    assert flow.maximum is None  # not trusted yet
    flow.add(860.0, 600.0)  # a faster dosing mode
    assert flow.typical == pytest.approx(31.0)
    assert flow.maximum == pytest.approx(86.0 * 1.15)
    assert flow.bound(105.0) == pytest.approx(98.9)
    assert FlowRate.from_dict(flow.as_dict()) == flow


def test_manual_doses_do_not_count_for_the_average() -> None:
    bottle = Bottle(capacity_ml=20000)
    for offset in range(9, -1, -1):
        bottle.add(200.0, TODAY - timedelta(days=offset))
    bottle.add(1500.0, TODAY, manual=True)
    assert bottle.consumed_ml == 3500
    assert bottle.automatic(TODAY) == 200
    assert bottle.daily_average(TODAY) == pytest.approx(200)
    # One unusual automatic day is clipped at twice the usual one.
    bottle.add(5000.0, TODAY - timedelta(days=3))
    assert bottle.daily_average(TODAY) == pytest.approx((9 * 200 + 400) / 10)


def test_days_left_only_warn_with_enough_history() -> None:
    bottle = Bottle(capacity_ml=20000)
    bottle.replace(TODAY - timedelta(days=2), 14000)
    for offset in (2, 1, 0):
        bottle.add(1000.0, TODAY - timedelta(days=offset))
    # Three days of history: three days left, yet no warning by days.
    assert bottle.days_remaining(TODAY) == pytest.approx(3.0)
    assert bottle.history_days(TODAY) == 3
    assert bottle.low_reason(TODAY, 10, 7) is None
    assert bottle.low_reason(TODAY, 10, 7, min_history_days=3) == {
        "reason": REASON_DAYS,
        "threshold": 7,
        "value": 3.0,
    }
    # The percentage warns whatever the history.
    bottle.adjust(remaining_ml=1500)
    assert bottle.low_reason(TODAY, 10, 7) == {
        "reason": REASON_PERCENT,
        "threshold": 10,
        "value": 7.5,
    }


def test_adjust_keeps_the_statistics() -> None:
    bottle = Bottle(capacity_ml=20000)
    bottle.update(800.0, TODAY, _at(0))
    bottle.update(2587.0, TODAY, _at(60))
    bottle.low_notified = True
    total, daily = bottle.total_ml, dict(bottle.daily)
    bottle.adjust(consumed_ml=1080)
    assert bottle.consumed_ml == 1080
    assert (bottle.total_ml, bottle.daily) == (total, daily)
    assert not bottle.low_notified
    bottle.adjust(remaining_ml=15000)
    assert bottle.consumed_ml == 5000
    bottle.adjust(remaining_ml=50000)
    assert bottle.consumed_ml == 0
    bottle.adjust()
    assert bottle.consumed_ml == 0
