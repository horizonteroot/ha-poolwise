"""Weather inputs: own sensors first, then the weather entity, then an estimate."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
import logging
from typing import Any

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant, ServiceCall, SupportsResponse
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.poolwise.const import (
    CONF_AIR_TEMPERATURE_SENSOR,
    CONF_CLOUD_SENSOR,
    CONF_ENVIRONMENT_MAX_AGE,
    CONF_IRRADIANCE_SENSOR,
    CONF_RAIN_SENSOR,
    CONF_UV_SENSOR,
    CONF_WEATHER_ENTITY,
)
from custom_components.poolwise.environment import forecast_summary
from custom_components.poolwise.model.solar import (
    clear_sky_irradiance,
    estimated_irradiance,
)

from .conftest import POOL, run, set_sources, setup_entry

START = datetime(2026, 7, 1, 10, 0, tzinfo=UTC)
AIR = "sensor.outdoor_temperature"
SUN = "sensor.solar_radiation"
UV = "sensor.uv_index"
CLOUD = "sensor.cloud_cover"
RAIN = "binary_sensor.rain"
WEATHER = "weather.home"


def _sensor(hass: HomeAssistant, key: str):
    return hass.states.get(f"sensor.poolwise_{key}")


def _weather(hass: HomeAssistant, state: str = "sunny", **attributes: Any) -> None:
    hass.states.async_set(
        WEATHER,
        state,
        {
            "temperature": 27.0,
            "temperature_unit": "°C",
            "uv_index": 8.0,
            "cloud_coverage": 40.0,
            "humidity": 55,
            "wind_speed": 9.0,
            "wind_speed_unit": "km/h",
            **attributes,
        },
    )


def _own_sensors(hass: HomeAssistant) -> None:
    hass.states.async_set(AIR, "31.5", {"unit_of_measurement": "°C"})
    hass.states.async_set(SUN, "640", {"unit_of_measurement": "W/m²"})
    hass.states.async_set(UV, "6.5", {"unit_of_measurement": "UV index"})
    hass.states.async_set(CLOUD, "10", {"unit_of_measurement": "%"})
    hass.states.async_set(RAIN, "off")


class TestEverything:
    """Own sensors for every variable and a weather entity behind them."""

    @pytest.fixture
    def entry_options(self, entry_options: dict[str, Any]) -> dict[str, Any]:
        return {
            **entry_options,
            **POOL,
            CONF_AIR_TEMPERATURE_SENSOR: AIR,
            CONF_IRRADIANCE_SENSOR: SUN,
            CONF_UV_SENSOR: UV,
            CONF_CLOUD_SENSOR: CLOUD,
            CONF_RAIN_SENSOR: RAIN,
            CONF_WEATHER_ENTITY: WEATHER,
        }

    @pytest.mark.usefixtures("entity_registry_enabled_by_default")
    async def test_sensor_then_weather_then_estimate(
        self,
        hass: HomeAssistant,
        mock_entry: MockConfigEntry,
        freezer: FrozenDateTimeFactory,
    ) -> None:
        freezer.move_to(START)
        set_sources(hass, pump="on", water="26.0")
        _own_sensors(hass)
        _weather(hass)
        hass.states.async_set("sun.sun", "above_horizon", {"elevation": 55.0})
        await setup_entry(hass, mock_entry)
        await run(hass, freezer, 20, ph=7.4, orp=700)

        # The sensors of the user come first.
        for key, value, entity in (
            ("air_temperature", 31.5, AIR),
            ("irradiance", 640, SUN),
            ("uv_index", 6.5, UV),
        ):
            state = _sensor(hass, key)
            assert float(state.state) == value
            assert state.attributes["source"] == "sensor"
            assert state.attributes["source_entity"] == entity
            assert state.attributes["state_class"] == "measurement"
        environment = mock_entry.runtime_data.environment
        assert environment.value("cloud_coverage") == 10
        assert environment.raining() is False
        evaporation = _sensor(hass, "evaporation")
        assert 50 < float(evaporation.state) < 600

        # Half an hour with no report: they are stale, the weather entity is used.
        await run(hass, freezer, 31, ph=7.4, orp=700)
        for key, value in (("air_temperature", 27.0), ("uv_index", 8.0)):
            state = _sensor(hass, key)
            assert float(state.state) == value
            assert state.attributes["source"] == "weather"
            assert state.attributes["source_entity"] == WEATHER
        assert environment.value("cloud_coverage") == 40
        # No irradiance in a weather entity: the sun and the clouds give one.
        irradiance = _sensor(hass, "irradiance")
        assert irradiance.attributes["source"] == "estimated"
        assert irradiance.attributes["source_entity"] == "sun.sun"
        assert float(irradiance.state) == pytest.approx(
            estimated_irradiance(55.0, 40.0), abs=0.1
        )

        # A sensor that reports again is used again.
        hass.states.async_set(AIR, "33", {"unit_of_measurement": "°C"})
        await run(hass, freezer, 1, ph=7.4, orp=700)
        assert float(_sensor(hass, "air_temperature").state) == 33
        assert _sensor(hass, "air_temperature").attributes["source"] == "sensor"

        # Without the weather entity and with stale sensors: nothing, no errors.
        hass.states.async_remove(WEATHER)
        await run(hass, freezer, 31, ph=7.4, orp=700)
        assert _sensor(hass, "air_temperature").state == "unknown"
        assert _sensor(hass, "air_temperature").attributes["source"] is None
        assert _sensor(hass, "uv_index").state == "unknown"
        # The sun alone still gives a clear-sky estimate.
        assert float(_sensor(hass, "irradiance").state) == pytest.approx(
            clear_sky_irradiance(55.0), abs=0.1
        )

    async def test_rain_from_the_sensor_or_the_weather(
        self,
        hass: HomeAssistant,
        mock_entry: MockConfigEntry,
        freezer: FrozenDateTimeFactory,
    ) -> None:
        freezer.move_to(START)
        set_sources(hass, pump="on")
        _own_sensors(hass)
        _weather(hass, "rainy")
        await setup_entry(hass, mock_entry)
        environment = mock_entry.runtime_data.environment
        await run(hass, freezer, 1, ph=7.4, orp=700)
        assert environment.raining() is False  # the own sensor says it does not
        hass.states.async_set(RAIN, "on")
        await run(hass, freezer, 1, ph=7.4, orp=700)
        assert environment.raining() is True
        await run(hass, freezer, 31, ph=7.4, orp=700)
        assert environment.values["rain"].source == "weather"
        assert environment.raining() is True
        _weather(hass, "sunny")
        await run(hass, freezer, 1, ph=7.4, orp=700)
        assert environment.raining() is False

    async def test_irradiation_of_the_day_is_integrated(
        self,
        hass: HomeAssistant,
        mock_entry: MockConfigEntry,
        freezer: FrozenDateTimeFactory,
    ) -> None:
        freezer.move_to(START)
        set_sources(hass, pump="on")
        _own_sensors(hass)
        await setup_entry(hass, mock_entry)
        await run(hass, freezer, 1, ph=7.4, orp=700)
        start = float(_sensor(hass, "irradiation_today").state)
        # One hour at 600 W/m2 is 0.6 kWh/m2.
        for _ in range(60):
            hass.states.async_set(SUN, "600", {"unit_of_measurement": "W/m²"})
            await run(hass, freezer, 1, ph=7.4, orp=700)
        today = _sensor(hass, "irradiation_today")
        assert float(today.state) - start == pytest.approx(0.6, abs=0.02)
        assert today.attributes["unit_of_measurement"] == "kWh/m²"
        assert today.attributes["state_class"] == "total_increasing"
        assert today.attributes["day"] == "2026-07-01"

        # A gap (Home Assistant stopped) adds nothing.
        before = float(today.state)
        freezer.tick(timedelta(hours=2))
        hass.states.async_set(SUN, "600", {"unit_of_measurement": "W/m²"})
        await run(hass, freezer, 1, ph=7.4, orp=700)
        assert float(_sensor(hass, "irradiation_today").state) == pytest.approx(
            before, abs=0.02
        )

        # A new day starts from zero and keeps yesterday's figure.
        freezer.move_to(datetime(2026, 7, 2, 12, 0, tzinfo=UTC))
        hass.states.async_set(SUN, "0", {"unit_of_measurement": "W/m²"})
        await run(hass, freezer, 2, ph=7.4, orp=700)
        today = _sensor(hass, "irradiation_today")
        assert float(today.state) == 0
        assert today.attributes["yesterday"] == pytest.approx(before, abs=0.02)

    @pytest.mark.usefixtures("entity_registry_enabled_by_default")
    async def test_forecast_of_the_next_24_hours(
        self,
        hass: HomeAssistant,
        mock_entry: MockConfigEntry,
        freezer: FrozenDateTimeFactory,
    ) -> None:
        freezer.move_to(START)
        calls: list[ServiceCall] = []

        async def _forecasts(call: ServiceCall) -> dict[str, Any]:
            calls.append(call)
            if call.data["type"] != "hourly":
                return {WEATHER: {"forecast": []}}
            items = [
                {
                    "datetime": (START + timedelta(hours=hour)).isoformat(),
                    "temperature": 24.0 + (8.0 if 3 <= hour <= 6 else 0.0),
                    "uv_index": 9.0 if hour == 2 else 4.0,
                    "cloud_coverage": 20.0,
                    "precipitation_probability": 35 if hour == 20 else 5,
                }
                for hour in range(48)
            ]
            # Past the next 24 hours: must not count.
            items[40]["temperature"] = 45.0
            return {WEATHER: {"forecast": items}}

        hass.services.async_register(
            "weather",
            "get_forecasts",
            _forecasts,
            supports_response=SupportsResponse.ONLY,
        )
        set_sources(hass, pump="on")
        _own_sensors(hass)
        _weather(hass)
        await setup_entry(hass, mock_entry)
        await run(hass, freezer, 1, ph=7.4, orp=700)
        await hass.async_block_till_done(wait_background_tasks=True)
        await run(hass, freezer, 1, ph=7.4, orp=700)

        forecast = _sensor(hass, "forecast_24h")
        assert float(forecast.state) == 32.0
        assert forecast.attributes["max_temperature"] == 32.0
        assert forecast.attributes["uv_max"] == 9.0
        assert forecast.attributes["rain_probability"] == 35
        assert forecast.attributes["forecast_type"] == "hourly"
        assert forecast.attributes["condition"] == "sunny"
        # A summer day with few clouds: several kWh/m2.
        assert 4.0 < forecast.attributes["irradiation"] < 10.0
        assert forecast.attributes["state_class"] == "measurement"

        # Asked for again after 45 minutes, not every minute. The weather
        # episodes read the forecast too, once an hour.
        hourly = [call for call in calls if call.data["type"] == "hourly"]
        assert len(hourly) == 2
        await run(hass, freezer, 30, ph=7.4, orp=700)
        assert len([c for c in calls if c.data["type"] == "hourly"]) == 2
        await run(hass, freezer, 20, ph=7.4, orp=700)
        await hass.async_block_till_done(wait_background_tasks=True)
        assert len([c for c in calls if c.data["type"] == "hourly"]) == 3


def test_forecast_summary_from_a_daily_forecast() -> None:
    now = START
    items = [
        {"datetime": (now - timedelta(days=2)).isoformat(), "temperature": 50},
        {
            "datetime": now.replace(hour=0).isoformat(),
            "temperature": 30,
            "uv_index": 7,
            "cloud_coverage": 100,
            "precipitation_probability": 60,
        },
        {"datetime": "not a date", "temperature": 99},
    ]
    summary = forecast_summary(items, now, lambda at: 45.0, hourly=False)
    assert summary is not None
    assert summary["type"] == "daily"
    assert summary["max_temperature"] == 30
    assert summary["uv_max"] == 7
    assert summary["rain_probability"] == 60
    # 24 hours of a sun at 45° behind a full cloud cover.
    assert summary["irradiation"] == pytest.approx(
        24 * estimated_irradiance(45.0, 100.0) / 1000, abs=0.01
    )
    # Without the position of the sun there is no irradiation, the rest stays.
    assert forecast_summary(items, now, None, hourly=False)["irradiation"] is None
    assert forecast_summary([], now, None, hourly=True) is None


class TestUnits:
    """Sensors in other units."""

    @pytest.fixture
    def entry_options(self, entry_options: dict[str, Any]) -> dict[str, Any]:
        return {
            **entry_options,
            CONF_AIR_TEMPERATURE_SENSOR: AIR,
            CONF_IRRADIANCE_SENSOR: "sensor.illuminance",
            CONF_ENVIRONMENT_MAX_AGE: 120,
        }

    async def test_fahrenheit_and_lux_are_converted(
        self,
        hass: HomeAssistant,
        mock_entry: MockConfigEntry,
        freezer: FrozenDateTimeFactory,
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        freezer.move_to(START)
        set_sources(hass, pump="on")
        hass.states.async_set(AIR, "86", {"unit_of_measurement": "°F"})
        hass.states.async_set(
            "sensor.illuminance", "63000", {"unit_of_measurement": "lx"}
        )
        with caplog.at_level(logging.WARNING):
            await setup_entry(hass, mock_entry)
            await run(hass, freezer, 3, ph=7.4, orp=700)
        assert float(_sensor(hass, "air_temperature").state) == pytest.approx(30.0)
        assert float(_sensor(hass, "irradiance").state) == pytest.approx(500.0)
        assert _sensor(hass, "irradiance").attributes["source"] == "sensor"
        # Said once, not every minute.
        assert caplog.text.count("sensor.illuminance reports lux") == 1
        # A longer maximum age keeps a quiet sensor valid.
        await run(hass, freezer, 60, ph=7.4, orp=700)
        assert _sensor(hass, "air_temperature").attributes["source"] == "sensor"


class TestPyranometerAsUv:
    """A sensor in W/m2 left in the UV input is used as what it is."""

    @pytest.fixture
    def entry_options(self, entry_options: dict[str, Any]) -> dict[str, Any]:
        return {**entry_options, CONF_UV_SENSOR: SUN, CONF_WEATHER_ENTITY: WEATHER}

    async def test_used_as_irradiance_and_the_uv_comes_from_the_weather(
        self,
        hass: HomeAssistant,
        mock_entry: MockConfigEntry,
        freezer: FrozenDateTimeFactory,
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        freezer.move_to(START)
        set_sources(hass, pump="on")
        _weather(hass)
        # The sensor appears after the start, so the migration could not move it.
        with caplog.at_level(logging.WARNING):
            await setup_entry(hass, mock_entry)
            hass.states.async_set(SUN, "710", {"unit_of_measurement": "W/m²"})
            await run(hass, freezer, 3, ph=7.4, orp=700)
        assert float(_sensor(hass, "irradiance").state) == 710
        uv = _sensor(hass, "uv_index")
        assert float(uv.state) == 8.0
        assert uv.attributes["source"] == "weather"
        assert caplog.text.count("is set as the UV index but reports") == 1


async def test_no_environment_at_all(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Nothing configured: no entities, no errors, everything else as before."""
    freezer.move_to(START)
    set_sources(hass, pump="on", ph="7.7")
    with caplog.at_level(logging.WARNING):
        await setup_entry(hass, mock_entry)
        await run(hass, freezer, 90, ph=7.7, orp=700)
    environment = mock_entry.runtime_data.environment
    assert not environment.configured
    assert all(resolved.value is None for resolved in environment.values.values())
    assert environment.irradiation_today == 0
    assert environment.forecast_24h() is None
    assert environment.evaporation() is None
    for key in ("air_temperature", "irradiance", "uv_index", "irradiation_today"):
        assert _sensor(hass, key) is None
    assert hass.states.get("select.poolwise_environment_mode") is None
    assert _sensor(hass, "acid_status").state == "would_dose"
    assert float(_sensor(hass, "guaranteed_hours").state) > 0
    assert not [
        record
        for record in caplog.records
        if record.name.startswith("custom_components")
    ]
