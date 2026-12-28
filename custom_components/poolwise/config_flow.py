"""Config and options flow of PoolWise."""

from __future__ import annotations

import asyncio
from collections.abc import Callable, Mapping
from typing import Any

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlowWithReload,
)
from homeassistant.const import (
    CONF_NAME,
    PERCENTAGE,
    UnitOfElectricPotential,
    UnitOfPower,
    UnitOfTemperature,
    UnitOfTime,
    UnitOfVolume,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.selector import (
    BooleanSelector,
    DateSelector,
    EntitySelector,
    EntitySelectorConfig,
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    Selector,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
    TimeSelector,
)
from homeassistant.util import dt as dt_util
import voluptuous as vol

from .const import (
    CONF_ACID_CAPACITY,
    CONF_ACID_CAPACITY_UNIT,
    CONF_ACID_CONCENTRATION,
    CONF_ACID_COUNTER,
    CONF_ACID_DAILY_LIMIT,
    CONF_ACID_DENSITY,
    CONF_ACID_DOSE_ACTION,
    CONF_ACID_DOSE_FACTOR,
    CONF_ACID_FIXED_DOSE,
    CONF_ACID_FLOW_RATE,
    CONF_ACID_INITIAL_CONSUMED,
    CONF_ACID_MAX_DOSE,
    CONF_ACID_MAX_FLOW_RATE,
    CONF_ACID_MIN_DOSE,
    CONF_ACID_MIN_EFFECT,
    CONF_ACID_MIXING_MINUTES,
    CONF_ACID_PRICE_SENSOR,
    CONF_ACID_PRODUCT_CONFIRMED,
    CONF_ACID_PUMP_STATE,
    CONF_ACID_RULE_PH,
    CONF_ACID_RULE_VOLUME,
    CONF_ACID_RULE_WATER,
    CONF_ACID_SCALE,
    CONF_ACID_SCALE_TARE,
    CONF_ACID_STOP_ACTION,
    CONF_ACID_TYPE,
    CONF_AEMET_API_KEY,
    CONF_AEMET_KEY_NOTICE_DAYS,
    CONF_AEMET_REMOVE_KEY,
    CONF_AEMET_ZONE,
    CONF_AIR_TEMPERATURE_SENSOR,
    CONF_ALARM_DELAY,
    CONF_ALKALINITY_INCREASER_DOSE,
    CONF_ALKALINITY_INCREASER_PRICE_SENSOR,
    CONF_ALKALINITY_MAX,
    CONF_ALKALINITY_MAX_STEP,
    CONF_ALKALINITY_MIN,
    CONF_ALKALINITY_PH_FIRST,
    CONF_ALKALINITY_TARGET,
    CONF_ALKALINITY_TEST_DAYS,
    CONF_AWAY_HOURS,
    CONF_BACKWASH_SECONDS,
    CONF_BATHERS_ENTITY,
    CONF_BIG_CORRECTION_SHARE,
    CONF_BOTTLE_LOW_DAYS,
    CONF_BOTTLE_LOW_MIN_HISTORY,
    CONF_BOTTLE_LOW_PERCENT,
    CONF_CALIBRATION_MAX_MINUTES,
    CONF_CALIBRATION_MIN_READINGS,
    CONF_CALIBRATION_MIN_WAIT,
    CONF_CALIBRATION_STABLE_SECONDS,
    CONF_CHECK_MAX_DAYS,
    CONF_CHECK_START_DAYS,
    CONF_CHEMISTRY_URGENCY_GRID,
    CONF_CHEMISTRY_URGENCY_MAX_HOURS,
    CONF_CHLORINE_CAPACITY,
    CONF_CHLORINE_CAPACITY_UNIT,
    CONF_CHLORINE_CONCENTRATION,
    CONF_CHLORINE_COUNTER,
    CONF_CHLORINE_DAILY_LIMIT,
    CONF_CHLORINE_DENSITY,
    CONF_CHLORINE_DOSE_ACTION,
    CONF_CHLORINE_DOSE_FACTOR,
    CONF_CHLORINE_EVENING,
    CONF_CHLORINE_FIXED_DOSE,
    CONF_CHLORINE_FLOW_RATE,
    CONF_CHLORINE_INITIAL_CONSUMED,
    CONF_CHLORINE_MAX_DOSE,
    CONF_CHLORINE_MAX_FLOW_RATE,
    CONF_CHLORINE_MAX_FREE,
    CONF_CHLORINE_MAX_PH,
    CONF_CHLORINE_MIN_DOSE,
    CONF_CHLORINE_MIN_EFFECT,
    CONF_CHLORINE_MIXING_MINUTES,
    CONF_CHLORINE_PH_EFFECT,
    CONF_CHLORINE_PRICE_SENSOR,
    CONF_CHLORINE_PUMP_STATE,
    CONF_CHLORINE_SCALE,
    CONF_CHLORINE_SCALE_TARE,
    CONF_CHLORINE_STOP_ACTION,
    CONF_CHLORINE_TEST_DAYS,
    CONF_CHLORINE_TYPE,
    CONF_CLEANER_AI_TASK,
    CONF_CLEANER_AIR_MINUTES,
    CONF_CLEANER_AIR_SWING,
    CONF_CLEANER_CAMERA_CHECK,
    CONF_CLEANER_CAMERA_EVERY,
    CONF_CLEANER_CAMERA_GAP,
    CONF_CLEANER_STEP_DROP,
    CONF_CLEANER_STEP_MINUTES,
    CONF_CLEANING_HOLD_HOURS,
    CONF_CLOUD_SENSOR,
    CONF_COOPERATIVE,
    CONF_COST_BALANCE,
    CONF_CYA_LIMIT,
    CONF_DAY_START,
    CONF_DEADLINE,
    CONF_DIVISOR,
    CONF_DOSE_DURATION_FIELD,
    CONF_DOSE_FRACTION,
    CONF_DOSE_VOLUME_FIELD,
    CONF_ENVIRONMENT_MAX_AGE,
    CONF_FALLBACK_HOURS,
    CONF_FILTER_CLEANED_RISE,
    CONF_FILTER_CLOG_DROP,
    CONF_FILTER_HOURS,
    CONF_FILTER_NO_FLOW_SHARE,
    CONF_FILTER_NO_FLOW_WATTS,
    CONF_FILTER_PRESSURE_MAX,
    CONF_FILTER_PRESSURE_SENSOR,
    CONF_FILTER_RISE,
    CONF_FLAT_HOURS,
    CONF_FLOW_OFFSET_HISTORY_DAYS,
    CONF_FLOW_OFFSET_SAMPLES,
    CONF_FREE_CHLORINE_MAX_AGE,
    CONF_FREE_CHLORINE_TARGET,
    CONF_FROST_HYSTERESIS,
    CONF_FROST_PROTECTION,
    CONF_FROST_TEMPERATURE,
    CONF_GRANULAR_CONCENTRATION,
    CONF_GRANULAR_PRICE_SENSOR,
    CONF_GRANULAR_TYPE,
    CONF_GRID_POWER_SENSOR,
    CONF_GUST_SENSOR,
    CONF_HEALTH_RESPONSE_FAIR,
    CONF_HEALTH_RESPONSE_GOOD,
    CONF_HEALTH_SLOPE_FAIR,
    CONF_HEALTH_SLOPE_GOOD,
    CONF_HOLD_MAX,
    CONF_IMPORT_HISTORY,
    CONF_INTERLOCK_ALL_DOSES,
    CONF_IRRADIANCE_SENSOR,
    CONF_KIT_CHLORINE_SCALE,
    CONF_KIT_CHLORINE_UNCERTAINTY,
    CONF_KIT_PH_SCALE,
    CONF_KIT_PH_UNCERTAINTY,
    CONF_KIT_PHOTO_AI_TASK,
    CONF_KIT_PHOTO_AUTO_LOG,
    CONF_KIT_PHOTO_KEEP_MINUTES,
    CONF_KIT_PRIORITY_HOURS,
    CONF_KIT_PROFILE,
    CONF_LEAF_WIND_GUST,
    CONF_MANAGE_SWITCH,
    CONF_MANUAL_DOSE_FLOW_WAIT,
    CONF_MANUAL_MIX_MINUTES,
    CONF_MAX_HOURS,
    CONF_MIN_FLOW_MINUTES,
    CONF_MIN_HOURS,
    CONF_MIN_TURNOVERS,
    CONF_NOTICE_GRACE_MINUTES,
    CONF_NOTICE_MAX_PER_HOUR,
    CONF_NOTICE_REMINDER_HOURS,
    CONF_NOTICE_STABLE_MINUTES,
    CONF_NOTIFY_SERVICE,
    CONF_OCCUPANCY_ENTITY,
    CONF_ORP_ALARM_HIGH,
    CONF_ORP_ALARM_LOW,
    CONF_ORP_ANCHOR_HOURS,
    CONF_ORP_BAND_HIGH,
    CONF_ORP_BAND_LOW,
    CONF_ORP_CALIBRATION_ACCEPT,
    CONF_ORP_CALIBRATION_BUTTONS,
    CONF_ORP_FLOW_OFFSET_MANUAL,
    CONF_ORP_FLOW_OFFSET_MAX,
    CONF_ORP_FLOW_OFFSET_MODE,
    CONF_ORP_FLOW_OFFSET_SPREAD,
    CONF_ORP_HYSTERESIS,
    CONF_ORP_KIT_TOLERANCE,
    CONF_ORP_PROBE_INSTALLED,
    CONF_ORP_PROBE_LIFE,
    CONF_ORP_PROBE_RECALIBRATION,
    CONF_ORP_PROBE_TYPE,
    CONF_ORP_REFERENCE_TOLERANCE,
    CONF_ORP_SECONDARY_THRESHOLD,
    CONF_ORP_SENSOR,
    CONF_ORP_SETPOINT,
    CONF_ORP_STABLE_TOLERANCE,
    CONF_ORP_STANDARD,
    CONF_ORP_VALID_MAX,
    CONF_ORP_VALID_MIN,
    CONF_PH_ALARM_HIGH,
    CONF_PH_ALARM_LOW,
    CONF_PH_BAND_HIGH,
    CONF_PH_BAND_LOW,
    CONF_PH_CALIBRATION_ACCEPT,
    CONF_PH_CALIBRATION_BUTTONS,
    CONF_PH_FLOW_OFFSET_MANUAL,
    CONF_PH_FLOW_OFFSET_MAX,
    CONF_PH_FLOW_OFFSET_MODE,
    CONF_PH_FLOW_OFFSET_SPREAD,
    CONF_PH_HYSTERESIS,
    CONF_PH_INCREASER_DOSE,
    CONF_PH_INCREASER_PRICE_SENSOR,
    CONF_PH_INCREASER_TYPE,
    CONF_PH_NATURAL_DRIFT,
    CONF_PH_PROBE_INSTALLED,
    CONF_PH_PROBE_LIFE,
    CONF_PH_PROBE_RECALIBRATION,
    CONF_PH_PROBE_TYPE,
    CONF_PH_REFERENCE_TOLERANCE,
    CONF_PH_SECONDARY_THRESHOLD,
    CONF_PH_SENSOR,
    CONF_PH_SETPOINT,
    CONF_PH_STABLE_TOLERANCE,
    CONF_PH_UP_MARGIN,
    CONF_PH_UP_MAX_STEP,
    CONF_PH_VALID_MAX,
    CONF_PH_VALID_MIN,
    CONF_PLAN_SENSOR,
    CONF_POOL_CAMERA,
    CONF_POOL_COVER,
    CONF_POOL_DEEP_PERCENT,
    CONF_POOL_DEPTH_MAX,
    CONF_POOL_DEPTH_MIN,
    CONF_POOL_DIAMETER,
    CONF_POOL_EXTRA_SURFACE,
    CONF_POOL_LENGTH,
    CONF_POOL_PROFILE,
    CONF_POOL_SHALLOW_PERCENT,
    CONF_POOL_SHAPE,
    CONF_POOL_STEPS_DEPTH,
    CONF_POOL_STEPS_RADIUS,
    CONF_POOL_STEPS_SURFACE,
    CONF_POOL_SURFACE,
    CONF_POOL_VOLUME,
    CONF_POOL_WIDTH,
    CONF_PRICE_BUY_FIXED,
    CONF_PRICE_BUY_SENSOR,
    CONF_PRICE_SELL_FIXED,
    CONF_PRICE_SELL_SENSOR,
    CONF_PRIME_MAX_MINUTES,
    CONF_PRIME_VOLUME,
    CONF_PROBE_REMINDER_HOURS,
    CONF_PROBE_WARNING_DAYS,
    CONF_PRODUCT_GAP,
    CONF_PUMP_FLOW,
    CONF_PUMP_NOMINAL_POWER,
    CONF_PUMP_POWER_SENSOR,
    CONF_PUMP_POWER_THRESHOLD,
    CONF_PUMP_RUNNING_ENTITY,
    CONF_PUMP_SWITCH,
    CONF_PUMP_VOLTAGE_SENSOR,
    CONF_QUALITY_MAX_EXTRA_HOURS,
    CONF_QUALITY_MAX_REDUCTION,
    CONF_QUALITY_STABLE_DAYS,
    CONF_RAIN_EXTRA_HOURS,
    CONF_RAIN_SENSOR,
    CONF_RAIN_THRESHOLD,
    CONF_READING_MAX_AGE,
    CONF_READING_REQUEST_HOURS,
    CONF_RECALC_DELTA,
    CONF_RESPONSE_MAX_DEVIATION,
    CONF_RESPONSE_MEMORY_DAYS,
    CONF_REST_SETTLE_MAX_MINUTES,
    CONF_REST_SETTLE_MINUTES,
    CONF_RINSE_SECONDS,
    CONF_SCALE_TOLERANCE,
    CONF_SECONDARY_CHLORINE_SENSOR,
    CONF_SECONDARY_HOURS,
    CONF_SECONDARY_ORP_SENSOR,
    CONF_SECONDARY_PH_SENSOR,
    CONF_SECONDARY_TEMPERATURE_SENSOR,
    CONF_SMART_MIN_SHARE,
    CONF_SOLAR_EXTRA_HOURS,
    CONF_START_SETTLE_MAX_MINUTES,
    CONF_START_SETTLE_MINUTES,
    CONF_START_SETTLE_ORP,
    CONF_START_SETTLE_PH,
    CONF_SUCTION_DEFAULT,
    CONF_SWIM_WAIT_MINUTES,
    CONF_TABLET_CONCENTRATION,
    CONF_TABLET_DAYS,
    CONF_TABLET_TYPE,
    CONF_TABLET_WEIGHT,
    CONF_TABLETS_PRICE_SENSOR,
    CONF_TASK_REMINDER_HOURS,
    CONF_TEMPERATURE_MAX_AGE,
    CONF_TEMPERATURE_MIN_RUN,
    CONF_UV_SENSOR,
    CONF_VALIDATION_CHECKS,
    CONF_VALIDATION_DAYS,
    CONF_VERY_BAD_ORP,
    CONF_VERY_BAD_PH,
    CONF_WATER_TEMPERATURE_SENSOR,
    CONF_WATER_TEST_DAYS,
    CONF_WEATHER_AIR_INCREASE,
    CONF_WEATHER_AIR_MAX_INCREASE,
    CONF_WEATHER_AIR_THRESHOLD,
    CONF_WEATHER_ALERT_ENTITIES,
    CONF_WEATHER_DUST,
    CONF_WEATHER_DUST_THRESHOLD,
    CONF_WEATHER_ENTITY,
    CONF_WEATHER_EXTRA_HOURS,
    CONF_WEATHER_GUST,
    CONF_WEATHER_HEAT,
    CONF_WEATHER_IRRADIATION_HIGH,
    CONF_WEATHER_IRRADIATION_LOW,
    CONF_WEATHER_LEAD_HOURS,
    CONF_WEATHER_MAX_INCREASE,
    CONF_WEATHER_MUD_HOURS,
    CONF_WEATHER_RAIN_DAY,
    CONF_WEATHER_RAIN_HOUR,
    CONF_WEATHER_STORM_STOP,
    CONF_WEATHER_UV,
    CONF_WEATHER_UV_HIGH,
    CONF_WEATHER_UV_LOW,
    CONF_WINTER_HOURS,
    CONF_WINTER_TEMPERATURE,
    CONF_ZERO_CHLORINE_ORP,
    CONFIG_ENTRY_MINOR_VERSION,
    CONFIG_ENTRY_VERSION,
    DEFAULT_NAME,
    DEFAULT_PARAMETERS,
    DOMAIN,
    PROBE_PH,
    PROBES,
    PRODUCT_ACID,
    PRODUCT_CHLORINE,
    PRODUCT_TYPE_KEYS,
    PRODUCTS,
    SUGGESTED_ACTIONS,
    SUGGESTED_ENTITIES,
)
from .messages import text
from .model.acid import ACID_TYPES
from .model.calibration import INCREASER_GRAMS, INCREASER_TYPES, increaser_unit
from .model.filter_power import SUCTION_POSITIONS
from .model.flow_offset import MODES as FLOW_OFFSET_MODES
from .model.geometry import (
    PROFILE_FLAT_SLOPE_FLAT,
    PROFILES,
    SHAPE_FREEFORM,
    SHAPE_L,
    SHAPE_OVAL,
    SHAPE_RECTANGULAR,
    SHAPE_ROUND,
    SHAPES,
)
from .model.kit_photo import PROFILES as KIT_PROFILES, parse_scale
from .model.manual_products import GRANULAR_TYPES, TABLET_TYPES
from .model.probes import PROBE_TYPES
from .model.products import (
    ACID_DEFAULTS,
    CAPACITY_UNITS,
    CHLORINE_DEFAULTS,
    CHLORINE_TYPES,
)
from .model.warnings import jwt_expiry

ON_OFF_DOMAINS = ["binary_sensor", "input_boolean", "switch"]


def _entity(domains: list[str] | str, multiple: bool = False) -> Selector:
    return EntitySelector(EntitySelectorConfig(domain=domains, multiple=multiple))


def _number(
    minimum: float, maximum: float, step: float | str, unit: str | None = None
) -> Selector:
    config = NumberSelectorConfig(
        min=minimum, max=maximum, step=step, mode=NumberSelectorMode.BOX
    )
    if unit is not None:
        config["unit_of_measurement"] = unit
    return NumberSelector(config)


def _select(options: list[str], translation_key: str) -> Selector:
    return SelectSelector(
        SelectSelectorConfig(
            options=options,
            translation_key=translation_key,
            mode=SelectSelectorMode.DROPDOWN,
        )
    )


HOURS = UnitOfTime.HOURS
MINUTES = UnitOfTime.MINUTES
CELSIUS = UnitOfTemperature.CELSIUS
MILLILITERS = UnitOfVolume.MILLILITERS
MILLIVOLT = UnitOfElectricPotential.MILLIVOLT
METERS = "m"
SQUARE_METERS = "m²"

# Selector of every field of the flows. A field is required when it is in
# REQUIRED_FIELDS; any other can be left empty (stored as None).
FIELDS: dict[str, Callable[[], Selector]] = {
    CONF_NAME: TextSelector,
    # Pump
    CONF_PUMP_SWITCH: lambda: _entity(["switch", "input_boolean"]),
    CONF_PUMP_RUNNING_ENTITY: lambda: _entity([*ON_OFF_DOMAINS, "sensor"]),
    CONF_PUMP_POWER_THRESHOLD: lambda: _number(1, 5000, 1, UnitOfPower.WATT),
    CONF_WATER_TEMPERATURE_SENSOR: lambda: _entity("sensor"),
    CONF_MANAGE_SWITCH: lambda: _entity(["switch", "input_boolean"]),
    CONF_PLAN_SENSOR: lambda: _entity("sensor"),
    # Dosing controller
    CONF_PH_SENSOR: lambda: _entity("sensor"),
    CONF_ORP_SENSOR: lambda: _entity("sensor"),
    CONF_ACID_COUNTER: lambda: _entity("sensor"),
    CONF_CHLORINE_COUNTER: lambda: _entity("sensor"),
    CONF_ACID_PUMP_STATE: lambda: _entity(ON_OFF_DOMAINS),
    CONF_CHLORINE_PUMP_STATE: lambda: _entity(ON_OFF_DOMAINS),
    CONF_ACID_DOSE_ACTION: TextSelector,
    CONF_ACID_STOP_ACTION: TextSelector,
    CONF_CHLORINE_DOSE_ACTION: TextSelector,
    CONF_CHLORINE_STOP_ACTION: TextSelector,
    CONF_PH_CALIBRATION_BUTTONS: lambda: _entity("button", multiple=True),
    CONF_ORP_CALIBRATION_BUTTONS: lambda: _entity("button", multiple=True),
    # Environment
    CONF_SECONDARY_PH_SENSOR: lambda: _entity("sensor"),
    CONF_SECONDARY_ORP_SENSOR: lambda: _entity("sensor"),
    CONF_SECONDARY_CHLORINE_SENSOR: lambda: _entity("sensor"),
    CONF_SECONDARY_TEMPERATURE_SENSOR: lambda: _entity("sensor"),
    CONF_AIR_TEMPERATURE_SENSOR: lambda: _entity("sensor"),
    CONF_IRRADIANCE_SENSOR: lambda: _entity("sensor"),
    CONF_UV_SENSOR: lambda: _entity("sensor"),
    CONF_CLOUD_SENSOR: lambda: _entity("sensor"),
    CONF_ENVIRONMENT_MAX_AGE: lambda: _number(1, 720, 1, MINUTES),
    CONF_ACID_SCALE: lambda: _entity("sensor"),
    CONF_CHLORINE_SCALE: lambda: _entity("sensor"),
    # Pool
    CONF_POOL_SHAPE: lambda: _select(SHAPES, "pool_shape"),
    CONF_POOL_LENGTH: lambda: _number(0.5, 100, 0.01, METERS),
    CONF_POOL_WIDTH: lambda: _number(0.5, 50, 0.01, METERS),
    CONF_POOL_DIAMETER: lambda: _number(0.5, 50, 0.01, METERS),
    CONF_POOL_SURFACE: lambda: _number(0.5, 5000, 0.1, SQUARE_METERS),
    CONF_POOL_DEPTH_MIN: lambda: _number(0.1, 6, 0.01, METERS),
    CONF_POOL_DEPTH_MAX: lambda: _number(0.1, 6, 0.01, METERS),
    CONF_POOL_PROFILE: lambda: _select(PROFILES, "pool_profile"),
    CONF_POOL_SHALLOW_PERCENT: lambda: _number(0, 100, 1, PERCENTAGE),
    CONF_POOL_DEEP_PERCENT: lambda: _number(0, 100, 1, PERCENTAGE),
    CONF_POOL_STEPS_RADIUS: lambda: _number(0.1, 10, 0.01, METERS),
    CONF_POOL_STEPS_SURFACE: lambda: _number(0.1, 200, 0.1, SQUARE_METERS),
    CONF_POOL_STEPS_DEPTH: lambda: _number(0.05, 3, 0.01, METERS),
    CONF_POOL_EXTRA_SURFACE: lambda: _number(0.1, 1000, 0.1, SQUARE_METERS),
    CONF_POOL_VOLUME: lambda: _number(0.5, 5000, 0.1, "m³"),
    CONF_PUMP_FLOW: lambda: _number(0.5, 200, 0.1, "m³/h"),
    CONF_RAIN_SENSOR: lambda: _entity(["sensor", "binary_sensor"]),
    CONF_BATHERS_ENTITY: lambda: _entity(ON_OFF_DOMAINS),
    CONF_OCCUPANCY_ENTITY: lambda: _entity(ON_OFF_DOMAINS),
    CONF_WEATHER_ENTITY: lambda: _entity("weather"),
    CONF_NOTIFY_SERVICE: TextSelector,
    CONF_NOTICE_REMINDER_HOURS: lambda: _number(0, 168, 1, HOURS),
    CONF_NOTICE_STABLE_MINUTES: lambda: _number(0, 120, 1, MINUTES),
    CONF_NOTICE_MAX_PER_HOUR: lambda: _number(0, 60, 1),
    CONF_NOTICE_GRACE_MINUTES: lambda: _number(0, 120, 1, MINUTES),
    CONF_IMPORT_HISTORY: BooleanSelector,
    # Filtration
    CONF_TEMPERATURE_MIN_RUN: lambda: _number(0, 120, 1, MINUTES),
    CONF_TEMPERATURE_MAX_AGE: lambda: _number(1, 240, 1, HOURS),
    CONF_DIVISOR: lambda: _number(1, 5, 0.1),
    CONF_MIN_HOURS: lambda: _number(0, 24, 0.5, HOURS),
    CONF_MAX_HOURS: lambda: _number(0.5, 24, 0.5, HOURS),
    CONF_WINTER_TEMPERATURE: lambda: _number(0, 25, 0.5, CELSIUS),
    CONF_WINTER_HOURS: lambda: _number(0, 24, 0.5, HOURS),
    CONF_SOLAR_EXTRA_HOURS: lambda: _number(0, 12, 0.5, HOURS),
    CONF_CHEMISTRY_URGENCY_MAX_HOURS: lambda: _number(0, 12, 0.5, HOURS),
    CONF_CHEMISTRY_URGENCY_GRID: BooleanSelector,
    CONF_FALLBACK_HOURS: lambda: _number(0, 24, 0.5, HOURS),
    CONF_AWAY_HOURS: lambda: _number(0, 24, 0.5, HOURS),
    CONF_RECALC_DELTA: lambda: _number(0.5, 10, 0.5, CELSIUS),
    CONF_SMART_MIN_SHARE: lambda: _number(25, 100, 5, PERCENTAGE),
    CONF_WEATHER_UV_LOW: lambda: _number(0, 15, 0.5),
    CONF_WEATHER_UV_HIGH: lambda: _number(0, 15, 0.5),
    CONF_WEATHER_IRRADIATION_LOW: lambda: _number(0, 12, 0.5, "kWh/m²"),
    CONF_WEATHER_IRRADIATION_HIGH: lambda: _number(0, 12, 0.5, "kWh/m²"),
    CONF_WEATHER_MAX_INCREASE: lambda: _number(0, 100, 5, PERCENTAGE),
    CONF_WEATHER_AIR_THRESHOLD: lambda: _number(15, 45, 0.5, "°C"),
    CONF_WEATHER_AIR_INCREASE: lambda: _number(0, 10, 0.5, "%/°C"),
    CONF_WEATHER_AIR_MAX_INCREASE: lambda: _number(0, 50, 5, PERCENTAGE),
    CONF_QUALITY_MAX_EXTRA_HOURS: lambda: _number(0, 8, 0.5, HOURS),
    CONF_QUALITY_MAX_REDUCTION: lambda: _number(0, 4, 0.5, HOURS),
    CONF_QUALITY_STABLE_DAYS: lambda: _number(1, 30, 1, "d"),
    CONF_DAY_START: TimeSelector,
    CONF_DEADLINE: TimeSelector,
    # Bottles
    CONF_ACID_CAPACITY: lambda: _number(0.5, 1000, 0.1),
    CONF_CHLORINE_CAPACITY: lambda: _number(0.5, 1000, 0.1),
    CONF_ACID_CAPACITY_UNIT: lambda: _select(CAPACITY_UNITS, "capacity_unit"),
    CONF_CHLORINE_CAPACITY_UNIT: lambda: _select(CAPACITY_UNITS, "capacity_unit"),
    CONF_ACID_RULE_VOLUME: lambda: _number(0.01, 100, 0.01, UnitOfVolume.LITERS),
    CONF_ACID_RULE_PH: lambda: _number(0.05, 2, 0.05, "pH"),
    CONF_ACID_RULE_WATER: lambda: _number(1, 1000, 1, "m³"),
    CONF_CHLORINE_TYPE: lambda: _select(CHLORINE_TYPES, "chlorine_type"),
    CONF_CHLORINE_DENSITY: lambda: _number(0.5, 2.5, 0.001, "g/mL"),
    # Dose ratio
    CONF_FREE_CHLORINE_TARGET: lambda: _number(0.2, 10, 0.1, "ppm"),
    CONF_FREE_CHLORINE_MAX_AGE: lambda: _number(1, 168, 1, HOURS),
    CONF_DOSE_FRACTION: lambda: _number(10, 100, 5, PERCENTAGE),
    CONF_RESPONSE_MEMORY_DAYS: lambda: _number(3, 90, 1, UnitOfTime.DAYS),
    CONF_RESPONSE_MAX_DEVIATION: lambda: _number(10, 200, 5, PERCENTAGE),
    CONF_CHLORINE_PH_EFFECT: lambda: _number(0, 0.5, 0.005, "pH/L"),
    CONF_PH_NATURAL_DRIFT: lambda: _number(-0.5, 0.5, 0.01, "pH/d"),
    CONF_ACID_DOSE_FACTOR: lambda: _number(0.05, 20, 0.001),
    CONF_CHLORINE_DOSE_FACTOR: lambda: _number(0.05, 20, 0.001),
    CONF_ACID_CONCENTRATION: lambda: _number(0, 100, 0.1, PERCENTAGE),
    CONF_CHLORINE_CONCENTRATION: lambda: _number(0, 100, 0.1, PERCENTAGE),
    CONF_ACID_INITIAL_CONSUMED: lambda: _number(0, 1000000, 1, MILLILITERS),
    CONF_CHLORINE_INITIAL_CONSUMED: lambda: _number(0, 1000000, 1, MILLILITERS),
    CONF_BOTTLE_LOW_PERCENT: lambda: _number(0, 90, 1, PERCENTAGE),
    CONF_BOTTLE_LOW_DAYS: lambda: _number(0, 90, 1, UnitOfTime.DAYS),
    CONF_BOTTLE_LOW_MIN_HISTORY: lambda: _number(0, 60, 1, UnitOfTime.DAYS),
    CONF_ACID_TYPE: lambda: _select(ACID_TYPES, "acid_type"),
    CONF_ACID_DENSITY: lambda: _number(0.5, 2.5, 0.001, "g/mL"),
    CONF_ACID_MAX_FLOW_RATE: lambda: _number(1, 1000, 1, "mL/min"),
    CONF_CHLORINE_MAX_FLOW_RATE: lambda: _number(1, 1000, 1, "mL/min"),
    # Chemistry
    CONF_MIN_FLOW_MINUTES: lambda: _number(1, 120, 1, MINUTES),
    CONF_READING_MAX_AGE: lambda: _number(1, 120, 1, MINUTES),
    CONF_KIT_PRIORITY_HOURS: lambda: _number(0, 24, 0.5, HOURS),
    CONF_CHLORINE_MAX_FREE: lambda: _number(1, 5, 0.1, "ppm"),
    CONF_CHLORINE_TEST_DAYS: lambda: _number(1, 60, 1, UnitOfTime.DAYS),
    CONF_ORP_ANCHOR_HOURS: lambda: _number(0, 336, 1, HOURS),
    CONF_START_SETTLE_MINUTES: lambda: _number(0, 60, 1, MINUTES),
    CONF_START_SETTLE_PH: lambda: _number(0.005, 0.5, 0.005, "pH"),
    CONF_START_SETTLE_ORP: lambda: _number(1, 50, 1, "mV"),
    CONF_START_SETTLE_MAX_MINUTES: lambda: _number(15, 360, 5, MINUTES),
    # What a probe reads more with the pump running than at rest.
    CONF_PH_FLOW_OFFSET_MODE: lambda: _select(FLOW_OFFSET_MODES, "flow_offset_mode"),
    CONF_PH_FLOW_OFFSET_MANUAL: lambda: _number(-2, 2, 0.01, "pH"),
    CONF_PH_FLOW_OFFSET_MAX: lambda: _number(0.05, 2, 0.05, "pH"),
    CONF_PH_FLOW_OFFSET_SPREAD: lambda: _number(0.01, 1, 0.01, "pH"),
    CONF_ORP_FLOW_OFFSET_MODE: lambda: _select(FLOW_OFFSET_MODES, "flow_offset_mode"),
    CONF_ORP_FLOW_OFFSET_MANUAL: lambda: _number(-200, 200, 1, "mV"),
    CONF_ORP_FLOW_OFFSET_MAX: lambda: _number(5, 200, 5, "mV"),
    CONF_ORP_FLOW_OFFSET_SPREAD: lambda: _number(1, 100, 1, "mV"),
    CONF_REST_SETTLE_MINUTES: lambda: _number(10, 240, 5, MINUTES),
    CONF_REST_SETTLE_MAX_MINUTES: lambda: _number(30, 720, 10, MINUTES),
    CONF_FLOW_OFFSET_SAMPLES: lambda: _number(3, 30, 1),
    CONF_FLOW_OFFSET_HISTORY_DAYS: lambda: _number(1, 60, 1, "d"),
    CONF_PRODUCT_GAP: lambda: _number(0, 240, 1, MINUTES),
    CONF_CHLORINE_MAX_PH: lambda: _number(6.5, 9, 0.05, "pH"),
    CONF_ALARM_DELAY: lambda: _number(0, 720, 1, MINUTES),
    CONF_DOSE_VOLUME_FIELD: TextSelector,
    CONF_DOSE_DURATION_FIELD: TextSelector,
    CONF_INTERLOCK_ALL_DOSES: BooleanSelector,
    CONF_MANUAL_DOSE_FLOW_WAIT: lambda: _number(0, 60, 0.5, MINUTES),
    CONF_PH_SETPOINT: lambda: _number(6.5, 8.5, 0.05, "pH"),
    CONF_PH_HYSTERESIS: lambda: _number(0.02, 1, 0.01, "pH"),
    CONF_PH_BAND_LOW: lambda: _number(6, 9, 0.05, "pH"),
    CONF_PH_BAND_HIGH: lambda: _number(6, 9, 0.05, "pH"),
    CONF_PH_ALARM_LOW: lambda: _number(5, 9, 0.05, "pH"),
    CONF_PH_ALARM_HIGH: lambda: _number(6, 10, 0.05, "pH"),
    CONF_PH_VALID_MIN: lambda: _number(0, 14, 0.1, "pH"),
    CONF_PH_VALID_MAX: lambda: _number(0, 14, 0.1, "pH"),
    CONF_ORP_SETPOINT: lambda: _number(300, 900, 5, MILLIVOLT),
    CONF_ORP_HYSTERESIS: lambda: _number(1, 200, 1, MILLIVOLT),
    CONF_ORP_BAND_LOW: lambda: _number(100, 1000, 5, MILLIVOLT),
    CONF_ORP_BAND_HIGH: lambda: _number(100, 1000, 5, MILLIVOLT),
    CONF_ORP_ALARM_LOW: lambda: _number(0, 1000, 5, MILLIVOLT),
    CONF_ORP_ALARM_HIGH: lambda: _number(100, 1200, 5, MILLIVOLT),
    CONF_ORP_VALID_MIN: lambda: _number(-500, 1500, 5, MILLIVOLT),
    CONF_ORP_VALID_MAX: lambda: _number(-500, 1500, 5, MILLIVOLT),
    CONF_ACID_MIN_DOSE: lambda: _number(1, 2000, 1, MILLILITERS),
    CONF_ACID_MAX_DOSE: lambda: _number(1, 2000, 1, MILLILITERS),
    CONF_ACID_FIXED_DOSE: lambda: _number(1, 2000, 1, MILLILITERS),
    CONF_ACID_DAILY_LIMIT: lambda: _number(0, 20000, 10, MILLILITERS),
    CONF_ACID_MIXING_MINUTES: lambda: _number(5, 480, 1, MINUTES),
    CONF_ACID_FLOW_RATE: lambda: _number(1, 1000, 1, "mL/min"),
    CONF_ACID_MIN_EFFECT: lambda: _number(0.01, 1, 0.01, "pH"),
    CONF_CHLORINE_MIN_DOSE: lambda: _number(1, 2000, 1, MILLILITERS),
    CONF_CHLORINE_MAX_DOSE: lambda: _number(1, 2000, 1, MILLILITERS),
    CONF_CHLORINE_FIXED_DOSE: lambda: _number(1, 2000, 1, MILLILITERS),
    CONF_CHLORINE_DAILY_LIMIT: lambda: _number(0, 20000, 10, MILLILITERS),
    CONF_CHLORINE_MIXING_MINUTES: lambda: _number(5, 480, 1, MINUTES),
    CONF_CHLORINE_FLOW_RATE: lambda: _number(1, 1000, 1, "mL/min"),
    CONF_CHLORINE_MIN_EFFECT: lambda: _number(1, 100, 1, MILLIVOLT),
    # Probes
    CONF_PH_PROBE_TYPE: lambda: _select(PROBE_TYPES, "probe_type"),
    CONF_PH_PROBE_LIFE: lambda: _number(1, 120, 1, UnitOfTime.MONTHS),
    CONF_PH_PROBE_RECALIBRATION: lambda: _number(1, 60, 1, UnitOfTime.MONTHS),
    CONF_PH_PROBE_INSTALLED: DateSelector,
    CONF_ORP_PROBE_TYPE: lambda: _select(PROBE_TYPES, "probe_type"),
    CONF_ORP_PROBE_LIFE: lambda: _number(1, 120, 1, UnitOfTime.MONTHS),
    CONF_ORP_PROBE_RECALIBRATION: lambda: _number(1, 60, 1, UnitOfTime.MONTHS),
    CONF_ORP_PROBE_INSTALLED: DateSelector,
    CONF_PH_REFERENCE_TOLERANCE: lambda: _number(0.05, 1, 0.01, "pH"),
    CONF_ORP_REFERENCE_TOLERANCE: lambda: _number(5, 300, 1, MILLIVOLT),
    CONF_PH_SECONDARY_THRESHOLD: lambda: _number(0.05, 2, 0.01, "pH"),
    CONF_ORP_SECONDARY_THRESHOLD: lambda: _number(5, 400, 1, MILLIVOLT),
    CONF_SECONDARY_HOURS: lambda: _number(0.5, 48, 0.5, HOURS),
    CONF_FLAT_HOURS: lambda: _number(1, 240, 1, HOURS),
    CONF_PROBE_WARNING_DAYS: lambda: _number(0, 90, 1, UnitOfTime.DAYS),
    CONF_ORP_KIT_TOLERANCE: lambda: _number(50, 400, 5, MILLIVOLT),
    # Cooperative mode with an energy coordinator (SolarSplit)
    CONF_COOPERATIVE: BooleanSelector,
    CONF_HOLD_MAX: lambda: _number(5, 240, 1, MINUTES),
    CONF_READING_REQUEST_HOURS: lambda: _number(0, 72, 0.5, HOURS),
    CONF_CHLORINE_EVENING: BooleanSelector,
    CONF_VERY_BAD_PH: lambda: _number(7, 9, 0.05, "pH"),
    CONF_VERY_BAD_ORP: lambda: _number(200, 800, 5, MILLIVOLT),
    # Good practice
    CONF_MIN_TURNOVERS: lambda: _number(0, 6, 0.1),
    CONF_FROST_PROTECTION: BooleanSelector,
    CONF_FROST_TEMPERATURE: lambda: _number(-5, 10, 0.5, CELSIUS),
    CONF_FROST_HYSTERESIS: lambda: _number(0.5, 5, 0.5, CELSIUS),
    CONF_WATER_TEST_DAYS: lambda: _number(0, 90, 1, UnitOfTime.DAYS),
    CONF_PROBE_REMINDER_HOURS: lambda: _number(0, 168, 1, HOURS),
    CONF_CYA_LIMIT: lambda: _number(20, 150, 5, "ppm"),
    CONF_SWIM_WAIT_MINUTES: lambda: _number(0, 240, 5, MINUTES),
    CONF_RAIN_THRESHOLD: lambda: _number(0, 100, 1, "mm"),
    CONF_RAIN_EXTRA_HOURS: lambda: _number(0, 6, 0.5, HOURS),
    CONF_SCALE_TOLERANCE: lambda: _number(10, 90, 5, "%"),
    CONF_ACID_SCALE_TARE: lambda: _number(0, 20000, 1, "g"),
    CONF_CHLORINE_SCALE_TARE: lambda: _number(0, 20000, 1, "g"),
    # Filter
    CONF_FILTER_HOURS: lambda: _number(0, 1000, 1, HOURS),
    CONF_FILTER_PRESSURE_SENSOR: lambda: _entity("sensor"),
    CONF_FILTER_PRESSURE_MAX: lambda: _number(0, 100, 0.05),
    CONF_PUMP_POWER_SENSOR: lambda: _entity("sensor"),
    CONF_PUMP_VOLTAGE_SENSOR: lambda: _entity("sensor"),
    CONF_FILTER_CLOG_DROP: lambda: _number(2, 50, 1, "%"),
    CONF_FILTER_NO_FLOW_SHARE: lambda: _number(5, 90, 5, "%"),
    CONF_FILTER_NO_FLOW_WATTS: lambda: _number(0, 2000, 5, "W"),
    CONF_FILTER_RISE: lambda: _number(2, 100, 1, "%"),
    CONF_FILTER_CLEANED_RISE: lambda: _number(0, 30, 0.5, "%"),
    CONF_SUCTION_DEFAULT: lambda: _select(SUCTION_POSITIONS, "suction"),
    CONF_CLEANER_STEP_DROP: lambda: _number(2, 30, 0.5, "%"),
    CONF_CLEANER_STEP_MINUTES: lambda: _number(2, 60, 1, MINUTES),
    CONF_CLEANER_AIR_SWING: lambda: _number(3, 60, 1, "%"),
    CONF_CLEANER_AIR_MINUTES: lambda: _number(2, 30, 1, MINUTES),
    CONF_CLEANER_CAMERA_CHECK: BooleanSelector,
    CONF_POOL_CAMERA: lambda: _entity("camera"),
    CONF_CLEANER_AI_TASK: lambda: _entity("ai_task"),
    CONF_CLEANER_CAMERA_GAP: lambda: _number(2, 60, 1, MINUTES),
    CONF_CLEANER_CAMERA_EVERY: lambda: _number(0.5, 24, 0.5, HOURS),
    CONF_GUST_SENSOR: lambda: _entity("sensor"),
    CONF_LEAF_WIND_GUST: lambda: _number(0, 200, 1, "km/h"),
    # Chlorine added by hand
    CONF_TABLET_TYPE: lambda: _select(TABLET_TYPES, "manual_chlorine_type"),
    CONF_PH_INCREASER_TYPE: lambda: _select(INCREASER_TYPES, "ph_increaser_type"),
    CONF_PH_INCREASER_DOSE: lambda: _increaser_dose(DEFAULT_PARAMETERS),
    # The alkalinity increaser and its range
    CONF_ALKALINITY_INCREASER_DOSE: lambda: _number(50, 1000, 1, "g/10 m³"),
    CONF_ALKALINITY_MIN: lambda: _number(40, 200, 5, "ppm"),
    CONF_ALKALINITY_TARGET: lambda: _number(40, 200, 5, "ppm"),
    CONF_ALKALINITY_MAX: lambda: _number(40, 300, 5, "ppm"),
    CONF_ALKALINITY_MAX_STEP: lambda: _number(5, 50, 1, "ppm"),
    CONF_ALKALINITY_TEST_DAYS: lambda: _number(1, 365, 1, UnitOfTime.DAYS),
    CONF_ALKALINITY_PH_FIRST: lambda: _number(6.0, 7.2, 0.05, "pH"),
    CONF_PH_UP_MARGIN: lambda: _number(0, 0.5, 0.05, "pH"),
    CONF_PH_UP_MAX_STEP: lambda: _number(0.05, 0.3, 0.05, "pH"),
    CONF_MANUAL_MIX_MINUTES: lambda: _number(0, 240, 5, MINUTES),
    # Life cycle of the probes, checks and tasks
    CONF_CALIBRATION_MIN_WAIT: lambda: _number(0, 600, 5, UnitOfTime.SECONDS),
    CONF_CALIBRATION_STABLE_SECONDS: lambda: _number(10, 300, 5, UnitOfTime.SECONDS),
    CONF_PH_STABLE_TOLERANCE: lambda: _number(0.005, 0.2, 0.005, "pH"),
    CONF_ORP_STABLE_TOLERANCE: lambda: _number(0.5, 20, 0.5, MILLIVOLT),
    CONF_CALIBRATION_MAX_MINUTES: lambda: _number(2, 30, 1, MINUTES),
    CONF_CALIBRATION_MIN_READINGS: lambda: _number(0, 20, 1),
    CONF_PH_CALIBRATION_ACCEPT: lambda: _number(0.02, 1, 0.01, "pH"),
    CONF_ORP_CALIBRATION_ACCEPT: lambda: _number(1, 100, 1, MILLIVOLT),
    CONF_PRIME_VOLUME: lambda: _number(5, 500, 5, MILLILITERS),
    CONF_PRIME_MAX_MINUTES: lambda: _number(1, 15, 1, MINUTES),
    CONF_ORP_STANDARD: lambda: _number(100, 600, 1, MILLIVOLT),
    CONF_HEALTH_SLOPE_GOOD: lambda: _number(50, 100, 1, PERCENTAGE),
    CONF_HEALTH_SLOPE_FAIR: lambda: _number(50, 100, 1, PERCENTAGE),
    CONF_HEALTH_RESPONSE_GOOD: lambda: _number(5, 600, 5, UnitOfTime.SECONDS),
    CONF_HEALTH_RESPONSE_FAIR: lambda: _number(5, 1200, 5, UnitOfTime.SECONDS),
    CONF_VALIDATION_CHECKS: lambda: _number(1, 10, 1),
    CONF_VALIDATION_DAYS: lambda: _number(0, 30, 1, UnitOfTime.DAYS),
    CONF_CHECK_START_DAYS: lambda: _number(1, 90, 1, UnitOfTime.DAYS),
    CONF_CHECK_MAX_DAYS: lambda: _number(1, 365, 1, UnitOfTime.DAYS),
    CONF_BIG_CORRECTION_SHARE: lambda: _number(0, 100, 5, PERCENTAGE),
    CONF_KIT_PH_UNCERTAINTY: lambda: _number(0, 1, 0.05, "pH"),
    CONF_KIT_CHLORINE_UNCERTAINTY: lambda: _number(0, 3, 0.1, "ppm"),
    CONF_TASK_REMINDER_HOURS: lambda: _number(0, 168, 1, HOURS),
    # Reading the test kit from a photo
    CONF_KIT_PROFILE: lambda: _select(list(KIT_PROFILES), "kit_profile"),
    CONF_KIT_CHLORINE_SCALE: TextSelector,
    CONF_KIT_PH_SCALE: TextSelector,
    CONF_KIT_PHOTO_AI_TASK: lambda: _entity("ai_task"),
    CONF_KIT_PHOTO_AUTO_LOG: BooleanSelector,
    CONF_KIT_PHOTO_KEEP_MINUTES: lambda: _number(0, 1440, 1, MINUTES),
    # Cost
    CONF_PRICE_BUY_SENSOR: lambda: _entity(["sensor", "input_number", "number"]),
    CONF_PRICE_SELL_SENSOR: lambda: _entity(["sensor", "input_number", "number"]),
    CONF_PRICE_BUY_FIXED: lambda: _number(0, 5, "any"),
    CONF_PRICE_SELL_FIXED: lambda: _number(0, 5, "any"),
    CONF_GRID_POWER_SENSOR: lambda: _entity("sensor"),
    CONF_PUMP_NOMINAL_POWER: lambda: _number(0, 5000, 10, "W"),
    CONF_COST_BALANCE: BooleanSelector,
    CONF_ACID_PRICE_SENSOR: lambda: _entity(["sensor", "input_number", "number"]),
    CONF_CHLORINE_PRICE_SENSOR: lambda: _entity(["sensor", "input_number", "number"]),
    CONF_GRANULAR_PRICE_SENSOR: lambda: _entity(["sensor", "input_number", "number"]),
    CONF_TABLETS_PRICE_SENSOR: lambda: _entity(["sensor", "input_number", "number"]),
    CONF_PH_INCREASER_PRICE_SENSOR: lambda: _entity(
        ["sensor", "input_number", "number"]
    ),
    CONF_ALKALINITY_INCREASER_PRICE_SENSOR: lambda: _entity(
        ["sensor", "input_number", "number"]
    ),
    # Weather episodes
    CONF_WEATHER_ALERT_ENTITIES: lambda: _entity(
        ["binary_sensor", "sensor"], multiple=True
    ),
    CONF_AEMET_API_KEY: lambda: TextSelector(
        TextSelectorConfig(type=TextSelectorType.PASSWORD)
    ),
    CONF_AEMET_REMOVE_KEY: BooleanSelector,
    CONF_AEMET_KEY_NOTICE_DAYS: lambda: _number(0, 90, 1, "d"),
    CONF_AEMET_ZONE: TextSelector,
    CONF_WEATHER_DUST: BooleanSelector,
    CONF_WEATHER_RAIN_HOUR: lambda: _number(0, 100, 0.5, "mm/h"),
    CONF_WEATHER_RAIN_DAY: lambda: _number(0, 300, 1, "mm"),
    CONF_WEATHER_DUST_THRESHOLD: lambda: _number(0, 2000, 5, "µg/m³"),
    CONF_WEATHER_MUD_HOURS: lambda: _number(0, 24, 1, HOURS),
    CONF_WEATHER_GUST: lambda: _number(0, 200, 1, "km/h"),
    CONF_WEATHER_HEAT: lambda: _number(0, 50, 0.5, CELSIUS),
    CONF_WEATHER_UV: lambda: _number(0, 15, 0.5),
    CONF_WEATHER_LEAD_HOURS: lambda: _number(1, 72, 1, HOURS),
    CONF_WEATHER_EXTRA_HOURS: lambda: _number(0, 6, 0.5, HOURS),
    CONF_WEATHER_STORM_STOP: BooleanSelector,
    CONF_POOL_COVER: BooleanSelector,
    # Cleaning mode
    CONF_CLEANING_HOLD_HOURS: lambda: _number(0.5, 8, 0.5, HOURS),
    CONF_BACKWASH_SECONDS: lambda: _number(10, 900, 5, UnitOfTime.SECONDS),
    CONF_RINSE_SECONDS: lambda: _number(5, 600, 5, UnitOfTime.SECONDS),
    CONF_TABLET_CONCENTRATION: lambda: _number(10, 100, 1, "%"),
    CONF_TABLET_WEIGHT: lambda: _number(5, 1000, 5, "g"),
    CONF_TABLET_DAYS: lambda: _number(1, 30, 0.5, UnitOfTime.DAYS),
    CONF_GRANULAR_TYPE: lambda: _select(GRANULAR_TYPES, "manual_chlorine_type"),
    CONF_GRANULAR_CONCENTRATION: lambda: _number(10, 100, 1, "%"),
    CONF_ZERO_CHLORINE_ORP: lambda: _number(200, 650, 5, MILLIVOLT),
}

REQUIRED_FIELDS = {CONF_NAME, CONF_PUMP_SWITCH, CONF_WATER_TEMPERATURE_SENSOR}

STEP_PUMP = (
    CONF_PUMP_SWITCH,
    CONF_PUMP_RUNNING_ENTITY,
    CONF_PUMP_POWER_THRESHOLD,
    CONF_WATER_TEMPERATURE_SENSOR,
    CONF_MANAGE_SWITCH,
    CONF_PLAN_SENSOR,
)
STEP_CONTROLLER = (
    CONF_PH_SENSOR,
    CONF_ORP_SENSOR,
    CONF_ACID_COUNTER,
    CONF_CHLORINE_COUNTER,
    CONF_ACID_PUMP_STATE,
    CONF_CHLORINE_PUMP_STATE,
    CONF_ACID_DOSE_ACTION,
    CONF_ACID_STOP_ACTION,
    CONF_CHLORINE_DOSE_ACTION,
    CONF_CHLORINE_STOP_ACTION,
    CONF_PH_CALIBRATION_BUTTONS,
    CONF_ORP_CALIBRATION_BUTTONS,
    CONF_ACID_SCALE,
    CONF_CHLORINE_SCALE,
)
STEP_POOL = (
    CONF_POOL_SHAPE,
    CONF_POOL_LENGTH,
    CONF_POOL_WIDTH,
    CONF_POOL_DIAMETER,
    CONF_POOL_SURFACE,
    CONF_POOL_DEPTH_MIN,
    CONF_POOL_DEPTH_MAX,
    CONF_POOL_PROFILE,
    CONF_POOL_SHALLOW_PERCENT,
    CONF_POOL_DEEP_PERCENT,
    CONF_POOL_STEPS_RADIUS,
    CONF_POOL_STEPS_SURFACE,
    CONF_POOL_STEPS_DEPTH,
    CONF_POOL_EXTRA_SURFACE,
    CONF_POOL_VOLUME,
    CONF_PUMP_FLOW,
)
STEP_ENVIRONMENT = (
    CONF_SECONDARY_PH_SENSOR,
    CONF_SECONDARY_ORP_SENSOR,
    CONF_SECONDARY_CHLORINE_SENSOR,
    CONF_SECONDARY_TEMPERATURE_SENSOR,
    CONF_AIR_TEMPERATURE_SENSOR,
    CONF_IRRADIANCE_SENSOR,
    CONF_UV_SENSOR,
    CONF_CLOUD_SENSOR,
    CONF_RAIN_SENSOR,
    CONF_WEATHER_ENTITY,
    CONF_ENVIRONMENT_MAX_AGE,
    CONF_BATHERS_ENTITY,
    CONF_OCCUPANCY_ENTITY,
    CONF_NOTIFY_SERVICE,
    CONF_NOTICE_REMINDER_HOURS,
    CONF_NOTICE_STABLE_MINUTES,
    CONF_NOTICE_MAX_PER_HOUR,
    CONF_NOTICE_GRACE_MINUTES,
    CONF_IMPORT_HISTORY,
)
STEP_FILTRATION = (
    CONF_TEMPERATURE_MIN_RUN,
    CONF_TEMPERATURE_MAX_AGE,
    CONF_DIVISOR,
    CONF_MIN_HOURS,
    CONF_MAX_HOURS,
    CONF_WINTER_TEMPERATURE,
    CONF_WINTER_HOURS,
    CONF_SOLAR_EXTRA_HOURS,
    CONF_CHEMISTRY_URGENCY_MAX_HOURS,
    CONF_CHEMISTRY_URGENCY_GRID,
    CONF_FALLBACK_HOURS,
    CONF_AWAY_HOURS,
    CONF_RECALC_DELTA,
    CONF_SMART_MIN_SHARE,
    CONF_DAY_START,
    CONF_DEADLINE,
)
STEP_AUTOMATIC_HOURS = (
    CONF_WEATHER_UV_LOW,
    CONF_WEATHER_UV_HIGH,
    CONF_WEATHER_IRRADIATION_LOW,
    CONF_WEATHER_IRRADIATION_HIGH,
    CONF_WEATHER_MAX_INCREASE,
    CONF_WEATHER_AIR_THRESHOLD,
    CONF_WEATHER_AIR_INCREASE,
    CONF_WEATHER_AIR_MAX_INCREASE,
    CONF_QUALITY_MAX_EXTRA_HOURS,
    CONF_QUALITY_MAX_REDUCTION,
    CONF_QUALITY_STABLE_DAYS,
)
STEP_BOTTLES = (
    CONF_ACID_TYPE,
    CONF_ACID_CONCENTRATION,
    CONF_ACID_DENSITY,
    CONF_ACID_RULE_VOLUME,
    CONF_ACID_RULE_PH,
    CONF_ACID_RULE_WATER,
    CONF_ACID_CAPACITY,
    CONF_ACID_CAPACITY_UNIT,
    CONF_CHLORINE_TYPE,
    CONF_CHLORINE_CONCENTRATION,
    CONF_CHLORINE_DENSITY,
    CONF_CHLORINE_CAPACITY,
    CONF_CHLORINE_CAPACITY_UNIT,
    CONF_BOTTLE_LOW_PERCENT,
    CONF_BOTTLE_LOW_DAYS,
    CONF_BOTTLE_LOW_MIN_HISTORY,
    CONF_ACID_MAX_FLOW_RATE,
    CONF_CHLORINE_MAX_FLOW_RATE,
)
STEP_BOTTLES_INITIAL = (
    CONF_ACID_TYPE,
    CONF_ACID_CONCENTRATION,
    CONF_ACID_DENSITY,
    CONF_ACID_RULE_VOLUME,
    CONF_ACID_RULE_PH,
    CONF_ACID_RULE_WATER,
    CONF_ACID_CAPACITY,
    CONF_ACID_CAPACITY_UNIT,
    CONF_ACID_INITIAL_CONSUMED,
    CONF_CHLORINE_TYPE,
    CONF_CHLORINE_CONCENTRATION,
    CONF_CHLORINE_DENSITY,
    CONF_CHLORINE_CAPACITY,
    CONF_CHLORINE_CAPACITY_UNIT,
    CONF_CHLORINE_INITIAL_CONSUMED,
)
# The data of each product: what a type of product fills with its typical
# values. The size of the bottle is not among them: it is the user's.
PRODUCT_FIELDS: dict[str, tuple[str, ...]] = {
    PRODUCT_ACID: (
        CONF_ACID_CONCENTRATION,
        CONF_ACID_DENSITY,
        CONF_ACID_RULE_VOLUME,
        CONF_ACID_RULE_PH,
        CONF_ACID_RULE_WATER,
    ),
    PRODUCT_CHLORINE: (CONF_CHLORINE_CONCENTRATION, CONF_CHLORINE_DENSITY),
}
CONF_LOAD_DEFAULTS = "load_defaults"
STEP_LEARNING = (
    CONF_DOSE_FRACTION,
    CONF_RESPONSE_MEMORY_DAYS,
    CONF_RESPONSE_MAX_DEVIATION,
    CONF_PH_NATURAL_DRIFT,
    CONF_CHLORINE_PH_EFFECT,
    CONF_ACID_DOSE_FACTOR,
    CONF_CHLORINE_DOSE_FACTOR,
    CONF_FREE_CHLORINE_TARGET,
    CONF_FREE_CHLORINE_MAX_AGE,
)


def product_defaults(product: str, product_type: str | None) -> dict[str, Any]:
    """Typical values of the fields of a product for one of its types."""
    if product == PRODUCT_ACID:
        typical = ACID_DEFAULTS.get(product_type or "", {})
        rule = typical.get("rule") or (None, None, None)
        return {
            CONF_ACID_CONCENTRATION: typical.get("concentration"),
            CONF_ACID_DENSITY: typical.get("density"),
            CONF_ACID_RULE_VOLUME: rule[0],
            CONF_ACID_RULE_PH: rule[1],
            CONF_ACID_RULE_WATER: rule[2],
        }
    typical = CHLORINE_DEFAULTS.get(product_type or "", {})
    return {
        CONF_CHLORINE_CONCENTRATION: typical.get("concentration"),
        CONF_CHLORINE_DENSITY: typical.get("density"),
    }


def _same(value: Any, default: Any) -> bool:
    if value is None or default is None:
        return value is None
    return abs(float(value) - float(default)) < 1e-6


def with_product_defaults(values: dict[str, Any]) -> dict[str, Any]:
    """Fill the product fields left empty with the typical ones of its type."""
    filled = dict(values)
    for product in PRODUCTS:
        defaults = product_defaults(product, values.get(PRODUCT_TYPE_KEYS[product]))
        for key, default in defaults.items():
            if filled.get(key) is None:
                filled[key] = default
    return filled


def edited_fields(product: str, product_type: str | None, values: dict) -> list[str]:
    """Fields of a product the user changed from the typical ones of a type."""
    defaults = product_defaults(product, product_type)
    return [
        key
        for key, default in defaults.items()
        if values.get(key) is not None and not _same(values[key], default)
    ]


def change_product_type(
    values: dict[str, Any], product: str, old_type: str | None, overwrite: bool
) -> dict[str, Any]:
    """Load the typical values of the type now chosen for a product.

    A field the user had edited is only replaced with ``overwrite``.
    """
    changed = dict(values)
    edited = set(edited_fields(product, old_type, values))
    new = product_defaults(product, values.get(PRODUCT_TYPE_KEYS[product]))
    for key, default in new.items():
        if overwrite or key not in edited:
            changed[key] = default
    return changed


def products_changed(shown: dict[str, Any], values: dict[str, Any]) -> list[str]:
    """Products whose type is not the one the form was shown with."""
    return [
        product
        for product in PRODUCTS
        if values.get(PRODUCT_TYPE_KEYS[product]) != shown.get(product)
    ]


def shown_types(values: dict[str, Any]) -> dict[str, Any]:
    """Type of each product in a set of values."""
    return {product: values.get(PRODUCT_TYPE_KEYS[product]) for product in PRODUCTS}


STEP_CHEMISTRY = (
    CONF_MIN_FLOW_MINUTES,
    CONF_START_SETTLE_MINUTES,
    CONF_START_SETTLE_PH,
    CONF_START_SETTLE_ORP,
    CONF_START_SETTLE_MAX_MINUTES,
    CONF_READING_MAX_AGE,
    CONF_KIT_PRIORITY_HOURS,
    CONF_CHLORINE_MAX_FREE,
    CONF_CHLORINE_TEST_DAYS,
    CONF_ORP_ANCHOR_HOURS,
    CONF_PRODUCT_GAP,
    CONF_CHLORINE_MAX_PH,
    CONF_ALARM_DELAY,
    CONF_DOSE_VOLUME_FIELD,
    CONF_DOSE_DURATION_FIELD,
    CONF_INTERLOCK_ALL_DOSES,
    CONF_MANUAL_DOSE_FLOW_WAIT,
    CONF_PRIME_VOLUME,
    CONF_PRIME_MAX_MINUTES,
)
STEP_PH = (
    CONF_PH_SETPOINT,
    CONF_PH_HYSTERESIS,
    CONF_PH_BAND_LOW,
    CONF_PH_BAND_HIGH,
    CONF_PH_ALARM_LOW,
    CONF_PH_ALARM_HIGH,
    CONF_PH_VALID_MIN,
    CONF_PH_VALID_MAX,
    CONF_ACID_FIXED_DOSE,
    CONF_ACID_MIN_DOSE,
    CONF_ACID_MAX_DOSE,
    CONF_ACID_DAILY_LIMIT,
    CONF_ACID_MIXING_MINUTES,
    CONF_ACID_MIN_EFFECT,
    CONF_ACID_FLOW_RATE,
)
STEP_ORP = (
    CONF_ORP_SETPOINT,
    CONF_ORP_HYSTERESIS,
    CONF_ORP_BAND_LOW,
    CONF_ORP_BAND_HIGH,
    CONF_ORP_ALARM_LOW,
    CONF_ORP_ALARM_HIGH,
    CONF_ORP_VALID_MIN,
    CONF_ORP_VALID_MAX,
    CONF_CHLORINE_FIXED_DOSE,
    CONF_CHLORINE_MIN_DOSE,
    CONF_CHLORINE_MAX_DOSE,
    CONF_CHLORINE_DAILY_LIMIT,
    CONF_CHLORINE_MIXING_MINUTES,
    CONF_CHLORINE_MIN_EFFECT,
    CONF_CHLORINE_FLOW_RATE,
)

STEP_PROBES = (
    CONF_PH_PROBE_TYPE,
    CONF_PH_PROBE_INSTALLED,
    CONF_PH_PROBE_LIFE,
    CONF_PH_PROBE_RECALIBRATION,
    CONF_ORP_PROBE_TYPE,
    CONF_ORP_PROBE_INSTALLED,
    CONF_ORP_PROBE_LIFE,
    CONF_ORP_PROBE_RECALIBRATION,
    CONF_PH_REFERENCE_TOLERANCE,
    CONF_ORP_REFERENCE_TOLERANCE,
    CONF_PH_SECONDARY_THRESHOLD,
    CONF_ORP_SECONDARY_THRESHOLD,
    CONF_SECONDARY_HOURS,
    CONF_FLAT_HOURS,
    CONF_ORP_KIT_TOLERANCE,
    CONF_PROBE_WARNING_DAYS,
    CONF_PH_FLOW_OFFSET_MODE,
    CONF_PH_FLOW_OFFSET_MANUAL,
    CONF_PH_FLOW_OFFSET_MAX,
    CONF_PH_FLOW_OFFSET_SPREAD,
    CONF_ORP_FLOW_OFFSET_MODE,
    CONF_ORP_FLOW_OFFSET_MANUAL,
    CONF_ORP_FLOW_OFFSET_MAX,
    CONF_ORP_FLOW_OFFSET_SPREAD,
    CONF_REST_SETTLE_MINUTES,
    CONF_REST_SETTLE_MAX_MINUTES,
    CONF_FLOW_OFFSET_SAMPLES,
    CONF_FLOW_OFFSET_HISTORY_DAYS,
)

# Steps of the options flow, in the order of the menu.
STEP_COORDINATION = (
    CONF_COOPERATIVE,
    CONF_HOLD_MAX,
    CONF_READING_REQUEST_HOURS,
    CONF_CHLORINE_EVENING,
    CONF_VERY_BAD_PH,
    CONF_VERY_BAD_ORP,
)
STEP_CARE = (
    CONF_MIN_TURNOVERS,
    CONF_FROST_PROTECTION,
    CONF_FROST_TEMPERATURE,
    CONF_FROST_HYSTERESIS,
    CONF_RAIN_THRESHOLD,
    CONF_RAIN_EXTRA_HOURS,
    CONF_WATER_TEST_DAYS,
    CONF_PROBE_REMINDER_HOURS,
    CONF_CYA_LIMIT,
    CONF_SWIM_WAIT_MINUTES,
    CONF_SCALE_TOLERANCE,
    CONF_ACID_SCALE_TARE,
    CONF_CHLORINE_SCALE_TARE,
)
STEP_FILTER = (
    CONF_FILTER_HOURS,
    CONF_FILTER_PRESSURE_SENSOR,
    CONF_FILTER_PRESSURE_MAX,
    CONF_PUMP_POWER_SENSOR,
    CONF_PUMP_VOLTAGE_SENSOR,
    CONF_FILTER_CLOG_DROP,
    CONF_FILTER_NO_FLOW_SHARE,
    CONF_FILTER_NO_FLOW_WATTS,
    CONF_FILTER_RISE,
    CONF_FILTER_CLEANED_RISE,
)
STEP_CLEANER = (
    CONF_SUCTION_DEFAULT,
    CONF_CLEANER_STEP_DROP,
    CONF_CLEANER_STEP_MINUTES,
    CONF_CLEANER_AIR_SWING,
    CONF_CLEANER_AIR_MINUTES,
    CONF_CLEANER_CAMERA_CHECK,
    CONF_POOL_CAMERA,
    CONF_CLEANER_AI_TASK,
    CONF_CLEANER_CAMERA_GAP,
    CONF_CLEANER_CAMERA_EVERY,
)
STEP_MANUAL_PRODUCTS = (
    CONF_TABLET_TYPE,
    CONF_TABLET_CONCENTRATION,
    CONF_TABLET_WEIGHT,
    CONF_TABLET_DAYS,
    CONF_GRANULAR_TYPE,
    CONF_GRANULAR_CONCENTRATION,
    CONF_ZERO_CHLORINE_ORP,
    CONF_PH_INCREASER_TYPE,
    CONF_PH_INCREASER_DOSE,
    CONF_ALKALINITY_INCREASER_DOSE,
    CONF_ALKALINITY_MIN,
    CONF_ALKALINITY_TARGET,
    CONF_ALKALINITY_MAX,
    CONF_ALKALINITY_MAX_STEP,
    CONF_ALKALINITY_TEST_DAYS,
    CONF_ALKALINITY_PH_FIRST,
    CONF_PH_UP_MARGIN,
    CONF_PH_UP_MAX_STEP,
    CONF_MANUAL_MIX_MINUTES,
)
STEP_LIFECYCLE = (
    CONF_CALIBRATION_MIN_WAIT,
    CONF_CALIBRATION_STABLE_SECONDS,
    CONF_PH_STABLE_TOLERANCE,
    CONF_ORP_STABLE_TOLERANCE,
    CONF_CALIBRATION_MIN_READINGS,
    CONF_CALIBRATION_MAX_MINUTES,
    CONF_PH_CALIBRATION_ACCEPT,
    CONF_ORP_CALIBRATION_ACCEPT,
    CONF_ORP_STANDARD,
    CONF_HEALTH_SLOPE_GOOD,
    CONF_HEALTH_SLOPE_FAIR,
    CONF_HEALTH_RESPONSE_GOOD,
    CONF_HEALTH_RESPONSE_FAIR,
    CONF_VALIDATION_CHECKS,
    CONF_VALIDATION_DAYS,
    CONF_CHECK_START_DAYS,
    CONF_CHECK_MAX_DAYS,
    CONF_BIG_CORRECTION_SHARE,
    CONF_KIT_PH_UNCERTAINTY,
    CONF_KIT_CHLORINE_UNCERTAINTY,
    CONF_TASK_REMINDER_HOURS,
)
STEP_KIT_PHOTO = (
    CONF_KIT_PROFILE,
    CONF_KIT_CHLORINE_SCALE,
    CONF_KIT_PH_SCALE,
    CONF_KIT_PHOTO_AI_TASK,
    CONF_KIT_PHOTO_AUTO_LOG,
    CONF_KIT_PHOTO_KEEP_MINUTES,
)
STEP_WEATHER = (
    CONF_WEATHER_ALERT_ENTITIES,
    CONF_AEMET_API_KEY,
    CONF_AEMET_REMOVE_KEY,
    CONF_AEMET_ZONE,
    CONF_AEMET_KEY_NOTICE_DAYS,
    CONF_WEATHER_DUST,
    CONF_WEATHER_LEAD_HOURS,
    CONF_WEATHER_RAIN_HOUR,
    CONF_WEATHER_RAIN_DAY,
    CONF_WEATHER_DUST_THRESHOLD,
    CONF_WEATHER_MUD_HOURS,
    CONF_WEATHER_GUST,
    CONF_GUST_SENSOR,
    CONF_LEAF_WIND_GUST,
    CONF_WEATHER_HEAT,
    CONF_WEATHER_UV,
    CONF_WEATHER_EXTRA_HOURS,
    CONF_WEATHER_STORM_STOP,
    CONF_POOL_COVER,
)
STEP_COST = (
    CONF_PRICE_BUY_SENSOR,
    CONF_PRICE_BUY_FIXED,
    CONF_PRICE_SELL_SENSOR,
    CONF_PRICE_SELL_FIXED,
    CONF_GRID_POWER_SENSOR,
    CONF_PUMP_NOMINAL_POWER,
    CONF_COST_BALANCE,
    CONF_ACID_PRICE_SENSOR,
    CONF_CHLORINE_PRICE_SENSOR,
    CONF_GRANULAR_PRICE_SENSOR,
    CONF_TABLETS_PRICE_SENSOR,
    CONF_PH_INCREASER_PRICE_SENSOR,
    CONF_ALKALINITY_INCREASER_PRICE_SENSOR,
)
STEP_CLEANING = (
    CONF_CLEANING_HOLD_HOURS,
    CONF_BACKWASH_SECONDS,
    CONF_RINSE_SECONDS,
)

OPTIONS_STEPS: dict[str, tuple[str, ...]] = {
    "pump": STEP_PUMP,
    "pool": STEP_POOL,
    "controller": STEP_CONTROLLER,
    "environment": STEP_ENVIRONMENT,
    "filtration": STEP_FILTRATION,
    "automatic_hours": STEP_AUTOMATIC_HOURS,
    "chemistry": STEP_CHEMISTRY,
    "ph": STEP_PH,
    "orp": STEP_ORP,
    "learning": STEP_LEARNING,
    "probes": STEP_PROBES,
    "lifecycle": STEP_LIFECYCLE,
    "kit_photo": STEP_KIT_PHOTO,
    "bottles": STEP_BOTTLES,
    "coordination": STEP_COORDINATION,
    "care": STEP_CARE,
    "weather": STEP_WEATHER,
    "filter": STEP_FILTER,
    "cleaner": STEP_CLEANER,
    "cleaning": STEP_CLEANING,
    "cost": STEP_COST,
    "manual_products": STEP_MANUAL_PRODUCTS,
}

CONF_VERIFY_PROBE = "probe"
CONF_VERIFY_STANDARD = "standard"
VERIFY_STANDARDS = {PROBE_PH: 7.0, "orp": 225.0}


def _increaser_dose(current: dict[str, Any]) -> Selector:
    """The label dose of the pH increaser, in the unit of its type."""
    unit = increaser_unit(str(current.get(CONF_PH_INCREASER_TYPE)))
    return _number(10, 5000, 5, f"{unit}/10 m³")


def aemet_key_state(hass: HomeAssistant, options: Mapping[str, Any]) -> str:
    """Whether a key of AEMET is stored and when it expires; never the key."""
    key = options.get(CONF_AEMET_API_KEY)
    if not key:
        return text(hass, "aemet_key_none")
    expires = jwt_expiry(key)
    if expires is None:
        return text(hass, "aemet_key_stored")
    day = dt_util.as_local(expires).date().isoformat()
    past = expires <= dt_util.utcnow()
    return text(hass, "aemet_key_expired" if past else "aemet_key_until", date=day)


def build_schema(keys: tuple[str, ...], current: dict[str, Any]) -> vol.Schema:
    """Schema of a step with the current values as suggestions."""
    schema: dict[Any, Any] = {}
    for key in keys:
        value = current.get(key)
        if key == CONF_AEMET_API_KEY:
            value = None  # a stored key is never sent back to the form
        description = {"suggested_value": value} if value is not None else None
        marker = vol.Required if key in REQUIRED_FIELDS else vol.Optional
        # The dose of the pH increaser is in grams or in millilitres.
        selector = (
            _increaser_dose(current) if key == CONF_PH_INCREASER_DOSE else FIELDS[key]()
        )
        schema[marker(key, description=description)] = selector
    return vol.Schema(schema)


def step_values(keys: tuple[str, ...], user_input: dict[str, Any]) -> dict[str, Any]:
    """Values of a step; a field left empty is stored as None or its default."""
    values: dict[str, Any] = {}
    for key in keys:
        value = user_input.get(key)
        if isinstance(value, str):
            value = value.strip() or None
        if value is None and DEFAULT_PARAMETERS.get(key) is not None:
            value = DEFAULT_PARAMETERS[key]
        values[key] = value
    return values


def suggested_sources(hass: HomeAssistant) -> dict[str, Any]:
    """Suggest the usual entities and actions of the controller if they exist."""
    suggestions: dict[str, Any] = {}
    for key, entity_id in SUGGESTED_ENTITIES.items():
        if hass.states.get(entity_id) is not None:
            suggestions[key] = entity_id
    for key, action in SUGGESTED_ACTIONS.items():
        domain, name = action.split(".", 1)
        if hass.services.has_service(domain, name):
            suggestions[key] = action
    return suggestions


# Pairs of fields in which the first must not be above the second.
ORDERED_PAIRS = (
    (CONF_MIN_HOURS, CONF_MAX_HOURS),
    (CONF_PH_BAND_LOW, CONF_PH_BAND_HIGH),
    (CONF_PH_ALARM_LOW, CONF_PH_ALARM_HIGH),
    (CONF_PH_VALID_MIN, CONF_PH_VALID_MAX),
    (CONF_ORP_BAND_LOW, CONF_ORP_BAND_HIGH),
    (CONF_ORP_ALARM_LOW, CONF_ORP_ALARM_HIGH),
    (CONF_ORP_VALID_MIN, CONF_ORP_VALID_MAX),
    (CONF_ACID_MIN_DOSE, CONF_ACID_MAX_DOSE),
    (CONF_CHLORINE_MIN_DOSE, CONF_CHLORINE_MAX_DOSE),
    (CONF_POOL_DEPTH_MIN, CONF_POOL_DEPTH_MAX),
    (CONF_ALKALINITY_MIN, CONF_ALKALINITY_TARGET),
    (CONF_ALKALINITY_TARGET, CONF_ALKALINITY_MAX),
)
# Measures each shape of pool needs to tell its surface.
SHAPE_MEASURES = {
    SHAPE_RECTANGULAR: (CONF_POOL_LENGTH, CONF_POOL_WIDTH),
    SHAPE_OVAL: (CONF_POOL_LENGTH, CONF_POOL_WIDTH),
    SHAPE_ROUND: (CONF_POOL_DIAMETER,),
    SHAPE_L: (CONF_POOL_SURFACE,),
    SHAPE_FREEFORM: (CONF_POOL_SURFACE,),
}


def validate_pool(values: dict[str, Any]) -> dict[str, str]:
    """Check the measures of the pool.

    The whole step can be left empty (the volume is then unknown). With a
    volume entered by hand the measures are optional; without one, the
    shape needs its measures and a depth.
    """
    errors: dict[str, str] = {}
    shape = values.get(CONF_POOL_SHAPE)
    manual = values.get(CONF_POOL_VOLUME)
    shallow = values.get(CONF_POOL_SHALLOW_PERCENT) or 0.0
    deep = values.get(CONF_POOL_DEEP_PERCENT) or 0.0
    if shallow + deep > 100:
        errors[CONF_POOL_DEEP_PERCENT] = "pool_percent_total"
    if shape is None:
        measures = [key for keys in SHAPE_MEASURES.values() for key in keys]
        if not manual and any(values.get(key) for key in measures):
            errors[CONF_POOL_SHAPE] = "pool_shape_required"
        return errors
    if manual:
        return errors
    for key in SHAPE_MEASURES[shape]:
        if not values.get(key):
            errors[key] = "pool_measure_required"
    if not values.get(CONF_POOL_DEPTH_MIN) and not values.get(CONF_POOL_DEPTH_MAX):
        errors[CONF_POOL_DEPTH_MAX] = "pool_depth_required"
    if (
        values.get(CONF_POOL_PROFILE) == PROFILE_FLAT_SLOPE_FLAT
        and not shallow
        and not deep
    ):
        errors[CONF_POOL_SHALLOW_PERCENT] = "pool_percent_required"
    return errors


SETPOINT_BANDS = (
    (CONF_PH_BAND_LOW, CONF_PH_SETPOINT, CONF_PH_BAND_HIGH),
    (CONF_ORP_BAND_LOW, CONF_ORP_SETPOINT, CONF_ORP_BAND_HIGH),
)


def validate(keys: tuple[str, ...], values: dict[str, Any]) -> dict[str, str]:
    """Check the values of a step."""
    errors: dict[str, str] = {}
    for key in keys:
        value = values.get(key)
        if key.endswith("_action") and value and "." not in value:
            errors[key] = "invalid_action"
        if key == CONF_NOTIFY_SERVICE and value and "." not in value:
            errors[key] = "invalid_action"
        if (
            key == CONF_AEMET_ZONE
            and value
            and not (str(value).isdigit() and len(str(value)) == 6)
        ):
            errors[key] = "aemet_zone"
        if key in (CONF_KIT_CHLORINE_SCALE, CONF_KIT_PH_SCALE):
            try:
                parse_scale(value)
            except ValueError:
                errors[key] = "kit_scale"
    if (
        values.get(CONF_CLEANER_CAMERA_CHECK)
        and CONF_CLEANER_CAMERA_CHECK in keys
        and not (values.get(CONF_POOL_CAMERA) and values.get(CONF_CLEANER_AI_TASK))
    ):
        # Looking at the cleaner takes a camera and an AI task.
        errors[CONF_CLEANER_CAMERA_CHECK] = "cleaner_camera_needs"
    for low, high in ORDERED_PAIRS:
        if (
            low in keys
            and values[low] is not None
            and values[high] is not None
            and values[low] > values[high]
        ):
            errors[high] = "min_above_max"
    for low, setpoint, high in SETPOINT_BANDS:
        if setpoint in keys and not values[low] <= values[setpoint] <= values[high]:
            errors[setpoint] = "setpoint_outside_band"
    if CONF_POOL_SHAPE in keys:
        errors.update(validate_pool(values))
    return errors


class PoolWiseConfigFlow(ConfigFlow, domain=DOMAIN):
    """Config flow: name, pump, dosing controller, environment and bottles."""

    VERSION = CONFIG_ENTRY_VERSION
    MINOR_VERSION = CONFIG_ENTRY_MINOR_VERSION

    def __init__(self) -> None:
        """Initialise."""
        self._name = DEFAULT_NAME
        self._options: dict[str, Any] = {}
        self._bottles: dict[str, Any] = {}

    async def _async_step(
        self,
        step_id: str,
        keys: tuple[str, ...],
        user_input: dict[str, Any] | None,
        suggestions: dict[str, Any],
    ) -> tuple[ConfigFlowResult | None, dict[str, Any] | None]:
        """Show a step, or return its validated values."""
        errors: dict[str, str] = {}
        if user_input is not None:
            values = step_values(keys, user_input)
            errors = validate(keys, values)
            if not errors:
                return None, values
            suggestions = {**suggestions, **user_input}
        form = self.async_show_form(
            step_id=step_id,
            data_schema=build_schema(keys, suggestions),
            errors=errors,
        )
        return form, None

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Name and filtration pump."""
        keys = (CONF_NAME, *STEP_PUMP)
        suggestions = {
            **DEFAULT_PARAMETERS,
            CONF_NAME: DEFAULT_NAME,
            **suggested_sources(self.hass),
        }
        form, values = await self._async_step("user", keys, user_input, suggestions)
        if values is None:
            assert form is not None
            return form
        self._name = values.pop(CONF_NAME) or DEFAULT_NAME
        self._options.update(values)
        return await self.async_step_controller()

    async def async_step_controller(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Entities and actions of the dosing controller."""
        form, values = await self._async_step(
            "controller", STEP_CONTROLLER, user_input, suggested_sources(self.hass)
        )
        if values is None:
            assert form is not None
            return form
        self._options.update(values)
        return await self.async_step_pool()

    async def async_step_pool(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Shape and measures of the pool, to work out its volume."""
        form, values = await self._async_step(
            "pool", STEP_POOL, user_input, dict(DEFAULT_PARAMETERS)
        )
        if values is None:
            assert form is not None
            return form
        self._options.update(values)
        return await self.async_step_environment()

    async def async_step_environment(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Optional inputs of the environment."""
        form, values = await self._async_step(
            "environment", STEP_ENVIRONMENT, user_input, suggested_sources(self.hass)
        )
        if values is None:
            assert form is not None
            return form
        self._options.update(values)
        return await self.async_step_bottles()

    async def async_step_bottles(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Products and bottles, with what has been used of the current ones."""
        keys = STEP_BOTTLES_INITIAL
        current = with_product_defaults({**DEFAULT_PARAMETERS, **self._bottles})
        errors: dict[str, str] = {}
        if user_input is not None:
            values = step_values(keys, user_input)
            errors = validate(keys, values)
            shown = shown_types(current)
            changed = products_changed(shown, values)
            if not errors and changed:
                # Another type of product: load its typical values (what the
                # user has just typed stays) and show them for review.
                for product in changed:
                    values = change_product_type(values, product, shown[product], False)
                self._bottles = values
                current = with_product_defaults({**DEFAULT_PARAMETERS, **values})
                errors = {"base": "product_defaults_loaded"}
            elif errors:
                current = {**current, **user_input}
        if user_input is None or errors:
            return self.async_show_form(
                step_id="bottles",
                data_schema=build_schema(keys, current),
                errors=errors,
            )
        self._options.update(values)
        return self.async_create_entry(
            title=self._name,
            data={CONF_NAME: self._name},
            options={**DEFAULT_PARAMETERS, **self._options},
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> PoolWiseOptionsFlow:
        """Return the options flow."""
        return PoolWiseOptionsFlow()


class PoolWiseOptionsFlow(OptionsFlowWithReload):
    """Options by section; the entry reloads when one is saved."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Menu of the sections."""
        return self.async_show_menu(
            step_id="init", menu_options=list(self._menu_options())
        )

    def _menu_options(self) -> tuple[str, ...]:
        return (*OPTIONS_STEPS, "verify_probe")

    # --- guided check of a probe in a standard solution ---------------------
    _verify_probe: str = PROBE_PH
    _verify_standard: float = 7.0
    _verify_task: asyncio.Task[dict[str, Any]] | None = None
    _verify_result: dict[str, Any] | None = None

    async def async_step_verify_probe(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Choose the probe and the standard solution it is dipped in."""
        if user_input is not None:
            self._verify_probe = user_input[CONF_VERIFY_PROBE]
            self._verify_standard = float(
                user_input.get(CONF_VERIFY_STANDARD)
                or VERIFY_STANDARDS[self._verify_probe]
            )
            return await self.async_step_verify_wait()
        schema = vol.Schema(
            {
                vol.Required(CONF_VERIFY_PROBE, default=PROBE_PH): _select(
                    list(PROBES), "probe"
                ),
                vol.Optional(CONF_VERIFY_STANDARD): _number(-500, 1500, 0.01),
            }
        )
        return self.async_show_form(step_id="verify_probe", data_schema=schema)

    async def async_step_verify_wait(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Wait until the reading is stable."""
        if self._verify_task is None:
            coordinator = self.config_entry.runtime_data
            self._verify_task = self.hass.async_create_task(
                coordinator.probes.async_verify(
                    self._verify_probe, self._verify_standard
                )
            )
        if not self._verify_task.done():
            return self.async_show_progress(
                step_id="verify_wait",
                progress_action="verify_wait",
                progress_task=self._verify_task,
                description_placeholders={"standard": f"{self._verify_standard:g}"},
            )
        self._verify_result = self._verify_task.result()
        self._verify_task = None
        stable = self._verify_result["stable"]
        return self.async_show_progress_done(
            next_step_id="verify_result" if stable else "verify_unstable"
        )

    async def async_step_verify_result(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Show the error of the probe in the standard solution."""
        if user_input is not None:
            return self.async_create_entry(data=dict(self.config_entry.options))
        result = self._verify_result or {}
        decimals = 2 if self._verify_probe == PROBE_PH else 0
        return self.async_show_form(
            step_id="verify_result",
            data_schema=vol.Schema({}),
            description_placeholders={
                "standard": f"{result.get('standard', 0):g}",
                "reading": f"{result.get('reading', 0):.{decimals}f}",
                "error": f"{result.get('error', 0):+.{decimals}f}",
                "status": str(result.get("status", "unknown")),
            },
        )

    async def async_step_verify_unstable(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """The reading never became stable."""
        if user_input is not None:
            return self.async_create_entry(data=dict(self.config_entry.options))
        return self.async_show_form(
            step_id="verify_unstable", data_schema=vol.Schema({})
        )

    # --- products: a change of type loads its typical values ----------------
    _bottles: dict[str, Any] | None = None  # values under review
    _bottles_changed: tuple[str, ...] = ()
    _bottles_shown: dict[str, Any] | None = None

    def _review_products(self, overwrite: bool) -> ConfigFlowResult:
        """Load the typical values of the new types and show them for review."""
        assert self._bottles is not None and self._bottles_shown is not None
        values = self._bottles
        for product in self._bottles_changed:
            values = change_product_type(
                values, product, self._bottles_shown[product], overwrite
            )
        self._bottles = values
        current = with_product_defaults(
            {**DEFAULT_PARAMETERS, **self.config_entry.options, **values}
        )
        return self.async_show_form(
            step_id="bottles",
            data_schema=build_schema(STEP_BOTTLES, current),
            errors={"base": "product_defaults_loaded"},
        )

    async def async_step_product_defaults(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Values were edited by hand: ask before replacing them."""
        if user_input is not None:
            return self._review_products(bool(user_input.get(CONF_LOAD_DEFAULTS)))
        return self.async_show_form(
            step_id="product_defaults",
            data_schema=vol.Schema(
                {vol.Required(CONF_LOAD_DEFAULTS, default=False): BooleanSelector()}
            ),
        )

    async def _async_products(
        self, user_input: dict[str, Any] | None
    ) -> ConfigFlowResult:
        """The products and bottles section."""
        keys = STEP_BOTTLES
        current = with_product_defaults(
            {
                **DEFAULT_PARAMETERS,
                **self.config_entry.options,
                **(self._bottles or {}),
            }
        )
        errors: dict[str, str] = {}
        if user_input is not None:
            values = step_values(keys, user_input)
            errors = validate(keys, values)
            if not errors:
                shown = shown_types(current)
                changed = products_changed(shown, values)
                if not changed:
                    return self.async_create_entry(
                        data={
                            **self.config_entry.options,
                            **values,
                            CONF_ACID_PRODUCT_CONFIRMED: True,
                        }
                    )
                self._bottles, self._bottles_shown = values, shown
                self._bottles_changed = tuple(changed)
                if any(edited_fields(p, shown[p], values) for p in changed):
                    return await self.async_step_product_defaults()
                return self._review_products(True)
            current = {**current, **user_input}
        return self.async_show_form(
            step_id="bottles", data_schema=build_schema(keys, current), errors=errors
        )

    async def _async_section(
        self, step_id: str, user_input: dict[str, Any] | None
    ) -> ConfigFlowResult:
        if step_id == "bottles":
            return await self._async_products(user_input)
        keys = OPTIONS_STEPS[step_id]
        current = {**DEFAULT_PARAMETERS, **self.config_entry.options}
        if step_id == "cost":
            # The usual price sensors, offered while none has been chosen.
            for key, entity_id in suggested_sources(self.hass).items():
                if key in keys and current.get(key) is None:
                    current[key] = entity_id
        errors: dict[str, str] = {}
        if user_input is not None:
            values = step_values(keys, user_input)
            errors = validate(keys, values)
            errors.update(self._chlorine_cap_errors(keys, {**current, **values}))
            stored = self.config_entry.options
            if CONF_AEMET_API_KEY in keys:
                # The key is not shown: left empty it stays as it was, and
                # only its box takes it away.
                if values.pop(CONF_AEMET_REMOVE_KEY, None):
                    values[CONF_AEMET_API_KEY] = None
                elif values.get(CONF_AEMET_API_KEY) is None:
                    values[CONF_AEMET_API_KEY] = stored.get(CONF_AEMET_API_KEY)
            changed = (
                self._increaser_changed(current, values)
                if CONF_PH_INCREASER_DOSE in keys and not errors
                else None
            )
            if changed is not None:
                # Grams are not millilitres: the form comes back with the
                # unit of the new product and its typical dose, to be
                # replaced by that of the label, before anything is saved.
                self._increaser_shown = changed
                current = {
                    **current,
                    **user_input,
                    CONF_PH_INCREASER_DOSE: INCREASER_GRAMS[changed],
                }
                errors = {CONF_PH_INCREASER_DOSE: "increaser_unit_changed"}
            elif not errors:
                return self.async_create_entry(data={**stored, **values})
            else:
                current = {**current, **user_input}
        placeholders = (
            {"aemet_key": aemet_key_state(self.hass, self.config_entry.options)}
            if step_id == "weather"
            else None
        )
        if not self.config_entry.options.get(CONF_AEMET_API_KEY):
            keys = tuple(key for key in keys if key != CONF_AEMET_REMOVE_KEY)
        return self.async_show_form(
            step_id=step_id,
            data_schema=build_schema(keys, current),
            errors=errors,
            description_placeholders=placeholders,
        )

    def _increaser_changed(
        self, current: dict[str, Any], values: dict[str, Any]
    ) -> str | None:
        """The new pH increaser when its unit is not the one the form showed."""
        shown = getattr(self, "_increaser_shown", None) or str(
            current.get(CONF_PH_INCREASER_TYPE)
        )
        chosen = str(values.get(CONF_PH_INCREASER_TYPE))
        if increaser_unit(chosen) == increaser_unit(shown):
            return None
        return chosen

    def _chlorine_cap_errors(
        self, keys: tuple[str, ...], values: dict[str, Any]
    ) -> dict[str, str]:
        """The most free chlorine to dose to must leave room for what the
        water needs: the target of free chlorine and the least its
        stabiliser asks for."""
        cap = values.get(CONF_CHLORINE_MAX_FREE)
        target = values.get(CONF_FREE_CHLORINE_TARGET)
        if cap is None:
            return {}
        if CONF_CHLORINE_MAX_FREE in keys:
            if target is not None and float(cap) < float(target):
                return {CONF_CHLORINE_MAX_FREE: "chlorine_cap_below_target"}
            runtime = getattr(self.config_entry, "runtime_data", None)
            care = getattr(runtime, "care", None)
            if care is not None and float(cap) < care.min_free_chlorine():
                return {CONF_CHLORINE_MAX_FREE: "chlorine_cap_below_minimum"}
        if (
            CONF_FREE_CHLORINE_TARGET in keys
            and target is not None
            and float(target) > float(cap)
        ):
            return {CONF_FREE_CHLORINE_TARGET: "chlorine_target_above_cap"}
        return {}


def _section_step(step_id: str) -> Any:
    async def _step(
        self: PoolWiseOptionsFlow, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        return await self._async_section(step_id, user_input)

    return _step


for _step_id in OPTIONS_STEPS:
    setattr(PoolWiseOptionsFlow, f"async_step_{_step_id}", _section_step(_step_id))
