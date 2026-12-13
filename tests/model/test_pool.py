"""The pool model: learning from synthetic data, convergence and hard limits."""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
import random

import pytest

from custom_components.poolwise.model.filtration import (
    FiltrationSettings,
    basic_hours,
)
from custom_components.poolwise.model.pool import (
    CHLORINE_DEMAND_LIMITS,
    LEVEL_HIGH,
    LEVEL_LEARNING,
    MAX_DAILY_TEMPERATURE_CHANGE,
    MODEL_CHLORINE,
    MODEL_FILTRATION,
    MODEL_PH,
    MODEL_THERMAL,
    PH_DRIFT_LIMITS,
    DayAccumulator,
    DaySample,
    PoolModel,
    Regression,
)

SETTINGS = FiltrationSettings()
START = date(2026, 5, 1)


def _learn(model: PoolModel, sample: DaySample, **kwargs) -> list[str]:
    kwargs.setdefault("acid_response", 0.001)
    kwargs.setdefault("chlorine_response", 0.3)
    return model.learn(sample, settings=SETTINGS, **kwargs).models


def test_regression_converges_and_ignores_outliers() -> None:
    rng = random.Random(1)
    regression = Regression([0.0, 0.0], floor=0.05)
    for index in range(200):
        x = rng.uniform(-5, 5)
        y = 2.0 + 0.5 * x + rng.gauss(0, 0.05)
        if index % 25 == 24:
            y += 30.0  # a wild sample
        regression.update([1.0, x], y)
    assert regression.theta[0] == pytest.approx(2.0, abs=0.25)
    assert regression.theta[1] == pytest.approx(0.5, abs=0.05)


def test_regression_follows_a_change_thanks_to_forgetting() -> None:
    rng = random.Random(2)
    regression = Regression([0.0, 0.0])
    for slope in (0.5, 1.5):
        for _ in range(250):
            x = rng.uniform(-5, 5)
            regression.update([1.0, x], slope * x + rng.gauss(0, 0.02))
    assert regression.theta[1] == pytest.approx(1.5, abs=0.05)


def test_regression_stays_bounded_with_constant_features() -> None:
    regression = Regression([0.0, 0.0])
    for _ in range(5000):
        regression.update([1.0, 0.0], 1.0)
    assert regression.theta[0] == pytest.approx(1.0, abs=0.01)
    assert all(
        abs(v) <= regression.variance * 1.01 for row in regression.p for v in row
    )


def test_regression_restores_and_rejects_bad_data() -> None:
    regression = Regression([0.0, 0.0])
    regression.update([1.0, 2.0], 3.0)
    restored = Regression([0.0, 0.0])
    restored.load(regression.as_dict())
    assert restored.theta == regression.theta
    assert restored.samples == 1
    other = Regression([1.0, 1.0, 1.0])
    other.load(regression.as_dict())  # another shape: ignored
    assert other.theta == [1.0, 1.0, 1.0]
    bad = regression.as_dict()
    bad["theta"][0] = float("nan")
    restored = Regression([7.0, 7.0])
    restored.load(bad)
    assert restored.theta == [7.0, 7.0]


def test_thermal_model_learns_a_synthetic_pool() -> None:
    """A pool that gains 0.2 °C per degree of air over water and 0.1 per UV."""
    rng = random.Random(3)
    model = PoolModel()
    water = 20.0
    for index in range(120):
        air = 24.0 + 6.0 * rng.uniform(-1, 1)
        uv = rng.uniform(2, 9)
        change = -0.6 + 0.2 * (air - water) + 0.1 * uv + rng.gauss(0, 0.05)
        sample = DaySample(
            day=(START + timedelta(days=index)).isoformat(),
            water=water + change,
            water_before=water,
            air=air,
            uv=uv,
            pump_hours=8.0,
        )
        assert MODEL_THERMAL in _learn(model, sample)
        water += change
    assert model.thermal.theta[1] == pytest.approx(0.2, abs=0.03)
    assert model.thermal.theta[2] == pytest.approx(0.1, abs=0.03)
    predicted = model.temperature_change(24.0, 29.0, 6.0, 8.0)
    assert predicted == pytest.approx(-0.6 + 0.2 * 5 + 0.6, abs=0.15)
    assert model.levels()[MODEL_THERMAL] == LEVEL_HIGH
    # Never more than the hard limit, whatever the forecast says.
    assert model.temperature_change(10.0, 60.0, 11.0) == MAX_DAILY_TEMPERATURE_CHANGE
    assert model.temperature_change(35.0, -30.0) == -MAX_DAILY_TEMPERATURE_CHANGE


