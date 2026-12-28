"""Constants of PoolWise."""

from __future__ import annotations

from typing import Any

DOMAIN = "poolwise"
MANUFACTURER = "Horizonte Root"
MODEL = "PoolWise"
CONFIGURATION_URL = "https://github.com/horizonteroot/ha-poolwise"
DEFAULT_NAME = "PoolWise"

CONFIG_ENTRY_VERSION = 1
CONFIG_ENTRY_MINOR_VERSION = 4

STORAGE_VERSION = 1
STORAGE_MINOR_VERSION = 1
STORAGE_SAVE_DELAY = 30  # s

UPDATE_INTERVAL_SECONDS = 60

try:  # CONCENTRATION_PARTS_PER_MILLION is removed in Home Assistant 2027.8
    from homeassistant.const import UnitOfRatio

    PARTS_PER_MILLION: str = UnitOfRatio.PARTS_PER_MILLION
except ImportError:  # Home Assistant before UnitOfRatio
    from homeassistant.const import CONCENTRATION_PARTS_PER_MILLION

    PARTS_PER_MILLION = CONCENTRATION_PARTS_PER_MILLION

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
CONF_IRRADIANCE_SENSOR = "irradiance_sensor"  # W/m2 (lux is converted)
CONF_UV_SENSOR = "uv_sensor"  # UV index
CONF_CLOUD_SENSOR = "cloud_sensor"  # cloud coverage, %
CONF_RAIN_SENSOR = "rain_sensor"
CONF_ENVIRONMENT_MAX_AGE = "environment_max_age"  # min
CONF_ACID_SCALE = "acid_scale"
CONF_CHLORINE_SCALE = "chlorine_scale"
CONF_BATHERS_ENTITY = "bathers_entity"
CONF_OCCUPANCY_ENTITY = "occupancy_entity"
CONF_WEATHER_ENTITY = "weather_entity"
CONF_NOTIFY_SERVICE = "notify_service"
# When a notice may be sent: see ``notifier``.
CONF_NOTICE_REMINDER_HOURS = "notice_reminder_hours"
CONF_NOTICE_STABLE_MINUTES = "notice_stable_minutes"
CONF_NOTICE_MAX_PER_HOUR = "notice_max_per_hour"
CONF_NOTICE_GRACE_MINUTES = "notice_grace_minutes"
CONF_IMPORT_HISTORY = "import_history"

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
SCALE_KEYS = {PRODUCT_ACID: CONF_ACID_SCALE, PRODUCT_CHLORINE: CONF_CHLORINE_SCALE}
PROBE_SENSOR_KEYS = {PROBE_PH: CONF_PH_SENSOR, PROBE_ORP: CONF_ORP_SENSOR}
SECONDARY_SENSOR_KEYS = {
    PROBE_PH: CONF_SECONDARY_PH_SENSOR,
    PROBE_ORP: CONF_SECONDARY_ORP_SENSOR,
}
CALIBRATION_BUTTON_KEYS = {
    PROBE_PH: CONF_PH_CALIBRATION_BUTTONS,
    PROBE_ORP: CONF_ORP_CALIBRATION_BUTTONS,
}

# --- Pool geometry -----------------------------------------------------------
CONF_POOL_SHAPE = "pool_shape"
CONF_POOL_LENGTH = "pool_length"  # m
CONF_POOL_WIDTH = "pool_width"
CONF_POOL_DIAMETER = "pool_diameter"
CONF_POOL_SURFACE = "pool_surface"  # m2, by hand
CONF_POOL_DEPTH_MIN = "pool_depth_min"
CONF_POOL_DEPTH_MAX = "pool_depth_max"
CONF_POOL_PROFILE = "pool_profile"
CONF_POOL_SHALLOW_PERCENT = "pool_shallow_percent"
CONF_POOL_DEEP_PERCENT = "pool_deep_percent"
CONF_POOL_STEPS_RADIUS = "pool_steps_radius"
CONF_POOL_STEPS_SURFACE = "pool_steps_surface"
CONF_POOL_STEPS_DEPTH = "pool_steps_depth"
CONF_POOL_EXTRA_SURFACE = "pool_extra_surface"
CONF_POOL_VOLUME = "pool_volume"  # m3, by hand: wins over the calculation
CONF_PUMP_FLOW = "pump_flow"  # m3/h

# --- Filtration ------------------------------------------------------------
CONF_TEMPERATURE_MIN_RUN = "temperature_min_run"  # min
CONF_TEMPERATURE_MAX_AGE = "temperature_max_age"  # h
CONF_DIVISOR = "divisor"
CONF_MIN_HOURS = "min_hours"
CONF_MAX_HOURS = "max_hours"
CONF_WINTER_TEMPERATURE = "winter_temperature"
CONF_WINTER_HOURS = "winter_hours"
CONF_SOLAR_EXTRA_HOURS = "solar_extra_hours"
CONF_CHEMISTRY_URGENCY_MAX_HOURS = "chemistry_urgency_max_hours"
# Automatic hours: the weather factor and the quality adjustment.
CONF_WEATHER_UV_LOW = "weather_uv_low"
CONF_WEATHER_UV_HIGH = "weather_uv_high"
CONF_WEATHER_IRRADIATION_LOW = "weather_irradiation_low"  # kWh/m2 a day
CONF_WEATHER_IRRADIATION_HIGH = "weather_irradiation_high"
CONF_WEATHER_MAX_INCREASE = "weather_max_increase"  # %
CONF_WEATHER_AIR_THRESHOLD = "weather_air_threshold"  # degC
CONF_WEATHER_AIR_INCREASE = "weather_air_increase"  # % per degC
CONF_WEATHER_AIR_MAX_INCREASE = "weather_air_max_increase"  # %
CONF_QUALITY_MAX_EXTRA_HOURS = "quality_max_extra_hours"
CONF_QUALITY_MAX_REDUCTION = "quality_max_reduction"  # h
CONF_QUALITY_STABLE_DAYS = "quality_stable_days"
CONF_CHEMISTRY_URGENCY_GRID = "chemistry_urgency_grid"
CONF_FALLBACK_HOURS = "fallback_hours"
CONF_AWAY_HOURS = "away_hours"
CONF_RECALC_DELTA = "recalc_delta"
CONF_SMART_MIN_SHARE = "smart_min_share"  # % of the basic rule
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
CONF_BOTTLE_LOW_MIN_HISTORY = "bottle_low_min_history"  # days
CONF_ACID_TYPE = "acid_type"
CONF_ACID_DENSITY = "acid_density"  # g/mL
# The dosing rule of a commercial pH reducer: L that lower the pH by so many
# units in so many m3 of water.
CONF_ACID_RULE_VOLUME = "acid_rule_volume"  # L
CONF_ACID_RULE_PH = "acid_rule_ph"
CONF_ACID_RULE_WATER = "acid_rule_water"  # m3
CONF_ACID_CAPACITY_UNIT = "acid_capacity_unit"  # kg or l
CONF_CHLORINE_CAPACITY_UNIT = "chlorine_capacity_unit"
CONF_CHLORINE_TYPE = "chlorine_type"
CONF_CHLORINE_DENSITY = "chlorine_density"  # g/mL
# Whether the user has seen and confirmed the pH-minus product.
CONF_ACID_PRODUCT_CONFIRMED = "acid_product_confirmed"
CONF_ACID_MAX_FLOW_RATE = "acid_max_flow_rate"  # mL/min
CONF_CHLORINE_MAX_FLOW_RATE = "chlorine_max_flow_rate"

