"""The interlock: no dosing without the filtration pump running."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
import logging
from typing import Any
from unittest.mock import patch

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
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
    CONF_PUMP_POWER_THRESHOLD,
    CONF_PUMP_RUNNING_ENTITY,
    DOMAIN,
)
from custom_components.poolwise.dosing import DosingManager

from .conftest import (
    ACID_PUMP,
    ACID_STOP,
    CHLORINE_PUMP,
    CHLORINE_STOP,
    MANAGE,
    PUMP,
    FakeDoser,
    call_dose,
    run,
    set_mode,
    set_sources,
    setup_entry,
)

START = datetime(2026, 7, 1, 8, 0, tzinfo=UTC)
ALARM = "binary_sensor.poolwise_interlock_alarm"
POWER = "sensor.pool_pump_power"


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

    # A manual dose asks for the pump (a boost), and gives up without dosing
    # when the water does not start flowing.
    switched = async_mock_service(hass, "homeassistant", "turn_on")
    async_mock_service(hass, "homeassistant", "turn_off")
    task = await call_dose(hass, product="acid", volume=100)
    assert switched
    await run(hass, freezer, 6, ph=8.2, orp=500)
    with pytest.raises(HomeAssistantError) as error:
        await task
    assert error.value.translation_key == "dose_no_flow"
    assert doser.calls == []
    await hass.services.async_call(DOMAIN, "cancel_boost", {}, blocking=True)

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
    # Both pumps are told to stop; only the one that was dosing is reported.
    assert sorted(doser.names()[1:]) == ["acid_stop", "chlorine_stop"]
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
    # The alarm is on from the first request until the controller confirms.
    alarm = hass.states.get(ALARM)
    assert alarm.state == "on" and alarm.attributes["stopping"] == ["acid"]
    for expected in (2, 3):
        await _seconds(hass, freezer, 5)
        assert doser.names().count("acid_stop") == expected
    assert len(notifications) == 1

    # Still running after three requests: warn, and keep asking.
    await _seconds(hass, freezer, 5)
    assert doser.names().count("acid_stop") == 4
    assert hass.states.get(ALARM).state == "on"
    assert len(notifications) == 2
    assert "does not stop" in notifications[1].data["title"]
    for expected in range(5, 13):
        await _seconds(hass, freezer, 5)
        assert doser.names().count("acid_stop") == expected
    assert len(notifications) == 2

    # The cap of quick retries: a clear message, and the alarm stays on.
    await _seconds(hass, freezer, 5)
    asked = doser.names().count("acid_stop")
    assert asked in (12, 13)  # the backup check may ask in the same instant
    assert len(notifications) == 3
    assert "still running without flow" in notifications[2].data["title"]
    assert "check the controller" in notifications[2].data["message"]
    alarm = hass.states.get(ALARM)
    assert alarm.state == "on" and alarm.attributes["unconfirmed"] == ["acid"]
    # From now on the backup check keeps asking, every 30 s, without more warnings.
    await _seconds(hass, freezer, 30)
    await _seconds(hass, freezer, 30)
    assert doser.names().count("acid_stop") in (asked + 1, asked + 2)
    assert len(notifications) == 3 and hass.states.get(ALARM).state == "on"

    # The controller obeys at last: the alarm clears and nobody asks again.
    doser.stop_works = True
    await _seconds(hass, freezer, 30)
    assert hass.states.get(ACID_PUMP).state == "off"
    calls = doser.names().count("acid_stop")
    alarm = hass.states.get(ALARM)
    assert alarm.state == "off"
    assert alarm.attributes["stopping"] == alarm.attributes["unconfirmed"] == []
    await _seconds(hass, freezer, 60)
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
    assert sorted(doser.names()) == ["acid_stop", "chlorine_stop"]
    trip = hass.states.get("binary_sensor.poolwise_interlock_alarm").attributes
    assert trip["trips"] == 1
    assert trip["last_trip"]["product"] == "chlorine"
    assert trip["last_trip"]["origin"] == "external"
    assert trip["last_trip"]["mode"] == "shadow"

    # Something else starts a dose with the pump stopped.
    hass.states.async_set(ACID_PUMP, "on")
    await hass.async_block_till_done()
    assert doser.names().count("acid_stop") == 2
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
    # Both peristaltic pumps report they are stopped: they are told to stop
    # once all the same (their state can arrive late), with no warning.
    assert sorted(doser.names()) == ["acid_stop", "chlorine_stop"]
    assert not notifications
    alarm = hass.states.get("binary_sensor.poolwise_interlock_alarm")
    assert alarm.state == "off"
    assert alarm.attributes["trips"] == 0


@pytest.mark.parametrize("mode", ["shadow", "auto"])
async def test_a_peristaltic_pump_that_starts_without_flow_is_stopped(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
    mode: str,
) -> None:
    """Whatever the mode and whoever started it: here, the controller itself."""
    notifications = async_mock_service(hass, "notify", "phone")
    freezer.move_to(START)
    set_sources(hass, pump="off")
    await setup_entry(hass, mock_entry)
    await set_mode(hass, "chlorine", mode)
    doser.stop_works = False

    hass.states.async_set(CHLORINE_PUMP, "on")
    await hass.async_block_till_done()
    assert doser.names() == ["chlorine_stop"]
    alarm = hass.states.get(ALARM)
    assert alarm.state == "on"
    assert alarm.attributes["last_trip"]["reason"] == "dosing_without_flow"
    assert alarm.attributes["last_trip"]["mode"] == mode
    assert len(notifications) == 1

    # The controller confirms between two checks: the alarm clears at once.
    hass.states.async_set(CHLORINE_PUMP, "off")
    await hass.async_block_till_done()
    assert hass.states.get(ALARM).state == "off"
    await _seconds(hass, freezer, 60)
    assert doser.names() == ["chlorine_stop"]


class TestPowerSensor:
    """The pump is seen running by its power, read a few seconds late."""

    @pytest.fixture
    def entry_options(self, entry_options: dict[str, Any]) -> dict[str, Any]:
        return {
            **entry_options,
            CONF_PUMP_RUNNING_ENTITY: POWER,
            CONF_PUMP_POWER_THRESHOLD: 250.0,
        }

    async def test_the_pump_switch_going_off_stops_the_dose_at_once(
        self,
        hass: HomeAssistant,
        mock_entry: MockConfigEntry,
        freezer: FrozenDateTimeFactory,
        doser: FakeDoser,
    ) -> None:
        """A real case: the power sensor reported the stop 3.7 s after the relay."""
        freezer.move_to(START)
        set_sources(hass, pump="on")
        hass.states.async_set(POWER, "467", {"unit_of_measurement": "W"})
        await setup_entry(hass, mock_entry)
        assert hass.states.get("binary_sensor.poolwise_pump_running").state == "on"
        hass.states.async_set(CHLORINE_PUMP, "on")  # started on the controller
        await hass.async_block_till_done()
        assert doser.calls == []

        hass.states.async_set(PUMP, "off")  # the power still reads 467 W
        await hass.async_block_till_done()
        assert "chlorine_stop" in doser.names()
        assert hass.states.get(CHLORINE_PUMP).state == "off"
        # The sensor and the interlock read the same source.
        assert hass.states.get("binary_sensor.poolwise_pump_running").state == "off"
        trip = hass.states.get(ALARM).attributes["last_trip"]
        assert (trip["reason"], trip["origin"]) == ("pump_stopped", "external")
        assert hass.states.get(ALARM).state == "off"  # confirmed already

    async def test_the_pump_is_switched_off_when_a_boost_is_cancelled(
        self,
        hass: HomeAssistant,
        mock_entry: MockConfigEntry,
        freezer: FrozenDateTimeFactory,
        doser: FakeDoser,
        switch_calls: list[Any],
    ) -> None:
        """Cancelling a boost with a peristaltic pump dosing: stopped with the relay."""
        freezer.move_to(START)
        set_sources(hass, pump="off", manage="on")
        hass.states.async_set(POWER, "3", {"unit_of_measurement": "W"})
        await setup_entry(hass, mock_entry)
        await hass.services.async_call(DOMAIN, "boost", {"duration": 1}, blocking=True)
        hass.states.async_set(POWER, "467", {"unit_of_measurement": "W"})
        await hass.async_block_till_done()
        doser.calls.clear()
        hass.states.async_set(CHLORINE_PUMP, "on")
        await hass.async_block_till_done()
        assert doser.calls == []

        await hass.services.async_call(DOMAIN, "cancel_boost", {}, blocking=True)
        await hass.async_block_till_done()
        # The power sensor has not said anything yet, and "Manage" is still off.
        assert hass.states.get(POWER).state == "467"
        assert hass.states.get(MANAGE).state == "off"
        assert "chlorine_stop" in doser.names()
        assert hass.states.get(CHLORINE_PUMP).state == "off"
        assert hass.states.get(ALARM).attributes["trips"] == 1


async def test_the_backup_check_finds_a_pump_no_event_told_about(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
) -> None:
    freezer.move_to(START)
    set_sources(hass, pump="off")
    # The state changes of the peristaltic pumps never reach the interlock.
    with patch.object(DosingManager, "_peristaltic_event", lambda *_: None):
        await setup_entry(hass, mock_entry)
    hass.states.async_set(CHLORINE_PUMP, "on")
    await hass.async_block_till_done()
    assert doser.calls == []
    await _seconds(hass, freezer, 30)
    assert doser.names() == ["chlorine_stop"]
    assert hass.states.get(CHLORINE_PUMP).state == "off"
    trip = hass.states.get(ALARM).attributes["last_trip"]
    assert trip["reason"] == "periodic_check"
    await _seconds(hass, freezer, 30)
    assert hass.states.get(ALARM).state == "off"
    assert doser.names() == ["chlorine_stop"]


# ---------------------------------------------------------------------------
# Start-up: the dosing controller connects after PoolWise
# ---------------------------------------------------------------------------


def _warnings(caplog: pytest.LogCaptureFixture) -> list[str]:
    return [
        record.getMessage()
        for record in caplog.records
        if record.name.startswith("custom_components.poolwise")
        and record.levelno >= logging.WARNING
    ]


async def test_a_normal_start_logs_no_warning(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
    caplog: pytest.LogCaptureFixture,
) -> None:
    freezer.move_to(START)
    set_sources(hass, pump="off")
    await setup_entry(hass, mock_entry)
    hass.states.async_set(PUMP, "on")
    await hass.async_block_till_done()
    hass.states.async_set(PUMP, "off")
    await hass.async_block_till_done()
    await _seconds(hass, freezer, 60)
    assert _warnings(caplog) == []
    assert hass.states.get(ALARM).state == "off"


async def test_stop_actions_that_appear_after_the_start_are_called_then(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Home Assistant starts before the controller is connected: no actions yet."""
    freezer.move_to(START)
    set_sources(hass, pump="unavailable", acid_pump="unavailable")
    hass.states.async_set(CHLORINE_PUMP, "unavailable")
    await setup_entry(hass, mock_entry)
    hass.states.async_set(PUMP, "off")  # the relay reports: the pump is stopped
    await hass.async_block_till_done()
    await _seconds(hass, freezer, 5)
    await _seconds(hass, freezer, 10)
    await _seconds(hass, freezer, 20)
    # Nothing is seen dosing: waiting for the controller is not worth a warning.
    assert _warnings(caplog) == []
    assert hass.states.get(ALARM).state == "off"

    doser = FakeDoser(hass)  # the controller connects: its actions are registered
    await hass.async_block_till_done()
    assert sorted(doser.names()) == ["acid_stop", "chlorine_stop"]
    assert _warnings(caplog) == []
    # Nothing is left waiting.
    await _seconds(hass, freezer, 300)
    assert sorted(doser.names()) == ["acid_stop", "chlorine_stop"]


