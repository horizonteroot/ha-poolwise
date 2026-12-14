# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.6.2] - 2026-12-14

A clean hand-back of the pump to its manager at the end of a boost.

### Fixed

- **The end of a boost could make the surplus manager give up the pump for
  the day.** The boost switched the pump off and turned the *Manage* switch
  back on in the same instant, so the manager saw its load stop while already
  in charge again and could take it for a manual switch-off: in a real case,
  after a 30 minute boost the pool got 0 of its 2 guaranteed hours the next
  day. The hand-back is now staged: the pump is switched off, PoolWise waits
  until the pump switch (and the *pump running* entity, if one is configured)
  reports it off, then a 15 second settling margin, and only then restores
  *Manage*. If the pump does not confirm within 30 seconds, *Manage* is
  restored anyway and a warning is logged. Cancelling a boost by hand follows
  the same path.
- A hand-back in progress is saved: after a restart of Home Assistant it is
  resumed, so *Manage* is never left off.
- A new boost started during the hand-back cancels it; *Manage* stays off and
  is restored when that boost ends.

### Added

- Attributes `handback_pending`, `handback_phase` and `handback_since` on
  `binary_sensor.poolwise_boost_active`, and `handback_pending` on
  `sensor.poolwise_filtration_status`. The hand-back is logged at `info`
  level.

## [0.6.1] - 2026-12-13

The cards on old browsers, their language and what they show without flow.

### Fixed

- **The cards did not appear on old browsers**, such as the Android WebView
  of a wall tablet running Fully Kiosk Browser. The bundle carried ES2021
  syntax from Lit (the `??=` operator, Chromium 85 and later), so an older
  browser rejected the whole file and no card was defined. The bundle is now
  plain ES2019, Lit included, and loads from **Chromium 80**.
- The cards no longer depend on recent CSS: without `color-mix()` they use
  fixed colours, without container queries they measure their own width, and
  without `backdrop-filter` the glass is more opaque. `inset` is written out
  and `gap` in flex rows has a margin fallback. On current browsers they look
  exactly as before.
- A card that cannot be drawn shows the error inside the card and in the
  browser console instead of an empty space.
- The names of the cards in the card picker are translated.

### Added

- Option **`language`** in both cards and their visual editors: `auto` (the
  default: the language of the user profile, then the one of the server,
  then English), `es` or `en`.
- **Readings without flow** in the status card. While pH, ORP or the water
  temperature have no validated reading, the card shows what the source
  probe reads, in grey, labelled *no flow*, with the ideal band not coloured
  and the needle dimmed, instead of dashes. With the pump running it says how
  long is left (*valid in 6 min*), and a validated reading older than 24
  hours says its age (*30 h ago*).
- The `poolwise/config` websocket command also returns the source probes
  (`sources.ph`, `sources.orp`, `sources.water_temperature`) and the minutes
  of pump a reading needs (`settings.min_flow_minutes`,
  `settings.temperature_min_run`). Nothing was removed.
- The `Frontend` workflow checks that the bundle is valid ES2019 and loads
  the cards in the current Chrome and in Chromium 80.

### When updating

- Restart Home Assistant and **reload the browser**: the address of the
  bundle changes with its content, so a normal reload is enough on a
  computer or in the mobile app (*Settings → Companion app → Debugging →
  Reset frontend cache* if it is not).
- **Fully Kiosk Browser**: clear its cache once and load the start URL
  again: turn on *Settings → Advanced Web Settings → Clear Cache on Reload*
  and reload, or press *Clear Cache* in its Remote Admin page. Keep *Android
  System WebView* updated on the tablet when you can.
- Nothing to configure: `language` is `auto` unless you set it.

## [0.6.0] - 2026-12-13

Documentation, the boost blueprint and the migration guide (phase 6 of 6).

### Added

- **Documentation**: [design](docs/design.md) (architecture and pool model),
  [SolarSplit](docs/solarsplit.md) (the fields of the load, living with
  TankWise, using PoolWise without SolarSplit),
  [probes](docs/probes.md) (life, calibration and confidence) and the
  [migration guide](docs/migration.md) from automations and helpers.
- **Blueprint** *PoolWise boost from a push button*: start, cancel or toggle
  a boost from any trigger.
- Option **Smart mode lower limit** (*Configure → Filtration*, 50 % by
  default): the share of the basic rule the learned hours never go below.
- README: screenshots of the cards, a dashboard view, every entity, action
  and option.

### Fixed

- The hours of the day are worked out again at once when the filtration
  options change, instead of on the next day.

### When updating

- Nothing to do. The lower limit of the smart mode keeps its previous value
  (half the basic rule).

## [0.5.0] - 2026-12-13

The Lovelace cards (phase 5 of 6).

### Added

