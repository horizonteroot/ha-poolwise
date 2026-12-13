"""Boost: start, end, cancel, persistence and the SolarSplit Manage switch."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant, ServiceCall
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.poolwise.const import DOMAIN

from .conftest import MANAGE, PUMP, advance, set_sources, setup_entry

START = datetime(2026, 7, 1, 8, 0, tzinfo=UTC)


def _order(calls: list[ServiceCall]) -> list[tuple[str, str]]:
    return [(call.service, call.data["entity_id"]) for call in calls]


async def test_boost_runs_and_ends(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    switch_calls: list[ServiceCall],
) -> None:
    freezer.move_to(START)
    set_sources(hass, pump="off", manage="on")
    await setup_entry(hass, mock_entry)

    await hass.services.async_call(
        "button", "press", {"entity_id": "button.poolwise_boost"}, blocking=True
    )
    await hass.async_block_till_done()
    # Manage off first, then the pump on.
    assert _order(switch_calls) == [("turn_off", MANAGE), ("turn_on", PUMP)]
    assert hass.states.get("binary_sensor.poolwise_boost_active").state == "on"
    assert hass.states.get("sensor.poolwise_filtration_status").state == "boost"
    end = datetime.fromisoformat(hass.states.get("sensor.poolwise_boost_end").state)
    assert end == START + timedelta(hours=2)

    await advance(hass, freezer, minutes=119)
    assert hass.states.get("binary_sensor.poolwise_boost_active").state == "on"
    await advance(hass, freezer, minutes=2)
    assert hass.states.get("binary_sensor.poolwise_boost_active").state == "off"
    assert _order(switch_calls)[2:] == [("turn_off", PUMP), ("turn_on", MANAGE)]
    assert hass.states.get(MANAGE).state == "on"
    # The boost counts as filtered hours.
    filtered = float(hass.states.get("sensor.poolwise_filtered_hours_today").state)
    assert filtered == pytest.approx(2.0, abs=0.03)


async def test_cancel_and_duration(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    switch_calls: list[ServiceCall],
) -> None:
    freezer.move_to(START)
    # Manage was already off: it must stay off after the boost.
    set_sources(hass, pump="off", manage="off")
    await setup_entry(hass, mock_entry)

    await hass.services.async_call(DOMAIN, "boost", {"duration": 0.5}, blocking=True)
    assert _order(switch_calls) == [("turn_on", PUMP)]
    end = datetime.fromisoformat(hass.states.get("sensor.poolwise_boost_end").state)
    assert end == START + timedelta(minutes=30)

    await hass.services.async_call(DOMAIN, "cancel_boost", {}, blocking=True)
    assert _order(switch_calls)[1:] == [("turn_off", PUMP)]
    assert hass.states.get("binary_sensor.poolwise_boost_active").state == "off"
    assert hass.states.get("sensor.poolwise_boost_end").state == "unknown"
    # The timer of the cancelled boost does nothing.
    await advance(hass, freezer, minutes=31)
    assert len(switch_calls) == 2

    # The duration number is the default of the button and of the action.
    await hass.services.async_call(
        "number",
        "set_value",
        {"entity_id": "number.poolwise_boost_duration", "value": 4},
        blocking=True,
    )
    await hass.services.async_call(DOMAIN, "boost", {}, blocking=True)
    end = datetime.fromisoformat(hass.states.get("sensor.poolwise_boost_end").state)
    assert end - datetime.now(UTC) == timedelta(hours=4)


async def test_boost_survives_a_restart(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    switch_calls: list[ServiceCall],
) -> None:
    freezer.move_to(START)
    set_sources(hass, pump="off", manage="on")
    await setup_entry(hass, mock_entry)
    await hass.services.async_call(DOMAIN, "boost", {"duration": 2}, blocking=True)
    await advance(hass, freezer, minutes=30)

    assert await hass.config_entries.async_unload(mock_entry.entry_id)
    await hass.async_block_till_done()
    switch_calls.clear()
    assert await hass.config_entries.async_setup(mock_entry.entry_id)
    await hass.async_block_till_done()

    assert hass.states.get("binary_sensor.poolwise_boost_active").state == "on"
    assert hass.states.get(MANAGE).state == "off"
    assert _order(switch_calls) == [("turn_on", PUMP)]  # made sure it is running
    await advance(hass, freezer, minutes=91)
    assert hass.states.get("binary_sensor.poolwise_boost_active").state == "off"
    assert _order(switch_calls)[1:] == [("turn_off", PUMP), ("turn_on", MANAGE)]


async def test_boost_that_ended_while_stopped_is_closed(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    switch_calls: list[ServiceCall],
) -> None:
    freezer.move_to(START)
    set_sources(hass, pump="off", manage="on")
    await setup_entry(hass, mock_entry)
    await hass.services.async_call(DOMAIN, "boost", {"duration": 1}, blocking=True)
    assert await hass.config_entries.async_unload(mock_entry.entry_id)
    await hass.async_block_till_done()
    switch_calls.clear()

    freezer.move_to(START + timedelta(hours=3))
    assert await hass.config_entries.async_setup(mock_entry.entry_id)
    await hass.async_block_till_done()
    assert hass.states.get("binary_sensor.poolwise_boost_active").state == "off"
    assert _order(switch_calls) == [("turn_off", PUMP), ("turn_on", MANAGE)]
