"""Water balance, chlorine by hand, energy policy and filter power: pure models."""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta

import pytest

from custom_components.poolwise.model.energy_policy import (
    GRID_ALLOWED,
    GRID_CHEAPEST,
    LEVEL_CRITICAL,
    LEVEL_NONE,
    LEVEL_SOON,
    POLICY_AUTOMATIC,
    POLICY_QUALITY,
    POLICY_SAVING,
    decide,
    very_bad,
)
from custom_components.poolwise.model.filter_power import (
    EVENT_CLOGGED,
    EVENT_HIGH_POWER,
    EVENT_NO_FLOW,
    EVENT_POWER_UP,
    FILTER_CLOGGED,
    FILTER_LEARNING,
    FILTER_NO_FLOW,
    FILTER_OK,
    FilterMonitor,
    normalised,
)
from custom_components.poolwise.model.filtration import (
    REASON_RAIN,
    REASON_TEMPERATURE,
    REASON_TURNOVER,
    DailyTarget,
    FiltrationSettings,
)
from custom_components.poolwise.model.manual_products import (
    ADVICE_LIQUID,
    ADVICE_TABLETS,
    Floater,
    TabletSettings,
    allowed,
    grams_for,
    granular_choice,
    ppm_from,
    side_effects,
    tablets_choice,
)
from custom_components.poolwise.model.water_balance import (
    ALKALINITY_INCREASER_GRAMS,
    BALANCE_BALANCED,
    BALANCE_CORROSIVE,
    BALANCE_SCALING,
    BALANCE_SLIGHTLY_CORROSIVE,
    SWIM_MIXING,
    SWIM_ORP,
    SWIM_PH,
    SWIM_RECENT_DOSE,
    SWIM_SHOCK,
    Hysteresis,
    SwimInputs,
    alkalinity_increaser_amount,
    alkalinity_rise,
    balance_state,
    langelier,
    min_free_chlorine,
    swim_reasons,
    turnover_hours,
)

START = datetime(2026, 7, 1, 8, 0, tzinfo=UTC)


# --- Langelier ---------------------------------------------------------------
@pytest.mark.parametrize(
    ("ph", "temperature", "hardness", "alkalinity", "expected"),
    [
        # Worked by hand with pHs = 9.3 + A + B - C - D (TDS 1000 ppm).
        (7.5, 25.0, 250.0, 100.0, -0.09),
        (7.2, 15.0, 150.0, 60.0, -1.02),
        (7.8, 30.0, 400.0, 150.0, 0.68),
        (7.5, 25.0, 400.0, 100.0, 0.11),
    ],
)
def test_langelier_known_values(
    ph: float, temperature: float, hardness: float, alkalinity: float, expected: float
) -> None:
    assert langelier(ph, temperature, hardness, alkalinity) == pytest.approx(
        expected, abs=0.03
    )


def test_langelier_uses_the_real_ph_and_temperature() -> None:
    base = langelier(7.4, 20.0, 250.0, 100.0)
    assert langelier(7.6, 20.0, 250.0, 100.0) == pytest.approx(base + 0.2)
    assert langelier(7.4, 30.0, 250.0, 100.0) > base  # warm water scales more
    # Cyanuric acid counts as alkalinity in the test and not in the balance.
    assert langelier(7.4, 20.0, 250.0, 100.0, cyanuric_acid=60.0) < base
    assert langelier(7.4, 20.0, 0.0, 100.0) is None


def test_balance_states() -> None:
    assert balance_state(0.0) == BALANCE_BALANCED
    assert balance_state(-0.3) == BALANCE_BALANCED
    assert balance_state(-0.4) == BALANCE_SLIGHTLY_CORROSIVE
    assert balance_state(-0.6) == BALANCE_CORROSIVE
    assert balance_state(0.6) == BALANCE_SCALING


def test_minimum_free_chlorine_follows_the_stabiliser() -> None:
    assert min_free_chlorine(None) == 1.0
    assert min_free_chlorine(10.0) == 1.0  # never below 1 ppm
    assert min_free_chlorine(40.0) == pytest.approx(3.0)
    assert min_free_chlorine(80.0) == pytest.approx(6.0)


def test_turnover_hours() -> None:
    assert turnover_hours(43.0, 10.0) == pytest.approx(4.3)
    assert turnover_hours(43.0, None) is None
    assert turnover_hours(None, 10.0) is None


def test_frost_hysteresis() -> None:
    frost = Hysteresis()
    assert frost.update(4.0, 3.0, 1.0) is False
    assert frost.update(2.9, 3.0, 1.0) is True
    assert frost.update(3.5, 3.0, 1.0) is True  # still inside the hysteresis
    assert frost.update(4.1, 3.0, 1.0) is False
    assert frost.update(None, 3.0, 1.0) is False  # no reading: nothing is run