CAPACITY_KEYS = {
    PRODUCT_ACID: CONF_ACID_CAPACITY,
    PRODUCT_CHLORINE: CONF_CHLORINE_CAPACITY,
}
CONCENTRATION_KEYS = {
    PRODUCT_ACID: CONF_ACID_CONCENTRATION,
    PRODUCT_CHLORINE: CONF_CHLORINE_CONCENTRATION,
}
CAPACITY_UNIT_KEYS = {
    PRODUCT_ACID: CONF_ACID_CAPACITY_UNIT,
    PRODUCT_CHLORINE: CONF_CHLORINE_CAPACITY_UNIT,
}
PRODUCT_TYPE_KEYS = {PRODUCT_ACID: CONF_ACID_TYPE, PRODUCT_CHLORINE: CONF_CHLORINE_TYPE}
DENSITY_KEYS = {
    PRODUCT_ACID: CONF_ACID_DENSITY,
    PRODUCT_CHLORINE: CONF_CHLORINE_DENSITY,
}
MAX_FLOW_RATE_KEYS = {
    PRODUCT_ACID: CONF_ACID_MAX_FLOW_RATE,
    PRODUCT_CHLORINE: CONF_CHLORINE_MAX_FLOW_RATE,
}
INITIAL_CONSUMED_KEYS = {
    PRODUCT_ACID: CONF_ACID_INITIAL_CONSUMED,
    PRODUCT_CHLORINE: CONF_CHLORINE_INITIAL_CONSUMED,
}

# --- Chemistry ---------------------------------------------------------------
CONF_MIN_FLOW_MINUTES = "min_flow_minutes"
CONF_READING_MAX_AGE = "reading_max_age"
# Hours a water test comes before the corrected reading of the probe as the
# value suggestions are worked out from; 0: the probe always does.
CONF_KIT_PRIORITY_HOURS = "kit_priority_hours"
# The most free chlorine the automatic dosing may take the water to (ppm).
CONF_CHLORINE_MAX_FREE = "chlorine_max_free"
# Days a test of the free chlorine lets the chlorine be dosed by itself.
CONF_CHLORINE_TEST_DAYS = "chlorine_test_days"
# Hours the last test of the free chlorine is, alone, the curve of the ORP.
CONF_ORP_ANCHOR_HOURS = "orp_anchor_hours"
# A reading only counts after a pump start once it has stopped drifting.
CONF_START_SETTLE_MINUTES = "start_settle_minutes"
CONF_START_SETTLE_PH = "start_settle_ph"
CONF_START_SETTLE_ORP = "start_settle_orp"
CONF_START_SETTLE_MAX_MINUTES = "start_settle_max_minutes"
# A probe that reads differently with the pump running than at rest: the
# reading at rest is the reference, the one with flow is corrected by what
# they differ (the flow offset), learned or set by hand.
CONF_PH_FLOW_OFFSET_MODE = "ph_flow_offset_mode"
CONF_PH_FLOW_OFFSET_MANUAL = "ph_flow_offset_manual"
CONF_PH_FLOW_OFFSET_MAX = "ph_flow_offset_max"
CONF_PH_FLOW_OFFSET_SPREAD = "ph_flow_offset_spread"
CONF_ORP_FLOW_OFFSET_MODE = "orp_flow_offset_mode"
CONF_ORP_FLOW_OFFSET_MANUAL = "orp_flow_offset_manual"
CONF_ORP_FLOW_OFFSET_MAX = "orp_flow_offset_max"
CONF_ORP_FLOW_OFFSET_SPREAD = "orp_flow_offset_spread"
CONF_REST_SETTLE_MINUTES = "rest_settle_minutes"
CONF_REST_SETTLE_MAX_MINUTES = "rest_settle_max_minutes"
CONF_FLOW_OFFSET_SAMPLES = "flow_offset_samples"
CONF_FLOW_OFFSET_HISTORY_DAYS = "flow_offset_history_days"
FLOW_OFFSET_MODE_KEYS = {
    PROBE_PH: CONF_PH_FLOW_OFFSET_MODE,
    PROBE_ORP: CONF_ORP_FLOW_OFFSET_MODE,
}
FLOW_OFFSET_MANUAL_KEYS = {
    PROBE_PH: CONF_PH_FLOW_OFFSET_MANUAL,
    PROBE_ORP: CONF_ORP_FLOW_OFFSET_MANUAL,
}
FLOW_OFFSET_MAX_KEYS = {
    PROBE_PH: CONF_PH_FLOW_OFFSET_MAX,
    PROBE_ORP: CONF_ORP_FLOW_OFFSET_MAX,
}
FLOW_OFFSET_SPREAD_KEYS = {
    PROBE_PH: CONF_PH_FLOW_OFFSET_SPREAD,
    PROBE_ORP: CONF_ORP_FLOW_OFFSET_SPREAD,
}
START_SETTLE_KEYS = {PROBE_PH: CONF_START_SETTLE_PH, PROBE_ORP: CONF_START_SETTLE_ORP}
CONF_PRODUCT_GAP = "product_gap"
CONF_CHLORINE_MAX_PH = "chlorine_max_ph"
CONF_ALARM_DELAY = "alarm_delay"
CONF_DOSE_VOLUME_FIELD = "dose_volume_field"
CONF_DOSE_DURATION_FIELD = "dose_duration_field"
CONF_INTERLOCK_ALL_DOSES = "interlock_all_doses"
CONF_MANUAL_DOSE_FLOW_WAIT = "manual_dose_flow_wait"  # min

# --- Dose ratio and suggested chlorine dose ----------------------------------
CONF_FREE_CHLORINE_TARGET = "free_chlorine_target"  # ppm
CONF_FREE_CHLORINE_MAX_AGE = "free_chlorine_max_age"  # h
CONF_DOSE_FRACTION = "dose_fraction"  # % of the dose worked out
CONF_RESPONSE_MEMORY_DAYS = "response_memory_days"
CONF_RESPONSE_MAX_DEVIATION = "response_max_deviation"  # %
CONF_CHLORINE_PH_EFFECT = "chlorine_ph_effect"  # pH per L of chlorine
CONF_PH_NATURAL_DRIFT = "ph_natural_drift"  # pH per day
# Corrections of the strength of each product accepted from what was learned.
CONF_ACID_DOSE_FACTOR = "acid_dose_factor"
CONF_CHLORINE_DOSE_FACTOR = "chlorine_dose_factor"
DOSE_FACTOR_KEYS = {
    PRODUCT_ACID: CONF_ACID_DOSE_FACTOR,
    PRODUCT_CHLORINE: CONF_CHLORINE_DOSE_FACTOR,
}
CONF_PH_SETPOINT = "ph_setpoint"
CONF_PH_HYSTERESIS = "ph_hysteresis"
CONF_PH_BAND_LOW = "ph_band_low"
CONF_PH_BAND_HIGH = "ph_band_high"
CONF_PH_ALARM_LOW = "ph_alarm_low"
CONF_PH_ALARM_HIGH = "ph_alarm_high"
CONF_PH_VALID_MIN = "ph_valid_min"
CONF_PH_VALID_MAX = "ph_valid_max"
CONF_ORP_SETPOINT = "orp_setpoint"
CONF_ORP_HYSTERESIS = "orp_hysteresis"
CONF_ORP_BAND_LOW = "orp_band_low"
CONF_ORP_BAND_HIGH = "orp_band_high"
CONF_ORP_ALARM_LOW = "orp_alarm_low"
CONF_ORP_ALARM_HIGH = "orp_alarm_high"
CONF_ORP_VALID_MIN = "orp_valid_min"
CONF_ORP_VALID_MAX = "orp_valid_max"
VALID_MIN_KEYS = {PROBE_PH: CONF_PH_VALID_MIN, PROBE_ORP: CONF_ORP_VALID_MIN}
VALID_MAX_KEYS = {PROBE_PH: CONF_PH_VALID_MAX, PROBE_ORP: CONF_ORP_VALID_MAX}