def test_ph_drift_is_learned_through_the_acid_doses() -> None:
    """The pH rises 0.06 a day at 25 °C and 0.04 more per 10 °C."""
    rng = random.Random(4)
    model = PoolModel()
    response = 0.0012  # pH per mL of acid
    for index in range(90):
        water = rng.uniform(18, 32)
        drift = 0.06 + 0.04 * (water - 25) / 10 + rng.gauss(0, 0.005)
        acid = rng.choice([0.0, 0.0, 100.0, 150.0])
        sample = DaySample(
            day=(START + timedelta(days=index)).isoformat(),
            water=water,
            pump_hours=8.0,
            ph_start=7.4,
            ph_end=7.4 + drift - acid * response,
            acid_ml=acid,
        )
        assert MODEL_PH in _learn(model, sample, acid_response=response)
    assert model.ph_drift(25.0, 8.0) == pytest.approx(0.06, abs=0.01)
    assert model.ph_drift(32.0, 8.0) == pytest.approx(0.088, abs=0.012)
    assert model.levels()[MODEL_PH] == LEVEL_HIGH


def test_chlorine_demand_is_learned_with_uv_and_bathers() -> None:
    rng = random.Random(5)
    model = PoolModel()
    response = 0.35  # mV per mL
    for index in range(150):
        water = rng.uniform(20, 31)
        uv = rng.uniform(1, 10)
        bathers = rng.choice([0.0, 0.0, 1.0, 3.0])
        demand = 20 + 25 * (water - 25) / 10 + 60 * uv / 10 + 8 * bathers
        demand += rng.gauss(0, 2)
        chlorine = rng.choice([0.0, 100.0, 200.0])
        sample = DaySample(
            day=(START + timedelta(days=index)).isoformat(),
            water=water,
            uv=uv,
            pump_hours=8.0,
            orp_start=700.0,
            orp_end=700.0 - demand + chlorine * response,
            chlorine_ml=chlorine,
            bather_hours=bathers,
        )
        assert MODEL_CHLORINE in _learn(model, sample, chlorine_response=response)
    assert model.chlorine_demand(25.0, 5.0) == pytest.approx(50, abs=6)
    assert model.chlorine_demand(30.0, 9.0, 3.0) == pytest.approx(110.5, abs=8)
    assert model.chlorine_demand(25.0, 5.0, 2.0) > model.chlorine_demand(25.0, 5.0)


def test_days_with_doses_teach_nothing_without_a_known_response() -> None:
    model = PoolModel()
    sample = DaySample(
        day="2026-05-01",
        water=25.0,
        ph_start=7.4,
        ph_end=7.3,
        acid_ml=150.0,
        orp_start=700.0,
        orp_end=720.0,
        chlorine_ml=200.0,
    )
    assert _learn(model, sample, acid_response=None, chlorine_response=None) == []


def test_readings_of_an_untrusted_probe_are_dropped() -> None:
    model = PoolModel()
    sample = DaySample(
        day="2026-05-01",
        water=25.0,
        ph_start=7.4,
        ph_end=7.5,
        orp_start=700.0,
        orp_end=660.0,
        ph_trusted=False,
    )
    assert _learn(model, sample) == [MODEL_CHLORINE]
    sample = DaySample(
        day="2026-05-02",
        water=25.0,
        ph_start=7.4,
        ph_end=7.5,
        orp_start=700.0,
        orp_end=660.0,
        orp_trusted=False,
        in_band=1.0,
        temperature=25.0,
        pump_hours=12.5,
    )
    # No stability is known without both probes: the hours learn nothing.
    assert _learn(model, sample) == [MODEL_PH]
    assert model.bins == {}


def test_the_same_day_is_learned_once() -> None:
    model = PoolModel()
    sample = DaySample(day="2026-05-01", water=25.0, ph_start=7.4, ph_end=7.45)
    assert _learn(model, sample) == [MODEL_PH]
    assert _learn(model, sample) == []
    assert model.days == 1


def test_impossible_samples_are_not_learned() -> None:
    model = PoolModel()
    sample = DaySample(
        day="2026-05-01",
        water=35.0,
        water_before=20.0,
        air=25.0,
        ph_start=7.0,
        ph_end=9.0,
        orp_start=800.0,
        orp_end=-200.0,
    )
    assert _learn(model, sample) == []


