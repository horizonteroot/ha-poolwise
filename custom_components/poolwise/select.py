"""Selects of PoolWise: modes changed from the dashboard."""

from __future__ import annotations

from dataclasses import dataclass

from homeassistant.components.select import SelectEntity, SelectEntityDescription
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import (
    SETTING_ACID_MODE,
    SETTING_CHLORINE_MODE,
    SETTING_DOSE_LEARNING_MODE,
    SETTING_ENERGY_POLICY,
    SETTING_ENVIRONMENT_MODE,
    SETTING_FILTRATION_MODE,
    SETTING_FORCED_DURATION,
    SETTING_SUCTION,
)
from .coordinator import PoolWiseConfigEntry, PoolWiseCoordinator
from .entity import DEVICE_MAIN, PoolWiseEntity, unwanted_keys
from .model.auto_hours import DURATIONS
from .model.chemistry import MODES
from .model.energy_policy import POLICIES
from .model.filter_power import SUCTION_POSITIONS
from .model.pool import FILTRATION_MODES
from .model.response import LEARNING_MODES
from .smart import ENVIRONMENT_MODES

PARALLEL_UPDATES = 0


@dataclass(frozen=True, kw_only=True)
class PoolWiseSelectDescription(SelectEntityDescription):
    """Describe a select bound to a live setting."""

    setting: str
    device: str = DEVICE_MAIN


SELECTS: tuple[PoolWiseSelectDescription, ...] = (
    PoolWiseSelectDescription(
        key="suction",
        setting=SETTING_SUCTION,
        options=SUCTION_POSITIONS,
    ),
    PoolWiseSelectDescription(
        key="energy_policy",
        setting=SETTING_ENERGY_POLICY,
        options=POLICIES,
        entity_category=EntityCategory.CONFIG,
    ),
    PoolWiseSelectDescription(
        key="filtration_mode",
        setting=SETTING_FILTRATION_MODE,
        options=FILTRATION_MODES,
        entity_category=EntityCategory.CONFIG,
    ),
    PoolWiseSelectDescription(
        key="forced_duration",
        setting=SETTING_FORCED_DURATION,
        options=DURATIONS,
        entity_category=EntityCategory.CONFIG,
    ),
    PoolWiseSelectDescription(
        key="environment_mode",
        setting=SETTING_ENVIRONMENT_MODE,
        options=ENVIRONMENT_MODES,
        entity_category=EntityCategory.CONFIG,
    ),
    PoolWiseSelectDescription(
        key="dose_learning_mode",
        setting=SETTING_DOSE_LEARNING_MODE,
        options=LEARNING_MODES,
        entity_category=EntityCategory.CONFIG,
    ),
    PoolWiseSelectDescription(
        key="acid_mode",
        setting=SETTING_ACID_MODE,
        options=MODES,
        entity_category=EntityCategory.CONFIG,
    ),
    PoolWiseSelectDescription(
        key="chlorine_mode",
        setting=SETTING_CHLORINE_MODE,
        options=MODES,
        entity_category=EntityCategory.CONFIG,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: PoolWiseConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the selects."""
    coordinator = entry.runtime_data
    unwanted = unwanted_keys(coordinator)
    async_add_entities(
        PoolWiseSettingSelect(coordinator, d) for d in SELECTS if d.key not in unwanted
    )


class PoolWiseSettingSelect(PoolWiseEntity, SelectEntity):
    """Select that edits a live setting."""

    _platform = "select"
    entity_description: PoolWiseSelectDescription

    def __init__(
        self, coordinator: PoolWiseCoordinator, description: PoolWiseSelectDescription
    ) -> None:
        """Initialise."""
        super().__init__(coordinator, description.key, description.device)
        self.entity_description = description

    @property
    def current_option(self) -> str | None:
        """Return the setting."""
        if self.entity_description.setting == SETTING_SUCTION:
            # Until the user says where the valves are: the default.
            return self.coordinator.suction.position
        return self.coordinator.live.get(self.entity_description.setting)

    async def async_select_option(self, option: str) -> None:
        """Change the setting."""
        self.coordinator.set_live(self.entity_description.setting, option)
