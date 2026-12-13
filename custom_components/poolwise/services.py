"""Actions (services) of PoolWise."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant, ServiceCall, callback
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv
import voluptuous as vol

from .const import (
    ATTR_CONFIG_ENTRY_ID,
    ATTR_CONSUMED,
    ATTR_DURATION,
    ATTR_FREE_CHLORINE,
    ATTR_IMPORT_HISTORY,
    ATTR_KIND,
    ATTR_ORP,
    ATTR_PH,
    ATTR_PROBE,
    ATTR_PRODUCT,
    ATTR_VOLUME,
    DOMAIN,
    PROBES,
    PRODUCTS,
    SERVICE_BOOST,
    SERVICE_CANCEL_BOOST,
    SERVICE_DOSE,
    SERVICE_LOG_CALIBRATION,
    SERVICE_NEW_BOTTLE,
    SERVICE_NEW_PROBE,
    SERVICE_REFERENCE_READING,
    SERVICE_RESET_LEARNING,
    SETTING_BOOST_DURATION,
)
from .coordinator import PoolWiseCoordinator
from .model.probes import CALIBRATION_KINDS, CALIBRATION_MANUAL

ENTRY_SCHEMA = {vol.Optional(ATTR_CONFIG_ENTRY_ID): cv.string}

BOOST_SCHEMA = vol.Schema(
    {
        **ENTRY_SCHEMA,
        vol.Optional(ATTR_DURATION): vol.All(
            vol.Coerce(float), vol.Range(min=0.1, max=24)
        ),
    }
)
CANCEL_BOOST_SCHEMA = vol.Schema(ENTRY_SCHEMA)
NEW_BOTTLE_SCHEMA = vol.Schema(
    {
        **ENTRY_SCHEMA,
        vol.Required(ATTR_PRODUCT): vol.In(PRODUCTS),
        vol.Optional(ATTR_CONSUMED, default=0): vol.All(
            vol.Coerce(float), vol.Range(min=0)
        ),
    }
)


DOSE_SCHEMA = vol.Schema(
    {
        **ENTRY_SCHEMA,
        vol.Required(ATTR_PRODUCT): vol.In(PRODUCTS),
        vol.Required(ATTR_VOLUME): vol.All(vol.Coerce(float), vol.Range(min=1)),
    }
)


REFERENCE_SCHEMA = vol.Schema(
    {
        **ENTRY_SCHEMA,
        vol.Optional(ATTR_PH): vol.All(vol.Coerce(float), vol.Range(min=0, max=14)),
        vol.Optional(ATTR_ORP): vol.All(
            vol.Coerce(float), vol.Range(min=-500, max=1500)
        ),
        vol.Optional(ATTR_FREE_CHLORINE): vol.All(
            vol.Coerce(float), vol.Range(min=0, max=50)
        ),
    }
)
RESET_LEARNING_SCHEMA = vol.Schema(
    {**ENTRY_SCHEMA, vol.Optional(ATTR_IMPORT_HISTORY, default=False): cv.boolean}
)
PROBE_SCHEMA = vol.Schema({**ENTRY_SCHEMA, vol.Required(ATTR_PROBE): vol.In(PROBES)})
LOG_CALIBRATION_SCHEMA = PROBE_SCHEMA.extend(
    {vol.Optional(ATTR_KIND, default=CALIBRATION_MANUAL): vol.In(CALIBRATION_KINDS)}
)


@callback
def async_get_coordinator(
    hass: HomeAssistant, call: ServiceCall
) -> PoolWiseCoordinator:
    """Return the coordinator a call is for: the given entry, or the only one."""
    entries = [
        entry
        for entry in hass.config_entries.async_entries(DOMAIN)
        if entry.state is ConfigEntryState.LOADED
    ]
    entry_id = call.data.get(ATTR_CONFIG_ENTRY_ID)
    if entry_id:
        for entry in entries:
            if entry.entry_id == entry_id:
                return entry.runtime_data
        raise ServiceValidationError(
            translation_domain=DOMAIN,
            translation_key="entry_not_found",
            translation_placeholders={"entry_id": entry_id},
        )
    if len(entries) == 1:
        return entries[0].runtime_data
    raise ServiceValidationError(
        translation_domain=DOMAIN,
        translation_key="entry_not_loaded" if not entries else "entry_required",
    )


@callback
def async_setup_services(hass: HomeAssistant) -> None:
    """Register the actions."""

    async def _boost(call: ServiceCall) -> None:
        coordinator = async_get_coordinator(hass, call)
        hours = call.data.get(ATTR_DURATION) or float(
            coordinator.live[SETTING_BOOST_DURATION]
        )
        await coordinator.boost.async_start(float(hours))

    async def _cancel_boost(call: ServiceCall) -> None:
        await async_get_coordinator(hass, call).boost.async_finish()

    async def _new_bottle(call: ServiceCall) -> None:
        await async_get_coordinator(hass, call).async_new_bottle(
            call.data[ATTR_PRODUCT], float(call.data[ATTR_CONSUMED])
        )

    async def _dose(call: ServiceCall) -> None:
        await async_get_coordinator(hass, call).dosing.async_manual_dose(
            call.data[ATTR_PRODUCT], float(call.data[ATTR_VOLUME])
        )

    async def _reference(call: ServiceCall) -> None:
        readings = {
            key: float(call.data[key])
            for key in (ATTR_PH, ATTR_ORP, ATTR_FREE_CHLORINE)
            if call.data.get(key) is not None
        }
        if not readings:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="reference_empty"
            )
        await async_get_coordinator(hass, call).async_reference(readings)

    async def _log_calibration(call: ServiceCall) -> None:
        await async_get_coordinator(hass, call).async_log_calibration(
            call.data[ATTR_PROBE], call.data[ATTR_KIND]
        )

    async def _reset_learning(call: ServiceCall) -> None:
        await async_get_coordinator(hass, call).async_reset_learning(
            bool(call.data[ATTR_IMPORT_HISTORY])
        )

    async def _new_probe(call: ServiceCall) -> None:
        await async_get_coordinator(hass, call).async_new_probe(call.data[ATTR_PROBE])

    hass.services.async_register(
        DOMAIN, SERVICE_REFERENCE_READING, _reference, REFERENCE_SCHEMA
    )
    hass.services.async_register(
        DOMAIN, SERVICE_LOG_CALIBRATION, _log_calibration, LOG_CALIBRATION_SCHEMA
    )
    hass.services.async_register(DOMAIN, SERVICE_NEW_PROBE, _new_probe, PROBE_SCHEMA)
    hass.services.async_register(
        DOMAIN, SERVICE_RESET_LEARNING, _reset_learning, RESET_LEARNING_SCHEMA
    )
    hass.services.async_register(DOMAIN, SERVICE_DOSE, _dose, DOSE_SCHEMA)
    hass.services.async_register(DOMAIN, SERVICE_BOOST, _boost, BOOST_SCHEMA)
    hass.services.async_register(
        DOMAIN, SERVICE_CANCEL_BOOST, _cancel_boost, CANCEL_BOOST_SCHEMA
    )
    hass.services.async_register(
        DOMAIN, SERVICE_NEW_BOTTLE, _new_bottle, NEW_BOTTLE_SCHEMA
    )
