"""The interlock: no dosing without the filtration pump running."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
    async_mock_service,
)

from custom_components.poolwise.const import (
    CONF_ACID_PUMP_STATE,
    CONF_CHLORINE_PUMP_STATE,
    CONF_NOTIFY_SERVICE,
    DOMAIN,
)

from .conftest import (
    ACID_PUMP,
    CHLORINE_PUMP,
    PUMP,
    FakeDoser,
    run,
    set_mode,
    set_sources,
    setup_entry,
)

START = datetime(2026, 7, 1, 8, 0, tzinfo=UTC)


@pytest.fixture
def entry_options(entry_options: dict[str, Any]) -> dict[str, Any]:
    """Warnings through a notify action."""
    return {**entry_options, CONF_NOTIFY_SERVICE: "notify.phone"}


async def _seconds(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, seconds: int
) -> None:
    freezer.tick(timedelta(seconds=seconds))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()


async def _dosing_acid(
    hass: HomeAssistant,
    entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
) -> None:
    """Pump running, pH high, automatic: an acid dose is in progress."""
    freezer.move_to(START)
    set_sources(hass, pump="on", ph="7.9")
    await setup_entry(hass, entry)
    await set_mode(hass, "acid", "auto")
    await run(hass, freezer, 16, ph=7.9, orp=700)
    assert doser.calls == [("acid_dose", {"my_volume": 150.0, "my_duration": 3})]
    assert hass.states.get(ACID_PUMP).state == "on"
    assert hass.states.get("sensor.poolwise_acid_status").state == "dosing"


async def test_nothing_is_dosed_with_the_pump_stopped(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
) -> None:
    freezer.move_to(START)
    set_sources(hass, pump="off", ph="8.2", orp="500")
    await setup_entry(hass, mock_entry)
    await set_mode(hass, "acid", "auto")
    await set_mode(hass, "chlorine", "auto")
    await run(hass, freezer, 90, ph=8.2, orp=500)
    assert doser.calls == []
    assert hass.states.get("sensor.poolwise_acid_status").state == "pump_off"
    assert hass.states.get("sensor.poolwise_chlorine_status").state == "pump_off"

    # A manual dose is refused too.
    with pytest.raises(ServiceValidationError) as error:
        await hass.services.async_call(
            DOMAIN, "dose", {"product": "acid", "volume": 100}, blocking=True
        )
    assert error.value.translation_key == "dose_pump_stopped"
    assert doser.calls == []

    # Running, but not for long enough to trust the probes: still nothing.
    hass.states.async_set(PUMP, "on")
    await run(hass, freezer, 14, ph=8.2, orp=500)
    assert doser.calls == []
    assert hass.states.get("sensor.poolwise_acid_status").state == "waiting_flow"


@pytest.mark.parametrize("pump_state", ["off", "unavailable", "unknown"])
async def test_stop_at_once_when_the_pump_stops_during_a_dose(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
    pump_state: str,
) -> None:
    notifications = async_mock_service(hass, "notify", "phone")
    await _dosing_acid(hass, mock_entry, freezer, doser)

    # No time passes: the stop comes from the state change, not from polling.
    hass.states.async_set(PUMP, pump_state)
    await hass.async_block_till_done()
    assert doser.names()[1:] == ["acid_stop"]
    assert hass.states.get(ACID_PUMP).state == "off"
    assert len(notifications) == 1
    assert "acid dosing stopped" in notifications[0].data["title"]

    # Confirmed at the next check: no more calls.
    await _seconds(hass, freezer, 5)
    await _seconds(hass, freezer, 5)
    assert doser.names().count("acid_stop") == 1
    assert hass.states.get("binary_sensor.poolwise_interlock_alarm").state == "off"
    attributes = hass.states.get("binary_sensor.poolwise_interlock_alarm").attributes
    assert attributes["trips"] == 1
    assert attributes["last_trip"]["reason"] == "pump_stopped"
    # And nothing is dosed while the pump stays stopped.
    await run(hass, freezer, 30, ph=7.9, orp=700)
    assert len(doser.doses()) == 1


async def test_stop_is_retried_until_the_controller_confirms(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
) -> None:
    notifications = async_mock_service(hass, "notify", "phone")
    await _dosing_acid(hass, mock_entry, freezer, doser)
    doser.stop_works = False

    hass.states.async_set(PUMP, "off")
    await hass.async_block_till_done()
    assert doser.names().count("acid_stop") == 1
    for expected in (2, 3):
        await _seconds(hass, freezer, 5)
        assert doser.names().count("acid_stop") == expected
    assert hass.states.get("binary_sensor.poolwise_interlock_alarm").state == "off"
    assert len(notifications) == 1

    # Still running after three requests: warn, and keep asking.
    await _seconds(hass, freezer, 5)
    assert doser.names().count("acid_stop") == 4
    assert hass.states.get("binary_sensor.poolwise_interlock_alarm").state == "on"
    assert len(notifications) == 2
    assert "does not stop" in notifications[1].data["title"]
    for expected in range(5, 12):
        await _seconds(hass, freezer, 5)
        assert doser.names().count("acid_stop") == expected
    assert len(notifications) == 2

    doser.stop_works = True
    await _seconds(hass, freezer, 5)
    assert hass.states.get(ACID_PUMP).state == "off"
    await _seconds(hass, freezer, 5)
    calls = doser.names().count("acid_stop")
    assert hass.states.get("binary_sensor.poolwise_interlock_alarm").state == "off"
    await _seconds(hass, freezer, 30)
    assert doser.names().count("acid_stop") == calls


async def test_stop_at_startup(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
) -> None:
    freezer.move_to(START)
    # Home Assistant starts and finds a peristaltic pump running, pump stopped.
    set_sources(hass, pump="off", chlorine_pump="on")
    await setup_entry(hass, mock_entry)
    assert doser.names() == ["chlorine_stop"]
    assert hass.states.get(CHLORINE_PUMP).state == "off"


async def test_interlock_acts_in_shadow_mode_and_on_doses_of_others(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
) -> None:
    freezer.move_to(START)
    set_sources(hass, pump="on", ph="7.9")
    await setup_entry(hass, mock_entry)
    # Shadow is the default mode; switch the management off as well.
    await hass.services.async_call(
        "switch",
        "turn_off",
        {"entity_id": "switch.poolwise_automatic_management"},
        blocking=True,
    )
    await run(hass, freezer, 20, ph=7.9, orp=700)
    assert doser.calls == []

    # Something else doses, and the pump stops.
    hass.states.async_set(CHLORINE_PUMP, "on")
    await hass.async_block_till_done()
    assert doser.calls == []
    hass.states.async_set(PUMP, "off")
    await hass.async_block_till_done()
    assert doser.names() == ["chlorine_stop"]

    # Something else starts a dose with the pump stopped.
    hass.states.async_set(ACID_PUMP, "on")
    await hass.async_block_till_done()
    assert doser.names() == ["chlorine_stop", "acid_stop"]
    assert hass.states.get(ACID_PUMP).state == "off"


async def test_pump_stop_without_any_dose_is_quiet(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
) -> None:
    notifications = async_mock_service(hass, "notify", "phone")
    freezer.move_to(START)
    set_sources(hass, pump="on")
    await setup_entry(hass, mock_entry)
    hass.states.async_set(PUMP, "off")
    await hass.async_block_till_done()
    await _seconds(hass, freezer, 10)
    # Both peristaltic pumps report they are stopped: nothing to do.
    assert doser.calls == []
    assert not notifications


class TestWithoutPumpStates:
    """A controller that does not publish the state of its pumps."""

    @pytest.fixture
    def entry_options(self, entry_options: dict[str, Any]) -> dict[str, Any]:
        return {
            **entry_options,
            CONF_ACID_PUMP_STATE: None,
            CONF_CHLORINE_PUMP_STATE: None,
        }

    async def test_stop_is_called_blind_when_the_pump_stops(
        self,
        hass: HomeAssistant,
        mock_entry: MockConfigEntry,
        freezer: FrozenDateTimeFactory,
        doser: FakeDoser,
    ) -> None:
        freezer.move_to(START)
        set_sources(hass, pump="on")
        await setup_entry(hass, mock_entry)
        hass.states.async_set(PUMP, "off")
        await hass.async_block_till_done()
        assert sorted(doser.names()) == ["acid_stop", "chlorine_stop"]
        # Nothing can confirm it: it is asked once more and left there.
        await _seconds(hass, freezer, 5)
        await _seconds(hass, freezer, 30)
        assert len(doser.calls) <= 4
