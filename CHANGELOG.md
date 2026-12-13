# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.2.0] - 2026-12-13

Closed-loop chemistry and the pump interlock (phase 2 of 6).

### Added

- **Closed-loop dosing of acid and chlorine.** Each product has a mode (off,
  shadow or automatic; shadow by default) and there is a master switch,
  *Automatic management*. pH goes first; chlorine is only dosed with the pH
  below 7.8. After each dose PoolWise waits for the water to mix, measures
  again and learns the real response of the pool (pH per mL of acid, mV per mL
  of chlorine, normalised by pH and temperature); the next dose is sized from
  it, between the minimum and the maximum dose and within the daily limit.
  The response is also learned in shadow mode, from the doses of others.
- **Valid readings only with flow**: the pump running for 15 minutes, a
  reading reported in the last 10 minutes and inside its credible range.
  `sensor.poolwise_ph` and `sensor.poolwise_orp` hold the last valid readings.
- **Pump interlock**, with the highest priority and in every mode: no dose is
  asked for without flow; when the pump stops, becomes unknown or unavailable
  the peristaltic pumps are stopped at once (state listener, not polling) and
  the stop is retried until the controller confirms; every dose has a bounded
  duration; a peristaltic pump found running without flow when Home Assistant
  starts is stopped. See [docs/safety.md](docs/safety.md), which also
  recommends a local interlock in the firmware of the controller.
- A product is **blocked** after two doses in a row without effect or with the
  opposite effect, or three that never started. *Resume* buttons.
- **Warnings**, sent once each: pH and ORP out of their alarm ranges (after a
  delay), daily limit reached, product blocked, dose stopped by the interlock
  and peristaltic pump that does not stop.
- `poolwise.dose`: a manual dose within the interlock and the limits.
- The urgency sensor is on while a correction in automatic mode needs
  circulation, and the guaranteed hours grow (up to the maximum) while it
  does.
- Options sections *Chemistry: common rules*, *pH and acid* and *ORP and
  chlorine*.
- The explanation sensor adds a sentence for each product.

### When updating

- Both products start in **shadow** mode: nothing is dosed. Watch
  `sensor.poolwise_acid_status` and `sensor.poolwise_chlorine_status` for some
  days, read [docs/safety.md](docs/safety.md) and then set
  `select.poolwise_acid_mode` and `select.poolwise_chlorine_mode` to
  automatic.
- The interlock is active from the first moment, also in shadow mode: it
  calls the stop actions of the controller when a peristaltic pump runs with
  the filtration pump stopped.
- Check the flow rate of your peristaltic pumps in the options: it bounds the
  duration of each dose.

## [0.1.0] - 2026-12-13

First version: the core (phase 1 of 6).

### Added

- Config flow in four steps (filtration pump, dosing controller, environment
  and bottles) and options by section, with help in English and Spanish. The
  usual entities and actions of an ESPHome dosing controller are suggested
  when they exist.
- **Valid water temperature**: the probe is only trusted when the pump has
  been running for 10 minutes. The last valid reading is kept across restarts
  and goes stale after 48 hours.
- **Filtration hours, basic mode**: guaranteed hours = temperature / 2,
  rounded to half an hour, between 2 and 12 hours; winter hours below 15 °C;
  fallback hours without a valid temperature; away hours while the house is
  not occupied. The hours are frozen when the filtration day starts and only
  recalculated when the temperature moves 2 °C.
- **Sensors for SolarSplit**: guaranteed hours, maximum hours, deadline,
  hours filtered today (own count, boost included) and urgency.
- **Boost**: button, duration number, cancel button and the `poolwise.boost`
  and `poolwise.cancel_boost` actions. The SolarSplit *Manage* switch is
  turned off for the boost and restored afterwards. It survives a restart.
- **Bottles**: remaining volume and level, average daily consumption, days
  remaining and a *Bottle low* sensor for each product, from the increments
  of the cumulative counters of the controller (a counter that goes back to
  zero does no harm). Warnings when a bottle gets low and when it is empty,
  sent once. *New bottle* button and `poolwise.new_bottle` action.
- Status and explanation sensors: what PoolWise is doing and why, in the
  language of Home Assistant.
- Diagnostics with the configuration and the state of the models.

### When updating

- New installation: add the integration from **Settings → Devices &
  services**. In the bottles step, enter what has already been used of the
  bottles fitted now.
- To let SolarSplit run the pump with these hours, set the daily objective of
  its load to the PoolWise sensors (see the README).
