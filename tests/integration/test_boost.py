"""Boost: start, end, cancel, persistence and the SolarSplit Manage switch."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant, ServiceCall
import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_mock_service,
)

from custom_components.poolwise.const import (
    CONF_NOTIFY_SERVICE,
    CONF_PUMP_RUNNING_ENTITY,
    DOMAIN,
)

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


# ---------------------------------------------------------------------------
# "Manage" is back as it was before the boost, whatever happens in between
# ---------------------------------------------------------------------------


async def _press(hass: HomeAssistant, button: str) -> None:
    await hass.services.async_call(
        "button", "press", {"entity_id": f"button.poolwise_{button}"}, blocking=True
    )
    await hass.async_block_till_done()


async def test_cancel_gives_manage_back(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    switch_calls: list[ServiceCall],
) -> None:
    """A real test: boost, cancel after five minutes, and "Manage" 15 s later."""
    freezer.move_to(START)
    set_sources(hass, pump="off", manage="on")
    await setup_entry(hass, mock_entry)
    await _press(hass, "boost")
    assert hass.states.get(MANAGE).state == "off"
    await advance(hass, freezer, minutes=5)
    await _press(hass, "cancel_boost")
    assert hass.states.get(PUMP).state == "off"
    # Not in the same instant as the pump: its manager must see it stopped first.
    assert hass.states.get(MANAGE).state == "off"
    assert _handback(hass)["handback_phase"] == "settling"
    await advance(hass, freezer, seconds=16)
    assert hass.states.get(MANAGE).state == "on"
    assert _handback(hass)["handback_pending"] is False
    assert _handback(hass)["handback_phase"] is None
    # Cancelling again changes nothing.
    await _press(hass, "cancel_boost")
    await advance(hass, freezer, minutes=1)
    assert _order(switch_calls).count(("turn_on", MANAGE)) == 1
    assert hass.states.get(MANAGE).state == "on"


async def test_three_boosts_in_a_row_restore_what_was_there_before_the_first(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    switch_calls: list[ServiceCall],
) -> None:
    """Boost, cancel, boost again within seconds, a boost over a boost, cancel."""
    freezer.move_to(START)
    set_sources(hass, pump="off", manage="on")
    await setup_entry(hass, mock_entry)
    await _press(hass, "boost")
    await _press(hass, "cancel_boost")
    await advance(hass, freezer, seconds=3)
    await _press(hass, "boost")  # "Manage" is still off: that is not its state
    await advance(hass, freezer, minutes=1)
    await _press(hass, "boost")  # a boost over a boost only moves its end
    assert hass.states.get(MANAGE).state == "off"
    await advance(hass, freezer, minutes=1)
    await _press(hass, "cancel_boost")
    await advance(hass, freezer, seconds=16)
    assert hass.states.get(MANAGE).state == "on"
    assert _order(switch_calls).count(("turn_on", MANAGE)) == 1


async def test_new_boost_right_after_manage_was_restored(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    switch_calls: list[ServiceCall],
) -> None:
    """Two seconds after "Manage" came back (a real case): off again, then on."""
    freezer.move_to(START)
    set_sources(hass, pump="off", manage="on")
    await setup_entry(hass, mock_entry)
    await _press(hass, "boost")
    await _press(hass, "cancel_boost")
    await advance(hass, freezer, seconds=16)
    assert hass.states.get(MANAGE).state == "on"
    await advance(hass, freezer, seconds=2)
    await _press(hass, "boost")
    assert hass.states.get(MANAGE).state == "off"
    await _press(hass, "cancel_boost")
    await advance(hass, freezer, seconds=16)
    assert hass.states.get(MANAGE).state == "on"


async def test_restart_during_a_boost_that_has_ended_gives_manage_back(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    switch_calls: list[ServiceCall],
) -> None:
    freezer.move_to(START)
    set_sources(hass, pump="off", manage="on")
    await setup_entry(hass, mock_entry)
    await hass.services.async_call(DOMAIN, "boost", {"duration": 0.5}, blocking=True)
    assert await hass.config_entries.async_unload(mock_entry.entry_id)
    await hass.async_block_till_done()
    assert (hass.states.get(PUMP).state, hass.states.get(MANAGE).state) == ("on", "off")

    await advance(hass, freezer, hours=1)  # the boost ended while stopped
    assert await hass.config_entries.async_setup(mock_entry.entry_id)
    await hass.async_block_till_done()
    assert hass.states.get("binary_sensor.poolwise_boost_active").state == "off"
    assert hass.states.get(PUMP).state == "off"
    await advance(hass, freezer, seconds=16)
    assert hass.states.get(MANAGE).state == "on"


class TestManageDoesNotObey:
    """The order to turn "Manage" back on is checked, and given again."""

    @pytest.fixture
    def entry_options(self, entry_options: dict[str, object]) -> dict[str, object]:
        return {**entry_options, CONF_NOTIFY_SERVICE: "notify.phone"}

    @pytest.fixture
    def manage_calls(self, hass: HomeAssistant) -> dict[str, object]:
        """Switches that obey, and a "Manage" that may ignore being turned on."""
        box: dict[str, object] = {"obeys": False, "on": 0}

        async def _turn_on(call: ServiceCall) -> None:
            entity_id = call.data["entity_id"]
            if entity_id == MANAGE:
                box["on"] = int(box["on"]) + 1  # type: ignore[call-overload]
                if not box["obeys"]:
                    return
            hass.states.async_set(entity_id, "on")

        async def _turn_off(call: ServiceCall) -> None:
            hass.states.async_set(call.data["entity_id"], "off")

        hass.services.async_register("homeassistant", "turn_on", _turn_on)
        hass.services.async_register("homeassistant", "turn_off", _turn_off)
        return box

    async def test_it_is_asked_again_and_the_user_is_told(
        self,
        hass: HomeAssistant,
        mock_entry: MockConfigEntry,
        freezer: FrozenDateTimeFactory,
        manage_calls: dict[str, object],
    ) -> None:
        notifications = async_mock_service(hass, "notify", "phone")
        freezer.move_to(START)
        set_sources(hass, pump="off", manage="on")
        await setup_entry(hass, mock_entry)
        await hass.services.async_call(
            DOMAIN, "boost", {"duration": 0.5}, blocking=True
        )
        await hass.services.async_call(DOMAIN, "cancel_boost", {}, blocking=True)
        await advance(hass, freezer, seconds=16)
        assert manage_calls["on"] == 1 and hass.states.get(MANAGE).state == "off"
        assert _handback(hass)["handback_pending"] is True
        assert _handback(hass)["handback_phase"] == "restoring"
        await advance(hass, freezer, seconds=5)
        assert manage_calls["on"] == 2 and not notifications
        await advance(hass, freezer, seconds=10)
        assert manage_calls["on"] == 3
        assert len(notifications) == 1
        assert "not handed back" in notifications[0].data["title"]
        assert MANAGE in notifications[0].data["message"]

        # Still pending after a restart, and it goes on trying.
        assert await hass.config_entries.async_unload(mock_entry.entry_id)
        await hass.async_block_till_done()
        assert await hass.config_entries.async_setup(mock_entry.entry_id)
        await hass.async_block_till_done()
        assert _handback(hass)["handback_pending"] is True
        manage_calls["obeys"] = True
        await advance(hass, freezer, seconds=16)
        assert hass.states.get(MANAGE).state == "on"
        assert _handback(hass)["handback_pending"] is False
        asked = manage_calls["on"]
        await advance(hass, freezer, minutes=10)
        assert manage_calls["on"] == asked and len(notifications) == 1

    async def test_a_state_that_comes_late_ends_the_wait(
        self,
        hass: HomeAssistant,
        mock_entry: MockConfigEntry,
        freezer: FrozenDateTimeFactory,
        manage_calls: dict[str, object],
    ) -> None:
        freezer.move_to(START)
        set_sources(hass, pump="off", manage="on")
        await setup_entry(hass, mock_entry)
        await hass.services.async_call(
            DOMAIN, "boost", {"duration": 0.5}, blocking=True
        )
        await hass.services.async_call(DOMAIN, "cancel_boost", {}, blocking=True)
        await advance(hass, freezer, seconds=16)
        assert _handback(hass)["handback_pending"] is True
        hass.states.async_set(MANAGE, "on")  # the switch reports two seconds later
        await hass.async_block_till_done()
        assert _handback(hass)["handback_pending"] is False
        await advance(hass, freezer, minutes=10)
        assert manage_calls["on"] == 1


# ---------------------------------------------------------------------------
# A restart never starts a boost by itself, and every boost says why
# ---------------------------------------------------------------------------

BOOST = "binary_sensor.poolwise_boost_active"


async def _restart(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


async def test_restart_after_a_cancelled_boost_does_not_start_it_again(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    switch_calls: list[ServiceCall],
) -> None:
    freezer.move_to(START)
    set_sources(hass, pump="off", manage="on")
    await setup_entry(hass, mock_entry)
    await _press(hass, "boost")  # two hours
    await advance(hass, freezer, minutes=10)
    await _press(hass, "cancel_boost")
    await advance(hass, freezer, seconds=20)
    assert hass.states.get(MANAGE).state == "on"

    # Restarted well before the end the cancelled boost would have had.
    await advance(hass, freezer, minutes=30)
    switch_calls.clear()
    await _restart(hass, mock_entry)
    await advance(hass, freezer, minutes=5)

    boost = hass.states.get(BOOST)
    assert boost.state == "off"
    assert hass.states.get("sensor.poolwise_boost_end").state == "unknown"
    assert (hass.states.get(PUMP).state, hass.states.get(MANAGE).state) == ("off", "on")
    assert switch_calls == []  # nothing was switched
    # What is remembered of it is only how it started and ended.
    assert boost.attributes["start_cause"] is None
    assert boost.attributes["last_start_cause"] == "button"
    assert boost.attributes["last_end_cause"] == "cancelled_button"


async def test_restart_during_a_boost_resumes_it_until_its_end(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    switch_calls: list[ServiceCall],
    caplog: pytest.LogCaptureFixture,
) -> None:
    freezer.move_to(START)
    set_sources(hass, pump="off", manage="on")
    await setup_entry(hass, mock_entry)
    await hass.services.async_call(DOMAIN, "boost", {"duration": 2}, blocking=True)
    end = hass.states.get("sensor.poolwise_boost_end").state
    await advance(hass, freezer, minutes=30)

    caplog.clear()
    with caplog.at_level("INFO", logger="custom_components.poolwise.boost"):
        await _restart(hass, mock_entry)
    assert "Boost resumed after a restart (started by: action)" in caplog.text

    boost = hass.states.get(BOOST)
    assert boost.state == "on"
    assert boost.attributes["start_cause"] == "action"
    assert hass.states.get("sensor.poolwise_boost_end").state == end  # same end
    assert (hass.states.get(PUMP).state, hass.states.get(MANAGE).state) == ("on", "off")

    await advance(hass, freezer, minutes=89)
    assert hass.states.get(BOOST).state == "on"
    await advance(hass, freezer, minutes=2)
    boost = hass.states.get(BOOST)
    assert boost.state == "off"
    assert boost.attributes["last_start_cause"] == "action"
    assert boost.attributes["last_end_cause"] == "ended"
    await advance(hass, freezer, seconds=20)
    assert (hass.states.get(PUMP).state, hass.states.get(MANAGE).state) == ("off", "on")


async def test_restart_after_the_end_of_a_boost_does_not_start_it(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    switch_calls: list[ServiceCall],
) -> None:
    freezer.move_to(START)
    set_sources(hass, pump="off", manage="on")
    await setup_entry(hass, mock_entry)
    await _press(hass, "boost")
    assert await hass.config_entries.async_unload(mock_entry.entry_id)
    await hass.async_block_till_done()

    freezer.move_to(START + timedelta(hours=3))  # its end came while stopped
    switch_calls.clear()
    assert await hass.config_entries.async_setup(mock_entry.entry_id)
    await hass.async_block_till_done()
    await advance(hass, freezer, seconds=20)

    boost = hass.states.get(BOOST)
    assert boost.state == "off"
    assert boost.attributes["last_start_cause"] == "button"
    assert boost.attributes["last_end_cause"] == "ended_while_stopped"
    # The pump was never switched on again, and "Manage" is back on.
    assert ("turn_on", PUMP) not in _order(switch_calls)
    assert (hass.states.get(PUMP).state, hass.states.get(MANAGE).state) == ("off", "on")


async def test_every_boost_start_and_end_is_logged_with_its_cause(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    switch_calls: list[ServiceCall],
    caplog: pytest.LogCaptureFixture,
) -> None:
    freezer.move_to(START)
    set_sources(hass, pump="off", manage="on")
    await setup_entry(hass, mock_entry)
    with caplog.at_level("INFO", logger="custom_components.poolwise.boost"):
        await _press(hass, "boost")
        assert hass.states.get(BOOST).attributes["start_cause"] == "button"
        await hass.services.async_call(DOMAIN, "cancel_boost", {}, blocking=True)
        await hass.services.async_call(DOMAIN, "boost", {"duration": 1}, blocking=True)
        await advance(hass, freezer, minutes=61)
    assert "Boost started for 2.00 h (cause: button)" in caplog.text
    assert "Boost finished (cause: cancelled_action; started by: button)" in caplog.text
    assert "Boost started for 1.00 h (cause: action)" in caplog.text
    assert "Boost finished (cause: ended; started by: action)" in caplog.text
