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
    UnitOfEnergy,
    UnitOfIrradiance,
    UnitOfLength,
    UnitOfPower,
    UnitOfTemperature,
    UnitOfTime,
    UnitOfVolume,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from .calibration import STATES as CALIBRATION_STATES
from .care import (
    ADVICE_ALKALINITY_UP,
    ADVICE_MEASURE_ALKALINITY,
    BUCKETS,
    SHOCK_STATES,
)
from .cleaning import STATES as CLEANING_STATES
from .const import (
    FILTRATION_STATUSES,
    PARTS_PER_MILLION,
    PROBE_ORP,
    PROBE_PH,
    PRODUCT_ACID,
    PRODUCT_CHLORINE,
    PRODUCT_PROBE,
    PRODUCTS,
)
from .coordination import STATES as COORDINATION_STATES
from .coordinator import PoolWiseConfigEntry, PoolWiseCoordinator
from .dosing import DOSE_STATES
from .entity import (
    DEVICE_MAIN,
    PROBE_DEVICES,
    TANK_DEVICES,
    PoolWiseEntity,
    unwanted_keys,
)
from .environment import AIR, IRRADIANCE, SOURCE_NONE, SOURCES, UV
from .messages import text
from .model.calibration import HEALTH_UNKNOWN, HEALTHS
from .model.chemistry import STATUSES as CHEMISTRY_STATUSES
from .model.episodes import LEVELS as RISK_LEVELS
from .model.filter_power import FILTER_STATES
from .model.filtration import FILTRATION_REASONS, REASON_SMART
from .model.manual_products import (
    ADVICE_ACID,
    ADVICE_ACID_THEN_CHLORINE,
    ADVICE_GRANULAR,
    ADVICE_LIQUID,
    ADVICE_MEASURE,
    ADVICE_TABLETS,
)
from .model.pool import LEVELS
from .model.probes import CONFIDENCES
from .suction import CLEANER_STATES

PARALLEL_UPDATES = 0

type Value = float | int | str | datetime | None


@dataclass(frozen=True, kw_only=True)
class PoolWiseSensorDescription(SensorEntityDescription):
    """Describe a PoolWise sensor."""

    value_fn: Callable[[PoolWiseCoordinator], Value]
    attributes_fn: Callable[[PoolWiseCoordinator], Mapping[str, Any]] | None = None
    unit_fn: Callable[[PoolWiseCoordinator], str | None] | None = None
    device: str = DEVICE_MAIN
    # For a total that starts again: "day", "month" or "year".
    resets: str | None = None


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
        # Where the hours come from: the rule of the day, plus the part of
        # the chemistry extra that fitted before the deadline. The rest of
        # the extra is only in the maximum hours.
        "rule_hours": c.target.base if c.target.day else None,
        "rule_reason": c.target.base_reason if c.target.day else None,
        "urgency_hours_guaranteed": c.target.chemistry_guaranteed,
        "urgency_hours_to_maximum": c.target.chemistry_to_maximum,
        "turnover_floor_hours": round(c.target.floor, 2),
        "rain_extra_hours": c.target.rain_extra,
        # The breakdown: mode, base, weather factor and what it was worked
        # out from, quality adjustment, limit applied and forced hours.
        **c.hours.attributes(),
    }


SUGGESTION_NONE = "none"
SUGGESTION_STATES = [
    SUGGESTION_NONE,
    ADVICE_TABLETS,
    ADVICE_GRANULAR,
    ADVICE_LIQUID,
    ADVICE_ACID,
    ADVICE_ACID_THEN_CHLORINE,
    ADVICE_MEASURE,
    "ph_up",
    "remove_tablet",
    ADVICE_ALKALINITY_UP,
    ADVICE_MEASURE_ALKALINITY,
]


def _coordination_attributes(c: PoolWiseCoordinator) -> dict[str, Any]:
    return {**c.link.attributes(), "active_request": c.link.active_request()}


def _suggestion_state(c: PoolWiseCoordinator) -> str:
    return c.care.suggestion_state() or SUGGESTION_NONE


