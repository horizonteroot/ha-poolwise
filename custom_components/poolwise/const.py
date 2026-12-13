"""Constants of PoolWise."""

from __future__ import annotations

from typing import Any

DOMAIN = "poolwise"
MANUFACTURER = "Horizonte Root"
MODEL = "PoolWise"
CONFIGURATION_URL = "https://github.com/horizonteroot/ha-poolwise"
DEFAULT_NAME = "PoolWise"

CONFIG_ENTRY_VERSION = 1
CONFIG_ENTRY_MINOR_VERSION = 1

STORAGE_VERSION = 1
STORAGE_MINOR_VERSION = 1
STORAGE_SAVE_DELAY = 30  # s

UPDATE_INTERVAL_SECONDS = 60

# Products and probes.
PRODUCT_ACID = "acid"
PRODUCT_CHLORINE = "chlorine"
PRODUCTS = (PRODUCT_ACID, PRODUCT_CHLORINE)
PROBE_PH = "ph"
PROBE_ORP = "orp"
PROBES = (PROBE_PH, PROBE_ORP)
# The probe each product is dosed against.
PRODUCT_PROBE = {PRODUCT_ACID: PROBE_PH, PRODUCT_CHLORINE: PROBE_ORP}

# --- Source entities -------------------------------------------------------
CONF_PUMP_SWITCH = "pump_switch"
CONF_PUMP_RUNNING_ENTITY = "pump_running_entity"
CONF_PUMP_POWER_THRESHOLD = "pump_power_threshold"
CONF_WATER_TEMPERATURE_SENSOR = "water_temperature_sensor"
CONF_MANAGE_SWITCH = "manage_switch"
CONF_PLAN_SENSOR = "plan_sensor"

CONF_PH_SENSOR = "ph_sensor"
CONF_ORP_SENSOR = "orp_sensor"
CONF_ACID_COUNTER = "acid_counter"
CONF_CHLORINE_COUNTER = "chlorine_counter"
CONF_ACID_PUMP_STATE = "acid_pump_state"
CONF_CHLORINE_PUMP_STATE = "chlorine_pump_state"
CONF_ACID_DOSE_ACTION = "acid_dose_action"
CONF_CHLORINE_DOSE_ACTION = "chlorine_dose_action"
CONF_ACID_STOP_ACTION = "acid_stop_action"
CONF_CHLORINE_STOP_ACTION = "chlorine_stop_action"
CONF_PH_CALIBRATION_BUTTONS = "ph_calibration_buttons"
CONF_ORP_CALIBRATION_BUTTONS = "orp_calibration_buttons"

CONF_SECONDARY_PH_SENSOR = "secondary_ph_sensor"
CONF_SECONDARY_ORP_SENSOR = "secondary_orp_sensor"
CONF_SECONDARY_CHLORINE_SENSOR = "secondary_chlorine_sensor"
CONF_SECONDARY_TEMPERATURE_SENSOR = "secondary_temperature_sensor"

CONF_AIR_TEMPERATURE_SENSOR = "air_temperature_sensor"
CONF_UV_SENSOR = "uv_sensor"
CONF_RAIN_SENSOR = "rain_sensor"
CONF_BATHERS_ENTITY = "bathers_entity"
CONF_OCCUPANCY_ENTITY = "occupancy_entity"
CONF_WEATHER_ENTITY = "weather_entity"
CONF_NOTIFY_SERVICE = "notify_service"

COUNTER_KEYS = {
    PRODUCT_ACID: CONF_ACID_COUNTER,
    PRODUCT_CHLORINE: CONF_CHLORINE_COUNTER,
}
PUMP_STATE_KEYS = {
    PRODUCT_ACID: CONF_ACID_PUMP_STATE,
    PRODUCT_CHLORINE: CONF_CHLORINE_PUMP_STATE,
}
DOSE_ACTION_KEYS = {
    PRODUCT_ACID: CONF_ACID_DOSE_ACTION,
    PRODUCT_CHLORINE: CONF_CHLORINE_DOSE_ACTION,
}
STOP_ACTION_KEYS = {
    PRODUCT_ACID: CONF_ACID_STOP_ACTION,
    PRODUCT_CHLORINE: CONF_CHLORINE_STOP_ACTION,
}
PROBE_SENSOR_KEYS = {PROBE_PH: CONF_PH_SENSOR, PROBE_ORP: CONF_ORP_SENSOR}
SECONDARY_SENSOR_KEYS = {
    PROBE_PH: CONF_SECONDARY_PH_SENSOR,
    PROBE_ORP: CONF_SECONDARY_ORP_SENSOR,
}
CALIBRATION_BUTTON_KEYS = {
    PROBE_PH: CONF_PH_CALIBRATION_BUTTONS,
    PROBE_ORP: CONF_ORP_CALIBRATION_BUTTONS,
}

