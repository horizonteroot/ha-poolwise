"""Reading the states of the source entities."""

from __future__ import annotations

import math

from homeassistant.const import (
    ATTR_UNIT_OF_MEASUREMENT,
    STATE_OFF,
    STATE_ON,
    STATE_UNAVAILABLE,
    STATE_UNKNOWN,
    UnitOfTemperature,
    UnitOfVolume,
)
from homeassistant.core import HomeAssistant, State
from homeassistant.util.unit_conversion import TemperatureConverter

INVALID_STATES = {STATE_UNAVAILABLE, STATE_UNKNOWN, "", "none", "None"}


def get_state(hass: HomeAssistant, entity_id: str | None) -> State | None:
    """Return the state of an entity, None if it is not set or not usable."""
    if not entity_id:
        return None
    state = hass.states.get(entity_id)
    if state is None or state.state in INVALID_STATES:
        return None
    return state


def parse_float(state: State | None) -> float | None:
    """Return the numeric value of a state, None if it has none."""
    if state is None:
        return None
    try:
        value = float(state.state)
    except TypeError, ValueError:
        return None
    return value if math.isfinite(value) else None


def read_float(hass: HomeAssistant, entity_id: str | None) -> float | None:
    """Return the numeric value of an entity."""
    return parse_float(get_state(hass, entity_id))


def read_temperature(hass: HomeAssistant, entity_id: str | None) -> float | None:
    """Return a temperature in °C."""
    state = get_state(hass, entity_id)
    value = parse_float(state)
    if value is None or state is None:
        return None
    if state.attributes.get(ATTR_UNIT_OF_MEASUREMENT) == UnitOfTemperature.FAHRENHEIT:
        return TemperatureConverter.convert(
            value, UnitOfTemperature.FAHRENHEIT, UnitOfTemperature.CELSIUS
        )
    return value


def read_volume_ml(hass: HomeAssistant, entity_id: str | None) -> float | None:
    """Return a volume in mL (mL is assumed when the unit is missing)."""
    state = get_state(hass, entity_id)
    value = parse_float(state)
    if value is None or state is None:
        return None
    if state.attributes.get(ATTR_UNIT_OF_MEASUREMENT) == UnitOfVolume.LITERS:
        return value * 1000.0
    return value


def read_bool(hass: HomeAssistant, entity_id: str | None) -> bool | None:
    """Return whether an on/off entity is on, None if it is not known."""
    state = get_state(hass, entity_id)
    if state is None:
        return None
    if state.state == STATE_ON:
        return True
    if state.state == STATE_OFF:
        return False
    return None


def read_running(
    hass: HomeAssistant, entity_id: str | None, power_threshold: float
) -> bool | None:
    """Whether the pump runs: an on/off entity, or a power above a threshold.

    None means the source is missing, unknown or unavailable. Callers that
    protect the injection chamber must treat None as "not running".
    """
    state = get_state(hass, entity_id)
    if state is None:
        return None
    if state.state == STATE_ON:
        return True
    if state.state == STATE_OFF:
        return False
    value = parse_float(state)
    if value is None:
        return None
    return value >= power_threshold


def read_pump_running(
    hass: HomeAssistant,
    running_entity: str | None,
    pump_switch: str | None,
    power_threshold: float,
) -> bool | None:
    """Whether the filtration pump runs, for the interlock and for everything else.

    The "pump running" source decides, but the pump switch can only say no:
    a switch that is off means no flow at once, without waiting for a power
    sensor that reports a few seconds later (or that froze on its last value).
    """
    running = read_running(hass, running_entity, power_threshold)
    if (
        pump_switch
        and pump_switch != running_entity
        and read_bool(hass, pump_switch) is False
    ):
        return False
    return running
