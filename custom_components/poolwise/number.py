"""Numbers of PoolWise: settings changed from the dashboard."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from homeassistant.components.number import (
    NumberDeviceClass,
    NumberEntity,
    NumberEntityDescription,
    NumberMode,
)
from homeassistant.const import (
    CONCENTRATION_PARTS_PER_MILLION,
    EntityCategory,
    UnitOfElectricPotential,
    UnitOfTime,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import SETTING_BOOST_DURATION, SETTING_FORCED_DAYS, SETTING_FORCED_HOURS
from .coordinator import PoolWiseConfigEntry, PoolWiseCoordinator
from .entity import DEVICE_MAIN, DEVICE_ORP_PROBE, DEVICE_PH_PROBE, PoolWiseEntity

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
    # Manual filtration mode: the hours a day and, for "N days", how many.
    PoolWiseNumberDescription(
        key="forced_hours",
        setting=SETTING_FORCED_HOURS,
        device_class=NumberDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.HOURS,
        native_min_value=0,
        native_max_value=24,
        native_step=0.5,
        mode=NumberMode.BOX,
        entity_category=EntityCategory.CONFIG,
    ),
    PoolWiseNumberDescription(
        key="forced_days",
        setting=SETTING_FORCED_DAYS,
        native_unit_of_measurement=UnitOfTime.DAYS,
        native_min_value=1,
        native_max_value=60,
        native_step=1,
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
    async_add_entities(
        [
            *(PoolWiseSettingNumber(coordinator, d) for d in NUMBERS),
            *(PoolWiseReferenceNumber(coordinator, d) for d in REFERENCES),
        ]
    )


@dataclass(frozen=True, kw_only=True)
class PoolWiseReferenceDescription(NumberEntityDescription):
    """Describe a number that takes a manual reference reading."""

    reference: str
    device: str = DEVICE_MAIN


REFERENCES: tuple[PoolWiseReferenceDescription, ...] = (
    PoolWiseReferenceDescription(
        key="reference_ph",
        reference="ph",
        device=DEVICE_PH_PROBE,
        native_min_value=6.0,
        native_max_value=9.0,
        native_step=0.01,
        mode=NumberMode.BOX,
        entity_category=EntityCategory.CONFIG,
    ),
    PoolWiseReferenceDescription(
        key="reference_orp",
        reference="orp",
        device=DEVICE_ORP_PROBE,
        native_unit_of_measurement=UnitOfElectricPotential.MILLIVOLT,
        native_min_value=150,
        native_max_value=950,
        native_step=1,
        mode=NumberMode.BOX,
        entity_category=EntityCategory.CONFIG,
    ),
    PoolWiseReferenceDescription(
        key="reference_total_alkalinity",
        reference="total_alkalinity",
        native_unit_of_measurement=CONCENTRATION_PARTS_PER_MILLION,
        native_min_value=0,
        native_max_value=500,
        native_step=1,
        mode=NumberMode.BOX,
        entity_category=EntityCategory.CONFIG,
    ),
    PoolWiseReferenceDescription(
        key="reference_cyanuric_acid",
        reference="cyanuric_acid",
        native_unit_of_measurement=CONCENTRATION_PARTS_PER_MILLION,
        native_min_value=0,
        native_max_value=300,
        native_step=1,
        mode=NumberMode.BOX,
        entity_category=EntityCategory.CONFIG,
    ),
    PoolWiseReferenceDescription(
        key="reference_free_chlorine",
        reference="free_chlorine",
        device=DEVICE_ORP_PROBE,
        native_unit_of_measurement=CONCENTRATION_PARTS_PER_MILLION,
        native_min_value=0,
        native_max_value=20,
        native_step=0.05,
        mode=NumberMode.BOX,
        entity_category=EntityCategory.CONFIG,
    ),
    PoolWiseReferenceDescription(
        key="reference_calcium_hardness",
        reference="calcium_hardness",
        native_unit_of_measurement=CONCENTRATION_PARTS_PER_MILLION,
        native_min_value=0,
        native_max_value=1500,
        native_step=1,
        mode=NumberMode.BOX,
        entity_category=EntityCategory.CONFIG,
    ),
    PoolWiseReferenceDescription(
        key="reference_tds",
        reference="tds",
        native_unit_of_measurement=CONCENTRATION_PARTS_PER_MILLION,
        native_min_value=0,
        native_max_value=10000,
        native_step=10,
        mode=NumberMode.BOX,
        entity_category=EntityCategory.CONFIG,
    ),
)


class PoolWiseReferenceNumber(PoolWiseEntity, NumberEntity):
    """Number in which a reading of a test kit or photometer is entered."""

    _platform = "number"
    entity_description: PoolWiseReferenceDescription

    def __init__(
        self,
        coordinator: PoolWiseCoordinator,
        description: PoolWiseReferenceDescription,
    ) -> None:
        """Initialise."""
        super().__init__(coordinator, description.key, description.device)
        self.entity_description = description

    @property
    def native_value(self) -> float | None:
        """Return the last reading entered."""
        reference = self.coordinator.probes.references.get(
            self.entity_description.reference
        )
        return None if reference is None else reference["value"]

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """Return when it was entered."""
        reference = self.coordinator.probes.references.get(
            self.entity_description.reference
        )
        return {"measured_at": reference["at"] if reference else None}

    async def async_set_native_value(self, value: float) -> None:
        """Take a new reference reading."""
        await self.coordinator.async_reference(
            {self.entity_description.reference: value}
        )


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