CONF_ACID_MIN_DOSE = "acid_min_dose"
CONF_ACID_MAX_DOSE = "acid_max_dose"
CONF_ACID_FIXED_DOSE = "acid_fixed_dose"
CONF_ACID_DAILY_LIMIT = "acid_daily_limit"
CONF_ACID_MIXING_MINUTES = "acid_mixing_minutes"
CONF_ACID_FLOW_RATE = "acid_flow_rate"
CONF_ACID_MIN_EFFECT = "acid_min_effect"
CONF_CHLORINE_MIN_DOSE = "chlorine_min_dose"
CONF_CHLORINE_MAX_DOSE = "chlorine_max_dose"
CONF_CHLORINE_FIXED_DOSE = "chlorine_fixed_dose"
CONF_CHLORINE_DAILY_LIMIT = "chlorine_daily_limit"
CONF_CHLORINE_MIXING_MINUTES = "chlorine_mixing_minutes"
CONF_CHLORINE_FLOW_RATE = "chlorine_flow_rate"
CONF_CHLORINE_MIN_EFFECT = "chlorine_min_effect"

# --- Probes ------------------------------------------------------------------
CONF_PH_PROBE_TYPE = "ph_probe_type"
CONF_PH_PROBE_LIFE = "ph_probe_life"  # months; None: typical for the type
CONF_PH_PROBE_RECALIBRATION = "ph_probe_recalibration"  # months
CONF_PH_PROBE_INSTALLED = "ph_probe_installed"  # ISO date
CONF_ORP_PROBE_TYPE = "orp_probe_type"
CONF_ORP_PROBE_LIFE = "orp_probe_life"
CONF_ORP_PROBE_RECALIBRATION = "orp_probe_recalibration"
CONF_ORP_PROBE_INSTALLED = "orp_probe_installed"
CONF_PH_REFERENCE_TOLERANCE = "ph_reference_tolerance"
CONF_ORP_REFERENCE_TOLERANCE = "orp_reference_tolerance"
CONF_PH_SECONDARY_THRESHOLD = "ph_secondary_threshold"
CONF_ORP_SECONDARY_THRESHOLD = "orp_secondary_threshold"
CONF_SECONDARY_HOURS = "secondary_hours"
CONF_FLAT_HOURS = "flat_hours"
CONF_PROBE_WARNING_DAYS = "probe_warning_days"
# No longer an option: nothing is dosed on a probe that is not trusted.
CONF_LOW_CONFIDENCE_POLICY = "low_confidence_policy"
# How far the ORP may read from what the free chlorine of a kit stands for.
CONF_ORP_KIT_TOLERANCE = "orp_kit_tolerance"

PROBE_TYPE_KEYS = {PROBE_PH: CONF_PH_PROBE_TYPE, PROBE_ORP: CONF_ORP_PROBE_TYPE}
PROBE_LIFE_KEYS = {PROBE_PH: CONF_PH_PROBE_LIFE, PROBE_ORP: CONF_ORP_PROBE_LIFE}
PROBE_RECALIBRATION_KEYS = {
    PROBE_PH: CONF_PH_PROBE_RECALIBRATION,
    PROBE_ORP: CONF_ORP_PROBE_RECALIBRATION,
}
PROBE_INSTALLED_KEYS = {
    PROBE_PH: CONF_PH_PROBE_INSTALLED,
    PROBE_ORP: CONF_ORP_PROBE_INSTALLED,
}
REFERENCE_TOLERANCE_KEYS = {
    PROBE_PH: CONF_PH_REFERENCE_TOLERANCE,
    PROBE_ORP: CONF_ORP_REFERENCE_TOLERANCE,
}
SECONDARY_THRESHOLD_KEYS = {
    PROBE_PH: CONF_PH_SECONDARY_THRESHOLD,
    PROBE_ORP: CONF_ORP_SECONDARY_THRESHOLD,
}
# The product dosed against each probe.
PROBE_PRODUCT = {PROBE_PH: PRODUCT_ACID, PROBE_ORP: PRODUCT_CHLORINE}

# --- Coordination with SolarSplit (docs/coordination-protocol.md) -----------
CONF_COOPERATIVE = "cooperative_mode"
CONF_HOLD_MAX = "hold_max"  # min; the longest hold asked for a dose
CONF_READING_REQUEST_HOURS = "reading_request_hours"  # 0: never ask
CONF_CHLORINE_EVENING = "chlorine_evening"
CONF_VERY_BAD_PH = "very_bad_ph"
CONF_VERY_BAD_ORP = "very_bad_orp"  # None: the low end of the ORP band

