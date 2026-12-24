"""Buttons of PoolWise."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass

from homeassistant.components.button import ButtonEntity, ButtonEntityDescription
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .boost import END_BUTTON, START_BUTTON
from .calibration import MODE_CHECK
from .cleaning import MODE_BACKWASH, MODE_VACUUM, MODE_WASTE
from .const import (
    PROBE_ORP,
    PROBE_PH,
    PRODUCT_ACID,
    PRODUCT_CHLORINE,
    SETTING_BOOST_DURATION,
)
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


@dataclass(frozen=True, kw_only=True)
class PoolWiseButtonDescription(ButtonEntityDescription):
    """Describe a PoolWise button."""

    press_fn: Callable[[PoolWiseCoordinator], Awaitable[None]]
    device: str = DEVICE_MAIN


BUTTONS: tuple[PoolWiseButtonDescription, ...] = (
    PoolWiseButtonDescription(
        key="boost",
        press_fn=lambda c: c.boost.async_start(
            float(c.live[SETTING_BOOST_DURATION]), START_BUTTON
        ),
    ),
    PoolWiseButtonDescription(
        key="cancel_boost",
        press_fn=lambda c: c.boost.async_finish(END_BUTTON),
    ),
    PoolWiseButtonDescription(
        key="reset_learning",
        entity_category=EntityCategory.CONFIG,
        press_fn=lambda c: c.async_reset_learning(),
    ),
    PoolWiseButtonDescription(
        key="acid_resume",
        entity_category=EntityCategory.CONFIG,
        press_fn=lambda c: c.async_resume(PRODUCT_ACID),
    ),
    PoolWiseButtonDescription(
        key="chlorine_resume",
        entity_category=EntityCategory.CONFIG,
        press_fn=lambda c: c.async_resume(PRODUCT_CHLORINE),
    ),
    PoolWiseButtonDescription(
        key="acid_dose_suggested",
        press_fn=lambda c: c.async_dose_suggested(PRODUCT_ACID),
    ),
    PoolWiseButtonDescription(
        key="chlorine_dose_suggested",
        press_fn=lambda c: c.async_dose_suggested(PRODUCT_CHLORINE),
    ),
    PoolWiseButtonDescription(
        key="acid_accept_ratio",
        entity_category=EntityCategory.CONFIG,
        press_fn=lambda c: c.learning.async_press_accept(PRODUCT_ACID),
    ),
    PoolWiseButtonDescription(
        key="chlorine_accept_ratio",
        entity_category=EntityCategory.CONFIG,
        press_fn=lambda c: c.learning.async_press_accept(PRODUCT_CHLORINE),
    ),
    PoolWiseButtonDescription(
        key="ph_new_probe",
        device=DEVICE_PH_PROBE,
        entity_category=EntityCategory.CONFIG,
        press_fn=lambda c: c.async_new_probe(PROBE_PH),
    ),
    PoolWiseButtonDescription(
        key="orp_new_probe",
        device=DEVICE_ORP_PROBE,
        entity_category=EntityCategory.CONFIG,
        press_fn=lambda c: c.async_new_probe(PROBE_ORP),
    ),
    PoolWiseButtonDescription(
        key="acid_new_bottle",
        device=DEVICE_ACID_TANK,
        press_fn=lambda c: c.async_new_bottle(PRODUCT_ACID),
    ),
    PoolWiseButtonDescription(
        key="chlorine_new_bottle",
        device=DEVICE_CHLORINE_TANK,
        press_fn=lambda c: c.async_new_bottle(PRODUCT_CHLORINE),
    ),
    PoolWiseButtonDescription(
        key="filter_cleaned",
        press_fn=lambda c: c.care.async_filter_cleaned(),
    ),
    PoolWiseButtonDescription(
        key="tablets_removed",
        press_fn=lambda c: c.care.async_tablets_removed(),
    ),
    PoolWiseButtonDescription(
        key="acknowledge_safety_stop",
        press_fn=lambda c: c.care.async_acknowledge_stop(),
    ),
    PoolWiseButtonDescription(
        key="ph_acknowledge_probe",
        device=DEVICE_PH_PROBE,
        entity_category=EntityCategory.CONFIG,
        press_fn=lambda c: c.care.async_acknowledge_probe(PROBE_PH),
    ),
    PoolWiseButtonDescription(
        key="orp_acknowledge_probe",
        device=DEVICE_ORP_PROBE,
        entity_category=EntityCategory.CONFIG,
        press_fn=lambda c: c.care.async_acknowledge_probe(PROBE_ORP),
    ),
    PoolWiseButtonDescription(
        key="ph_calibrate",
        device=DEVICE_PH_PROBE,
        press_fn=lambda c: c.calibration.async_start(PROBE_PH),
    ),
    PoolWiseButtonDescription(
        key="orp_calibrate",
        device=DEVICE_ORP_PROBE,
        press_fn=lambda c: c.calibration.async_start(PROBE_ORP),
    ),
    PoolWiseButtonDescription(
        key="ph_check",
        device=DEVICE_PH_PROBE,
        press_fn=lambda c: c.calibration.async_start(PROBE_PH, [7.0], MODE_CHECK),
    ),
    PoolWiseButtonDescription(
        key="orp_check",
        device=DEVICE_ORP_PROBE,
        press_fn=lambda c: c.calibration.async_start(PROBE_ORP, None, MODE_CHECK),
    ),
    PoolWiseButtonDescription(
        key="calibration_next",
        press_fn=lambda c: c.calibration.async_next(),
    ),
    PoolWiseButtonDescription(
        key="calibration_wait",
        press_fn=lambda c: c.calibration.async_wait(),
    ),
    PoolWiseButtonDescription(
        key="calibration_cancel",
        press_fn=lambda c: c.calibration.async_cancel(),
    ),
    PoolWiseButtonDescription(
        key="cleaning_start",
        press_fn=lambda c: c.cleaning.async_start(MODE_VACUUM),
    ),
    PoolWiseButtonDescription(
        key="cleaning_start_waste",
        press_fn=lambda c: c.cleaning.async_start(MODE_WASTE),
    ),
    PoolWiseButtonDescription(
        key="backwash_start",
        press_fn=lambda c: c.cleaning.async_start(MODE_BACKWASH),
    ),
    PoolWiseButtonDescription(
        key="cleaning_next",
        press_fn=lambda c: c.cleaning.async_next(),
    ),
    PoolWiseButtonDescription(
        key="cleaning_stop",
        press_fn=lambda c: c.cleaning.async_stop(),
    ),
    PoolWiseButtonDescription(
        key="cleaning_floor_clean",
        press_fn=lambda c: c.cleaning.async_floor_clean(),
    ),
    PoolWiseButtonDescription(
        key="mud_rain_happened",
        press_fn=lambda c: c.episodes.async_report_mud(True),
    ),
    PoolWiseButtonDescription(
        key="shock",
        press_fn=lambda c: c.care.async_shock(),
    ),
    PoolWiseButtonDescription(
        key="cancel_shock",
        press_fn=lambda c: c.care.async_cancel_shock(),
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: PoolWiseConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the buttons."""
    coordinator = entry.runtime_data
    unwanted = unwanted_keys(coordinator)
    async_add_entities(
        PoolWiseButton(coordinator, d) for d in BUTTONS if d.key not in unwanted
    )


class PoolWiseButton(PoolWiseEntity, ButtonEntity):
    """Button that calls an action of the coordinator."""

    _platform = "button"
    entity_description: PoolWiseButtonDescription

    def __init__(
        self, coordinator: PoolWiseCoordinator, description: PoolWiseButtonDescription
    ) -> None:
        """Initialise."""
        super().__init__(coordinator, description.key, description.device)
        self.entity_description = description

    async def async_press(self) -> None:
        """Run the action."""
        await self.entity_description.press_fn(self.coordinator)