# --- safe to swim ------------------------------------------------------------
def _swim(**changes: object) -> list[str]:
    values: dict[str, object] = {
        "ph": 7.4,
        "orp": 700.0,
        "ph_range": (7.2, 7.6),
        "orp_range": (650.0, 800.0),
        "minutes_since_dose": None,
        "wait_minutes": 30.0,
        "mixed": True,
        "shock": False,
    }
    values.update(changes)
    return swim_reasons(SwimInputs(**values))  # type: ignore[arg-type]


def test_safe_to_swim() -> None:
    assert _swim() == []
    assert _swim(ph=7.9) == [SWIM_PH]
    assert _swim(orp=600.0) == [SWIM_ORP]
    assert _swim(minutes_since_dose=10.0) == [SWIM_RECENT_DOSE]
    assert _swim(minutes_since_dose=45.0, mixed=False) == [SWIM_MIXING]
    assert _swim(minutes_since_dose=45.0, mixed=True) == []
    # After a shock the pool waits for the ORP, whatever it reads meanwhile.
    assert _swim(shock=True, orp=850.0) == [SWIM_SHOCK]


# --- chlorine by hand --------------------------------------------------------
def test_granular_grams_for_a_43_m3_pool() -> None:
    # 2 ppm in 43 m3 are 86 g of chlorine: 153.6 g of dichlor at 56 %.
    assert grams_for(43.0, 2.0, "dichlor", 56.0) == pytest.approx(153.6, abs=0.1)
    # Calcium hypochlorite at 65 %: less product for the same chlorine.
    assert grams_for(43.0, 2.0, "calcium_hypochlorite", 65.0) == pytest.approx(
        132.3, abs=0.1
    )
    assert ppm_from(43.0, 153.6, "dichlor", 56.0) == pytest.approx(2.0, abs=0.01)


def test_no_stabilised_chlorine_with_a_high_cyanuric_acid() -> None:
    assert allowed("trichlor", 40.0, 50.0)
    assert not allowed("trichlor", 60.0, 50.0)
    assert not allowed("dichlor", 60.0, 50.0)
    assert allowed("calcium_hypochlorite", 60.0, 50.0)
    assert allowed("dichlor", None, 50.0)  # nothing measured: nothing forbidden
    assert granular_choice("dichlor", 60.0, 50.0)[0] == "calcium_hypochlorite"
    assert granular_choice("dichlor", 30.0, 50.0)[0] == "dichlor"
    tablets = TabletSettings(product_type="trichlor")
    assert tablets_choice(tablets, 30.0, 50.0) == ADVICE_TABLETS
    assert tablets_choice(tablets, 60.0, 50.0) == ADVICE_LIQUID


def test_side_effects_of_the_products() -> None:
    assert side_effects("trichlor", 10.0)["cyanuric_acid"] == pytest.approx(6.0)
    assert side_effects("dichlor", 10.0)["cyanuric_acid"] == pytest.approx(9.0)
    assert side_effects("calcium_hypochlorite", 10.0)["cyanuric_acid"] == 0.0
    assert side_effects("calcium_hypochlorite", 10.0)["calcium_hardness"] > 0
    assert side_effects("trichlor", 10.0)["ph"] < 0


def test_tablets_are_a_slow_supply() -> None:
    settings = TabletSettings(product_type="trichlor", weight=200.0, days=7.0)
    # One 200 g tablet at 90 % in 43 m3: about 4.2 ppm over a week.
    assert settings.ppm_per_day(43.0) == pytest.approx(0.6, abs=0.02)
    assert settings.tablets_for(43.0, 1.5) == 3
    floater = Floater()
    floater.add(START, 2, settings, 43.0)
    assert floater.active(START + timedelta(days=3))
    assert floater.supply(START + timedelta(days=3)) == pytest.approx(1.2, abs=0.05)
    supplied = floater.account(START + timedelta(days=2))
    assert supplied == pytest.approx(2.4, abs=0.1)
    assert floater.days_left(START + timedelta(days=2)) == pytest.approx(5.0)
    assert not floater.active(START + timedelta(days=8))
    floater.remove(START + timedelta(days=8))
    assert floater.supply(START + timedelta(days=8)) == 0.0


# --- energy policy -----------------------------------------------------------
def test_very_bad_water() -> None:
    assert not very_bad(7.5, 700.0, 7.8, 650.0)
    assert very_bad(7.9, 700.0, 7.8, 650.0)
    assert very_bad(7.5, 640.0, 7.8, 650.0)
    assert not very_bad(None, None, 7.8, 650.0)


