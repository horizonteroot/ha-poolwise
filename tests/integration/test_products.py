"""Products by their data, bottles in kg and the suggested chlorine dose."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import issue_registry as ir
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.poolwise.const import (
    CONF_ACID_CAPACITY,
    CONF_ACID_CAPACITY_UNIT,
    CONF_ACID_CONCENTRATION,
    CONF_ACID_DENSITY,
    CONF_ACID_PRODUCT_CONFIRMED,
    CONF_ACID_RULE_PH,
    CONF_ACID_RULE_VOLUME,
    CONF_ACID_RULE_WATER,
    CONF_ACID_TYPE,
    CONF_CHLORINE_CAPACITY,
    CONF_CHLORINE_CAPACITY_UNIT,
    CONF_CHLORINE_CONCENTRATION,
    CONF_CHLORINE_DENSITY,
    CONF_CHLORINE_TYPE,
    CONF_POOL_VOLUME,
    CONFIG_ENTRY_MINOR_VERSION,
    DEFAULT_PARAMETERS,
    DOMAIN,
    ISSUE_ACID_PRODUCT,
    PRODUCT_ACID,
    PRODUCT_CHLORINE,
)
from custom_components.poolwise.repairs import async_create_fix_flow

from .conftest import SOURCES, run, set_sources, setup_entry

START = datetime(2026, 7, 1, 8, 0, tzinfo=UTC)
REDUCER = {CONF_ACID_TYPE: "ph_reducer"}


def _sensor(hass: HomeAssistant, key: str):
    return hass.states.get(f"sensor.poolwise_{key}")


def _entry(
    options: dict[str, Any] | None = None, minor: int = CONFIG_ENTRY_MINOR_VERSION
) -> MockConfigEntry:
    return MockConfigEntry(
        domain=DOMAIN,
        title="Pool",
        minor_version=minor,
        data={"name": "Pool"},
        options={**DEFAULT_PARAMETERS, **SOURCES, **(options or {})},
    )


async def _products_form(hass: HomeAssistant, entry: MockConfigEntry) -> dict[str, Any]:
    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"next_step_id": "bottles"}
    )
    assert result["step_id"] == "bottles"
    return result


def _suggested(result: dict[str, Any]) -> dict[str, Any]:
    """Values the form is shown with."""
    return {
        str(key): key.description["suggested_value"]
        for key in result["data_schema"].schema
        if key.description and "suggested_value" in key.description
    }


# --- bottles sized by weight -------------------------------------------------
async def test_bottles_of_23_kg_are_converted_with_the_density(
    hass: HomeAssistant,
) -> None:
    set_sources(hass, pump="on")
    await setup_entry(hass, _entry(REDUCER))
    # 23 kg of pH reducer at 1.10 g/mL and of hypochlorite at 1.20 g/mL.
    acid = _sensor(hass, "acid_remaining")
    assert float(acid.state) == pytest.approx(20909, abs=1)
    assert acid.attributes["capacity_ml"] == 20909
    assert acid.attributes["capacity_kg"] == 23.0
    assert acid.attributes["remaining_kg"] == 23.0
    assert acid.attributes["density"] == 1.10
    chlorine = _sensor(hass, "chlorine_remaining")
    assert chlorine.attributes["capacity_ml"] == 19167
    assert chlorine.attributes["capacity_kg"] == 23.0
    assert chlorine.attributes["density"] == 1.20


async def test_hydrochloric_acid_and_a_bottle_in_litres(hass: HomeAssistant) -> None:
    set_sources(hass, pump="on")
    options = {CONF_CHLORINE_CAPACITY: 25.0, CONF_CHLORINE_CAPACITY_UNIT: "l"}
    await setup_entry(hass, _entry(options))
    assert _sensor(hass, "acid_remaining").attributes["capacity_ml"] == 19828
    chlorine = _sensor(hass, "chlorine_remaining")
    assert chlorine.attributes["capacity_ml"] == 25000
    assert chlorine.attributes["capacity_kg"] == 30.0


async def test_the_configured_density_wins_over_the_typical(
    hass: HomeAssistant,
) -> None:
    set_sources(hass, pump="on")
    await setup_entry(hass, _entry({**REDUCER, CONF_ACID_DENSITY: 1.097}))
    acid = _sensor(hass, "acid_remaining")
    assert acid.attributes["capacity_ml"] == round(23000 / 1.097)
    assert acid.attributes["density"] == 1.097


async def test_new_bottle_and_adjust_accept_kg_and_litres(hass: HomeAssistant) -> None:
    set_sources(hass, pump="on")
    entry = _entry()
    await setup_entry(hass, entry)
    bottle = entry.runtime_data.bottles[PRODUCT_CHLORINE]

    await hass.services.async_call(
        DOMAIN,
        "new_bottle",
        {"product": "chlorine", "consumed": 2.4, "unit": "kg"},
        blocking=True,
    )
    assert bottle.consumed_ml == pytest.approx(2000)
    await hass.services.async_call(
        DOMAIN,
        "adjust_bottle",
        {"product": "chlorine", "remaining": 12, "unit": "kg"},
        blocking=True,
    )
    assert bottle.remaining_ml == pytest.approx(10000)
    assert _sensor(hass, "chlorine_remaining").attributes["remaining_kg"] == 12.0
    await hass.services.async_call(
        DOMAIN,
        "adjust_bottle",
        {"product": "chlorine", "consumed": 1.5, "unit": "l"},
        blocking=True,
    )
    assert bottle.consumed_ml == pytest.approx(1500)
    # mL stay the default.
    await hass.services.async_call(
        DOMAIN, "adjust_bottle", {"product": "chlorine", "consumed": 800}, blocking=True
    )
    assert bottle.consumed_ml == 800


# --- the suggested chlorine dose ---------------------------------------------
async def test_suggested_chlorine_dose_from_a_reference_reading(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    freezer.move_to(START)
    set_sources(hass, pump="on", ph="7.4", orp="640")
    await setup_entry(hass, _entry({CONF_POOL_VOLUME: 43.0}))
    await run(hass, freezer, 20, ph=7.4, orp=640)

    # With no test of the free chlorine it is estimated from the ORP.
    sensor = _sensor(hass, "chlorine_suggested_dose")
    assert float(sensor.state) > 0
    assert sensor.attributes["reason"] is None
    assert sensor.attributes["free_chlorine_source"] == "orp_default"
    assert sensor.attributes["free_chlorine_estimated"] is True
    assert sensor.attributes["free_chlorine_target"] == 2.0

    await hass.services.async_call(
        DOMAIN, "reference_reading", {"free_chlorine": 0.5}, blocking=True
    )
    await hass.async_block_till_done()
    sensor = _sensor(hass, "chlorine_suggested_dose")
    # 413 mL of hypochlorite at 13 % take 43 m3 from 0.5 to 2 ppm.
    assert float(sensor.state) == 410
    assert sensor.attributes["unit_of_measurement"] == "mL"
    assert sensor.attributes["add_now"] == 200
    assert sensor.attributes["active_chlorine_g"] == 64.5
    assert sensor.attributes["free_chlorine_estimated"] is False
    assert sensor.attributes["free_chlorine"] == 0.5
    assert sensor.attributes["free_chlorine_source"] == "reference"
    assert sensor.attributes["concentration"] == 13.0
    assert sensor.attributes["reason"] is None
    assert sensor.attributes["warnings"] == []
    assert "never mix" in sensor.attributes["safety_note"]

    # A reading from yesterday is no longer the free chlorine of the pool.
    for minute in range(60 * 25):  # live probes: their readings move
        wobble = minute % 3
        await run(hass, freezer, 1, ph=7.4 + wobble / 50, orp=640 + wobble)
    sensor = _sensor(hass, "chlorine_suggested_dose")
    # It is the ORP again, placed now by that test and not by the table.
    assert sensor.attributes["free_chlorine_source"] == "orp_anchored"


async def test_suggested_chlorine_dose_needs_the_volume(hass: HomeAssistant) -> None:
    set_sources(hass, pump="on")
    await setup_entry(hass, _entry())
    await hass.services.async_call(
        DOMAIN, "reference_reading", {"free_chlorine": 0.5}, blocking=True
    )
    await hass.async_block_till_done()
    sensor = _sensor(hass, "chlorine_suggested_dose")
    assert sensor.state == "unknown"
    assert sensor.attributes["reason"] == "no_volume"


async def test_free_chlorine_above_the_target_needs_nothing(
    hass: HomeAssistant,
) -> None:
    set_sources(hass, pump="on")
    await setup_entry(hass, _entry({CONF_POOL_VOLUME: 43.0}))
    await hass.services.async_call(
        DOMAIN, "reference_reading", {"free_chlorine": 2.1}, blocking=True
    )
    await hass.async_block_till_done()
    assert float(_sensor(hass, "chlorine_suggested_dose").state) == 0


async def test_an_old_bottle_of_hypochlorite_needs_a_larger_dose(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    freezer.move_to(START)
    set_sources(hass, pump="on")
    entry = _entry({CONF_POOL_VOLUME: 43.0})
    await setup_entry(hass, entry)
    made = (START - timedelta(days=120)).date()
    await hass.services.async_call(
        DOMAIN,
        "new_bottle",
        {"product": "chlorine", "manufactured": made.isoformat()},
        blocking=True,
    )
    await hass.services.async_call(
        DOMAIN, "reference_reading", {"free_chlorine": 0.5}, blocking=True
    )
    await hass.async_block_till_done()
    sensor = _sensor(hass, "chlorine_suggested_dose")
    # 120 days at the 20 °C assumed with no air temperature: about 9.6 %.
    assert sensor.attributes["manufactured_on"] == made.isoformat()
    assert sensor.attributes["concentration"] == 13.0
    assert sensor.attributes["concentration_now"] == pytest.approx(9.6, abs=0.2)
    assert float(sensor.state) == pytest.approx(413 * 13 / 9.6, abs=15)
    assert sensor.attributes["warnings"] == ["aged_product"]
    bottle = _sensor(hass, "chlorine_remaining")
    assert bottle.attributes["concentration_now"] == pytest.approx(9.6, abs=0.2)

    # A bottle without a date is taken as its label says.
    await hass.services.async_call(
        DOMAIN, "new_bottle", {"product": "chlorine"}, blocking=True
    )
    await hass.async_block_till_done()
    assert float(_sensor(hass, "chlorine_suggested_dose").state) == 410


# --- the commercial pH reducer -------------------------------------------------
async def test_suggested_dose_with_a_commercial_ph_reducer(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    freezer.move_to(START)
    set_sources(hass, pump="on", ph="8.47", water="13.0")
    await setup_entry(hass, _entry({**REDUCER, CONF_POOL_VOLUME: 43.0}))
    await run(hass, freezer, 20, ph=8.47, orp=700)
    await hass.services.async_call(
        DOMAIN, "reference_reading", {"total_alkalinity": 100}, blocking=True
    )
    await hass.async_block_till_done()
    sensor = _sensor(hass, "acid_suggested_dose")
    # 4.4 L of the reducer, where hydrochloric acid at 33 % needs 0.8 L.
    assert float(sensor.state) == pytest.approx(4430, abs=20)
    assert sensor.attributes["acid_type"] == "ph_reducer"
    assert sensor.attributes["concentration"] is None
    assert sensor.attributes["equivalents_per_unit"] == pytest.approx(0.002, abs=1e-3)
    assert sensor.attributes["ratio"] == "configured"


async def test_the_rule_of_the_label_sets_the_strength(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    freezer.move_to(START)
    set_sources(hass, pump="on", ph="7.6", water="25.0")
    rule = {
        CONF_ACID_RULE_VOLUME: 2.0,
        CONF_ACID_RULE_PH: 0.2,
        CONF_ACID_RULE_WATER: 50,
    }
    await setup_entry(hass, _entry({**REDUCER, **rule, CONF_POOL_VOLUME: 50.0}))
    await run(hass, freezer, 20, ph=7.6, orp=700)
    # The rule itself, at the conditions it is read at.
    assert float(_sensor(hass, "acid_suggested_dose").state) == 2000


# --- changing the type of product in the options -------------------------------
async def test_choosing_a_type_loads_its_typical_values(hass: HomeAssistant) -> None:
    set_sources(hass, pump="on")
    entry = _entry()
    await setup_entry(hass, entry)
    result = await _products_form(hass, entry)
    shown = _suggested(result)
    # Hydrochloric acid at 33 % and hypochlorite at 13 %, 23 kg each.
    assert shown[CONF_ACID_CONCENTRATION] == 33.0
    assert shown[CONF_ACID_DENSITY] == 1.16
    assert shown[CONF_CHLORINE_CONCENTRATION] == 13.0
    assert shown[CONF_CHLORINE_DENSITY] == 1.20
    assert (shown[CONF_ACID_CAPACITY], shown[CONF_ACID_CAPACITY_UNIT]) == (23.0, "kg")

    # Nothing had been edited: the values of the new type come in at once
    # and are shown for review before anything is saved.
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {**shown, CONF_ACID_TYPE: "ph_reducer"}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "bottles"
    assert result["errors"] == {"base": "product_defaults_loaded"}
    loaded = _suggested(result)
    assert CONF_ACID_CONCENTRATION not in loaded
    assert loaded[CONF_ACID_DENSITY] == 1.10
    assert loaded[CONF_ACID_RULE_VOLUME] == 3.25
    assert loaded[CONF_ACID_RULE_PH] == 0.2
    assert loaded[CONF_ACID_RULE_WATER] == 100.0
    assert entry.options[CONF_ACID_TYPE] == "hydrochloric"

    # The user corrects the density with the one of the data sheet and saves.
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {**loaded, CONF_ACID_DENSITY: 1.097}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options[CONF_ACID_TYPE] == "ph_reducer"
    assert entry.options[CONF_ACID_DENSITY] == 1.097
    assert entry.options[CONF_ACID_RULE_VOLUME] == 3.25
    assert entry.options[CONF_ACID_CONCENTRATION] is None
    assert entry.options[CONF_ACID_PRODUCT_CONFIRMED] is True


async def test_edited_values_are_not_replaced_without_asking(
    hass: HomeAssistant,
) -> None:
    set_sources(hass, pump="on")
    entry = _entry({CONF_CHLORINE_CONCENTRATION: 15.0, CONF_CHLORINE_DENSITY: 1.24})
    await setup_entry(hass, entry)
    result = await _products_form(hass, entry)
    shown = _suggested(result)
    assert shown[CONF_CHLORINE_CONCENTRATION] == 15.0

    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {**shown, CONF_CHLORINE_TYPE: "calcium_hypochlorite"}
    )
    assert result["step_id"] == "product_defaults"
    # Keep mine.
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"load_defaults": False}
    )
    assert result["step_id"] == "bottles"
    kept = _suggested(result)
    assert kept[CONF_CHLORINE_CONCENTRATION] == 15.0
    assert kept[CONF_CHLORINE_DENSITY] == 1.24
    result = await hass.config_entries.options.async_configure(result["flow_id"], kept)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options[CONF_CHLORINE_TYPE] == "calcium_hypochlorite"
    assert entry.options[CONF_CHLORINE_CONCENTRATION] == 15.0


async def test_edited_values_are_replaced_when_the_user_says_so(
    hass: HomeAssistant,
) -> None:
    set_sources(hass, pump="on")
    entry = _entry({CONF_CHLORINE_CONCENTRATION: 15.0})
    await setup_entry(hass, entry)
    result = await _products_form(hass, entry)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {**_suggested(result), CONF_CHLORINE_TYPE: "calcium_hypochlorite"},
    )
    assert result["step_id"] == "product_defaults"
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"load_defaults": True}
    )
    loaded = _suggested(result)
    assert loaded[CONF_CHLORINE_CONCENTRATION] == 65.0
    assert CONF_CHLORINE_DENSITY not in loaded  # a dry product has none
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], loaded
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options[CONF_CHLORINE_CONCENTRATION] == 65.0
    assert entry.options[CONF_CHLORINE_DENSITY] is None


async def test_saving_without_changing_the_type_keeps_everything(
    hass: HomeAssistant,
) -> None:
    set_sources(hass, pump="on")
    entry = _entry({**REDUCER, CONF_ACID_DENSITY: 1.105, CONF_ACID_RULE_VOLUME: 3.0})
    await setup_entry(hass, entry)
    result = await _products_form(hass, entry)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], _suggested(result)
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options[CONF_ACID_DENSITY] == 1.105
    assert entry.options[CONF_ACID_RULE_VOLUME] == 3.0


# --- migration -----------------------------------------------------------------
def _old_options(**extra: Any) -> dict[str, Any]:
    """Options as 0.7.0 stored them: bottles in litres, no units."""
    options = {**DEFAULT_PARAMETERS, **SOURCES, **extra}
    for key in (
        CONF_ACID_CAPACITY_UNIT,
        CONF_CHLORINE_CAPACITY_UNIT,
        CONF_ACID_PRODUCT_CONFIRMED,
        CONF_CHLORINE_TYPE,
    ):
        options.pop(key)
    return {**options, CONF_ACID_CAPACITY: 20.0, CONF_CHLORINE_CAPACITY: 25.0}


async def test_migration_keeps_the_bottles_in_litres_and_the_product(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    freezer.move_to(START)
    set_sources(hass, pump="on")
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Pool",
        minor_version=2,
        data={"name": "Pool"},
        options=_old_options(),
    )
    await setup_entry(hass, entry)
    assert entry.minor_version == CONFIG_ENTRY_MINOR_VERSION
    assert entry.options[CONF_ACID_CAPACITY_UNIT] == "l"
    assert entry.options[CONF_CHLORINE_CAPACITY_UNIT] == "l"
    coordinator = entry.runtime_data
    assert coordinator.bottles[PRODUCT_ACID].capacity_ml == 20000
    assert coordinator.bottles[PRODUCT_CHLORINE].capacity_ml == 25000
    # Nobody's product is changed...
    assert entry.options[CONF_ACID_TYPE] == "hydrochloric"
    assert coordinator.acid_product.acid_type == "hydrochloric"
    # ...but one that was never touched must be confirmed.
    assert entry.options[CONF_ACID_PRODUCT_CONFIRMED] is False
    issue_id = f"{ISSUE_ACID_PRODUCT}_{entry.entry_id}"
    issue = ir.async_get(hass).async_get_issue(DOMAIN, issue_id)
    assert issue is not None and issue.is_fixable

    flow = await async_create_fix_flow(hass, issue_id, issue.data)
    flow.hass = hass
    result = await flow.async_step_init()
    assert result["step_id"] == "product"
    result = await flow.async_step_product({CONF_ACID_TYPE: "ph_reducer"})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert entry.options[CONF_ACID_TYPE] == "ph_reducer"
    assert entry.options[CONF_ACID_DENSITY] == 1.10
    assert entry.options[CONF_ACID_RULE_VOLUME] == 3.25
    assert entry.options[CONF_ACID_PRODUCT_CONFIRMED] is True
    # The size of the bottle is the user's: it is not touched.
    assert entry.options[CONF_ACID_CAPACITY] == 20.0
    assert entry.options[CONF_ACID_CAPACITY_UNIT] == "l"
    await run(hass, freezer, 1)
    assert ir.async_get(hass).async_get_issue(DOMAIN, issue_id) is None
    assert entry.runtime_data.acid_product.acid_type == "ph_reducer"


async def test_confirming_hydrochloric_acid_changes_nothing(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    freezer.move_to(START)
    set_sources(hass, pump="on")
    entry = MockConfigEntry(
        domain=DOMAIN, minor_version=2, data={"name": "Pool"}, options=_old_options()
    )
    await setup_entry(hass, entry)
    issue_id = f"{ISSUE_ACID_PRODUCT}_{entry.entry_id}"
    issue = ir.async_get(hass).async_get_issue(DOMAIN, issue_id)
    flow = await async_create_fix_flow(hass, issue_id, issue.data)
    flow.hass = hass
    await flow.async_step_init()
    await flow.async_step_product({CONF_ACID_TYPE: "hydrochloric"})
    await hass.async_block_till_done()
    assert entry.options[CONF_ACID_TYPE] == "hydrochloric"
    assert entry.options[CONF_ACID_CONCENTRATION] is None
    assert entry.options[CONF_ACID_PRODUCT_CONFIRMED] is True
    await run(hass, freezer, 1)
    assert ir.async_get(hass).async_get_issue(DOMAIN, issue_id) is None


@pytest.mark.parametrize(
    "edited",
    [
        {CONF_ACID_CONCENTRATION: 31.0},
        {CONF_ACID_DENSITY: 1.15},
        {CONF_ACID_TYPE: "sulfuric"},
    ],
)
async def test_migration_does_not_ask_about_a_product_the_user_set(
    hass: HomeAssistant, edited: dict[str, Any]
) -> None:
    set_sources(hass, pump="on")
    entry = MockConfigEntry(
        domain=DOMAIN,
        minor_version=2,
        data={"name": "Pool"},
        options=_old_options(**edited),
    )
    await setup_entry(hass, entry)
    assert entry.options[CONF_ACID_PRODUCT_CONFIRMED] is True
    issue_id = f"{ISSUE_ACID_PRODUCT}_{entry.entry_id}"
    assert ir.async_get(hass).async_get_issue(DOMAIN, issue_id) is None


async def test_a_new_installation_is_not_asked_to_confirm(hass: HomeAssistant) -> None:
    set_sources(hass, pump="on")
    entry = _entry()
    await setup_entry(hass, entry)
    issue_id = f"{ISSUE_ACID_PRODUCT}_{entry.entry_id}"
    assert ir.async_get(hass).async_get_issue(DOMAIN, issue_id) is None
