"""Config and options flow of PoolWise."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlowWithReload,
)
from homeassistant.const import (
    CONF_NAME,
    PERCENTAGE,
    UnitOfPower,
    UnitOfTemperature,
    UnitOfTime,
    UnitOfVolume,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.selector import (
    EntitySelector,
    EntitySelectorConfig,
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    Selector,
    TextSelector,
    TimeSelector,
)
import voluptuous as vol

from .const import (
    CONF_ACID_CAPACITY,
    CONF_ACID_CONCENTRATION,
    CONF_ACID_COUNTER,
    CONF_ACID_DOSE_ACTION,
    CONF_ACID_INITIAL_CONSUMED,
    CONF_ACID_PUMP_STATE,
    CONF_ACID_STOP_ACTION,
    CONF_AIR_TEMPERATURE_SENSOR,
    CONF_AWAY_HOURS,
    CONF_BATHERS_ENTITY,
    CONF_BOTTLE_LOW_DAYS,
    CONF_BOTTLE_LOW_PERCENT,
    CONF_CHLORINE_CAPACITY,
    CONF_CHLORINE_CONCENTRATION,
    CONF_CHLORINE_COUNTER,
    CONF_CHLORINE_DOSE_ACTION,
    CONF_CHLORINE_INITIAL_CONSUMED,
    CONF_CHLORINE_PUMP_STATE,
    CONF_CHLORINE_STOP_ACTION,
    CONF_DAY_START,
    CONF_DEADLINE,
    CONF_DIVISOR,
    CONF_FALLBACK_HOURS,
    CONF_MANAGE_SWITCH,
    CONF_MAX_HOURS,
    CONF_MIN_HOURS,
    CONF_NOTIFY_SERVICE,
    CONF_OCCUPANCY_ENTITY,
    CONF_ORP_CALIBRATION_BUTTONS,
    CONF_ORP_SENSOR,
    CONF_PH_CALIBRATION_BUTTONS,
    CONF_PH_SENSOR,
    CONF_PLAN_SENSOR,
    CONF_PUMP_POWER_THRESHOLD,
    CONF_PUMP_RUNNING_ENTITY,
    CONF_PUMP_SWITCH,
    CONF_RAIN_SENSOR,
    CONF_RECALC_DELTA,
    CONF_SECONDARY_CHLORINE_SENSOR,
    CONF_SECONDARY_ORP_SENSOR,
    CONF_SECONDARY_PH_SENSOR,
    CONF_SECONDARY_TEMPERATURE_SENSOR,
    CONF_SOLAR_EXTRA_HOURS,
    CONF_TEMPERATURE_MAX_AGE,
    CONF_TEMPERATURE_MIN_RUN,
    CONF_UV_SENSOR,
    CONF_WATER_TEMPERATURE_SENSOR,
    CONF_WEATHER_ENTITY,
    CONF_WINTER_HOURS,
    CONF_WINTER_TEMPERATURE,
    CONFIG_ENTRY_MINOR_VERSION,
    CONFIG_ENTRY_VERSION,
    DEFAULT_NAME,
    DEFAULT_PARAMETERS,
    DOMAIN,
    SUGGESTED_ACTIONS,
    SUGGESTED_ENTITIES,
)

ON_OFF_DOMAINS = ["binary_sensor", "input_boolean", "switch"]


def _entity(domains: list[str] | str, multiple: bool = False) -> Selector:
    return EntitySelector(EntitySelectorConfig(domain=domains, multiple=multiple))


def _number(
    minimum: float, maximum: float, step: float, unit: str | None = None
) -> Selector:
    config = NumberSelectorConfig(
        min=minimum, max=maximum, step=step, mode=NumberSelectorMode.BOX
    )
    if unit is not None:
        config["unit_of_measurement"] = unit
    return NumberSelector(config)


HOURS = UnitOfTime.HOURS
MINUTES = UnitOfTime.MINUTES
CELSIUS = UnitOfTemperature.CELSIUS
MILLILITERS = UnitOfVolume.MILLILITERS

# Selector of every field of the flows. A field is required when it is in
# REQUIRED_FIELDS; any other can be left empty (stored as None).
FIELDS: dict[str, Callable[[], Selector]] = {
    CONF_NAME: TextSelector,
    # Pump
    CONF_PUMP_SWITCH: lambda: _entity(["switch", "input_boolean"]),
    CONF_PUMP_RUNNING_ENTITY: lambda: _entity([*ON_OFF_DOMAINS, "sensor"]),
    CONF_PUMP_POWER_THRESHOLD: lambda: _number(1, 5000, 1, UnitOfPower.WATT),
    CONF_WATER_TEMPERATURE_SENSOR: lambda: _entity("sensor"),
    CONF_MANAGE_SWITCH: lambda: _entity(["switch", "input_boolean"]),
    CONF_PLAN_SENSOR: lambda: _entity("sensor"),
    # Dosing controller
    CONF_PH_SENSOR: lambda: _entity("sensor"),
    CONF_ORP_SENSOR: lambda: _entity("sensor"),
    CONF_ACID_COUNTER: lambda: _entity("sensor"),
    CONF_CHLORINE_COUNTER: lambda: _entity("sensor"),
    CONF_ACID_PUMP_STATE: lambda: _entity(ON_OFF_DOMAINS),
    CONF_CHLORINE_PUMP_STATE: lambda: _entity(ON_OFF_DOMAINS),
    CONF_ACID_DOSE_ACTION: TextSelector,
    CONF_ACID_STOP_ACTION: TextSelector,
    CONF_CHLORINE_DOSE_ACTION: TextSelector,
    CONF_CHLORINE_STOP_ACTION: TextSelector,
    CONF_PH_CALIBRATION_BUTTONS: lambda: _entity("button", multiple=True),
    CONF_ORP_CALIBRATION_BUTTONS: lambda: _entity("button", multiple=True),
    # Environment
    CONF_SECONDARY_PH_SENSOR: lambda: _entity("sensor"),
    CONF_SECONDARY_ORP_SENSOR: lambda: _entity("sensor"),
    CONF_SECONDARY_CHLORINE_SENSOR: lambda: _entity("sensor"),
    CONF_SECONDARY_TEMPERATURE_SENSOR: lambda: _entity("sensor"),
    CONF_AIR_TEMPERATURE_SENSOR: lambda: _entity("sensor"),
    CONF_UV_SENSOR: lambda: _entity("sensor"),
    CONF_RAIN_SENSOR: lambda: _entity(["sensor", "binary_sensor"]),
    CONF_BATHERS_ENTITY: lambda: _entity(ON_OFF_DOMAINS),
    CONF_OCCUPANCY_ENTITY: lambda: _entity(ON_OFF_DOMAINS),
    CONF_WEATHER_ENTITY: lambda: _entity("weather"),
    CONF_NOTIFY_SERVICE: TextSelector,
    # Filtration
    CONF_TEMPERATURE_MIN_RUN: lambda: _number(0, 120, 1, MINUTES),
    CONF_TEMPERATURE_MAX_AGE: lambda: _number(1, 240, 1, HOURS),
    CONF_DIVISOR: lambda: _number(1, 5, 0.1),
    CONF_MIN_HOURS: lambda: _number(0, 24, 0.5, HOURS),
    CONF_MAX_HOURS: lambda: _number(0.5, 24, 0.5, HOURS),
    CONF_WINTER_TEMPERATURE: lambda: _number(0, 25, 0.5, CELSIUS),
    CONF_WINTER_HOURS: lambda: _number(0, 24, 0.5, HOURS),
    CONF_SOLAR_EXTRA_HOURS: lambda: _number(0, 12, 0.5, HOURS),
    CONF_FALLBACK_HOURS: lambda: _number(0, 24, 0.5, HOURS),
    CONF_AWAY_HOURS: lambda: _number(0, 24, 0.5, HOURS),
    CONF_RECALC_DELTA: lambda: _number(0.5, 10, 0.5, CELSIUS),
    CONF_DAY_START: TimeSelector,
    CONF_DEADLINE: TimeSelector,
    # Bottles
    CONF_ACID_CAPACITY: lambda: _number(0.5, 1000, 0.5, UnitOfVolume.LITERS),
    CONF_CHLORINE_CAPACITY: lambda: _number(0.5, 1000, 0.5, UnitOfVolume.LITERS),
    CONF_ACID_CONCENTRATION: lambda: _number(0, 100, 0.1, PERCENTAGE),
    CONF_CHLORINE_CONCENTRATION: lambda: _number(0, 100, 0.1, PERCENTAGE),
    CONF_ACID_INITIAL_CONSUMED: lambda: _number(0, 1000000, 1, MILLILITERS),
    CONF_CHLORINE_INITIAL_CONSUMED: lambda: _number(0, 1000000, 1, MILLILITERS),
    CONF_BOTTLE_LOW_PERCENT: lambda: _number(0, 90, 1, PERCENTAGE),
    CONF_BOTTLE_LOW_DAYS: lambda: _number(0, 90, 1, UnitOfTime.DAYS),
}

REQUIRED_FIELDS = {CONF_NAME, CONF_PUMP_SWITCH, CONF_WATER_TEMPERATURE_SENSOR}

STEP_PUMP = (
    CONF_PUMP_SWITCH,
    CONF_PUMP_RUNNING_ENTITY,
    CONF_PUMP_POWER_THRESHOLD,
    CONF_WATER_TEMPERATURE_SENSOR,
    CONF_MANAGE_SWITCH,
    CONF_PLAN_SENSOR,
)
STEP_CONTROLLER = (
    CONF_PH_SENSOR,
    CONF_ORP_SENSOR,
    CONF_ACID_COUNTER,
    CONF_CHLORINE_COUNTER,
    CONF_ACID_PUMP_STATE,
    CONF_CHLORINE_PUMP_STATE,
    CONF_ACID_DOSE_ACTION,
    CONF_ACID_STOP_ACTION,
    CONF_CHLORINE_DOSE_ACTION,
    CONF_CHLORINE_STOP_ACTION,
    CONF_PH_CALIBRATION_BUTTONS,
    CONF_ORP_CALIBRATION_BUTTONS,
)
STEP_ENVIRONMENT = (
    CONF_SECONDARY_PH_SENSOR,
    CONF_SECONDARY_ORP_SENSOR,
    CONF_SECONDARY_CHLORINE_SENSOR,
    CONF_SECONDARY_TEMPERATURE_SENSOR,
    CONF_AIR_TEMPERATURE_SENSOR,
    CONF_UV_SENSOR,
    CONF_RAIN_SENSOR,
    CONF_BATHERS_ENTITY,
    CONF_OCCUPANCY_ENTITY,
    CONF_WEATHER_ENTITY,
    CONF_NOTIFY_SERVICE,
)
STEP_FILTRATION = (
    CONF_TEMPERATURE_MIN_RUN,
    CONF_TEMPERATURE_MAX_AGE,
    CONF_DIVISOR,
    CONF_MIN_HOURS,
    CONF_MAX_HOURS,
    CONF_WINTER_TEMPERATURE,
    CONF_WINTER_HOURS,
    CONF_SOLAR_EXTRA_HOURS,
    CONF_FALLBACK_HOURS,
    CONF_AWAY_HOURS,
    CONF_RECALC_DELTA,
    CONF_DAY_START,
    CONF_DEADLINE,
)
STEP_BOTTLES = (
    CONF_ACID_CAPACITY,
    CONF_ACID_CONCENTRATION,
    CONF_CHLORINE_CAPACITY,
    CONF_CHLORINE_CONCENTRATION,
    CONF_BOTTLE_LOW_PERCENT,
    CONF_BOTTLE_LOW_DAYS,
)
STEP_BOTTLES_INITIAL = (
    CONF_ACID_CAPACITY,
    CONF_ACID_INITIAL_CONSUMED,
    CONF_ACID_CONCENTRATION,
    CONF_CHLORINE_CAPACITY,
    CONF_CHLORINE_INITIAL_CONSUMED,
    CONF_CHLORINE_CONCENTRATION,
)

# Steps of the options flow, in the order of the menu.
OPTIONS_STEPS: dict[str, tuple[str, ...]] = {
    "pump": STEP_PUMP,
    "controller": STEP_CONTROLLER,
    "environment": STEP_ENVIRONMENT,
    "filtration": STEP_FILTRATION,
    "bottles": STEP_BOTTLES,
}


def build_schema(keys: tuple[str, ...], current: dict[str, Any]) -> vol.Schema:
    """Schema of a step with the current values as suggestions."""
    schema: dict[Any, Any] = {}
    for key in keys:
        value = current.get(key)
        description = {"suggested_value": value} if value is not None else None
        marker = vol.Required if key in REQUIRED_FIELDS else vol.Optional
        schema[marker(key, description=description)] = FIELDS[key]()
    return vol.Schema(schema)


def step_values(keys: tuple[str, ...], user_input: dict[str, Any]) -> dict[str, Any]:
    """Values of a step; a field left empty is stored as None or its default."""
    values: dict[str, Any] = {}
    for key in keys:
        value = user_input.get(key)
        if isinstance(value, str):
            value = value.strip() or None
        if value is None and DEFAULT_PARAMETERS.get(key) is not None:
            value = DEFAULT_PARAMETERS[key]
        values[key] = value
    return values


def suggested_sources(hass: HomeAssistant) -> dict[str, Any]:
    """Suggest the usual entities and actions of the controller if they exist."""
    suggestions: dict[str, Any] = {}
    for key, entity_id in SUGGESTED_ENTITIES.items():
        if hass.states.get(entity_id) is not None:
            suggestions[key] = entity_id
    for key, action in SUGGESTED_ACTIONS.items():
        domain, name = action.split(".", 1)
        if hass.services.has_service(domain, name):
            suggestions[key] = action
    return suggestions


def validate(keys: tuple[str, ...], values: dict[str, Any]) -> dict[str, str]:
    """Check the values of a step."""
    errors: dict[str, str] = {}
    for key in keys:
        value = values.get(key)
        if key.endswith("_action") and value and "." not in value:
            errors[key] = "invalid_action"
        if key == CONF_NOTIFY_SERVICE and value and "." not in value:
            errors[key] = "invalid_action"
    if (
        CONF_MIN_HOURS in keys
        and values[CONF_MIN_HOURS] is not None
        and values[CONF_MAX_HOURS] is not None
        and values[CONF_MIN_HOURS] > values[CONF_MAX_HOURS]
    ):
        errors[CONF_MAX_HOURS] = "min_above_max"
    return errors


class PoolWiseConfigFlow(ConfigFlow, domain=DOMAIN):
    """Config flow: name, pump, dosing controller, environment and bottles."""

    VERSION = CONFIG_ENTRY_VERSION
    MINOR_VERSION = CONFIG_ENTRY_MINOR_VERSION

    def __init__(self) -> None:
        """Initialise."""
        self._name = DEFAULT_NAME
        self._options: dict[str, Any] = {}

    async def _async_step(
        self,
        step_id: str,
        keys: tuple[str, ...],
        user_input: dict[str, Any] | None,
        suggestions: dict[str, Any],
    ) -> tuple[ConfigFlowResult | None, dict[str, Any] | None]:
        """Show a step, or return its validated values."""
        errors: dict[str, str] = {}
        if user_input is not None:
            values = step_values(keys, user_input)
            errors = validate(keys, values)
            if not errors:
                return None, values
            suggestions = {**suggestions, **user_input}
        form = self.async_show_form(
            step_id=step_id,
            data_schema=build_schema(keys, suggestions),
            errors=errors,
        )
        return form, None

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Name and filtration pump."""
        keys = (CONF_NAME, *STEP_PUMP)
        suggestions = {
            **DEFAULT_PARAMETERS,
            CONF_NAME: DEFAULT_NAME,
            **suggested_sources(self.hass),
        }
        form, values = await self._async_step("user", keys, user_input, suggestions)
        if values is None:
            assert form is not None
            return form
        self._name = values.pop(CONF_NAME) or DEFAULT_NAME
        self._options.update(values)
        return await self.async_step_controller()

    async def async_step_controller(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Entities and actions of the dosing controller."""
        form, values = await self._async_step(
            "controller", STEP_CONTROLLER, user_input, suggested_sources(self.hass)
        )
        if values is None:
            assert form is not None
            return form
        self._options.update(values)
        return await self.async_step_environment()

    async def async_step_environment(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Optional inputs of the environment."""
        form, values = await self._async_step(
            "environment", STEP_ENVIRONMENT, user_input, suggested_sources(self.hass)
        )
        if values is None:
            assert form is not None
            return form
        self._options.update(values)
        return await self.async_step_bottles()

    async def async_step_bottles(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Bottles, with what has already been used of the current ones."""
        form, values = await self._async_step(
            "bottles", STEP_BOTTLES_INITIAL, user_input, dict(DEFAULT_PARAMETERS)
        )
        if values is None:
            assert form is not None
            return form
        self._options.update(values)
        return self.async_create_entry(
            title=self._name,
            data={CONF_NAME: self._name},
            options={**DEFAULT_PARAMETERS, **self._options},
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> PoolWiseOptionsFlow:
        """Return the options flow."""
        return PoolWiseOptionsFlow()


class PoolWiseOptionsFlow(OptionsFlowWithReload):
    """Options by section; the entry reloads when one is saved."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Menu of the sections."""
        return self.async_show_menu(
            step_id="init", menu_options=list(self._menu_options())
        )

    def _menu_options(self) -> tuple[str, ...]:
        return tuple(OPTIONS_STEPS)

    async def _async_section(
        self, step_id: str, user_input: dict[str, Any] | None
    ) -> ConfigFlowResult:
        keys = OPTIONS_STEPS[step_id]
        current = {**DEFAULT_PARAMETERS, **self.config_entry.options}
        errors: dict[str, str] = {}
        if user_input is not None:
            values = step_values(keys, user_input)
            errors = validate(keys, values)
            if not errors:
                return self.async_create_entry(
                    data={**self.config_entry.options, **values}
                )
            current = {**current, **user_input}
        return self.async_show_form(
            step_id=step_id, data_schema=build_schema(keys, current), errors=errors
        )

    async def async_step_pump(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Filtration pump."""
        return await self._async_section("pump", user_input)

    async def async_step_controller(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Dosing controller."""
        return await self._async_section("controller", user_input)

    async def async_step_environment(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Environment."""
        return await self._async_section("environment", user_input)

    async def async_step_filtration(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Filtration hours."""
        return await self._async_section("filtration", user_input)

    async def async_step_bottles(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Bottles."""
        return await self._async_section("bottles", user_input)
