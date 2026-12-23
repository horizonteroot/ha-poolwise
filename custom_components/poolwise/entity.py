"""Base entity of PoolWise."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import (
    CONF_FROST_PROTECTION,
    CONF_ORP_SENSOR,
    CONF_PH_SENSOR,
    CONFIGURATION_URL,
    DOMAIN,
    MANUFACTURER,
    MODEL,
    PROBE_ORP,
    PROBE_PH,
)
from .coordinator import PoolWiseCoordinator

DEVICE_MAIN = "main"
DEVICE_ACID_TANK = "acid_tank"
DEVICE_CHLORINE_TANK = "chlorine_tank"
DEVICE_PH_PROBE = "ph_probe"
DEVICE_ORP_PROBE = "orp_probe"

TANK_DEVICES = {"acid": DEVICE_ACID_TANK, "chlorine": DEVICE_CHLORINE_TANK}
PROBE_DEVICES = {"ph": DEVICE_PH_PROBE, "orp": DEVICE_ORP_PROBE}


def unwanted_keys(coordinator: PoolWiseCoordinator) -> set[str]:
    """Keys of the entities that make no sense for this installation.

    A product with no dosing pump has no pump state, no automatic dose and
    no block; one with no counter has no bottle to follow. They are not
    created, and the ones an older configuration left behind are removed.
    """
    keys: set[str] = set()
    dosing = coordinator.dosing
    for product in ("acid", "chlorine"):
        if not dosing.has_pump(product):
            keys.update(
                f"{product}_{suffix}"
                for suffix in (
                    "status",
                    "proposed_dose",
                    "dose",
                    "blocked",
                    "resume",
                    "mode",
                    "dose_suggested",
                    "accept_ratio",
                    "out_of_service",
                )
            )
        if not dosing.has_bottle(product):
            keys.update(
                f"{product}_{suffix}"
                for suffix in (
                    "remaining",
                    "remaining_percent",
                    "consumed",
                    "daily_consumption",
                    "days_remaining",
                    "bottle_low",
                    "new_bottle",
                )
            )
    if not any(dosing.has_pump(product) for product in ("acid", "chlorine")):
        keys.add("interlock_alarm")
    if not coordinator.environment.configured:
        keys.update(
            (
                "air_temperature",
                "irradiance",
                "uv_index",
                "irradiation_today",
                "forecast_24h",
                "uv_max_today",
                "air_temperature_max_today",
                "forecast_tomorrow",
                "weather_source",
                "evaporation",
                "environment_mode",
            )
        )
    if not coordinator.geometry.pump_flow:
        keys.update(("turnover_time", "turnovers_today"))
    if not coordinator.care.power_configured:
        keys.update(
            (
                "pump_power_normalised",
                "pump_power_baseline",
                "pump_power_deviation",
                "filter_saturation_hours",
                "safety_stop",
                "acknowledge_safety_stop",
            )
        )
    suction = coordinator.suction
    if not (suction.power_watched or suction.camera_active):
        keys.add("pool_cleaner")
    if not coordinator.options.get(CONF_FROST_PROTECTION):
        keys.add("frost_protection")
    for probe, sensor in ((PROBE_PH, CONF_PH_SENSOR), (PROBE_ORP, CONF_ORP_SENSOR)):
        if not coordinator.options.get(sensor):
            keys.update(
                (
                    f"{probe}_probe_decalibrated",
                    f"{probe}_acknowledge_probe",
                    f"{probe}_health",
                    f"{probe}_calibrate",
                    f"{probe}_check",
                )
            )
    if not dosing.has_pump("chlorine"):
        keys.update(("shock", "cancel_shock", "automatic_shock", "chlorine_best_time"))
    if not dosing.has_pump("acid"):
        keys.add("acid_best_time")
    return keys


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
