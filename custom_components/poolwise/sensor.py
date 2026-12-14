"""Sensors of PoolWise."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import (
    PERCENTAGE,
    EntityCategory,
    UnitOfElectricPotential,
    UnitOfTemperature,
    UnitOfTime,
    UnitOfVolume,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from .const import (
    FILTRATION_STATUSES,
    PROBE_ORP,
    PROBE_PH,
    PRODUCT_ACID,
    PRODUCT_CHLORINE,
    PRODUCTS,
)
from .coordinator import PoolWiseConfigEntry, PoolWiseCoordinator
from .entity import DEVICE_MAIN, PROBE_DEVICES, TANK_DEVICES, PoolWiseEntity
from .model.chemistry import STATUSES as CHEMISTRY_STATUSES
from .model.filtration import FILTRATION_REASONS
from .model.pool import LEVELS, MODE_SMART_SHADOW
from .model.probes import CONFIDENCES

PARALLEL_UPDATES = 0

type Value = float | int | str | datetime | None


@dataclass(frozen=True, kw_only=True)
class PoolWiseSensorDescription(SensorEntityDescription):
    """Describe a PoolWise sensor."""

    value_fn: Callable[[PoolWiseCoordinator], Value]
    attributes_fn: Callable[[PoolWiseCoordinator], Mapping[str, Any]] | None = None
    device: str = DEVICE_MAIN


def _rounded(value: float | None, digits: int = 2) -> float | None:
    return None if value is None else round(value, digits)


def _water_attributes(c: PoolWiseCoordinator) -> dict[str, Any]:
    return {
        "measured_at": (
            dt_util.as_local(c.water.measured_at).isoformat()
            if c.water.measured_at
            else None
        ),
        "stale": c.water_stale,
    }


def _target_attributes(c: PoolWiseCoordinator) -> dict[str, Any]:
    return {
        "reason": c.target.reason,
        "temperature": c.target.temperature,
        "day": c.target.day.isoformat() if c.target.day else None,
        "away": c.target.away,
        "chemistry_extra_hours": c.target.chemistry_extra,
    }


def _filtered_attributes(c: PoolWiseCoordinator) -> dict[str, Any]:
    days = sorted(c.runtime.history)[-30:]
    return {
        "day": c.runtime.day.isoformat() if c.runtime.day else None,
        "history": {day: c.runtime.history[day] for day in days},
    }


def _explanation_state(c: PoolWiseCoordinator) -> str:
    explanation = c.explanation
    return explanation if len(explanation) <= 255 else explanation[:252] + "..."


def _smart_hours(c: PoolWiseCoordinator) -> float | None:
    proposal = c.smart.proposal(None if c.water_stale else c.water.value)
    return None if proposal is None else proposal[0]


def _smart_attributes(c: PoolWiseCoordinator) -> dict[str, Any]:
    proposal = c.smart.proposal(None if c.water_stale else c.water.value)
    return {
        "mode": c.smart.mode,
        "learned": None if proposal is None else proposal[1],
        "applied": c.target.smart,
        "shadow": c.smart.mode == MODE_SMART_SHADOW,
        "table": c.smart.model.table(),
    }


def _forecast_attributes(c: PoolWiseCoordinator) -> dict[str, Any]:
    forecast = c.smart.water_forecast() or {}
    return {
        "air_temperature": forecast.get("air"),
        "uv_index": forecast.get("uv"),
        "source": forecast.get("source"),
    }


MAIN_SENSORS: tuple[PoolWiseSensorDescription, ...] = (
    PoolWiseSensorDescription(
        key="water_temperature",
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=lambda c: _rounded(c.water.value),
        attributes_fn=_water_attributes,
    ),
    PoolWiseSensorDescription(
        key="guaranteed_hours",
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.HOURS,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=lambda c: c.target.guaranteed if c.target.day else None,
        attributes_fn=_target_attributes,
    ),
    PoolWiseSensorDescription(
        key="maximum_hours",
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.HOURS,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=lambda c: c.target.maximum if c.target.day else None,
    ),
    PoolWiseSensorDescription(
        key="filtration_deadline",
        device_class=SensorDeviceClass.TIMESTAMP,
        value_fn=lambda c: c.deadline,
    ),
    PoolWiseSensorDescription(
        key="filtered_hours_today",
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.HOURS,
        state_class=SensorStateClass.TOTAL_INCREASING,
        suggested_display_precision=2,
        value_fn=lambda c: round(c.filtered_hours, 3),
        attributes_fn=_filtered_attributes,
    ),
    PoolWiseSensorDescription(
        key="filtration_status",
        device_class=SensorDeviceClass.ENUM,
        options=FILTRATION_STATUSES,
        value_fn=lambda c: c.filtration_status,
        attributes_fn=lambda c: {
            "reason": c.target.reason,
            "handback_pending": c.boost.handback_pending,
        },
    ),
    PoolWiseSensorDescription(
        key="filtration_reason",
        device_class=SensorDeviceClass.ENUM,
        options=FILTRATION_REASONS,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda c: c.target.reason if c.target.day else None,
    ),
    PoolWiseSensorDescription(
        key="explanation",
        value_fn=_explanation_state,
        attributes_fn=lambda c: {"text": c.explanation},
    ),
    PoolWiseSensorDescription(
        key="boost_end",
        device_class=SensorDeviceClass.TIMESTAMP,
        value_fn=lambda c: c.boost.ends_at if c.boost.active else None,
    ),
    PoolWiseSensorDescription(
        key="smart_hours",
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.HOURS,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=_smart_hours,
        attributes_fn=_smart_attributes,
    ),
    PoolWiseSensorDescription(
        key="model_confidence",
        device_class=SensorDeviceClass.ENUM,
        options=LEVELS,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda c: c.smart.model.level(),
        attributes_fn=lambda c: c.smart.attributes(),
    ),
    PoolWiseSensorDescription(
        key="water_temperature_forecast",
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=lambda c: (c.smart.water_forecast() or {}).get("temperature"),
        attributes_fn=_forecast_attributes,
    ),
    PoolWiseSensorDescription(
        key="tomorrow_hours",
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.HOURS,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=lambda c: c.smart.tomorrow_hours(),
    ),
    PoolWiseSensorDescription(
        key="ph_drift",
        native_unit_of_measurement="pH/d",
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=3,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda c: round(c.smart.model.ph_drift(c.water.value), 3),
    ),
    PoolWiseSensorDescription(
        key="chlorine_demand",
        native_unit_of_measurement="mV/h",
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda c: round(
            c.smart.model.chlorine_demand(c.water.value, c.smart.accumulator_uv())
            / 24.0,
            2,
        ),
    ),
)


def _bottle_sensors(product: str) -> tuple[PoolWiseSensorDescription, ...]:
    device = TANK_DEVICES[product]

    def _today() -> Any:
        return dt_util.now().date()

    return (
        PoolWiseSensorDescription(
            key=f"{product}_remaining",
            device=device,
            device_class=SensorDeviceClass.VOLUME_STORAGE,
            native_unit_of_measurement=UnitOfVolume.MILLILITERS,
            state_class=SensorStateClass.MEASUREMENT,
            suggested_display_precision=0,
            value_fn=lambda c: round(c.bottles[product].remaining_ml, 1),
            attributes_fn=lambda c: {
                "capacity_ml": c.bottles[product].capacity_ml,
                "replaced_on": (
                    c.bottles[product].replaced_on.isoformat()
                    if c.bottles[product].replaced_on
                    else None
                ),
            },
        ),
        PoolWiseSensorDescription(
            key=f"{product}_remaining_percent",
            device=device,
            native_unit_of_measurement=PERCENTAGE,
            state_class=SensorStateClass.MEASUREMENT,
            suggested_display_precision=0,
            value_fn=lambda c: round(c.bottles[product].remaining_percent, 1),
        ),
        PoolWiseSensorDescription(
            key=f"{product}_consumed",
            device=device,
            device_class=SensorDeviceClass.VOLUME,
            native_unit_of_measurement=UnitOfVolume.MILLILITERS,
            state_class=SensorStateClass.TOTAL_INCREASING,
            suggested_display_precision=0,
            value_fn=lambda c: round(c.bottles[product].total_ml, 1),
            attributes_fn=lambda c: {
                "bottle_consumed_ml": round(c.bottles[product].consumed_ml, 1)
            },
        ),
        PoolWiseSensorDescription(
            key=f"{product}_daily_consumption",
            device=device,
            native_unit_of_measurement="mL/d",
            state_class=SensorStateClass.MEASUREMENT,
            suggested_display_precision=0,
            value_fn=lambda c: _rounded(c.bottles[product].daily_average(_today()), 1),
        ),
        PoolWiseSensorDescription(
            key=f"{product}_days_remaining",
            device=device,
            device_class=SensorDeviceClass.DURATION,
            native_unit_of_measurement=UnitOfTime.DAYS,
            state_class=SensorStateClass.MEASUREMENT,
            suggested_display_precision=0,
            value_fn=lambda c: _rounded(c.bottles[product].days_remaining(_today()), 1),
        ),
    )


def _reading_attributes(product: str) -> Callable[[PoolWiseCoordinator], dict]:
    def _attributes(c: PoolWiseCoordinator) -> dict[str, Any]:
        settings = c.dosing.controller.settings[product]
        last = c.dosing.last_valid.get(product)
        return {
            "valid_now": c.dosing.values[product] is not None,
            "measured_at": dt_util.as_local(last[1]).isoformat() if last else None,
            "setpoint": settings.setpoint,
            "band_low": settings.band_low,
            "band_high": settings.band_high,
        }

    return _attributes


def _last_valid(product: str) -> Callable[[PoolWiseCoordinator], float | None]:
    def _value(c: PoolWiseCoordinator) -> float | None:
        last = c.dosing.last_valid.get(product)
        return None if last is None else last[0]

    return _value


def _status_attributes(product: str) -> Callable[[PoolWiseCoordinator], dict]:
    def _attributes(c: PoolWiseCoordinator) -> dict[str, Any]:
        state = c.dosing.controller.states[product]
        return {
            "mode": c.dosing.mode(product),
            "proposed_dose": c.dosing.proposals[product],
            "blocked_reason": state.blocked,
            "doses_without_effect": state.no_effect_count,
            "last_assessment": state.last_assessment,
            "remaining_today": round(c.dosing.controller.remaining_today(product), 1),
        }

    return _attributes


def _response(product: str, per: float) -> Callable[[PoolWiseCoordinator], Value]:
    def _value(c: PoolWiseCoordinator) -> Value:
        response = c.dosing.controller.states[product].response
        return None if response is None else round(response * per, 4)

    return _value


def _chemistry_sensors(product: str) -> tuple[PoolWiseSensorDescription, ...]:
    return (
        PoolWiseSensorDescription(
            key=f"{product}_status",
            device_class=SensorDeviceClass.ENUM,
            options=CHEMISTRY_STATUSES,
            value_fn=lambda c: c.dosing.statuses[product],
            attributes_fn=_status_attributes(product),
        ),
        PoolWiseSensorDescription(
            key=f"{product}_proposed_dose",
            device_class=SensorDeviceClass.VOLUME,
            native_unit_of_measurement=UnitOfVolume.MILLILITERS,
            suggested_display_precision=0,
            value_fn=lambda c: c.dosing.proposals[product] or 0.0,
        ),
        PoolWiseSensorDescription(
            key=f"{product}_dosed_today",
            device_class=SensorDeviceClass.VOLUME,
            native_unit_of_measurement=UnitOfVolume.MILLILITERS,
            state_class=SensorStateClass.TOTAL_INCREASING,
            suggested_display_precision=0,
            value_fn=lambda c: round(
                c.dosing.controller.states[product].dosed_today, 1
            ),
        ),
    )


CHEMISTRY_SENSORS: tuple[PoolWiseSensorDescription, ...] = (
    PoolWiseSensorDescription(
        key="ph",
        device_class=SensorDeviceClass.PH,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=2,
        value_fn=_last_valid(PRODUCT_ACID),
        attributes_fn=_reading_attributes(PRODUCT_ACID),
    ),
    PoolWiseSensorDescription(
        key="orp",
        device_class=SensorDeviceClass.VOLTAGE,
        native_unit_of_measurement=UnitOfElectricPotential.MILLIVOLT,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        value_fn=_last_valid(PRODUCT_CHLORINE),
        attributes_fn=_reading_attributes(PRODUCT_CHLORINE),
    ),
    *_chemistry_sensors(PRODUCT_ACID),
    *_chemistry_sensors(PRODUCT_CHLORINE),
    PoolWiseSensorDescription(
        key="acid_response",
        native_unit_of_measurement="pH/100 mL",
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        suggested_display_precision=3,
        value_fn=_response(PRODUCT_ACID, 100.0),
        attributes_fn=lambda c: {
            "samples": len(c.dosing.controller.states[PRODUCT_ACID].responses)
        },
    ),
    PoolWiseSensorDescription(
        key="chlorine_response",
        native_unit_of_measurement="mV/100 mL",
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        suggested_display_precision=1,
        value_fn=_response(PRODUCT_CHLORINE, 100.0),
        attributes_fn=lambda c: {
            "samples": len(c.dosing.controller.states[PRODUCT_CHLORINE].responses)
        },
    ),
)


def _probe_sensors(probe: str) -> tuple[PoolWiseSensorDescription, ...]:
    device = PROBE_DEVICES[probe]
    is_ph = probe == PROBE_PH

    def _today() -> Any:
        return dt_util.now().date()

    return (
        PoolWiseSensorDescription(
            key=f"{probe}_confidence",
            device=device,
            device_class=SensorDeviceClass.ENUM,
            options=CONFIDENCES,
            value_fn=lambda c: c.probes.confidence(probe),
            attributes_fn=lambda c: c.probes.test_attributes(probe),
        ),
        PoolWiseSensorDescription(
            key=f"{probe}_probe_age",
            device=device,
            device_class=SensorDeviceClass.DURATION,
            native_unit_of_measurement=UnitOfTime.DAYS,
            state_class=SensorStateClass.MEASUREMENT,
            suggested_display_precision=0,
            value_fn=lambda c: c.probes.health[probe].age_days(_today()),
            attributes_fn=lambda c: {
                "installed_on": (
                    c.probes.health[probe].installed_on.isoformat()
                    if c.probes.health[probe].installed_on
                    else None
                ),
                "probe_type": c.probes.health[probe].settings.probe_type,
            },
        ),
        PoolWiseSensorDescription(
            key=f"{probe}_calibration_due",
            device=device,
            device_class=SensorDeviceClass.DURATION,
            native_unit_of_measurement=UnitOfTime.DAYS,
            state_class=SensorStateClass.MEASUREMENT,
            suggested_display_precision=0,
            value_fn=lambda c: _rounded(
                c.probes.health[probe].calibration_due_days(_today()), 0
            ),
        ),
        PoolWiseSensorDescription(
            key=f"{probe}_probe_life",
            device=device,
            native_unit_of_measurement=PERCENTAGE,
            state_class=SensorStateClass.MEASUREMENT,
            suggested_display_precision=0,
            value_fn=lambda c: _rounded(
                c.probes.health[probe].life_remaining(_today()), 1
            ),
        ),
        PoolWiseSensorDescription(
            key=f"{probe}_deviation",
            device=device,
            native_unit_of_measurement=(
                "pH" if is_ph else UnitOfElectricPotential.MILLIVOLT
            ),
            state_class=SensorStateClass.MEASUREMENT,
            suggested_display_precision=2 if is_ph else 0,
            value_fn=lambda c: _rounded(
                c.probes.health[probe].deviation(dt_util.utcnow()), 3
            ),
        ),
    )


SENSORS: tuple[PoolWiseSensorDescription, ...] = (
    *MAIN_SENSORS,
    *CHEMISTRY_SENSORS,
    *_probe_sensors(PROBE_PH),
    *_probe_sensors(PROBE_ORP),
    *_bottle_sensors(PRODUCT_ACID),
    *_bottle_sensors(PRODUCT_CHLORINE),
)
assert len(PRODUCTS) == 2


async def async_setup_entry(
    hass: HomeAssistant,
    entry: PoolWiseConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the sensors."""
    coordinator = entry.runtime_data
    async_add_entities(PoolWiseSensor(coordinator, d) for d in SENSORS)


class PoolWiseSensor(PoolWiseEntity, SensorEntity):
    """Sensor whose value comes from the coordinator."""

    _platform = "sensor"
    entity_description: PoolWiseSensorDescription

    def __init__(
        self, coordinator: PoolWiseCoordinator, description: PoolWiseSensorDescription
    ) -> None:
        """Initialise."""
        super().__init__(coordinator, description.key, description.device)
        self.entity_description = description

    @property
    def native_value(self) -> Value:
        """Return the value."""
        return self.entity_description.value_fn(self.coordinator)

    @property
    def extra_state_attributes(self) -> Mapping[str, Any] | None:
        """Return the attributes."""
        if self.entity_description.attributes_fn is None:
            return None
        return self.entity_description.attributes_fn(self.coordinator)
