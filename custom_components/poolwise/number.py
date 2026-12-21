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
    EntityCategory,
    UnitOfElectricPotential,
    UnitOfTime,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import (
    COST_PRODUCTS,
    PARTS_PER_MILLION,
    SETTING_BOOST_DURATION,
    SETTING_FORCED_DAYS,
    SETTING_FORCED_HOURS,
    SETTING_PACKAGE,
    SETTING_PRICE,
)
from .coordinator import PoolWiseConfigEntry, PoolWiseCoordinator
from .entity import DEVICE_MAIN, DEVICE_ORP_PROBE, DEVICE_PH_PROBE, PoolWiseEntity

PARALLEL_UPDATES = 0


@dataclass(frozen=True, kw_only=True)
class PoolWiseNumberDescription(NumberEntityDescription):
    """Describe a number bound to a live setting."""

    setting: str
    device: str = DEVICE_MAIN
    product: str | None = None  # for the price and the size of its package
    package: bool = False  # the size of the package, not its price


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


def _price_numbers() -> tuple[PoolWiseNumberDescription, ...]:
    """Price and size of the package of every product that costs money."""
    return tuple(
        description
        for product in COST_PRODUCTS
        for description in (
            PoolWiseNumberDescription(
                key=SETTING_PRICE[product],
                setting=SETTING_PRICE[product],
                product=product,
                native_min_value=0,
                native_max_value=1000,
                native_step=0.01,
                mode=NumberMode.BOX,
                entity_category=EntityCategory.CONFIG,
            ),
            PoolWiseNumberDescription(
                key=SETTING_PACKAGE[product],
                setting=SETTING_PACKAGE[product],
                product=product,
                package=True,
                native_min_value=0.1 if product != "tablets" else 1,
                native_max_value=1000,
                native_step=0.1 if product != "tablets" else 1,
                mode=NumberMode.BOX,
                entity_category=EntityCategory.CONFIG,
            ),
        )
    )


PRICE_NUMBERS = _price_numbers()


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
            *(PoolWisePriceNumber(coordinator, d) for d in PRICE_NUMBERS),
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
        native_unit_of_measurement=PARTS_PER_MILLION,
        native_min_value=0,
        native_max_value=500,
        native_step=1,
        mode=NumberMode.BOX,
        entity_category=EntityCategory.CONFIG,
    ),
    PoolWiseReferenceDescription(
        key="reference_cyanuric_acid",
        reference="cyanuric_acid",
        native_unit_of_measurement=PARTS_PER_MILLION,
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
        native_unit_of_measurement=PARTS_PER_MILLION,
        native_min_value=0,
        native_max_value=20,
        native_step=0.05,
        mode=NumberMode.BOX,
        entity_category=EntityCategory.CONFIG,
    ),
    PoolWiseReferenceDescription(
        key="reference_calcium_hardness",
        reference="calcium_hardness",
        native_unit_of_measurement=PARTS_PER_MILLION,
        native_min_value=0,
        native_max_value=1500,
        native_step=1,
        mode=NumberMode.BOX,
        entity_category=EntityCategory.CONFIG,
    ),
    PoolWiseReferenceDescription(
        key="reference_tds",
        reference="tds",
        native_unit_of_measurement=PARTS_PER_MILLION,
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


class PoolWisePriceNumber(PoolWiseSettingNumber):
    """Price of a package of a product, or the size of that package.

    The price is in the currency of Home Assistant; the size in litres,
    kilograms or tablets, as the product is sold. The price of one unit is
    worked out from both and shown in the attributes.
    """

    @property
    def native_unit_of_measurement(self) -> str | None:
        """Return the currency, or the unit the package is measured in."""
        description = self.entity_description
        cost = self.coordinator.cost
        if not description.package:
            return cost.currency
        unit = cost.package_unit(str(description.product))
        return None if unit == "tablets" else unit

    @property
    def native_value(self) -> float | None:
        """Return the price or the size; the size defaults to the bottle."""
        description = self.entity_description
        product = str(description.product)
        if description.package:
            return self.coordinator.cost.package_size(product)
        value = self.coordinator.live.get(description.setting)
        return None if value is None else float(value)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return the price of a litre, a kilogram or a tablet."""
        return self.coordinator.cost.price_attributes(
            str(self.entity_description.product)
        )
