<p align="center">
  <img src="images/banner.png" alt="PoolWise" width="100%">
</p>

# PoolWise

[![Validate](https://github.com/horizonteroot/ha-poolwise/actions/workflows/validate.yml/badge.svg)](https://github.com/horizonteroot/ha-poolwise/actions/workflows/validate.yml)
[![Tests](https://github.com/horizonteroot/ha-poolwise/actions/workflows/tests.yml/badge.svg)](https://github.com/horizonteroot/ha-poolwise/actions/workflows/tests.yml)

PoolWise is a Home Assistant integration that keeps the water of a swimming
pool at its best, automatically and safely, with as little product and
electricity as possible. It works out **how many hours to filter** from the
water temperature, keeps **pH and ORP** on their setpoints through a dosing
controller (for example an ESPHome device with peristaltic pumps), follows the
**life and calibration of the probes** and the **level of the product
bottles**, and learns the pool to do all of it better.

## Project status

> **0.2.0: phase 2 of 6.** PoolWise works out the filtration hours of the day
> from the water temperature, publishes them for
> [SolarSplit](https://github.com/horizonteroot/ha-solarsplit), counts the
> hours filtered, follows the product bottles, has a boost and **keeps pH and
> ORP on their setpoints** with a closed loop and a pump interlock. Each
> product starts in shadow mode: read [Safety](docs/safety.md) before
> switching one to automatic.

| Phase | Content | Status |
|-------|---------|--------|
| 1 | Core: config flow, valid water temperature, basic filtration hours, sensors for SolarSplit, filtered hours, boost, bottles | ✅ Done |
| 2 | Closed-loop chemistry (shadow and automatic), pump interlock, warnings, manual dose | ✅ Done |
| 3 | Probes: life, calibrations, reference readings, confidence, guided check | ⏳ Planned |
| 4 | Smart mode: pool model, learning, history import, smart hours, forecast urgency | ⏳ Planned |
| 5 | Status card and chart card, registered automatically | ⏳ Planned |
| 6 | Full documentation, screenshots, boost blueprint, migration guide | ⏳ Planned |

## Design principles

- **PoolWise decides, SolarSplit runs the pump.** In normal operation PoolWise
  never switches the pump: it publishes sensors that the pump's load in
  SolarSplit uses as external entities. It reads neither prices nor surplus.
  The only exception is the boost. Without SolarSplit everything else works
  the same.
- **Safety is not learned.** The hard limits are fixed and the smart mode can
  never go past them.
- **Everything starts in shadow mode**: PoolWise computes, logs and explains
  what it would do, without acting, until you switch it to automatic.
- **Everything is configured from the UI**, with help in English and Spanish.
- **Every decision is explained**: status sensors with a translated reason and
  a text sensor that says what PoolWise is doing and why.

## Installation

1. In HACS, open the menu and choose **Custom repositories**.
2. Add `https://github.com/horizonteroot/ha-poolwise` with category **Integration**.
3. Install **PoolWise** and restart Home Assistant.
4. Go to **Settings → Devices & services → Add integration → PoolWise**.

## Configuration

Everything is configured from the UI; nothing goes into `configuration.yaml`
and no entity ID is fixed in the code. The config flow suggests the usual
entities of an ESPHome dosing controller when they exist.

**Filtration pump**

- Pump switch (required). PoolWise only switches it during a boost.
- Pump running source: what tells that water is really flowing. A flow switch
  or a power sensor (running above a threshold, 100 W by default) is safer
  than the switch itself, which is the default.
- Water temperature (required). A probe in the pipe only measures the pool
  while the pump runs, so PoolWise keeps the last reading taken with flow.
- SolarSplit *Manage* switch and plan sensor of the pump's load (optional).

**Dosing controller** (all optional): pH and ORP probes, cumulative volume
dosed by each peristaltic pump, their running state, the dose and stop actions
and the calibration buttons of the probes.

**Environment** (all optional): a secondary probe (pH, ORP, free chlorine,
temperature), air temperature, UV index or irradiance, rain, people in the
pool, house occupied, a weather entity and the notify action for the warnings.

**Bottles**: capacity of each bottle and what has already been used of the
ones fitted now, to carry on from your current count.

Every parameter below can be changed later in **Options**, by section.

## Filtration hours

The water temperature is only valid when the pump has been running for 10
minutes. The last valid reading is kept across restarts; after 48 hours
without one, the fallback hours apply.

| Option | Default | Meaning |
|--------|---------|---------|
| Pump run before trusting the temperature | 10 min | Flow needed before the probe is the pool |
| Temperature valid for | 48 h | Then the fallback hours apply |
| Temperature divisor | 2 | Guaranteed hours = temperature / divisor, rounded to 0.5 h |
| Minimum / maximum hours | 2 h / 12 h | Limits of the guaranteed hours |
| Winter temperature / hours | 15 °C / 2 h | Hours with cold water |
| Extra hours with solar surplus | 2 h | Maximum hours = guaranteed + this |
| Fallback hours | 6 h | Without a valid temperature |
| Away hours | 2 h | While the house is not occupied |
| Temperature change that recalculates | 2 °C | The hours are frozen when the day starts |
| Day start / deadline | 00:00 / 17:00 | Filtration day and when the guaranteed hours should be done |

The hours are frozen when the filtration day starts and only recalculated if
the valid temperature moves 2 °C, the house becomes occupied or empty, or the
chemistry needs more circulation.

## Chemistry

Each product has its own mode, `select.poolwise_acid_mode` and
`select.poolwise_chlorine_mode`:

- **Off**: PoolWise ignores the product.
- **Shadow** (default): it computes, logs and explains the dose it would give,
  and calls no dose action.
- **Automatic**: it doses.

`switch.poolwise_automatic_management` is the master switch of both.

**Valid readings.** pH and ORP are only used with flow: the pump running for
15 minutes, a reading reported in the last 10 minutes and inside its credible
range (pH 6.0–9.0, ORP 150–950 mV). Otherwise the product waits and its status
says why. `sensor.poolwise_ph` and `sensor.poolwise_orp` hold the last valid
readings.

**The loop.** pH goes first: acid is dosed when the pH is above the setpoint
plus the hysteresis (7.4 + 0.1). Chlorine is dosed when the ORP is below the
setpoint minus the hysteresis (700 − 20 mV), and only with the pH below 7.8,
because the ORP depends on the pH. The two are never dosed at once and there
are 15 minutes between them. After a dose PoolWise waits for the water to mix
(60 minutes), measures again and works out the **real response** of the pool:
pH per mL of acid, mV per mL of chlorine (normalised by pH and temperature,
as chlorine acts less at a high pH). The next dose is sized from that response
and the distance to the setpoint, between the minimum and the maximum dose
(50–300 mL) and within the daily limit (1000 mL per product, counting
everything the controller dosed). Until a response is learned the dose is
fixed (150 mL). The response is also learned in shadow mode, from the doses
of your current automations.

**When a dose does not work.** Two doses in a row without effect, or with the
opposite effect, block the product and send a warning (probe, empty bottle or
peristaltic pump that lost its prime). Press *Resume* when it is fixed.

**The interlock.** A peristaltic pump never runs with the filtration pump
stopped. It works in every mode, cannot be switched off and is described in
[Safety](docs/safety.md), together with the local interlock you should add to
the firmware of the controller.

**Warnings**, sent once each: pH or ORP out of its alarm range for 30 minutes,
daily limit reached, product blocked, a dose stopped by the interlock, and a
peristaltic pump that does not stop.

`poolwise.dose` gives a manual dose within the interlock and the limits.

| Option (section) | Default | Meaning |
|------------------|---------|---------|
| Flow before trusting the probes (common) | 15 min | Pump run needed before a reading is valid |
| Reading valid for (common) | 10 min | Older readings are not used |
| Pause between products (common) | 15 min | Never two at once |
| Highest pH to dose chlorine (common) | 7.8 | Chlorine waits above it |
| Alarm delay (common) | 30 min | Before a pH or ORP warning |
| Volume / duration field (common) | `my_volume` / `my_duration` | Fields of the dose action |
| pH setpoint, hysteresis | 7.4, 0.1 | |
| pH ideal band, alarms, credible range | 7.2–7.6, 6.8–8.0, 6.0–9.0 | |
| ORP setpoint, hysteresis | 700 mV, 20 mV | |
| ORP ideal band, alarms, credible range | 650–750, 550–800, 150–950 mV | |
| Dose without a learned response (per product) | 150 mL | |
| Minimum / maximum dose (per product) | 50 / 300 mL | Hard limits |
| Daily limit (per product) | 1000 mL | Hard limit |
| Mixing time (per product) | 60 min | Wait before measuring the effect |
| Smallest change that counts as effect | 0.02 pH, 3 mV | Less than this is "no effect" |
| Peristaltic pump flow rate (per product) | 50 mL/min | Bounds the duration of each dose |

## Using it with SolarSplit

Set the daily objective of the pump's relay load in SolarSplit to these
entities:

| SolarSplit field | PoolWise entity |
|------------------|-----------------|
| Minimum hours entity | `sensor.poolwise_guaranteed_hours` |
| Maximum hours entity | `sensor.poolwise_maximum_hours` |
| Deadline entity | `sensor.poolwise_filtration_deadline` |
| Hours on sensor | `sensor.poolwise_filtered_hours_today` |
| Urgency entity | `binary_sensor.poolwise_urgency` |
| Day start | The same as the PoolWise day start (00:00) |

SolarSplit then guarantees the minimum from the grid before the deadline, in
the cheapest hours, and uses surplus up to the maximum.

## Boost

`button.poolwise_boost` (or the `poolwise.boost` action) runs the pump now for
`number.poolwise_boost_duration` hours (2 by default). If the SolarSplit
*Manage* switch is configured it is turned off for the boost; when the boost
ends or is cancelled the pump is switched off and *Manage* is restored. The
boost survives a restart of Home Assistant and counts as filtered hours.

## Bottles

The volume used comes from the increments of the cumulative counter of each
peristaltic pump, so a controller that restarts and counts from zero again
does no harm. Each bottle has its remaining volume and level, its average
daily consumption (14 days), the days it will last and a *Bottle low* sensor
(10 % or 7 days, configurable). A warning is sent once when a bottle gets low
and once when it is empty. Press *New bottle* after replacing one.

## Entities

Entity IDs are fixed in English (`sensor.poolwise_…`); visible names are
translated.

| Entity | Description |
|--------|-------------|
| `sensor.poolwise_water_temperature` | Last water temperature taken with flow (attributes: `measured_at`, `stale`) |
| `sensor.poolwise_guaranteed_hours` | Hours to filter today whatever the sun (attributes: `reason`, `temperature`) |
| `sensor.poolwise_maximum_hours` | Hours to filter today with solar surplus |
| `sensor.poolwise_filtration_deadline` | When the guaranteed hours should be done |
| `sensor.poolwise_filtered_hours_today` | Hours filtered in the filtration day, boost included |
| `sensor.poolwise_filtration_status` | Boost, filtering, hours pending, guaranteed hours done or done for today |
| `sensor.poolwise_filtration_reason` | Why the hours are what they are (diagnostic) |
| `sensor.poolwise_explanation` | What PoolWise is doing and why, in the language of Home Assistant |
| `sensor.poolwise_boost_end` | When the boost in progress ends |
| `binary_sensor.poolwise_pump_running` | Whether water is flowing |
| `binary_sensor.poolwise_urgency` | Filtration is urgent (for SolarSplit) |
| `binary_sensor.poolwise_boost_active` | A boost is in progress |
| `button.poolwise_boost`, `button.poolwise_cancel_boost` | Start and cancel a boost |
| `number.poolwise_boost_duration` | Duration of a boost |
| `sensor.poolwise_ph`, `sensor.poolwise_orp` | Last readings taken with flow (attributes: setpoint and ideal band) |
| `sensor.poolwise_<product>_status` | What the loop of the product is doing and why (attributes: mode, proposed dose, last dose check) |
| `sensor.poolwise_<product>_proposed_dose` | Dose PoolWise would give or is giving |
| `sensor.poolwise_<product>_dosed_today` | Volume dosed today |
| `sensor.poolwise_acid_response`, `sensor.poolwise_chlorine_response` | Learned response per 100 mL (diagnostic) |
| `select.poolwise_<product>_mode` | Off, shadow or automatic |
| `switch.poolwise_automatic_management` | Master switch of the chemistry |
| `binary_sensor.poolwise_interlock_alarm` | A peristaltic pump runs without flow and does not stop |
| `binary_sensor.poolwise_ph_alarm`, `binary_sensor.poolwise_orp_alarm` | Out of the alarm range |
| `binary_sensor.poolwise_<product>_blocked` | Blocked after doses without effect |
| `button.poolwise_<product>_resume` | Clear the block |
| `sensor.poolwise_<product>_remaining`, `_remaining_percent` | What is left in the bottle (`acid` or `chlorine`) |
| `sensor.poolwise_<product>_consumed` | Volume dosed since PoolWise was installed |
| `sensor.poolwise_<product>_daily_consumption`, `_days_remaining` | Average use and days left |
| `binary_sensor.poolwise_<product>_bottle_low` | The bottle is low |
| `button.poolwise_<product>_new_bottle` | A new bottle was fitted |

## Actions

| Action | Description |
|--------|-------------|
| `poolwise.boost` | Start a boost (`duration` in hours, optional) |
| `poolwise.cancel_boost` | End the boost in progress |
| `poolwise.new_bottle` | A new bottle was fitted (`product`, optional `consumed` in mL) |
| `poolwise.dose` | Manual dose (`product`, `volume` in mL), within the interlock and the limits |

## Documentation

- [Safety](docs/safety.md): the interlock, the hard limits and the local
  interlock to add in the firmware of the controller.

## Development

```bash
uv venv --python 3.14 .venv
uv pip install --python .venv/bin/python -r requirements_test.txt
.venv/bin/pytest
.venv/bin/ruff check .
```

The models in `custom_components/poolwise/model/` are pure Python and do not
import Home Assistant. Every user-facing text lives in `tools/texts.py`, in
English and Spanish; run `.venv/bin/python -m tools.build_translations` after
changing it.