def _monitor_value(c: PoolWiseCoordinator, name: str) -> float | None:
    value = getattr(c.care.monitor, name)
    return None if value is None else round(float(value), 1)


CARE_SENSORS: tuple[PoolWiseSensorDescription, ...] = (
    PoolWiseSensorDescription(
        key="coordination",
        device_class=SensorDeviceClass.ENUM,
        options=COORDINATION_STATES,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda c: c.link.session.state,
        attributes_fn=_coordination_attributes,
    ),
    PoolWiseSensorDescription(
        key="langelier_index",
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=2,
        value_fn=lambda c: _rounded(c.care.langelier_index(), 2),
        attributes_fn=lambda c: c.care.balance_attributes(),
    ),
    PoolWiseSensorDescription(
        # Measured, or the last test plus the increaser added after it: the
        # attributes say which. The reference number keeps what was measured.
        key="total_alkalinity",
        native_unit_of_measurement=PARTS_PER_MILLION,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        value_fn=lambda c: c.care.alkalinity_known()["value"],
        attributes_fn=lambda c: c.care.alkalinity_attributes(),
    ),
    PoolWiseSensorDescription(
        key="min_free_chlorine",
        native_unit_of_measurement=PARTS_PER_MILLION,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=lambda c: round(c.care.min_free_chlorine(), 1),
        attributes_fn=lambda c: c.care.cya_attributes(),
    ),
    PoolWiseSensorDescription(
        key="filter_state",
        device_class=SensorDeviceClass.ENUM,
        options=FILTER_STATES,
        value_fn=lambda c: c.care.filter_state(),
        attributes_fn=lambda c: c.care.filter_attributes(),
    ),
    PoolWiseSensorDescription(
        key="filter_hours",
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.HOURS,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=lambda c: round(c.care.filter_hours, 2),
    ),
    PoolWiseSensorDescription(
        key="filter_days_since_cleaning",
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.DAYS,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=lambda c: _rounded(c.care.days_since_cleaning(), 2),
    ),
    PoolWiseSensorDescription(
        key="pump_power_normalised",
        device_class=SensorDeviceClass.POWER,
        native_unit_of_measurement=UnitOfPower.WATT,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        value_fn=lambda c: _monitor_value(c, "power"),
    ),
    PoolWiseSensorDescription(
        key="pump_power_baseline",
        device_class=SensorDeviceClass.POWER,
        native_unit_of_measurement=UnitOfPower.WATT,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        value_fn=lambda c: _monitor_value(c, "baseline"),
    ),
    PoolWiseSensorDescription(
        key="pump_power_deviation",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=lambda c: _monitor_value(c, "deviation"),
    ),
    PoolWiseSensorDescription(
        key="filter_saturation_hours",
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.HOURS,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=lambda c: c.suction.saturation_hours(),
        attributes_fn=lambda c: c.suction.saturation_attributes(),
    ),
    PoolWiseSensorDescription(
        key="pool_cleaner",
        device_class=SensorDeviceClass.ENUM,
        options=CLEANER_STATES,
        value_fn=lambda c: c.suction.state(),
        attributes_fn=lambda c: c.suction.attributes(),
    ),
    PoolWiseSensorDescription(
        key="tablets",
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        value_fn=lambda c: (
            c.care.floater.count if c.care.floater.active(dt_util.utcnow()) else 0
        ),
        attributes_fn=lambda c: c.care.tablets_attributes(),
    ),
    PoolWiseSensorDescription(
        key="shock",
        device_class=SensorDeviceClass.ENUM,
        options=SHOCK_STATES,
        value_fn=lambda c: c.care.shock_state,
        attributes_fn=lambda c: c.care.shock_attributes(),
    ),
    PoolWiseSensorDescription(
        key="manual_suggestion",
        device_class=SensorDeviceClass.ENUM,
        options=SUGGESTION_STATES,
        value_fn=_suggestion_state,
        attributes_fn=lambda c: c.care.suggestion_attributes(),
    ),
    PoolWiseSensorDescription(
        key="acid_best_time",
        device_class=SensorDeviceClass.ENUM,
        options=list(BUCKETS),
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda c: c.care.best_dosing(PRODUCT_ACID),
        attributes_fn=lambda c: c.care.dosing_attributes()[PRODUCT_ACID],
    ),
    PoolWiseSensorDescription(
        key="chlorine_best_time",
        device_class=SensorDeviceClass.ENUM,
        options=list(BUCKETS),
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda c: c.care.best_dosing(PRODUCT_CHLORINE),
        attributes_fn=lambda c: c.care.dosing_attributes()[PRODUCT_CHLORINE],
    ),
)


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
        "applied": c.target.automatic
        and c.hours.base is not None
        and c.hours.base[1] == REASON_SMART,
        "shadow": c.hours.shadow,
        "table": c.smart.model.table(),
    }


