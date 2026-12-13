"""Filtration sensors on a running Home Assistant."""

from __future__ import annotations

from datetime import UTC, datetime

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from .conftest import OCCUPANCY, PUMP, WATER, advance, set_sources, setup_entry

START = datetime(2026, 7, 1, 8, 0, tzinfo=UTC)


def _float(hass: HomeAssistant, entity_id: str) -> float:
    return float(hass.states.get(entity_id).state)


async def test_fallback_until_the_pump_has_run(
    hass: HomeAssistant, mock_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    await hass.config.async_set_time_zone("UTC")
    freezer.move_to(START)
    # The pump is stopped: the pipe reads 35 °C in the sun, which is not the pool.
    set_sources(hass, pump="off", water="35.0")
    await setup_entry(hass, mock_entry)

    assert hass.states.get("sensor.poolwise_water_temperature").state == "unknown"
    assert _float(hass, "sensor.poolwise_guaranteed_hours") == 6.0
    assert hass.states.get("sensor.poolwise_filtration_reason").state == "fallback"
    assert hass.states.get("sensor.poolwise_filtration_status").state == "pending"
    assert hass.states.get("binary_sensor.poolwise_pump_running").state == "off"

    hass.states.async_set(PUMP, "on")
    await hass.async_block_till_done()
    hass.states.async_set(WATER, "24.0", {"unit_of_measurement": "°C"})
    await advance(hass, freezer, minutes=9)
    assert hass.states.get("sensor.poolwise_water_temperature").state == "unknown"
    await advance(hass, freezer, minutes=2)

    assert _float(hass, "sensor.poolwise_water_temperature") == 24.0
    assert _float(hass, "sensor.poolwise_guaranteed_hours") == 12.0
    assert _float(hass, "sensor.poolwise_maximum_hours") == 14.0
    assert hass.states.get("sensor.poolwise_filtration_status").state == "running"
    deadline = hass.states.get("sensor.poolwise_filtration_deadline").state
    assert datetime.fromisoformat(deadline) == datetime(2026, 7, 1, 17, 0, tzinfo=UTC)


async def test_hours_are_frozen_and_counted(
    hass: HomeAssistant, mock_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    await hass.config.async_set_time_zone("UTC")
    freezer.move_to(START)
    set_sources(hass, pump="on", water="20.0")
    await setup_entry(hass, mock_entry)
    await advance(hass, freezer, minutes=30)
    assert _float(hass, "sensor.poolwise_guaranteed_hours") == 10.0
    assert _float(hass, "sensor.poolwise_filtered_hours_today") == pytest.approx(0.5)

    # +1.5 °C: frozen. +2 °C: recalculated.
    hass.states.async_set(WATER, "21.5", {"unit_of_measurement": "°C"})
    await advance(hass, freezer, minutes=1)
    assert _float(hass, "sensor.poolwise_guaranteed_hours") == 10.0
    hass.states.async_set(WATER, "22.0", {"unit_of_measurement": "°C"})
    await advance(hass, freezer, minutes=1)
    assert _float(hass, "sensor.poolwise_guaranteed_hours") == 11.0

    # Pump off: the count stops and the pipe temperature is ignored.
    hass.states.async_set(PUMP, "off")
    await hass.async_block_till_done()
    hass.states.async_set(WATER, "33.0", {"unit_of_measurement": "°C"})
    await advance(hass, freezer, minutes=30)
    assert _float(hass, "sensor.poolwise_water_temperature") == 22.0
    assert _float(hass, "sensor.poolwise_filtered_hours_today") == pytest.approx(
        32 / 60, abs=0.01
    )
    assert hass.states.get("sensor.poolwise_filtration_status").state == "pending"

    # A new day starts from zero with the last valid temperature.
    freezer.move_to(datetime(2026, 7, 2, 0, 0, 30, tzinfo=UTC))
    await advance(hass, freezer, minutes=1)
    assert _float(hass, "sensor.poolwise_filtered_hours_today") == 0
    assert _float(hass, "sensor.poolwise_guaranteed_hours") == 11.0
    deadline = hass.states.get("sensor.poolwise_filtration_deadline").state
    assert datetime.fromisoformat(deadline) == datetime(2026, 7, 2, 17, 0, tzinfo=UTC)


async def test_stale_temperature_and_away(
    hass: HomeAssistant, mock_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    await hass.config.async_set_time_zone("UTC")
    freezer.move_to(START)
    set_sources(hass, pump="on", water="26.0")
    await setup_entry(hass, mock_entry)
    await advance(hass, freezer, minutes=11)
    assert _float(hass, "sensor.poolwise_guaranteed_hours") == 12.0

    hass.states.async_set(OCCUPANCY, "off")
    await hass.async_block_till_done()
    assert _float(hass, "sensor.poolwise_guaranteed_hours") == 2.0
    assert _float(hass, "sensor.poolwise_maximum_hours") == 2.0
    assert hass.states.get("sensor.poolwise_filtration_reason").state == "away"
    hass.states.async_set(OCCUPANCY, "on")
    hass.states.async_set(PUMP, "off")
    await hass.async_block_till_done()
    assert _float(hass, "sensor.poolwise_guaranteed_hours") == 12.0

    # Two days without the pump: the reading is too old, next day uses the fallback.
    freezer.move_to(datetime(2026, 7, 3, 9, 0, tzinfo=UTC))
    await advance(hass, freezer, minutes=1)
    state = hass.states.get("sensor.poolwise_water_temperature")
    assert state.attributes["stale"] is True
    assert _float(hass, "sensor.poolwise_guaranteed_hours") == 6.0
    assert hass.states.get("sensor.poolwise_filtration_reason").state == "fallback"


async def test_explanation_follows_the_language(
    hass: HomeAssistant, mock_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    freezer.move_to(START)
    set_sources(hass, pump="on", water="20.0")
    hass.config.language = "es"
    await setup_entry(hass, mock_entry)
    await advance(hass, freezer, minutes=12)
    text = hass.states.get("sensor.poolwise_explanation").state
    assert "La bomba está en marcha." in text
    assert "de 10 h filtradas hoy" in text
    assert "Horas según el agua a 20 °C." in text

    hass.config.language = "en"
    await advance(hass, freezer, minutes=1)
    text = hass.states.get("sensor.poolwise_explanation").state
    assert "The pump is running." in text
    assert "Hours from the water at 20 °C." in text