async def test_stop_actions_that_stay_away_are_warned_about_once(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    caplog: pytest.LogCaptureFixture,
) -> None:
    freezer.move_to(START)
    set_sources(hass, pump="on")
    await setup_entry(hass, mock_entry)
    hass.states.async_set(PUMP, "off")
    await hass.async_block_till_done()
    for _ in range(20):
        await _seconds(hass, freezer, 30)
    warnings = _warnings(caplog)
    assert len(warnings) == 1
    assert ACID_STOP in warnings[0] and CHLORINE_STOP in warnings[0]


def _offline_controller(hass: HomeAssistant) -> list[str]:
    """Stop actions that exist but fail: the controller is not connected."""
    calls: list[str] = []

    def _handler(name: str):
        async def _handle(_call: Any) -> None:
            calls.append(name)
            raise HomeAssistantError("Not connected to pool-controller")

        return _handle

    for name, action in (("acid_stop", ACID_STOP), ("chlorine_stop", CHLORINE_STOP)):
        hass.services.async_register(*action.split(".", 1), _handler(name))
    return calls


async def test_a_controller_offline_at_the_start_is_not_worth_a_warning(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """The stop actions exist but answer "Not connected" for a few seconds."""
    freezer.move_to(START)
    calls = _offline_controller(hass)
    set_sources(hass, pump="unavailable")
    await setup_entry(hass, mock_entry)
    hass.states.async_set(PUMP, "on")
    await hass.async_block_till_done()
    hass.states.async_set(PUMP, "off")
    await hass.async_block_till_done()
    await _seconds(hass, freezer, 5)
    await _seconds(hass, freezer, 10)
    assert sorted(set(calls)) == ["acid_stop", "chlorine_stop"]
    assert _warnings(caplog) == []

    doser = FakeDoser(hass)  # the controller connects: the calls go through
    await _seconds(hass, freezer, 20)
    assert sorted(doser.names()) == ["acid_stop", "chlorine_stop"]
    for _ in range(10):
        await _seconds(hass, freezer, 30)
    assert _warnings(caplog) == []
    assert sorted(doser.names()) == ["acid_stop", "chlorine_stop"]


async def test_a_controller_that_stays_offline_is_warned_about_once(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    caplog: pytest.LogCaptureFixture,
) -> None:
    freezer.move_to(START)
    _offline_controller(hass)
    set_sources(hass, pump="on")
    await setup_entry(hass, mock_entry)
    hass.states.async_set(PUMP, "off")
    await hass.async_block_till_done()
    await _seconds(hass, freezer, 60)
    assert _warnings(caplog) == []
    for _ in range(30):
        await _seconds(hass, freezer, 30)
    warnings = _warnings(caplog)
    assert len(warnings) == 2  # one per stop action, never again
    assert any(ACID_STOP in warning for warning in warnings)
    assert any(CHLORINE_STOP in warning for warning in warnings)
    assert all("Not connected" in warning for warning in warnings)


async def test_a_controller_offline_with_a_pump_dosing_is_warned_about_at_once(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    caplog: pytest.LogCaptureFixture,
) -> None:
    freezer.move_to(START)
    _offline_controller(hass)
    set_sources(hass, pump="off", chlorine_pump="on")
    await setup_entry(hass, mock_entry)
    await hass.async_block_till_done()
    warnings = [w for w in _warnings(caplog) if "Could not call" in w]
    assert len(warnings) == 1
    assert CHLORINE_STOP in warnings[0]
    assert hass.states.get(ALARM).state == "on"
    for _ in range(4):
        await _seconds(hass, freezer, 5)
    warnings = [w for w in _warnings(caplog) if "Could not call" in w]
    assert len(warnings) == 1


async def test_start_with_a_peristaltic_pump_running_and_no_stop_action(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """The worst start: a pump is dosing without flow and it cannot be stopped yet."""
    notifications = async_mock_service(hass, "notify", "phone")
    freezer.move_to(START)
    set_sources(hass, pump="off", chlorine_pump="on")
    await setup_entry(hass, mock_entry)
    assert hass.states.get(ALARM).state == "on"
    assert hass.states.get(ALARM).attributes["last_trip"]["product"] == "chlorine"
    assert len(notifications) == 1
    for _ in range(4):
        await _seconds(hass, freezer, 5)
    # One warning for the start, not one per attempt.
    assert len(_warnings(caplog)) == 2  # the trip, and the missing action
    assert sum("does not exist" in line for line in _warnings(caplog)) == 1

    doser = FakeDoser(hass)  # the controller connects
    await hass.async_block_till_done()
    assert doser.names() == ["chlorine_stop"]  # at once, not at the next retry
    assert hass.states.get(CHLORINE_PUMP).state == "off"
    assert hass.states.get(ALARM).state == "off"
    assert sum("does not exist" in line for line in _warnings(caplog)) == 1


async def test_a_pump_seen_running_once_its_state_is_valid_is_stopped(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
) -> None:
    """At start-up the states come late: the check is made when they are valid."""
    freezer.move_to(START)
    set_sources(hass, pump="unavailable", chlorine_pump="unavailable")
    await setup_entry(hass, mock_entry)
    doser.calls.clear()
    hass.states.async_set(PUMP, "off")
    await hass.async_block_till_done()
    doser.calls.clear()
    assert hass.states.get(ALARM).attributes["trips"] == 0
    hass.states.async_set(CHLORINE_PUMP, "on")
    await hass.async_block_till_done()
    assert doser.names() == ["chlorine_stop"]
    assert hass.states.get(ALARM).attributes["trips"] == 1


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
