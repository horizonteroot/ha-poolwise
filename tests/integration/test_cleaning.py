"""The cleaning mode: vacuuming, backwash and rinse, step by step."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import Event, HomeAssistant, ServiceCall, callback
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
    async_mock_service,
)

from custom_components.poolwise.const import (
    CONF_COOPERATIVE,
    CONF_NOTIFY_SERVICE,
    CONF_PUMP_POWER_SENSOR,
    CONFIG_ENTRY_MINOR_VERSION,
    CONFIG_ENTRY_VERSION,
    DOMAIN,
)

from .conftest import (
    PUMP,
    FakeDoser,
    advance,
    run,
    set_mode,
    set_sources,
    setup_entry,
)
from .solarsplit import FakeSolarSplit

START = datetime(2026, 7, 1, 8, 0, tzinfo=UTC)
POWER = "sensor.pool_pump_power"
ASSISTANT = "sensor.poolwise_cleaning_assistant"


@pytest.fixture
def entry_options(entry_options: dict[str, Any]) -> dict[str, Any]:
    return {**entry_options, CONF_NOTIFY_SERVICE: "notify.phone"}


def _state(hass: HomeAssistant) -> str:
    return hass.states.get(ASSISTANT).state


def _attributes(hass: HomeAssistant) -> dict[str, Any]:
    return dict(hass.states.get(ASSISTANT).attributes)


def _sensor(hass: HomeAssistant, key: str):
    return hass.states.get(f"sensor.poolwise_{key}")


def _tasks(hass: HomeAssistant) -> list[dict[str, Any]]:
    return _sensor(hass, "open_tasks").attributes["tasks"]


def _titles(hass: HomeAssistant) -> list[str]:
    return [task["title"] for task in _tasks(hass)]


async def _call(hass: HomeAssistant, service: str, **data: Any) -> None:
    await hass.services.async_call(DOMAIN, service, data, blocking=True)
    await hass.async_block_till_done()


async def _press(hass: HomeAssistant, button: str) -> None:
    await hass.services.async_call(
        "button", "press", {"entity_id": f"button.poolwise_{button}"}, blocking=True
    )
    await hass.async_block_till_done()


async def _until(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, state: str
) -> None:
    """Let the seconds of a timed step of the cleaning pass."""
    for _ in range(60):
        if _state(hass) == state:
            return
        freezer.tick(timedelta(seconds=5))
        async_fire_time_changed(hass)
        await hass.async_block_till_done()
    raise AssertionError(f"still {_state(hass)}, not {state}")


def _follow(hass: HomeAssistant) -> list[tuple[str, str]]:
    """Every step of the cleaning with the state of the pump when it began."""
    steps: list[tuple[str, str]] = []

    @callback
    def _changed(event: Event) -> None:
        if event.data["entity_id"] != ASSISTANT:
            return
        new = event.data["new_state"]
        old = event.data["old_state"]
        if new is None or (old is not None and old.state == new.state):
            return
        steps.append((new.state, hass.states.get(PUMP).state))

    hass.bus.async_listen("state_changed", _changed)
    return steps


def _cooperative(options: dict[str, Any]) -> MockConfigEntry:
    return MockConfigEntry(
        domain=DOMAIN,
        title="PoolWise",
        version=CONFIG_ENTRY_VERSION,
        minor_version=CONFIG_ENTRY_MINOR_VERSION,
        data={"name": "PoolWise"},
        options={**options, CONF_COOPERATIVE: True},
    )


# --- vacuuming ---------------------------------------------------------------
class TestVacuum:
    """The pump is kept running while the floor is vacuumed, with no dosing."""

    async def test_the_steps_with_the_pump_held_and_no_dosing(
        self,
        hass: HomeAssistant,
        mock_entry: MockConfigEntry,
        freezer: FrozenDateTimeFactory,
        switch_calls: list[ServiceCall],
        doser: FakeDoser,
    ) -> None:
        freezer.move_to(START)
        set_sources(hass, pump="off", orp="600")
        await setup_entry(hass, mock_entry)
        await set_mode(hass, "chlorine", "auto")
        await run(hass, freezer, 2, ph=7.4, orp=600)
        assert _state(hass) == "idle"

        await _call(hass, "start_cleaning")
        assert _state(hass) == "valves"
        attributes = _attributes(hass)
        assert (attributes["mode"], attributes["step"], attributes["steps"]) == (
            "vacuum",
            1,
            3,
        )
        assert attributes["waiting"] is True
        assert attributes["instructions"].startswith("Close the skimmer valves")
        assert "for 3 h" in attributes["instructions"]
        # Nothing moved yet: the pump is as it was.
        assert hass.states.get(PUMP).state == "off"

        await _press(hass, "cleaning_next")
        assert _state(hass) == "vacuuming"
        assert hass.states.get(PUMP).state == "on"
        ends = datetime.fromisoformat(_attributes(hass)["ends_at"])
        assert ends == START + timedelta(minutes=2, hours=3)

        # Half an hour with the chlorine low: not one dose.
        await run(hass, freezer, 30, ph=7.4, orp=600)
        assert hass.states.get(PUMP).state == "on"
        assert _sensor(hass, "chlorine_status").state == "cleaning"
        assert doser.doses() == []
        text = _sensor(hass, "explanation").attributes["text"]
        assert "Cleaning mode: nothing is dosed" in text
        with pytest.raises((ServiceValidationError, HomeAssistantError)):
            await _call(hass, "dose", product="chlorine", volume=100)
        assert doser.doses() == []

        # Next while vacuuming: the same time again, from now.
        await _press(hass, "cleaning_next")
        ends = datetime.fromisoformat(_attributes(hass)["ends_at"])
        assert ends == START + timedelta(minutes=32, hours=3)

        await _call(hass, "stop_cleaning")
        assert _state(hass) == "restore"
        assert _attributes(hass)["instructions"].startswith(
            "Open the skimmer valves again"
        )
        assert doser.doses() == []
        await _press(hass, "cleaning_next")
        assert _state(hass) == "done"
        last = _attributes(hass)["last"]
        assert last["mode"] == "vacuum"
        assert last["vacuumed"] is True
        assert last["backwashed"] is False

        # Back to normal: the chlorine is dosed again.
        hass.states.async_set(PUMP, "on")
        await run(hass, freezer, 20, ph=7.4, orp=600)
        assert [name for name, _ in doser.doses()] == ["chlorine_dose"]

    async def test_the_time_runs_out(
        self,
        hass: HomeAssistant,
        mock_entry: MockConfigEntry,
        freezer: FrozenDateTimeFactory,
        switch_calls: list[ServiceCall],
    ) -> None:
        notifications = async_mock_service(hass, "notify", "phone")
        freezer.move_to(START)
        set_sources(hass, pump="off")
        await setup_entry(hass, mock_entry)
        await _press(hass, "cleaning_start")
        await _press(hass, "cleaning_next")
        await advance(hass, freezer, hours=2, minutes=58)
        assert _state(hass) == "vacuuming"
        await advance(hass, freezer, minutes=4)
        assert _state(hass) == "restore"
        assert hass.states.get(PUMP).state == "off"
        titles = [call.data["title"] for call in notifications]
        assert "PoolWise: the vacuum time is over" in titles
        # Cancelling before anything moved leaves no trace.
        await _press(hass, "cleaning_next")
        await _press(hass, "cleaning_start")
        await _press(hass, "cleaning_stop")
        assert _state(hass) == "cancelled"

    async def test_solarsplit_is_asked_to_hold_the_pump(
        self,
        hass: HomeAssistant,
        entry_options: dict[str, Any],
        freezer: FrozenDateTimeFactory,
        switch_calls: list[ServiceCall],
    ) -> None:
        freezer.move_to(START)
        set_sources(hass, pump="off")
        peer = FakeSolarSplit(hass)
        await setup_entry(hass, _cooperative(entry_options))
        await run(hass, freezer, 2, ph=7.4, orp=700)
        await _call(hass, "start_cleaning", mode="vacuum")
        await _press(hass, "cleaning_next")
        await run(hass, freezer, 2, ph=7.4, orp=700)

        request = [r for r in peer.of("run_request") if r.get("action") == "start"][-1]
        assert request["reason"] == "cleaning"
        hold = [h for h in peer.of("hold") if h.get("action") == "start"][-1]
        assert hold["reason"] == "cleaning"
        until = datetime.fromisoformat(hold["until"])
        assert until == START + timedelta(minutes=2, hours=3)
        assert hass.states.get(PUMP).state == "on"
        # PoolWise does not switch the pump of SolarSplit itself.
        assert switch_calls == []

        await _call(hass, "stop_cleaning")
        await _press(hass, "cleaning_next")
        assert peer.of("hold")[-1]["action"] in ("release", "cancel")
        assert not peer.of("safety_stop")

    async def test_vacuuming_to_waste_moves_the_valve_with_the_pump_stopped(
        self,
        hass: HomeAssistant,
        mock_entry: MockConfigEntry,
        freezer: FrozenDateTimeFactory,
        switch_calls: list[ServiceCall],
    ) -> None:
        freezer.move_to(START)
        set_sources(hass, pump="on")
        await setup_entry(hass, mock_entry)
        coordinator = mock_entry.runtime_data
        await run(hass, freezer, 2, ph=7.4, orp=700)
        steps = _follow(hass)

        await _press(hass, "cleaning_start_waste")
        await hass.async_block_till_done()
        assert _state(hass) == "to_waste"
        assert hass.states.get(PUMP).state == "off"
        assert coordinator.link.safety == "cleaning"
        assert "WASTE" in _attributes(hass)["instructions"]

        await _press(hass, "cleaning_next")
        assert _state(hass) == "vacuuming"
        assert coordinator.link.safety is None
        assert hass.states.get(PUMP).state == "on"
        assert "throws water away" in _attributes(hass)["instructions"]

        await _press(hass, "cleaning_stop")
        await hass.async_block_till_done()
        assert _state(hass) == "from_waste"
        assert hass.states.get(PUMP).state == "off"
        assert coordinator.link.safety == "cleaning"
        await _press(hass, "cleaning_next")
        assert _state(hass) == "done"
        assert coordinator.link.safety is None
        assert [state for state, _ in steps] == [
            "to_waste",
            "vacuuming",
            "from_waste",
            "done",
        ]

    async def test_a_power_drop_while_vacuuming_asks_for_a_backwash(
        self,
        hass: HomeAssistant,
        entry_options: dict[str, Any],
        freezer: FrozenDateTimeFactory,
        switch_calls: list[ServiceCall],
    ) -> None:
        notifications = async_mock_service(hass, "notify", "phone")
        freezer.move_to(START)
        set_sources(hass, pump="off")
        hass.states.async_set(POWER, "0", {"unit_of_measurement": "W"})
        entry = MockConfigEntry(
            domain=DOMAIN,
            title="PoolWise",
            version=CONFIG_ENTRY_VERSION,
            minor_version=CONFIG_ENTRY_MINOR_VERSION,
            data={"name": "PoolWise"},
            options={**entry_options, CONF_PUMP_POWER_SENSOR: POWER},
        )
        await setup_entry(hass, entry)
        await _press(hass, "cleaning_start")
        await _press(hass, "cleaning_next")
        hass.states.async_set(POWER, "750", {"unit_of_measurement": "W"})
        await run(hass, freezer, 10, ph=7.4, orp=700)
        assert _attributes(hass)["power_drop"] is False
        assert "Backwash the filter" not in _titles(hass)

        # The filter fills up with what the vacuum picks: the pump moves less.
        hass.states.async_set(POWER, "640", {"unit_of_measurement": "W"})
        await run(hass, freezer, 4, ph=7.4, orp=700)
        attributes = _attributes(hass)
        assert attributes["power_drop"] is True
        assert "it is time to backwash" in attributes["instructions"]
        assert "Backwash the filter" in _titles(hass)
        assert "PoolWise: the filter is filling up" in [
            call.data["title"] for call in notifications
        ]
        # The cleaning does not count as a clogged filter for the monitor.
        assert _sensor(hass, "filter_state").state != "clogged"


# --- backwash and rinse ------------------------------------------------------
class TestBackwash:
    """The multiport valve never moves with the pump running."""

    async def test_the_pump_is_stopped_at_every_valve_change(
        self,
        hass: HomeAssistant,
        mock_entry: MockConfigEntry,
        freezer: FrozenDateTimeFactory,
        switch_calls: list[ServiceCall],
        doser: FakeDoser,
    ) -> None:
        freezer.move_to(START)
        set_sources(hass, pump="on", orp="600")
        await setup_entry(hass, mock_entry)
        coordinator = mock_entry.runtime_data
        await set_mode(hass, "chlorine", "auto")
        await run(hass, freezer, 2, ph=7.4, orp=700)
        coordinator.care.filter_hours = 40.0
        steps = _follow(hass)

        await _call(hass, "start_cleaning", mode="backwash")
        await hass.async_block_till_done()
        assert _state(hass) == "to_backwash"
        assert hass.states.get(PUMP).state == "off"
        assert coordinator.link.safety == "cleaning"
        attributes = _attributes(hass)
        assert attributes["pump_held_stopped"] is True
        assert "BACKWASH" in attributes["instructions"]
        assert "120 s" in attributes["instructions"]
        # However long the user takes, the pump stays stopped.
        await run(hass, freezer, 10, ph=7.4, orp=600)
        assert hass.states.get(PUMP).state == "off"

        await _press(hass, "cleaning_next")
        await _until(hass, freezer, "to_rinse")
        assert hass.states.get(PUMP).state == "off"
        assert coordinator.link.safety == "cleaning"
        assert "RINSE" in _attributes(hass)["instructions"]
        assert "30 s" in _attributes(hass)["instructions"]

        await _press(hass, "cleaning_next")
        await _until(hass, freezer, "to_filter")
        assert hass.states.get(PUMP).state == "off"
        assert coordinator.link.safety == "cleaning"
        assert "FILTER" in _attributes(hass)["instructions"]

        await _press(hass, "cleaning_next")
        assert _state(hass) == "done"
        assert coordinator.link.safety is None

        # Every step that moves the valve began with the pump stopped, and
        # the pump ran for the backwash and for the rinse.
        assert [state for state, _ in steps] == [
            "to_backwash",
            "backwashing",
            "to_rinse",
            "rinsing",
            "to_filter",
            "done",
        ]
        pump = dict(steps)
        assert pump["to_backwash"] == pump["to_rinse"] == pump["to_filter"] == "off"
        order = [
            call.service
            for call in switch_calls
            if call.data["entity_id"] in (PUMP, [PUMP])
        ]
        changes = [a for a, b in zip(order, [None, *order], strict=False) if a != b]
        assert changes == ["turn_off", "turn_on", "turn_off", "turn_on", "turn_off"]
        # Nothing was dosed, and the backwash counts as a clean filter.
        assert doser.doses() == []
        assert coordinator.care.filter_hours == 0.0
        assert _attributes(hass)["last"]["backwashed"] is True

    async def test_it_does_not_start_over_another_stop_nor_twice(
        self,
        hass: HomeAssistant,
        mock_entry: MockConfigEntry,
        freezer: FrozenDateTimeFactory,
        switch_calls: list[ServiceCall],
    ) -> None:
        freezer.move_to(START)
        set_sources(hass, pump="on")
        await setup_entry(hass, mock_entry)
        coordinator = mock_entry.runtime_data
        coordinator.link.set_safety("no_flow")
        with pytest.raises(ServiceValidationError):
            await _call(hass, "start_cleaning", mode="backwash")
        assert _state(hass) == "idle"
        assert coordinator.link.safety == "no_flow"
        coordinator.link.clear_safety()

        with pytest.raises(ServiceValidationError):
            await _call(hass, "cleaning_next")
        with pytest.raises(ServiceValidationError):
            await _call(hass, "stop_cleaning")
        await _call(hass, "start_cleaning", mode="backwash")
        with pytest.raises(ServiceValidationError):
            await _call(hass, "start_cleaning", mode="vacuum")
        # Stopping half way goes to the step that puts the valve back.
        await _call(hass, "stop_cleaning")
        assert _state(hass) == "to_filter"
        assert coordinator.link.safety == "cleaning"
        await _call(hass, "cleaning_next")
        assert _state(hass) == "done"
        assert coordinator.link.safety is None
        # Nothing was washed: the filter is not logged as clean.
        assert _attributes(hass)["last"]["backwashed"] is False

    async def test_solarsplit_gets_a_safety_stop_for_each_valve_change(
        self,
        hass: HomeAssistant,
        entry_options: dict[str, Any],
        freezer: FrozenDateTimeFactory,
        switch_calls: list[ServiceCall],
    ) -> None:
        freezer.move_to(START)
        set_sources(hass, pump="on")
        peer = FakeSolarSplit(hass)
        await setup_entry(hass, _cooperative(entry_options))
        await run(hass, freezer, 2, ph=7.4, orp=700)

        await _call(hass, "start_cleaning", mode="backwash")
        assert peer.last("safety_stop") == {"action": "stop", "reason": "cleaning"}
        assert hass.states.get(PUMP).state == "off"
        await _press(hass, "cleaning_next")
        await _until(hass, freezer, "to_rinse")
        await _press(hass, "cleaning_next")
        await _until(hass, freezer, "to_filter")
        await _press(hass, "cleaning_next")
        actions = [message["action"] for message in peer.of("safety_stop")]
        assert actions == ["stop", "release", "stop", "release", "stop", "release"]
        runs = [r for r in peer.of("run_request") if r.get("action") == "start"]
        assert [r["reason"] for r in runs] == ["cleaning", "cleaning"]
        assert switch_calls == []

    async def test_a_restart_half_way_waits_with_the_pump_stopped(
        self,
        hass: HomeAssistant,
        mock_entry: MockConfigEntry,
        freezer: FrozenDateTimeFactory,
        switch_calls: list[ServiceCall],
    ) -> None:
        freezer.move_to(START)
        set_sources(hass, pump="on")
        await setup_entry(hass, mock_entry)
        await _call(hass, "start_cleaning", mode="backwash")
        assert _state(hass) == "to_backwash"

        assert await hass.config_entries.async_unload(mock_entry.entry_id)
        await hass.async_block_till_done()
        hass.states.async_set(PUMP, "on")
        assert await hass.config_entries.async_setup(mock_entry.entry_id)
        await hass.async_block_till_done()
        await run(hass, freezer, 2, ph=7.4, orp=700)

        assert _state(hass) == "to_filter"
        assert mock_entry.runtime_data.link.safety == "cleaning"
        assert hass.states.get(PUMP).state == "off"
        assert _attributes(hass)["instructions"].startswith(
            "Home Assistant restarted in the middle of the cleaning."
        )
        await _press(hass, "cleaning_next")
        assert _state(hass) == "done"
        assert mock_entry.runtime_data.link.safety is None


# --- the tasks ---------------------------------------------------------------
async def _complete(hass: HomeAssistant, title: str) -> None:
    response = await hass.services.async_call(
        "todo",
        "get_items",
        {"entity_id": "todo.poolwise_tasks"},
        blocking=True,
        return_response=True,
    )
    items = response["todo.poolwise_tasks"]["items"]
    uid = next(item["uid"] for item in items if item["summary"] == title)
    await hass.services.async_call(
        "todo",
        "update_item",
        {"entity_id": "todo.poolwise_tasks", "item": uid, "status": "completed"},
        blocking=True,
    )
    await hass.async_block_till_done()


class TestVacuumTask:
    """After mud rain the vacuum is asked for until the floor is clean."""

    async def test_it_comes_back_every_day_until_the_floor_is_clean(
        self,
        hass: HomeAssistant,
        mock_entry: MockConfigEntry,
        freezer: FrozenDateTimeFactory,
        switch_calls: list[ServiceCall],
    ) -> None:
        freezer.move_to(START)
        set_sources(hass, pump="off")
        await setup_entry(hass, mock_entry)
        await run(hass, freezer, 2, ph=7.4, orp=700)
        assert "Vacuum the pool" not in _titles(hass)

        # The user says it rained mud (nobody forecast it).
        await _press(hass, "mud_rain_happened")
        await run(hass, freezer, 2, ph=7.4, orp=700)
        task = next(t for t in _tasks(hass) if t["title"] == "Vacuum the pool")
        assert task["kind"] == "vacuum"
        assert task["reason"] == "mud_rain"
        assert "The mud rain left dirt on the floor." in task["description"]

        # Vacuumed, and the floor is not clean yet: not asked again today...
        await _press(hass, "cleaning_start")
        await _press(hass, "cleaning_next")
        await run(hass, freezer, 30, ph=7.4, orp=700)
        assert "Vacuum the pool" not in _titles(hass)
        await _press(hass, "cleaning_stop")
        await _press(hass, "cleaning_next")
        await run(hass, freezer, 60, ph=7.4, orp=700)
        assert "Vacuum the pool" not in _titles(hass)

        # ... and asked again the next day.
        await advance(hass, freezer, hours=32)
        assert "Vacuum the pool" in _titles(hass)

        # A second pass, and this time the floor is clean.
        await _press(hass, "cleaning_start")
        await _press(hass, "cleaning_next")
        await _call(hass, "stop_cleaning", floor_clean=True)
        await _press(hass, "cleaning_next")
        assert _attributes(hass)["last"]["floor_clean"] is True
        await advance(hass, freezer, hours=50)
        assert "Vacuum the pool" not in _titles(hass)
        assert _attributes(hass)["vacuum_wanted"] is None

    async def test_done_in_the_list_means_the_floor_is_clean(
        self,
        hass: HomeAssistant,
        mock_entry: MockConfigEntry,
        freezer: FrozenDateTimeFactory,
    ) -> None:
        freezer.move_to(START)
        set_sources(hass, pump="off")
        await setup_entry(hass, mock_entry)
        await _call(hass, "report_mud_rain")
        await run(hass, freezer, 2, ph=7.4, orp=700)
        assert "Vacuum the pool" in _titles(hass)
        await _complete(hass, "Vacuum the pool")
        await advance(hass, freezer, hours=50)
        assert "Vacuum the pool" not in _titles(hass)


async def test_after_mud_rain_a_rise_of_the_ph_asks_for_a_check(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    """Saharan dust is alkaline: the pH is watched for three days."""
    freezer.move_to(START)
    set_sources(hass, pump="on", ph="7.4")
    await setup_entry(hass, mock_entry)
    await run(hass, freezer, 5, ph=7.4, orp=700)
    await _call(hass, "report_mud_rain", happened=True)
    await run(hass, freezer, 5, ph=7.4, orp=700)
    # A mud rain of this size already asks for a look with the kit.
    task = next(t for t in _tasks(hass) if t["title"] == "Check the water with the kit")
    assert "Saharan dust raises the pH and the alkalinity." in task["description"]
    await _complete(hass, "Check the water with the kit")
    await run(hass, freezer, 30, ph=7.45, orp=700)
    assert "Check the water with the kit" not in _titles(hass)

    # The pH creeps up: asked again, with how much it went up.
    for ph in (7.5, 7.55, 7.6):
        await run(hass, freezer, 20, ph=ph, orp=700)
    task = next(t for t in _tasks(hass) if t["title"] == "Check the water with the kit")
    assert task["description"].startswith("The pH has gone up 0.15 since the mud rain")
    risk = _sensor(hass, "weather_risk").attributes["adjustments"]
    assert risk["ph_rise"] == 0.15
    assert risk["ph_watch_until"] is not None

    # Three days later the watch is over.
    await advance(hass, freezer, hours=73)
    assert _sensor(hass, "weather_risk").attributes["adjustments"]["ph_rise"] is None