def _forecast_attributes(c: PoolWiseCoordinator) -> dict[str, Any]:
    forecast = c.smart.water_forecast() or {}
    return {
        "air_temperature": forecast.get("air"),
        "uv_index": forecast.get("uv"),
        "source": forecast.get("source"),
        "learned_model": forecast.get("model"),
        "energy_balance": forecast.get("balance"),
        "learned_model_error": c.smart.mean_error("model"),
        "energy_balance_error": c.smart.mean_error("balance"),
        "environment_mode": c.smart.environment_mode,
    }


def _volume_attributes(c: PoolWiseCoordinator) -> dict[str, Any]:
    _, source = c.pool_volume()
    calculated = c.geometry.calculated_volume
    return {
        "source": source,
        "calculated": _rounded(calculated, 1),
        "manual": c.geometry.manual_volume,
        "learned": _rounded(c.learned_volume.value, 1),
        "inputs": c.geometry.inputs(),
    }


def _learned_volume_attributes(c: PoolWiseCoordinator) -> dict[str, Any]:
    learned = c.learned_volume
    configured, _ = c.geometry.volume()
    deviation = learned.deviation(configured)
    return {
        "confidence": learned.confidence,
        "samples": len(learned.samples),
        "spread": _rounded(learned.spread, 3),
        "configured": _rounded(configured, 1),
        "deviation_percent": None if deviation is None else round(deviation * 100),
        "accepted": learned.accepted is not None,
    }


def _suggested_attributes(c: PoolWiseCoordinator) -> dict[str, Any]:
    suggestion = dict(c.suggested_acid())
    suggestion.pop("value")
    suggestion["safety_note"] = text(c.hass, "acid_safety_note")
    return suggestion


def _suggested_chlorine_attributes(c: PoolWiseCoordinator) -> dict[str, Any]:
    suggestion = dict(c.suggested_chlorine())
    suggestion.pop("value")
    suggestion["safety_note"] = text(c.hass, "chlorine_safety_note")
    return suggestion


def _turnovers_today(c: PoolWiseCoordinator) -> float | None:
    hours = c.geometry.turnover_hours(c.learned_volume.accepted)
    if not hours or c.target.day is None:
        return None
    return round(c.target.guaranteed / hours, 2)


def _turnover_attributes(c: PoolWiseCoordinator) -> dict[str, Any]:
    hours = c.geometry.turnover_hours(c.learned_volume.accepted)
    return {
        "guaranteed_hours": c.target.guaranteed if c.target.day else None,
        "with_maximum_hours": (
            round(c.target.maximum / hours, 2) if hours and c.target.day else None
        ),
        "done_today": round(c.filtered_hours / hours, 2) if hours else None,
        "pump_flow": c.geometry.pump_flow,
    }


def _forecast_24h(c: PoolWiseCoordinator) -> dict[str, Any]:
    forecast = c.environment.forecast_24h() or {}
    return {
        "max_temperature": forecast.get("max_temperature"),
        "irradiation": forecast.get("irradiation"),
        "uv_max": forecast.get("uv_max"),
        "rain_probability": forecast.get("rain_probability"),
        "forecast_type": forecast.get("type"),
        "updated_at": forecast.get("at"),
        "condition": c.environment.condition,
    }


