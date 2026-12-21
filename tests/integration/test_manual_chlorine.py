"""A dosing pump out of service, and chlorine by hand whenever it is needed."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant, ServiceCall
import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_mock_service,
)

from custom_components.poolwise.const import (
    CONF_CHLORINE_CONCENTRATION,
    CONF_CHLORINE_DENSITY,
    CONF_NOTIFY_SERVICE,
    CONF_POOL_VOLUME,
    CONF_TABLET_TYPE,
    DOMAIN,
)

from .conftest import FakeDoser, checked, run, set_mode, set_sources, setup_entry

START = datetime(2026, 12, 20, 9, 0, tzinfo=UTC)


@pytest.fixture
def entry_options(entry_options: dict[str, Any]) -> dict[str, Any]:
    """The pool of the example: 43.7 m3, liquid chlorine at 13 %."""
    return {
        **entry_options,
        CONF_NOTIFY_SERVICE: "notify.phone",
        CONF_POOL_VOLUME: 43.7,
        CONF_CHLORINE_CONCENTRATION: 13.0,
        CONF_CHLORINE_DENSITY: 1.20,
        CONF_TABLET_TYPE: "trichlor",
    }


def _sensor(hass: HomeAssistant, key: str):
    return hass.states.get(f"sensor.poolwise_{key}")


async def _call(hass: HomeAssistant, service: str, **data: Any) -> None:
    await hass.services.async_call(DOMAIN, service, data, blocking=True)
    await hass.async_block_till_done()


async def _switch(hass: HomeAssistant, key: str, on: bool) -> None:
    await hass.services.async_call(
        "switch",
        "turn_on" if on else "turn_off",
        {"entity_id": f"switch.poolwise_{key}"},
        blocking=True,
    )
    await hass.async_block_till_done()


def _by_hand(notifications: list[ServiceCall]) -> list[ServiceCall]:
    return [
        call
        for call in notifications
        if "by hand" in call.data["title"] or "still waiting" in call.data["title"]
    ]


def _kinds(hass: HomeAssistant) -> dict[str, dict[str, Any]]:
    suggestions = _sensor(hass, "manual_suggestion").attributes["suggestions"]
    return {s["kind"]: s for s in suggestions}


def _block(mock_entry: MockConfigEntry, product: str, reason: str) -> None:
    mock_entry.runtime_data.dosing.controller.states[product].blocked = reason


# --- the pool of the example ------------------------------------------------


async def test_low_orp_and_high_ph_with_chlorine_in_shadow(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    """ORP 289 and pH 8.31, chlorine in shadow and the acid blocked."""
    notifications = async_mock_service(hass, "notify", "phone")
    freezer.move_to(START)
    set_sources(hass, pump="on", water="14.0", ph="8.31", orp="289")
    await setup_entry(hass, mock_entry)
    checked(mock_entry)
    await set_mode(hass, "acid", "auto")
    _block(mock_entry, "acid", "no_effect")
    await run(hass, freezer, 30, ph=8.31, orp=289)

    suggestion = _sensor(hass, "manual_suggestion")
    assert suggestion.state == "acid_then_chlorine"
    kinds = _kinds(hass)
    assert list(kinds) == ["acid", "liquid", "granular", "tablets"]

    # The acid first, with the dose its own sensor already works out.
    acid = kinds["acid"]
    assert acid["product"] == "acid"
    assert acid["reason"] == "blocked"
    assert acid["amount"] == float(_sensor(hass, "acid_suggested_dose").state)
    assert acid["amount"] > 0
    assert acid["unit"] == "mL"

    # 2 ppm in 43.7 m3 are 87.4 g of chlorine: 560 mL at 13 % and 1.20 g/mL.
    liquid = kinds["liquid"]
    assert liquid["product"] == "chlorine"
    assert liquid["reason"] == "shadow"
    assert liquid["amount"] == 560
    assert liquid["unit"] == "mL"
    assert "560 mL" in liquid["text"]
    assert kinds["granular"]["amount"] == 160  # dichlor at 56 %
    assert kinds["granular"]["unit"] == "g"
    assert kinds["tablets"]["amount"] >= 1
    assert kinds["tablets"]["unit"] == "tablets"

    # The steps in order: the pH, then the chlorine, then how to add them.
    steps = suggestion.attributes["steps"]
    assert "First lower the pH" in steps[0]
    assert "8.31" in steps[0]
    assert "the ORP reads low" in steps[0]
    assert "30 minutes later" in steps[1]
    assert "560 mL" in steps[1]
    text = " ".join(steps)
    assert "With the pump running" in text
    assert "Never mix chlorine and acid" in text
    assert "Safe to swim" in text
    assert "log_manual_dose" in text
    assert suggestion.attributes["amount"] == 560
    assert suggestion.attributes["unit"] == "mL"

    # The dose sensor is no longer unknown, and says where its figures come from.
    dose = _sensor(hass, "chlorine_suggested_dose")
    assert float(dose.state) == 560
    assert dose.attributes["unit_of_measurement"] == "mL"
    assert dose.attributes["free_chlorine_target"] == 2.0
    assert dose.attributes["free_chlorine"] == 0.0
    assert dose.attributes["free_chlorine_source"] == "orp_very_low"
    assert dose.attributes["free_chlorine_estimated"] is True
    assert dose.attributes["active_chlorine_g"] == 87.4
    assert dose.attributes["granular_g"] == 160
    assert dose.attributes["tablets"] >= 1
    assert dose.attributes["ph"] == 8.31
    assert dose.attributes["ph_first"] is True
    assert dose.attributes["dosed_by_poolwise"] is False
    assert dose.attributes["unavailable_reason"] == "shadow"
    assert dose.attributes["steps"] == steps

    # Said once, with the amount.
    said = _by_hand(notifications)
    assert len(said) == 1
    assert said[0].data["title"] == "PoolWise: add chlorine by hand"
    assert said[0].data["message"].startswith("Add 560 mL of liquid chlorine")
    assert "1. First lower the pH" in said[0].data["message"]
    await run(hass, freezer, 60, ph=8.31, orp=289)
    assert len(_by_hand(notifications)) == 1


async def test_reminder_after_twelve_hours_and_closed_by_the_logged_dose(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    notifications = async_mock_service(hass, "notify", "phone")
    freezer.move_to(START)
    set_sources(hass, pump="on", ph="7.4", orp="289")
    await setup_entry(hass, mock_entry)
    checked(mock_entry)
    await run(hass, freezer, 30, ph=7.4, orp=289)
    assert _sensor(hass, "manual_suggestion").state == "liquid"
    assert len(_by_hand(notifications)) == 1

    await run(hass, freezer, 11 * 60, ph=7.4, orp=289)
    assert len(_by_hand(notifications)) == 1
    await run(hass, freezer, 60, ph=7.4, orp=289)
    said = _by_hand(notifications)
    assert len(said) == 2
    assert "still waiting" in said[1].data["title"]
    assert "560 mL" in said[1].data["message"]

    # Logged: the notice closes even with the ORP still to rise.
    await _call(hass, "log_manual_dose", product="chlorine", volume=560)
    await run(hass, freezer, 30, ph=7.4, orp=300)
    suggestion = _sensor(hass, "manual_suggestion")
    assert suggestion.state == "none"
    assert suggestion.attributes["suggestions"] == []
    assert suggestion.attributes["since"] is None
    await run(hass, freezer, 60, ph=7.4, orp=700)
    assert len(_by_hand(notifications)) == 2

    # Days later the ORP is low again: a new incident, said again.
    await run(hass, freezer, 5 * 60, ph=7.4, orp=600)
    assert _sensor(hass, "manual_suggestion").state == "liquid"
    assert len(_by_hand(notifications)) == 3
    assert _by_hand(notifications)[2].data["title"] == (
        "PoolWise: add chlorine by hand"
    )


async def test_closed_when_the_orp_is_back_in_its_range(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    notifications = async_mock_service(hass, "notify", "phone")
    freezer.move_to(START)
    set_sources(hass, pump="on", ph="7.4", orp="600")
    await setup_entry(hass, mock_entry)
    await run(hass, freezer, 30, ph=7.4, orp=600)
    suggestion = _sensor(hass, "manual_suggestion")
    assert suggestion.state == "liquid"
    assert suggestion.attributes["since"] is not None
    # No test kit: the free chlorine is estimated from the ORP, and it says so.
    dose = _sensor(hass, "chlorine_suggested_dose")
    assert dose.attributes["free_chlorine_source"] == "orp_default"
    assert 0 < dose.attributes["free_chlorine"] < 1
    assert "cautious default table" in _kinds(hass)["liquid"]["text"]

    await run(hass, freezer, 90, ph=7.4, orp=700)
    suggestion = _sensor(hass, "manual_suggestion")
    assert suggestion.state == "none"
    assert suggestion.attributes["since"] is None
    assert len(_by_hand(notifications)) == 1


async def test_a_recent_test_kit_is_used_before_the_orp(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    freezer.move_to(START)
    set_sources(hass, pump="on", ph="7.4", orp="600")
    await setup_entry(hass, mock_entry)
    await run(hass, freezer, 30, ph=7.4, orp=600)
    await _call(hass, "log_water_test", free_chlorine=1.2)
    await run(hass, freezer, 2, ph=7.4, orp=600)

    dose = _sensor(hass, "chlorine_suggested_dose")
    assert dose.attributes["free_chlorine"] == 1.2
    assert dose.attributes["free_chlorine_source"] == "reference"
    assert dose.attributes["free_chlorine_estimated"] is False
    # 0.8 ppm in 43.7 m3: 35 g of chlorine, 220 mL.
    assert dose.attributes["rise_ppm"] == 0.8
    assert float(dose.state) == 220
    # The kit is within its range: nothing is asked for, whatever the ORP.
    assert dose.attributes["needed"] is False
    assert _sensor(hass, "manual_suggestion").state == "none"

    # A kit below the recommended minimum asks for chlorine with a good ORP too.
    await _call(hass, "log_water_test", free_chlorine=0.4)
    await run(hass, freezer, 90, ph=7.4, orp=700)
    assert _sensor(hass, "manual_suggestion").state == "liquid"
    assert _kinds(hass)["liquid"]["amount"] == 450
    assert "from the test kit" in _kinds(hass)["liquid"]["text"]

    # And one with chlorine enough asks for none, whatever the ORP says.
    await _call(hass, "log_water_test", free_chlorine=2.5)
    await run(hass, freezer, 2, ph=7.4, orp=600)
    assert _sensor(hass, "manual_suggestion").state == "none"
    assert float(_sensor(hass, "chlorine_suggested_dose").state) == 0


async def test_no_stabilised_products_with_a_high_cyanuric_acid(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    freezer.move_to(START)
    set_sources(hass, pump="on", ph="7.4", orp="289")
    await setup_entry(hass, mock_entry)
    checked(mock_entry)
    await _call(hass, "log_water_test", cyanuric_acid=70)
    await run(hass, freezer, 30, ph=7.4, orp=289)

    assert list(_kinds(hass)) == ["liquid"]
    # The minimum for 70 ppm of stabiliser is over the default target.
    dose = _sensor(hass, "chlorine_suggested_dose")
    assert dose.attributes["free_chlorine_target"] == 5.25
    assert dose.attributes["granular_g"] is None
    assert dose.attributes["tablets"] is None
    steps = " ".join(_sensor(hass, "manual_suggestion").attributes["steps"])
    assert "No stabilised granules or tablets" in steps
    assert "70 ppm" in steps


async def test_nothing_is_suggested_while_poolwise_doses_the_chlorine(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
) -> None:
    notifications = async_mock_service(hass, "notify", "phone")
    freezer.move_to(START)
    set_sources(hass, pump="on", ph="7.4", orp="600")
    await setup_entry(hass, mock_entry)
    await set_mode(hass, "chlorine", "auto")
    await run(hass, freezer, 30, ph=7.4, orp=600)
    assert _sensor(hass, "manual_suggestion").state == "none"
    assert _by_hand(notifications) == []
    assert _sensor(hass, "chlorine_status").attributes["available"] is True
    # The amount is still there for whoever wants to know it.
    dose = _sensor(hass, "chlorine_suggested_dose")
    assert float(dose.state) > 0
    assert dose.attributes["dosed_by_poolwise"] is True


# --- a pump that cannot be counted on ---------------------------------------


async def test_doses_without_effect_bring_the_suggestion_by_hand(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
) -> None:
    freezer.move_to(START)
    set_sources(hass, pump="on", ph="7.4", orp="600")
    await setup_entry(hass, mock_entry)
    await set_mode(hass, "chlorine", "auto")
    _block(mock_entry, "chlorine", "no_effect")
    await run(hass, freezer, 30, ph=7.4, orp=600)
    assert _sensor(hass, "manual_suggestion").state == "liquid"
    assert _kinds(hass)["liquid"]["reason"] == "blocked"
    status = _sensor(hass, "chlorine_status").attributes
    assert status["available"] is False
    assert status["unavailable_reason"] == "blocked"


@pytest.mark.parametrize(
    ("cause", "reason"),
    [("scale", "unconfirmed"), ("bottle", "bottle")],
)
async def test_an_unconfirmed_dose_or_an_empty_bottle_do_too(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
    cause: str,
    reason: str,
) -> None:
    freezer.move_to(START)
    set_sources(hass, pump="on", ph="7.4", orp="600")
    await setup_entry(hass, mock_entry)
    await set_mode(hass, "chlorine", "auto")
    coordinator = mock_entry.runtime_data
    if cause == "scale":
        coordinator.care.unconfirmed_scale["chlorine"] = {"at": START.isoformat()}
    else:
        bottle = coordinator.bottles["chlorine"]
        bottle.consumed_ml = bottle.capacity_ml
        assert bottle.empty
    await run(hass, freezer, 30, ph=7.4, orp=600)
    assert _sensor(hass, "manual_suggestion").state == "liquid"
    assert _kinds(hass)["liquid"]["reason"] == reason


async def test_chlorine_pump_out_of_service(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
) -> None:
    freezer.move_to(START)
    set_sources(hass, pump="on", ph="7.4", orp="600")
    await setup_entry(hass, mock_entry)
    await set_mode(hass, "chlorine", "auto")
    assert hass.states.get("switch.poolwise_chlorine_out_of_service").state == "off"
    await _switch(hass, "chlorine_out_of_service", True)
    await run(hass, freezer, 60, ph=7.4, orp=600)

    # Nothing is dosed, and the chlorine is suggested by hand.
    assert doser.doses() == []
    status = _sensor(hass, "chlorine_status")
    assert status.attributes["mode"] == "off"
    assert status.attributes["out_of_service"] is True
    assert status.attributes["unavailable_reason"] == "out_of_service"
    assert _sensor(hass, "manual_suggestion").state == "liquid"
    liquid = _kinds(hass)["liquid"]
    assert liquid["reason"] == "out_of_service"
    assert "out of service" in liquid["text"]
    # The mode chosen is kept, and survives a restart with the switch.
    assert hass.states.get("select.poolwise_chlorine_mode").state == "auto"
    await hass.config_entries.async_reload(mock_entry.entry_id)
    await hass.async_block_till_done()
    assert hass.states.get("switch.poolwise_chlorine_out_of_service").state == "on"
    await run(hass, freezer, 30, ph=7.4, orp=600)
    assert doser.doses() == []

    # Back in service: the mode it had, and it doses by itself again.
    await _switch(hass, "chlorine_out_of_service", False)
    await run(hass, freezer, 60, ph=7.4, orp=600)
    status = _sensor(hass, "chlorine_status")
    assert status.attributes["mode"] == "auto"
    assert status.attributes["out_of_service"] is False
    assert {name for name, _ in doser.doses()} == {"chlorine_dose"}
    assert _sensor(hass, "manual_suggestion").state == "none"


async def test_acid_pump_out_of_service(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
) -> None:
    notifications = async_mock_service(hass, "notify", "phone")
    freezer.move_to(START)
    set_sources(hass, pump="on", ph="7.9", orp="700")
    await setup_entry(hass, mock_entry)
    await set_mode(hass, "acid", "auto")
    await _switch(hass, "acid_out_of_service", True)
    await run(hass, freezer, 60, ph=7.9, orp=700)

    assert doser.doses() == []
    assert _sensor(hass, "acid_status").attributes["out_of_service"] is True
    suggestion = _sensor(hass, "manual_suggestion")
    assert suggestion.state == "acid"
    acid = _kinds(hass)["acid"]
    assert acid["reason"] == "out_of_service"
    assert acid["amount"] == float(_sensor(hass, "acid_suggested_dose").state)
    said = _by_hand(notifications)
    assert len(said) == 1
    assert said[0].data["title"] == "PoolWise: lower the pH by hand"

    # Logged by hand: answered.
    await _call(hass, "log_manual_dose", product="acid", volume=acid["amount"])
    await run(hass, freezer, 10, ph=7.9, orp=700)
    assert _sensor(hass, "manual_suggestion").state == "none"

    await _switch(hass, "acid_out_of_service", False)
    await run(hass, freezer, 60, ph=7.9, orp=700)
    assert _sensor(hass, "acid_status").attributes["mode"] == "auto"
    assert [name for name, _ in doser.doses()] == ["acid_dose"]


async def test_acid_in_shadow_alone_is_not_a_suggestion(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    freezer.move_to(START)
    set_sources(hass, pump="on", ph="7.9", orp="700")
    await setup_entry(hass, mock_entry)
    await run(hass, freezer, 30, ph=7.9, orp=700)
    assert _sensor(hass, "manual_suggestion").state == "none"


async def test_the_suggestion_is_in_spanish(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    hass.config.language = "es"
    notifications = async_mock_service(hass, "notify", "phone")
    freezer.move_to(START)
    set_sources(hass, pump="on", ph="7.4", orp="289")
    await setup_entry(hass, mock_entry)
    checked(mock_entry)
    await run(hass, freezer, 30, ph=7.4, orp=289)
    said = _by_hand(notifications) or notifications
    assert said[0].data["title"] == "PoolWise: añade cloro a mano"
    assert said[0].data["message"].startswith("Añade 560 mL de cloro líquido (13 %)")
    assert "Apta para el baño" in said[0].data["message"]