def _filtration_day(index: int, temperature: float, hours: float, stable: bool):
    return DaySample(
        day=(START + timedelta(days=index)).isoformat(),
        water=temperature,
        temperature=temperature,
        pump_hours=hours,
        in_band=1.0 if stable else 0.5,
    )


def test_filtration_hours_converge_to_what_the_pool_needs() -> None:
    """A pool that is stable with 9 hours at 26 °C (the basic rule says 13 → 12)."""
    model = PoolModel()
    needed = 9.0
    assert model.smart_hours(26.0, SETTINGS) == (12.0, False)
    proposals = []
    for index in range(80):
        hours, _ = model.smart_hours(26.0, SETTINGS)
        proposals.append(hours)
        _learn(model, _filtration_day(index, 26.0, hours, hours >= needed))
    final, learned = model.smart_hours(26.0, SETTINGS)
    assert learned
    assert needed <= final <= needed + 0.5
    # Once the failing level was found it never went back below the need
    # plus the margin.
    first_failure = next(i for i, hours in enumerate(proposals) if hours < needed)
    assert all(hours >= needed for hours in proposals[first_failure + 1 :])
    assert model.levels()[MODEL_FILTRATION] == LEVEL_HIGH
    # Another temperature band was not touched.
    assert model.smart_hours(20.0, SETTINGS) == (10.0, False)


def test_filtration_hours_never_cross_the_hard_limits() -> None:
    """A pool that is always stable cannot push the hours below the limits."""
    model = PoolModel()
    for index in range(400):
        for temperature in (16.0, 22.0, 30.0):
            hours, _ = model.smart_hours(temperature, SETTINGS)
            day = _filtration_day(
                index * 3 + int(temperature), temperature, hours, True
            )
            day.day = (
                START + timedelta(days=index * 3 + int(temperature) % 3)
            ).isoformat()
            model.last_day = None
            _learn(model, day)
    for temperature in (16.0, 22.0, 30.0):
        hours, learned = model.smart_hours(temperature, SETTINGS)
        basic, _ = basic_hours(temperature, SETTINGS)
        assert learned
        assert hours >= SETTINGS.min_hours
        assert hours >= basic / 2
        assert hours <= SETTINGS.max_hours
    # And one that is never stable cannot push them above the maximum.
    model = PoolModel()
    for index in range(60):
        hours, _ = model.smart_hours(24.0, SETTINGS)
        _learn(model, _filtration_day(index, 24.0, hours, False))
    assert model.smart_hours(24.0, SETTINGS) == (SETTINGS.max_hours, True)


def test_the_lower_limit_is_a_configurable_share_of_the_basic_rule() -> None:
    for share, expected in ((0.5, 5.0), (0.8, 8.0), (1.0, 10.0), (0.0, 2.5)):
        settings = FiltrationSettings(smart_min_share=share)
        model = PoolModel()
        for index in range(200):
            hours, _ = model.smart_hours(20.0, settings)
            day = _filtration_day(index, 20.0, hours, True)
            model.learn(
                day, acid_response=None, chlorine_response=None, settings=settings
            )
        # 20 °C: 10 hours with the basic rule.
        assert model.smart_hours(20.0, settings) == (expected, True)


def test_filtration_shadow_days_prove_nothing_below_what_was_filtered() -> None:
    """Stable days with the basic hours only allow one step of exploration."""
    model = PoolModel()
    for index in range(60):
        _learn(model, _filtration_day(index, 22.0, 11.0, True))
    assert model.smart_hours(22.0, SETTINGS) == (10.5, True)


def test_filtration_ignores_winter_away_and_unknown_days() -> None:
    model = PoolModel()
    day = _filtration_day(0, 12.0, 2.0, True)
    assert MODEL_FILTRATION not in _learn(model, day)
    day = _filtration_day(1, 24.0, 2.0, True)
    day.away = True
    assert MODEL_FILTRATION not in _learn(model, day)
    day = _filtration_day(2, 24.0, 12.0, True)
    day.in_band = None
    assert MODEL_FILTRATION not in _learn(model, day)
    day = _filtration_day(3, 24.0, 12.0, True)
    day.trouble = True  # an alarm that day: not stable
    assert MODEL_FILTRATION in _learn(model, day)
    assert model.smart_hours(24.0, SETTINGS) == (12.0, True)
    assert model.smart_hours(12.0, SETTINGS) == (SETTINGS.winter_hours, False)