# --- Care of the pool --------------------------------------------------------
CONF_SCALE_TOLERANCE = "scale_tolerance"  # % of the expected weight
CONF_ACID_SCALE_TARE = "acid_scale_tare"  # g of the empty bottle
CONF_CHLORINE_SCALE_TARE = "chlorine_scale_tare"
SCALE_TARE_KEYS = {
    PRODUCT_ACID: CONF_ACID_SCALE_TARE,
    PRODUCT_CHLORINE: CONF_CHLORINE_SCALE_TARE,
}
CONF_MIN_TURNOVERS = "min_turnovers"  # per day; 0: no floor
CONF_FROST_PROTECTION = "frost_protection"
CONF_FROST_TEMPERATURE = "frost_temperature"  # °C
CONF_FROST_HYSTERESIS = "frost_hysteresis"
CONF_WATER_TEST_DAYS = "water_test_days"  # 0: no reminder
CONF_KIT_REMINDER_DAYS = "kit_reminder_days"  # replaced by checks on demand
# --- 0.8.5: life cycle of the probes, tasks for the user, checks on demand --
CONF_CALIBRATION_MIN_WAIT = "calibration_min_wait"  # s in each solution
CONF_CALIBRATION_STABLE_SECONDS = "calibration_stable_seconds"
CONF_PH_STABLE_TOLERANCE = "ph_stable_tolerance"
CONF_ORP_STABLE_TOLERANCE = "orp_stable_tolerance"  # mV
CONF_CALIBRATION_MAX_MINUTES = "calibration_max_minutes"
CONF_ORP_STANDARD = "orp_standard"  # mV of the ORP calibration solution
CONF_HEALTH_SLOPE_GOOD = "health_slope_good"  # %
CONF_HEALTH_SLOPE_FAIR = "health_slope_fair"
CONF_HEALTH_RESPONSE_GOOD = "health_response_good"  # s
CONF_HEALTH_RESPONSE_FAIR = "health_response_fair"
CONF_VALIDATION_CHECKS = "validation_checks"
CONF_VALIDATION_DAYS = "validation_days"
CONF_CHECK_START_DAYS = "check_start_days"
CONF_CHECK_MAX_DAYS = "check_max_days"  # None: by the type of probe
CONF_BIG_CORRECTION_SHARE = "big_correction_share"  # % of the daily limit
# --- 0.8.14: a calibration that waits for a settled reading, priming --------
# Reports of the sensor a settled reading must span (0: not asked for).
CONF_CALIBRATION_MIN_READINGS = "calibration_min_readings"
# How near its standard a reading must be once a point is set.
CONF_PH_CALIBRATION_ACCEPT = "ph_calibration_accept"
CONF_ORP_CALIBRATION_ACCEPT = "orp_calibration_accept"  # mV
CALIBRATION_ACCEPT_KEYS = {
    PROBE_PH: CONF_PH_CALIBRATION_ACCEPT,
    PROBE_ORP: CONF_ORP_CALIBRATION_ACCEPT,
}
CONF_PRIME_VOLUME = "prime_volume"  # mL of one run of priming
CONF_PRIME_MAX_MINUTES = "prime_max_minutes"  # longest run of priming
# The defaults a reading that still drifted got through with, until 0.8.13.
OLD_CALIBRATION_STABLE_SECONDS = 30.0
OLD_PH_STABLE_TOLERANCE = 0.02
CONF_KIT_PH_UNCERTAINTY = "kit_ph_uncertainty"
CONF_KIT_CHLORINE_UNCERTAINTY = "kit_chlorine_uncertainty"  # ppm
CONF_TASK_REMINDER_HOURS = "task_reminder_hours"
# Reading the test kit from a photo
CONF_KIT_PROFILE = "kit_profile"
CONF_KIT_CHLORINE_SCALE = "kit_chlorine_scale"  # None: the one of the profile
CONF_KIT_PH_SCALE = "kit_ph_scale"  # None: the one of the profile
CONF_KIT_PHOTO_AI_TASK = "kit_photo_ai_task"  # ai_task entity; None: not used
CONF_KIT_PHOTO_KEEP_MINUTES = "kit_photo_keep_minutes"  # 0: deleted when done
CONF_KIT_PHOTO_AUTO_LOG = "kit_photo_auto_log"
# Weather episodes: sources, thresholds and the plan around them
CONF_WEATHER_ALERT_ENTITIES = "weather_alert_entities"  # warning entities
CONF_AEMET_API_KEY = "aemet_api_key"  # AEMET OpenData; None: not used
CONF_AEMET_ZONE = "aemet_zone"  # code of the warning zone (six digits)
CONF_AEMET_KEY_NOTICE_DAYS = "aemet_key_notice_days"  # before it expires; 0: none
# Only a field of the options form: it is never stored.
CONF_AEMET_REMOVE_KEY = "aemet_remove_key"
CONF_WEATHER_DUST = "weather_dust"  # dust forecast of Open-Meteo (CAMS)
CONF_WEATHER_RAIN_HOUR = "weather_rain_hour"  # mm/h
CONF_WEATHER_RAIN_DAY = "weather_rain_day"  # mm in a day
CONF_WEATHER_DUST_THRESHOLD = "weather_dust_threshold"  # µg/m³
CONF_WEATHER_MUD_HOURS = "weather_mud_hours"  # h between the dust and the rain
CONF_WEATHER_GUST = "weather_gust"  # km/h
CONF_WEATHER_HEAT = "weather_heat"  # °C of air
CONF_WEATHER_UV = "weather_uv"
CONF_WEATHER_LEAD_HOURS = "weather_lead_hours"  # h before, when the plan starts
CONF_WEATHER_EXTRA_HOURS = "weather_extra_hours"  # h of a usual episode
CONF_WEATHER_STORM_STOP = "weather_storm_stop"
CONF_POOL_COVER = "pool_cover"  # the pool has a cover to put on
# Cost: the prices of the electricity and of the products
CONF_PRICE_BUY_SENSOR = "price_buy_sensor"  # currency/kWh, may carry price_00h…
CONF_PRICE_SELL_SENSOR = "price_sell_sensor"  # what the surplus is paid at
CONF_PRICE_BUY_FIXED = "price_buy_fixed"  # currency/kWh, without a sensor
CONF_PRICE_SELL_FIXED = "price_sell_fixed"
CONF_GRID_POWER_SENSOR = "grid_power_sensor"  # W: positive bought, negative sold
CONF_PUMP_NOMINAL_POWER = "pump_nominal_power"  # W, without a power sensor
CONF_COST_BALANCE = "cost_balance"  # more hours when cheaper than the chlorine
CONF_ACID_PRICE_SENSOR = "acid_price_sensor"  # price of a package, of the user
CONF_CHLORINE_PRICE_SENSOR = "chlorine_price_sensor"
CONF_GRANULAR_PRICE_SENSOR = "granular_price_sensor"
CONF_TABLETS_PRICE_SENSOR = "tablets_price_sensor"
CONF_PH_INCREASER_PRICE_SENSOR = "ph_increaser_price_sensor"
CONF_ALKALINITY_INCREASER_PRICE_SENSOR = "alkalinity_increaser_price_sensor"
# The products that cost money: the two dosed by a pump and those by hand.
COST_PRODUCTS = (
    PRODUCT_ACID,
    PRODUCT_CHLORINE,
    "granular",
    "tablets",
    "ph_increaser",
    "alkalinity_increaser",
)
PRODUCT_PRICE_SENSORS = {
    PRODUCT_ACID: CONF_ACID_PRICE_SENSOR,
    PRODUCT_CHLORINE: CONF_CHLORINE_PRICE_SENSOR,
    "granular": CONF_GRANULAR_PRICE_SENSOR,
    "tablets": CONF_TABLETS_PRICE_SENSOR,
    "ph_increaser": CONF_PH_INCREASER_PRICE_SENSOR,
    "alkalinity_increaser": CONF_ALKALINITY_INCREASER_PRICE_SENSOR,
}
# Cleaning mode: the pool vacuum and the backwash of the filter
CONF_CLEANING_HOLD_HOURS = "cleaning_hold_hours"
CONF_BACKWASH_SECONDS = "backwash_seconds"
CONF_RINSE_SECONDS = "rinse_seconds"
CONF_PH_INCREASER_TYPE = "ph_increaser_type"
CONF_PH_INCREASER_DOSE = "ph_increaser_dose"  # g (mL, a liquid) per 10 m3 for +0.2
# The alkalinity increaser (sodium bicarbonate), added by hand
CONF_ALKALINITY_INCREASER_DOSE = "alkalinity_increaser_dose"  # g/10 m3 for +10 ppm
CONF_ALKALINITY_MIN = "alkalinity_min"  # ppm as CaCO3
CONF_ALKALINITY_TARGET = "alkalinity_target"
CONF_ALKALINITY_MAX = "alkalinity_max"
CONF_ALKALINITY_MAX_STEP = "alkalinity_max_step"  # ppm raised in one batch
CONF_ALKALINITY_TEST_DAYS = "alkalinity_test_days"  # a test counts this long
CONF_ALKALINITY_PH_FIRST = "alkalinity_ph_first"  # below this pH, the pH first
# How far below its band the pH goes before a pH increaser is suggested.
CONF_PH_UP_MARGIN = "ph_up_margin"
CONF_PH_UP_MAX_STEP = "ph_up_max_step"  # pH a batch of increaser raises at most
# Minutes the pump is asked to stay on after a product is poured in by hand
CONF_MANUAL_MIX_MINUTES = "manual_mix_minutes"  # 0: off
CONF_PROBE_REMINDER_HOURS = "probe_reminder_hours"
CONF_CYA_LIMIT = "cya_limit"  # ppm
CONF_SWIM_WAIT_MINUTES = "swim_wait_minutes"
CONF_RAIN_THRESHOLD = "rain_threshold"  # mm in a day
CONF_RAIN_EXTRA_HOURS = "rain_extra_hours"
CONF_FILTER_HOURS = "filter_hours"  # h of pump between cleanings; 0: off
CONF_FILTER_PRESSURE_SENSOR = "filter_pressure_sensor"
CONF_FILTER_PRESSURE_MAX = "filter_pressure_max"
CONF_PUMP_POWER_SENSOR = "pump_power_sensor"  # W
CONF_PUMP_VOLTAGE_SENSOR = "pump_voltage_sensor"  # V
CONF_FILTER_CLOG_DROP = "filter_clog_drop"  # %
CONF_FILTER_NO_FLOW_SHARE = "filter_no_flow_share"  # % of the baseline
CONF_FILTER_NO_FLOW_WATTS = "filter_no_flow_watts"
CONF_FILTER_RISE = "filter_rise"  # %
# % over the end of the run before that asks whether the filter was cleaned
CONF_FILTER_CLEANED_RISE = "filter_cleaned_rise"
# The suction and the pool cleaner that hangs from it
CONF_SUCTION_DEFAULT = "suction_default"  # where the pump takes its water from
CONF_CLEANER_STEP_DROP = "cleaner_step_drop"  # % in a few minutes
CONF_CLEANER_STEP_MINUTES = "cleaner_step_minutes"  # it has to last
CONF_CLEANER_AIR_SWING = "cleaner_air_swing"  # % from the lowest to the highest
CONF_CLEANER_AIR_MINUTES = "cleaner_air_minutes"  # window of the swings
CONF_CLEANER_CAMERA_CHECK = "cleaner_camera_check"  # does the cleaner move?
CONF_POOL_CAMERA = "pool_camera"  # camera that sees the floor of the pool
CONF_CLEANER_AI_TASK = "cleaner_ai_task"  # ai_task entity that compares
CONF_CLEANER_CAMERA_GAP = "cleaner_camera_gap"  # min between the two images
CONF_CLEANER_CAMERA_EVERY = "cleaner_camera_every"  # h of pump between checks
# Wind that fills the pool with leaves, well under a wind episode
CONF_GUST_SENSOR = "gust_sensor"  # gusts measured by a station
CONF_LEAF_WIND_GUST = "leaf_wind_gust"  # km/h; 0: off