# --- Filtration ------------------------------------------------------------
CONF_TEMPERATURE_MIN_RUN = "temperature_min_run"  # min
CONF_TEMPERATURE_MAX_AGE = "temperature_max_age"  # h
CONF_DIVISOR = "divisor"
CONF_MIN_HOURS = "min_hours"
CONF_MAX_HOURS = "max_hours"
CONF_WINTER_TEMPERATURE = "winter_temperature"
CONF_WINTER_HOURS = "winter_hours"
CONF_SOLAR_EXTRA_HOURS = "solar_extra_hours"
CONF_FALLBACK_HOURS = "fallback_hours"
CONF_AWAY_HOURS = "away_hours"
CONF_RECALC_DELTA = "recalc_delta"
CONF_DAY_START = "day_start"
CONF_DEADLINE = "deadline"

# --- Bottles ---------------------------------------------------------------
CONF_ACID_CAPACITY = "acid_capacity"  # L
CONF_CHLORINE_CAPACITY = "chlorine_capacity"
CONF_ACID_CONCENTRATION = "acid_concentration"  # %
CONF_CHLORINE_CONCENTRATION = "chlorine_concentration"
CONF_ACID_INITIAL_CONSUMED = "acid_initial_consumed"  # mL
CONF_CHLORINE_INITIAL_CONSUMED = "chlorine_initial_consumed"
CONF_BOTTLE_LOW_PERCENT = "bottle_low_percent"
CONF_BOTTLE_LOW_DAYS = "bottle_low_days"

CAPACITY_KEYS = {
    PRODUCT_ACID: CONF_ACID_CAPACITY,
    PRODUCT_CHLORINE: CONF_CHLORINE_CAPACITY,
}
CONCENTRATION_KEYS = {
    PRODUCT_ACID: CONF_ACID_CONCENTRATION,
    PRODUCT_CHLORINE: CONF_CHLORINE_CONCENTRATION,
}
INITIAL_CONSUMED_KEYS = {
    PRODUCT_ACID: CONF_ACID_INITIAL_CONSUMED,
    PRODUCT_CHLORINE: CONF_CHLORINE_INITIAL_CONSUMED,
}

# Entity inputs: stored as None when not set.
ENTITY_KEYS: tuple[str, ...] = (
    CONF_PUMP_SWITCH,
    CONF_PUMP_RUNNING_ENTITY,
    CONF_WATER_TEMPERATURE_SENSOR,
    CONF_MANAGE_SWITCH,
    CONF_PLAN_SENSOR,
    CONF_PH_SENSOR,
    CONF_ORP_SENSOR,
    CONF_ACID_COUNTER,
    CONF_CHLORINE_COUNTER,
    CONF_ACID_PUMP_STATE,
    CONF_CHLORINE_PUMP_STATE,
    CONF_SECONDARY_PH_SENSOR,
    CONF_SECONDARY_ORP_SENSOR,
    CONF_SECONDARY_CHLORINE_SENSOR,
    CONF_SECONDARY_TEMPERATURE_SENSOR,
    CONF_AIR_TEMPERATURE_SENSOR,
    CONF_UV_SENSOR,
    CONF_RAIN_SENSOR,
    CONF_BATHERS_ENTITY,
    CONF_OCCUPANCY_ENTITY,
    CONF_WEATHER_ENTITY,
)
ENTITY_LIST_KEYS: tuple[str, ...] = (
    CONF_PH_CALIBRATION_BUTTONS,
    CONF_ORP_CALIBRATION_BUTTONS,
)
TEXT_KEYS: tuple[str, ...] = (
    CONF_ACID_DOSE_ACTION,
    CONF_CHLORINE_DOSE_ACTION,
    CONF_ACID_STOP_ACTION,
    CONF_CHLORINE_STOP_ACTION,
    CONF_NOTIFY_SERVICE,
)

