"""Numbers of PoolWise: settings changed from the dashboard."""

from __future__ import annotations

from dataclasses import dataclass

from homeassistant.components.number import (
    NumberDeviceClass,
    NumberEntity,
    NumberEntityDescription,
    NumberMode,
)
from homeassistant.const import EntityCategory, UnitOfTime
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import SETTING_BOOST_DURATION
from .coordinator import PoolWiseConfigEntry, PoolWiseCoordinator
from .entity import DEVICE_MAIN, PoolWiseEntity

PARALLEL_UPDATES = 0


@dataclass(frozen=True, kw_only=True)
class PoolWiseNumberDescription(NumberEntityDescription):
    """Describe a number bound to a live setting."""

    setting: str
    device: str = DEVICE_MAIN


NUMBERS: tuple[PoolWiseNumberDescription, ...] = (
    PoolWiseNumberDescription(
        key="boost_duration",
        setting=SETTING_BOOST_DURATION,
        device_class=NumberDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.HOURS,
        native_min_value=0.5,
        native_max_value=24,
        native_step=0.5,
        mode=NumberMode.BOX,
        entity_category=EntityCategory.CONFIG,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: PoolWiseConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the numbers."""
    coordinator = entry.runtime_data
    async_add_entities(PoolWiseSettingNumber(coordinator, d) for d in NUMBERS)


class PoolWiseSettingNumber(PoolWiseEntity, NumberEntity):
    """Number that edits a live setting."""

    _platform = "number"
    entity_description: PoolWiseNumberDescription

    def __init__(
        self, coordinator: PoolWiseCoordinator, description: PoolWiseNumberDescription
    ) -> None:
        """Initialise."""
        super().__init__(coordinator, description.key, description.device)
        self.entity_description = description

    @property
    def native_value(self) -> float | None:
        """Return the setting."""
        return self.coordinator.live.get(self.entity_description.setting)

    async def async_set_native_value(self, value: float) -> None:
        """Change the setting."""
        self.coordinator.set_live(self.entity_description.setting, value)
