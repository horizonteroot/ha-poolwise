"""PoolWise as a switched-load participant of the coordination protocol."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import issue_registry as ir
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.poolwise.const import (
    CONF_COOPERATIVE,
    CONF_HOLD_MAX,
    CONFIG_ENTRY_MINOR_VERSION,
    CONFIG_ENTRY_VERSION,
    DOMAIN,
)

from .conftest import (
    MANAGE,
    PUMP,
    FakeDoser,
    advance,
    call_dose,
    run,
    set_mode,
    set_sources,
    setup_entry,
)
from .solarsplit import FakeSolarSplit

START = datetime(2026, 7, 1, 8, 0, tzinfo=UTC)
COORDINATION = "sensor.poolwise_coordination"


@pytest.fixture
def entry_options(entry_options: dict[str, Any]) -> dict[str, Any]:
    """The cooperative mode on."""
    return {**entry_options, CONF_COOPERATIVE: True}


def _entry(options: dict[str, Any]) -> MockConfigEntry:
    return MockConfigEntry(
        domain=DOMAIN,
        title="PoolWise",
        version=CONFIG_ENTRY_VERSION,
        minor_version=CONFIG_ENTRY_MINOR_VERSION,
        data={"name": "PoolWise"},
        options=options,
    )


def _state(hass: HomeAssistant, key: str) -> str:
    return hass.states.get(f"sensor.poolwise_{key}").state


def _text(hass: HomeAssistant) -> str:
    """The whole explanation (the state is cut at 255 characters)."""
    return hass.states.get("sensor.poolwise_explanation").attributes["text"]


def _manage_calls(calls: list[ServiceCall]) -> list[ServiceCall]:
    return [call for call in calls if MANAGE in str(call.data["entity_id"])]


async def _press(hass: HomeAssistant, button: str) -> None:
    await hass.services.async_call(
        "button", "press", {"entity_id": f"button.poolwise_{button}"}, blocking=True
    )
    await hass.async_block_till_done()


# --- the checklist of the protocol ----------------------------------------


async def test_without_solarsplit_it_is_independent(
    hass: HomeAssistant, mock_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    freezer.move_to(START)
    set_sources(hass)
    await setup_entry(hass, mock_entry)
    assert hass.states.get(COORDINATION).state == "independent"
    assert hass.states.get(COORDINATION).attributes["managed"] is False


async def test_hello_heartbeat_and_bye(
    hass: HomeAssistant, mock_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    freezer.move_to(START)
    set_sources(hass)
    peer = FakeSolarSplit(hass)
    await setup_entry(hass, mock_entry)

    hello = peer.of("hello")[0]
    assert hello["versions"] == [1]
    assert hello["profile"] == "switched"
    assert hello["regulator_entities"] == [PUMP]
    assert hello["cooperative"] is True
    assert {"load_need", "urgency", "run_request", "hold", "safety_stop"} <= set(
        hello["capabilities"]
    )
    envelope = peer.envelopes[0]
    assert envelope["sender"] == "poolwise"
    assert envelope["entry_id"] == mock_entry.entry_id
    assert envelope["protocol"] == 1

    state = hass.states.get(COORDINATION)
    assert state.state == "cooperative"
    assert state.attributes["managed"] is True

    # The need and the urgency follow the hello.
    need = peer.last("load_need")
    assert set(need) == {"guaranteed_h", "maximum_h", "deadline", "done_h", "policy"}
    urgency = peer.last("urgency")
    assert urgency["kind"] == "water_quality"
    assert urgency["level"] == "none"

    before = len(peer.of("heartbeat"))
    await advance(hass, freezer, minutes=3)
    assert len(peer.of("heartbeat")) >= before + 3
    assert hass.states.get(COORDINATION).state == "cooperative"

    assert await hass.config_entries.async_unload(mock_entry.entry_id)
    await hass.async_block_till_done()
    assert peer.messages[-1][0] == "bye"


async def test_a_silent_peer_degrades_and_comes_back(
    hass: HomeAssistant, mock_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    freezer.move_to(START)
    set_sources(hass)
    peer = FakeSolarSplit(hass)
    await setup_entry(hass, mock_entry)
    assert hass.states.get(COORDINATION).state == "cooperative"

    peer.silent = True
    await advance(hass, freezer, minutes=7)
    state = hass.states.get(COORDINATION)
    assert state.state == "degraded"
    assert state.attributes["managed"] is False

    # A heartbeat of a lost session is answered with a hello: it is restored.
    peer.silent = False
    peer.heartbeat()
    await hass.async_block_till_done()
    await advance(hass, freezer, minutes=1)
    assert hass.states.get(COORDINATION).state == "cooperative"


async def test_proposed_until_both_sides_are_cooperative(
    hass: HomeAssistant,
    entry_options: dict[str, Any],
    freezer: FrozenDateTimeFactory,
    switch_calls: list[ServiceCall],
) -> None:
    freezer.move_to(START)
    set_sources(hass, pump="off", manage="on")
    peer = FakeSolarSplit(hass)
    mock_entry = _entry({**entry_options, CONF_COOPERATIVE: False})
    await setup_entry(hass, mock_entry)

    assert hass.states.get(COORDINATION).state == "proposed"
    assert peer.of("hello")[0]["cooperative"] is False
    registry = ir.async_get(hass)
    assert registry.async_get_issue(
        DOMAIN, f"cooperative_available_{mock_entry.entry_id}"
    )
    # Nothing of the cooperative mode is sent.
    assert not peer.of("load_need")
    assert not peer.of("urgency")

    # And everything works as before: Boost goes through the Manage switch.
    await _press(hass, "boost")
    assert [(c.service, c.data["entity_id"]) for c in switch_calls] == [
        ("turn_off", MANAGE),
        ("turn_on", PUMP),
    ]
    assert not peer.of("run_request")


async def test_another_device_or_version_is_not_a_session(
    hass: HomeAssistant, mock_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    freezer.move_to(START)
    set_sources(hass)
    peer = FakeSolarSplit(hass, entities=("switch.water_heater",))
    await setup_entry(hass, mock_entry)
    assert hass.states.get(COORDINATION).state == "independent"
    assert not peer.of("load_need")


async def test_an_incompatible_version_raises_an_issue(
    hass: HomeAssistant, mock_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    freezer.move_to(START)
    set_sources(hass)
    peer = FakeSolarSplit(hass, versions=(7,))
    await setup_entry(hass, mock_entry)
    assert hass.states.get(COORDINATION).state != "cooperative"
    registry = ir.async_get(hass)
    assert registry.async_get_issue(
        DOMAIN, f"coordination_incompatible_{mock_entry.entry_id}"
    )
    assert not peer.of("load_need")


async def test_an_unmanaged_pump_keeps_the_old_way(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    switch_calls: list[ServiceCall],
) -> None:
    """Cooperative, but SolarSplit only watches the pump (shadow mode)."""
    freezer.move_to(START)
    set_sources(hass, pump="off", manage="on")
    peer = FakeSolarSplit(hass, managed=False, unmanaged_reason="shadow")
    await setup_entry(hass, mock_entry)
    state = hass.states.get(COORDINATION)
    assert state.state == "cooperative"
    assert state.attributes["managed"] is False
    assert state.attributes["unmanaged_reason"] == "shadow"

    await _press(hass, "boost")
    assert ("turn_on", PUMP) in [(c.service, c.data["entity_id"]) for c in switch_calls]
    assert not peer.of("run_request")


# --- Boost ----------------------------------------------------------------


async def test_boost_is_a_run_request_and_manage_is_not_touched(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    switch_calls: list[ServiceCall],
) -> None:
    freezer.move_to(START)
    set_sources(hass, pump="off", manage="on")
    peer = FakeSolarSplit(hass)
    await setup_entry(hass, mock_entry)

    await _press(hass, "boost")
    request = peer.last("run_request")
    assert request == {
        "id": "boost",
        "action": "start",
        "duration_s": 7200,
        "reason": "boost",
        "expires": None,
    }
    assert switch_calls == []
    assert hass.states.get(MANAGE).state == "on"
    assert hass.states.get("binary_sensor.poolwise_boost_active").state == "on"
    assert hass.states.get(PUMP).state == "on"
    active = hass.states.get(COORDINATION).attributes["runs"]
    assert [run_["id"] for run_ in active] == ["boost"]

    # Cancelling Boost cancels the request.
    await _press(hass, "cancel_boost")
    assert peer.last("run_request") == {"id": "boost", "action": "cancel"}
    assert hass.states.get("binary_sensor.poolwise_boost_active").state == "off"
    assert switch_calls == []
    assert hass.states.get(COORDINATION).attributes["runs"] == []


async def test_boost_ends_when_its_time_is_over(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    switch_calls: list[ServiceCall],
) -> None:
    freezer.move_to(START)
    set_sources(hass, pump="off", manage="on")
    FakeSolarSplit(hass)
    await setup_entry(hass, mock_entry)
    await _press(hass, "boost")
    await advance(hass, freezer, minutes=121)
    assert hass.states.get("binary_sensor.poolwise_boost_active").state == "off"
    assert _manage_calls(switch_calls) == []


async def test_a_rejected_boost_says_why(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    switch_calls: list[ServiceCall],
) -> None:
    freezer.move_to(START)
    set_sources(hass, pump="off", manage="on")
    peer = FakeSolarSplit(hass)
    peer.reject["run_request"] = "water_heater_priority"
    await setup_entry(hass, mock_entry)

    with pytest.raises(HomeAssistantError) as error:
        await _press(hass, "boost")
    assert error.value.translation_key == "run_rejected"
    assert hass.states.get("binary_sensor.poolwise_boost_active").state == "off"
    assert switch_calls == []
    await advance(hass, freezer, minutes=1)
    result = hass.states.get(COORDINATION).attributes["last_result"]
    assert result["status"] == "rejected"
    assert result["reason"] == "water_heater_priority"
    assert "hot water comes first" in _text(hass)
    hass.config.language = "es"
    await advance(hass, freezer, minutes=1)
    assert "el agua caliente va primero" in _text(hass)


async def test_a_boost_ended_by_solarsplit_ends_here_too(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    freezer.move_to(START)
    set_sources(hass, pump="off", manage="on")
    peer = FakeSolarSplit(hass)
    await setup_entry(hass, mock_entry)
    await _press(hass, "boost")
    peer.result("run_request", "boost", "ended", "water_heater_priority")
    await hass.async_block_till_done()
    await advance(hass, freezer, minutes=1)
    assert hass.states.get("binary_sensor.poolwise_boost_active").state == "off"
    result = hass.states.get(COORDINATION).attributes["last_result"]
    assert result["reason"] == "water_heater_priority"


# --- doses and holds ------------------------------------------------------


async def test_an_automatic_dose_holds_the_pump(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
) -> None:
    """The hold covers the dose, the mixing and a reading: past the plan."""
    freezer.move_to(START)
    set_sources(hass, pump="on", ph="7.8", orp="700")
    peer = FakeSolarSplit(hass)
    await setup_entry(hass, mock_entry)
    # The plan ends in 20 minutes: the dose and its mixing cross that end.
    peer.send(
        "load_plan",
        {
            "slots": [
                {
                    "start": START.isoformat(),
                    "end": (START + timedelta(minutes=20)).isoformat(),
                }
            ],
            "running_until": (START + timedelta(minutes=20)).isoformat(),
        },
    )
    await set_mode(hass, "acid", "auto")
    await run(hass, freezer, 16, ph=7.7, orp=700)

    assert doser.calls == [("acid_dose", {"my_volume": 150.0, "my_duration": 3})]
    hold = peer.last("hold")
    assert hold["id"] == "dose_acid"
    assert hold["action"] == "start"
    assert hold["reason"] == "dose_acid"
    until = datetime.fromisoformat(hold["until"])
    asked = until - timedelta(minutes=3 + 45 + 5)
    assert START + timedelta(minutes=14) <= asked <= START + timedelta(minutes=16)
    assert until > START + timedelta(minutes=20)
    # The hold was asked for before the dose started.
    assert hass.states.get(COORDINATION).attributes["holds"][0]["status"] == "accepted"

    await run(hass, freezer, 3, ph=7.7, orp=700)
    await doser.finish("acid", 150)
    assert _state(hass, "acid_status") == "mixing"
    assert peer.last("hold")["action"] == "start"  # still held while mixing
    await run(hass, freezer, 52, ph=7.45, orp=700)
    assert peer.last("hold") == {"id": "dose_acid", "action": "release"}
    assert hass.states.get(COORDINATION).attributes["holds"] == []


async def test_no_dose_that_cannot_end_before_a_stop_notice(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
) -> None:
    freezer.move_to(START)
    set_sources(hass, pump="on", ph="7.8", orp="700")
    peer = FakeSolarSplit(hass)
    peer.reject["hold"] = "water_heater_priority"
    await setup_entry(hass, mock_entry)
    await set_mode(hass, "acid", "auto")
    await run(hass, freezer, 13, ph=7.7, orp=700)
    # The pump stops in 3 minutes; the dose would take 3 from minute 15 on.
    peer.send(
        "stop_notice",
        {"at": (START + timedelta(minutes=17)).isoformat(), "reason": "plan_end"},
    )
    await run(hass, freezer, 3, ph=7.7, orp=700)

    assert doser.calls == []
    assert _state(hass, "acid_status") == "stop_soon"
    assert peer.last("hold")["action"] == "start"  # it asked for a hold first
    dose = hass.states.get("sensor.poolwise_acid_dose")
    assert dose.attributes["refusal"]["reason"] == "stop_notice"
    assert "the pump stops before the acid dose would end" in _text(hass)


async def test_a_rejected_hold_means_no_dose_and_a_reason(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
) -> None:
    freezer.move_to(START)
    set_sources(hass, pump="on", ph="7.8", orp="700")
    peer = FakeSolarSplit(hass)
    peer.reject["hold"] = "water_heater_priority"
    await setup_entry(hass, mock_entry)
    await set_mode(hass, "acid", "auto")
    await run(hass, freezer, 18, ph=7.7, orp=700)

    assert doser.calls == []
    assert _state(hass, "acid_status") == "hold_rejected"
    assert "hot water comes first" in _text(hass)
    # It is not asked for at every step.
    asked = len(peer.of("hold"))
    await run(hass, freezer, 5, ph=7.7, orp=700)
    assert len(peer.of("hold")) == asked

    # Later it is asked for again, and the dose starts once it is granted.
    peer.reject.clear()
    for _ in range(12):
        if doser.calls:
            break
        await run(hass, freezer, 1, ph=7.7, orp=700)
    assert doser.calls == [("acid_dose", {"my_volume": 150.0, "my_duration": 3})]


async def test_a_broken_hold_stops_the_dose(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
) -> None:
    freezer.move_to(START)
    set_sources(hass, pump="on", ph="7.8", orp="700")
    peer = FakeSolarSplit(hass)
    await setup_entry(hass, mock_entry)
    await set_mode(hass, "acid", "auto")
    await run(hass, freezer, 16, ph=7.7, orp=700)
    assert doser.names() == ["acid_dose"]

    peer.result("hold", "dose_acid", "ended", "safety_stop")
    await hass.async_block_till_done()
    await run(hass, freezer, 1, ph=7.7, orp=700)
    assert "acid_stop" in doser.names()
    dose = hass.states.get("sensor.poolwise_acid_dose")
    assert dose.attributes["refusal"]["reason"] == "safety_stop"


async def test_a_dose_longer_than_the_longest_hold_is_not_started(
    hass: HomeAssistant,
    entry_options: dict[str, Any],
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
) -> None:
    freezer.move_to(START)
    set_sources(hass, pump="on", ph="7.8", orp="700")
    peer = FakeSolarSplit(hass)
    mock_entry = _entry({**entry_options, CONF_HOLD_MAX: 2.0})
    await setup_entry(hass, mock_entry)
    await set_mode(hass, "acid", "auto")
    await run(hass, freezer, 18, ph=7.7, orp=700)
    assert doser.calls == []
    assert not peer.of("hold")
    assert _state(hass, "acid_status") == "hold_rejected"


async def test_the_hold_is_capped(
    hass: HomeAssistant,
    entry_options: dict[str, Any],
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
) -> None:
    freezer.move_to(START)
    set_sources(hass, pump="on", ph="7.8", orp="700")
    peer = FakeSolarSplit(hass)
    mock_entry = _entry({**entry_options, CONF_HOLD_MAX: 30.0})
    await setup_entry(hass, mock_entry)
    await set_mode(hass, "acid", "auto")
    await run(hass, freezer, 16, ph=7.7, orp=700)
    assert doser.names() == ["acid_dose"]
    hold = peer.last("hold")
    until = datetime.fromisoformat(hold["until"])
    assert until <= START + timedelta(minutes=16 + 30)


async def test_a_manual_dose_with_the_pump_stopped_asks_for_a_run(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
    switch_calls: list[ServiceCall],
) -> None:
    freezer.move_to(START)
    set_sources(hass, pump="off", manage="on", ph="7.9")
    peer = FakeSolarSplit(hass)
    await setup_entry(hass, mock_entry)

    task = await call_dose(hass, product="acid", volume=200, duration_min=5)
    request = peer.last("run_request")
    assert request["id"] == "boost"
    assert request["action"] == "start"
    assert request["reason"] == "dose"
    assert switch_calls == []
    assert hass.states.get(PUMP).state == "on"

    await run(hass, freezer, 3, ph=7.9, orp=700)
    assert doser.calls == [("acid_dose", {"my_volume": 200.0, "my_duration": 5})]
    hold = peer.last("hold")
    assert hold["id"] == "dose_acid"
    assert hold["action"] == "start"
    await run(hass, freezer, 5, ph=7.9, orp=700)
    await doser.finish("acid", 200)
    await run(hass, freezer, 1, ph=7.9, orp=700)
    await task
    assert _manage_calls(switch_calls) == []


async def test_a_manual_dose_is_refused_with_the_reason_of_the_hold(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
) -> None:
    freezer.move_to(START)
    set_sources(hass, pump="on", ph="7.9")
    peer = FakeSolarSplit(hass)
    peer.reject["hold"] = "water_heater_priority"
    await setup_entry(hass, mock_entry)
    await run(hass, freezer, 20, ph=7.9, orp=700)

    with pytest.raises(HomeAssistantError) as error:
        task = await call_dose(hass, product="acid", volume=200, duration_min=5)
        await task
    assert error.value.translation_key == "dose_hold_rejected"
    assert "hot water" in error.value.translation_placeholders["reason"]
    assert doser.calls == []


# --- the energy policy ----------------------------------------------------


async def _policy(hass: HomeAssistant, option: str) -> None:
    await hass.services.async_call(
        "select",
        "select_option",
        {"entity_id": "select.poolwise_energy_policy", "option": option},
        blocking=True,
    )
    await hass.async_block_till_done()


async def test_automatic_policy_in_summer_and_winter(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
) -> None:
    freezer.move_to(START)
    set_sources(hass, pump="on", water="26.0", ph="7.4", orp="700")
    peer = FakeSolarSplit(hass)
    await setup_entry(hass, mock_entry)
    assert hass.states.get("select.poolwise_energy_policy").state == "automatic"
    await set_mode(hass, "acid", "auto")
    await set_mode(hass, "chlorine", "auto")
    await run(hass, freezer, 20, ph=7.4, orp=700)
    assert peer.last("load_need")["policy"] == "cheapest"

    # Summer and very bad water (pH over 7.8, ORP under the range).
    await run(hass, freezer, 20, ph=7.95, orp=560)
    assert hass.states.get(COORDINATION).attributes["water_very_bad"] is True
    assert peer.last("load_need")["policy"] == "grid_allowed"
    assert peer.last("urgency")["level"] == "critical"

    # The same water in winter: only the cheapest hours.
    hass.states.async_set("sensor.pool_temp", "11.0", {"unit_of_measurement": "°C"})
    await run(hass, freezer, 20, ph=7.95, orp=560)
    assert peer.last("load_need")["policy"] == "cheapest"

    # Quality first: the grid whenever the water needs it.
    await _policy(hass, "quality_first")
    await run(hass, freezer, 2, ph=7.95, orp=560)
    assert peer.last("load_need")["policy"] == "grid_allowed"

    # Saving: never, and the urgency is not critical.
    await _policy(hass, "saving")
    await run(hass, freezer, 2, ph=7.95, orp=560)
    assert peer.last("load_need")["policy"] == "cheapest"
    assert peer.last("urgency")["level"] in ("none", "soon")


# --- the options ----------------------------------------------------------


@pytest.mark.parametrize(
    ("section", "change"),
    [
        ("coordination", {CONF_COOPERATIVE: False, CONF_HOLD_MAX: 45.0}),
        ("care", {"frost_temperature": 2.0, "min_turnovers": 1.5}),
        ("filter", {"filter_hours": 60.0, "filter_clog_drop": 10.0}),
        ("manual_products", {"granular_type": "calcium_hypochlorite"}),
    ],
)
async def test_the_new_sections_of_the_options(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    section: str,
    change: dict[str, Any],
) -> None:
    set_sources(hass)
    await setup_entry(hass, mock_entry)
    result = await hass.config_entries.options.async_init(mock_entry.entry_id)
    assert section in result["menu_options"]
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"next_step_id": section}
    )
    assert result["step_id"] == section
    shown = {key.schema for key in result["data_schema"].schema}
    assert set(change) <= shown
    user_input = {
        key.schema: key.description["suggested_value"]
        for key in result["data_schema"].schema
        if key.description and key.description.get("suggested_value") is not None
    }
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {**user_input, **change}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    for key, value in change.items():
        assert mock_entry.options[key] == value
    assert mock_entry.options["pump_switch"] == PUMP  # other sections are kept
