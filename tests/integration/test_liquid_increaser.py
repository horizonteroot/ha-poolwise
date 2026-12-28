"""A liquid pH increaser: millilitres, poured as it is, and caustic."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_mock_service,
)

from custom_components.poolwise.const import (
    CONF_NOTIFY_SERVICE,
    CONF_PH_INCREASER_DOSE,
    CONF_PH_INCREASER_TYPE,
    CONF_POOL_VOLUME,
    DOMAIN,
)

from .conftest import checked, run, seen_low, set_sources, setup_entry

START = datetime(2026, 12, 22, 9, 0, tzinfo=UTC)
TODO = "todo.poolwise_tasks"
LIQUID = {CONF_PH_INCREASER_TYPE: "liquid_alkaline"}


@pytest.fixture
def extra_options() -> dict[str, Any]:
    """Options a test sets on top of those of the example."""
    return {}


@pytest.fixture
def entry_options(
    entry_options: dict[str, Any], extra_options: dict[str, Any]
) -> dict[str, Any]:
    """A pool of 43.7 m3."""
    return {
        **entry_options,
        CONF_NOTIFY_SERVICE: "notify.phone",
        CONF_POOL_VOLUME: 43.7,
        **extra_options,
    }


def _sensor(hass: HomeAssistant, key: str) -> Any:
    state = hass.states.get(f"sensor.poolwise_{key}")
    assert state is not None, key
    return state


def _task(hass: HomeAssistant) -> dict[str, Any]:
    tasks = _sensor(hass, "open_tasks").attributes["tasks"]
    return next(task for task in tasks if task["kind"] == "raise_ph")


async def _low_ph(
    hass: HomeAssistant, entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> dict[str, Any]:
    """A pH of 7.0 that can be trusted, and the suggestion it brings."""
    freezer.move_to(START)
    async_mock_service(hass, "notify", "phone")
    set_sources(hass, pump="on", ph="7.0")
    await setup_entry(hass, entry)
    checked(entry)
    seen_low(entry, 7.0)
    await run(hass, freezer, 20, ph=7.0)
    suggestion = _sensor(hass, "manual_suggestion")
    assert suggestion.state == "ph_up"
    return suggestion.attributes["suggestions"][0]


@pytest.mark.parametrize("extra_options", [LIQUID])
async def test_the_liquid_is_asked_for_in_millilitres(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    """350 mL per 10 m3 for +0.2: 0.15 at a time in 43.7 m3, to 50 mL."""
    entry = await _low_ph(hass, mock_entry, freezer)
    # 350 x 4.37 x 0.15 / 0.2 = 1147 mL, rounded to 50 mL.
    assert entry["amount"] == 1150.0
    assert entry["unit"] == "mL"
    assert entry["product_type"] == "liquid_alkaline"
    assert "Add 1.1 L of liquid pH increaser" in entry["text"]
    task = _task(hass)
    assert task["title"] == "Raise the pH: 1.1 L of increaser"
    assert task["amount"] == 1150.0
    assert task["unit"] == "mL"


@pytest.mark.parametrize("extra_options", [LIQUID])
async def test_the_liquid_is_poured_as_it_is_and_is_caustic(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    entry = await _low_ph(hass, mock_entry, freezer)
    steps = entry["steps"]
    whole = " ".join(steps)
    assert len(steps) == 4
    assert steps[0].startswith("Do not dissolve or dilute it.")
    assert "pour the 1.1 L slowly in front of the return jets" in steps[0]
    assert "away from the skimmers" in steps[0]
    assert "caustic" in steps[1]
    assert "gloves and goggles" in steps[1]
    assert "Never mix it with the acid or the chlorine" in steps[2]
    assert "at least 30 minutes" in steps[2]
    assert "measure the pH again" in steps[3]
    # Nothing of the powders: no bucket and no grams.
    assert "bucket" not in whole
    assert "Dissolve the" not in whole
    assert " g " not in whole
    # The task carries the same steps.
    assert "caustic" in _task(hass)["description"]


@pytest.mark.parametrize("extra_options", [{**LIQUID, CONF_PH_INCREASER_DOSE: 100}])
async def test_the_dose_of_the_label_and_small_amounts_in_millilitres(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    """100 mL per 10 m3: 328 mL, shown in mL below a litre."""
    entry = await _low_ph(hass, mock_entry, freezer)
    assert entry["amount"] == 350.0
    assert "Add 350 mL of liquid pH increaser" in entry["text"]
    assert _task(hass)["title"] == "Raise the pH: 350 mL of increaser"


@pytest.mark.parametrize("extra_options", [LIQUID])
async def test_the_liquid_is_logged_in_millilitres_and_costs_by_the_litre(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    await _low_ph(hass, mock_entry, freezer)
    # A 5 L package for 12.50: 2.50 a litre.
    await hass.services.async_call(
        "number",
        "set_value",
        {"entity_id": "number.poolwise_ph_increaser_price", "value": 12.5},
        blocking=True,
    )
    await hass.async_block_till_done()
    package = hass.states.get("number.poolwise_ph_increaser_package")
    assert float(package.state) == 5.0
    assert package.attributes["unit_of_measurement"] == "L"
    price = hass.states.get("number.poolwise_ph_increaser_price")
    assert price.attributes["unit_price"] == 2.5
    assert price.attributes["unit"] == "L"

    # The task marked as done logs its millilitres.
    task = _task(hass)
    await hass.services.async_call(
        "todo",
        "update_item",
        {"entity_id": TODO, "item": task["uid"], "status": "completed"},
        blocking=True,
    )
    await hass.async_block_till_done()
    care = mock_entry.runtime_data.care
    assert care.last_manual["product"] == "ph_increaser"
    assert care.last_manual["amount"] == 1150.0
    assert care.last_manual["unit"] == "mL"
    today = _sensor(hass, "cost_today")
    assert today.attributes["amounts"]["ph_increaser"] == 1150.0
    assert today.attributes["products"]["ph_increaser"] == pytest.approx(
        2.875, abs=0.006
    )

    # The action takes its amount in millilitres too.
    await hass.services.async_call(
        DOMAIN,
        "log_manual_dose",
        {"product": "ph_increaser", "amount": 400},
        blocking=True,
    )
    await hass.async_block_till_done()
    assert care.last_manual["amount"] == 400.0
    assert care.last_manual["unit"] == "mL"
    today = _sensor(hass, "cost_today")
    assert today.attributes["amounts"]["ph_increaser"] == 1550.0
    assert today.attributes["products"]["ph_increaser"] == pytest.approx(
        3.875, abs=0.006
    )


@pytest.mark.parametrize(
    ("extra_options", "amount", "name"),
    [
        ({}, 660.0, "sodium carbonate"),
        ({CONF_PH_INCREASER_TYPE: "sodium_sesquicarbonate"}, 980.0, "sesquicarbonate"),
        ({CONF_PH_INCREASER_TYPE: "sodium_bicarbonate"}, 1640.0, "bicarbonate"),
    ],
)
async def test_the_powders_stay_as_they_were(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    amount: float,
    name: str,
) -> None:
    """Grams, dissolved in a bucket, a package in kilograms."""
    entry = await _low_ph(hass, mock_entry, freezer)
    assert entry["amount"] == amount
    assert entry["unit"] == "g"
    assert f"Add {int(amount)} g of" in entry["text"]
    assert name in entry["text"]
    assert len(entry["steps"]) == 3
    assert entry["steps"][0] == (
        f"Dissolve the {int(amount)} g in a bucket of pool water."
    )
    assert "caustic" not in " ".join(entry["steps"])
    task = _task(hass)
    assert task["title"] == f"Raise the pH: {int(amount)} g of increaser"
    assert task["unit"] == "g"
    package = hass.states.get("number.poolwise_ph_increaser_package")
    assert float(package.state) == 5.0
    assert package.attributes["unit_of_measurement"] == "kg"


@pytest.mark.parametrize("extra_options", [{CONF_PH_INCREASER_DOSE: 200}])
async def test_the_unit_of_the_dose_follows_the_type(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    """Grams are not millilitres: a change of unit is shown before saving."""
    freezer.move_to(START)
    set_sources(hass, pump="off")
    await setup_entry(hass, mock_entry)

    async def form() -> dict[str, Any]:
        flow = await hass.config_entries.options.async_init(mock_entry.entry_id)
        return await hass.config_entries.options.async_configure(
            flow["flow_id"], {"next_step_id": "manual_products"}
        )

    def unit(flow: dict[str, Any]) -> str:
        fields = {str(key): value for key, value in flow["data_schema"].schema.items()}
        return fields[CONF_PH_INCREASER_DOSE].config["unit_of_measurement"]

    def answers(flow: dict[str, Any], **changes: Any) -> dict[str, Any]:
        values = {
            str(key): (key.description or {}).get("suggested_value")
            for key in flow["data_schema"].schema
        }
        values.update(changes)
        return {key: value for key, value in values.items() if value is not None}

    flow = await form()
    assert unit(flow) == "g/10 m³"
    # To the liquid in the same submission: nothing is saved yet. The form
    # comes back in millilitres, with the typical dose and not the 200 g.
    again = await hass.config_entries.options.async_configure(
        flow["flow_id"], answers(flow, **LIQUID)
    )
    assert again["type"] is FlowResultType.FORM
    assert again["errors"] == {CONF_PH_INCREASER_DOSE: "increaser_unit_changed"}
    assert unit(again) == "mL/10 m³"
    assert answers(again)[CONF_PH_INCREASER_DOSE] == 350
    assert answers(again)[CONF_PH_INCREASER_TYPE] == "liquid_alkaline"
    assert mock_entry.options[CONF_PH_INCREASER_TYPE] == "sodium_carbonate"
    assert mock_entry.options[CONF_PH_INCREASER_DOSE] == 200
    # The dose of the label, in millilitres, and now it is saved.
    done = await hass.config_entries.options.async_configure(
        again["flow_id"], answers(again, **{CONF_PH_INCREASER_DOSE: 300})
    )
    assert done["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert mock_entry.options[CONF_PH_INCREASER_TYPE] == "liquid_alkaline"
    assert mock_entry.options[CONF_PH_INCREASER_DOSE] == 300

    # The type left alone: one step, as before, and the unit of the liquid.
    flow = await form()
    assert unit(flow) == "mL/10 m³"
    done = await hass.config_entries.options.async_configure(
        flow["flow_id"], answers(flow, **{CONF_PH_INCREASER_DOSE: 350})
    )
    assert done["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert mock_entry.options[CONF_PH_INCREASER_DOSE] == 350

    # Back to a powder: again the second step, in grams.
    flow = await form()
    again = await hass.config_entries.options.async_configure(
        flow["flow_id"], answers(flow, **{CONF_PH_INCREASER_TYPE: "sodium_bicarbonate"})
    )
    assert again["type"] is FlowResultType.FORM
    assert unit(again) == "g/10 m³"
    assert answers(again)[CONF_PH_INCREASER_DOSE] == 500
    done = await hass.config_entries.options.async_configure(
        again["flow_id"], answers(again)
    )
    await hass.async_block_till_done()
    assert mock_entry.options[CONF_PH_INCREASER_DOSE] == 500
    # Between two powders the unit stays: one step.
    flow = await form()
    done = await hass.config_entries.options.async_configure(
        flow["flow_id"], answers(flow, **{CONF_PH_INCREASER_TYPE: "sodium_carbonate"})
    )
    assert done["type"] is FlowResultType.CREATE_ENTRY
