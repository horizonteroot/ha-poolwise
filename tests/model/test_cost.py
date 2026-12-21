"""The cost model: prices, cheapest hours, energy and the balance of hours."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
import random

import pytest

from custom_components.poolwise.model.cost import (
    BALANCE_MIN_DAYS,
    CONFIDENCE_HIGH,
    CONFIDENCE_LOW,
    CONFIDENCE_NONE,
    BalanceDay,
    Totals,
    amount_cost,
    cheapest,
    cheapest_slots,
    choose_balance,
    energy_cost,
    fit_balance,
    hourly_prices,
    mean_price,
    split_energy,
    unit_price,
)

DAY = datetime(2026, 12, 21, 0, 0, tzinfo=UTC)
# A day with a cheap night, a dear morning and evening, and a cheap midday.
_NIGHT_AND_MORNING = [
    0.09,
    0.08,
    0.07,
    0.07,
    0.08,
    0.10,
    0.14,
    0.19,
    0.22,
    0.20,
    0.15,
    0.11,
]
_MIDDAY_AND_EVENING = [
    0.09,
    0.08,
    0.09,
    0.12,
    0.16,
    0.21,
    0.26,
    0.28,
    0.25,
    0.19,
    0.14,
    0.11,
]
PRICES = dict(enumerate([*_NIGHT_AND_MORNING, *_MIDDAY_AND_EVENING]))


def test_the_prices_of_every_hour_come_from_the_attributes() -> None:
    attributes = {
        "price_00h": 0.1,
        "price_13h": "0.08",
        "price_23h": 0.2,
        "price_24h": 0.3,  # no such hour
        "price_07h": "unknown",
        "min_price": 0.08,
        "period": "P3",
    }
    assert hourly_prices(attributes) == {0: 0.1, 13: 0.08, 23: 0.2}
    assert hourly_prices({"state_class": "measurement"}) == {}


def test_the_hours_missing_go_in_the_cheapest_before_the_deadline() -> None:
    now = DAY.replace(hour=6)
    slots = cheapest_slots(PRICES, now, DAY.replace(hour=20), 3.0)
    # 12:00 to 15:00 are the three cheapest hours left before 20:00.
    assert [(s.start.hour, s.end.hour) for s in slots] == [(12, 15)]
    assert slots[0].hours == pytest.approx(3.0)
    assert mean_price(slots) == pytest.approx((0.09 + 0.08 + 0.09) / 3)


def test_a_deadline_leaves_out_the_cheap_hours_after_it() -> None:
    now = DAY.replace(hour=6)
    slots = cheapest_slots(PRICES, now, DAY.replace(hour=11), 2.0)
    # Only 06:00-11:00 can be used: the two cheapest there are 06 and 10.
    assert [(s.start.hour, s.end.hour) for s in slots] == [(6, 7), (10, 11)]
    assert sum(s.hours for s in slots) == pytest.approx(2.0)


def test_a_part_of_an_hour_is_taken_from_the_dearest_one_chosen() -> None:
    now = DAY.replace(hour=11, minute=30)
    slots = cheapest_slots(PRICES, now, DAY.replace(hour=16), 2.5)
    assert sum(s.hours for s in slots) == pytest.approx(2.5)
    # 13 (0.08), 12 and 14 (0.09) whole... and nothing of the rest.
    assert slots[0].start == DAY.replace(hour=12)
    assert slots[-1].end == DAY.replace(hour=14, minute=30)


def test_nothing_is_planned_without_hours_prices_or_time() -> None:
    now = DAY.replace(hour=6)
    assert cheapest_slots(PRICES, now, DAY.replace(hour=20), 0.0) == []
    assert cheapest_slots({}, now, DAY.replace(hour=20), 2.0) == []
    assert cheapest_slots(PRICES, now, now - timedelta(hours=1), 2.0) == []
    # Fewer hours with a price than hours missing: what there is.
    few = cheapest_slots({22: 0.1, 23: 0.2}, now, DAY + timedelta(hours=30), 5.0)
    assert sum(s.hours for s in few) == pytest.approx(2.0)


def test_the_energy_of_the_pump_from_the_grid_and_from_the_sun() -> None:
    # Exporting with the pump on: it all comes from the sun.
    assert split_energy(480.0, -900.0, None) == (0.0, 480.0)
    # Buying less than the pump takes: the rest of it is solar.
    assert split_energy(480.0, 180.0, None) == (180.0, 300.0)
    # Buying more than the pump takes: all of it is bought.
    assert split_energy(480.0, 2400.0, True) == (480.0, 0.0)
    # No meter: what the energy coordinator says, else the grid.
    assert split_energy(480.0, None, True) == (0.0, 480.0)
    assert split_energy(480.0, None, False) == (480.0, 0.0)
    assert split_energy(480.0, None, None) == (480.0, 0.0)
    assert split_energy(0.0, -500.0, True) == (0.0, 0.0)


def test_the_solar_energy_is_worth_the_price_of_the_surplus() -> None:
    # 1 kWh bought at 0.20 and 2 kWh of sun that would have been paid 0.06.
    assert energy_cost(1.0, 2.0, 0.20, 0.06) == pytest.approx(0.32)
    assert energy_cost(0.0, 2.0, None, 0.06) == pytest.approx(0.12)
    assert energy_cost(1.0, 0.0, None, 0.06) is None
    assert energy_cost(0.0, 2.0, 0.20, None) is None
    totals = Totals()
    totals.add_energy(1.0, 2.0, 0.20, 0.06)
    assert totals.electricity == pytest.approx(0.32)
    assert totals.solar_share == pytest.approx(200 / 3)
    assert totals.priced


def test_the_price_of_a_unit_and_the_cheapest_alternative() -> None:
    # 20 L of liquid chlorine for 14: 0.70 a litre, 560 mL cost 0.39.
    litre = unit_price(14.0, 20.0)
    assert litre == pytest.approx(0.70)
    assert amount_cost(560.0, litre, "L") == pytest.approx(0.392)
    # 5 kg of dichlor for 32: 160 g cost 1.02.
    kilo = unit_price(32.0, 5.0)
    assert amount_cost(160.0, kilo, "kg") == pytest.approx(1.024)
    assert amount_cost(2, unit_price(30.0, 25.0), "tablets") == pytest.approx(2.4)
    assert unit_price(None, 20.0) is None
    assert unit_price(14.0, 0.0) is None
    assert amount_cost(560.0, None, "L") is None
    assert cheapest({"liquid": 0.39, "granular": 1.02}) == "liquid"
    assert cheapest({"liquid": 0.39, "granular": None}) is None  # nothing to compare
    totals = Totals()
    totals.add_product("chlorine", 560.0, 0.392)
    totals.add_product("acid", 100.0, None)
    assert totals.product == pytest.approx(0.392)
    assert totals.amounts == {"chlorine": 560.0, "acid": 100.0}
    assert Totals.from_dict(totals.as_dict()).products == {"chlorine": 0.392}


def _days(count: int, saved: float, noise: float = 15.0) -> list[BalanceDay]:
    """Days in which an hour more of filtration saves some chlorine."""
    rng = random.Random(7)
    days = []
    for index in range(count):
        hours = 4.0 + (index % 5)  # 4 to 8 h
        water = 22.0 + rng.uniform(-3, 5)
        uv = 6.0 + rng.uniform(-2, 3)
        chlorine = 700 - saved * hours + 18 * (water - 22) + 30 * (uv - 6)
        days.append(
            BalanceDay(
                f"2026-07-{index + 1:02d}",
                hours,
                chlorine + rng.gauss(0, noise),
                water,
                uv,
            )
        )
    return days


def test_without_enough_days_the_balance_decides_nothing() -> None:
    fit = fit_balance(_days(BALANCE_MIN_DAYS - 1, 40.0))
    assert fit.confidence == CONFIDENCE_NONE and fit.reason == "few_days"
    choice = choose_balance(
        fit,
        planned=5.0,
        maximum=9.0,
        pump_kw=0.48,
        energy_price=0.08,
        chlorine_per_litre=0.7,
    )
    assert choice.extra_hours == 0.0
    # Enough days, but always the same hours: nothing can be told either.
    same = [
        BalanceDay(f"2026-07-{i + 1:02d}", 6.0, 400.0 + i, 24.0, 7.0) for i in range(40)
    ]
    assert fit_balance(same).reason == "same_hours"


def test_the_balance_learns_what_an_hour_more_saves() -> None:
    fit = fit_balance(_days(45, 40.0))
    assert fit.confidence == CONFIDENCE_HIGH
    assert fit.saved_ml_per_hour == pytest.approx(40.0, abs=6.0)
    # Hours that save nothing, or an effect lost in the noise: not trusted.
    assert fit_balance(_days(45, -20.0)).reason == "no_saving"
    noisy = fit_balance(_days(45, 3.0, noise=200.0))
    assert noisy.confidence == CONFIDENCE_LOW


def test_more_hours_only_when_they_cost_less_than_the_chlorine() -> None:
    fit = fit_balance(_days(45, 40.0))
    # An hour of a 480 W pump at 0.08: 0.038. It saves 40 mL of chlorine.
    cheap_chlorine = choose_balance(
        fit,
        planned=5.0,
        maximum=9.0,
        pump_kw=0.48,
        energy_price=0.08,
        chlorine_per_litre=0.7,  # 40 mL are 0.028: the hour is dearer
    )
    assert cheap_chlorine.extra_hours == 0.0
    assert cheap_chlorine.reason == "hours_dearer"
    dear_chlorine = choose_balance(
        fit,
        planned=5.0,
        maximum=9.0,
        pump_kw=0.48,
        energy_price=0.08,
        chlorine_per_litre=2.5,  # 40 mL are 0.10: the hour is cheaper
    )
    assert dear_chlorine.extra_hours == 2.0
    assert dear_chlorine.reason == "hours_cheaper"
    assert dear_chlorine.hour_cost == pytest.approx(0.0384)
    # Never past the maximum of the day, nor past the most hours learned from.
    capped = choose_balance(
        fit,
        planned=5.0,
        maximum=5.5,
        pump_kw=0.48,
        energy_price=0.08,
        chlorine_per_litre=2.5,
    )
    assert capped.extra_hours == 0.5
    at_most = choose_balance(
        fit,
        planned=8.0,
        maximum=12.0,
        pump_kw=0.48,
        energy_price=0.08,
        chlorine_per_litre=2.5,
    )
    assert at_most.extra_hours == 0.0 and at_most.reason == "no_room"
    # Without a price nothing is decided.
    assert (
        choose_balance(
            fit,
            planned=5.0,
            maximum=9.0,
            pump_kw=0.48,
            energy_price=None,
            chlorine_per_litre=2.5,
        ).reason
        == "no_prices"
    )