def _forecast_tomorrow(c: PoolWiseCoordinator) -> dict[str, Any]:
    day_end = c.hours.day_end()
    return (c.environment.tomorrow(day_end) if day_end else None) or {}


def _forecast_tomorrow_attributes(c: PoolWiseCoordinator) -> dict[str, Any]:
    forecast = _forecast_tomorrow(c)
    return {
        "uv_max": forecast.get("uv_max"),
        "irradiation": forecast.get("irradiation"),
        "forecast_type": c.environment.sources()["forecast"],
    }


POOL_SENSORS: tuple[PoolWiseSensorDescription, ...] = (
    PoolWiseSensorDescription(
        key="water_surface",
        native_unit_of_measurement="m²",
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=lambda c: _rounded(c.geometry.water_surface, 2),
    ),
    PoolWiseSensorDescription(
        key="pool_volume",
        device_class=SensorDeviceClass.VOLUME_STORAGE,
        native_unit_of_measurement=UnitOfVolume.CUBIC_METERS,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=lambda c: _rounded(c.pool_volume()[0], 2),
        attributes_fn=_volume_attributes,
    ),
    PoolWiseSensorDescription(
        key="mean_depth",
        device_class=SensorDeviceClass.DISTANCE,
        native_unit_of_measurement=UnitOfLength.METERS,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=2,
        value_fn=lambda c: _rounded(
            c.geometry.mean_depth(c.learned_volume.accepted), 3
        ),
    ),
    PoolWiseSensorDescription(
        key="turnover_time",
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.HOURS,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=lambda c: _rounded(
            c.geometry.turnover_hours(c.learned_volume.accepted), 2
        ),
    ),
    PoolWiseSensorDescription(
        key="turnovers_today",
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=_turnovers_today,
        attributes_fn=_turnover_attributes,
    ),
    PoolWiseSensorDescription(
        key="learned_volume",
        device_class=SensorDeviceClass.VOLUME_STORAGE,
        native_unit_of_measurement=UnitOfVolume.CUBIC_METERS,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda c: _rounded(c.learned_volume.value, 1),
        attributes_fn=_learned_volume_attributes,
    ),
    PoolWiseSensorDescription(
        key="acid_suggested_dose",
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        value_fn=lambda c: c.suggested_acid()["value"],
        unit_fn=lambda c: c.acid_product.unit,
        attributes_fn=_suggested_attributes,
    ),
    PoolWiseSensorDescription(
        key="chlorine_suggested_dose",
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        value_fn=lambda c: c.suggested_chlorine()["value"],
        unit_fn=lambda c: c.chlorine_product.unit,
        attributes_fn=_suggested_chlorine_attributes,
    ),
)

