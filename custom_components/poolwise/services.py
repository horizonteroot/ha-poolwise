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
    ATTR_PRODUCT,
    ATTR_VOLUME,
    DOMAIN,
    PRODUCTS,
    SERVICE_BOOST,
    SERVICE_CANCEL_BOOST,
    SERVICE_DOSE,
    SERVICE_NEW_BOTTLE,
    SETTING_BOOST_DURATION,
)
from .coordinator import PoolWiseCoordinator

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

    hass.services.async_register(DOMAIN, SERVICE_DOSE, _dose, DOSE_SCHEMA)
    hass.services.async_register(DOMAIN, SERVICE_BOOST, _boost, BOOST_SCHEMA)
    hass.services.async_register(
        DOMAIN, SERVICE_CANCEL_BOOST, _cancel_boost, CANCEL_BOOST_SCHEMA
    )
    hass.services.async_register(
        DOMAIN, SERVICE_NEW_BOTTLE, _new_bottle, NEW_BOTTLE_SCHEMA
    )
