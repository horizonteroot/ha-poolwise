"""What the pool costs, and the cheapest way of keeping the water well."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
import random
from typing import Any

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.util import dt as dt_util
import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_mock_service,
)

from custom_components.poolwise.const import (
    CONF_CHLORINE_CONCENTRATION,
    CONF_CHLORINE_DENSITY,
    CONF_COOPERATIVE,
    CONF_COST_BALANCE,
    CONF_GRID_POWER_SENSOR,
    CONF_NOTIFY_SERVICE,
    CONF_POOL_VOLUME,
    CONF_PRICE_BUY_FIXED,
    CONF_PRICE_BUY_SENSOR,
    CONF_PRICE_SELL_SENSOR,
    CONF_PUMP_NOMINAL_POWER,
    CONF_PUMP_POWER_SENSOR,
    CONF_TABLETS_PRICE_SENSOR,
    DOMAIN,
)
from custom_components.poolwise.model.cost import BalanceDay

from .conftest import (
    CHLORINE_COUNTER,
    checked,
    run,
    seen_low,
    set_sources,
    setup_entry,
)
from .solarsplit import FakeSolarSplit

START = datetime(2026, 12, 21, 9, 0, tzinfo=UTC)
BUY = "sensor.price_buy"
SELL = "sensor.price_sell"
GRID = "sensor.grid_power"
POWER = "sensor.pump_power"
TODO = "todo.poolwise_tasks"


@pytest.fixture
def extra_options() -> dict[str, Any]:
    """Options a test sets on top of those of the example."""
    return {}


@pytest.fixture
def entry_options(
    entry_options: dict[str, Any], extra_options: dict[str, Any]
) -> dict[str, Any]:
    """43.7 m3, liquid chlorine at 13 %, and the prices of the electricity."""
    return {
        **entry_options,
        CONF_NOTIFY_SERVICE: "notify.phone",
        CONF_POOL_VOLUME: 43.7,
        CONF_CHLORINE_CONCENTRATION: 13.0,
        CONF_CHLORINE_DENSITY: 1.20,
        CONF_PRICE_BUY_SENSOR: BUY,
        CONF_PRICE_SELL_SENSOR: SELL,
        CONF_GRID_POWER_SENSOR: GRID,
        CONF_PUMP_POWER_SENSOR: POWER,
        **extra_options,
    }


def _sensor(hass: HomeAssistant, key: str):
    return hass.states.get(f"sensor.poolwise_{key}")


def _value(hass: HomeAssistant, key: str) -> float:
    return float(_sensor(hass, key).state)


def _open(hass: HomeAssistant) -> dict[str, dict[str, Any]]:
    tasks = _sensor(hass, "open_tasks").attributes["tasks"]
    return {task["kind"]: task for task in tasks}


async def _call(hass: HomeAssistant, service: str, **data: Any) -> None:
    await hass.services.async_call(DOMAIN, service, data, blocking=True)
    await hass.async_block_till_done()


async def _number(hass: HomeAssistant, key: str, value: float) -> None:
    await hass.services.async_call(
        "number",
        "set_value",
        {"entity_id": f"number.poolwise_{key}", "value": value},
        blocking=True,
    )
    await hass.async_block_till_done()


def _hourly(night: float = 0.08, day: float = 0.22) -> dict[int, float]:
    """Prices by local hour: cheap from 00 to 06 and from 12 to 15."""
    return {hour: night if hour < 6 or 12 <= hour < 15 else day for hour in range(24)}


def _prices(
    hass: HomeAssistant,
    *,
    buy: float = 0.20,
    sell: float = 0.06,
    hourly: dict[int, float] | None = None,
) -> None:
    attributes = {"unit_of_measurement": "€/kWh"}
    forecast = {f"price_{hour:02d}h": price for hour, price in (hourly or {}).items()}
    hass.states.async_set(BUY, str(buy), {**attributes, **forecast})
    hass.states.async_set(SELL, str(sell), attributes)


def _power(hass: HomeAssistant, pump: float, grid: float) -> None:
    hass.states.async_set(POWER, str(pump), {"unit_of_measurement": "W"})
    hass.states.async_set(GRID, str(grid), {"unit_of_measurement": "W"})


async def _with_peer(
    hass: HomeAssistant,
    freezer: FrozenDateTimeFactory,
    peer: FakeSolarSplit,
    minutes: int,
    state: dict[str, Any] | None = None,
) -> None:
    """Minutes with SolarSplit alive, saying what the pump runs on."""
    for _ in range(minutes):
        peer.heartbeat()
        if state is not None:
            peer.send("load_state", state)
        await run(hass, freezer, 1)


# --- electricity ------------------------------------------------------------


async def test_the_energy_of_the_pump_at_the_price_of_every_moment(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    """Bought at the buying price; the sun at the price of the surplus."""
    freezer.move_to(START)
    _prices(hass, buy=0.20, sell=0.06)
    _power(hass, 480.0, 2000.0)  # buying far more than the pump takes
    set_sources(hass, pump="on")
    await setup_entry(hass, mock_entry)
    await run(hass, freezer, 30)
    # Half an hour at 480 W from the grid: 0.24 kWh at 0.20.
    today = _sensor(hass, "cost_today")
    assert _value(hass, "pump_energy_today") == pytest.approx(0.24, abs=0.005)
    assert today.attributes["electricity_grid"] == pytest.approx(0.05, abs=0.005)
    assert today.attributes["electricity_solar"] == 0.0
    assert _value(hass, "pump_solar_share") == 0.0
    assert today.attributes["now"]["basis"] == "grid_sensor"

    # Now exporting 500 W with the pump on: the pump runs on the sun, and the
    # price of the electricity rises, which no longer matters.
    _prices(hass, buy=0.35, sell=0.06)
    _power(hass, 480.0, -500.0)
    await run(hass, freezer, 30)
    today = _sensor(hass, "cost_today")
    assert _value(hass, "pump_energy_today") == pytest.approx(0.48, abs=0.01)
    assert today.attributes["solar_kwh"] == pytest.approx(0.24, abs=0.01)
    # 0.24 kWh of sun are worth what they would have been paid: 0.0144.
    assert today.attributes["electricity_solar"] == pytest.approx(0.01, abs=0.005)
    assert _value(hass, "pump_solar_share") == pytest.approx(50.0, abs=2.0)
    assert float(today.state) == pytest.approx(0.048 + 0.0144, abs=0.006)
    assert _value(hass, "electricity_cost_today") == float(today.state)
    assert today.attributes["unit_of_measurement"] == "EUR"
    assert _value(hass, "cost_month") == float(today.state)

    # Buying 180 W with the pump at 480 W: the other 300 W are solar.
    _power(hass, 480.0, 180.0)
    await run(hass, freezer, 1)
    assert _sensor(hass, "cost_today").attributes["now"] == {
        "pump_power": 480.0,
        "grid_power": 180.0,
        "from_grid": 180.0,
        "from_solar": 300.0,
        "basis": "grid_sensor",
    }

    # The pump stops: nothing more is counted.
    hass.states.async_set("switch.pool_pump", "off")
    before = _value(hass, "pump_energy_today")
    await run(hass, freezer, 20)
    assert _value(hass, "pump_energy_today") == before


async def test_the_hour_of_the_forecast_stands_in_for_a_sensor_without_a_value(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    freezer.move_to(START)
    hour = dt_util.as_local(START).hour
    _prices(hass, hourly={**_hourly(), hour: 0.31})
    hass.states.async_set(
        BUY, "unknown", dict(hass.states.get(BUY).attributes), force_update=True
    )
    _power(hass, 500.0, 3000.0)
    set_sources(hass, pump="on")
    await setup_entry(hass, mock_entry)
    await run(hass, freezer, 30)
    assert _sensor(hass, "cost_today").attributes["buy_price"] == 0.31
    assert _value(hass, "cost_today") == pytest.approx(0.25 * 0.31, abs=0.006)


@pytest.mark.parametrize(
    "extra_options",
    [
        {
            CONF_PRICE_BUY_SENSOR: None,
            CONF_PRICE_SELL_SENSOR: None,
            CONF_GRID_POWER_SENSOR: None,
            CONF_PUMP_POWER_SENSOR: None,
            CONF_PRICE_BUY_FIXED: 0.15,
            CONF_PUMP_NOMINAL_POWER: 600.0,
        }
    ],
)
async def test_a_fixed_price_and_the_nominal_power_without_sensors(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    freezer.move_to(START)
    set_sources(hass, pump="on")
    await setup_entry(hass, mock_entry)
    await run(hass, freezer, 60)
    assert _value(hass, "pump_energy_today") == pytest.approx(0.6, abs=0.02)
    assert _value(hass, "cost_today") == pytest.approx(0.09, abs=0.006)
    assert _sensor(hass, "cost_today").attributes["now"]["basis"] == "none"


@pytest.mark.parametrize("extra_options", [{CONF_COOPERATIVE: True}])
async def test_the_energy_coordinator_tells_what_the_pump_runs_on(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    """Without a meter: SolarSplit says the pump runs on surplus, or on grid."""
    freezer.move_to(START)
    _prices(hass, buy=0.20, sell=0.06)
    hass.states.async_set(POWER, "480", {"unit_of_measurement": "W"})
    set_sources(hass, pump="on")
    peer = FakeSolarSplit(hass)
    await setup_entry(hass, mock_entry)
    state = {"managed": True, "reason": None, "on": True, "cause": "fits"}
    await _with_peer(hass, freezer, peer, 31, state)
    today = _sensor(hass, "cost_today")
    assert today.attributes["now"]["basis"] == "energy_coordinator"
    assert today.attributes["now"]["from_solar"] == 480.0
    assert today.attributes["solar_kwh"] == pytest.approx(0.24, abs=0.02)

    await _with_peer(hass, freezer, peer, 30, {**state, "cause": "grid_fill"})
    today = _sensor(hass, "cost_today")
    assert today.attributes["now"]["from_grid"] == 480.0
    assert today.attributes["grid_kwh"] == pytest.approx(0.24, abs=0.02)


# --- products ---------------------------------------------------------------


async def test_the_products_cost_by_dose_by_hand_and_by_task(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    freezer.move_to(START)
    async_mock_service(hass, "notify", "phone")
    _prices(hass)
    _power(hass, 480.0, 2000.0)
    set_sources(hass, pump="on", ph="7.0")
    await setup_entry(hass, mock_entry)
    checked(mock_entry)
    seen_low(mock_entry, 7.0)
    # A 20 L bottle of chlorine for 14 (0.70 a litre), acid for 9 (0.45), 5 kg
    # of dichlor for 32, 5 kg of pH increaser for 12.50 (2.50 a kg).
    await _number(hass, "chlorine_price", 14.0)
    await _number(hass, "acid_price", 9.0)
    await _number(hass, "granular_price", 32.0)
    await _number(hass, "ph_increaser_price", 12.5)
    price = hass.states.get("number.poolwise_chlorine_price")
    assert price.attributes["unit_price"] == 0.7
    assert price.attributes["unit"] == "L"
    assert price.attributes["unit_of_measurement"] == "EUR"
    package = hass.states.get("number.poolwise_chlorine_package")
    assert float(package.state) == 20.0  # the bottle in use
    assert hass.states.get("number.poolwise_granular_package").state == "5.0"
    assert hass.states.get("number.poolwise_tablets_package").state == "25.0"
    await run(hass, freezer, 20, ph=7.0)

    # A dose of the peristaltic pump: the counter moves 150 mL.
    hass.states.async_set(CHLORINE_COUNTER, "3150", {"unit_of_measurement": "mL"})
    await run(hass, freezer, 1, ph=7.0)
    today = _sensor(hass, "cost_today")
    assert today.attributes["amounts"] == {"chlorine": 150.0}
    assert today.attributes["products"] == {"chlorine": pytest.approx(0.1, abs=0.006)}

    # Logged by hand: 400 mL of acid and 160 g of granules.
    await _call(hass, "log_manual_dose", product="acid", volume=400)
    await _call(hass, "log_manual_dose", product="granular", amount=160)
    products = _sensor(hass, "cost_today").attributes["products"]
    assert products["acid"] == pytest.approx(0.18)
    assert products["granular"] == pytest.approx(1.02, abs=0.006)

    # A task marked as done: the pH increaser it asked for.
    task = _open(hass)["raise_ph"]
    assert task["amount"] > 0
    await hass.services.async_call(
        "todo",
        "update_item",
        {"entity_id": TODO, "item": task["uid"], "status": "completed"},
        blocking=True,
    )
    await hass.async_block_till_done()
    today = _sensor(hass, "cost_today")
    expected = task["amount"] / 1000.0 * 2.5
    assert today.attributes["products"]["ph_increaser"] == pytest.approx(
        expected, abs=0.006
    )
    assert today.attributes["amounts"]["ph_increaser"] == task["amount"]
    total = 0.105 + 0.18 + 1.024 + expected
    assert _value(hass, "product_cost_today") == pytest.approx(total, abs=0.011)
    # The whole cost is that and the energy of the pump meanwhile.
    energy = _value(hass, "electricity_cost_today")
    assert energy > 0
    assert _value(hass, "cost_today") == pytest.approx(total + energy, abs=0.02)
    assert _value(hass, "cost_year") == pytest.approx(total + energy, abs=0.02)


@pytest.mark.parametrize(
    "extra_options", [{CONF_TABLETS_PRICE_SENSOR: "input_number.tablets_tub"}]
)
async def test_a_sensor_of_the_user_gives_the_price_of_a_package(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    freezer.move_to(START)
    hass.states.async_set("input_number.tablets_tub", "30")
    _prices(hass)
    _power(hass, 480.0, 2000.0)
    set_sources(hass, pump="on")
    await setup_entry(hass, mock_entry)
    await _number(hass, "tablets_price", 99.0)  # the sensor wins over it
    price = hass.states.get("number.poolwise_tablets_price")
    assert price.attributes["price_source"] == "sensor"
    assert price.attributes["unit_price"] == 1.2  # 30 for 25 tablets
    await _call(hass, "log_manual_dose", product="tablets", amount=2)
    assert _sensor(hass, "cost_today").attributes["products"] == {"tablets": 2.4}


async def test_the_days_close_into_the_month_and_the_average(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    freezer.move_to(START)
    _prices(hass)
    _power(hass, 0.0, 0.0)
    set_sources(hass, pump="off")
    await setup_entry(hass, mock_entry)
    await _number(hass, "chlorine_price", 14.0)
    await _call(hass, "log_manual_dose", product="chlorine", volume=1000)
    assert _value(hass, "cost_today") == 0.7
    assert _sensor(hass, "cost_daily_average").state == "unknown"

    freezer.tick(timedelta(days=1))
    await run(hass, freezer, 1)
    assert _sensor(hass, "cost_today").state == "unknown"  # nothing spent yet
    assert _value(hass, "cost_month") == 0.7
    assert _value(hass, "cost_daily_average") == 0.7
    assert _sensor(hass, "cost_daily_average").attributes["unit_of_measurement"] == (
        "EUR/d"
    )
    await _call(hass, "log_manual_dose", product="chlorine", volume=500)
    assert _value(hass, "cost_today") == 0.35
    assert _value(hass, "cost_month") == 1.05

    freezer.tick(timedelta(days=15))  # into January
    await run(hass, freezer, 1)
    assert _sensor(hass, "cost_month").state == "unknown"
    assert _sensor(hass, "cost_year").state == "unknown"
    assert _value(hass, "cost_daily_average") == pytest.approx(0.525, abs=0.006)
    history = mock_entry.runtime_data.cost.history
    assert [day["total"] for day in history] == [0.7, 0.35]


# --- the cheapest hours -----------------------------------------------------


async def test_the_hours_the_sun_does_not_cover_go_in_the_cheapest_hours(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    """Never fewer than the guaranteed hours, and never past their deadline."""
    local = dt_util.as_local(START).replace(hour=7, minute=0)
    freezer.move_to(local)
    _prices(hass, hourly=_hourly())
    _power(hass, 0.0, 0.0)
    set_sources(hass, pump="off", water="24.0")
    await setup_entry(hass, mock_entry)
    await run(hass, freezer, 2)

    data = mock_entry.runtime_data
    guaranteed = data.target.guaranteed
    deadline = dt_util.as_local(data.deadline)
    assert guaranteed > 0
    plan = _sensor(hass, "cheapest_hours")
    assert plan.attributes["source"] == "prices"
    assert plan.attributes["hours_missing"] == pytest.approx(guaranteed, abs=0.05)
    slots = [
        (
            dt_util.as_local(datetime.fromisoformat(slot["start"])),
            dt_util.as_local(datetime.fromisoformat(slot["end"])),
            slot["price"],
        )
        for slot in plan.attributes["slots"]
    ]
    planned = sum((end - start).total_seconds() for start, end, _ in slots) / 3600.0
    # Every guaranteed hour has its place, all of them before the deadline.
    assert planned == pytest.approx(guaranteed, abs=0.05)
    assert all(end <= deadline for _, end, _ in slots)
    assert all(start >= dt_util.now() for start, _, _ in slots)
    # The three cheap hours of the midday are all taken; the rest, at the
    # price of any other hour, as early as they come.
    assert guaranteed > 3
    cheap = [slot for slot in slots if slot[2] == pytest.approx(0.08)]
    assert [(start.hour, end.hour) for start, end, _ in cheap] == [(12, 15)]
    dear = sum(
        (end - start).total_seconds() for start, end, price in slots if price > 0.1
    )
    assert dear / 3600.0 == pytest.approx(guaranteed - 3.0, abs=0.05)
    assert plan.attributes["mean_price"] < 0.22
    assert datetime.fromisoformat(plan.state) == slots[0][0]
    explanation = _sensor(hass, "explanation").attributes["text"]
    assert "go in the cheapest hours before the deadline: " in explanation
    assert "12:00-15:00" in explanation

    # At 10:30, with the dear hours of the morning behind, it is not one of
    # them: the three cheap ones are still to come.
    data.runtime.seconds = (guaranteed - 3.0) * 3600.0
    freezer.move_to(local.replace(hour=10, minute=30))
    await run(hass, freezer, 1)
    assert hass.states.get("binary_sensor.poolwise_cheap_hour").state == "off"
    assert _sensor(hass, "cheapest_hours").attributes["mean_price"] == 0.08

    # At 12:30 it is one of them.
    freezer.move_to(local.replace(hour=12, minute=30))
    await run(hass, freezer, 1)
    assert hass.states.get("binary_sensor.poolwise_cheap_hour").state == "on"

    # Once the guaranteed hours are done nothing more is bought.
    data.runtime.seconds = guaranteed * 3600.0 + 60
    await run(hass, freezer, 1)
    plan = _sensor(hass, "cheapest_hours")
    assert plan.attributes["hours_to_buy"] == 0.0
    assert plan.attributes["slots"] == []
    assert hass.states.get("binary_sensor.poolwise_cheap_hour").state == "off"
    assert data.target.guaranteed == guaranteed  # the cost never lowers them


@pytest.mark.parametrize("extra_options", [{CONF_COOPERATIVE: True}])
async def test_with_solarsplit_the_plan_is_its_own_with_the_prices(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    local = dt_util.as_local(START).replace(hour=7, minute=0)
    freezer.move_to(local)
    _prices(hass, hourly=_hourly())
    _power(hass, 0.0, 0.0)
    set_sources(hass, pump="off", water="24.0")
    peer = FakeSolarSplit(hass)
    await setup_entry(hass, mock_entry)
    await _with_peer(hass, freezer, peer, 2)
    noon = local.replace(hour=13)
    peer.send(
        "load_plan",
        {
            "slots": [
                {
                    "start": local.replace(hour=10).isoformat(),
                    "end": local.replace(hour=12).isoformat(),
                    "source": "solar",
                },
                {
                    "start": noon.isoformat(),
                    "end": (noon + timedelta(hours=1)).isoformat(),
                    "source": "grid",
                },
            ],
            "running_until": None,
        },
    )
    await _with_peer(hass, freezer, peer, 1)
    plan = _sensor(hass, "cheapest_hours")
    assert plan.attributes["source"] == "energy_coordinator"
    assert plan.attributes["hours_solar_expected"] == 2.0
    assert len(plan.attributes["slots"]) == 1
    assert plan.attributes["slots"][0]["price"] == 0.08
    assert plan.attributes["mean_price"] == 0.08
    explanation = _sensor(hass, "explanation").attributes["text"]
    assert "SolarSplit buys the 1 h the sun does not cover" in explanation
    assert "13:00-14:00, at 0.08 EUR/kWh" in explanation
    # The need sent is the same as ever: the protocol is not touched.
    need = peer.last("load_need")
    assert need["policy"] == "cheapest"
    assert need["guaranteed_h"] == mock_entry.runtime_data.target.guaranteed


# --- the cheapest alternative by hand ---------------------------------------


async def test_the_cheapest_alternative_by_hand_is_marked(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    freezer.move_to(START)
    async_mock_service(hass, "notify", "phone")
    _prices(hass)
    _power(hass, 480.0, 2000.0)
    set_sources(hass, pump="on", water="14.0", ph="7.3", orp="397")
    await setup_entry(hass, mock_entry)
    checked(mock_entry, "orp")
    await run(hass, freezer, 30, ph=7.3, orp=397)

    # Without prices: the suggestion of always, and no cost.
    suggestion = _sensor(hass, "manual_suggestion")
    kinds = {s["kind"]: s for s in suggestion.attributes["suggestions"]}
    assert kinds["liquid"]["amount"] == 560 and kinds["granular"]["amount"] == 160
    assert kinds["liquid"]["cost_eur"] is None
    assert suggestion.attributes["cheapest"] is None
    steps = len(suggestion.attributes["steps"])

    # 560 mL of liquid at 0.70 a litre: 0.39. 160 g of dichlor at 6.40 a kg: 1.02.
    await _number(hass, "chlorine_price", 14.0)
    await _number(hass, "granular_price", 32.0)
    await _number(hass, "tablets_price", 30.0)
    await run(hass, freezer, 1, ph=7.3, orp=397)
    suggestion = _sensor(hass, "manual_suggestion")
    kinds = {s["kind"]: s for s in suggestion.attributes["suggestions"]}
    assert kinds["liquid"]["cost_eur"] == 0.39
    assert kinds["granular"]["cost_eur"] == 1.02
    assert kinds["tablets"]["cost_eur"] == kinds["tablets"]["amount"] * 1.2
    assert kinds["liquid"]["cheapest"] is True
    assert kinds["granular"]["cheapest"] is False
    assert kinds["tablets"]["cheapest"] is False  # they keep it up afterwards
    cheapest = suggestion.attributes["cheapest"]
    assert (cheapest["kind"], cheapest["amount"], cheapest["cost_eur"]) == (
        "liquid",
        560,
        0.39,
    )
    assert suggestion.attributes["cost_eur"] == 0.39
    assert len(suggestion.attributes["steps"]) == steps + 1
    last = suggestion.attributes["steps"][-1]
    assert last.startswith("The cheapest: 560 mL of liquid chlorine, about 0.39 EUR")
    assert "1.02 EUR" in last

    # Dear liquid: the granules are now the cheapest.
    await _number(hass, "chlorine_price", 60.0)
    await run(hass, freezer, 1, ph=7.3, orp=397)
    suggestion = _sensor(hass, "manual_suggestion")
    assert suggestion.attributes["cheapest"]["kind"] == "granular"
    assert suggestion.attributes["cheapest"]["amount"] == 160
    # The amounts themselves never change with the prices.
    kinds = {s["kind"]: s for s in suggestion.attributes["suggestions"]}
    assert kinds["liquid"]["amount"] == 560 and kinds["granular"]["amount"] == 160


async def test_the_ph_increaser_has_its_cost_too(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    freezer.move_to(START)
    async_mock_service(hass, "notify", "phone")
    set_sources(hass, pump="on", ph="7.0")
    await setup_entry(hass, mock_entry)
    checked(mock_entry)
    seen_low(mock_entry, 7.0)
    await _number(hass, "ph_increaser_price", 12.5)
    await run(hass, freezer, 20, ph=7.0)
    entry = _sensor(hass, "manual_suggestion").attributes["suggestions"][0]
    assert entry["kind"] == "ph_up"
    assert entry["cost_eur"] == pytest.approx(entry["amount"] / 1000 * 2.5, abs=0.006)


# --- hours of filtration against chlorine -----------------------------------


def _days(count: int, saved: float) -> list[BalanceDay]:
    rng = random.Random(3)
    days = []
    for index in range(count):
        hours = 6.0 + 1.5 * (index % 5)  # 6 to 12 h
        water, uv = 24.0 + rng.uniform(-2, 3), 6.0 + rng.uniform(-2, 2)
        chlorine = 700 - saved * hours + 15 * (water - 24) + 25 * (uv - 6)
        days.append(
            BalanceDay(
                f"2026-10-{index + 1:02d}",
                hours,
                chlorine + rng.gauss(0, 12),
                water,
                uv,
            )
        )
    return days


@pytest.mark.automatic_default
async def test_the_balance_decides_nothing_without_data(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    freezer.move_to(START)
    _prices(hass, hourly=_hourly())
    _power(hass, 480.0, 2000.0)
    set_sources(hass, pump="on", water="24.0")
    await setup_entry(hass, mock_entry)
    await _number(hass, "chlorine_price", 50.0)
    await run(hass, freezer, 16)
    balance = _sensor(hass, "hours_chlorine_balance")
    assert balance.state == "none"
    assert balance.attributes["days"] == 0
    assert balance.attributes["extra_hours"] == 0.0
    assert balance.attributes["choice"] == "few_days"
    data = mock_entry.runtime_data
    planned = data.hours.planned()
    assert data.target.base == planned  # the hours of always


async def _hours_with(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    chlorine_bottle: float,
) -> tuple[float, float]:
    """The hours of the day without the balance and with it, with data."""
    local = dt_util.as_local(START).replace(hour=1, minute=0)
    freezer.move_to(local)
    _prices(hass, hourly=_hourly())
    _power(hass, 480.0, 2000.0)
    set_sources(hass, pump="on", water="16.0")
    await setup_entry(hass, mock_entry)
    await _number(hass, "chlorine_price", chlorine_bottle)
    await run(hass, freezer, 16)  # the water is read with the pump running
    data = mock_entry.runtime_data
    before = data.hours.planned()
    assert before is not None and data.target.base == before
    data.cost.balance_days = _days(45, 40.0)
    data.cost._fit = None
    freezer.tick(timedelta(days=1))  # a new filtration day decides again
    await run(hass, freezer, 16)
    return before, data.target.base


@pytest.mark.automatic_default
async def test_with_data_more_hours_when_they_are_cheaper_than_the_chlorine(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    """An hour at 0.08 costs 0.04 and saves 40 mL: 0.10 with chlorine at 2.50."""
    before, after = await _hours_with(hass, mock_entry, freezer, 50.0)
    data = mock_entry.runtime_data
    settings = data.filtration_settings
    balance = _sensor(hass, "hours_chlorine_balance")
    assert balance.state == "high"
    assert balance.attributes["saved_ml_per_hour"] == pytest.approx(40.0, abs=6.0)
    assert balance.attributes["choice"] == "hours_cheaper"
    extra = balance.attributes["extra_hours"]
    assert 0 < extra <= 2.0
    assert after == pytest.approx(min(before + extra, settings.max_hours))
    assert after >= before  # hours are only ever added
    assert after <= settings.max_hours
    assert balance.attributes["hour_cost"] == pytest.approx(0.0384, abs=0.001)
    assert balance.attributes["chlorine_saved_cost"] == pytest.approx(0.1, abs=0.02)
    text = _sensor(hass, "explanation").attributes["text"]
    assert "h more because they cost less than the chlorine they save" in text


@pytest.mark.automatic_default
async def test_with_data_and_cheap_chlorine_the_hours_stay(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    """40 mL of chlorine at 0.70 a litre are 0.03: the hour is dearer."""
    before, after = await _hours_with(hass, mock_entry, freezer, 14.0)
    balance = _sensor(hass, "hours_chlorine_balance")
    assert balance.state == "high"
    assert balance.attributes["choice"] == "hours_dearer"
    assert balance.attributes["extra_hours"] == 0.0
    assert after == before  # never fewer than what the quality asks for


@pytest.mark.automatic_default
@pytest.mark.parametrize("extra_options", [{CONF_COST_BALANCE: False}])
async def test_the_balance_only_keeps_the_data_when_it_is_off(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    before, after = await _hours_with(hass, mock_entry, freezer, 50.0)
    assert after == before
    balance = _sensor(hass, "hours_chlorine_balance")
    assert balance.state == "high"
    assert balance.attributes["enabled"] is False
    assert balance.attributes["extra_hours"] == 0.0


# --- without prices ---------------------------------------------------------


@pytest.mark.parametrize(
    "extra_options",
    [
        {
            CONF_PRICE_BUY_SENSOR: None,
            CONF_PRICE_SELL_SENSOR: None,
            CONF_GRID_POWER_SENSOR: None,
            CONF_PUMP_POWER_SENSOR: None,
        }
    ],
)
async def test_without_prices_everything_works_as_before(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    freezer.move_to(START)
    async_mock_service(hass, "notify", "phone")
    set_sources(hass, pump="on", water="14.0", ph="7.3", orp="397")
    await setup_entry(hass, mock_entry)
    checked(mock_entry, "orp")
    await run(hass, freezer, 30, ph=7.3, orp=397)
    await _call(hass, "log_manual_dose", product="acid", volume=200)

    for key in (
        "cost_today",
        "cost_month",
        "cost_year",
        "electricity_cost_today",
        "product_cost_today",
        "pump_energy_today",
        "pump_solar_share",
        "cost_daily_average",
        "cheapest_hours",
    ):
        assert _sensor(hass, key).state == "unknown", key
    assert hass.states.get("binary_sensor.poolwise_cheap_hour").state == "unknown"
    assert _sensor(hass, "hours_chlorine_balance").state == "none"
    for product in ("acid", "chlorine", "granular", "tablets", "ph_increaser"):
        assert hass.states.get(f"number.poolwise_{product}_price").state == "unknown"
    # The amounts are still counted, and the suggestion is the one of always.
    today = _sensor(hass, "cost_today")
    assert today.attributes["amounts"] == {"acid": 200.0}
    assert today.attributes["products"] == {}
    suggestion = _sensor(hass, "manual_suggestion")
    assert suggestion.state == "liquid"
    assert suggestion.attributes["amount"] == 560
    assert suggestion.attributes["cheapest"] is None
    assert "cheapest" not in " ".join(suggestion.attributes["steps"])
    assert "cheapest hours" not in _sensor(hass, "explanation").attributes["text"]
    diagnostics = mock_entry.runtime_data.cost.diagnostics()
    assert diagnostics["prices"]["buy"]["now"] is None


# --- options and a run that can wait ----------------------------------------


@pytest.mark.parametrize(
    "extra_options", [{CONF_PRICE_BUY_SENSOR: None, CONF_PRICE_SELL_SENSOR: None}]
)
async def test_the_cost_is_set_from_the_options(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    """The usual price sensors are offered, and every option can be set."""
    freezer.move_to(START)
    hass.states.async_set("sensor.pvpc", "0.14", {"unit_of_measurement": "€/kWh"})
    set_sources(hass, pump="off")
    await setup_entry(hass, mock_entry)

    flow = await hass.config_entries.options.async_init(mock_entry.entry_id)
    assert "cost" in flow["menu_options"]
    flow = await hass.config_entries.options.async_configure(
        flow["flow_id"], {"next_step_id": "cost"}
    )
    assert flow["type"] is FlowResultType.FORM
    suggested = {
        str(key): (key.description or {}).get("suggested_value")
        for key in flow["data_schema"].schema
    }
    # The sensor that exists is offered; the one that does not is not.
    assert suggested[CONF_PRICE_BUY_SENSOR] == "sensor.pvpc"
    assert suggested[CONF_PRICE_SELL_SENSOR] is None
    assert suggested[CONF_COST_BALANCE] is True
    done = await hass.config_entries.options.async_configure(
        flow["flow_id"],
        {
            CONF_PRICE_BUY_SENSOR: "sensor.pvpc",
            CONF_PRICE_BUY_FIXED: 0.15,
            CONF_PUMP_NOMINAL_POWER: 500,
            CONF_COST_BALANCE: False,
            CONF_TABLETS_PRICE_SENSOR: "input_number.tablets_tub",
        },
    )
    assert done["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    options = mock_entry.options
    assert options[CONF_PRICE_BUY_SENSOR] == "sensor.pvpc"
    assert options[CONF_PRICE_SELL_SENSOR] is None
    assert options[CONF_PUMP_NOMINAL_POWER] == 500
    assert options[CONF_COST_BALANCE] is False
    assert options[CONF_TABLETS_PRICE_SENSOR] == "input_number.tablets_tub"
    assert mock_entry.runtime_data.cost.price("buy") == 0.14


async def test_a_run_that_can_wait_waits_for_a_cheaper_hour(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    """An hour a tenth cheaper within three hours is worth the wait."""
    local = dt_util.as_local(START).replace(hour=10, minute=0)
    freezer.move_to(local)
    _prices(hass, hourly=_hourly())  # dear until 12:00, cheap from 12 to 15
    _power(hass, 0.0, 0.0)
    set_sources(hass, pump="off")
    await setup_entry(hass, mock_entry)
    cost = mock_entry.runtime_data.cost
    wait = timedelta(hours=3)
    assert cost.cheaper_soon(dt_util.utcnow(), wait) is True
    # At 12:30 the hour is already a cheap one.
    assert cost.cheaper_soon(
        dt_util.as_utc(local.replace(hour=12, minute=30)), wait
    ) is (False)
    # At 16:00 nothing cheaper comes within three hours.
    assert cost.cheaper_soon(dt_util.as_utc(local.replace(hour=16)), wait) is False
    # Without the prices of the day nothing is waited for.
    _prices(hass)
    assert cost.cheaper_soon(dt_util.utcnow(), wait) is False
