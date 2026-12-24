"""PoolWise: keeps the water of a swimming pool at its best."""

from __future__ import annotations

import logging

from homeassistant.const import ATTR_UNIT_OF_MEASUREMENT, Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import (
    config_validation as cv,
    device_registry as dr,
    entity_registry as er,
)
from homeassistant.helpers.typing import ConfigType
from homeassistant.loader import async_get_integration

from .const import (
    CAPACITY_KEYS,
    CAPACITY_UNIT_KEYS,
    CONF_ACID_CONCENTRATION,
    CONF_ACID_DENSITY,
    CONF_ACID_PRODUCT_CONFIRMED,
    CONF_ACID_TYPE,
    CONF_CALIBRATION_STABLE_SECONDS,
    CONF_IRRADIANCE_SENSOR,
    CONF_PH_STABLE_TOLERANCE,
    CONF_UV_SENSOR,
    CONFIG_ENTRY_MINOR_VERSION,
    CONFIG_ENTRY_VERSION,
    DOMAIN,
    OLD_CALIBRATION_STABLE_SECONDS,
    OLD_PH_STABLE_TOLERANCE,
    PRODUCTS,
)
from .coordinator import PoolWiseConfigEntry, PoolWiseCoordinator
from .entity import unwanted_keys
from .environment import is_irradiance_unit
from .frontend import (
    async_register_frontend,
    async_serve_bundle,
    async_unregister_frontend,
)
from .model.acid import ACID_HYDROCHLORIC
from .model.products import UNIT_L
from .services import async_setup_services
from .storage import PoolWiseStore
from .websocket_api import async_register_commands

LEGACY_CAPACITY_LITRES = 20.0  # the default until 0.7.0

PLATFORMS: list[Platform] = [
    Platform.BINARY_SENSOR,
    Platform.BUTTON,
    Platform.CALENDAR,
    Platform.NUMBER,
    Platform.SELECT,
    Platform.SENSOR,
    Platform.SWITCH,
    Platform.TODO,
]

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