- **`poolwise-card`**, the status card: an animated pool (waves that follow
  the pump, colour by temperature, bubbles while dosing), arc gauges of pH and
  ORP with band, setpoint and trend, temperatures, pump and boost button, the
  filtration of the day on a 24 hour line with the SolarSplit plan, bottles,
  probe and model health, the explanation and 24 hour sparklines. Dark glass
  theme by default, or the theme of Home Assistant.
- **`poolwise-chart-card`**, the charts: pH and ORP over their bands with the
  doses and the pump, water against air temperature, product dosed and hours
  filtered a day, over 24 hours, 7 days, 30 days or a year.
- Both have a visual editor and choose the PoolWise entry to show. English
  and Spanish.
- **The integration serves the cards and registers them** as a dashboard
  resource by itself, and removes the resource with the last entry. No
  external requests.
- Websocket commands `poolwise/entries` and `poolwise/config` for the cards.
- Sources in `frontend/` (TypeScript and Lit) with the compiled bundle
  committed; a workflow checks that the bundle matches its sources.

### When updating

- Restart Home Assistant and reload the browser (or the companion app) once:
  the cards then appear in *Add card* as *PoolWise* and *PoolWise charts*.
- With dashboard resources kept in YAML, add `/poolwise/poolwise-card.js` as
  a module yourself.
- To see the SolarSplit plan on the filtration line, set its plan sensor in
  *Configure → Filtration pump*.

## [0.4.0] - 2026-12-13

Smart mode and the pool model (phase 4 of 6).

### Added

- **`select.poolwise_filtration_mode`**: basic, smart (shadow) or smart.
  Smart (shadow) is the default: the basic hours are applied while the model
  learns and shows what it would do.
- **A pool model learned from one sample a day**: thermal (water against
  air, UV and hours of pump), pH drift, chlorine demand (with UV, bathers and
  rain) and the fewest filtration hours that keep the chemistry stable at each
  water temperature. Robust estimators with forgetting, no dependencies.
  Days with a probe that is not trusted are dropped.
- When the smart mode acts: learned guaranteed hours, the natural drift taken
  out of the response of each dose, the mixing time measured on the pool, and
  an urgency when an alarm is expected before the pending hours are filtered.
- **Hard limits the model cannot cross**: hours between the configured
  minimum and maximum and never below half the basic rule; winter, away and
  fallback hours are not learned; every prediction is clamped.
- Sensors `smart_hours`, `model_confidence` (with every learned parameter),
  `water_temperature_forecast`, `tomorrow_hours`, `ph_drift` and
  `chlorine_demand`.
- **Forecast of tomorrow** from the weather entity, if there is one.
- **Optional import of the recorder history** (up to a year of long-term
  statistics) to start the model with data.
- *Reset learning* button and `poolwise.reset_learning`.
- The diagnostics include the whole model.

### When updating

- The filtration mode starts in **smart (shadow)**: the hours do not change.
  Compare `sensor.poolwise_smart_hours` with
  `sensor.poolwise_guaranteed_hours` for some weeks before choosing *Smart*.
- The history is imported once at the first start after updating. Turn
  *Import the history* off in *Configure → Environment* before updating if
  you do not want it.
- Set the air temperature, UV index, rain, bathers and weather entities in
  *Configure → Environment*: the model learns more with them.

## [0.3.0] - 2026-12-13

Probes: life, calibrations and confidence (phase 3 of 6).

### Added

- **A device for each probe** (pH and ORP) with its confidence (`high`,
  `medium`, `low`), estimated deviation, age, life remaining and days until
  the next recalibration, and a *New probe* button.
- **Life and recalibration by probe type** (Atlas Scientific consumer, lab
  and industrial, or other), both configurable. Warnings before a
  recalibration is due and before the life ends.
- **Calibrations are logged by themselves** when the calibration buttons of
  the controller are pressed (low, mid, high, single point and clear), or
  with `poolwise.log_calibration`.
- **Five tests of each probe**: a manual reference reading
  (`number.poolwise_reference_ph`, `number.poolwise_reference_orp`,
  `number.poolwise_reference_free_chlorine` or `poolwise.reference_reading`),
  a sustained difference with a secondary probe, coherence with the doses
  and the trends, signal health (flat, noisy or slow to settle) and a
  **guided check in a standard solution** from the options.
- With a **low confidence** a warning is sent and the product of that probe
  is not dosed on its readings, or only with minimum doses (option). Nothing
  is learned from a probe that is not trusted.
- `poolwise.new_probe`.
- Options section *Probes*. The explanation sensor says when a probe is under
  watch or not trusted.

### When updating

- Set the installation date of each probe in *Configure → Probes* (or press
  *New probe* if they are new): without it the age, the life and the
  recalibration are unknown.
- The ORP probe of the consumer range is recalibrated every 3 months: expect
  that warning first.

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