def test_automatic_policy_in_summer_and_in_winter() -> None:
    summer = decide(POLICY_AUTOMATIC, needs=True, bad=True, summer=True)
    assert summer.grid == GRID_ALLOWED
    assert summer.level == LEVEL_CRITICAL
    # Summer, water only a little off: the cheapest hours are enough.
    assert decide(POLICY_AUTOMATIC, needs=True, bad=False, summer=True).grid == (
        GRID_CHEAPEST
    )
    # Winter: the cheapest hours, however bad the water is.
    winter = decide(POLICY_AUTOMATIC, needs=True, bad=True, summer=False)
    assert winter.grid == GRID_CHEAPEST
    assert winter.guarantee_extra


def test_quality_first_and_saving_policies() -> None:
    quality = decide(POLICY_QUALITY, needs=True, bad=False, summer=False)
    assert quality.grid == GRID_ALLOWED
    assert decide(POLICY_QUALITY, needs=False, bad=False, summer=True).grid == (
        GRID_CHEAPEST
    )
    saving = decide(POLICY_SAVING, needs=True, bad=True, summer=True)
    assert saving.grid == GRID_CHEAPEST
    assert saving.level == LEVEL_SOON
    assert not saving.guarantee_extra  # the extra hours only with surplus
    assert decide(POLICY_SAVING, needs=False, bad=False, summer=True).level == (
        LEVEL_NONE
    )


# --- turnover floor ----------------------------------------------------------
def test_the_guaranteed_hours_never_go_below_one_turnover() -> None:
    settings = FiltrationSettings()
    target = DailyTarget()
    day = date(2026, 12, 1)
    target.freeze(day, 16.0, False, settings)
    rule = target.guaranteed
    assert target.reason != REASON_TURNOVER
    # A pump too small for the pool: one turnover takes longer than the rule.
    floor = rule + 1.2
    target.freeze(day, 16.0, False, settings, floor=floor)
    assert target.guaranteed == rule + 1.5  # rounded up to the step
    assert target.reason == REASON_TURNOVER
    assert target.base == target.guaranteed
    # A floor below the rule changes nothing.
    target.freeze(day, 16.0, False, settings, floor=4.3)
    assert target.guaranteed == rule
    assert target.reason != REASON_TURNOVER


def test_heavy_rain_adds_hours() -> None:
    settings = FiltrationSettings()
    target = DailyTarget()
    day = date(2026, 7, 1)
    target.freeze(day, 16.0, False, settings)
    base = target.guaranteed
    assert target.reason == REASON_TEMPERATURE
    target.freeze(day, 16.0, False, settings, rain_extra=1.0)
    assert target.guaranteed == base + 1.0
    assert target.reason == REASON_RAIN
    restored = DailyTarget.from_dict(target.as_dict())
    assert restored.rain_extra == 1.0


# --- filter from the power of the pump ---------------------------------------
def _run(
    monitor: FilterMonitor,
    start: datetime,
    power: float,
    *,
    minutes: int = 40,
    noise: float = 0.0,
    voltage: float | None = None,
) -> tuple[datetime, list[str]]:
    """One run of the pump at a power; returns when it ended and the events."""
    events: list[str] = []
    now = start
    for minute in range(minutes):
        now = start + timedelta(minutes=minute)
        wobble = noise * power * (1 if minute % 2 else -1)
        events += monitor.feed(now, True, power + wobble, voltage)
    now += timedelta(minutes=1)
    events += monitor.feed(now, False, 0.0)
    return now + timedelta(hours=20), events


def _baseline(monitor: FilterMonitor, power: float = 750.0) -> datetime:
    now = START
    for _ in range(4):
        now, _ = _run(monitor, now, power)
    return now


def test_power_is_normalised_to_the_reference_voltage() -> None:
    assert normalised(750.0, None) == 750.0
    assert normalised(750.0, 230.0) == pytest.approx(750.0)
    # P grows with the square of the voltage: 240 V reads 8.9 % more.
    assert normalised(816.6, 240.0) == pytest.approx(750.0, abs=0.1)
    assert normalised(750.0, 20.0) == 750.0  # a voltage that makes no sense


def test_the_baseline_is_learned_after_a_cleaning() -> None:
    monitor = FilterMonitor()
    assert monitor.state == FILTER_LEARNING
    _baseline(monitor)
    assert monitor.baseline == pytest.approx(750.0, abs=1.0)
    assert monitor.state == FILTER_OK
    monitor.cleaned()
    assert monitor.baseline is None
    assert monitor.state == FILTER_LEARNING


def test_a_slow_drop_of_ten_percent_warns_of_a_clogged_filter() -> None:
    monitor = FilterMonitor()
    now = _baseline(monitor)
    events: list[str] = []
    # The filter loads up over two weeks: 750 W down to 675 W.
    for step in range(1, 15):
        power = 750.0 * (1.0 - 0.10 * step / 10.0) if step < 10 else 675.0
        now, new = _run(monitor, now, power)
        events += new
    assert events.count(EVENT_CLOGGED) == 1  # said once
    assert EVENT_NO_FLOW not in events
    assert monitor.state == FILTER_CLOGGED
    assert monitor.deviation == pytest.approx(-10.0, abs=1.5)
    assert monitor.trend_per_hour() is not None


