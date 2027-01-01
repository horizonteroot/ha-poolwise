# Entities

Entity IDs are fixed in English (`sensor.poolwise_…`); visible names are
translated.

| Entity | Description |
|--------|-------------|
| `sensor.poolwise_water_temperature` | Last water temperature taken with flow (attributes: `measured_at`, `stale`) |
| `sensor.poolwise_guaranteed_hours` | Hours to filter today whatever the sun (attributes: `reason`, `temperature`, `rule_hours`, `rule_reason`, `urgency_hours_guaranteed`, `urgency_hours_to_maximum`) |
| `sensor.poolwise_maximum_hours` | Hours to filter today with solar surplus |
| `sensor.poolwise_filtration_deadline` | When the guaranteed hours should be done |
| `sensor.poolwise_filtered_hours_today` | Hours filtered in the filtration day, boost included |
| `sensor.poolwise_filtration_status` | Boost, filtering, hours pending, guaranteed hours done or done for today |
| `sensor.poolwise_filtration_reason` | Why the hours are what they are (diagnostic) |
| `sensor.poolwise_explanation` | What PoolWise is doing and why, in the language of Home Assistant |
| `sensor.poolwise_boost_end` | When the boost in progress ends |
| `binary_sensor.poolwise_pump_running` | Whether water is flowing |
| `binary_sensor.poolwise_urgency` | Filtration is urgent (for SolarSplit) (attributes: `reasons`, `extra_hours_needed`, `extra_hours`, `extra_hours_guaranteed`, `extra_hours_to_maximum`, `extra_hours_maximum`, `extra_hours_from_grid`, `corrections`) |
| `binary_sensor.poolwise_boost_active` | A boost is in progress (attributes: `start_cause`, `last_started_at`, `last_ended_at`, `last_start_cause`, `last_end_cause`, and the hand-back ones) |
| `button.poolwise_boost`, `button.poolwise_cancel_boost` | Start and cancel a boost |
| `number.poolwise_boost_duration` | Duration of a boost |
| `sensor.poolwise_ph`, `sensor.poolwise_orp` | Last readings taken with flow (attributes: setpoint and ideal band) |
| `sensor.poolwise_<product>_status` | What the loop of the product is doing and why (attributes: mode, proposed dose, last dose check, `mixing_dose`, `mixing_minutes_left`, `mixing_paused`, `possibly_unprimed`) |
| `sensor.poolwise_<product>_proposed_dose` | Dose PoolWise would give or is giving |
| `sensor.poolwise_<product>_dosed_today` | Volume dosed today |
| `select.poolwise_<product>_mode` | Off, shadow or automatic |
| `switch.poolwise_automatic_management` | Master switch of the chemistry |
| `binary_sensor.poolwise_interlock_alarm` | A peristaltic pump was dosing without flow and has not been seen stopped yet (attributes: `stopping`, `unconfirmed`, `trips`, `last_trip`, `all_doses`) |
| `sensor.poolwise_<product>_dose` | Dose in progress from the real pump state: idle, dosing or no flow (attributes: volume, target, start, origin, last dose, warning) |
| `sensor.poolwise_acid_suggested_dose` | Acid that takes the pool to the pH setpoint; informative |
| `button.poolwise_<product>_dose_suggested` | Give half the suggested dose, safely |
| `sensor.poolwise_pool_volume`, `_water_surface`, `_mean_depth`, `_learned_volume` | See [Pool geometry](configuration.md#pool-geometry) |
| `sensor.poolwise_turnover_time`, `_turnovers_today` | With a pump flow |
| `sensor.poolwise_air_temperature`, `_irradiance`, `_uv_index`, `_irradiation_today`, `_forecast_24h`, `_evaporation`, `select.poolwise_environment_mode` | See [Environment](configuration.md#environment) |
| `binary_sensor.poolwise_ph_alarm`, `binary_sensor.poolwise_orp_alarm` | Out of the alarm range |
| `sensor.poolwise_chlorine_suggested_dose` | Chlorine that takes the free chlorine to its target; see [Suggested chlorine dose](dosing.md#suggested-chlorine-dose) |
| `sensor.poolwise_acid_response`, `sensor.poolwise_chlorine_response` | Learned response to the doses, with the learned and the configured ratio in its attributes; see [Dose ratio](dosing.md#dose-ratio) |
| `select.poolwise_dose_learning_mode` | Off, shadow or active |
| `button.poolwise_<product>_accept_ratio` | Write the learned ratio to the options (press twice to confirm) |
| `binary_sensor.poolwise_<product>_blocked` | Blocked after doses without effect |
| `button.poolwise_<product>_resume` | Clear the block |
| `sensor.poolwise_<product>_remaining`, `_remaining_percent` | What is left in the bottle (`acid` or `chlorine`) |
| `sensor.poolwise_<product>_consumed` | Volume dosed since PoolWise was installed |
| `sensor.poolwise_<product>_daily_consumption`, `_days_remaining` | Average use and days left |
| `binary_sensor.poolwise_<product>_bottle_low` | The bottle is low |
| `button.poolwise_<product>_new_bottle` | A new bottle was fitted |
| `sensor.poolwise_<probe>_confidence` | How far the probe (`ph` or `orp`) is trusted; every test in its attributes |
| `sensor.poolwise_<probe>_deviation` | Estimated deviation of the probe |
| `sensor.poolwise_<probe>_probe_age`, `_probe_life`, `_calibration_due` | Days installed, life remaining and days until recalibration |
| `button.poolwise_<probe>_new_probe` | A new probe was fitted |
| `sensor.poolwise_<probe>_health` | Good, fair or worn from the last calibration; history, validation and next check in its attributes |
| `button.poolwise_<probe>_calibrate`, `button.poolwise_<probe>_check` | Start the calibration assistant, or a check in a standard solution |
| `sensor.poolwise_calibration_assistant`, `button.poolwise_calibration_next`, `button.poolwise_calibration_wait`, `button.poolwise_calibration_cancel` | The calibration under way, its step and what to do; keep waiting for a reading that still drifts |
| `todo.poolwise_tasks`, `sensor.poolwise_open_tasks` | What PoolWise needs you to do; see [Tasks for you](care.md#tasks-for-you) |
| `calendar.poolwise_maintenance` | What is coming: calibrations, end of life, filter, bottles, tablets, checks |
| `number.poolwise_reference_ph`, `_reference_orp`, `_reference_free_chlorine`, `_reference_total_alkalinity`, `_reference_cyanuric_acid` | Readings of a test kit or photometer |
| `select.poolwise_filtration_mode` | Automatic (default), automatic (shadow), basic or manual |
| `number.poolwise_forced_hours`, `select.poolwise_forced_duration`, `number.poolwise_forced_days`, `switch.poolwise_manual_quality_extras` | The [manual mode](filtration.md#manual-mode) |
| `sensor.poolwise_smart_hours` | Base hours the model learned for today's water |
| `sensor.poolwise_model_confidence` | Confidence in the model; the learned parameters in its attributes (diagnostic) |
| `sensor.poolwise_water_temperature_forecast`, `sensor.poolwise_tomorrow_hours` | Water temperature and guaranteed hours expected tomorrow |
| `sensor.poolwise_ph_drift`, `sensor.poolwise_chlorine_demand` | Learned drift of the pH and demand of chlorine (diagnostic) |
| `button.poolwise_reset_learning` | Forget everything learned |
| `sensor.poolwise_coordination` | Session with SolarSplit: `independent`, `proposed`, `cooperative` or `degraded`; the requests, the refusals and the plan in its attributes (diagnostic) |
| `select.poolwise_energy_policy` | Automatic, quality first or saving; see [Cooperative mode](solarsplit.md#cooperative-mode) |
| `binary_sensor.poolwise_safe_to_swim` | The pool can be used now (attribute `reasons`) |
| `binary_sensor.poolwise_<probe>_probe_decalibrated`, `button.poolwise_<probe>_acknowledge_probe` | The probe is not trusted; stop its reminders |
| `sensor.poolwise_langelier_index`, `sensor.poolwise_min_free_chlorine` | Water balance and the free chlorine the stabiliser asks for |
| `number.poolwise_reference_calcium_hardness`, `_reference_tds` | More readings of a water test |
| `binary_sensor.poolwise_frost_protection` | The frost protection wants the pump running (with frost protection on) |
| `sensor.poolwise_shock`, `button.poolwise_shock`, `button.poolwise_cancel_shock`, `switch.poolwise_automatic_shock` | Shock chlorination |
| `sensor.poolwise_filter_state`, `_filter_hours`, `_filter_days_since_cleaning`, `binary_sensor.poolwise_filter_needs_cleaning`, `button.poolwise_filter_cleaned` | The filter |
| `sensor.poolwise_pump_power_normalised`, `_pump_power_baseline`, `_pump_power_deviation` | Power of the pump against a clean filter, for the suction of now (with a pump power sensor) |
| `sensor.poolwise_filter_saturation_hours` | Hours of filtration until the filter counts as dirty, at the pace of now (with a pump power sensor) |
| `select.poolwise_suction` | Where the pump takes its water from: skimmers, main drain, pool cleaner or mixed |
| `sensor.poolwise_pool_cleaner` | The cleaner on the suction: fine, stuck or blocked, taking air, or not watched; see [Suction and pool cleaner](care.md#suction-and-pool-cleaner) |
| `binary_sensor.poolwise_safety_stop`, `button.poolwise_acknowledge_safety_stop` | The pump was stopped because it moved no water |
| `sensor.poolwise_tablets`, `button.poolwise_tablets_removed`, `sensor.poolwise_manual_suggestion` | Chlorine added by hand, and what to add by hand now with its steps |
| `switch.poolwise_acid_out_of_service`, `switch.poolwise_chlorine_out_of_service` | A dosing pump set aside: nothing is dosed by it and its product is suggested by hand |
| `sensor.poolwise_weather_risk` | Weather risk: `none`, `low`, `medium` or `high` (attributes: `summary`, `next_episode`, `active_alerts`, `sources_ok`, `sources_failing`, `aemet_key_expires`, `aemet_key_notice`, `episodes`, `alerts`, `adjustments`, `sources`) |
| `binary_sensor.poolwise_weather_alert` | An official weather warning is in force for your zone (attributes: `max_level`, `alerts`) |
| `sensor.poolwise_cleaning_assistant` | Step of the cleaning mode (attributes: `mode`, `step`, `steps`, `instructions`, `waiting`, `pump_held_stopped`, `ends_at`, `power_drop`, `vacuum_wanted`, `backwash_due`, `last`) |
| `button.poolwise_cleaning_start`, `_cleaning_start_waste`, `_backwash_start` | Start vacuuming, vacuuming to waste, or a guided backwash and rinse |
| `button.poolwise_cleaning_next`, `_cleaning_stop`, `_cleaning_floor_clean` | Next step of the cleaning (or more time to vacuum), stop it, and say the floor is clean |
| `button.poolwise_mud_rain_happened` | It rained mud: starts the recovery and the task of vacuuming |
| `sensor.poolwise_acid_best_time`, `sensor.poolwise_chlorine_best_time` | Part of the day when the doses of each product work best, learned from the doses checked (diagnostic) |
| `sensor.poolwise_cost_today`, `sensor.poolwise_cost_month`, `sensor.poolwise_cost_year` | What the pool costs: electricity of the pump and products (attributes: `electricity`, `electricity_grid`, `electricity_solar`, `product`, `products`, `amounts`, `energy_kwh`, `solar_share`…) |
| `sensor.poolwise_electricity_cost_today`, `sensor.poolwise_product_cost_today` | The two parts of the cost of today |
| `sensor.poolwise_pump_energy_today`, `sensor.poolwise_pump_solar_share` | Energy of the pump today and the share of it that came from the sun |
| `sensor.poolwise_cost_daily_average` | Mean daily cost of the last 30 days |
| `sensor.poolwise_cheapest_hours`, `binary_sensor.poolwise_cheap_hour` | The cheapest hours for the guaranteed hours the sun does not cover (attributes: `source`, `slots`, `hours_to_buy`, `mean_price`, `prices`) |
| `sensor.poolwise_hours_chlorine_balance` | What has been learned about filtration hours against chlorine (diagnostic) |
| `sensor.poolwise_total_alkalinity` | Total alkalinity, measured or estimated (attributes: `source`, `measured`, `measured_at`, `added_ppm`, `added_grams`, `state`, `suggested_grams`…) |
| `number.poolwise_<product>_price`, `number.poolwise_<product>_package` | Price and size of the package of the acid, the chlorine, the granular chlorine, the tablets, the pH increaser and the alkalinity increaser (attributes: `unit_price`, `unit`, `price_source`) |

The pool is one device; each probe and each bottle is a device of its own
under it. *Download diagnostics* on the integration gives the configuration
(without the notify action), the whole model and the last decisions.