# --- Chlorine added by hand --------------------------------------------------
CONF_TABLET_TYPE = "tablet_type"
CONF_TABLET_CONCENTRATION = "tablet_concentration"  # % available chlorine
CONF_TABLET_WEIGHT = "tablet_weight"  # g
CONF_TABLET_DAYS = "tablet_days"
CONF_GRANULAR_TYPE = "granular_type"
CONF_GRANULAR_CONCENTRATION = "granular_concentration"
# mV below which the water is taken to have no free chlorine at all.
CONF_ZERO_CHLORINE_ORP = "zero_chlorine_orp"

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
    CONF_IRRADIANCE_SENSOR,
    CONF_UV_SENSOR,
    CONF_CLOUD_SENSOR,
    CONF_RAIN_SENSOR,
    CONF_ACID_SCALE,
    CONF_CHLORINE_SCALE,
    CONF_BATHERS_ENTITY,
    CONF_OCCUPANCY_ENTITY,
    CONF_WEATHER_ENTITY,
    CONF_FILTER_PRESSURE_SENSOR,
    CONF_PUMP_POWER_SENSOR,
    CONF_PUMP_VOLTAGE_SENSOR,
    CONF_POOL_CAMERA,
    CONF_CLEANER_AI_TASK,
    CONF_GUST_SENSOR,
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
    # The hourly prices of the Spanish market (ESIOS), when they are there.
    CONF_PRICE_BUY_SENSOR: "sensor.pvpc",
    CONF_PRICE_SELL_SENSOR: "sensor.esios_injection_price",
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
    CONF_CHEMISTRY_URGENCY_MAX_HOURS: 2.0,
    CONF_WEATHER_UV_LOW: 3.0,
    CONF_WEATHER_UV_HIGH: 8.0,
    CONF_WEATHER_IRRADIATION_LOW: 4.0,
    CONF_WEATHER_IRRADIATION_HIGH: 7.0,
    CONF_WEATHER_MAX_INCREASE: 30.0,
    CONF_WEATHER_AIR_THRESHOLD: 28.0,
    CONF_WEATHER_AIR_INCREASE: 2.0,
    CONF_WEATHER_AIR_MAX_INCREASE: 10.0,
    CONF_QUALITY_MAX_EXTRA_HOURS: 2.0,
    CONF_QUALITY_MAX_REDUCTION: 1.0,
    CONF_QUALITY_STABLE_DAYS: 3.0,
    CONF_CHEMISTRY_URGENCY_GRID: True,
    CONF_FALLBACK_HOURS: 6.0,
    CONF_AWAY_HOURS: 2.0,
    CONF_RECALC_DELTA: 2.0,
    CONF_SMART_MIN_SHARE: 50.0,
    CONF_DAY_START: "00:00:00",
    CONF_DEADLINE: "17:00:00",
    # The usual carboy, by weight. Installations older than 0.7.1 keep their
    # capacity in litres: the migration writes it down.
    CONF_ACID_CAPACITY: 23.0,
    CONF_CHLORINE_CAPACITY: 23.0,
    CONF_ACID_CAPACITY_UNIT: "kg",
    CONF_CHLORINE_CAPACITY_UNIT: "kg",
    CONF_ACID_CONCENTRATION: None,
    CONF_CHLORINE_CONCENTRATION: None,
    CONF_ACID_INITIAL_CONSUMED: 0.0,
    CONF_CHLORINE_INITIAL_CONSUMED: 0.0,
    CONF_BOTTLE_LOW_PERCENT: 10.0,
    CONF_BOTTLE_LOW_DAYS: 7.0,
    CONF_BOTTLE_LOW_MIN_HISTORY: 7.0,
    CONF_ACID_TYPE: "hydrochloric",
    CONF_ACID_DENSITY: None,
    CONF_ACID_RULE_VOLUME: None,
    CONF_ACID_RULE_PH: None,
    CONF_ACID_RULE_WATER: None,
    CONF_CHLORINE_TYPE: "sodium_hypochlorite",
    CONF_CHLORINE_DENSITY: None,
    CONF_ACID_PRODUCT_CONFIRMED: True,
    CONF_FREE_CHLORINE_TARGET: 2.0,
    CONF_FREE_CHLORINE_MAX_AGE: 24.0,
    CONF_DOSE_FRACTION: 60.0,
    CONF_RESPONSE_MEMORY_DAYS: 14.0,
    CONF_RESPONSE_MAX_DEVIATION: 50.0,
    CONF_CHLORINE_PH_EFFECT: 0.02,
    CONF_PH_NATURAL_DRIFT: 0.05,
    CONF_ACID_DOSE_FACTOR: 1.0,
    CONF_CHLORINE_DOSE_FACTOR: 1.0,
    CONF_ACID_MAX_FLOW_RATE: 105.0,
    CONF_CHLORINE_MAX_FLOW_RATE: 105.0,
    CONF_POOL_SHAPE: None,
    CONF_POOL_LENGTH: None,
    CONF_POOL_WIDTH: None,
    CONF_POOL_DIAMETER: None,
    CONF_POOL_SURFACE: None,
    CONF_POOL_DEPTH_MIN: None,
    CONF_POOL_DEPTH_MAX: None,
    CONF_POOL_PROFILE: "slope",
    CONF_POOL_SHALLOW_PERCENT: None,
    CONF_POOL_DEEP_PERCENT: None,
    CONF_POOL_STEPS_RADIUS: None,
    CONF_POOL_STEPS_SURFACE: None,
    CONF_POOL_STEPS_DEPTH: None,
    CONF_POOL_EXTRA_SURFACE: None,
    CONF_POOL_VOLUME: None,
    CONF_PUMP_FLOW: None,
    CONF_ENVIRONMENT_MAX_AGE: 30.0,
    CONF_NOTICE_REMINDER_HOURS: 12.0,
    CONF_NOTICE_STABLE_MINUTES: 10.0,
    CONF_NOTICE_MAX_PER_HOUR: 4,
    CONF_NOTICE_GRACE_MINUTES: 15.0,
    CONF_INTERLOCK_ALL_DOSES: True,
    CONF_MANUAL_DOSE_FLOW_WAIT: 2.0,
    CONF_MIN_FLOW_MINUTES: 15.0,
    CONF_READING_MAX_AGE: 10.0,
    CONF_START_SETTLE_MINUTES: 10.0,
    CONF_START_SETTLE_PH: 0.02,
    CONF_START_SETTLE_ORP: 5.0,
    CONF_START_SETTLE_MAX_MINUTES: 90.0,
    CONF_PH_FLOW_OFFSET_MODE: "auto",
    CONF_PH_FLOW_OFFSET_MANUAL: 0.0,
    CONF_PH_FLOW_OFFSET_MAX: 1.0,
    CONF_PH_FLOW_OFFSET_SPREAD: 0.15,
    CONF_ORP_FLOW_OFFSET_MODE: "auto",
    CONF_ORP_FLOW_OFFSET_MANUAL: 0.0,
    CONF_ORP_FLOW_OFFSET_MAX: 100.0,
    CONF_ORP_FLOW_OFFSET_SPREAD: 20.0,
    CONF_REST_SETTLE_MINUTES: 60.0,
    CONF_REST_SETTLE_MAX_MINUTES: 240.0,
    CONF_FLOW_OFFSET_SAMPLES: 7,
    CONF_FLOW_OFFSET_HISTORY_DAYS: 14,
    CONF_PRODUCT_GAP: 15.0,
    CONF_CHLORINE_MAX_PH: 7.8,
    CONF_ALARM_DELAY: 30.0,
    CONF_DOSE_VOLUME_FIELD: "my_volume",
    CONF_DOSE_DURATION_FIELD: "my_duration",
    CONF_PH_SETPOINT: 7.4,
    CONF_PH_HYSTERESIS: 0.1,
    CONF_PH_BAND_LOW: 7.2,
    CONF_PH_BAND_HIGH: 7.6,
    CONF_PH_ALARM_LOW: 6.8,
    CONF_PH_ALARM_HIGH: 8.0,
    CONF_PH_VALID_MIN: 6.0,
    CONF_PH_VALID_MAX: 9.0,
    CONF_ORP_SETPOINT: 700.0,
    CONF_ORP_HYSTERESIS: 20.0,
    CONF_ORP_BAND_LOW: 650.0,
    CONF_ORP_BAND_HIGH: 750.0,
    CONF_ORP_ALARM_LOW: 550.0,
    CONF_ORP_ALARM_HIGH: 800.0,
    CONF_ORP_VALID_MIN: 150.0,
    CONF_ORP_VALID_MAX: 950.0,
    CONF_ACID_MIN_DOSE: 50.0,
    CONF_ACID_MAX_DOSE: 300.0,
    CONF_ACID_FIXED_DOSE: 150.0,
    CONF_ACID_DAILY_LIMIT: 1000.0,
    CONF_ACID_MIXING_MINUTES: 45.0,
    CONF_ACID_FLOW_RATE: 50.0,
    CONF_ACID_MIN_EFFECT: 0.02,
    CONF_CHLORINE_MIN_DOSE: 50.0,
    CONF_CHLORINE_MAX_DOSE: 300.0,
    CONF_CHLORINE_FIXED_DOSE: 150.0,
    CONF_CHLORINE_DAILY_LIMIT: 1000.0,
    CONF_CHLORINE_MIXING_MINUTES: 45.0,
    CONF_CHLORINE_FLOW_RATE: 50.0,
    CONF_CHLORINE_MIN_EFFECT: 3.0,
    CONF_PH_PROBE_TYPE: "atlas_consumer",
    CONF_PH_PROBE_LIFE: None,
    CONF_PH_PROBE_RECALIBRATION: None,
    CONF_PH_PROBE_INSTALLED: None,
    CONF_ORP_PROBE_TYPE: "atlas_consumer",
    CONF_ORP_PROBE_LIFE: None,
    CONF_ORP_PROBE_RECALIBRATION: None,
    CONF_ORP_PROBE_INSTALLED: None,
    CONF_PH_REFERENCE_TOLERANCE: 0.2,
    CONF_ORP_REFERENCE_TOLERANCE: 50.0,
    CONF_PH_SECONDARY_THRESHOLD: 0.3,
    CONF_ORP_SECONDARY_THRESHOLD: 60.0,
    CONF_SECONDARY_HOURS: 2.0,
    CONF_FLAT_HOURS: 24.0,
    CONF_PROBE_WARNING_DAYS: 14.0,
    CONF_LOW_CONFIDENCE_POLICY: "stop",
    CONF_ORP_KIT_TOLERANCE: 150.0,
    CONF_IMPORT_HISTORY: True,
    CONF_COOPERATIVE: False,
    CONF_HOLD_MAX: 60.0,
    CONF_READING_REQUEST_HOURS: 12.0,
    CONF_CHLORINE_EVENING: True,
    CONF_VERY_BAD_PH: 7.8,
    CONF_VERY_BAD_ORP: None,
    CONF_SCALE_TOLERANCE: 50.0,
    CONF_ACID_SCALE_TARE: None,
    CONF_CHLORINE_SCALE_TARE: None,
    CONF_MIN_TURNOVERS: 1.0,
    CONF_FROST_PROTECTION: False,
    CONF_FROST_TEMPERATURE: 3.0,
    CONF_FROST_HYSTERESIS: 1.0,
    CONF_WATER_TEST_DAYS: 14.0,
    CONF_KIT_REMINDER_DAYS: 7.0,
    CONF_CALIBRATION_MIN_WAIT: 30.0,
    CONF_CALIBRATION_STABLE_SECONDS: 60.0,
    CONF_PH_STABLE_TOLERANCE: 0.01,
    CONF_CALIBRATION_MIN_READINGS: 3.0,
    CONF_PH_CALIBRATION_ACCEPT: 0.1,
    CONF_ORP_CALIBRATION_ACCEPT: 10.0,
    CONF_PRIME_VOLUME: 50.0,
    CONF_PRIME_MAX_MINUTES: 3.0,
    CONF_ORP_STABLE_TOLERANCE: 2.0,
    CONF_CALIBRATION_MAX_MINUTES: 10.0,
    CONF_ORP_STANDARD: 225.0,
    CONF_HEALTH_SLOPE_GOOD: 90.0,
    CONF_HEALTH_SLOPE_FAIR: 80.0,
    CONF_HEALTH_RESPONSE_GOOD: 60.0,
    CONF_HEALTH_RESPONSE_FAIR: 180.0,
    CONF_VALIDATION_CHECKS: 2.0,
    CONF_VALIDATION_DAYS: 3.0,
    CONF_CHECK_START_DAYS: 14.0,
    CONF_CHECK_MAX_DAYS: None,
    CONF_KIT_PRIORITY_HOURS: 3.0,
    CONF_CHLORINE_MAX_FREE: 3.0,
    CONF_CHLORINE_TEST_DAYS: 14.0,
    CONF_ORP_ANCHOR_HOURS: 72.0,
    CONF_BIG_CORRECTION_SHARE: 50.0,
    CONF_KIT_PH_UNCERTAINTY: 0.2,
    CONF_KIT_CHLORINE_UNCERTAINTY: 0.5,
    CONF_TASK_REMINDER_HOURS: 24.0,
    CONF_KIT_PROFILE: "oto_phenol_red",
    CONF_KIT_CHLORINE_SCALE: None,
    CONF_KIT_PH_SCALE: None,
    CONF_KIT_PHOTO_AI_TASK: None,
    CONF_KIT_PHOTO_KEEP_MINUTES: 0.0,
    CONF_KIT_PHOTO_AUTO_LOG: False,
    CONF_WEATHER_ALERT_ENTITIES: None,
    CONF_AEMET_API_KEY: None,
    CONF_AEMET_ZONE: None,
    CONF_AEMET_KEY_NOTICE_DAYS: 14,
    CONF_WEATHER_DUST: True,
    CONF_WEATHER_RAIN_HOUR: 8.0,
    CONF_WEATHER_RAIN_DAY: 20.0,
    CONF_WEATHER_DUST_THRESHOLD: 100.0,
    CONF_WEATHER_MUD_HOURS: 6.0,
    CONF_WEATHER_GUST: 60.0,
    CONF_WEATHER_HEAT: 35.0,
    CONF_WEATHER_UV: 11.0,
    CONF_WEATHER_LEAD_HOURS: 24.0,
    CONF_WEATHER_EXTRA_HOURS: 1.0,
    CONF_WEATHER_STORM_STOP: True,
    CONF_POOL_COVER: False,
    CONF_PRICE_BUY_SENSOR: None,
    CONF_PRICE_SELL_SENSOR: None,
    CONF_PRICE_BUY_FIXED: None,
    CONF_PRICE_SELL_FIXED: None,
    CONF_GRID_POWER_SENSOR: None,
    CONF_PUMP_NOMINAL_POWER: None,
    CONF_COST_BALANCE: True,
    CONF_ACID_PRICE_SENSOR: None,
    CONF_CHLORINE_PRICE_SENSOR: None,
    CONF_GRANULAR_PRICE_SENSOR: None,
    CONF_TABLETS_PRICE_SENSOR: None,
    CONF_PH_INCREASER_PRICE_SENSOR: None,
    CONF_ALKALINITY_INCREASER_PRICE_SENSOR: None,
    CONF_CLEANING_HOLD_HOURS: 3.0,
    CONF_BACKWASH_SECONDS: 120.0,
    CONF_RINSE_SECONDS: 30.0,
    CONF_PH_INCREASER_TYPE: "sodium_carbonate",
    CONF_PH_INCREASER_DOSE: None,
    CONF_ALKALINITY_INCREASER_DOSE: 168.0,
    CONF_ALKALINITY_MIN: 80.0,
    CONF_ALKALINITY_TARGET: 100.0,
    CONF_ALKALINITY_MAX: 120.0,
    CONF_ALKALINITY_MAX_STEP: 15.0,
    CONF_ALKALINITY_TEST_DAYS: 30.0,
    CONF_ALKALINITY_PH_FIRST: 6.8,
    CONF_PH_UP_MARGIN: 0.1,
    CONF_PH_UP_MAX_STEP: 0.15,
    CONF_MANUAL_MIX_MINUTES: 60.0,
    CONF_PROBE_REMINDER_HOURS: 24.0,
    CONF_CYA_LIMIT: 50.0,
    CONF_SWIM_WAIT_MINUTES: 30.0,
    CONF_RAIN_THRESHOLD: 10.0,
    CONF_RAIN_EXTRA_HOURS: 1.0,
    CONF_FILTER_HOURS: 40.0,
    CONF_FILTER_PRESSURE_MAX: None,
    CONF_FILTER_CLOG_DROP: 8.0,
    CONF_FILTER_NO_FLOW_SHARE: 40.0,
    CONF_FILTER_NO_FLOW_WATTS: 50.0,
    CONF_FILTER_RISE: 12.0,
    CONF_FILTER_CLEANED_RISE: 4.0,
    CONF_SUCTION_DEFAULT: "skimmers",
    CONF_CLEANER_STEP_DROP: 5.0,
    CONF_CLEANER_STEP_MINUTES: 5.0,
    CONF_CLEANER_AIR_SWING: 10.0,
    CONF_CLEANER_AIR_MINUTES: 5.0,
    CONF_CLEANER_CAMERA_CHECK: False,
    CONF_CLEANER_CAMERA_GAP: 10.0,
    CONF_CLEANER_CAMERA_EVERY: 2.0,
    CONF_LEAF_WIND_GUST: 35.0,
    CONF_TABLET_TYPE: "trichlor",
    CONF_TABLET_CONCENTRATION: None,
    CONF_TABLET_WEIGHT: 200.0,
    CONF_TABLET_DAYS: 7.0,
    CONF_GRANULAR_TYPE: "dichlor",
    CONF_GRANULAR_CONCENTRATION: None,
    CONF_ZERO_CHLORINE_ORP: 450.0,
}

