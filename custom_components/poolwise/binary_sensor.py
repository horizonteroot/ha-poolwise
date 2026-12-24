"""Binary sensors of PoolWise."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import PROBE_ORP, PROBE_PH, PRODUCT_ACID, PRODUCT_CHLORINE
from .coordinator import PoolWiseConfigEntry, PoolWiseCoordinator
from .entity import (
    DEVICE_ACID_TANK,
    DEVICE_CHLORINE_TANK,
    DEVICE_MAIN,
    DEVICE_ORP_PROBE,
    DEVICE_PH_PROBE,
    PoolWiseEntity,
    unwanted_keys,
)

PARALLEL_UPDATES = 0


def _blocked(coordinator: PoolWiseCoordinator, product: str) -> str | None:
    """Why a product is not dosed until somebody looks at it."""
    blocked = coordinator.dosing.controller.states[product].blocked
    if blocked is None and product in coordinator.care.unconfirmed_scale:
        return "scale_unconfirmed"
    return blocked


@dataclass(frozen=True, kw_only=True)
class PoolWiseBinarySensorDescription(BinarySensorEntityDescription):
    """Describe a PoolWise binary sensor."""

    value_fn: Callable[[PoolWiseCoordinator], bool | None]
    attributes_fn: Callable[[PoolWiseCoordinator], Mapping[str, Any]] | None = None
    device: str = DEVICE_MAIN


def _low_attributes(c: PoolWiseCoordinator, product: str) -> dict[str, Any]:
    """Why the bottle is low: by percentage or by days left."""
    reason = c.bottle_low_reason(product) or {}
    return {
        "reason": reason.get("reason"),
        "threshold": reason.get("threshold"),
        "value": reason.get("value"),
    }


BINARY_SENSORS: tuple[PoolWiseBinarySensorDescription, ...] = (
    PoolWiseBinarySensorDescription(
        key="pump_running",
        device_class=BinarySensorDeviceClass.RUNNING,
        value_fn=lambda c: c.pump_running,
        attributes_fn=lambda c: {
            "since": c.pump_running_since.isoformat() if c.pump_running_since else None
        },
    ),
    PoolWiseBinarySensorDescription(
        key="urgency",
        value_fn=lambda c: c.urgency,
        attributes_fn=lambda c: c.urgency_attributes(),
    ),
    PoolWiseBinarySensorDescription(
        key="boost_active",
        device_class=BinarySensorDeviceClass.RUNNING,
        value_fn=lambda c: c.boost.active,
        attributes_fn=lambda c: c.boost.attributes(),
    ),
    PoolWiseBinarySensorDescription(
        key="interlock_alarm",
        device_class=BinarySensorDeviceClass.SAFETY,
        value_fn=lambda c: c.dosing.interlock_alarm,
        attributes_fn=lambda c: {
            "stopping": [p for p, on in c.dosing.stopping.items() if on],
            "unconfirmed": [p for p, on in c.dosing.unconfirmed.items() if on],
            "trips": c.dosing.interlock_trips,
            "last_trip": c.dosing.last_interlock,
            "all_doses": c.dosing.interlock_all,
        },
    ),
    PoolWiseBinarySensorDescription(
        key="ph_alarm",
        device_class=BinarySensorDeviceClass.PROBLEM,
        value_fn=lambda c: c.dosing.alarm(PRODUCT_ACID),
    ),
    PoolWiseBinarySensorDescription(
        key="orp_alarm",
        device_class=BinarySensorDeviceClass.PROBLEM,
        value_fn=lambda c: c.dosing.alarm(PRODUCT_CHLORINE),
    ),
    PoolWiseBinarySensorDescription(
        key="acid_blocked",
        device_class=BinarySensorDeviceClass.PROBLEM,
        value_fn=lambda c: _blocked(c, PRODUCT_ACID) is not None,
        attributes_fn=lambda c: {"reason": _blocked(c, PRODUCT_ACID)},
    ),
    PoolWiseBinarySensorDescription(
        key="chlorine_blocked",
        device_class=BinarySensorDeviceClass.PROBLEM,
        value_fn=lambda c: _blocked(c, PRODUCT_CHLORINE) is not None,
        attributes_fn=lambda c: {"reason": _blocked(c, PRODUCT_CHLORINE)},
    ),
    PoolWiseBinarySensorDescription(
        key="acid_bottle_low",
        device=DEVICE_ACID_TANK,
        device_class=BinarySensorDeviceClass.PROBLEM,
        value_fn=lambda c: c.bottle_low(PRODUCT_ACID),
        attributes_fn=lambda c: _low_attributes(c, PRODUCT_ACID),
    ),
    PoolWiseBinarySensorDescription(
        key="chlorine_bottle_low",
        device=DEVICE_CHLORINE_TANK,
        device_class=BinarySensorDeviceClass.PROBLEM,
        value_fn=lambda c: c.bottle_low(PRODUCT_CHLORINE),
        attributes_fn=lambda c: _low_attributes(c, PRODUCT_CHLORINE),
    ),
    PoolWiseBinarySensorDescription(
        key="safe_to_swim",
        value_fn=lambda c: c.care.safe_to_swim,
        attributes_fn=lambda c: c.care.swim_attributes(),
    ),
    PoolWiseBinarySensorDescription(
        key="ph_probe_decalibrated",
        device=DEVICE_PH_PROBE,
        device_class=BinarySensorDeviceClass.PROBLEM,
        value_fn=lambda c: PROBE_PH in c.care.incidents,
        attributes_fn=lambda c: c.care.probe_attributes(PROBE_PH),
    ),
    PoolWiseBinarySensorDescription(
        key="orp_probe_decalibrated",
        device=DEVICE_ORP_PROBE,
        device_class=BinarySensorDeviceClass.PROBLEM,
        value_fn=lambda c: PROBE_ORP in c.care.incidents,
        attributes_fn=lambda c: c.care.probe_attributes(PROBE_ORP),
    ),
    PoolWiseBinarySensorDescription(
        key="frost_protection",
        device_class=BinarySensorDeviceClass.COLD,
        value_fn=lambda c: c.care.frost_active,
        attributes_fn=lambda c: {"air_temperature": c.care.air_temperature()},
    ),
    PoolWiseBinarySensorDescription(
        key="safety_stop",
        device_class=BinarySensorDeviceClass.SAFETY,
        value_fn=lambda c: c.link.safety is not None,
        attributes_fn=lambda c: {
            "reason": c.link.safety,
            "stopped_by": (
                "solarsplit" if c.link.safety_status == "accepted" else "poolwise"
            ),
            **c.care.stop_attributes(),
        },
    ),
    PoolWiseBinarySensorDescription(
        key="cheap_hour",
        value_fn=lambda c: c.cost.cheap_hour(),
        attributes_fn=lambda c: {
            key: value
            for key, value in c.cost.plan().items()
            if key in ("source", "hours_to_buy", "slots", "mean_price")
        },
    ),
    PoolWiseBinarySensorDescription(
        key="weather_alert",
        device_class=BinarySensorDeviceClass.SAFETY,
        value_fn=lambda c: c.episodes.alert_on(),
        attributes_fn=lambda c: c.episodes.alert_attributes(),
    ),
    PoolWiseBinarySensorDescription(
        key="filter_needs_cleaning",
        device_class=BinarySensorDeviceClass.PROBLEM,
        value_fn=lambda c: c.care.filter_state() in ("clogged", "no_flow"),
        attributes_fn=lambda c: c.care.filter_attributes(),
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: PoolWiseConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the binary sensors."""
    coordinator = entry.runtime_data
    unwanted = unwanted_keys(coordinator)
    async_add_entities(
        PoolWiseBinarySensor(coordinator, d)
        for d in BINARY_SENSORS
        if d.key not in unwanted
    )


class PoolWiseBinarySensor(PoolWiseEntity, BinarySensorEntity):
    """Binary sensor whose value comes from the coordinator."""

    _platform = "binary_sensor"
    entity_description: PoolWiseBinarySensorDescription

    def __init__(
        self,
        coordinator: PoolWiseCoordinator,
        description: PoolWiseBinarySensorDescription,
    ) -> None:
        """Initialise."""
        super().__init__(coordinator, description.key, description.device)
        self.entity_description = description

    @property
    def is_on(self) -> bool | None:
        """Return the state."""
        return self.entity_description.value_fn(self.coordinator)

    @property
    def extra_state_attributes(self) -> Mapping[str, Any] | None:
        """Return the attributes."""
        if self.entity_description.attributes_fn is None:
            return None
        return self.entity_description.attributes_fn(self.coordinator)