def test_a_failed_level_is_forgotten_after_two_months() -> None:
    model = PoolModel()
    _learn(model, _filtration_day(0, 22.0, 11.0, False))
    entry = model.bins["11"]
    assert entry.floor == 11.5
    assert entry.hours == 12.0
    for index in range(70, 80):
        _learn(
            model,
            _filtration_day(index, 22.0, model.smart_hours(22.0, SETTINGS)[0], True),
        )
    assert entry.floor is None
    assert model.smart_hours(22.0, SETTINGS)[0] < 11.5


def test_predictions_stay_inside_their_limits() -> None:
    model = PoolModel()
    model.ph.theta = [5.0, 5.0, 5.0]
    model.chlorine.theta = [5000.0, 0.0, 0.0, 0.0, 0.0]
    assert model.ph_drift(40.0) == PH_DRIFT_LIMITS[1]
    assert model.chlorine_demand(40.0, 11.0) == CHLORINE_DEMAND_LIMITS[1]
    model.ph.theta = [-5.0, 0.0, 0.0]
    model.chlorine.theta = [-5000.0, 0.0, 0.0, 0.0, 0.0]
    assert model.ph_drift(None) == PH_DRIFT_LIMITS[0]
    assert model.chlorine_demand(None) == CHLORINE_DEMAND_LIMITS[0]


def test_model_survives_a_restart_and_resets() -> None:
    model = PoolModel()
    for index in range(10):
        _learn(model, _filtration_day(index, 26.0, 12.0, True))
    restored = PoolModel()
    restored.load(model.as_dict())
    assert restored.as_dict() == model.as_dict()
    assert restored.smart_hours(26.0, SETTINGS) == model.smart_hours(26.0, SETTINGS)
    assert restored.table() == {"26": 11.5}

    newer = model.as_dict()
    newer["version"] = 99
    untouched = PoolModel()
    untouched.load(newer)
    assert untouched.days == 0

    model.reset()
    assert model.days == 0
    assert model.bins == {}
    assert model.level() == LEVEL_LEARNING
    assert model.parameters()["thermal_air"] == 0.15


def test_accumulator_collects_the_day() -> None:
    accumulator = DayAccumulator()
    accumulator.water = 24.0
    accumulator.start("2026-07-01")
    assert accumulator.water_before == 24.0
    now = datetime(2026, 7, 1, 8, 0, tzinfo=UTC)
    for minute in range(120):
        now += timedelta(minutes=1)
        accumulator.tick(
            now,
            water=25.0 if minute > 30 else None,
            air=30.0 if minute < 60 else 20.0,
            uv=6.0,
            bathers=minute < 60,
            rain=False,
            ph=7.4 + minute * 0.001 if minute > 15 else None,
            orp=700.0 - minute if minute > 15 else None,
            ph_in_band=True if minute > 15 else None,
            orp_in_band=(minute < 80) if minute > 15 else None,
            trouble=False,
            ph_trusted=True,
            orp_trusted=minute != 100,
        )
        # A second evaluation in the same minute does not count twice.
        accumulator.tick(
            now + timedelta(seconds=5),
            water=None,
            air=99.0,
            uv=99.0,
            bathers=True,
            rain=True,
            ph=None,
            orp=None,
            ph_in_band=False,
            orp_in_band=False,
            trouble=False,
            ph_trusted=True,
            orp_trusted=True,
        )
    accumulator.add_dose("acid", 150.0)
    accumulator.add_dose("chlorine", 200.0)
    accumulator.add_dose("chlorine", 100.0)
    restored = DayAccumulator.from_dict(accumulator.as_dict())
    sample = restored.sample(6.5)
    assert sample is not None
    assert sample.day == "2026-07-01"
    assert sample.water == 25.0
    assert sample.water_before == 24.0
    assert sample.air == pytest.approx(25.0, abs=0.2)
    assert sample.uv == pytest.approx(6.0)
    assert sample.bather_hours == pytest.approx(1.0, abs=0.03)
    assert sample.rain_hours == 0.0
    assert sample.ph_start == pytest.approx(7.416)
    assert sample.ph_end == pytest.approx(7.519)
    assert sample.orp_start == 684.0
    assert sample.orp_end == 581.0
    assert sample.acid_ml == 150.0
    assert sample.chlorine_ml == 300.0
    assert sample.in_band == pytest.approx((104 + 64) / 208)
    assert sample.orp_trusted is False
    assert sample.stable is None
    assert sample.pump_hours == 6.5

    restored.start("2026-07-02")
    assert restored.water_before == 25.0
    assert restored.acid_ml == 0.0
    assert restored.sample(None).in_band is None