# --- Settings changed from entities (kept in the store, not in options) ----
SETTING_BOOST_DURATION = "boost_duration"  # h
SETTING_MANAGEMENT = "management"  # master switch of the automatic management
SETTING_ACID_MODE = "acid_mode"
SETTING_CHLORINE_MODE = "chlorine_mode"
# automatic, automatic_shadow, basic or manual
SETTING_FILTRATION_MODE = "filtration_mode"
SETTING_FORCED_HOURS = "forced_hours"  # h a day in the manual mode
SETTING_FORCED_DURATION = "forced_duration"  # until_changed, today or days
SETTING_FORCED_DAYS = "forced_days"  # days the forced hours last
SETTING_MANUAL_QUALITY_EXTRAS = "manual_quality_extras"
SETTING_ENVIRONMENT_MODE = "environment_mode"  # off, shadow or active
SETTING_DOSE_LEARNING_MODE = "dose_learning_mode"  # off, shadow or active
SETTING_ENERGY_POLICY = "energy_policy"  # automatic, quality_first or saving
SETTING_SHOCK_AUTO = "shock_auto"  # shock on its own when the pool asks for it
SETTING_SUCTION = "suction"  # where the valves are; None: the default
SETTING_ACID_OUT_OF_SERVICE = "acid_out_of_service"
SETTING_CHLORINE_OUT_OF_SERVICE = "chlorine_out_of_service"
OUT_OF_SERVICE_SETTINGS = {
    PRODUCT_ACID: SETTING_ACID_OUT_OF_SERVICE,
    PRODUCT_CHLORINE: SETTING_CHLORINE_OUT_OF_SERVICE,
}
MODE_SETTINGS = {
    PRODUCT_ACID: SETTING_ACID_MODE,
    PRODUCT_CHLORINE: SETTING_CHLORINE_MODE,
}
# Price of a package of each product and its size (L, kg or tablets).
SETTING_PRICE = {product: f"{product}_price" for product in COST_PRODUCTS}
SETTING_PACKAGE = {product: f"{product}_package" for product in COST_PRODUCTS}
DEFAULT_SETTINGS: dict[str, Any] = {
    **dict.fromkeys(SETTING_PRICE.values()),
    # The liquids default to the bottle in use; the rest to a usual package.
    SETTING_PACKAGE[PRODUCT_ACID]: None,
    SETTING_PACKAGE[PRODUCT_CHLORINE]: None,
    SETTING_PACKAGE["granular"]: 5.0,  # kg
    SETTING_PACKAGE["tablets"]: 25.0,  # tablets
    SETTING_PACKAGE["ph_increaser"]: 5.0,  # kg, or L of a liquid
    SETTING_PACKAGE["alkalinity_increaser"]: 5.0,  # kg
    SETTING_BOOST_DURATION: 2.0,
    SETTING_MANAGEMENT: True,
    SETTING_ACID_MODE: "shadow",
    SETTING_CHLORINE_MODE: "shadow",
    SETTING_ACID_OUT_OF_SERVICE: False,
    SETTING_CHLORINE_OUT_OF_SERVICE: False,
    SETTING_FILTRATION_MODE: "automatic",
    SETTING_FORCED_HOURS: 6.0,
    SETTING_FORCED_DURATION: "until_changed",
    SETTING_FORCED_DAYS: 3.0,
    SETTING_MANUAL_QUALITY_EXTRAS: True,
    SETTING_ENVIRONMENT_MODE: "shadow",
    SETTING_DOSE_LEARNING_MODE: "shadow",
    SETTING_ENERGY_POLICY: "automatic",
    SETTING_SHOCK_AUTO: False,
    SETTING_SUCTION: None,
}

