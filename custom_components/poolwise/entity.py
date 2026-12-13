"""Base entity of PoolWise."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import CONFIGURATION_URL, DOMAIN, MANUFACTURER, MODEL
from .coordinator import PoolWiseCoordinator

DEVICE_MAIN = "main"
DEVICE_ACID_TANK = "acid_tank"
DEVICE_CHLORINE_TANK = "chlorine_tank"
DEVICE_PH_PROBE = "ph_probe"
DEVICE_ORP_PROBE = "orp_probe"

TANK_DEVICES = {"acid": DEVICE_ACID_TANK, "chlorine": DEVICE_CHLORINE_TANK}
PROBE_DEVICES = {"ph": DEVICE_PH_PROBE, "orp": DEVICE_ORP_PROBE}


def poolwise_entity_id(platform: str, object_id: str) -> str:
    """Return the entity ID PoolWise gives an entity (``sensor.poolwise_x``)."""
    return f"{platform}.{DOMAIN}_{object_id}"


def device_info(coordinator: PoolWiseCoordinator, device: str) -> DeviceInfo:
    """Device an entity belongs to: the pool, or one of its probes and bottles."""
    entry = coordinator.config_entry
    if device == DEVICE_MAIN:
        return DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=entry.title,
            entry_type=DeviceEntryType.SERVICE,
            manufacturer=MANUFACTURER,
            model=MODEL,
            sw_version=coordinator.sw_version,
            configuration_url=CONFIGURATION_URL,
        )
    return DeviceInfo(
        identifiers={(DOMAIN, f"{entry.entry_id}_{device}")},
        translation_key=device,
        entry_type=DeviceEntryType.SERVICE,
        manufacturer=MANUFACTURER,
        model=MODEL,
    )


class PoolWiseEntity(CoordinatorEntity[PoolWiseCoordinator]):
    """Entity of a PoolWise config entry.

    The entity ID is fixed to ``<platform>.poolwise_<key>`` so it does not
    depend on the language, the device name or its area. Users can still
    rename it.
    """

    _attr_has_entity_name = True
    _platform: str = ""

    def __init__(
        self, coordinator: PoolWiseCoordinator, key: str, device: str = DEVICE_MAIN
    ) -> None:
        """Initialise the entity."""
        super().__init__(coordinator)
        entry = coordinator.config_entry
        self._key = key
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_translation_key = key
        if self._platform:
            self.entity_id = poolwise_entity_id(self._platform, key)
        self._attr_device_info = device_info(coordinator, device)

    @property
    def suggested_object_id(self) -> str | None:
        """Return an English object ID, whatever the Home Assistant language."""
        return f"{DOMAIN}_{self._key}"