def test_noise_of_three_percent_says_nothing() -> None:
    monitor = FilterMonitor()
    now = _baseline(monitor)
    events: list[str] = []
    for step in range(12):
        power = 750.0 * (1.03 if step % 2 else 0.97)
        now, new = _run(monitor, now, power, noise=0.03)
        # A run that starts higher than the one before asks whether the
        # filter was cleaned: that is not what is looked at here.
        events += [event for event in new if event != EVENT_POWER_UP]
    assert events == []
    assert monitor.state == FILTER_OK
    assert monitor.baseline == pytest.approx(750.0, abs=10.0)


def test_thirty_watts_with_the_pump_on_is_no_flow() -> None:
    monitor = FilterMonitor()
    now = _baseline(monitor)
    events: list[str] = []
    for minute in range(6):
        events += monitor.feed(now + timedelta(minutes=minute), True, 30.0)
    assert events == [EVENT_NO_FLOW]
    assert monitor.state == FILTER_NO_FLOW
    # It stays until somebody has looked at the pump.
    monitor.feed(now + timedelta(minutes=7), False, 0.0)
    assert monitor.state == FILTER_NO_FLOW
    monitor.acknowledge()
    assert monitor.state == FILTER_OK


def test_the_spin_up_of_the_motor_is_not_no_flow() -> None:
    monitor = FilterMonitor()
    assert monitor.feed(START, True, 0.0) == []
    assert monitor.feed(START + timedelta(seconds=30), True, 20.0) == []
    assert monitor.feed(START + timedelta(seconds=60), True, 700.0) == []
    assert not monitor.no_flow


def test_a_sustained_rise_points_to_a_mechanical_problem() -> None:
    monitor = FilterMonitor()
    now = _baseline(monitor)
    events: list[str] = []
    for _ in range(4):
        now, new = _run(monitor, now, 750.0 * 1.15)
        events += new
    assert events == [EVENT_POWER_UP, EVENT_HIGH_POWER]
    assert monitor.high_power


def test_the_monitor_survives_a_restart() -> None:
    monitor = FilterMonitor()
    _baseline(monitor)
    restored = FilterMonitor()
    restored.load(monitor.as_dict())
    assert restored.baseline == monitor.baseline
    assert restored.state == FILTER_OK


# --- the alkalinity increaser ----------------------------------------------


def test_pure_bicarbonate_raises_ten_ppm_with_168_g_per_10_m3() -> None:
    """84 g are one equivalent, as much as 50 g of CaCO3."""
    assert ALKALINITY_INCREASER_GRAMS == 168.0
    assert alkalinity_rise(10.0, 168.0, None) == pytest.approx(10.0)
    assert alkalinity_rise(43.7, 168.0 * 4.37, None) == pytest.approx(10.0)
    # 50 g of CaCO3 in 10 m3 are 5 ppm: so are 84 g of bicarbonate.
    assert alkalinity_rise(10.0, 84.0, None) == pytest.approx(5.0)


def test_the_rise_follows_the_dose_of_the_label() -> None:
    """1300 g at 200 g per 10 m3 in 43.7 m3: about 15 ppm, from 70 to 85."""
    rise = alkalinity_rise(43.7, 1300.0, 200.0)
    assert rise == pytest.approx(14.87, abs=0.01)
    assert round(70 + rise) == 85


def test_no_rise_without_a_volume_or_an_amount() -> None:
    assert alkalinity_rise(0.0, 1300.0, 200.0) == 0.0
    assert alkalinity_rise(43.7, 0.0, 200.0) == 0.0


def test_the_amount_is_one_batch_at_a_time() -> None:
    """From 70 to 100 is 30 ppm: 15 at a time, 1310 g at 200 g per 10 m3."""
    assert alkalinity_increaser_amount(43.7, 70.0, 100.0, 15.0, 200.0) == 1310.0
    # Less than a batch to the target: only what is missing.
    assert alkalinity_increaser_amount(43.7, 92.0, 100.0, 15.0, 200.0) == 700.0
    # With the typical dose of the pure product.
    assert alkalinity_increaser_amount(43.7, 70.0, 100.0, 15.0, None) == 1100.0


def test_no_amount_at_or_above_the_target() -> None:
    assert alkalinity_increaser_amount(43.7, 100.0, 100.0, 15.0, 200.0) == 0.0
    assert alkalinity_increaser_amount(43.7, 130.0, 100.0, 15.0, 200.0) == 0.0
    assert alkalinity_increaser_amount(0.0, 70.0, 100.0, 15.0, 200.0) == 0.0