# --- Services --------------------------------------------------------------
SERVICE_BOOST = "boost"
SERVICE_CANCEL_BOOST = "cancel_boost"
SERVICE_NEW_BOTTLE = "new_bottle"
SERVICE_DOSE = "dose"
SERVICE_REFERENCE_READING = "reference_reading"
SERVICE_LOG_CALIBRATION = "log_calibration"
SERVICE_NEW_PROBE = "new_probe"
SERVICE_RESET_LEARNING = "reset_learning"
SERVICE_DISCARD_DOSES = "discard_doses"
SERVICE_LOG_MANUAL_DOSE = "log_manual_dose"
SERVICE_ADJUST_BOTTLE = "adjust_bottle"
SERVICE_LOG_WATER_TEST = "log_water_test"
SERVICE_SHOCK = "shock"
SERVICE_TABLETS_REMOVED = "tablets_removed"
SERVICE_FILTER_CLEANED = "filter_cleaned"
SERVICE_ANSWER_FILTER_QUESTION = "answer_filter_question"
SERVICE_SET_FILTRATION_HOURS = "set_filtration_hours"
SERVICE_RESUME_AUTO = "resume_auto"
SERVICE_CALIBRATE_PROBE = "calibrate_probe"
SERVICE_CALIBRATION_NEXT = "calibration_next"
SERVICE_CALIBRATION_CANCEL = "calibration_cancel"
SERVICE_CALIBRATION_WAIT = "calibration_wait"
SERVICE_REASSESS_PROBE = "reassess_probe"
SERVICE_SET_PROBE_INFO = "set_probe_info"
SERVICE_PRIME = "prime"
SERVICE_SET_FLOW_OFFSET = "set_flow_offset"
ATTR_VALUE = "value"
ATTR_RELEARN = "relearn"
SERVICE_CANCEL_PRIME = "cancel_prime"
ATTR_HEALTH = "health"
ATTR_REASON = "reason"
ATTR_LOT = "lot"
ATTR_NOTES = "notes"
ATTR_INCLUDE_MANUAL = "include_manual"
ATTR_WASTED = "wasted"
ATTR_POINTS = "points"
ATTR_MODE = "mode"
ATTR_PROBE_TYPE = "probe_type"
ATTR_MODEL = "model"
ATTR_HOURS = "hours"
ATTR_DAYS = "days"
ATTR_CALCIUM_HARDNESS = "calcium_hardness"
ATTR_TDS = "tds"
ATTR_CONFIRM = "confirm"
ATTR_NOW = "now"
ATTR_AMOUNT = "amount"
ISSUE_COOPERATIVE_AVAILABLE = "cooperative_available"
ISSUE_COORDINATION_INCOMPATIBLE = "coordination_incompatible"
ATTR_USE_SUGGESTED = "use_suggested"
ATTR_HALF = "half"
ATTR_DURATION_MIN = "duration_min"
ATTR_TIME = "time"
ATTR_REMAINING = "remaining"
ATTR_TOTAL_ALKALINITY = "total_alkalinity"
ATTR_CYANURIC_ACID = "cyanuric_acid"
ATTR_UNIT = "unit"
ATTR_MANUFACTURED = "manufactured"
ATTR_UNCONFIRMED = "unconfirmed"
UNCONFIRMED_REFUND = "refund"
UNCONFIRMED_KEEP = "keep"
ISSUE_ACID_PRODUCT = "acid_product_unconfirmed"
ISSUE_LEARNED_RATIO = "learned_ratio_differs"
ISSUE_GEOMETRY = "pool_geometry_missing"
ISSUE_AEMET_KEY_EXPIRED = "aemet_key_expired"
ISSUE_AEMET_KEY_REJECTED = "aemet_key_rejected"
ISSUE_LEARNED_VOLUME = "learned_volume_differs"
ATTR_IMPORT_HISTORY = "import_history"
ATTR_MODELS = "models"
ATTR_START = "start"
ATTR_END = "end"