ENVIRONMENT_SENSORS: tuple[PoolWiseSensorDescription, ...] = (
    PoolWiseSensorDescription(
        key="air_temperature",
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=lambda c: _rounded(c.environment.value(AIR), 1),
        attributes_fn=lambda c: {
            **c.environment.attributes(AIR),
            "condition": c.environment.condition,
        },
    ),
    PoolWiseSensorDescription(
        key="irradiance",
        device_class=SensorDeviceClass.IRRADIANCE,
        native_unit_of_measurement=UnitOfIrradiance.WATTS_PER_SQUARE_METER,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        value_fn=lambda c: _rounded(c.environment.value(IRRADIANCE), 1),
        attributes_fn=lambda c: c.environment.attributes(IRRADIANCE),
    ),
    PoolWiseSensorDescription(
        key="uv_index",
        native_unit_of_measurement="UV index",
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=lambda c: _rounded(c.environment.value(UV), 1),
        attributes_fn=lambda c: c.environment.attributes(UV),
    ),
    PoolWiseSensorDescription(
        key="irradiation_today",
        native_unit_of_measurement="kWh/m²",
        state_class=SensorStateClass.TOTAL_INCREASING,
        suggested_display_precision=2,
        value_fn=lambda c: round(c.environment.irradiation_today, 3),
        attributes_fn=lambda c: {
            "day": c.environment.irradiation_day,
            "yesterday": c.environment.irradiation_yesterday,
        },
    ),
    PoolWiseSensorDescription(
        key="forecast_24h",
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=lambda c: (c.environment.forecast_24h() or {}).get("max_temperature"),
        attributes_fn=_forecast_24h,
    ),
    PoolWiseSensorDescription(
        key="uv_max_today",
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=lambda c: c.environment.uv_max_today,
    ),
    PoolWiseSensorDescription(
        key="air_temperature_max_today",
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=lambda c: c.environment.air_max_today,
    ),
    PoolWiseSensorDescription(
        key="forecast_tomorrow",
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=lambda c: _forecast_tomorrow(c).get("max_temperature"),
        attributes_fn=_forecast_tomorrow_attributes,
    ),
    PoolWiseSensorDescription(
        key="weather_source",
        device_class=SensorDeviceClass.ENUM,
        options=[*SOURCES, SOURCE_NONE],
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda c: c.environment.best_source(),
        attributes_fn=lambda c: c.environment.sources(),
    ),
    PoolWiseSensorDescription(
        key="evaporation",
        native_unit_of_measurement="L/d",
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda c: _rounded(c.environment.evaporation(), 0),
    ),
)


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
        # When the last notice went; what was sent, and what was not and why.
        key="notices",
        device_class=SensorDeviceClass.TIMESTAMP,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda c: c.notifier.last_sent,
        attributes_fn=lambda c: c.notifier.attributes(),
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
                **c.bottle_attributes(product),
                "flow_rate": _rounded(c.flow_rates[product].typical, 1),
                "flow_rate_max": _rounded(c.flow_rates[product].maximum, 1),
                "counter_jumps": list(c.bottles[product].jumps),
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
            attributes_fn=lambda c: {
                "history_days": c.bottles[product].history_days(_today()),
                "manual_today": round(
                    c.bottles[product].daily_manual.get(_today().isoformat(), 0.0), 1
                ),
            },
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
        last = c.dosing.known(product)
        return {
            # What the probe reads, and what is taken off it with flow.
            **c.flow_offset.attributes(PRODUCT_PROBE[product]),
            "valid_now": c.dosing.values[product] is not None,
            # Why the reading does not count now, and how far it still
            # drifts after a pump start.
            "waiting_reason": c.dosing.waiting_reason(product),
            "settling": c.dosing.controller.settling[product],
            "measured_at": dt_util.as_local(last[1]).isoformat() if last else None,
            "setpoint": settings.setpoint,
            "band_low": settings.band_low,
            "band_high": settings.band_high,
        }

    return _attributes


def _last_valid(product: str) -> Callable[[PoolWiseCoordinator], float | None]:
    def _value(c: PoolWiseCoordinator) -> float | None:
        # Corrected by the flow offset: the last reading taken with flow, or
        # the one at rest once it has settled.
        last = c.dosing.known(product)
        return None if last is None else last[0]

    return _value