_LOGGER = logging.getLogger(__name__)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Register the actions (they work with any loaded entry)."""
    async_setup_services(hass)
    async_register_commands(hass)
    await async_serve_bundle(hass)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: PoolWiseConfigEntry) -> bool:
    """Set up PoolWise from a config entry."""
    coordinator = PoolWiseCoordinator(hass, entry)
    integration = await async_get_integration(hass, DOMAIN)
    coordinator.sw_version = str(integration.version) if integration.version else None
    await coordinator.async_load()
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    coordinator.async_start_listeners()

    # The models must keep running even when no entity is listening.
    entry.async_on_unload(coordinator.async_add_listener(lambda: None))

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    _async_remove_unwanted(hass, entry)
    _async_link_devices(hass, entry)
    await async_register_frontend(hass)
    if coordinator.smart.wants_history:
        # Start the pool model from what the recorder already knows.
        entry.async_create_background_task(
            hass, coordinator.smart.async_import_history(), "poolwise history import"
        )
    return True


async def async_migrate_entry(hass: HomeAssistant, entry: PoolWiseConfigEntry) -> bool:
    """Bring the options of an older version up to date."""
    if entry.version > CONFIG_ENTRY_VERSION:
        return False
    options = dict(entry.options)
    if entry.minor_version < 2:
        # 0.7.0: the irradiance has its own input. A sensor in W/m2 (or
        # lux) that was set as the "UV index" is a pyranometer: move it.
        uv_entity = options.get(CONF_UV_SENSOR)
        if uv_entity and not options.get(CONF_IRRADIANCE_SENSOR):
            unit = _unit_of(hass, uv_entity)
            if is_irradiance_unit(unit):
                options[CONF_IRRADIANCE_SENSOR] = uv_entity
                options[CONF_UV_SENSOR] = None
                _LOGGER.warning(
                    "%s was set as the UV index but measures %s: it is now the "
                    "irradiance sensor, and the UV index is left empty (it comes "
                    "from the weather entity if there is one)",
                    uv_entity,
                    unit,
                )
    if entry.minor_version < 3:
        # 0.7.1: a bottle can be sized in kg, and new installations are.
        # The ones that exist keep theirs as it was: in litres.
        for product in PRODUCTS:
            if options.get(CAPACITY_KEYS[product]) is None:
                options[CAPACITY_KEYS[product]] = LEGACY_CAPACITY_LITRES
            options.setdefault(CAPACITY_UNIT_KEYS[product], UNIT_L)
        # Nobody's product is changed. Where it is still the one PoolWise
        # came with (hydrochloric acid, nothing edited), the user is asked
        # to confirm it: a commercial pH reducer is several times weaker.
        untouched = (
            (options.get(CONF_ACID_TYPE) or ACID_HYDROCHLORIC) == ACID_HYDROCHLORIC
            and options.get(CONF_ACID_CONCENTRATION) is None
            and options.get(CONF_ACID_DENSITY) is None
        )
        options[CONF_ACID_PRODUCT_CONFIRMED] = not untouched
    if entry.minor_version < 4:
        # 0.8.14: the calibration assistant took a reading that still
        # drifted for a settled one. Where the old defaults were saved as
        # they came, the new ones take their place; a value the user chose
        # stays.
        if options.get(CONF_CALIBRATION_STABLE_SECONDS) == (
            OLD_CALIBRATION_STABLE_SECONDS
        ):
            options.pop(CONF_CALIBRATION_STABLE_SECONDS)
        if options.get(CONF_PH_STABLE_TOLERANCE) == OLD_PH_STABLE_TOLERANCE:
            options.pop(CONF_PH_STABLE_TOLERANCE)
    if entry.minor_version < CONFIG_ENTRY_MINOR_VERSION:
        hass.config_entries.async_update_entry(
            entry, options=options, minor_version=CONFIG_ENTRY_MINOR_VERSION
        )
    return True


def _unit_of(hass: HomeAssistant, entity_id: str) -> str | None:
    """Unit of an entity, from the registry or from its state."""
    registered = er.async_get(hass).async_get(entity_id)
    if registered is not None and registered.unit_of_measurement:
        return registered.unit_of_measurement
    state = hass.states.get(entity_id)
    return state.attributes.get(ATTR_UNIT_OF_MEASUREMENT) if state else None


def _async_remove_unwanted(hass: HomeAssistant, entry: PoolWiseConfigEntry) -> None:
    """Remove the entities a change of configuration left without meaning."""
    prefix = f"{entry.entry_id}_"
    unwanted = unwanted_keys(entry.runtime_data)
    entities = er.async_get(hass)
    for item in er.async_entries_for_config_entry(entities, entry.entry_id):
        if item.unique_id.removeprefix(prefix) in unwanted:
            entities.async_remove(item.entity_id)
    devices = dr.async_get(hass)
    for device in dr.async_entries_for_config_entry(devices, entry.entry_id):
        if (DOMAIN, entry.entry_id) in device.identifiers:
            continue
        if not er.async_entries_for_device(entities, device.id, True):
            devices.async_remove_device(device.id)


def _async_link_devices(hass: HomeAssistant, entry: PoolWiseConfigEntry) -> None:
    """Show the probes and the bottles as parts of the pool device."""
    registry = dr.async_get(hass)
    devices = dr.async_entries_for_config_entry(registry, entry.entry_id)
    main = next((d for d in devices if (DOMAIN, entry.entry_id) in d.identifiers), None)
    if main is None:
        return
    for device in devices:
        if device.id != main.id and device.via_device_id != main.id:
            registry.async_update_device(device.id, via_device_id=main.id)


async def async_unload_entry(hass: HomeAssistant, entry: PoolWiseConfigEntry) -> bool:
    """Unload a config entry, saving its state."""
    unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unloaded:
        await entry.runtime_data.async_save_now()
    return unloaded


async def async_remove_entry(hass: HomeAssistant, entry: PoolWiseConfigEntry) -> None:
    """Delete the saved state when the entry is removed."""
    await PoolWiseStore(hass, entry.entry_id).async_remove()
    if not hass.config_entries.async_entries(DOMAIN):
        await async_unregister_frontend(hass)
