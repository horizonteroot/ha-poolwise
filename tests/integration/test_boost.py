"""Boost: start, end, cancel, persistence and the SolarSplit Manage switch."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant, ServiceCall
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.poolwise.const import CONF_PUMP_RUNNING_ENTITY, DOMAIN

from .conftest import MANAGE, PUMP, advance, set_sources, setup_entry

RUNNING = "binary_sensor.pool_pump_running"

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
    await advance(hass, freezer, seconds=20)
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
    await advance(hass, freezer, seconds=20)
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
    assert _order(switch_calls) == [("turn_off", PUMP)]
    await advance(hass, freezer, seconds=20)
    assert _order(switch_calls) == [("turn_off", PUMP), ("turn_on", MANAGE)]


# --- handing the control back at the end of a boost -------------------------


def _handback(hass: HomeAssistant) -> dict[str, object]:
    boost = hass.states.get("binary_sensor.poolwise_boost_active").attributes
    status = hass.states.get("sensor.poolwise_filtration_status").attributes
    assert status["handback_pending"] == boost["handback_pending"]
    return dict(boost)


async def test_manage_is_restored_only_after_the_pump_is_off_and_settled(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    switch_calls: list[ServiceCall],
    caplog: pytest.LogCaptureFixture,
) -> None:
    freezer.move_to(START)
    set_sources(hass, pump="off", manage="on")
    await setup_entry(hass, mock_entry)
    assert _handback(hass)["handback_pending"] is False

    await hass.services.async_call(DOMAIN, "boost", {"duration": 0.5}, blocking=True)
    await advance(hass, freezer, minutes=30, seconds=1)

    # The boost is over and the pump is off, but Manage is not back yet.
    assert hass.states.get("binary_sensor.poolwise_boost_active").state == "off"
    assert hass.states.get(PUMP).state == "off"
    assert _order(switch_calls)[2:] == [("turn_off", PUMP)]
    assert hass.states.get(MANAGE).state == "off"
    attributes = _handback(hass)
    assert attributes["handback_pending"] is True
    assert attributes["handback_phase"] == "settling"

    await advance(hass, freezer, seconds=13)
    assert hass.states.get(MANAGE).state == "off"
    await advance(hass, freezer, seconds=3)
    assert _order(switch_calls)[2:] == [("turn_off", PUMP), ("turn_on", MANAGE)]
    assert hass.states.get(MANAGE).state == "on"
    attributes = _handback(hass)
    assert attributes["handback_pending"] is False
    assert attributes["handback_phase"] is None
    assert "control handed back" in caplog.text
    assert "did not report off" not in caplog.text


async def _setup_with_running_sensor(
    hass: HomeAssistant, entry: MockConfigEntry
) -> None:
    """Set the entry up with a pump-running sensor apart from the switch."""
    entry.add_to_hass(hass)
    hass.config_entries.async_update_entry(
        entry, options={**entry.options, CONF_PUMP_RUNNING_ENTITY: RUNNING}
    )
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


async def test_handback_waits_for_the_running_sensor(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    switch_calls: list[ServiceCall],
) -> None:
    freezer.move_to(START)
    set_sources(hass, pump="off", manage="on")
    hass.states.async_set(RUNNING, "off")
    await _setup_with_running_sensor(hass, mock_entry)

    await hass.services.async_call(DOMAIN, "boost", {"duration": 0.5}, blocking=True)
    hass.states.async_set(RUNNING, "on")
    await hass.services.async_call(DOMAIN, "cancel_boost", {}, blocking=True)
    await hass.async_block_till_done()

    # The switch is off but the pump still runs down: keep waiting.
    assert hass.states.get(PUMP).state == "off"
    assert _handback(hass)["handback_phase"] == "waiting_pump_off"
    await advance(hass, freezer, seconds=10)
    assert hass.states.get(MANAGE).state == "off"

    hass.states.async_set(RUNNING, "off")
    await hass.async_block_till_done()
    assert _handback(hass)["handback_phase"] == "settling"
    await advance(hass, freezer, seconds=14)
    assert hass.states.get(MANAGE).state == "off"
    await advance(hass, freezer, seconds=2)
    assert hass.states.get(MANAGE).state == "on"
    assert _order(switch_calls)[-1] == ("turn_on", MANAGE)


async def test_manage_is_restored_even_if_the_pump_never_confirms(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    switch_calls: list[ServiceCall],
    caplog: pytest.LogCaptureFixture,
) -> None:
    freezer.move_to(START)
    set_sources(hass, pump="off", manage="on")
    hass.states.async_set(RUNNING, "on")  # stuck: never reports the stop
    await _setup_with_running_sensor(hass, mock_entry)

    await hass.services.async_call(DOMAIN, "boost", {"duration": 0.5}, blocking=True)
    await hass.services.async_call(DOMAIN, "cancel_boost", {}, blocking=True)
    await advance(hass, freezer, seconds=29)
    assert hass.states.get(MANAGE).state == "off"
    assert _handback(hass)["handback_pending"] is True
    assert "did not report off" not in caplog.text

    await advance(hass, freezer, seconds=2)
    assert hass.states.get(MANAGE).state == "on"
    assert _order(switch_calls)[-1] == ("turn_on", MANAGE)
    assert _handback(hass)["handback_pending"] is False
    warnings = [r for r in caplog.records if "did not report off" in r.message]
    assert len(warnings) == 1
    assert warnings[0].levelname == "WARNING"


async def test_new_boost_during_the_handback_keeps_manage_off(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    switch_calls: list[ServiceCall],
) -> None:
    freezer.move_to(START)
    set_sources(hass, pump="off", manage="on")
    await setup_entry(hass, mock_entry)

    await hass.services.async_call(DOMAIN, "boost", {"duration": 0.5}, blocking=True)
    await hass.services.async_call(DOMAIN, "cancel_boost", {}, blocking=True)
    await advance(hass, freezer, seconds=5)
    assert _handback(hass)["handback_pending"] is True

    await hass.services.async_call(DOMAIN, "boost", {"duration": 0.5}, blocking=True)
    assert _handback(hass)["handback_pending"] is False
    # Well past the wait of the first boost: Manage was not restored.
    await advance(hass, freezer, minutes=2)
    assert hass.states.get(MANAGE).state == "off"
    assert ("turn_on", MANAGE) not in _order(switch_calls)
    assert _order(switch_calls).count(("turn_off", MANAGE)) == 1

    # It is restored when the second boost ends, through the same hand-back.
    await advance(hass, freezer, minutes=28, seconds=1)
    assert hass.states.get("binary_sensor.poolwise_boost_active").state == "off"
    assert hass.states.get(MANAGE).state == "off"
    await advance(hass, freezer, seconds=16)
    assert hass.states.get(MANAGE).state == "on"
    assert _order(switch_calls).count(("turn_on", MANAGE)) == 1


async def test_pending_handback_is_resumed_after_a_restart(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    switch_calls: list[ServiceCall],
) -> None:
    freezer.move_to(START)
    set_sources(hass, pump="off", manage="on")
    await setup_entry(hass, mock_entry)
    await hass.services.async_call(DOMAIN, "boost", {"duration": 0.5}, blocking=True)
    await hass.services.async_call(DOMAIN, "cancel_boost", {}, blocking=True)
    await advance(hass, freezer, seconds=5)
    assert hass.states.get(MANAGE).state == "off"

    # Stopped in the middle of the wait, and for longer than the wait.
    assert await hass.config_entries.async_unload(mock_entry.entry_id)
    await hass.async_block_till_done()
    switch_calls.clear()
    await advance(hass, freezer, minutes=5)
    assert switch_calls == []

    assert await hass.config_entries.async_setup(mock_entry.entry_id)
    await hass.async_block_till_done()
    assert _handback(hass)["handback_pending"] is True
    await advance(hass, freezer, seconds=16)
    assert _order(switch_calls) == [("turn_on", MANAGE)]
    assert hass.states.get(MANAGE).state == "on"
    assert _handback(hass)["handback_pending"] is False

    # And it does not come back after another restart.
    assert await hass.config_entries.async_unload(mock_entry.entry_id)
    await hass.async_block_till_done()
    assert await hass.config_entries.async_setup(mock_entry.entry_id)
    await advance(hass, freezer, minutes=1)
    assert _order(switch_calls) == [("turn_on", MANAGE)]


@pytest.mark.parametrize("manage", ["off", None])
async def test_boost_without_restore_does_not_touch_manage(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    switch_calls: list[ServiceCall],
    manage: str | None,
) -> None:
    freezer.move_to(START)
    set_sources(hass, pump="off", manage="off")
    if manage is None:
        hass.states.async_remove(MANAGE)
    await setup_entry(hass, mock_entry)

    await hass.services.async_call(DOMAIN, "boost", {"duration": 0.5}, blocking=True)
    await advance(hass, freezer, minutes=30, seconds=1)
    assert _handback(hass)["handback_pending"] is False
    await advance(hass, freezer, minutes=2)
    assert _order(switch_calls) == [("turn_on", PUMP), ("turn_off", PUMP)]
    assert all(entity != MANAGE for _, entity in _order(switch_calls))