def _status_attributes(product: str) -> Callable[[PoolWiseCoordinator], dict]:
    def _attributes(c: PoolWiseCoordinator) -> dict[str, Any]:
        state = c.dosing.controller.states[product]
        return {
            "mode": c.dosing.mode(product),
            "out_of_service": c.dosing.out_of_service(product),
            "available": c.care.unavailable(product) is None,
            "unavailable_reason": c.care.unavailable(product),
            "proposed_dose": c.dosing.proposals[product],
            "blocked_reason": state.blocked,
            "doses_without_effect": state.no_effect_count,
            "possibly_unprimed": state.possibly_unprimed,
            "last_assessment": state.last_assessment,
            "remaining_today": round(c.dosing.controller.remaining_today(product), 1),
            **c.dosing.mixing_attributes(product),
            **(c.chlorine_gate_attributes() if product == PRODUCT_CHLORINE else {}),
        }

    return _attributes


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
            key=f"{product}_dose",
            device_class=SensorDeviceClass.ENUM,
            options=DOSE_STATES,
            value_fn=lambda c: c.dosing.dose_state(product),
            attributes_fn=lambda c: c.dosing.dose_attributes(product),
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
        value_fn=lambda c: c.learning.acid_response(),
        attributes_fn=lambda c: c.learning.acid_attributes(),
    ),
    PoolWiseSensorDescription(
        key="chlorine_response",
        native_unit_of_measurement="mV/100 mL",
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        suggested_display_precision=1,
        value_fn=lambda c: c.learning.chlorine_response(),
        attributes_fn=lambda c: c.learning.chlorine_attributes(),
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
            attributes_fn=lambda c: {
                "interval_days": round(
                    c.probes.health[probe].interval_days
                    or c.probes.health[probe].settings.recalibration_days
                ),
                "interval_reason": c.probes.interval_reasons.get(probe, "type"),
            },
        ),
        PoolWiseSensorDescription(
            # What the probe reads more with the pump running than at rest.
            key=f"{probe}_flow_offset",
            device=device,
            native_unit_of_measurement=(
                None if is_ph else UnitOfElectricPotential.MILLIVOLT
            ),
            state_class=SensorStateClass.MEASUREMENT,
            suggested_display_precision=2 if is_ph else 0,
            entity_category=EntityCategory.DIAGNOSTIC,
            value_fn=lambda c: (
                _rounded(c.flow_offset.models[probe].offset, 3)
                if c.flow_offset.active(probe)
                else None
            ),
            attributes_fn=lambda c: c.flow_offset.state(probe),
        ),
        PoolWiseSensorDescription(
            key=f"{probe}_health",
            device=device,
            device_class=SensorDeviceClass.ENUM,
            options=HEALTHS,
            value_fn=lambda c: c.probes.health[probe].wear or HEALTH_UNKNOWN,
            attributes_fn=lambda c: c.probes.lifecycle_attributes(probe),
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


TASK_SENSORS: tuple[PoolWiseSensorDescription, ...] = (
    PoolWiseSensorDescription(
        key="open_tasks",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda c: len(c.tasks.open_items()),
        attributes_fn=lambda c: c.tasks.attributes(),
    ),
    PoolWiseSensorDescription(
        key="weather_risk",
        device_class=SensorDeviceClass.ENUM,
        options=RISK_LEVELS,
        value_fn=lambda c: c.episodes.level(dt_util.utcnow()),
        attributes_fn=lambda c: c.episodes.attributes(),
    ),
    PoolWiseSensorDescription(
        key="cleaning_assistant",
        device_class=SensorDeviceClass.ENUM,
        options=CLEANING_STATES,
        value_fn=lambda c: c.cleaning.state,
        attributes_fn=lambda c: c.cleaning.attributes(),
    ),
    PoolWiseSensorDescription(
        key="calibration_assistant",
        device_class=SensorDeviceClass.ENUM,
        options=CALIBRATION_STATES,
        value_fn=lambda c: c.calibration.state,
        attributes_fn=lambda c: c.calibration.attributes(),
    ),
)


def _currency(c: PoolWiseCoordinator) -> str:
    return c.cost.currency


def _plan_attributes(c: PoolWiseCoordinator) -> dict[str, Any]:
    plan = c.cost.plan()
    return {key: value for key, value in plan.items() if key != "next_start"}


COST_SENSORS: tuple[PoolWiseSensorDescription, ...] = (
    PoolWiseSensorDescription(
        key="cost_today",
        device_class=SensorDeviceClass.MONETARY,
        state_class=SensorStateClass.TOTAL,
        suggested_display_precision=2,
        resets="day",
        value_fn=lambda c: c.cost.value("today"),
        unit_fn=_currency,
        attributes_fn=lambda c: c.cost.today_attributes(),
    ),
    PoolWiseSensorDescription(
        key="cost_month",
        device_class=SensorDeviceClass.MONETARY,
        state_class=SensorStateClass.TOTAL,
        suggested_display_precision=2,
        resets="month",
        value_fn=lambda c: c.cost.value("month"),
        unit_fn=_currency,
        attributes_fn=lambda c: c.cost.attributes("month"),
    ),
    PoolWiseSensorDescription(
        key="cost_year",
        device_class=SensorDeviceClass.MONETARY,
        state_class=SensorStateClass.TOTAL,
        suggested_display_precision=2,
        resets="year",
        value_fn=lambda c: c.cost.value("year"),
        unit_fn=_currency,
        attributes_fn=lambda c: c.cost.attributes("year"),
    ),
    PoolWiseSensorDescription(
        key="electricity_cost_today",
        device_class=SensorDeviceClass.MONETARY,
        state_class=SensorStateClass.TOTAL,
        suggested_display_precision=2,
        resets="day",
        value_fn=lambda c: c.cost.value("today", "electricity"),
        unit_fn=_currency,
    ),
    PoolWiseSensorDescription(
        key="product_cost_today",
        device_class=SensorDeviceClass.MONETARY,
        state_class=SensorStateClass.TOTAL,
        suggested_display_precision=2,
        resets="day",
        value_fn=lambda c: c.cost.value("today", "product"),
        unit_fn=_currency,
    ),
    PoolWiseSensorDescription(
        key="pump_energy_today",
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        state_class=SensorStateClass.TOTAL_INCREASING,
        suggested_display_precision=2,
        value_fn=lambda c: c.cost.energy_today(),
    ),
    PoolWiseSensorDescription(
        key="pump_solar_share",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        value_fn=lambda c: c.cost.solar_share(),
    ),
    PoolWiseSensorDescription(
        key="cost_daily_average",
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=2,
        value_fn=lambda c: c.cost.daily_average(),
        unit_fn=lambda c: f"{c.cost.currency}/d",
    ),
    PoolWiseSensorDescription(
        key="cheapest_hours",
        device_class=SensorDeviceClass.TIMESTAMP,
        value_fn=lambda c: c.cost.plan()["next_start"],
        attributes_fn=_plan_attributes,
    ),
    PoolWiseSensorDescription(
        key="hours_chlorine_balance",
        device_class=SensorDeviceClass.ENUM,
        options=["none", "low", "high"],
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda c: c.cost.fit.confidence,
        attributes_fn=lambda c: c.cost.balance_attributes(),
    ),
)


SENSORS: tuple[PoolWiseSensorDescription, ...] = (
    *MAIN_SENSORS,
    *COST_SENSORS,
    *TASK_SENSORS,
    *POOL_SENSORS,
    *ENVIRONMENT_SENSORS,
    *CHEMISTRY_SENSORS,
    *_probe_sensors(PROBE_PH),
    *_probe_sensors(PROBE_ORP),
    *_bottle_sensors(PRODUCT_ACID),
    *_bottle_sensors(PRODUCT_CHLORINE),
    *CARE_SENSORS,
)
assert len(PRODUCTS) == 2


async def async_setup_entry(
    hass: HomeAssistant,
    entry: PoolWiseConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the sensors."""
    coordinator = entry.runtime_data
    unwanted = unwanted_keys(coordinator)
    async_add_entities(
        PoolWiseSensor(coordinator, d) for d in SENSORS if d.key not in unwanted
    )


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
    def native_unit_of_measurement(self) -> str | None:
        """Return the unit (the one of the product for a suggested dose)."""
        if self.entity_description.unit_fn is not None:
            return self.entity_description.unit_fn(self.coordinator)
        return self.entity_description.native_unit_of_measurement

    @property
    def last_reset(self) -> datetime | None:
        """Return when a total started again: the day, the month or the year."""
        resets = self.entity_description.resets
        if resets is None:
            return None
        start = dt_util.start_of_local_day()
        if resets == "month":
            start = start.replace(day=1)
        elif resets == "year":
            start = start.replace(month=1, day=1)
        return start

    @property
    def extra_state_attributes(self) -> Mapping[str, Any] | None:
        """Return the attributes."""
        if self.entity_description.attributes_fn is None:
            return None
        return self.entity_description.attributes_fn(self.coordinator)
