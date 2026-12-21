"""The smart mode on a running Home Assistant."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any
from unittest.mock import patch

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant, ServiceCall, SupportsResponse
from homeassistant.util import dt as dt_util
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.poolwise.const import (
    CONF_AIR_TEMPERATURE_SENSOR,
    CONF_ENVIRONMENT_MAX_AGE,
    CONF_SMART_MIN_SHARE,
    CONF_UV_SENSOR,
    CONF_WEATHER_ENTITY,
    DOMAIN,
)
from custom_components.poolwise.diagnostics import (
    async_get_config_entry_diagnostics,
)
from custom_components.poolwise.model.pool import FiltrationBin, bin_of
from custom_components.poolwise.smart import SmartManager, samples_from_history

from .conftest import PUMP, FakeDoser, run, set_mode, set_sources, setup_entry

START = datetime(2026, 7, 1, 8, 0, tzinfo=UTC)
AIR = "sensor.outdoor_temperature"
UV = "sensor.uv_index"
WEATHER = "weather.home"


@pytest.fixture
def entry_options(entry_options: dict[str, Any]) -> dict[str, Any]:
    """Air temperature, UV index and a weather entity.

    The sensors of these tests report once, so their readings stay valid for
    a whole day.
    """
    return {
        **entry_options,
        CONF_ENVIRONMENT_MAX_AGE: 1440,
        CONF_AIR_TEMPERATURE_SENSOR: AIR,
        CONF_UV_SENSOR: UV,
        CONF_WEATHER_ENTITY: WEATHER,
    }


def _sensor(hass: HomeAssistant, key: str):
    return hass.states.get(f"sensor.poolwise_{key}")


async def _filtration_mode(hass: HomeAssistant, mode: str) -> None:
    await hass.services.async_call(
        "select",
        "select_option",
        {"entity_id": "select.poolwise_filtration_mode", "option": mode},
        blocking=True,
    )
    await hass.async_block_till_done()


def _environment(hass: HomeAssistant, air: str = "30", uv: str = "6") -> None:
    hass.states.async_set(AIR, air, {"unit_of_measurement": "°C"})
    hass.states.async_set(UV, uv)


async def test_smart_mode_starts_in_shadow_with_the_basic_hours(
    hass: HomeAssistant, mock_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    freezer.move_to(START)
    set_sources(hass, pump="on", water="24.0")
    _environment(hass)
    await setup_entry(hass, mock_entry)
    await run(hass, freezer, 15)

    assert (
        hass.states.get("select.poolwise_filtration_mode").state == "automatic_shadow"
    )
    assert float(_sensor(hass, "guaranteed_hours").state) == 12
    smart = _sensor(hass, "smart_hours")
    assert float(smart.state) == 12
    assert smart.attributes["learned"] is False
    assert smart.attributes["shadow"] is True
    confidence = _sensor(hass, "model_confidence")
    assert confidence.state == "learning"
    assert confidence.attributes["thermal"] == "learning"
    assert confidence.attributes["thermal_air"] == 0.15
    assert float(_sensor(hass, "ph_drift").state) == pytest.approx(0.05)


async def test_learned_hours_in_shadow_and_acting(
    hass: HomeAssistant, mock_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    freezer.move_to(START)
    set_sources(hass, pump="on", water="24.0")
    await setup_entry(hass, mock_entry)
    coordinator = mock_entry.runtime_data
    coordinator.smart.model.bins[bin_of(24.0)] = FiltrationBin(hours=9.0, days=30)
    await run(hass, freezer, 15)

    # Shadow: the basic hours are applied and the explanation says what the
    # model would do.
    assert float(_sensor(hass, "guaranteed_hours").state) == 12
    assert float(_sensor(hass, "smart_hours").state) == 9
    assert _sensor(hass, "smart_hours").attributes["learned"] is True
    assert _sensor(hass, "smart_hours").attributes["table"] == {"24": 9.0}
    text = _sensor(hass, "explanation").attributes["text"]
    assert "Automatic mode in shadow: it would filter 9 h instead of 12 h." in text

    await _filtration_mode(hass, "automatic")
    assert float(_sensor(hass, "guaranteed_hours").state) == 9
    assert float(_sensor(hass, "maximum_hours").state) == 11
    target = _sensor(hass, "guaranteed_hours")
    assert target.attributes["reason"] == "automatic"
    assert target.attributes["base_reason"] == "smart"
    assert _sensor(hass, "smart_hours").attributes["applied"] is True
    text = _sensor(hass, "explanation").attributes["text"]
    assert "9 h: water at 24 °C." in text
    assert "shadow" not in text

    await _filtration_mode(hass, "basic")
    assert float(_sensor(hass, "guaranteed_hours").state) == 12
    assert _sensor(hass, "guaranteed_hours").attributes["reason"] == "maximum"


async def test_learned_hours_cannot_cross_the_hard_limits(
    hass: HomeAssistant, mock_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    freezer.move_to(START)
    set_sources(hass, pump="on", water="24.0")
    await setup_entry(hass, mock_entry)
    coordinator = mock_entry.runtime_data
    await _filtration_mode(hass, "automatic")

    # A model gone wrong asks for half an hour: never below half the basic rule.
    coordinator.smart.model.bins[bin_of(24.0)] = FiltrationBin(hours=0.5, days=30)
    await run(hass, freezer, 15)
    assert float(_sensor(hass, "guaranteed_hours").state) == 6

    # The lower limit is an option: 75 % of the basic rule.
    hass.config_entries.async_update_entry(
        mock_entry, options={**mock_entry.options, CONF_SMART_MIN_SHARE: 75}
    )
    assert await hass.config_entries.async_reload(mock_entry.entry_id)
    await hass.async_block_till_done()
    coordinator = mock_entry.runtime_data
    # The hours are worked out again with the new rule, the same day.
    assert float(_sensor(hass, "guaranteed_hours").state) == 9

    # Or for a whole day: never above the configured maximum.
    coordinator.smart.model.bins[bin_of(18.0)] = FiltrationBin(hours=24.0, days=30)
    hass.states.async_set("sensor.pool_temp", "18.0", {"unit_of_measurement": "°C"})
    await run(hass, freezer, 15)
    assert float(_sensor(hass, "guaranteed_hours").state) == 12

    # Winter and away rules are not learned.
    coordinator.smart.model.bins[bin_of(12.0)] = FiltrationBin(hours=10.0, days=30)
    hass.states.async_set("sensor.pool_temp", "12.0", {"unit_of_measurement": "°C"})
    await run(hass, freezer, 15)
    assert float(_sensor(hass, "guaranteed_hours").state) == 2
    assert _sensor(hass, "guaranteed_hours").attributes["base_reason"] == "winter"


async def test_a_day_is_learned_when_it_ends(
    hass: HomeAssistant, mock_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    freezer.move_to(datetime(2026, 7, 1, 20, 0, tzinfo=dt_util.DEFAULT_TIME_ZONE))
    set_sources(hass, pump="on", water="24.0", ph="7.40", orp="700")
    _environment(hass, air="30")
    await setup_entry(hass, mock_entry)
    coordinator = mock_entry.runtime_data
    # Yesterday the water was at 23.5 °C.
    coordinator.smart.accumulator.water_before = 23.5
    for minute in range(250):
        await run(hass, freezer, 1, ph=7.40 + minute * 0.0002, orp=700 - minute * 0.05)

    learned = coordinator.smart.last_learned
    assert learned["day"] == "2026-07-01"
    assert set(learned["models"]) == {"thermal", "ph", "chlorine", "filtration"}
    assert learned["stable"] is True
    assert learned["pump_hours"] == pytest.approx(4.0, abs=0.05)
    model = coordinator.smart.model
    assert model.days == 1
    assert model.thermal.samples == 1
    assert model.ph.samples == 1
    assert model.bins[bin_of(24.0)].days == 1
    # The new day started with yesterday's water as its reference.
    assert coordinator.smart.accumulator.day == "2026-07-02"
    assert coordinator.smart.accumulator.water_before == 24.0
    assert _sensor(hass, "model_confidence").attributes["days"] == 1


async def test_forecast_of_tomorrow_from_the_weather_entity(
    hass: HomeAssistant, mock_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    freezer.move_to(START)
    calls: list[ServiceCall] = []

    async def _forecasts(call: ServiceCall) -> dict[str, Any]:
        calls.append(call)
        today = dt_util.now().replace(hour=12, minute=0, second=0, microsecond=0)
        return {
            WEATHER: {
                "forecast": [
                    {"datetime": today.isoformat(), "temperature": 30, "templow": 20},
                    {
                        "datetime": (today + timedelta(days=1)).isoformat(),
                        "temperature": 36,
                        "templow": 24,
                        "uv_index": 9,
                    },
                ]
            }
        }

    hass.services.async_register(
        "weather", "get_forecasts", _forecasts, supports_response=SupportsResponse.ONLY
    )
    set_sources(hass, pump="on", water="22.0")
    _environment(hass, air="26")
    hass.states.async_set(WEATHER, "sunny")
    await setup_entry(hass, mock_entry)
    await run(hass, freezer, 15)
    await hass.async_block_till_done(wait_background_tasks=True)
    await run(hass, freezer, 1)

    forecast = _sensor(hass, "water_temperature_forecast")
    # Prior of the model: 0.15 °C per degree of air over water.
    assert float(forecast.state) == pytest.approx(22.0 + 0.15 * (30.0 - 22.0))
    assert forecast.attributes["air_temperature"] == 30.0
    assert forecast.attributes["uv_index"] == 9
    assert forecast.attributes["source"] == "weather"
    # 23.2 °C tomorrow: 11.5 hours with the basic rule.
    assert float(_sensor(hass, "tomorrow_hours").state) == 11.5
    # The forecast is asked for once an hour, not every minute.
    daily = [call for call in calls if call.data["type"] == "daily"]
    await run(hass, freezer, 30)
    assert len([call for call in calls if call.data["type"] == "daily"]) == len(daily)
    await run(hass, freezer, 40)
    assert len([call for call in calls if call.data["type"] == "daily"]) > len(daily)


async def test_forecast_without_a_weather_entity_uses_today(
    hass: HomeAssistant, mock_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    freezer.move_to(START)
    set_sources(hass, pump="on", water="22.0")
    _environment(hass, air="18")
    await setup_entry(hass, mock_entry)
    await run(hass, freezer, 30)
    assert _sensor(hass, "water_temperature_forecast").state == "unknown"
    await run(hass, freezer, 45)
    forecast = _sensor(hass, "water_temperature_forecast")
    assert float(forecast.state) == pytest.approx(22.0 + 0.15 * (18.0 - 22.0))
    assert forecast.attributes["source"] == "today"


def test_samples_from_history() -> None:
    rows = {
        "2026-06-01": {"water": 22.0, "air": 25.0, "ph": 7.40, "acid_ml": 100.0},
        "2026-06-02": {"water": 22.6, "air": 27.0, "ph": 7.45, "uv": 7.0},
        "2026-06-04": {"water": 24.0, "air": 29.0},
        "2026-06-05": {"water": 24.5, "air": 30.0, "orp": 690.0, "chlorine_ml": 80.0},
    }
    samples = samples_from_history(rows)
    assert [sample.day for sample in samples] == ["2026-06-02", "2026-06-05"]
    first = samples[0]
    assert (first.water_before, first.water, first.air, first.uv) == (
        22.0,
        22.6,
        27.0,
        7.0,
    )
    assert (first.ph_start, first.ph_end) == (7.40, 7.45)
    assert first.acid_ml == 50.0
    assert samples[1].chlorine_ml == 40.0
    assert samples[1].orp_start is None


def _history(days: int) -> dict[str, dict[str, float]]:
    """Daily statistics of a pool that follows the air with a gain of 0.25."""
    rows: dict[str, dict[str, float]] = {}
    water = 20.0
    day = datetime(2026, 7, 1, tzinfo=UTC).date() - timedelta(days=days)
    for index in range(days):
        air = 26.0 + 5.0 * ((index * 7) % 11 - 5) / 5
        water += 0.25 * (air - water)
        rows[(day + timedelta(days=index)).isoformat()] = {
            "water": water,
            "air": air,
            "ph": 7.4 + 0.01 * (index % 5),
            "orp": 700.0 - 5 * (index % 4),
        }
    return rows


async def test_history_is_imported_once_and_reset_forgets_it(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
) -> None:
    freezer.move_to(START)
    set_sources(hass, pump="on", water="24.0")
    _environment(hass)
    with patch.object(
        SmartManager, "_async_daily_statistics", return_value=_history(90)
    ) as fetch:
        await setup_entry(hass, mock_entry)
        await hass.async_block_till_done(wait_background_tasks=True)
        coordinator = mock_entry.runtime_data
        model = coordinator.smart.model
        assert fetch.call_count == 1
        assert model.imported_days == 89
        assert model.thermal.samples == 89
        assert model.thermal.theta[1] == pytest.approx(0.25, abs=0.03)
        # The filtration hours are not learned from the history.
        assert model.bins == {}
        await run(hass, freezer, 2)
        attributes = _sensor(hass, "model_confidence").attributes
        assert attributes["thermal"] == "high"
        assert attributes["imported_days"] == 89
        assert attributes["filtration"] == "learning"
        assert _sensor(hass, "model_confidence").state == "learning"

        # A reload does not import again.
        assert await hass.config_entries.async_reload(mock_entry.entry_id)
        await hass.async_block_till_done(wait_background_tasks=True)
        assert fetch.call_count == 1
        coordinator = mock_entry.runtime_data
        assert coordinator.smart.model.thermal.samples == 89

        # Learned responses and the model go with "Reset learning".
        coordinator.dosing.controller.states["acid"].responses = [0.001, 0.0012]
        await hass.services.async_call(
            "button",
            "press",
            {"entity_id": "button.poolwise_reset_learning"},
            blocking=True,
        )
        await hass.async_block_till_done(wait_background_tasks=True)
        assert coordinator.smart.model.thermal.samples == 0
        assert coordinator.smart.model.imported_days == 0
        assert coordinator.dosing.controller.states["acid"].responses == []
        assert fetch.call_count == 1

        # The action can import the history again.
        await hass.services.async_call(
            DOMAIN, "reset_learning", {"import_history": True}, blocking=True
        )
        assert fetch.call_count == 2
        assert coordinator.smart.model.thermal.samples == 89

    diagnostics = await async_get_config_entry_diagnostics(hass, mock_entry)
    assert diagnostics["smart"]["model"]["thermal"]["samples"] == 89
    assert diagnostics["smart"]["mode"] == "automatic_shadow"
    assert diagnostics["smart"]["levels"]["thermal"] == "high"


async def test_forecast_urgency_brings_the_pending_hours_forward(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
) -> None:
    freezer.move_to(START)
    set_sources(hass, pump="on", water="26.0", ph="7.5", orp="700")
    await setup_entry(hass, mock_entry)
    coordinator = mock_entry.runtime_data
    await set_mode(hass, "acid", "auto")
    await run(hass, freezer, 30, ph=7.5, orp=700)
    assert doser.doses() == []

    # A pool whose pH climbs 0.8 a day, well known by the model.
    model = coordinator.smart.model
    model.ph.theta = [0.8, 0.0, 0.0]
    model.ph.samples = 30
    model.ph.error = 0.01

    hass.states.async_set(PUMP, "off")
    await run(hass, freezer, 5)
    # In shadow the model changes nothing.
    assert hass.states.get("binary_sensor.poolwise_urgency").state == "off"

    await _filtration_mode(hass, "automatic")
    # 7.5 now, 8.0 is the alarm: at 0.033 pH per hour that is 15 hours away.
    await run(hass, freezer, 60)
    assert hass.states.get("binary_sensor.poolwise_urgency").state == "off"
    await run(hass, freezer, 8 * 60)
    urgency = hass.states.get("binary_sensor.poolwise_urgency")
    assert urgency.state == "on"
    assert urgency.attributes["reasons"] == ["forecast_ph"]
    # The forecast only brings hours forward: it adds none.
    assert float(_sensor(hass, "guaranteed_hours").state) == 12

    # With the pump running there is nothing to bring forward.
    hass.states.async_set(PUMP, "on")
    await run(hass, freezer, 2)
    assert hass.states.get("binary_sensor.poolwise_urgency").state == "off"


async def test_smart_mode_takes_the_drift_out_of_the_dose_response(
    hass: HomeAssistant, mock_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    freezer.move_to(START)
    set_sources(hass, pump="on", water="26.0")
    await setup_entry(hass, mock_entry)
    coordinator = mock_entry.runtime_data
    controller = coordinator.dosing.controller
    model = coordinator.smart.model
    model.ph.theta = [0.24, 0.0, 0.0]
    model.ph.samples = 30
    model.ph.error = 0.01
    coordinator.probes.health["ph"].settling = [30.0, 40.0, 50.0]
    await run(hass, freezer, 2)
    assert controller.drift_per_hour == {"acid": None, "chlorine": None}
    assert controller.learned_mixing == {"acid": None, "chlorine": None}

    await _filtration_mode(hass, "automatic")
    assert controller.drift_per_hour["acid"] == pytest.approx(0.01)
    # The chlorine model knows nothing yet.
    assert controller.drift_per_hour["chlorine"] is None
    assert controller.learned_mixing["acid"] == 60.0

    await _filtration_mode(hass, "automatic_shadow")
    assert controller.drift_per_hour["acid"] is None
    assert controller.learned_mixing["acid"] is None
