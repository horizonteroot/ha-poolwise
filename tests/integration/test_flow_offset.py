"""A probe that reads more with the pump running than at rest: everything
PoolWise does uses the corrected value."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant, State
import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_mock_service,
)

from custom_components.poolwise.const import (
    CONF_NOTIFY_SERVICE,
    CONF_ORP_FLOW_OFFSET_MODE,
    CONF_PH_FLOW_OFFSET_MANUAL,
    CONF_PH_FLOW_OFFSET_MODE,
    CONF_POOL_VOLUME,
    DOMAIN,
    PRODUCT_ACID,
)

from .conftest import (
    ACID_COUNTER,
    ORP,
    PH,
    PUMP,
    FakeDoser,
    checked,
    run,
    set_mode,
    set_sources,
    setup_entry,
)

START = datetime(2026, 12, 27, 9, 0, tzinfo=UTC)
SHOWN_PH = "sensor.poolwise_ph"
SHOWN_ORP = "sensor.poolwise_orp"
ACID = "sensor.poolwise_acid_status"
CHLORINE = "sensor.poolwise_chlorine_status"
OFFSET = "sensor.poolwise_ph_flow_offset"

MANUAL = {CONF_PH_FLOW_OFFSET_MODE: "manual", CONF_PH_FLOW_OFFSET_MANUAL: 0.5}
OFF = {CONF_PH_FLOW_OFFSET_MODE: "off", CONF_ORP_FLOW_OFFSET_MODE: "off"}


@pytest.fixture
def extra_options() -> dict[str, Any]:
    return MANUAL


@pytest.fixture
def entry_options(
    entry_options: dict[str, Any], extra_options: dict[str, Any]
) -> dict[str, Any]:
    return {
        **entry_options,
        CONF_NOTIFY_SERVICE: "notify.phone",
        CONF_POOL_VOLUME: 43.7,
        **extra_options,
    }


def _sensor(hass: HomeAssistant, key: str) -> State:
    return hass.states.get(f"sensor.poolwise_{key}")


def _text(hass: HomeAssistant) -> str:
    return _sensor(hass, "explanation").attributes["text"]


async def _running(
    hass: HomeAssistant,
    entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    ph: float,
    orp: float = 700,
    minutes: int = 30,
) -> None:
    freezer.move_to(START)
    async_mock_service(hass, "notify", "phone")
    set_sources(hass, pump="on", ph=str(ph), orp=str(orp))
    await setup_entry(hass, entry)
    await set_mode(hass, "acid", "auto")
    await set_mode(hass, "chlorine", "auto")
    await run(hass, freezer, minutes, ph=ph, orp=orp)


async def test_the_acid_is_worked_out_from_the_corrected_ph(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
) -> None:
    """The probe reads 7.38 with flow and 0.5 too much: the pH is 6.88."""
    await _running(hass, mock_entry, freezer, 7.38)

    shown = hass.states.get(SHOWN_PH)
    assert float(shown.state) == pytest.approx(6.88)
    attributes = shown.attributes
    assert attributes["raw"] == 7.38
    assert attributes["flow_offset"] == 0.5
    assert attributes["offset_mode"] == "manual"
    assert attributes["phase"] == "running_settled"
    assert attributes["estimated"] is False
    assert attributes["valid_now"] is True
    coordinator = mock_entry.runtime_data
    assert coordinator.dosing.values[PRODUCT_ACID] == pytest.approx(6.88)
    # No acid for a pH under its setpoint; a pH increaser instead.
    assert doser.doses() == []
    assert coordinator.suggested_acid()["ph_from"] == pytest.approx(6.88)
    assert not coordinator.suggested_acid()["value"]
    checked(mock_entry, "ph")
    await run(hass, freezer, 2, ph=7.38, orp=700)
    suggestion = _sensor(hass, "manual_suggestion")
    assert suggestion.state == "ph_up"
    assert "6.88" in suggestion.attributes["suggestions"][0]["text"]
    assert float(hass.states.get(OFFSET).state) == 0.5


async def test_a_high_reading_that_is_only_the_offset_asks_for_no_acid(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
) -> None:
    await _running(hass, mock_entry, freezer, 7.9, minutes=40)
    assert float(hass.states.get(SHOWN_PH).state) == pytest.approx(7.4)
    assert hass.states.get(ACID).state == "in_range"
    assert doser.doses() == []
    assert hass.states.get("binary_sensor.poolwise_urgency").state == "off"
    assert mock_entry.runtime_data.corrections == {}


@pytest.mark.parametrize("extra_options", [OFF])
async def test_off_is_the_reading_as_it_is(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
) -> None:
    """With the correction off the same reading asks for acid, as before."""
    await _running(hass, mock_entry, freezer, 7.9, minutes=40)
    shown = hass.states.get(SHOWN_PH)
    assert float(shown.state) == 7.9
    assert shown.attributes["offset_mode"] == "off"
    assert shown.attributes["flow_offset"] == 0.0
    assert shown.attributes["raw"] == 7.9
    assert shown.attributes["phase"] is None
    assert shown.attributes["estimated"] is False
    assert [product for product, _ in doser.doses()] == ["acid_dose"]
    assert hass.states.get(OFFSET).state == "unknown"

    # At rest nothing replaces the last reading taken with flow.
    hass.states.async_set(PUMP, "off")
    await run(hass, freezer, 90, ph=7.3, orp=700)
    shown = hass.states.get(SHOWN_PH)
    assert float(shown.state) == pytest.approx(7.9, abs=0.3)
    assert float(shown.state) != 7.3


async def test_the_chlorine_is_blocked_by_the_corrected_ph(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
) -> None:
    """8.0 on the probe is 7.5 in the water: under the 7.8 that stops it."""
    await _running(hass, mock_entry, freezer, 8.0, orp=600, minutes=20)
    assert hass.states.get(CHLORINE).state not in ("ph_too_high", "ph_first")
    assert "chlorine_dose" in [product for product, _ in doser.doses()]


@pytest.mark.parametrize("extra_options", [OFF])
async def test_the_chlorine_was_blocked_by_the_raw_ph(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
) -> None:
    await _running(hass, mock_entry, freezer, 8.0, orp=600, minutes=20)
    assert hass.states.get(CHLORINE).state == "ph_too_high"
    assert "chlorine_dose" not in [product for product, _ in doser.doses()]


async def test_the_test_kit_is_compared_with_the_corrected_ph(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    await _running(hass, mock_entry, freezer, 7.38)
    coordinator = mock_entry.runtime_data
    notifications = hass.services.async_services_for_domain("notify")
    assert notifications

    # 6.9 on the kit, 6.88 corrected: the probe is right.
    await hass.services.async_call(
        DOMAIN, "reference_reading", {"ph": 6.9}, blocking=True
    )
    reference = coordinator.probes.references["ph"]
    assert reference["reading"] == pytest.approx(6.88)
    check = coordinator.probes.lifecycle["ph"].checks[-1]
    assert check["agreed"] is True
    assert check["deviation"] == pytest.approx(-0.02)
    assert _sensor(hass, "ph_deviation").state != "unknown"
    assert coordinator.probes.unreliable("ph") is None
    assert coordinator.flow_offset.models["ph"].kit_misses == 0


@pytest.mark.parametrize("extra_options", [OFF])
async def test_the_same_test_fails_the_raw_reading(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    await _running(hass, mock_entry, freezer, 7.38)
    coordinator = mock_entry.runtime_data
    await hass.services.async_call(
        DOMAIN, "reference_reading", {"ph": 6.9}, blocking=True
    )
    assert coordinator.probes.references["ph"]["reading"] == pytest.approx(7.38)
    assert coordinator.probes.lifecycle["ph"].checks[-1]["agreed"] is False


async def test_two_tests_that_disagree_ask_to_review_the_offset(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    freezer.move_to(START)
    notifications = async_mock_service(hass, "notify", "phone")
    set_sources(hass, pump="on", ph="7.38", orp="700")
    await setup_entry(hass, mock_entry)
    await run(hass, freezer, 30, ph=7.38, orp=700)
    coordinator = mock_entry.runtime_data
    model = coordinator.flow_offset.models["ph"]

    def _asked() -> list[str]:
        return [
            call.data["message"]
            for call in notifications
            if "Two water tests in a row" in call.data["message"]
        ]

    await hass.services.async_call(
        DOMAIN, "reference_reading", {"ph": 7.4}, blocking=True
    )
    await hass.async_block_till_done()
    assert model.kit_misses == 1
    assert _asked() == []
    # Test strips are not enough to change it: the offset stays.
    assert model.offset == 0.5

    await run(hass, freezer, 5, ph=7.38, orp=700)
    await hass.services.async_call(
        DOMAIN, "reference_reading", {"ph": 7.4}, blocking=True
    )
    await hass.async_block_till_done()
    assert model.kit_misses == 2
    assert len(_asked()) == 1
    assert "test 7.4, corrected 6.88 pH" in _asked()[0]
    assert "+0.5 pH" in _asked()[0]
    assert model.offset == 0.5


async def test_transitions_hold_the_value_and_rest_is_the_reference(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
) -> None:
    await _running(hass, mock_entry, freezer, 7.38)
    coordinator = mock_entry.runtime_data
    assert float(hass.states.get(SHOWN_PH).state) == pytest.approx(6.88)

    # The pump stops and the probe drops to 5.8: what is shown is held.
    hass.states.async_set(PUMP, "off")
    await run(hass, freezer, 1, ph=5.8, orp=716)
    shown = hass.states.get(SHOWN_PH)
    assert float(shown.state) == pytest.approx(6.88)
    assert shown.attributes["raw"] == 5.8
    assert shown.attributes["phase"] == "resting_settling"
    assert shown.attributes["estimated"] is True
    assert shown.attributes["estimated_reason"] == "pump_stopped"
    assert shown.attributes["valid_now"] is False
    for minute in range(2, 58):
        await run(hass, freezer, 1, ph=min(6.85, 6.4 + minute / 60), orp=700)
    assert float(hass.states.get(SHOWN_PH).state) == pytest.approx(6.88)

    # An hour at rest and steady: the reading of the probe is the pH.
    await run(hass, freezer, 15, ph=6.85, orp=700)
    shown = hass.states.get(SHOWN_PH)
    assert float(shown.state) == 6.85
    assert shown.attributes["phase"] == "resting_settled"
    assert shown.attributes["estimated"] is False
    # Shown and suggested from, never dosed from.
    assert shown.attributes["valid_now"] is False
    assert coordinator.dosing.values[PRODUCT_ACID] is None
    assert coordinator.dosing.last_valid[PRODUCT_ACID][0] == pytest.approx(6.88)
    known = coordinator.care.ph_known()
    assert known["value"] == 6.85
    assert known["at_rest"] is True
    assert coordinator.suggested_acid()["ph_at_rest"] is True
    checked(mock_entry, "ph")
    await run(hass, freezer, 2, ph=6.85, orp=700)
    suggestion = _sensor(hass, "manual_suggestion")
    assert suggestion.state == "ph_up"
    assert (
        "probe at rest, pump stopped"
        in (suggestion.attributes["suggestions"][0]["text"])
    )

    # The pump starts and the probe jumps to 7.6: held again.
    hass.states.async_set(PUMP, "on")
    await run(hass, freezer, 1, ph=7.6, orp=692)
    shown = hass.states.get(SHOWN_PH)
    assert float(shown.state) == 6.85
    assert shown.attributes["raw"] == 7.6
    assert shown.attributes["phase"] == "running_settling"
    assert shown.attributes["estimated"] is True
    assert shown.attributes["estimated_reason"] == "pump_started"
    await run(hass, freezer, 30, ph=7.36, orp=700)
    shown = hass.states.get(SHOWN_PH)
    assert float(shown.state) == pytest.approx(6.86)
    assert shown.attributes["phase"] == "running_settled"
    assert shown.attributes["estimated"] is False
    assert doser.doses() == []


@pytest.mark.parametrize("extra_options", [{}])
async def test_the_offset_is_learned_from_the_stops(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
) -> None:
    """Automatic, the default: three stops teach it."""
    freezer.move_to(START)
    async_mock_service(hass, "notify", "phone")
    set_sources(hass, pump="on", ph="7.35", orp="641")
    await setup_entry(hass, mock_entry)
    shown = hass.states.get(SHOWN_PH)
    assert shown.attributes["offset_mode"] == "auto"
    for cycle in range(3):
        hass.states.async_set(PUMP, "on")
        await run(hass, freezer, 40, ph=7.35, orp=641)
        if cycle == 0:
            # Nothing learned yet: the reading as it is.
            attributes = hass.states.get(SHOWN_PH).attributes
            assert attributes["offset_samples"] == 0
            assert attributes["flow_offset"] == 0.0
        hass.states.async_set(PUMP, "off")
        await run(hass, freezer, 2, ph=5.9, orp=657)
        await run(hass, freezer, 75, ph=6.83, orp=643)
    # Three stops, and the two starts that came after a short pause.
    attributes = hass.states.get(SHOWN_PH).attributes
    assert attributes["offset_samples"] == 5
    assert attributes["flow_offset"] == pytest.approx(0.52)
    assert attributes["offset_spread"] == 0.0
    assert attributes["offset_source"] == "learned"
    assert attributes["offset_learned_at"] is not None
    orp = hass.states.get(SHOWN_ORP).attributes
    assert orp["offset_samples"] == 5
    assert orp["flow_offset"] == pytest.approx(-2.0)
    state = hass.states.get(OFFSET)
    assert float(state.state) == pytest.approx(0.52)
    assert state.attributes["samples"] == 5
    assert state.attributes["history"][-1]["kind"] == "stop"

    # From now on the reading with flow is corrected.
    hass.states.async_set(PUMP, "on")
    await run(hass, freezer, 40, ph=7.35, orp=641)
    assert float(hass.states.get(SHOWN_PH).state) == pytest.approx(6.83)
    assert float(hass.states.get(SHOWN_ORP).state) == pytest.approx(643)

    # And it is kept across a restart.
    await hass.config_entries.async_reload(mock_entry.entry_id)
    await hass.async_block_till_done()
    assert hass.states.get(SHOWN_PH).attributes["flow_offset"] == pytest.approx(0.52)


@pytest.mark.parametrize("extra_options", [{}])
async def test_an_offset_out_of_its_limits_stops_the_doses(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
) -> None:
    freezer.move_to(START)
    notifications = async_mock_service(hass, "notify", "phone")
    set_sources(hass, pump="on", ph="8.4", orp="700")
    await setup_entry(hass, mock_entry)
    coordinator = mock_entry.runtime_data
    model = coordinator.flow_offset.models["ph"]
    for hour, offset in enumerate((1.3, 1.25, 1.35)):
        model._add("stop", 7.0 + offset, 7.0, START - timedelta(hours=hour + 1))
    await set_mode(hass, "acid", "auto")
    await run(hass, freezer, 30, ph=8.4, orp=700)

    shown = hass.states.get(SHOWN_PH)
    assert shown.attributes["offset_problem"] == "too_large"
    assert shown.attributes["flow_offset"] == 0.0
    assert float(shown.state) == 8.4
    assert hass.states.get(ACID).state == "low_confidence"
    assert doser.doses() == []
    assert "could not be learned reliably" in _text(hass)
    messages = [call.data["message"] for call in notifications]
    assert any("+1.3 pH more with the pump running" in text for text in messages)
    assert sum("largest offset allowed" in text for text in messages) == 1

    # Samples that do not agree with each other: the same.
    model.samples.clear()
    for hour, offset in enumerate((0.1, 0.5, 0.9, 0.2, 0.8)):
        model._add("stop", 7.0 + offset, 7.0, START - timedelta(hours=hour + 1))
    await run(hass, freezer, 2, ph=8.4, orp=700)
    assert hass.states.get(SHOWN_PH).attributes["offset_problem"] == "too_scattered"
    assert hass.states.get(ACID).state == "low_confidence"
    assert doser.doses() == []
    messages = [call.data["message"] for call in notifications]
    assert any("changes too much from one stop to the next" in m for m in messages)

    # Set by hand, the doses come back.
    response = await hass.services.async_call(
        DOMAIN,
        "set_flow_offset",
        {"probe": "ph", "mode": "manual", "value": 0.5},
        blocking=True,
        return_response=True,
    )
    assert (response["mode"], response["offset"]) == ("manual", 0.5)
    assert response["problem"] is None
    await hass.async_block_till_done()
    assert mock_entry.options[CONF_PH_FLOW_OFFSET_MODE] == "manual"
    assert mock_entry.options[CONF_PH_FLOW_OFFSET_MANUAL] == 0.5
    await set_mode(hass, "acid", "auto")
    await run(hass, freezer, 40, ph=8.4, orp=700)
    assert float(hass.states.get(SHOWN_PH).state) == pytest.approx(7.9)
    assert [product for product, _ in doser.doses()] == ["acid_dose"]


def _history(start: datetime) -> dict[str, list[State]]:
    """Two days of the recorder: a run and a night at rest, twice, with a
    dose of acid before the second stop."""

    def at(hours: float) -> datetime:
        return start + timedelta(hours=hours)

    def states(entity_id: str, rows: list[tuple[float, str]]) -> list[State]:
        return [
            State(entity_id, value, last_changed=at(hours), last_updated=at(hours))
            for hours, value in rows
        ]

    ph: list[tuple[float, str]] = [(0, "6.81")]
    orp: list[tuple[float, str]] = [(0, "643")]
    pump: list[tuple[float, str]] = [(0, "off")]
    for day in (0, 24, 48):
        pump += [(day + 10, "on"), (day + 13, "off")]
        ph += [(day + 10, "7.6"), (day + 10.2, "7.4"), (day + 10.5, "7.34")]
        ph += [(day + 13, "5.9"), (day + 13.2, "6.7"), (day + 13.6, "6.81")]
        orp += [(day + 10, "633"), (day + 10.1, "641")]
        orp += [(day + 13, "657"), (day + 13.1, "643")]
    return {
        PH: states(PH, ph),
        ORP: states(ORP, orp),
        PUMP: states(PUMP, pump),
        ACID_COUNTER: states(ACID_COUNTER, [(0, "1000"), (36.8, "1150")]),
    }


@pytest.mark.parametrize("extra_options", [{}])
async def test_the_offset_is_seeded_from_the_history(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from homeassistant.components import recorder
    from homeassistant.components.recorder import history

    freezer.move_to(START)
    recorded = _history(START - timedelta(hours=72))
    asked: list[tuple[str, datetime, datetime]] = []

    def _changes(_hass, start, end, entity_id, **kwargs):
        asked.append((entity_id, start, end))
        rows = recorded.get(entity_id, [])
        before = [row for row in rows if row.last_updated < start]
        found = before[-1:] if kwargs["include_start_time_state"] else []
        found += [row for row in rows if start <= row.last_updated < end]
        return {entity_id: found}

    class _Recorder:
        async_add_executor_job = staticmethod(hass.async_add_executor_job)

    monkeypatch.setattr(history, "state_changes_during_period", _changes)
    monkeypatch.setattr(recorder, "get_instance", lambda _hass: _Recorder())
    hass.config.components.add("recorder")
    async_mock_service(hass, "notify", "phone")
    set_sources(hass, pump="off", ph="6.81", orp="643")
    await setup_entry(hass, mock_entry)
    await hass.async_block_till_done(wait_background_tasks=True)

    coordinator = mock_entry.runtime_data
    model = coordinator.flow_offset.models["ph"]
    # Three stops; the one after the acid is not a sample.
    assert [sample["kind"] for sample in model.samples] == ["stop", "stop"]
    assert all(sample["history"] for sample in model.samples)
    assert model.seeded_at is not None
    status = model.status()
    assert status["source"] == "seed"
    assert status["offset"] == pytest.approx(0.53, abs=0.02)
    # The 14 days of the option, not more.
    # read a day at a time.
    assert {end - start for _, start, end in asked} == {timedelta(days=1)}
    assert START - min(start for _, start, _ in asked) == timedelta(days=14)
    assert max(end for _, _, end in asked) == START
    orp = coordinator.flow_offset.models["orp"]
    assert orp.status()["offset"] == pytest.approx(-2.0, abs=1.0)

    # Used at once.
    hass.states.async_set(PUMP, "on")
    await run(hass, freezer, 40, ph=7.34, orp=641)
    assert float(hass.states.get(SHOWN_PH).state) == pytest.approx(6.81, abs=0.02)

    # Asked again: the samples are dropped and learned from the history.
    model._add("stop", 9.0, 7.0, START)
    response = await hass.services.async_call(
        DOMAIN,
        "set_flow_offset",
        {"probe": "ph", "relearn": True},
        blocking=True,
        return_response=True,
    )
    assert response["samples"] == 2
    assert response["offset"] == pytest.approx(0.53, abs=0.02)
    assert response["source"] == "seed"

    # Only since the probe was fitted: the one before it is another probe.
    fitted = (START - timedelta(days=1)).date()
    coordinator.probes.health["ph"].installed_on = fitted
    asked.clear()
    response = await hass.services.async_call(
        DOMAIN,
        "set_flow_offset",
        {"probe": "ph", "relearn": True},
        blocking=True,
        return_response=True,
    )
    assert min(start for _, start, _ in asked).date() == fitted
    assert response["samples"] == 1


@pytest.mark.parametrize("extra_options", [{}])
async def test_without_a_recorder_it_starts_from_nothing(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    await _running(hass, mock_entry, freezer, 7.38)
    await hass.async_block_till_done(wait_background_tasks=True)
    shown = hass.states.get(SHOWN_PH)
    assert shown.attributes["offset_samples"] == 0
    assert shown.attributes["offset_source"] == "none"
    assert float(shown.state) == 7.38


def _first_days(start: datetime) -> dict[str, list[State]]:
    """The history of the real pool when 0.8.16 first read it.

    Hours from 23:00 UTC of 23 December. The probe fitted before ran a
    night; the new one went in during the morning, was calibrated at 11.86 h
    (10:51 UTC), stood in the standard of pH 10 until past noon, and then
    read the pool: a run from 14 h to 16.15 h with acid dosed at 14.17 h.
    """

    def at(hours: float) -> datetime:
        return start + timedelta(hours=hours)

    def states(entity_id: str, rows: list[tuple[float, str]]) -> list[State]:
        return [
            State(entity_id, value, last_changed=at(hours), last_updated=at(hours))
            for hours, value in rows
        ]

    def ramp(hours: float, first: float, last: float, minutes: int) -> list[Any]:
        """A reading that comes to rest: a row a minute, as a probe gives."""
        return [
            (
                hours + step / 60,
                str(round(last + (first - last) * 0.85**step, 3)),
            )
            for step in range(minutes)
        ] + [(hours + minutes / 60, str(last))]

    ph: list[tuple[float, str]] = [(0, "7.014")]
    # The probe before this one: a start and a stop in the night.
    ph += ramp(2.5, 7.6, 7.372, 40) + ramp(4.0, 5.9, 6.74, 40)
    # The run of the morning, still the old probe; the new one is fitted
    # and calibrated with the pump stopped, and left in the standard.
    ph += ramp(10.5, 7.6, 7.385, 40)
    ph += [(11.33, "unavailable"), (11.4, "7.962"), (13.7, "7.17")]
    # In the pool: the run of the afternoon and the evening at rest.
    ph += ramp(14.0, 8.02, 7.335, 90) + ramp(16.15, 5.8, 6.769, 50)
    pump = [(0, "off"), (2.5, "on"), (4.0, "off"), (10.5, "on"), (11.33, "off")]
    pump += [(14.0, "on"), (16.15, "off")]
    return {
        PH: states(PH, ph),
        ORP: states(ORP, [(0, "640")]),
        PUMP: states(PUMP, pump),
        ACID_COUNTER: states(ACID_COUNTER, [(0, "1000"), (14.17, "1150")]),
    }


@pytest.mark.parametrize("extra_options", [{}])
async def test_samples_that_are_not_of_the_water_are_learned_again(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The real case: the probe before this one and a calibration."""
    from homeassistant.components import recorder
    from homeassistant.components.recorder import history

    began = datetime(2026, 12, 23, 23, 0, tzinfo=UTC)
    calibrated = datetime(2026, 12, 24, 10, 51, 20, tzinfo=UTC)
    freezer.move_to(datetime(2026, 12, 25, 11, 53, tzinfo=UTC))
    recorded = _first_days(began)

    def _changes(_hass, start, end, entity_id, **kwargs):
        rows = recorded.get(entity_id, [])
        before = [row for row in rows if row.last_updated < start]
        found = before[-1:] if kwargs["include_start_time_state"] else []
        found += [row for row in rows if start <= row.last_updated < end]
        return {entity_id: found}

    class _Recorder:
        async_add_executor_job = staticmethod(hass.async_add_executor_job)

    monkeypatch.setattr(history, "state_changes_during_period", _changes)
    monkeypatch.setattr(recorder, "get_instance", lambda _hass: _Recorder())
    hass.config.components.add("recorder")
    async_mock_service(hass, "notify", "phone")
    set_sources(hass, pump="off", ph="6.82", orp="640")
    await setup_entry(hass, mock_entry)
    await hass.async_block_till_done(wait_background_tasks=True)

    # With nothing known of the probe, all of it looks like its water: the
    # four samples 0.8.16 learned, the one of the calibration among them.
    coordinator = mock_entry.runtime_data
    manager = coordinator.flow_offset
    model = manager.models["ph"]
    assert [sample["kind"] for sample in model.samples] == [
        "start",
        "stop",
        "stop",
        "stop",
    ]
    assert [sample["offset"] for sample in model.samples] == pytest.approx(
        [0.358, 0.632, -0.577, 0.566], abs=0.01
    )

    # As 0.8.16 left it, and the calibration it did not look at.
    for sample in model.samples:
        sample.pop("since")
    model.rules = 1
    coordinator.probes.health["ph"].calibrations.append(
        {"at": calibrated.isoformat(), "kind": "high", "source": "button"}
    )
    manager.async_seed_missing()
    await hass.async_block_till_done(wait_background_tasks=True)

    assert [sample["offset"] for sample in model.samples] == pytest.approx(
        [0.566], abs=0.01
    )
    assert model.samples[0]["kind"] == "stop"
    assert model.samples[0]["since"] >= calibrated.isoformat()
    assert model.seed == pytest.approx(0.566, abs=0.01)
    assert model.learned()[1:] == (0.0, 1)
    assert model.rules == 2
    assert model.log[-1]["event"] == "reseeded"
    assert model.log[-1]["reason"] == "rules"
    state = manager.state("ph")
    assert state["water_since"] == calibrated.isoformat()
    assert state["log"] == model.log

    # Once on the new rules nothing is read again at each start...
    seeded_at = model.seeded_at
    freezer.tick(timedelta(minutes=5))
    manager.async_seed_missing()
    await hass.async_block_till_done(wait_background_tasks=True)
    assert model.seeded_at == seeded_at

    # ...unless a sample kept is not of the water: a reading at rest that
    # no pool gives.
    model.samples.append(
        {**model.samples[0], "running": 7.4, "resting": 9.4, "offset": -2.0}
    )
    manager.async_seed_missing()
    await hass.async_block_till_done(wait_background_tasks=True)
    assert [sample["offset"] for sample in model.samples] == pytest.approx(
        [0.566], abs=0.01
    )
    assert model.seeded_at > seeded_at
    assert [entry["event"] for entry in model.log[-2:]] == ["pruned", "reseeded"]
    assert model.log[-1]["reason"] == "samples"

    # A calibration from now on: what was learned before it goes, and the
    # reading at rest of before is no longer the reference.
    coordinator.probes.log_calibration("ph", "mid", "button")
    assert model.samples == []
    assert model.water_since > calibrated
    assert manager.rest(PRODUCT_ACID) is None