# What "Reset learning" can forget on its own.
LEARNED_THERMAL = "thermal"
LEARNED_PH = "ph"
LEARNED_CHLORINE = "chlorine"
LEARNED_FILTRATION = "filtration"
LEARNED_ACID_RESPONSE = "acid_response"
LEARNED_CHLORINE_RESPONSE = "chlorine_response"
LEARNED_MODELS = [
    LEARNED_THERMAL,
    LEARNED_PH,
    LEARNED_CHLORINE,
    LEARNED_FILTRATION,
    LEARNED_ACID_RESPONSE,
    LEARNED_CHLORINE_RESPONSE,
]
ATTR_VOLUME = "volume"
ATTR_PROBE = "probe"
ATTR_KIND = "kind"
ATTR_PH = "ph"
ATTR_ORP = "orp"
ATTR_FREE_CHLORINE = "free_chlorine"
ATTR_CONFIG_ENTRY_ID = "config_entry_id"
ATTR_SOURCE = "source"
ATTR_DOUBTFUL = "doubtful"
ATTR_AT = "at"
ATTR_ANSWER = "answer"
ATTR_MEDIA = "media"
ATTR_POSITIONS = "positions"
SERVICE_ANALYZE_KIT_PHOTO = "analyze_kit_photo"
SERVICE_START_CLEANING = "start_cleaning"
SERVICE_STOP_CLEANING = "stop_cleaning"
SERVICE_CLEANING_NEXT = "cleaning_next"
SERVICE_REPORT_MUD_RAIN = "report_mud_rain"
SERVICE_SET_SUCTION = "set_suction"
ATTR_POSITION = "position"
ATTR_FLOOR_CLEAN = "floor_clean"
ATTR_HAPPENED = "happened"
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
