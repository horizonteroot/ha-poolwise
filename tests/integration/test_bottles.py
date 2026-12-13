"""Bottles on a running Home Assistant."""

from __future__ import annotations

from typing import Any

from homeassistant.core import HomeAssistant
import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_mock_service,
)

from custom_components.poolwise.const import (
    CONF_CHLORINE_INITIAL_CONSUMED,
    CONF_NOTIFY_SERVICE,
    DOMAIN,
)

from .conftest import ACID_COUNTER, CHLORINE_COUNTER, set_sources, setup_entry

ML = {"unit_of_measurement": "mL"}


async def test_consumption_and_counter_restart(
    hass: HomeAssistant, mock_entry: MockConfigEntry
) -> None:
    set_sources(hass, acid_counter="1000")
    await setup_entry(hass, mock_entry)
    assert float(hass.states.get("sensor.poolwise_acid_remaining").state) == 20000

    hass.states.async_set(ACID_COUNTER, "1150", ML)
    await hass.async_block_till_done()
    assert float(hass.states.get("sensor.poolwise_acid_remaining").state) == 19850
    assert float(hass.states.get("sensor.poolwise_acid_consumed").state) == 150

    # The controller restarts: unavailable, zero, then it doses again.
    for value in ("unavailable", "0", "200"):
        hass.states.async_set(ACID_COUNTER, value, ML)
        await hass.async_block_till_done()
    assert float(hass.states.get("sensor.poolwise_acid_remaining").state) == 19650
    assert hass.states.get("binary_sensor.poolwise_acid_bottle_low").state == "off"

    # The consumption survives a restart of Home Assistant.
    assert await hass.config_entries.async_unload(mock_entry.entry_id)
    assert await hass.config_entries.async_setup(mock_entry.entry_id)
    await hass.async_block_till_done()
    assert float(hass.states.get("sensor.poolwise_acid_remaining").state) == 19650


@pytest.fixture
def entry_options(entry_options: dict[str, Any]) -> dict[str, Any]:
    """Chlorine bottle almost used up, with a notify action."""
    return {
        **entry_options,
        CONF_CHLORINE_INITIAL_CONSUMED: 17900,
        CONF_NOTIFY_SERVICE: "notify.phone",
    }


async def test_low_and_empty_warnings_are_sent_once(
    hass: HomeAssistant, mock_entry: MockConfigEntry
) -> None:
    notifications = async_mock_service(hass, "notify", "phone")
    set_sources(hass, chlorine_counter="3000")
    await setup_entry(hass, mock_entry)
    assert hass.states.get("binary_sensor.poolwise_chlorine_bottle_low").state == "off"
    assert not notifications

    hass.states.async_set(CHLORINE_COUNTER, "3200", ML)
    await hass.async_block_till_done()
    assert hass.states.get("binary_sensor.poolwise_chlorine_bottle_low").state == "on"
    assert len(notifications) == 1
    assert "chlorine bottle low" in notifications[0].data["title"]
    assert "10 %" in notifications[0].data["message"]

    for counter in ("3300", "3400", "3500"):
        hass.states.async_set(CHLORINE_COUNTER, counter, ML)
        await hass.async_block_till_done()
    assert len(notifications) == 1

    hass.states.async_set(CHLORINE_COUNTER, "5200", ML)
    await hass.async_block_till_done()
    assert len(notifications) == 2
    assert "empty" in notifications[1].data["title"]
    assert float(hass.states.get("sensor.poolwise_chlorine_remaining").state) == 0
    hass.states.async_set(CHLORINE_COUNTER, "5300", ML)
    await hass.async_block_till_done()
    assert len(notifications) == 2

    # A new bottle clears the warnings, by button or by action.
    await hass.services.async_call(
        "button",
        "press",
        {"entity_id": "button.poolwise_chlorine_new_bottle"},
        blocking=True,
    )
    assert float(hass.states.get("sensor.poolwise_chlorine_remaining").state) == 20000
    assert hass.states.get("binary_sensor.poolwise_chlorine_bottle_low").state == "off"
    await hass.services.async_call(
        DOMAIN, "new_bottle", {"product": "chlorine", "consumed": 18100}, blocking=True
    )
    await hass.async_block_till_done()
    assert len(notifications) == 3
    assert "low" in notifications[2].data["title"]
