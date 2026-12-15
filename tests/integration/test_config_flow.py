"""Config and options flow."""

from __future__ import annotations

from homeassistant.config_entries import SOURCE_USER
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_mock_service,
)

from custom_components.poolwise.const import (
    CONF_ACID_CAPACITY,
    CONF_ACID_CAPACITY_UNIT,
    CONF_ACID_COUNTER,
    CONF_ACID_INITIAL_CONSUMED,
    CONF_ACID_STOP_ACTION,
    CONF_CHLORINE_CAPACITY,
    CONF_CHLORINE_CAPACITY_UNIT,
    CONF_CHLORINE_COUNTER,
    CONF_CHLORINE_INITIAL_CONSUMED,
    CONF_DEADLINE,
    CONF_MAX_HOURS,
    CONF_MIN_HOURS,
    CONF_NOTIFY_SERVICE,
    CONF_OCCUPANCY_ENTITY,
    CONF_PH_SENSOR,
    CONF_POOL_DEPTH_MAX,
    CONF_POOL_DEPTH_MIN,
    CONF_POOL_LENGTH,
    CONF_POOL_SHAPE,
    CONF_POOL_WIDTH,
    CONF_PUMP_RUNNING_ENTITY,
    CONF_PUMP_SWITCH,
    CONF_WATER_TEMPERATURE_SENSOR,
    DOMAIN,
    PRODUCT_ACID,
    PRODUCT_CHLORINE,
)

from .conftest import (
    ACID_STOP,
    CHLORINE_COUNTER,
    PUMP,
    WATER,
    set_sources,
    setup_entry,
)


async def test_full_flow_with_migrated_bottles(hass: HomeAssistant) -> None:
    set_sources(hass)
    hass.states.async_set("sensor.ph_absolute_total_volume_dosed", "10")
    async_mock_service(hass, "esphome", "pool_controller_ph_stop_dosing")

    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "user"
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {
            "name": "Pool",
            CONF_PUMP_SWITCH: PUMP,
            CONF_WATER_TEMPERATURE_SENSOR: WATER,
        },
    )
    assert result["step_id"] == "controller"
    # The usual entities and actions of the controller are suggested.
    suggested = {
        key.schema: (key.description or {}).get("suggested_value")
        for key in result["data_schema"].schema
    }
    assert suggested[CONF_PH_SENSOR] == "sensor.ph"
    assert suggested[CONF_ACID_COUNTER] == "sensor.ph_absolute_total_volume_dosed"
    assert suggested[CONF_ACID_STOP_ACTION] == ACID_STOP

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_ACID_STOP_ACTION: "no_dot"}
    )
    assert result["errors"] == {CONF_ACID_STOP_ACTION: "invalid_action"}
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {
            CONF_PH_SENSOR: "sensor.ph",
            CONF_ACID_STOP_ACTION: ACID_STOP,
            CONF_CHLORINE_COUNTER: CHLORINE_COUNTER,
        },
    )
    assert result["step_id"] == "pool"
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_POOL_SHAPE: "rectangular", CONF_POOL_LENGTH: 8}
    )
    assert result["errors"] == {
        CONF_POOL_WIDTH: "pool_measure_required",
        CONF_POOL_DEPTH_MAX: "pool_depth_required",
    }
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {
            CONF_POOL_SHAPE: "rectangular",
            CONF_POOL_LENGTH: 8,
            CONF_POOL_WIDTH: 4,
            CONF_POOL_DEPTH_MIN: 1.05,
            CONF_POOL_DEPTH_MAX: 1.6,
        },
    )
    assert result["step_id"] == "environment"
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert result["step_id"] == "bottles"
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {
            CONF_ACID_CAPACITY: 20,
            CONF_ACID_CAPACITY_UNIT: "l",
            CONF_CHLORINE_CAPACITY: 20,
            CONF_CHLORINE_CAPACITY_UNIT: "l",
            CONF_ACID_INITIAL_CONSUMED: 5478,
            CONF_CHLORINE_INITIAL_CONSUMED: 18617,
        },
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Pool"
    options = result["options"]
    assert options[CONF_PUMP_SWITCH] == PUMP
    assert options[CONF_PUMP_RUNNING_ENTITY] is None
    assert options[CONF_OCCUPANCY_ENTITY] is None
    assert options[CONF_NOTIFY_SERVICE] is None
    assert options[CONF_MIN_HOURS] == 2.0
    assert options[CONF_POOL_LENGTH] == 8
    await hass.async_block_till_done()

    coordinator = result["result"].runtime_data
    assert coordinator.bottles[PRODUCT_ACID].consumed_ml == 5478
    assert coordinator.bottles[PRODUCT_CHLORINE].consumed_ml == 18617
    assert coordinator.bottles[PRODUCT_CHLORINE].remaining_ml == 1383
    assert hass.states.get("sensor.poolwise_chlorine_remaining").state == "1383.0"


async def test_options_flow_changes_a_section_and_reloads(
    hass: HomeAssistant, mock_entry: MockConfigEntry
) -> None:
    set_sources(hass)
    await setup_entry(hass, mock_entry)
    first = mock_entry.runtime_data

    result = await hass.config_entries.options.async_init(mock_entry.entry_id)
    assert result["type"] is FlowResultType.MENU
    assert "filtration" in result["menu_options"]
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"next_step_id": "filtration"}
    )
    assert result["step_id"] == "filtration"
    user_input = {
        key.schema: key.description["suggested_value"]
        for key in result["data_schema"].schema
    }
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {**user_input, CONF_MIN_HOURS: 13}
    )
    assert result["errors"] == {CONF_MAX_HOURS: "min_above_max"}
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {**user_input, CONF_MIN_HOURS: 3, CONF_DEADLINE: "18:30:00"}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()

    assert mock_entry.options[CONF_MIN_HOURS] == 3
    assert mock_entry.options[CONF_PUMP_SWITCH] == PUMP  # other sections are kept
    coordinator = mock_entry.runtime_data
    assert coordinator is not first
    assert coordinator.filtration_settings.min_hours == 3
    assert coordinator.deadline_time.hour == 18
