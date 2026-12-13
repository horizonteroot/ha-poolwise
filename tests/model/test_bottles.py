"""Product bottles."""

from __future__ import annotations

from datetime import date, timedelta

import pytest

from custom_components.poolwise.model.bottles import Bottle

TODAY = date(2026, 7, 10)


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
