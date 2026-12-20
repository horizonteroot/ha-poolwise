"""Switches of PoolWise."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from homeassistant.components.switch import SwitchEntity, SwitchEntityDescription
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import (
    SETTING_ACID_OUT_OF_SERVICE,
    SETTING_CHLORINE_OUT_OF_SERVICE,
    SETTING_MANAGEMENT,
    SETTING_MANUAL_QUALITY_EXTRAS,
    SETTING_SHOCK_AUTO,
)
from .coordinator import PoolWiseConfigEntry, PoolWiseCoordinator
from .entity import DEVICE_MAIN, PoolWiseEntity, unwanted_keys

PARALLEL_UPDATES = 0


@dataclass(frozen=True, kw_only=True)
class PoolWiseSwitchDescription(SwitchEntityDescription):
    """Describe a switch bound to a live setting."""

    setting: str
    device: str = DEVICE_MAIN


SWITCHES: tuple[PoolWiseSwitchDescription, ...] = (
    PoolWiseSwitchDescription(key="automatic_management", setting=SETTING_MANAGEMENT),
    PoolWiseSwitchDescription(
        key="automatic_shock",
        setting=SETTING_SHOCK_AUTO,
        entity_category=EntityCategory.CONFIG,
    ),
    PoolWiseSwitchDescription(
        key="manual_quality_extras",
        setting=SETTING_MANUAL_QUALITY_EXTRAS,
        entity_category=EntityCategory.CONFIG,
    ),
    # A dosing pump set aside while it is repaired: nothing is dosed by it
    # and what it would have dosed is suggested by hand.
    PoolWiseSwitchDescription(
        key="acid_out_of_service",
        setting=SETTING_ACID_OUT_OF_SERVICE,
        entity_category=EntityCategory.CONFIG,
    ),
    PoolWiseSwitchDescription(
        key="chlorine_out_of_service",
        setting=SETTING_CHLORINE_OUT_OF_SERVICE,
        entity_category=EntityCategory.CONFIG,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: PoolWiseConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the switches."""
    coordinator = entry.runtime_data
    unwanted = unwanted_keys(coordinator)
    async_add_entities(
        PoolWiseSettingSwitch(coordinator, d) for d in SWITCHES if d.key not in unwanted
    )


class PoolWiseSettingSwitch(PoolWiseEntity, SwitchEntity):
    """Switch that edits a live setting."""

    _platform = "switch"
    entity_description: PoolWiseSwitchDescription

    def __init__(
        self, coordinator: PoolWiseCoordinator, description: PoolWiseSwitchDescription
    ) -> None:
        """Initialise."""
        super().__init__(coordinator, description.key, description.device)
        self.entity_description = description

    @property
    def is_on(self) -> bool:
        """Return the setting."""
        return bool(self.coordinator.live.get(self.entity_description.setting))

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Turn the setting on."""
        self.coordinator.set_live(self.entity_description.setting, True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn the setting off."""
        self.coordinator.set_live(self.entity_description.setting, False)