# Values suggested in the config flow when the entity exists. They are only
# suggestions: nothing in the code depends on them.
SUGGESTED_ENTITIES: dict[str, str] = {
    CONF_PH_SENSOR: "sensor.ph",
    CONF_ORP_SENSOR: "sensor.orp",
    CONF_WATER_TEMPERATURE_SENSOR: "sensor.pool_temp",
    CONF_ACID_COUNTER: "sensor.ph_absolute_total_volume_dosed",
    CONF_CHLORINE_COUNTER: "sensor.cl_absolute_total_volume_dosed",
    CONF_ACID_PUMP_STATE: "binary_sensor.pump_state_ph",
    CONF_CHLORINE_PUMP_STATE: "binary_sensor.pump_state_cl",
    CONF_SECONDARY_PH_SENSOR: "sensor.ble_yc01_ph",
    CONF_SECONDARY_ORP_SENSOR: "sensor.ble_yc01_orp",
    CONF_SECONDARY_CHLORINE_SENSOR: "sensor.ble_yc01_cl",
    CONF_SECONDARY_TEMPERATURE_SENSOR: "sensor.ble_yc01_temperature",
}
SUGGESTED_ACTIONS: dict[str, str] = {
    CONF_ACID_DOSE_ACTION: "esphome.pool_controller_ph_dose_volume_over_time",
    CONF_CHLORINE_DOSE_ACTION: "esphome.pool_controller_cl_dose_volume_over_time",
    CONF_ACID_STOP_ACTION: "esphome.pool_controller_ph_stop_dosing",
    CONF_CHLORINE_STOP_ACTION: "esphome.pool_controller_cl_stop_dosing",
}

DEFAULT_PARAMETERS: dict[str, Any] = {
    CONF_PUMP_POWER_THRESHOLD: 100.0,
    CONF_TEMPERATURE_MIN_RUN: 10.0,
    CONF_TEMPERATURE_MAX_AGE: 48.0,
    CONF_DIVISOR: 2.0,
    CONF_MIN_HOURS: 2.0,
    CONF_MAX_HOURS: 12.0,
    CONF_WINTER_TEMPERATURE: 15.0,
    CONF_WINTER_HOURS: 2.0,
    CONF_SOLAR_EXTRA_HOURS: 2.0,
    CONF_FALLBACK_HOURS: 6.0,
    CONF_AWAY_HOURS: 2.0,
    CONF_RECALC_DELTA: 2.0,
    CONF_DAY_START: "00:00:00",
    CONF_DEADLINE: "17:00:00",
    CONF_ACID_CAPACITY: 20.0,
    CONF_CHLORINE_CAPACITY: 20.0,
    CONF_ACID_CONCENTRATION: None,
    CONF_CHLORINE_CONCENTRATION: None,
    CONF_ACID_INITIAL_CONSUMED: 0.0,
    CONF_CHLORINE_INITIAL_CONSUMED: 0.0,
    CONF_BOTTLE_LOW_PERCENT: 10.0,
    CONF_BOTTLE_LOW_DAYS: 7.0,
}

# --- Settings changed from entities (kept in the store, not in options) ----
SETTING_BOOST_DURATION = "boost_duration"  # h
DEFAULT_SETTINGS: dict[str, Any] = {
    SETTING_BOOST_DURATION: 2.0,
}

# --- Services --------------------------------------------------------------
SERVICE_BOOST = "boost"
SERVICE_CANCEL_BOOST = "cancel_boost"
SERVICE_NEW_BOTTLE = "new_bottle"
ATTR_CONFIG_ENTRY_ID = "config_entry_id"
ATTR_DURATION = "duration"
ATTR_PRODUCT = "product"
ATTR_CONSUMED = "consumed"

# --- Filtration status (state of the status sensor) -------------------------
STATUS_BOOST = "boost"
STATUS_RUNNING = "running"
STATUS_PENDING = "pending"
STATUS_GUARANTEED_DONE = "guaranteed_done"
STATUS_DONE = "done"
FILTRATION_STATUSES = [
    STATUS_BOOST,
    STATUS_RUNNING,
    STATUS_PENDING,
    STATUS_GUARANTEED_DONE,
    STATUS_DONE,
]
