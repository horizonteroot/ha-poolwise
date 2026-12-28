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

<p align="center">
  <img src="docs/images/card-status.png" alt="PoolWise status card" width="360">
  &nbsp;
  <img src="docs/images/card-charts.png" alt="PoolWise chart card" width="500">
</p>

## Project status

> **0.6.2: the six phases are done.** Filtration hours, closed-loop chemistry
> with a pump interlock, probe health, a model that learns the pool, two
> Lovelace cards and the documentation. Everything starts in shadow mode: read
> [Safety](docs/safety.md) and the [migration guide](docs/migration.md) before
> switching anything to automatic.

| Phase | Content | Status |
|-------|---------|--------|
| 1 | Core: config flow, valid water temperature, basic filtration hours, sensors for SolarSplit, filtered hours, boost, bottles | ✅ Done |
| 2 | Closed-loop chemistry (shadow and automatic), pump interlock, warnings, manual dose | ✅ Done |
| 3 | Probes: life, calibrations, reference readings, confidence, guided check | ✅ Done |
| 4 | Learned model: pool model, learning, history import, learned hours, forecast urgency | ✅ Done |
| 5 | Status card and chart card, registered automatically | ✅ Done |
| 6 | Full documentation, screenshots, boost blueprint, migration guide | ✅ Done |

## Design principles

- **PoolWise decides, SolarSplit runs the pump.** In normal operation PoolWise
  never switches the pump: it publishes sensors that the pump's load in
  SolarSplit uses as external entities. It reads neither prices nor surplus.
  The only exception is the boost. Without SolarSplit everything else works
  the same: see [Without SolarSplit](docs/solarsplit.md#without-solarsplit).
- **Safety is not learned.** The hard limits are fixed and the automatic mode
  can never go past them.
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

**Dosing controller** (all optional, per product): pH and ORP probes,
cumulative volume dosed by each peristaltic pump, their running state, the
dose and stop actions, the calibration buttons of the probes and a scale under
each bottle. A product with no dosing pump (no counter, no pump state and no
dose action) is simply dosed by hand: see
[Pools without dosing pumps](#pools-without-dosing-pumps).

**Pool** (optional): shape, measures, depths and floor profile, to work out
the volume. See [Pool geometry](#pool-geometry).

**Environment** (all optional): a secondary probe (pH, ORP, free chlorine,
temperature), the weather inputs (see [Environment](#environment)), people in
the pool, house occupied and the notify action for the warnings.

**Bottles**: capacity of each bottle and what has already been used of the
ones fitted now, to carry on from your current count, and the pH-minus
product (type, concentration and density).

Every parameter below can be changed later in **Options**, by section.

## Pool geometry

The **Pool** step of the configuration (and of the options, where it can be
changed at any time) takes the measures of the pool and works out its surface,
mean depth and volume. Everything in it is optional, but without a volume
PoolWise cannot suggest doses.

| Option | Default | Meaning |
| --- | --- | --- |
| Shape | none | Rectangular, oval, round, L-shaped or freeform |
| Length, width | none | Rectangular and oval pools, in metres |
| Diameter | none | Round pools |
| Surface by hand | none | L-shaped and freeform pools, in m² |
| Shallowest and deepest depth | none | Depth of the water at each end |
| Floor profile | Continuous slope | Continuous slope; flat, slope and flat (with the share of the length of each flat part); or uniform |
| Roman steps: radius | none | Roman (omega) steps add a half circle of this radius |
| Steps: surface by hand, mean depth | none | Instead of the radius; the depth defaults to half the shallowest one |
| Other extensions | none | Any other surface in m², at the mean depth |
| Volume by hand | none | If you know it: it wins over the calculation |
| Pump flow | none | Real flow of the filtration pump in m³/h |

**Example.** A rectangular pool of 8 × 4 m with Roman steps of 1.25 m radius
at the shallow end, 1.05 m deep at one end and 1.6 m at the other on a
continuous slope: the basin is 32 m² × 1.325 m = 42.4 m³, the steps add
2.45 m² × 0.525 m = 1.3 m³, so the pool holds **43.7 m³** under 34.5 m² of
water with a mean depth of 1.27 m. With a pump that moves 12 m³/h a turnover
takes 3.6 hours.

| Entity | Description |
| --- | --- |
| `sensor.poolwise_water_surface` | Surface of the water, m² |
| `sensor.poolwise_pool_volume` | Volume in use, m³. Attribute `source`: `calculated`, `manual` or `learned`; the calculated, manual and learned figures and the measures entered are attributes too |
| `sensor.poolwise_mean_depth` | Mean depth, m |
| `sensor.poolwise_turnover_time` | Hours the pump takes to move the whole volume (only with a pump flow) |
| `sensor.poolwise_turnovers_today` | Turnovers the guaranteed hours of today amount to; with the maximum hours and those done so far as attributes |
| `sensor.poolwise_learned_volume` | Volume learned from the response to the acid, with its `confidence` and number of `samples` |

An entry from an older version keeps working as it did: its volume is
unknown until you enter the measures, and a repair issue (**Settings →
System → Repairs**) takes you to the form.

**Learned volume.** With the total alkalinity measured (see below), every acid
dose whose effect could be measured gives an estimate of the volume: the one
that explains the pH change. PoolWise keeps the median of the last estimates
and a confidence (low, medium, high) from how many there are and how much
they scatter. It is information: it never replaces your volume by itself. If
it reaches a high confidence and differs from the configured volume by more
than 25 %, a repair issue shows both figures and lets you accept the learned
one or ignore it. *Reset learning* forgets it too.

## Suggested acid dose

`sensor.poolwise_acid_suggested_dose` says how much pH-minus product takes the
pool from its current valid pH to the setpoint. It is worked out from the
carbonate equilibrium of the water (total alkalinity, water temperature and
cyanuric acid), not from a rule of thumb; the formulas, their references and
the checks against known figures are in
[Volume, acid demand and irradiance](docs/chemistry.md).

### Which pH is used

One pH is chosen for everything that is worked out by hand: this sensor, the
suggestions of `sensor.poolwise_manual_suggestion`, the warning of a pH too
high for the chlorine and the texts. In this order:

1. **A water test of the last 3 hours** (*Priority of a water test*), as long
   as nothing that changes the pH was added after it.
2. **The probe**, corrected for the pump and settled: with flow
   (`probe_corrected`) or at rest with the pump stopped (`probe_resting`);
   during a start or a stop, the last reading it held (`estimated`). Not a
   probe of low confidence: decalibrated, overdue for calibration, out of
   the water, or with an offset that cannot be applied. A new probe still
   being validated is read all the same.
3. **An older test**, up to 24 hours, only when the probe has no valid
   reading or its confidence is low.

Acid, pH increaser or alkalinity increaser added after a test, by a pump or
by hand, ends its use at once: the water is no longer the one that was tested. The free chlorine
follows the same order, with chlorine as the product and the guess from the
ORP in the place of the probe.

A suggestion says which one it used and how old it is: "Low pH: 6.85 (probe,
corrected, 5 min ago)", "7.1 (test kit, 2 h ago)". The attribute
`ph_working_source` of this sensor is `probe_corrected`, `probe_resting`,
`estimated` or `kit`. The doses PoolWise gives by itself are another matter:
they only come from a reading of the probe settled with flow, and a water
test never starts one.

It only informs: this sensor never doses anything. Its attributes say what it
was worked out from (`ph_from`, `ph_target`, `volume_m3`, `volume_source`,
`total_alkalinity` and whether it was assumed, `cyanuric_acid`,
`water_temperature`, the product), how much to add now (`add_now`, half of
it) and a safety note. Without a volume or a valid pH it is unknown and the
attribute `reason` says which one is missing.

The product is described in the *Products and bottles* section of the
options, and nothing about it is fixed in the code: choosing a type fills
its fields with typical values, and every one of them can be changed to what
the label or the data sheet of your product says.

| Option (Products and bottles) | Default | Meaning |
| --- | --- | --- |
| pH-minus product | Hydrochloric acid | Commercial pH reducer, hydrochloric (muriatic) acid, sulfuric acid, or dry sodium bisulfate (in grams) |
| Acid concentration | 33 % / 38 % / 93 % | % by weight (hydrochloric, sulfuric, bisulfate). Not used for a commercial pH reducer |
| Density of the pH-minus product | 1.16 / 1.29 / 1.10 g/mL | Hydrochloric at 33 %, sulfuric at 38 %, commercial pH reducer |
| Dosing rule: litres of product, pH it lowers, volume of water | 3.25 L, 0.2 pH, 100 m³ | Only for a commercial pH reducer: the rule of its label, «X L lower the pH by Y in Z m³» |

**Commercial pH reducers.** A liquid sold as «pH minus» or «pH reducer» is
usually a diluted acid whose concentration the label does not give; it gives
a dosing rule instead. Enter that rule and the density of the data sheet, and
PoolWise works out the acid a millilitre holds (see
[chemistry](docs/chemistry.md#commercial-ph-reducers)): with the typical rule
above, 1.91 meq/mL, between five and six times weaker than hydrochloric acid
at 33 %. Once the pool has shown how much product it really needs, that
[learned ratio](#dose-ratio) wins over the rule.

**Changing the type of product** loads the typical values of the new type
and shows the form again before saving. Values you had edited by hand are
not replaced without asking: a confirmation step offers to keep them.

**Total alkalinity and cyanuric acid** come from your water tests: enter them
with `number.poolwise_reference_total_alkalinity` and
`number.poolwise_reference_cyanuric_acid`, or with the action
`poolwise.reference_reading` (`total_alkalinity`, `cyanuric_acid`, in ppm).
The last values are kept with their date. Until you enter them, a TA of
100 ppm and no cyanuric acid are assumed, and the sensor says so
(`total_alkalinity_assumed`).

**Example.** The 43 m³ pool above at pH 8.47 and 13 °C, with hydrochloric acid
at 33 % and a setpoint of 7.4: **0.80 L** with a TA of 100 ppm (0.64 L at 80,
0.96 L at 120, and 0.98 L at 100 with 50 ppm of cyanuric acid). Add half
(0.4 L), let it mix with the pump running and measure again. With the
commercial pH reducer of the typical rule the same correction takes
**4.4 L**; near the setpoint that product needs about 0.7 L per 0.1 pH in
this pool, as its label says.

## Suggested chlorine dose

`sensor.poolwise_chlorine_suggested_dose` says how much chlorine product
takes the free chlorine of the pool to its target, in mL (grams for a dry
product). It needs the volume of the pool and a free chlorine figure. The
figure is, in this order:

1. A reference reading entered with `poolwise.log_water_test`,
   `number.poolwise_reference_free_chlorine` or `poolwise.reference_reading`
   in the last 3 hours (*Priority of a water test*) with no chlorine added
   since, or a free chlorine probe when one is configured. An older reading,
   up to the configured age (24 h), is only used when the ORP tells nothing.
2. An estimate from the ORP and the pH. An ORP probe answers to the
   hypochlorous acid, the share of the free chlorine that the pH leaves
   active, so the same ORP stands for more chlorine at a high pH. How much
   chlorine an ORP stands for depends on the pool (its stabiliser, its
   temperature, its probe), so **your last test places the curve**: a test
   that is not doubtful, logged while a trusted ORP probe reads, says where
   the ORP of this pool lies, from the first one. For 72 hours (*Hours the
   last test alone places the ORP*) that test alone is the curve; after
   that, the median of the last five days with a test. The estimate comes
   with its lowest and highest value (`free_chlorine_low`,
   `free_chlorine_high`): the doubt of the kit (*Doubt of the kit: chlorine*,
   ±0.5 ppm) and, once several tests are used, how far apart they are. The
   source then reads *estimated from the ORP, adjusted with the test of
   28/12: between 2 and 3 ppm* (`orp_anchored`, with
   `free_chlorine_anchored_at`). Only with no test at all the default table
   is used (`orp_default`), a cautious one: about 1 ppm at 650 mV and
   pH 7.5, 0.4 ppm at 600 mV. The attribute `free_chlorine_source` says
   which one it was (`reference`, `probe`, `orp_anchored`, `orp_learned`,
   `orp_default`).

   With a curve placed by a test, a suggestion **by hand** goes by the
   range: with even the lowest value at the minimum free chlorine nothing
   is asked for, however low the ORP reads; with even the highest value
   short of it, the amount is worked out from that highest value, not to
   overshoot; with the minimum in between, you are asked to measure and no
   amount is given. A pool seen with 2.5 ppm at 607 mV is not asked for
   480 mL three hours later because a table reads 607 mV as 0.3 ppm.
3. Nothing at all (`orp_very_low`) with the ORP under *No chlorine below*
   (450 mV).

The target is the *Free chlorine target* (2 ppm), or the minimum the
stabiliser asks for when that is higher. Without the volume of the pool, or
with neither a test nor an ORP reading, the sensor is unknown and the
attribute `reason` says what is missing (`no_volume`, `no_free_chlorine`).

It only informs, like the acid one: the *Dose suggested* button of the
chlorine still goes by the response the loop has learned. Its attributes
give what it was worked out from (`free_chlorine`, whether it is an estimate,
when and where it was measured, `free_chlorine_target`, `rise_ppm`,
`active_chlorine_g`, `volume_m3`, the product and its concentration), the
same amount as granules and the tablets that keep it up (`granular_g`,
`tablets`), the pH and whether it has to come down first (`ph`, `ph_first`),
whether PoolWise is going to dose it by itself (`dosed_by_poolwise`,
`unavailable_reason`), the `steps` of the suggestion by hand when there is
one, `add_now` (half of it) and `warnings` (`ph_high` when the pH is above
the limit for chlorine, `aged_product` for an old bottle).

| Option (section) | Default | Meaning |
| --- | --- | --- |
| Chlorine product (Products and bottles) | Liquid sodium hypochlorite | Or a dry one dosed by hand in grams: calcium hypochlorite, trichlor, dichlor |
| Available chlorine (Products and bottles) | 13 % / 65 % / 90 % / 56 % | % of available chlorine, from the label |
| Density of the chlorine product (Products and bottles) | 1.20 g/mL | For sodium hypochlorite at 13 % |
| Free chlorine target (Dose ratio and learning) | 2 ppm | What the suggested dose aims for; the minimum for the stabiliser when that is higher |
| No chlorine below (Chlorine added by hand) | 450 mV | ORP under which the water is taken to have no free chlorine |
| Hours the last test alone places the ORP (Chemistry: common rules) | 72 h | After them the median of the last five days with a test is used, and the range widens with how far apart they are |
| Longest age of a free chlorine reading (Dose ratio and learning) | 24 h | An older reference reading is not used |

**Example.** 43.7 m³ from 0 to 2 ppm with sodium hypochlorite at 13 %
(1.20 g/mL): 87.4 g of chlorine, **560 mL** of product.

**Ageing.** Sodium hypochlorite loses strength in the bottle. If you give the
date of manufacture with a new bottle (`poolwise.new_bottle`, field
`manufactured`), the dose is corrected with an approximate decay
([chemistry](docs/chemistry.md#chlorine-dose)) and the sensor shows the
strength it assumes now (`concentration_now`).

## Environment

Weather inputs are optional. Each variable (air temperature, irradiance, UV
index) is resolved by itself at every moment, from the best source that has
a value, in this order:

1. **The sensor of your own station**, while it is valid and has reported in
   the last 30 minutes (configurable). This is the preferred source.
2. **A weather entity** (OpenWeatherMap or any other): its attributes
   `temperature`, `uv_index` and `cloud_coverage` (and its condition for the
   rain) are the backup of what no sensor measures, and its forecast
   (`weather.get_forecasts`: temperature, UV index and cloud cover) tells
   what the rest of the day and tomorrow will be like.
3. For the irradiance only, **an estimate** from the elevation of the sun
   (`sun.sun`, so from the location of Home Assistant; PoolWise stores no
   coordinates) and the cloud cover: Haurwitz clear sky with the cloud
   correction of Kasten and Czeplak.

| Option (Environment) | Default | Meaning |
| --- | --- | --- |
| Air temperature sensor | none | °C or °F |
| Solar irradiance sensor | none | W/m²; a sensor in lux is converted approximately (126 lux per W/m²) and logged |
| UV index sensor | none | UV index, 0 to 11+ |
| Cloud cover sensor | none | % |
| Rain sensor | none | A binary sensor or a rain rate |
| Weather entity | none | Backup for every variable and source of the forecast for the rest of the day and for tomorrow |
| Longest age of a weather reading | 30 min | An older sensor reading is left aside |

| Entity | Description |
| --- | --- |
| `sensor.poolwise_air_temperature`, `sensor.poolwise_irradiance`, `sensor.poolwise_uv_index` | The value in use, with `source` (`sensor`, `weather` or `estimated`) and `source_entity` |
| `sensor.poolwise_irradiation_today` | Solar energy of the day so far, kWh/m², integrated from the irradiance |
| `sensor.poolwise_uv_max_today`, `sensor.poolwise_air_temperature_max_today` | Highest UV index and highest air temperature seen today |
| `sensor.poolwise_forecast_24h` | Highest temperature of the next 24 hours; attributes: estimated irradiation (kWh/m²), highest UV index, probability of rain |
| `sensor.poolwise_forecast_tomorrow` | Highest temperature expected tomorrow; attributes: highest UV index and estimated irradiation (kWh/m²) |
| `sensor.poolwise_weather_source` | The best source in use (`sensor`, `weather`, `estimated` or `none`); the source and the entity of each variable, and the kind of forecast, in its attributes (diagnostic) |
| `sensor.poolwise_evaporation` | Estimated evaporation of the pool, L/day (diagnostic) |
| `select.poolwise_environment_mode` | Weather forecast in the model: off, shadow (default) or active |

The forecast is read with `weather.get_forecasts` (hourly, or daily when the
entity has no hourly one) every 45 minutes, in the background.

**A solar radiation sensor in the UV field.** Earlier versions had a single
"UV index or irradiance" input. When updating, a sensor there whose unit is
W/m² (or lux) is moved to the irradiance input by itself, the UV index is left
empty (it then comes from the weather entity, if there is one) and the change
is logged.

**What it is used for.** The sun and the heat of the day set the weather
factor of the [automatic filtration hours](#automatic-hours): what was
measured so far today plus what the forecast expects of the rest of the day
(without a forecast, the day is taken to be at least like the one before).
The values in use also feed the learned model (thermal, pH drift, chlorine
demand). On top of that the forecast gives a second estimate
of tomorrow's water temperature, from an energy balance of the surface (sun
in, exchange with the air). Like everything PoolWise learns it starts in
**shadow**: it is shown next to the learned one
(`sensor.poolwise_water_temperature_forecast`, attributes `learned_model` and
`energy_balance`, with the mean error of each) and scored every day. Set the
mode to *active* and it is used once it has proved to be the better of the
two. Without any environment input none of these entities are created and
everything works as before.

## Filtration hours

`select.poolwise_filtration_mode` chooses how the guaranteed hours of each
day are worked out:

| Mode | Hours of the day |
| --- | --- |
| **Automatic** (default) | From the water and the weather: base × weather factor + quality adjustment. See [Automatic hours](#automatic-hours) |
| **Automatic (shadow)** | The automatic hours are worked out and explained, but the basic rule is applied |
| **Basic (T/2)** | The water temperature rule alone |
| **Manual** | The hours you force, for as long as you say. See [Manual mode](#manual-mode) |

When updating from 0.8.0 or earlier the mode you had is kept under its new
name: *Smart* becomes *Automatic*, *Smart (shadow)* becomes *Automatic
(shadow)* and *Basic* stays.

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
| Learned hours lower limit | 50 % | The learned base never goes below this share of the basic rule |
| Day start / deadline | 00:00 / 17:00 | Filtration day and when the guaranteed hours should be done |
| Maximum extra hours for a chemical correction | 2 h | Most hours a pending correction can add to the day; 0 adds none |
| Chemical correction hours from the grid | On | On: the extra hours are guaranteed hours. Off: they are only added to the maximum hours, for the surplus |

The hours are frozen when the filtration day starts and only recalculated if
the valid temperature moves 2 °C, the house becomes occupied or empty, or the
chemistry needs more circulation.

### Automatic hours

In the Automatic mode PoolWise works out by itself the hours the pool needs:

```text
guaranteed hours = base × weather factor + quality adjustment
```

kept between the minimum and maximum hours, and never under one full
turnover of the water a day (with a pump flow set) nor under the winter
hours.

- **Base**: the water temperature rule (T/2), or the hours the model learned
  for that temperature once it has learned them.
- **Weather factor**, from what was measured today and the forecast for the
  rest of the day:
  - *the sun*: the solar irradiation of the day in kWh/m² when there is an
    irradiance sensor; without one, the highest UV index of the day (a day
    whose UV was only high for a moment counts as less). No adjustment up to
    a UV index of 3 or 4 kWh/m², and up to 30 % more from a UV index of 8 or
    7 kWh/m², in a straight line in between;
  - *the heat*: 2 % more for each degree of the highest air temperature of
    the day over 28 °C, up to 10 % (a warm night counts as a hotter day).

  The factor never goes below 1: a dull day takes no hours away, and in
  winter the hours never go below the winter hours. The model adjusts the
  factor with what it learns: a sunny or hot day that was not stable with
  the hours it got asks for more on days like it (5 % at a time, up to 20 %),
  and three stable days in a row allow a little less (2.5 %, down to −10 %).
- **Quality adjustment**: one hour more with the ORP under its band, half an
  hour with the ORP falling (30 mV in two hours), with the pH out of its
  band, with bathers (one hour from two hours of bathing) and with the
  cyanuric acid over its limit, and the *Extra hours after heavy rain* after
  a heavy rain; 2 hours at most together. After 3 days in a row with the pH
  and the ORP stable and in range it takes half an hour away, and another
  half for each further 3 days, up to 1 hour. The extra hours of a chemical
  correction are counted over these: a correction that already fits in the
  hours of the day adds nothing more.

**When it is worked out.** When the filtration day starts, with the
forecast. During the day the hours can rise if the weather or the water get
worse, with the same rule as the chemistry: only what still fits before the
deadline is guaranteed, and the rest goes to the maximum hours (attribute
`pending_hours`). What was guaranteed with time ahead is never taken back in
the afternoon: only the part that was waiting in the maximum goes down.

**Without weather data** (nothing set in *Environment*, or every source
unavailable) the hours are the base plus the quality adjustment, and the log
says so once.

| Option (Automatic hours) | Default | Meaning |
| --- | --- | --- |
| UV index with no adjustment / of the full increase | 3 / 8 | The sun adds nothing up to the first and everything from the second |
| Irradiation with no adjustment / of the full increase | 4 / 7 kWh/m² | The same with an irradiance sensor |
| Most the sun adds | 30 % | 0: the sun is not counted |
| Air temperature from which heat adds | 28 °C | Highest air temperature of the day |
| Increase per degree of heat / most the heat adds | 2 % / 10 % | 0: the air is not counted |
| Most hours added for quality | 2 h | 0: the quality adds nothing |
| Most hours taken away when stable | 1 h | 0: never less |
| Stable days for fewer hours | 3 | Days in a row stable and in range |

`sensor.poolwise_guaranteed_hours` explains its hours in its attributes:

| Attribute | Meaning |
| --- | --- |
| `mode`, `summary` | The filtration mode and one line that tells why (*11 h: water at 26 °C, UV 9 and 34 °C max*) |
| `base_hours`, `base_reason` | The base and where it comes from (`temperature`, `winter`, `smart` for the learned hours...) |
| `weather_factor`, `weather_basis`, `weather_level` | The factor, what the sun was measured by (`irradiation` or `uv`) and the kind of day |
| `radiation_increase`, `air_increase`, `learned_adjustment` | What the sun, the heat and the model put in the factor, in % |
| `irradiation_expected`, `uv_max_expected`, `uv_mean`, `air_max_expected`, `air_mean`, `weather_available` | What the factor was worked out from |
| `quality_adjustment`, `quality_reasons`, `stable_days` | Hours added or taken away for the water, and why |
| `automatic_hours`, `limit`, `pending_hours` | The result, the limit that shaped it (`minimum`, `maximum`, `turnover`, `winter`) and the hours that no longer fit today |
| `forced_hours`, `forced_until`, `forced_duration`, `previous_mode`, `quality_extras_in_manual` | The manual mode |

### Manual mode

Normally the hours are automatic; when you want other hours for a while,
force them:

| Entity | Default | Meaning |
| --- | --- | --- |
| `select.poolwise_filtration_mode` = Manual | | The forced hours apply |
| `number.poolwise_forced_hours` | 6 h | Hours a day, 0 to 24 in steps of half an hour |
| `select.poolwise_forced_duration` | Until I change it | Until changed, today only, or for a number of days |
| `number.poolwise_forced_days` | 3 | The number of days, today included |
| `switch.poolwise_manual_quality_extras` | On | The urgent chemistry may add hours over the forced ones |

The forced hours replace the guaranteed hours, and the maximum hours are
them plus the *Extra hours with solar surplus*. When the duration ends
PoolWise goes back by itself to the mode in use before and notifies you.
With *Allow quality extras in manual* on, an urgent chemical correction can
still add hours on top; with it off nothing does. The frost protection and
the safety stops do not depend on the hours and always work.

```yaml
action: poolwise.set_filtration_hours
data:
  hours: 4
  duration: days   # until_changed, today or days
  days: 3
```

`poolwise.resume_auto` leaves the manual mode at once. The status card shows
the manual mode and until when.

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

**A cap of free chlorine.** The loop only knows the ORP, and an ORP that
never reaches its setpoint would have it dose for ever: a pool was seen at
607 mV with 2.5 ppm of free chlorine, where its setpoint of 700 mV stood
for more than 5 ppm. So before each automatic dose of chlorine PoolWise
works out the free chlorine the water **may** have, on the high side, adds
what the dose would raise it, and never goes past the *Highest free
chlorine to dose to* (3 ppm):

- With good tests on fewer than three different days: the last test plus
  all the chlorine added since (by the pump, by hand, granules, tablets),
  with nothing taken off for what the pool used up.
- With three days or more: the highest value of the estimate from the ORP
  (see *Suggested chlorine dose*) and, for 24 hours after a test, that
  same sum as well.
- A dose that does not fit is cut to what does; what is left under the
  minimum dose is not given, and the status is `chlorine_cap` (*At the
  chlorine cap*) with the figures in the explanation.
- With **no good test of the last 14 days** (*Days a free chlorine test
  allows dosing for*) no chlorine is dosed: the status is `awaiting_check`
  and, in automatic mode, one task asks you to measure. A doubtful test
  and a free chlorine probe never open the way, but they do close it when
  they read at the cap or above; the probe counts as a measure once it has
  agreed with a good test within those days.
- Without the volume of the pool a dose cannot be turned into ppm, so
  nothing is dosed either, and the explanation says so.
- The same in shadow mode: it would dose only what fits. Held by the cap,
  a low ORP is no urgency and asks for no extra hours of pump.
- When the ORP setpoint stands for more chlorine than the cap by the tests
  of the pool, the explanation and `orp_setpoint_above_cap` say so; the
  setpoint is not changed. When the stabiliser comes to ask for more than
  the cap, the cap is kept and the explanation says it.
- `poolwise.dose` and the shock are your own decision and are not capped.

The attributes of `sensor.poolwise_chlorine_status` give the figures
(`free_chlorine_cap`, `free_chlorine_possible`, `free_chlorine_room`,
`chlorine_gate`, `last_chlorine_test`, `chlorine_added_since_test`,
`orp_setpoint_free_chlorine`).

| Option (Chemistry: common rules) | Default | |
|---|---|---|
| Highest free chlorine to dose to | 3 ppm | 1 to 5; not below the free chlorine target nor below the minimum the stabiliser asks for |
| Days a free chlorine test allows dosing for | 14 | Without a good test in them no chlorine is dosed by itself |

**A reading that jumps when the pump starts.** Some probes jump when the
water starts to move and take long to come back: one seen on a real pool
read 7.17 with the pump stopped (as the test kit did), 8.02 five seconds
after the start, and needed about an hour to settle at 7.40. After the 15
minutes of flow the reading was 7.6 and still coming down, and a pH that
was never in the water asked for acid and for more hours of pump. So,
besides the minutes of flow, a reading only counts once it has stopped
drifting: over the last 10 minutes, the median of the second half must be
within 0.02 pH (5 mV) of the median of the first. A reading that never
moved passes as soon as the minutes of flow are over, so nothing changes
for a probe that does not jump; noise is not drift. Until then the status
is *Reading settling*, the reading takes no part in a
dose, in the urgency or in the extra hours of circulation, and the
attributes of `sensor.poolwise_ph` and `sensor.poolwise_orp` say so:
`waiting_reason` (`pump_off`, `waiting_flow`, `reading_settling`,
`no_reading`, `stale_reading` or `out_of_range`) and `settling` (the drift
measured and the one allowed). It is decided once for each run of the pump;
a reading that still drifts after 90 minutes is used as it is.

<img src="docs/images/card-reading-settling.png" alt="The pH is still settling after the pump start; the ORP already counts" width="340">

**A probe that reads more with the pump running.** Some probes in the pipe
read differently with water flowing past them than at rest, with the same
water. On a real pool the pH probe read 7.33 with the pump running, dropped
to 5.80 ten seconds after it stopped, and an hour later sat at 6.77; the
test kit said 7.0 to 7.1 that day, much closer to the reading at rest.
What the probe reads more with flow, the **flow offset**, is taken off
every reading with flow. Until the water is tested, the reading at rest,
once it has settled, is taken as the true one and the offset is the jump
between the two. `sensor.poolwise_ph` and `sensor.poolwise_orp` are that
corrected value, and it is the one everything uses: the doses of acid and
chlorine, the pH that stops the chlorine, the alarms, the urgency, the extra
hours, the suggestions by hand, the free chlorine estimated from the ORP,
the comparison with the test kit and the health of the probe.

- **Checked against the kit (pH).** The reading at rest is not always the
  water either: the same pool later read 7.37 with flow and 6.96 at rest
  with 7.1 in the kit, so the jump was 0.41 but the probe only read 0.27
  more than the water, and the reading at rest was 0.14 low. Every pH test
  that is not doubtful, logged with the pump running (or up to 30 minutes
  after it stopped, against the reading the run ended at), with nothing
  added in between and after the last calibration, gives a sample: the
  settled reading with flow less the kit. With samples of **two different
  days within 0.15** of each other, a probe in automatic mode takes their
  median as its offset (`offset_source: kit`), ahead of the jump, and the
  reading at rest is corrected by the difference between the jump and that
  offset (`rest_correction`), so the value does not step when the pump
  stops. Without a valid jump the reading at rest is left as it is, and is
  then not a reading to raise the pH from. A **manual** offset is never
  changed: the attribute `offset_kit` and the card show what the tests
  would give. A test never doses anything: the acid keeps every condition
  it has.

- **Phases.** The reading goes through `running_settling`,
  `running_settled`, `resting_settling` and `resting_settled`. With flow it
  is settled by the test above; at rest by the same test of drift after at
  least 60 minutes, or as it is after 240. Settled with flow the corrected
  value is the reading less the offset; settled at rest it is the reading
  itself; in between the last corrected value is **held** and marked as an
  estimate. PoolWise only doses from a reading that is `running_settled`;
  a suggestion by hand may use the reading at rest, and says so.
- **The water left in the pipe.** At rest the probe only stands for the
  pool for a while: the water standing in the pipe wanders by itself (an
  ORP of 631 mV an hour after a stop, 644 after four and 589 the next
  morning, with 648 as soon as the water moved again). The reading at rest
  is followed up to the longest wait and kept from then on, with the time
  it was taken.
- **Learning.** A stop gives a sample: the reading at the end of the run
  less the reading at rest when it first settles. A start after a short
  pause (no longer than the longest wait) gives another: the reading with
  flow once settled, taken again at the end of the run, less the reading at
  rest before the start. A sample is dropped when anything was dosed or
  added by hand in between, when the run or the pause was too short or when
  either reading never stopped drifting. The offset is the median of the
  last 7 samples, with their spread (the median distance to that median);
  with fewer than 3 it is the one worked out from the history, or the
  manual value. When the correction is first used, the offset is seeded
  from the history of the recorder (14 days) by the same rules.
- **Only this probe, in the water.** Nothing read before the probe was
  fitted, or before its last calibration, makes a sample, and a calibration
  drops the samples of before it: the probe was out of the water and reads
  anew. A sample with a reading outside the valid range of the probe (for
  the pH, outside 6.0 to 8.5) is not one of the pool and is dropped. If a
  sample kept breaks these rules at a start, the offset is learned again
  from the history; the diagnostic sensor says so in its `log`.
- **Limits.** A learned offset above the largest allowed (1.0 pH, 100 mV),
  or samples that disagree by more than the spread allowed (0.15 pH,
  20 mV), is not applied: the reading is left as it is, you are told, and
  the probe counts as of low confidence, which with the usual policy stops
  the doses of its product.
- **The test kit.** A pH test is compared with the corrected value. Two
  tests in a row that disagree with it by more than the tolerance ask you
  to review the offset; a test never changes it.

Each probe can be *automatic* (learned, the default), *manual* (a fixed
value) or *off* (the reading as it is, as before 0.8.16), in the options
(*Probes*) or with `poolwise.set_flow_offset`, which can also learn the
offset again from the history. The reading sensors carry `raw`,
`flow_offset`, `offset_mode`, `offset_samples`, `offset_spread`,
`offset_learned_at`, `phase` and `estimated`, and each probe has a
diagnostic sensor *Offset with the pump* with the whole model. On the card
the large figure is the corrected value, with the reading of the probe and
the correction under it, or *estimated* and why.

<img src="docs/images/card-flow-offset.png" alt="Corrected pH and ORP, with the reading of the probe and the correction under each" width="340"> <img src="docs/images/card-flow-offset-estimated.png" alt="The pump just started: the value of before is held and marked as estimated" width="340">

**The loop.** pH goes first: acid is dosed when the pH is above the setpoint
plus the hysteresis (7.4 + 0.1). Chlorine is dosed when the ORP is below the
setpoint minus the hysteresis (700 − 20 mV), and only with the pH below 7.8,
because the ORP depends on the pH. The two are never dosed at once and there
are 15 minutes between them. After a dose PoolWise waits for the water to mix
(45 minutes of flow), measures again and works out the **real response** of the pool:
pH per mL of acid, mV per mL of chlorine (normalised by pH and temperature,
as chlorine acts less at a high pH). The chlorine dose is sized from that response
and the distance to the setpoint; the acid dose, when the volume of the pool
is known, from the carbonate model and the [dose ratio](#dose-ratio), of
which each correction gives a share (60 % by default) and leaves the rest
for the next one. Every dose stays between the minimum and the maximum dose
(50–300 mL) and within the daily limit (1000 mL per product, counting
everything the controller dosed). Until a chlorine response is learned (and
for the acid without a pool volume) the dose is fixed (150 mL). The response
is also learned in shadow mode, from the doses of your current automations.

**When a dose does not work.** Two doses in a row without the smallest
effect expected, whoever gave them (the loop, a manual dose or another
automation), block the automatic dosing of that product and send a warning
with the volume counted: *550 mL of acid were counted in 2 doses with no
effect: check the suction tube and the priming of the bottle*. A peristaltic
pump that turns without taking liquid looks exactly like this. Doses with
the opposite effect block too. Press *Resume* when it is fixed.

With a scale under the bottle PoolWise does not wait for the second dose:
if the weight did not change, nothing left the bottle and the product is
blocked at once; if it did change, the warning does not blame the suction
(a leak before the injector, the product itself or the probe).

The volume of those doses was counted by the pump but may never have left
the bottle, so it is kept as **unconfirmed** in the attributes of
`sensor.poolwise_<product>_remaining` (`unconfirmed_ml`,
`unconfirmed_doses`). `poolwise.adjust_bottle` with `unconfirmed: refund`
gives it back to the bottle, and with `unconfirmed: keep` leaves it counted;
a new bottle clears it.

Those doses are also taken out of the consumption statistics and of the
model by themselves, and `sensor.poolwise_<product>_status` gets the
attribute `possibly_unprimed` until *Resume* is pressed. They still count
against the daily limit. For doses PoolWise did not catch (the first ones of
a pump that lost its prime, or a pump in shadow mode dosed by hand),
`poolwise.discard_doses` does the same for a period:

```yaml
action: poolwise.discard_doses
data:
  product: chlorine
  start: "2026-12-10 00:00:00"   # optional: without it, every dose in the log
  end: "2026-12-17 23:59:59"     # optional: until now
response_variable: result
```

The doses stay in the log, marked, and stop counting: dosed today, average
consumption and days left are worked out again, the dose responses learned
in the period are dropped and the pH or chlorine part of the model is
learned again from the history without them. The bottle is not touched:
`poolwise.adjust_bottle` corrects what it holds. The doses poured by hand
and logged with `poolwise.log_manual_dose` did reach the water and are
kept (the answer says how many, `manual_doses_kept`); `include_manual:
true` discards them as well.

**While a dose mixes.** After a dose the product waits for it to mix before
it measures again, and says which dose and for how long: *Acid: waiting for
the 12:19 dose to mix · ~50 min left*. Mixing only counts with flow, so with
the pump stopped the text is *the mixing goes on when the pump starts*. The
same is in the attributes `mixing_dose`, `mixing_minutes_left` and
`mixing_paused` of `sensor.poolwise_<product>_status`.

**A correction that does not fit in the day.** With few filtration hours
(winter) and a reading far from its setpoint, the doses that fit in the day
may not be enough. For each product in automatic mode that is out of its
band PoolWise works out the pump hours the correction needs (a dose and its
mixing time per cycle, the natural drift on top, up to the daily limit) and
compares them with the guaranteed hours left. When they do not fit,
`binary_sensor.poolwise_urgency` turns on (reason `acid_capacity` or
`chlorine_capacity`) and the hours missing are added to the day, up to
*Maximum extra hours for a chemical correction*. Only the part of them that
still fits before the deadline is added to the guaranteed hours; the rest,
and all of them after the deadline, only raise the maximum hours, so that
the guaranteed hours can always be done
([details and an example](docs/solarsplit.md#the-urgency-never-asks-for-hours-that-cannot-be-done)).
Its attributes
`extra_hours_needed`, `extra_hours`, `extra_hours_guaranteed`,
`extra_hours_to_maximum`, `extra_hours_maximum`, `extra_hours_from_grid` and
`corrections` give the figures. A product in
shadow mode, blocked or with an empty bottle asks for nothing.

Each entry of `corrections` counts every dose of the day, whoever gave it
(the loop, the controller on its own, or by hand and logged with
`poolwise.log_manual_dose`):

| Attribute | Meaning |
| --- | --- |
| `needed_ml` | Product still to dose to reach the setpoint: what the reading asks for, less the doses that are not measured yet |
| `reading_ml` | What the last reading alone asks for |
| `mixing_ml` | Dosed and not measured yet: under way or still mixing |
| `waiting_for_reading` | A dose is waiting for the reading after its mix |
| `today_ml`, `doses_today` | Volume and number of doses given today |
| `allowed_today_ml`, `doses_left_today` | What the daily limit still allows today of `needed_ml`, and the doses it takes |
| `capacity_ml`, `hours_needed`, `hours_left`, `extra_hours` | What fits in the pump hours left, the hours those doses take and the extra ones needed |
| `drift_ml_per_day`, `daily_ml`, `days` | Product the natural drift takes a day, what a day doses and the days to the setpoint |
| `slow`, `manual_dose_ml` | Whether the loop alone would take more than three days, and the manual dose suggested: 0 while a dose is waiting for its reading |

When even that would take more than three days, the explanation says so and
suggests a manual dose (half of what is missing, as the suggested dose
does): *At this rate the pH will take about 12 days to reach 7.4 (1000 mL of
acid a day fit in the filtration hours): consider a manual dose of
2290 mL.* `poolwise.dose` gives it safely.

While a dose is under way or mixing, what it is expected to do is taken out
of what is missing and no other manual dose is suggested: *2300 mL of acid
have already been dosed today and 2300 mL are still to be measured: wait for
the reading after the mix before another manual dose.* The reading after
the mix says what the dose really did, and the figures start from it again.

### Dose ratio

The data of a product are only a starting point: how much of it a pool needs
also depends on its real volume and on its alkalinity, and the three cannot
be told apart from the response to a dose. PoolWise learns the composite
figure, **how many mL lower the pH by 0.1**, and shows it in
`sensor.poolwise_acid_response` next to the configured one
(`ml_per_tenth`, `configured_ml_per_tenth`, at the reference pH and
temperature of `at_ph` and `at_temperature`; `ml_per_tenth_now` for the
water as it is). The carbonate model keeps giving how the dose changes with
the starting pH and the temperature. The formulas are in
[chemistry](docs/chemistry.md#learned-dose-ratio).

- **Two sources** that check each other: every dose whose effect could be
  measured, and the balance of each day (all the acid of the day against the
  pH change between two stable readings a day apart).
- **What moves the pH by itself is taken out first:** its natural drift,
  learned from the days without acid, and the alkaline push of the chlorine,
  learned from the days with chlorine and no acid. Both start from a
  configurable value and are attributes of the sensor.
- **Recent doses count more** (a memory of 14 days by default), doses
  without effect are left out, a dose or a day with rain or bathers counts
  less, and no day balance is made while the pH probe is not trusted.
- **Confidence** (`low`, `medium`, `high`) from how many samples there are
  and how well they agree; `samples`, `uncertainty_percent` and
  `deviation_percent` (learned against configured) are attributes too.

`select.poolwise_dose_learning_mode` says what is done with it:

- **Off**: nothing is learned.
- **Shadow** (default): it is learned and shown, and the doses use the
  configured ratio.
- **Active**: the learned ratio is used, for the automatic doses and for the
  suggested ones, once its confidence is high and while it is not further
  from the configured one than the limit (±50 % by default). Beyond the
  limit PoolWise raises a repair and keeps the configured ratio until you
  accept the learned one.

`button.poolwise_acid_accept_ratio` writes the learned ratio to the options
(*Accepted strength factor*), where it becomes the configured one. It asks
for confirmation: press it twice within a minute, or use the repair. It is
logged. A sudden, sustained change of the ratio sends a warning with its
likely causes (a new bottle of another product, the suction or the priming,
the alkalinity), and *New bottle* lowers the confidence, since the new one
may hold a different product.

Whatever the ratio, an automatic acid dose never aims below the low end of
the ideal band, allowing for the uncertainty of the ratio, and the maximum
dose, the daily limit and the interlock stay as they were.

For the chlorine, `sensor.poolwise_chlorine_response` learns the mV of ORP a
mL gives (`ml_per_10mv`) and, when you enter reference readings of free
chlorine before and after a dose (at most 12 hours apart), the ppm a mL
really adds (`ppm_per_100ml`), which the suggested chlorine dose uses in
active mode; `button.poolwise_chlorine_accept_ratio` accepts it.
*Reset learning* erases all of it; the accepted factors are options and
stay.

| Option (Dose ratio and learning) | Default | Meaning |
| --- | --- | --- |
| Share of the calculated dose | 60 % | What each automatic acid correction gives of the dose worked out |
| Memory of the learned ratio | 14 days | A dose this old weighs about a third of a new one |
| Largest difference used without asking | 50 % | Beyond it the learned ratio must be accepted first |
| Natural drift of the pH | 0.05 pH/day | Starting value of the drift |
| pH rise per litre of chlorine | 0.02 pH/L | Starting value of the alkaline effect of liquid chlorine |
| Accepted strength factor of the pH-minus product / of the chlorine | 1 | What *Accept the learned ratio* writes; 0.8 means the pool needs 25 % more product |

**Measuring the effect of a dose.** With the probes upstream of the
injectors (an injection chamber), a dose is only seen once the water has gone
round the pool: nothing for a good while, then a slow change. So the effect
is the difference between two stable plateaus (the median of the last five
minutes of valid readings before the dose and after the mixing time), the
mixing time only counts minutes with the pump running, and a reading taken
in the first minutes after the pump starts is never used: probes jump when
the flow starts or stops.

**The interlock.** A peristaltic pump never runs with the filtration pump
stopped. When the pump stops, or becomes unavailable or unknown, PoolWise
calls the stop action of **both** peristaltic pumps at once, whoever started
the dose (the loop, `poolwise.dose`, the controller itself or anything else)
and whatever the mode, shadow and off included; the same happens when a
peristaltic pump starts with the filtration stopped. The pump switch going
off counts at once, without waiting for a power sensor to notice. After a
stop PoolWise checks the peristaltic pump: `binary_sensor.poolwise_interlock_alarm`
is on from the trip until the pump is seen stopped, the stop is asked again
every 5 seconds for a minute and every 30 seconds after that, and you are
told if it does not stop. Every trip is counted in that sensor (attributes
`trips` and `last_trip`, with the product, the reason, the origin of the
dose and the mode), logged and notified. If the stop actions of the
controller do not exist yet when Home Assistant starts, they are called as
soon as they are registered.
The option *Interlock for any dose* (Chemistry: common rules, on by default)
decides whether the doses PoolWise did not ask for are stopped too; its own
doses are always stopped. With it on, PoolWise replaces an external
automation that stops the dosing when the pump stops: check once that it
works on your installation (stop the pump during a dose and see both stop
actions arrive) and then delete that automation. The details are in
[Safety](docs/safety.md), together with the local interlock you should still
add to the firmware of the controller.

**Warnings**, sent once each: pH or ORP out of its alarm range for 30 minutes,
daily limit reached, product blocked, a dose stopped by the interlock, and a
peristaltic pump that does not stop.

**Manual doses.** `poolwise.dose` gives a dose safely:

- `volume` in mL, or `use_suggested: true` to give what PoolWise suggests
  (half of it unless `half: false`), cut to the maximum dose and to what is
  left of the daily limit; `duration_min` optionally fixes how long it takes.
- If the filtration pump is stopped it starts a [boost](#boost) long enough
  for the dose, the mixing time and a valid reading, and waits until the
  water has been flowing for 2 minutes (configurable) before dosing.
- It respects the daily limit, the blocks and the confidence in the probe,
  and fails with a clear error when it cannot dose. The action ends when the
  dose ends; if the interlock stops it halfway, it ends with an error.
- After the mixing time the response is measured and learned from like any
  other dose. If the pump turned but the reading did not move, a warning asks
  whether liquid is coming out and the pump is primed; with a scale under the
  bottle it also says whether anything left it.

`button.poolwise_acid_dose_suggested` and
`button.poolwise_chlorine_dose_suggested` do the same from the dashboard: half
the suggested dose. For the acid the suggestion is the
[suggested acid dose](#suggested-acid-dose); for the chlorine it is the dose
the loop would give.

`sensor.poolwise_acid_dose` and `sensor.poolwise_chlorine_dose` follow the
real state of each peristaltic pump: `idle`, `dosing` or `no_flow` (dosing
with the filtration stopped), with the volume so far, the target, the start,
the origin (`poolwise_auto`, `poolwise_manual`, `external` or `manual_log`),
the minutes left and the last dose as attributes.

### Pools without dosing pumps

Each product is optional. One with no peristaltic pump (no counter, no pump
state and no dose action) gets no status, mode, block or bottle entities and
raises no warnings; one product with a pump and the other without work side
by side. The readings, the alarms and the suggested dose work the same, and
what you pour by hand is logged with `poolwise.log_manual_dose` (`product`,
`volume` in mL or g, optional `time`): it counts as dosed today, appears in
the charts and its response is measured after the mixing time, like a dose of
the loop. The status card shows the suggestion (*Add ~0.6 L of acid*) and a
button to log the dose.

| Option (section) | Default | Meaning |
|------------------|---------|---------|
| Flow before trusting the probes (common) | 15 min | Pump run needed before a reading is valid |
| After a pump start: settled over (common) | 10 min | The reading must also have stopped drifting over this time; 0: only the minutes of flow |
| After a pump start: pH / ORP settled within (common) | 0.02 pH / 5 mV | Largest change between both halves of that time |
| After a pump start: longest wait (common) | 90 min | A reading that still drifts is then used as it is |
| Reading valid for (common) | 10 min | Older readings are not used |
| Priority of a water test (common) | 3 h | For this long a water test comes before the probe as the pH (or free chlorine) suggestions are worked out from, with nothing added since. 0: the probe always comes first. See [Which pH is used](#which-ph-is-used) |
| pH / ORP: correction for the pump (probes) | automatic | `off`, `auto` (learned) or `manual` (a fixed value): what the probe reads more with the pump running is taken off the readings with flow |
| pH / ORP: manual offset (probes) | 0 pH / 0 mV | Used in manual mode, and in automatic until something is learned |
| pH / ORP: largest offset (probes) | 1.0 pH / 100 mV | A larger learned offset is not applied and stops the doses of that product |
| pH / ORP: largest spread (probes) | 0.15 pH / 20 mV | The same when the samples disagree by more than this |
| At rest: shortest / longest wait after a stop (probes) | 60 / 240 min | Before the reading at rest may count as settled; after the longest it is used as it is and no longer followed |
| Samples for the learned offset (probes) | 7 | The offset is the median of the last ones |
| Days of history to start from (probes) | 14 | History of the recorder the offset is seeded from |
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
| Mixing time (per product) | 45 min | Minutes of flow to wait before measuring the effect |
| Interlock for any dose (common) | On | Stop both peristaltic pumps when the filtration stops, whoever started the dose |
| Flow before a manual dose (common) | 2 min | Flow needed before `poolwise.dose` starts dosing |
| Smallest change that counts as effect | 0.02 pH, 3 mV | Less than this is "no effect" |
| Peristaltic pump flow rate (per product) | 50 mL/min | Bounds the duration of each dose |

## Probes

A pH or ORP probe wears out and drifts, and a loop that doses on a wrong
reading is worse than no loop. Each probe is a device with these entities
(`ph` or `orp`):

| Entity | What it is |
| --- | --- |
| `sensor.poolwise_ph_confidence` | `high`, `medium` or `low`; the result of every test is in its attributes |
| `sensor.poolwise_ph_deviation` | Estimated deviation of the probe, from the newest reference, check or secondary probe |
| `sensor.poolwise_ph_probe_age` | Days since it was installed |
| `sensor.poolwise_ph_probe_life` | Life remaining, in percent |
| `sensor.poolwise_ph_calibration_due` | Days until the next recalibration (negative: overdue) |
| `button.poolwise_ph_new_probe` | Press it when you fit a new probe |
| `sensor.poolwise_ph_health` | `good`, `fair` or `worn`, from the last calibration; its history in the attributes |
| `sensor.poolwise_ph_flow_offset` | What the probe reads more with the pump running than at rest (diagnostic); mode, source, samples, spread and phase in the attributes |
| `button.poolwise_ph_calibrate`, `button.poolwise_ph_check` | Start the calibration assistant, or a check in a standard solution |

**Life and calibrations.** The typical life and recalibration interval come
from the probe type (Atlas Scientific: pH consumer 15 and 12 months, lab 30
and 12, industrial 48 and 12; ORP consumer 15 and 3, lab 24 and 12,
industrial 48 and 12) and can be overridden. A calibration done with the
calibration buttons of the controller is logged by itself; any other is
logged with `poolwise.log_calibration`. A warning is sent 14 days before a
recalibration is due and before the life ends.

**Five tests** decide the confidence:

1. **Reference reading.** Enter what a test kit or a photometer reads in
   `number.poolwise_reference_ph` or `number.poolwise_reference_orp` (or with
   `poolwise.reference_reading`). More than the tolerance away from the
   probe (0.2 pH, 50 mV) fails it; more than half is a warning. The pump does
   not have to be running: the value is kept at once and compared with the
   next reading taken with flow (see
   [Water test and balance](#water-test-and-balance)). The free chlorine of
   the kit (`number.poolwise_reference_free_chlorine`) checks the ORP probe
   too: with a pH that can be trusted PoolWise works out the ORP that
   chlorine stands for, and a reading more than 150 mV away from it, above
   or below, fails the probe.
2. **Secondary probe**, if there is one: a difference above the threshold
   (0.3 pH, 60 mV) sustained for 2 hours is a warning; twice as much fails.
3. **Coherence with the model**: doses that do not answer as expected, or
   trends that cannot be (a pH that falls with no acid dosed).
4. **Signal**: a reading with no change at all for 24 hours of pump running
   (a dead probe), a noisy one, or one that takes more and more time to
   settle after a dose (a worn probe).
5. **Check in a standard solution**: *Configure → Check a probe in a standard
   solution* guides you: dip the probe, PoolWise waits for a stable reading
   and tells you the error.

One warning makes the confidence **medium**; a failed test, two warnings or a
cleared calibration make it **low**. With a low confidence a warning is sent
and nothing is learned from the probe.

**No dose is ever worked out from a probe that is not trusted**: one of low
confidence (decalibrated or not) or one whose calibration is overdue. Its
product is not dosed by PoolWise, the *Dose suggested* button and
`poolwise.dose` with `use_suggested` refuse, and no amount is suggested by
hand from its readings, until the probe is calibrated, checked or replaced.
Meanwhile a test of the last 24 hours stands in for it in the suggestions
(the pH of the kit for the acid, its free chlorine for the chlorine); with
no such test the suggestion is to measure, with no amount. See
[Probes that are not trusted](#probes-that-are-not-trusted).

| Option (Probes section) | Default | Meaning |
| --- | --- | --- |
| Probe type (per probe) | Atlas Scientific consumer | Sets the typical life and recalibration |
| Installed on (per probe) | empty | Installation date; *New probe* sets it to today |
| Life / recalibration (per probe) | from the type | Months |
| Deviation that means decalibrated | 0.2 pH, 50 mV | Against a reference or a standard solution |
| Difference with the secondary probe | 0.3 pH, 60 mV | Sustained for the time below |
| Time the difference must last | 2 h | |
| Flat reading after | 24 h | Of pump running with no change at all |
| Advance warning | 14 days | Before a recalibration or the end of life |
| ORP deviation from the free chlorine of the kit | 150 mV | How far the ORP may read from what a tested free chlorine stands for before the ORP probe counts as decalibrated |

### Calibration assistant

Press *Calibrate probe* on a probe (or call `poolwise.calibrate_probe`) and
follow the steps on the card, in the notifications or in
`sensor.poolwise_calibration_assistant`:

1. Stop the pump, close the valves, take the probe out, rinse it and put it
   in the first solution (pH 7, or the ORP solution); press *Calibration:
   next step*.
2. PoolWise waits at least 30 s and then for a reading that has really
   settled: for 60 s it must stay within 0.01 pH (2 mV) from its lowest to
   its highest value, over at least 3 new reports of the sensor (a sensor
   that has not reported again looks stable and says nothing). It keeps that
   reading and the time it took and presses the calibration button of the
   controller for that point.
3. It waits for two new reports of the sensor and checks that the probe now
   reads the solution (within 0.1 pH, or 10 mV). If it does not, it waits
   once more; if the reading is still away, the point is reported as
   **failed** and is not kept as calibrated.
4. Rinse and put the probe in the next solution (pH 4, and pH 10 if you
   asked for it); press *next step* again.

A reading that still drifts after 10 minutes is never calibrated on. The
assistant stops and asks: *Calibration: keep waiting* gives it as long
again, *next step* (*Calibrate anyway* on the card) sets the point on the
last reading, and *Calibration: cancel* stops without keeping anything. A
point set anyway, a failed one and one set by hand say nothing about the
health of the probe, for better or worse.

While the assistant runs the product is not dosed and the pump is kept
stopped (a safety stop with the reason `probe_maintenance`, told to
SolarSplit in a cooperative session); it is released at the end. *Check in
pH 7* does the same without calibrating anything: the reading in the
standard against its value, a better reference than any test kit.

**A new probe.** The first calibration after *New probe* starts by clearing
the calibration of the controller, when one of the *calibration buttons* of
the probe is its *clear calibration* button: the readings before each point
are then the raw ones of the new probe. Without such a button the
controller still holds the calibration of the probe before, so neither the
offset nor the slope is worked out from those readings: the health comes
from how fast the probe answers and from the reading once each point is
set. A probe out of its storage solution also takes a while to wake up, so
the time of its very first point only counts when it was short.

**Buttons pressed by hand.** A calibration button of the controller pressed
while the assistant waits in that solution is that point, set by hand. One
pressed up to 30 minutes after the assistant ended sets one of its points
again: the reading is taken again, the point and the health are worked out
again and the same entry of the history is updated.

**Health.** From the points that can be relied on PoolWise works out the
offset at the midpoint, the slope and the response time. The slope is the
answer between pH 7 and each of the other points as a share of the ideal
one, measured from what the probe reads in pH 7 *once that point is set*
(the points are set one after the other, so an offset is not a lack of
slope); with pH 4 and pH 10 the lower of both counts.

| Health | Slope | Response |
| --- | --- | --- |
| Good | 90 % or more | under 60 s |
| Fair | 80–90 % | under 3 min |
| Worn | under 80 % | 3 min or more |

The worse of both decides. A worn probe counts as a warning in the
confidence (medium), is calibrated twice as often and gets the task
*Replace the probe*. The history of each probe (probes fitted and retired,
every calibration with its readings, every check against a reference) is in
the attributes of its health sensor and in the diagnostics. A calibration
is one entry, with the kind it really was (`mid`, `two_point`,
`three_point`…) and what became of each point (`status`: `ok` or `failed`;
`slow`; `manual`).

**A health that was judged wrongly.** `poolwise.reassess_probe` works the
health out again from the last calibration with readings, with the rules
above, and with it the interval to the next calibration:

```yaml
action: poolwise.reassess_probe
data:
  probe: ph
response_variable: result   # previous, health, interval_days, interval_reason…
```

With `health` (`good`, `fair` or `worn`) and a `reason` it is set by hand
instead, and the reason stays in the history (`health_history`, with
`health_source`: `calibration`, `reassessed` or `manual`). And a probe
judged worn that you decide to keep: mark the task *Replace the probe* as
done (or press `button.poolwise_<probe>_acknowledge_probe`). The card stops
asking to replace
it, even though its health is still `worn`, until a later check against a
reference fails.

**What is known of a probe.** `poolwise.set_probe_info` (`probe`, and any of
`model`, `lot`, `manufactured`, `notes`) writes it down without touching
the age of the probe or its calibrations; *New probe* is only for a probe
that was really changed. The probe it retires is kept under `retired`, with
the dates it was fitted and retired, its type, what was known of it, its
last calibration and its health.

**Recalibration interval.** It starts from the type of the probe and follows
the checks made since the last calibration: a drift that would reach the
tolerance sooner shortens it (never under 14 days); checks that all stay
within half the tolerance lengthen it up to half again the usual interval; a
fair probe is calibrated at three quarters of it and a worn one at half.
`sensor.poolwise_<probe>_calibration_due` says how many days are left and,
in its attributes, the interval and why.

**A new probe** (*New probe*, or `poolwise.new_probe` with its type and
model) goes to the history, the old one is retired and the new one is
validated: it gets the task *Calibrate the new probe*, and nothing is dosed
from it until it is calibrated and has agreed with a reference (the kit or a
standard solution) twice over at least 3 days. Then its product is dosed
again in the mode it had, and a notice says so. Meanwhile its reading is shown
and is the pH suggestions by hand are worked out from: a probe being
validated is not one of low confidence.

### Checks only when they are needed

PoolWise asks for a check against a reference only when it has a reason,
and says which in the task:

- a new probe, or a calibration done with a button or by hand;
- something does not add up: a dose with no effect, a drift that cannot be,
  a flat or noisy reading, two probes that disagree;
- a large correction: more than half the daily limit of the product (by
  default) waits, as `awaiting_check`, until the probe has been checked in
  the last 24 hours. The same goes for a dose **by hand** worked out from
  the probe alone: you are asked to measure with the kit, with no amount,
  until then;
- a probe that is not trusted, with no recent reading that stands in for it;
- a long time without a reference: 14 days at first, doubling every time the
  probe agrees, up to 60 days for a laboratory or industrial probe and 30 for
  any other, and back to 14 when it does not.

For the pH probe the task is *Check the pH probe in pH 7*, with the
assistant; measuring the pH with the kit counts as well. For the ORP probe it
is *Measure the water with the kit* (free chlorine and pH). The comparison
with the kit allows for the doubt of the kit itself: 0.2 pH and 0.5 ppm of
free chlorine by default, added to the tolerance of the probe.

| Option (Probes: calibration, checks and tasks) | Default |
| --- | --- |
| Minimum time in each solution / settled for | 30 s / 60 s |
| pH, ORP: settled within | 0.01 pH, 2 mV |
| New readings of the sensor (0: do not count the reports) | 3 |
| Longest wait in a solution before asking | 10 min |
| pH, ORP: point set within | 0.1 pH, 10 mV |
| ORP calibration solution | 225 mV |
| Good probe: slope from / settles within | 90 % / 60 s |
| Fair probe: slope from / settles within | 80 % / 180 s |
| New probe: checks to trust it / over at least | 2 / 3 days |
| First routine check after / longest interval | 14 days / by the type |
| Large correction from | 50 % of the daily limit |
| Doubt of the kit: pH / chlorine | 0.2 / 0.5 ppm |
| Remind open tasks every | 24 h |

### The test kit read from a photo

Telling by eye which strip a tube of a comparator kit matches is hard.
PoolWise reads it from a photo: press *Analyse kit photo* on the status card
(next to the task that asks to measure, and with the probes), take the photo
with the phone and PoolWise tells the pH and the free chlorine, each with its
doubt. *Log* records them, as `poolwise.log_water_test` does, with the source
`photo`, which closes the task *Measure the water with the kit*. Nothing is
logged until you confirm it, and the card says so both ways: *Logged: free
chlorine 1.0 ppm, pH 7.40. Task closed.* once it is, and *The test has not
been saved* if the panel is closed with a reading on it.

*Log* is always there, with the free chlorine and the pH in two fields
filled with what was read, to correct before they are logged. A reading that
is not good says what failed and what to do about it (get closer, a blurred
photo, a reflection on a tube, a shadow on one scale or across the kit,
little light, a colour far from every strip, a reagent that is not mixed),
the marks it is about are highlighted on the photo, and *Log* then asks once
more. What is logged that way is kept as `doubtful` and counts for less when
a probe is judged: the doubt of the kit is taken as twice as large, and it
never places the curve of the ORP.

**Each value by itself.** A reflection on the pH tube does not make the
chlorine doubtful, nor the other way round: only the value at fault is
logged as doubtful (`doubtful: [free_chlorine]` in `poolwise.log_water_test`;
`doubtful: true` still means every value of the call).

**Compare by eye.** Under each reading a row shows the colour measured in the
liquid over the colour measured on each strip, with its value and the
closest one outlined. Touching a strip, or the gap between two, puts that
value in the field.

<img src="docs/images/card-kit-photo-doubtful.png" alt="A doubtful photo: what failed, the values to correct and the extra confirmation" width="320">

| | |
| --- | --- |
| <img src="docs/images/card-kit-photo-marks.png" alt="The kit found in the photo and framed upright, with its marks to check" width="320"> | <img src="docs/images/card-kit-photo.png" alt="The reading of the photo, by colour and by an AI task, with the comparison by eye" width="320"> |

For a photo that can be read: daylight without direct sun, a white
background, no shadows or reflections on the tubes, each tube in front of
its strips, and the camera straight on with the kit filling the photo.

**The camera, or a photo already taken.** *Take photo* opens the camera of
the phone; *Choose photo* lets the system offer the photo library and the
files, in the Companion app for iOS and Android as in a mobile or a desktop
browser (where both open the file dialog). Either way the photo is drawn
upright, as its EXIF data says the phone was held (a browser that does not
do it by itself gets it turned by the card), and made smaller before it is
sent: 1600 pixels on its longest side, as a JPEG that fits in one message
to Home Assistant.

**Where the tubes and the strips are.** PoolWise looks for the kit in the
photo as soon as it arrives, whatever its angle, and answers with the place
of each tube and each strip, the angle of the kit, the width of a strip in
pixels and how sure it is:

- **High confidence**: the marks are put and you only check them and press
  *Analyse*.
- **Medium**: the marks are put and you are asked to review them; the
  doubtful ones are highlighted. This is also what a kit seen in a mirror
  (a front camera), one with a strip under a finger or one whose strips are
  narrower than 24 pixels gets.
- **Low**: nothing is made up. The card says why (no kit in the photo, the
  kit cut by the edge, a hand over the scales) and offers the marks of the
  last photo, which are not analysed until you press *The marks are right*,
  or marking by hand.

*Locate again* looks for the kit once more. The place of a kit is known from
the start only for the OTO and phenol red comparator with its default
scales (two scales of five strips with the tubes lying between them). A kit
of another kind, or one whose scales you have changed, is marked by hand the
first time: touch the centre of each tube and of the first and the last
strip of its scale, the strips in between are placed evenly. From marks you
have checked PoolWise learns the geometry of that kit, without the turn, the
size or the perspective of the photo, together with the colours of its
strips, and finds it by itself from then on. A correction that cannot be
that of a flat kit teaches nothing, what is learned is kept for that kind of
kit and those scales only, and *Forget what was learned* goes back to the
start.

**Zoom, pan and turn.** Pinch or double tap to zoom (up to 8 times), drag to
move the photo, or use the mouse wheel; the buttons `−`, `+`, *Rotate 90°*,
*Fit*, the arrows and the *Fine rotation* slider (±45°) do the same without
a gesture or a mouse, and from the keyboard. Any mark can be dragged, with a
magnifier beside the finger, moved with the arrow keys, or placed by
touching its name and then its place; moving one never moves the others. The
marks keep their size on screen and the outline of the zone that will be
read is drawn at its real size. Not zoomed, a finger outside a mark still
scrolls the page. All of it is a view: the photo is not drawn again or
compressed, and the marks are kept and sent as fractions of the photo as it
was taken.

Once the kit is found the view turns and zooms to it: upright, the caps of
the tubes up, the chlorine on the left and the pH on the right, the lowest
value of each scale at the bottom, whatever the angle of the photo. *View
whole photo* undoes it and *Frame the kit* brings it back; the result is
shown with the same framing. When the kit is small in what was sent (a strip
under 24 pixels) and the file of the phone has more pixels, the card cuts
the kit out of the original file and sends that instead; the marks kept for
the next photo are still fractions of the whole photo.

**How it is read**, with nothing but Pillow and numpy, inside Home Assistant:

1. the light is balanced with the white of the kit and its background (a
   photo with no white around is read as it is, and says so);
2. each zone follows its marks: a square on each strip and a rectangle along
   the tube, turned and sized as the scale is on the photo, so a kit lying
   on its side or far away is read like one held straight. Each zone gives
   one colour: that of its pixels close to their median in CIELAB, without
   the dark ones (printed numbers, edges) and the burnt ones (reflections);
3. the value is interpolated between two strips. Phenol red is read by its
   hue: a liquid deeper or paler than the print, of the same hue, is the
   same pH, while a hue off the scale or a colour too dull to have one is
   still rejected. OTO is read by its yellow (b*) and DPD by its red (a*);
   when the liquid is deeper than the last strip and its hue cannot tell the
   last two strips apart, the answer is *1.5 ppm or more* with no value (the
   last strip is not a cap: the chlorine may be above the scale too), and
   the field is left empty for you to pick by eye. The doubt is never less
   than 0.1 and grows with the step of the scale and with how far the tube
   is from the line between its two strips;
4. the photo is judged: a strip narrower than 22 pixels (get closer) or
   edges wider than a fifth of a strip (blurred) are never a good reading;
   too dark or burnt, a shadow on one scale or across the kit, a reflection
   on a zone, strips that cannot be told apart (marks out of place), a tube
   that matches no part of its scale or is past its ends. Each tube is
   judged by itself.

**A chlorine tube never gets a value it cannot stand for.**

- **Above the scale.** With much more chlorine than its scale has, OTO
  turns from yellow to amber, to orange and to brown. A tube whose hue has
  left the hue of every strip towards orange by more than 10°, or that is
  well past the last strip along the scale, reads *more than 3.0 ppm* (the
  last strip of your scale): no value, the field empty, the chlorine
  doubtful, and the pH doubtful too, because phenol red reads false with
  that much chlorine. The card says what to do: add no chlorine, and repeat
  the measurement with the sample diluted by half with chlorine-free water,
  multiplying the chlorine you read by two.
- **Not a colour of the scale.** A chlorine tube that matches no part of
  its scale has no value: the strip that looks most like it is never
  proposed.
- **Deeper than the last strip, in its hue.** *1.5 ppm or more*, as said
  above, with a warning that a very high chlorine makes the pH read false.
  The pH is not doubted for it.

None of the three is ever logged by itself.

<img src="docs/images/card-kit-photo-above.png" alt="A chlorine tube turned orange: more than 3.0 ppm, no value proposed, a doubtful pH and the advice to dilute the sample" width="320">

Three warnings: a chlorine reading at the top of its scale or above it
(phenol red reads false with much chlorine, from about 3 ppm), a chlorine
that may be above its scale, and a chlorine tube whose colour changes along
its length (the reagent is not mixed: shake it).

**With an AI task as well (optional).** With an `ai_task` entity that takes
images set in the options, the photo is also sent to it with
`ai_task.generate_data`, asking for `ph`, `free_chlorine`, `confidence` and
`notes`, and both readings are shown. If they agree within the doubt of the
kit (0.2 pH and 0.5 ppm by default) the reading by colour is a good one; if
they do not, it is doubtful, and another photo is asked for. If the AI task
gives no answer the reading by colour stands. Without the entity the photo never
leaves Home Assistant.

**The photo is not kept.** It lives in memory until it is logged or
discarded (15 minutes at most) and is never written to the configuration
folder; it is a temporary file only while the AI task reads it.

`poolwise.analyze_kit_photo` does the same from an automation, with the photo
of an `image` or `camera` entity (`entity_id`) or of a media file (`media`: a
media source id of a local file, or a path Home Assistant may read), and
returns the reading. Without `positions` it looks for the kit first: found
with high confidence, the reading is as good as the photo is; otherwise
(found with less, or only the marks of the last photo to go by) it comes
back with `doubtful: true` and `can_log: false`. `marks` says where the
marks came from (`located`, `given`, `unsure`) and `tubes` gives each value
its own `doubtful`, with a null value and `range` (`[1.5, null]`: 1.5 or
more) or `above` (`3.0`: more than the last strip) when the chlorine has no
value to give.

| Option (Test kit: reading it from a photo) | Default | |
| --- | --- | --- |
| Kind of kit | OTO and phenol red | Or DPD and phenol red |
| Chlorine scale | empty: 0.3 0.5 1.0 1.5 3.0 (OTO), 0.5 1.0 1.5 2.0 3.0 (DPD) | The values printed on the strips of your kit, the lowest first |
| pH scale | empty: 6.8 7.2 7.6 7.8 8.2 | Likewise |
| AI task to read the photo as well | none | An `ai_task` entity that takes images |
| Log by itself when both methods agree | off | With an AI task: a good photo on which both agree is logged without asking, when the kit was found with high confidence or you saw the marks on the card; never with marks given to the action |
| Keep the photo for | 0 min | Minutes in memory after it is logged or discarded |

A kit of another kind is one more entry in `PROFILES`
(`custom_components/poolwise/model/kit_photo.py`): its tubes, the scale
printed on it and what changes along each scale.

## Tasks for you

PoolWise does by itself all it can. What it needs from a person is in one
list, `todo.poolwise_tasks` (*Pool tasks*), with
`sensor.poolwise_open_tasks` counting them and the status card showing them
with a *Done* button. Each task says what to do, how much, why and how:

- add acid, chlorine, tablets or a pH increaser by hand (from the same
  suggestions as `sensor.poolwise_manual_suggestion`), or take a tablet out;
- check or measure a probe, calibrate it, or replace it;
- clean the filter, change a bottle, look at a dosing pump whose doses did
  not reach the water;
- around a weather episode: clean the filter before it, empty the skimmer
  baskets and check the water after it, say whether it rained mud, vacuum
  the pool and backwash the filter (see
  [Weather episodes](#weather-episodes)).

The list is worked out again at every step: one task per matter, updated
when its amount changes, and completed by itself when PoolWise sees it done
(the dose logged, the probe calibrated, the filter cleaned, the new bottle).
Marking a task as done logs what it can (the suggested amount of a product,
a clean filter). A check or a measure marked as done logs nothing: it comes
back 12 hours later if it is still needed, and says so at once (*No test
has been logged: the task will come back in 12 h. Log it with the photo or
by hand*), on the card, in the to-do list and as a notification. Its task
has two buttons on the card for that: *Analyse kit photo* and *Log by
hand*, which takes the free chlorine and the pH you read on the kit. A new
task is notified once, unless its matter already has a notice of its own,
and reminded every 24 hours while open.

**pH increaser.** A pH increaser is suggested with care, because a pH a
little under its range does no harm and a batch too many is hard to take
back. Nothing is suggested until the pH is below its range by more than
the *Margin before raising the pH* (0.1: below 7.10 with a range from 7.2),
and seen there twice: by a test of the last 24 hours that is not doubtful,
or by settled readings of the probe on two different days. Below 6.9 one
settled reading is enough. The task then gives the amount of your pH
increaser (sodium carbonate by default, or the dose of your label in
*Manual products*) to reach the lower edge of the range and no more than
the *Most pH raised in one batch* (0.15), and the steps. After a batch, of
pH increaser or of alkalinity increaser, another one is only suggested from
what is measured at least 24 hours later (a test, or readings of two days);
below 6.9 a settled reading taken after the 4 hours of mixing is enough.
With 120 g per 10 m³ for +0.2 in 43.7 m³, a pH of 7.01 seen on two days
asks for 390 g, not for the 790 g of a +0.3. A powder (sodium
carbonate, sesquicarbonate or bicarbonate) is given in grams and dissolved
in a bucket first. A **liquid alkaline increaser** (a caustic solution,
sodium hydroxide typically) is given in millilitres, to the nearest 50 mL
and in litres from 1 L; the label dose is then in mL per 10 m³ for +0.2
(350 mL by default, the usual 3.5 L per 100 m³). Its steps are different:
never dissolved or diluted, poured slowly in front of the return jets with
the pump running and away from the skimmers, with gloves and goggles, and
never mixed with the acid or the chlorine nor added at the same time (30
minutes apart, at different points). `poolwise.log_manual_dose` takes its
`amount` in millilitres, and its package is priced by the litre. With
trichlor tablets in the floater, which lower the pH, it also asks to take
one out.

**Alkalinity increaser.** With a recent test of the total alkalinity below
its minimum the task gives the grams of increaser (sodium bicarbonate) and
the steps; with no recent test it asks you to measure instead. See [Total
alkalinity and its increaser](#total-alkalinity-and-its-increaser).

**Maintenance calendar.** `calendar.poolwise_maintenance` shows what is
coming: the next calibration of each probe, its end of life, the next
cleaning of the filter, the bottles and the tablets that run out, the checks
already planned and the days a new probe is validated.

## Learned model

The model is what the Automatic filtration mode learns from (it was the
*Smart* mode before 0.8.1). In *Automatic (shadow)* it learns and shows what
it would do (`sensor.poolwise_smart_hours` and a sentence in the
explanation) without changing anything.

The model learns from one sample a day and has four parts:

| Part | What it learns | Inputs |
| --- | --- | --- |
| Thermal | How much the water warms or cools in a day | Air temperature, UV index, hours of pump |
| pH | How much the pH rises by itself in a day | Water temperature, hours of pump, acid dosed |
| Chlorine | How much ORP the pool loses in a day (the chlorine demand) | Water temperature, UV index, bathers, rain, chlorine dosed |
| Filtration | The fewest hours that kept pH and ORP in their ideal bands, by water temperature | Hours filtered, share of readings in band, alarms |

The first three are regressions with exponential forgetting that clip the
outliers; the hours are a table by temperature that steps down half an hour
after three stable days in a row at the proposed hours, and steps up a whole
hour the day the chemistry is not stable (and remembers that level for two
months). Days with a probe that is not trusted teach nothing.

**What the model changes in the Automatic mode:**

- the base of the automatic hours comes from the learned table
  (`base_reason` `smart`), and the weather factor is adjusted for each kind
  of day;
- the dosing loop takes the natural drift out of the response of each dose
  and waits the mixing time measured on your pool;
- with hours still pending and the pump stopped, the urgency sensor turns on
  when the model expects the pH or the ORP to reach its alarm in the next six
  hours, so that SolarSplit brings the filtration forward.

**What it can never do** (safety is not learned): the hours stay between the
configured minimum and maximum and never fall below a share of the basic
rule (half by default, an option); the winter, away and fallback hours are not learned; doses keep
their minimum, maximum and daily limit; the interlock does not depend on the
model. The predictions are clamped too (3 °C a day, pH −0.3 to +0.8 a day,
ORP −50 to +400 mV a day).

| Entity | What it is |
| --- | --- |
| `select.poolwise_filtration_mode` | Automatic, automatic (shadow), basic or manual |
| `sensor.poolwise_smart_hours` | Base hours the model learned for today's water; the learned table is in its attributes |
| `sensor.poolwise_model_confidence` | `learning`, `low`, `medium` or `high` (the weakest part); the confidence of each part and every learned parameter are in its attributes |
| `sensor.poolwise_water_temperature_forecast` | Water temperature expected tomorrow, from the weather forecast (or from today's air without a weather entity) |
| `sensor.poolwise_tomorrow_hours` | Guaranteed hours expected tomorrow |
| `sensor.poolwise_ph_drift` | Learned rise of the pH, per day |
| `sensor.poolwise_chlorine_demand` | Learned fall of the ORP, in mV per hour |
| `button.poolwise_reset_learning` | Forgets the model, the dose responses and the settling times |

**History import.** With *Import the history* on (the default, in
*Configure → Environment*), the first start reads up to one year of long-term
statistics of your sensors from the recorder and starts the thermal, pH and
chlorine parts from them. It is done once; `poolwise.reset_learning` with
*Import the history again* repeats it.

**Resetting one part.** `poolwise.reset_learning` takes an optional list
`models`: `thermal`, `ph`, `chlorine`, `filtration` (the learned table of
hours), `acid_response` and `chlorine_response` (the dose ratios and mixing
times). Without it everything is forgotten, as the button does. After a
chlorine pump that dosed nothing, for example:

```yaml
action: poolwise.reset_learning
data:
  models: [chlorine, chlorine_response]
```

## Cards

PoolWise brings its own two Lovelace cards. There is nothing to install: the
integration serves them and adds them to the dashboard resources by itself
when it is set up (and removes the resource when the last PoolWise entry is
deleted). Nothing is loaded from the internet. If your dashboard resources
are kept in YAML, add `/poolwise/poolwise-card.js` as a JavaScript module
yourself.

To add one, edit a dashboard, press **Add card** and search for *PoolWise*.
Both have a visual editor with the PoolWise entry to show, a title, the theme,
the language and what to show. The screenshots here use example data.

The cards work on old browsers too, such as the WebView of a wall tablet
running Fully Kiosk Browser: the bundle is plain ES2019 and needs Chromium 80
or later (Chrome 80, Android System WebView 80). Where the browser lacks
`color-mix()`, container queries or `backdrop-filter`, the cards fall back to
fixed colours, to measuring their own width and to a more opaque background.
If a card cannot be drawn, it says so inside the card and in the browser
console instead of leaving an empty space.

**Language.** With `language: auto` (the default) the cards use the language
of your Home Assistant user profile; if it is not English or Spanish, the
language of the server; and failing that, English. Set `language: es` or
`language: en` to fix it, for example on a tablet whose user has another
language. The sentence that says what PoolWise is doing is written by the
integration, always in the language of the server.

### Status card

```yaml
type: custom:poolwise-card
```

| | |
| --- | --- |
| <img src="docs/images/card-status.png" alt="Status card, glass theme" width="340"> | <img src="docs/images/card-status-light.png" alt="Status card following a light theme" width="340"> |

- An animated pool: the waves move faster with the pump running, the water
  colour follows its temperature and bubbles rise at the injector while a
  product is dosed.
- The dose in progress, from the real state of the peristaltic pump: a pill
  with its progress (*Acid 120/300 mL · 6 min*) that opens the origin, the
  start and the mode when tapped; for 30 minutes after it ends, the last dose
  and its response once measured (*Last dose: acid 300 mL · 15:25*); and a
  red pill, *Dosing without flow*, if a peristaltic pump runs with the
  filtration stopped. Products without a dosing pump show the suggested dose
  and a button to log what you poured.
- A discreet line with the air temperature, the UV index and a weather icon,
  when there is environment data.
- Arc gauges of pH and ORP with the ideal band, the setpoint, the value and
  the trend of the last hour, and a 24 hour sparkline of each.
- Water and air temperature, the pump, and the boost with its button. The
  pump pill is a button too (see below).
- The filtration of the day on a 24 hour line: hours done and, read from the
  SolarSplit plan when its sensor is set in the options, the hours planned
  with solar surplus and from the grid, and the deadline.
- The bottles with their days remaining, the health of the probes and of the
  model, and the sentence that says what PoolWise is doing and why.
- **Pool care**: whether the pool is safe to swim in and why not, the
  coordination with SolarSplit (the request in force, the last one refused
  and its reason), a dose the scale did not confirm, a probe that is not
  trusted, the water balance (Langelier index), the stabiliser, the state of
  the filter, the tablets in the floater and what to add by hand. Each line
  only when there is something to say.

  ![Pool care block of the status card](docs/images/card-care.png)
- Under the filtration line, one line that tells why today has the hours it
  has (*6.5 h: water at 26.4 °C, UV 9 and 31 °C max*). In the manual mode it
  says so clearly, with the hours forced and until when:

  ![The manual mode on the status card](docs/images/card-manual.png)

- While there is no validated reading, no dashes: PoolWise only trusts pH, ORP
  and the water temperature with the pump running for a while, so until then
  the card shows what the source probe reads, in grey, with the label
  *no flow*, the ideal band not coloured and the needle dimmed. With the pump
  running it says how long is left (*valid in 6 min*), and a validated
  reading older than 24 hours says its age (*30 h ago*).

The default theme is dark glass, made for a dark tablet dashboard;
`theme: auto` follows the Home Assistant theme. The card adapts to its width
(4 to 12 columns in a sections view) and honours *reduce motion*.

| Option | Default | Meaning |
| --- | --- | --- |
| `entry_id` | first entry | PoolWise entry to show |
| `title` | name of the entry | |
| `theme` | `glass` | `glass` or `auto` |
| `language` | `auto` | `auto` (user profile, then server, then English), `es` or `en` |
| `show_pool`, `show_gauges`, `show_sparklines`, `show_timeline`, `show_bottles`, `show_probes`, `show_care`, `show_explanation` | `true` | Blocks of the card |
| `show_weather` | `auto` | The weather: `auto` shows the *Weather* section only with a warning in force, an episode within 48 hours or a source that fails; `always` also says when there is nothing; `off` hides it and the line with the air temperature and the UV index. `true` and `false`, of older cards, mean `auto` and `off` |
| `show_cost` | `true` | The cost line: today and this month, electricity and product, solar share. Shown only with prices |
| `show_pump_button` | `true` | The pump pill is a button; `false` leaves a plain pill |
| `dosing_animation` | `simple` | `off` (the pill only), `simple` (bubbles at the injector) or `full` (a doser per product as well) |
| `force_animation` | `false` | *Always animate at this level (no slow-device check)* in the visual editor: the level of `dosing_animation` is kept whatever the frames of the device say |
| `background_effects` | `auto` | `auto`, `full`, `light` or `off`: the waves and the blur (see below) |

| | | |
| --- | --- | --- |
| <img src="docs/images/card-dose-progress.png" alt="A dose in progress" width="260"> | <img src="docs/images/card-dose-last.png" alt="The last dose and its response" width="260"> | <img src="docs/images/card-dose-no-flow.png" alt="Dosing without flow" width="260"> |
| <img src="docs/images/card-dose-full.png" alt="Full dosing animation" width="260"> | <img src="docs/images/card-single-pump.png" alt="One product with a dosing pump" width="260"> | <img src="docs/images/card-no-pumps.png" alt="A pool without dosing pumps" width="260"> |
| <img src="docs/images/card-dose-external.png" alt="A dose started outside PoolWise, with no target" width="260"> | <img src="docs/images/card-dose-mixing.png" alt="A dose mixing" width="260"> | <img src="docs/images/card-dose-mixing-paused.png" alt="A dose mixing with the pump stopped" width="260"> |

**Animations and slow devices.** The dose animations only move `transform`
and `opacity`, with at most 8 bubbles and 6 drops, and nothing is animated
while the card is off screen or no dose is in progress. A state update does
not restart them. *Reduce motion* stills them.

The card measures its frames during every dose, and only once the animation
has been running for five seconds with the card on screen, never while the
dashboard loads. If the typical (median) frame of two three-second samples
in a row is slower than about 30 a second, the animation goes one step
down, and it is measured again: `full` → `simple` → four slower bubbles
instead of seven → still bubbles. The next dose starts from the level asked
for again. The number of cores of the device is not looked at.

To skip the measurement and keep the level, set `force_animation`:

```yaml
type: custom:poolwise-card
dosing_animation: simple   # off, simple or full
force_animation: true      # never step down on this device
```

What the card decided is on its element, and it is logged once to the
console of the browser when it measures or steps down (*PoolWise card: dose
animation requested=simple applied=simple-reduced reason=slow-frames
fps=14*):

| Attribute of `<poolwise-card>` | Values |
| --- | --- |
| `data-animation-requested` | `off`, `simple`, `full` |
| `data-animation-applied` | `off`, `simple`, `full`, `simple-reduced`, `still` |
| `data-animation-reason` | `not-measured` (no dose measured yet), `measured` (fast enough), `slow-frames`, `forced`, `reduced-motion`, `off` |
| `data-animation-fps` | Frames a second of the last sample, absent until there is one |

**The pump button.** Tapping the pump pill opens a confirmation inside the
card, and nothing is sent before it is confirmed:

- pump stopped: *Start a 2 h boost?*, with the configured boost duration;
- a boost under way: *Cancel the boost?*, which ends it and hands the pump
  back as described in [Boost](#boost);
- pump running on the plan: why it runs. The pump is never switched off
  from the card.

No script or helper is needed any more to start the filtration from the
dashboard. `show_pump_button: false` hides the button.

<img src="docs/images/card-pump-button.png" alt="The pump button and its confirmation" width="340">

**Suction.** A small chip next to the pump says where the pump takes its
water from; touching it offers the four positions, for when you move the
valves. See [Suction and pool cleaner](#suction-and-pool-cleaner).

<img src="docs/images/card-suction.png" alt="The suction chip next to the pump" width="340"> <img src="docs/images/card-suction-menu.png" alt="The four positions of the suction" width="340">

**Background effects.** The moving waves and the blur behind the card cost
nearly all of its CPU on a device that draws without a GPU, such as an old
wall tablet. `background_effects` chooses how much of them to draw:

- `full`: every wave layer moves and everything is blurred;
- `light`: one wave layer moving slowly and in steps, and no blur;
- `off`: still water and no blur;
- `auto` (default): `off` with *reduce motion*, `light` on a device that
  looks slow (four cores or fewer, except on an iPhone or an iPad, which
  never report more; slow frames; or an old Android WebView)
  and `full` otherwise.

| | | |
| --- | --- | --- |
| <img src="docs/images/card-effects-full.png" alt="Background effects: full" width="260"> | <img src="docs/images/card-effects-light.png" alt="Background effects: light" width="260"> | <img src="docs/images/card-effects-off.png" alt="Background effects: off" width="260"> |

Measured with `npm run perf` (headless Chrome, 412 × 915 viewport, card at
rest, CPU of every process of the browser over ten seconds):

| `background_effects` | CPU slowed down 4× | No slow-down |
| --- | --- | --- |
| `full` | 103 % | 31 % |
| `light` | 79 % | 5 % |
| `off` | 77 % | 0.2 % |

The slow-down itself keeps the renderer at about 77 % with nothing on the
page, so the first column has that floor: over it, `full` costs about 26
points, `light` 2 and `off` none.

**Colours.** pH and acid are red, ORP and chlorine yellow, in both cards and
in the icons of the entities. Alarm states keep their own look (an icon and a
blink), so they are not told by colour alone. A theme can change the two
colours:

```yaml
my-theme:
  poolwise-ph-color: "#fb923c"
  poolwise-chlorine-color: "#84cc16"
```

| | |
| --- | --- |
| <img src="docs/images/card-colours-dark.png" alt="Colours on the dark theme" width="340"> | <img src="docs/images/card-colours-light.png" alt="Colours on a light theme" width="340"> |

### Chart card

```yaml
type: custom:poolwise-chart-card
range: 7d
```

<img src="docs/images/card-charts.png" alt="Chart card" width="640">

pH and ORP over their ideal bands with a mark at each dose (automatic,
manual, external or logged by hand, with its volume) and stripes while
the pump runs, the water against the air temperature, the product dosed and
the hours filtered each day, and how the learned response to the doses of
each product has evolved. Ranges of 24 hours, 7 days, 30 days and 1 year,
read from the history and the long-term statistics of Home Assistant.

| Option | Default | Meaning |
| --- | --- | --- |
| `entry_id` | first entry | PoolWise entry to show |
| `title` | *Pool charts* | |
| `theme` | `glass` | `glass` or `auto` |
| `language` | `auto` | `auto` (user profile, then server, then English), `es` or `en` |
| `range` | `24h` | `24h`, `7d`, `30d` or `1y` |
| `show_ph`, `show_orp`, `show_temperature`, `show_consumption`, `show_filtration` | `true` | Charts of the card |
| `show_ratio` | `true` | Chart of the learned response to the doses |
| `background_effects` | `auto` | As in the status card; here only the blur behind the card |

### A dashboard view

```yaml
type: sections
title: Pool
max_columns: 3
sections:
  - type: grid
    cards:
      - type: custom:poolwise-card
        grid_options:
          columns: 12
  - type: grid
    column_span: 2
    cards:
      - type: custom:poolwise-chart-card
        range: 7d
        grid_options:
          columns: 12
```

The sources of the cards are in [`frontend/`](frontend/) (TypeScript and
Lit); the compiled bundle is committed, so there is no build step to install.

## Using it with SolarSplit

Set these fields of the pump's relay load in SolarSplit:

| SolarSplit field | PoolWise entity |
|------------------|-----------------|
| Minimum hours entity | `sensor.poolwise_guaranteed_hours` |
| Maximum hours entity | `sensor.poolwise_maximum_hours` |
| Deadline entity | `sensor.poolwise_filtration_deadline` |
| Hours done sensor | `sensor.poolwise_filtered_hours_today` |
| Urgency entity | `binary_sensor.poolwise_urgency` |
| Day start | The same as the PoolWise day start (00:00) |

SolarSplit then guarantees the minimum from the grid before the deadline, in
the cheapest hours, and uses surplus up to the maximum.
[Using PoolWise with SolarSplit](docs/solarsplit.md) explains each field, the
priorities, how it lives with a water heater managed by TankWise and how to
use PoolWise **without SolarSplit**, with a schedule or one automation.

### Cooperative mode

With SolarSplit 0.13.0 or later the two can also talk to each other through
the SolarSplit coordination protocol
([docs/coordination-protocol.md](docs/coordination-protocol.md)). It is
**off by default**: turn on *Cooperative mode* in SolarSplit and in
*Configure → Energy coordination (SolarSplit)* here. Then SolarSplit is the
only one that switches the pump, and PoolWise:

- sends the hours of the day and its urgency as messages instead of
  entities;
- asks for the pump with a reason when something cannot wait (Boost, a dose
  by hand with the pump stopped, a fresh reading, a shock, frost), without
  touching the *Manage* switch;
- asks SolarSplit not to stop the pump while a dose is given and mixes, and
  does not start a dose that could not end before a stop;
- keeps the automatic chlorine for dusk, when the sun no longer burns it;
- says how far the grid may be used with `select.poolwise_energy_policy`:
  *Automatic* (grid hours outside the cheapest only in summer with very bad
  water), *Quality first* (whenever the water needs it) or *Saving* (extra
  hours on surplus only).

When a request is refused (hot water at risk comes first, for example) the
dose is not given and the reason is in the explanation and on the card.
Outside a cooperative session everything works as before.
[The details](docs/solarsplit.md#cooperative-mode).

## Pool care

Everything here is optional and set in *Configure → Good practice*, *Filter
and pump power* and *Chlorine added by hand*.

### Safe to swim

`binary_sensor.poolwise_safe_to_swim` is on when the pH and the ORP are in
range, no product was dosed in the last *Wait after a dose to swim* minutes
(30) and the last dose has had a full turnover to mix (with a pump flow
set), no shock chlorination is under way and the pump is not stopped for
safety. Its `reasons` attribute says what is missing.

### Probes that are not trusted

A probe with low confidence (see [Probes](#probes)) has a
`binary_sensor.poolwise_<probe>_probe_decalibrated` that is on, with the
checks that failed. The notice comes once per incident, says which probe, why
and what to do, and is repeated every 24 hours (*Decalibrated probe
reminder*) until the probe is calibrated or you press
`button.poolwise_<probe>_acknowledge_probe`, which means "I have looked at
it": the reminders stop and a dose of a volume you give yourself
(`poolwise.dose` with `volume`) is accepted again. Every 7 days (*Kit check
reminder*) PoolWise also asks to compare each probe with a test kit.

Nothing is worked out from such a probe, acknowledged or not, and the same
goes for a probe whose calibration is overdue:

- its product is not dosed by PoolWise, and a suggested dose is refused;
- `sensor.poolwise_acid_suggested_dose` and
  `sensor.poolwise_chlorine_suggested_dose` use a test of the last 24 hours
  instead, with nothing added since (`ph_source`, `free_chlorine_source`),
  or are unknown with the
  reason `probe_not_trusted`;
- `sensor.poolwise_manual_suggestion` never gives an amount from it. With a
  recent test the suggestion follows the test, and there is none when the
  test is in range. With no recent test its state is `measure`: measure
  with the kit and log it with `poolwise.log_water_test`, and recalibrate
  the probe;
- a suggestion that was open when the probe stopped being trusted is closed
  at once, and if it had been notified a notice says not to add it;
- no automatic shock starts on a low ORP of such a probe.

`sensor.poolwise_<probe>_confidence` says why in its `unreliable` attribute:
`decalibrated`, `low_confidence` or `calibration_overdue`.

### Water test and balance

`poolwise.log_water_test` records a test of the water: `ph`,
`free_chlorine`, `total_alkalinity`, `calcium_hardness`, `cyanuric_acid`
and `tds`, all optional. The values are kept, with their date, in the
`number.poolwise_reference_*` entities, and the pH and chlorine also feed
the confidence of the probes, like `poolwise.reference_reading`. PoolWise
asks for a test every 14 days (*Water test reminder*).

A test is accepted with the pump stopped too. It is kept with its time and
counts at once for the suggestions and the Langelier index, and a newer test
replaces the one before. What checks a probe (the pH, and the free chlorine
for the ORP) is compared with the reading the probe has taken with flow in
the last 30 minutes; without one, with the next valid reading with flow, if
it comes within 3 hours and nothing was dosed or added by hand in between.
Otherwise that comparison is left out. The attributes `reference_comparison`
and `free_chlorine_comparison` of the confidence sensors say which:
`compared`, `pending`, `skipped_dose`, `skipped_no_reading` or
`skipped_no_ph`.

A test that checked nothing is never dropped in silence. The free chlorine
is only compared with the ORP when the pH is known too (of the same test,
or of a pH probe that can be relied on): logged alone with a pH probe that
is new or not trusted, the card says *The free chlorine is only compared
with the ORP probe if you also log the pH: this test does not count to
validate it*, and a notification says the same. So does a test that could
not be compared because product was added first, or because no valid
reading came in the three hours after it. `poolwise.log_water_test` returns
it when asked for an answer: `comparisons` for each reading that checks a
probe, and `notes` with what to do.

A test of the free chlorine also settles whether the pool needs chlorine:
with the kit at or above the recommended minimum no chlorine is suggested,
however low the ORP reads.

### Total alkalinity and its increaser

`sensor.poolwise_total_alkalinity` is the alkalinity PoolWise works with, in
ppm as calcium carbonate, and it always says where the figure comes from
(`source`): `measured`, the last test, or `estimated`, the last test plus
what the alkalinity increaser logged after it should have added. Its
attributes give the test and its date (`measured`, `measured_at`), what was
added since (`added_grams`, `added_ppm`, `added`, `last_added_at`), the range
(`minimum`, `target`, `maximum`), the `state` (`ok`, `low`, `high`,
`measure` or `waiting`) and `suggested_grams`.
`number.poolwise_reference_total_alkalinity` keeps only what was measured.

**Logging the increaser.** `poolwise.log_manual_dose` takes
`product: alkalinity_increaser` with `amount` in grams, and an optional
`time` for something added earlier. It is a product of its own, apart from
the pH increaser: both can be set up and logged. PoolWise keeps the last
amount, its time and the ppm it is worth, counts its cost (price and package
in kg, like the other products) and adds those ppm to the last test:

`ppm = grams × 100 / (label dose × volume in m³)`

where the label dose is the grams per 10 m³ that raise the alkalinity by
10 ppm (*Alkalinity increaser: dose of the label*, 168 by default, which is
pure sodium bicarbonate). In a 43.7 m³ pool, 1,300 g of a product whose
label says 200 g per 10 m³ are about +15 ppm: a test of 70 ppm becomes an
estimate of 85 ppm. A new test of the alkalinity replaces the estimate, and
an increaser logged with a time before the last test is not added to it.

The estimate is used for the suggested acid dose and the Langelier index,
both marked as estimated (`total_alkalinity_estimated`,
`total_alkalinity_measured`, `total_alkalinity_added`). It is never used to
learn the volume of the pool or the response to the acid, and the automatic
acid dose keeps working with the measured alkalinity alone.

**Its effect on the pH.** The alkalinity increaser raises the pH a little,
so it counts like the pH increaser: it ends the use of an older test of the
pH, the readings right after it are left out of the offset of the probe, the
pH increaser is only suggested again from what is measured a day later
(see *pH increaser* under *Tasks for you*), and it never triggers an
automatic dose.

**The suggestion.** With a test of the alkalinity of the last 30 days below
the minimum (80 ppm), `sensor.poolwise_manual_suggestion` says
`alkalinity_up` and a task appears in `todo.poolwise_tasks`, with the amount
that takes it towards the target (100 ppm), at most 15 ppm in one batch,
rounded to 10 g. At 70 ppm in 43.7 m³ with a label of 200 g per 10 m³ that
is 1,310 g. The steps come with it: dissolve it in a bucket of pool water;
with the pump running, pour it slowly in front of the return jets, never
into the skimmer; do not mix it with the acid or the chlorine (30 minutes
apart and at another point of the pool); log it and measure again after
24 hours. With the pump stopped the suggestion says to wait until it is
running, never to add it now. Completing the task logs the batch.

- **No test, no amount.** With no test of the alkalinity, or one older than
  *Total alkalinity: a test counts for*, PoolWise asks you to measure
  (`measure_alkalinity`) and never makes an amount up. That is a task for
  everybody; the notice is only sent where an alkalinity or the increaser
  has ever been logged, and not on top of the general reminder of the water
  test.
- **One batch, then a test.** After a batch nothing more is suggested until
  a new test made at least 24 hours later.
- **One thing at a time.** With the alkalinity and the pH both low, the
  alkalinity goes first and the pH increaser waits for the new test. The
  exception is a pH below *Raise the pH first below* (6.8), from a test or a
  probe that can be trusted: then the pH goes first. With a probe that is
  not trusted PoolWise asks you to measure the pH instead.
- **Above the maximum** (120 ppm) PoolWise only says so. It never suggests
  acid to lower the alkalinity.
- Each of these is notified once, like the other suggestions.

The status card shows the alkalinity once one has been logged, measured or
estimated with its date and what was added, and logs the increaser from
there with the suggested amount already filled in:

![Low alkalinity on the status card](docs/images/card-alkalinity.png)

![Estimated alkalinity on the status card](docs/images/card-alkalinity-estimated.png)

| Option (*Manual products*) | Default | |
|---|---|---|
| Alkalinity increaser: dose of the label | 168 g per 10 m³ | Grams that raise the alkalinity by 10 ppm in 10 m³ |
| Total alkalinity: minimum | 80 ppm | Below it the increaser is suggested |
| Total alkalinity: target | 100 ppm | Where a batch aims |
| Total alkalinity: maximum | 120 ppm | Above it PoolWise only informs |
| Total alkalinity: largest rise in one batch | 15 ppm | |
| Total alkalinity: a test counts for | 30 days | Older than this, PoolWise asks for a test |
| Raise the pH first below | 6.8 | With both low, the pH goes first below this value |
| Keep the pump on after adding by hand | 60 min | See below; 0 turns it off |

### The pump while a product added by hand mixes

When a product poured in by hand is logged with the pump running (acid,
liquid or granular chlorine, pH increaser or alkalinity increaser; not
tablets), the pump should stay on until it has mixed: *Keep the pump on
after adding by hand*, 60 minutes by default, counted from the time the
product was added. Logged late, with that time already over, nothing
happens. Several products in a row make one wait, until the latest end.

- **In cooperative mode** PoolWise asks SolarSplit for a hold (`manual_mix`)
  until that time, never beyond *Longest hold for a dose*, and releases it
  at the end. It lives beside the holds of the doses and the cleaning
  without replacing them. If SolarSplit grants less than the mixing time, or
  refuses, you are told once, with Boost offered; it is not asked again.
- **Without cooperative mode** PoolWise changes nothing: it tells you once
  that the pump may stop before the product has mixed, and offers Boost.
- **It never starts the pump.** With the pump stopped when the product is
  logged, the notice says the product is not being mixed and offers Boost.
  If the pump stops half-way the wait is over, and it is not taken up again
  when the pump starts.
- A safety stop always comes first, and after a restart the wait goes on
  only if the pump is running and the time is not over.

### Langelier index and the stabiliser

`sensor.poolwise_langelier_index` is the Langelier saturation index from the
pH, the water temperature, the alkalinity (measured or estimated, corrected
for the stabiliser),
the calcium hardness and the dissolved solids. The target is −0.3 to +0.3;
outside ±0.5 the water is `corrosive` or `scaling`, PoolWise says so once
and the `advice` attribute says what to move.

`sensor.poolwise_min_free_chlorine` is the free chlorine the stabiliser
asks for: 7.5 % of the cyanuric acid, at least 1 ppm. Above *Cyanuric acid
limit* (50 ppm) PoolWise warns, and stops suggesting stabilised chlorine.
The stabiliser is the last test plus what the tablets and granules logged
since then have added (`estimated_added`).

### Minimum recirculation, rain and frost

- With the *pump flow* set, the guaranteed hours never go below *Minimum
  turnovers a day* (1) full turnovers of the water (volume ÷ flow, rounded
  up to the half hour), whatever the temperature rule says (reason
  `turnover`). `sensor.poolwise_turnovers_today` follows them.
- After *Heavy rain from* (10 mm in a day, from the rain sensor of
  *Environment*) the day gets *Extra hours after heavy rain* (1) more
  (reason `rain`; in the Automatic mode they are part of the quality
  adjustment), and in cooperative mode PoolWise asks for a fresh pH and ORP
  reading.
- **Frost protection** (off by default; it needs the air temperature):
  below *Frost temperature* (3 °C) the pump runs, and it stops once the air
  is *Frost hysteresis* (1 °C) above it. In cooperative mode it is a run
  request with the reason `frost`, which SolarSplit runs whatever the price;
  without the protocol PoolWise switches the pump itself, like a boost.
  `binary_sensor.poolwise_frost_protection` is on meanwhile.

### Shock chlorination

`poolwise.shock`, or `button.poolwise_shock`, plans a shock: PoolWise waits
for the pH to be in range and for the night (`now: true` skips the wait for
the night), runs the pump and gives the chlorine dose by dose up to the
shock level for the stabiliser of the pool. It never goes over the daily
limit of chlorine unless the action is called with `confirm: true`.
`sensor.poolwise_shock` follows it and `button.poolwise_cancel_shock`
cancels it. With `switch.poolwise_automatic_shock` (off by default) PoolWise
plans one by itself, at most once a week, after heavy rain, a day with many
hours of bathers, a heat wave or an ORP that stays low for hours. A pool
with no chlorine pump gets the amount of granules to add instead.

### Filter and pump power

- **By hours.** `sensor.poolwise_filter_hours` counts the hours of pump
  since `button.poolwise_filter_cleaned` (or `poolwise.filter_cleaned`) was
  pressed; after *Clean the filter every* (40 h), or above the *Pressure
  limit* of an optional pressure sensor, `binary_sensor.poolwise_filter_needs_cleaning`
  turns on and PoolWise says so once.
- **By the power of the pump** (optional *Pump power* sensor, and *Mains
  voltage* to take the swings of the mains out). After a cleaning, the
  first stable minutes of the first runs give the power with a clean filter
  (`sensor.poolwise_pump_power_baseline`): ten minutes after the start-up
  has settled, never the mean of whole runs, which a filter that loads up
  fast has already pulled down, and never anything measured before the
  cleaning. The deviation (`sensor.poolwise_pump_power_deviation`) is known
  from that moment on: the last ten minutes while the pump runs, the end of
  the last run otherwise. A drop of 8 % kept over three runs, or for an hour
  within one run, is a clogging filter or basket; a rise of 12 % suggests a
  mechanical problem; noise of a few percent means nothing.
  `sensor.poolwise_filter_state` is `learning`, `ok`, `getting_dirty`,
  `clogged` or `no_flow`.
- **One baseline for each suction.** Skimmers, main drain, pool cleaner or
  a mix move different amounts of water, so each position has its own
  clean-filter power: see [Suction and pool cleaner](#suction-and-pool-cleaner).
  A change of position is never a dirty filter, and a position with no
  baseline yet says `learning` until the first stable minutes of its first
  run. A cleaning starts them all again: the position of now at once, the
  others at their next run.
- **How long the filter has left.** The trend is measured per hour of
  filtration, not per day of the calendar (`trend_percent_per_hour` of the
  filter sensor), from one point every half hour of pump.
  `sensor.poolwise_filter_saturation_hours` (*Filter: hours until
  saturated*) is how many more hours of filtration take the filter to the
  dirty threshold at that pace; unknown while there is no trend or the
  filter is not loading up.
- **Cleaned without telling.** A filter loads up, it never clears by
  itself. When the pump starts after a stop and its first stable minutes
  are more than 4 % over the end of the run before, with the same suction
  (*Cleaned filter: rise of the power that asks*; 0 to switch it off),
  PoolWise asks with a notification and the task *Have you cleaned the
  filter or the basket?*, which has three answers on the card (and
  `poolwise.answer_filter_question`; in the to-do list, done is the first
  and removing it the last):
  - *Filter washed*: `poolwise.filter_cleaned` is called with the time the
    pump started. The hours of the filter count from then, and the
    clean-filter power is the first stable minutes of the runs since, not of
    what comes after the answer.
  - *Only the basket*: noted apart (`basket_cleaned_at` of the filter
    sensor). The filter keeps its hours and its clean-filter power, and the
    trend starts again from there.
  - *No*: nothing changes.

  With no answer in 24 hours the question closes and nothing changes. It is
  not asked when the pool cleaner was blocked or taking air as the pump
  stopped: freeing it brings the power back, and that has its own task.

  <img src="docs/images/card-filter-question.png" alt="The task that asks whether the filter or the basket were cleaned" width="340">
- **No flow.** With the pump on, a power below 40 % of the baseline, or
  below 50 W, for three readings in a row after the start-up means the pump
  moves no water (closed valve, lost prime). PoolWise stops both peristaltic
  pumps at once, stops the filtration pump (a `safety_stop` to SolarSplit in
  cooperative mode, its own switch otherwise), sends an urgent notice and
  turns `binary_sensor.poolwise_safety_stop` on. Nothing starts the pump or
  a dose again until `button.poolwise_acknowledge_safety_stop` is pressed.
- **Switched on, and it never started.** A pump that draws under 15 W is not
  one that moves no water: it did not start (its own manual switch is off,
  or its circuit breaker tripped, and only the relay was switched on). The
  stop is the same, and it says so: the notice (one for each stop), the
  explanation and the card read *the pump was switched on and drew no
  power: check its manual switch or the circuit breaker*, and the sensor
  carries `detail` (`no_power` or `no_flow`), `power` and `since`. Until it
  is acknowledged the relay is switched off every time it is switched on;
  the card has the *Acknowledge* button in the warning itself. Once
  acknowledged, the warning goes by itself the first time the pump starts
  and draws as usual (`watching` until then); if it still draws nothing, it
  is a new stop and a new notice.

  <img src="docs/images/card-safety-stop.png" alt="The warning of a pump that was switched on and drew no power" width="340">

### Suction and pool cleaner

Where the pump takes its water from is chosen by hand with valves, and
PoolWise cannot see them: tell it with `select.poolwise_suction`
(*Skimmers*, *Main drain*, *Pool cleaner* or *Mixed*), the small chip next
to the pump on the status card, or `poolwise.set_suction`. It is remembered
across restarts, and *Usual suction* in the options is where it starts.

With the suction on a cleaner that is always connected (or mixed), the
power of the pump also tells about the cleaner, under *Suction and pool
cleaner* in the options:

- **Stuck, or its mouth blocked.** A fall of the power of more than 5 %
  within a few minutes that stays for 5 minutes is not the slow loading of
  a filter: you get a notice and the task *Check the pool cleaner: it looks
  stuck or its mouth is blocked*, with the steps (take it out, clear the
  blades and the mouth, empty the pump basket). When the power is back to
  its level the task closes by itself.
- **Taking air.** The power swinging by 10 % or more within 5 minutes is
  air in the line, a hose out of the water or loose: a notice and the task
  *The pool cleaner is taking air*, which closes when the power is steady.
- **Standing still.** A cleaner that stops moving without changing the flow
  does not show in the power. *Check with a camera that the cleaner moves*
  (off by default; it needs a camera that sees the floor and an AI task
  that accepts images) takes two images 10 minutes apart every 2 hours of
  pump and asks whether the cleaner has changed its place. Two answers of
  *no* in a row raise the same task; an answer of *yes* closes it. The
  images are deleted as soon as the answer comes and are never stored.

None of these stops the pump or the dosing: they only tell, and a notice is
not repeated while its task is open. `sensor.poolwise_pool_cleaner` is
`ok`, `stuck`, `air` or `not_watched`.

**Wind with leaves.** With a tree next to the pool, gusts well under a wind
episode are enough to fill the baskets. *Measured gusts sensor* (a sensor
of a weather station; empty by default) and *Wind with leaves: gusts*
(35 km/h, apart from the 60 km/h of a wind episode) are under *Weather
episodes* in the options. When the measured gusts go over the threshold,
with the pump running or stopped, the task *Check the baskets and the pool
cleaner* arrives once the wind is over, once a day at most, and with the
suction on the cleaner the filter is watched closer for the next 12 hours
(a drop kept for 20 minutes counts, instead of an hour). PoolWise learns
how much faster the filter loads up per hour of filtration after windy days
than after calm ones, and uses it for the hours the filter has left when
the forecast brings gusts over the threshold; the history is in the
diagnostics. Forecast gusts over the threshold add a low-level line to the
weather of the card: *Wind with leaves tomorrow: check the pool cleaner
afterwards*.

### A scale under the bottle

With a scale set for a bottle (*Products and bottles*), every dose is
checked against the weight: once half of it should be out, and again at the
end, the bottle must have lost the expected weight (volume × density) less
the *Scale tolerance* (50 %). If it has not, the peristaltic pump is
stopped, the dose is **not counted** (neither in the day nor in the
bottle), the hold is released, the product is blocked (status
`scale_unconfirmed`, `binary_sensor.poolwise_<product>_blocked` on) and a
notice says "air in the line or an empty bottle". `button.poolwise_<product>_resume`
clears it. With the *empty weight* of the bottle set, what is left in it
comes from the scale. Without a scale everything works as before.

### A dosing pump out of service

`switch.poolwise_acid_out_of_service` and
`switch.poolwise_chlorine_out_of_service` (off by default) set a dosing pump
aside while it is repaired, a tube that draws air for example. While one is
on, PoolWise never doses that product by itself, whatever its mode says, and
what it would have dosed is suggested by hand. The mode chosen is kept and
comes back when the switch is turned off; the setting survives a restart. A
dose asked for by hand (the *Dose* button or `poolwise.dose`) still goes
through, which is what priming the pump needs.

A pump also counts as not available, with the switch off, when its product
is blocked (two doses in a row with no effect, for one), when the scale did
not confirm its last dose, when its bottle is empty, when its mode is *off*
or *shadow*, or when the limit of the day is already used up. The attributes
`available` and `unavailable_reason` of `sensor.poolwise_acid_status` and
`sensor.poolwise_chlorine_status` say which.

### Chlorine by hand whenever the pool needs it

Whenever the water needs chlorine and PoolWise is not going to dose it by
itself, `sensor.poolwise_manual_suggestion` says how much to add by hand:

- **The water needs chlorine** when the ORP is under the low edge of its
  range, or when the free chlorine of the last water test is under the
  recommended minimum.
- **PoolWise will not dose it** when the chlorine pump is not available (see
  [above](#a-dosing-pump-out-of-service)) or there is none.
- **How much**: the free chlorine target (2 ppm, or the minimum for the
  stabiliser) less the free chlorine now, times the volume of the pool; see
  [Suggested chlorine dose](#suggested-chlorine-dose) for where the free
  chlorine comes from. It is given three ways, each with the product you
  configured: liquid chlorine in mL (the product of the bottle, with its
  concentration and density), granules in grams, and tablets for the floater
  to keep it up afterwards. Granules and tablets that are stabilised are left
  out above the cyanuric acid limit.
- **A high pH comes first.** With the pH above its range the chlorine does
  little and the ORP reads low, so the steps start with the pH: the acid dose
  of `sensor.poolwise_acid_suggested_dose` by hand when the acid pump is not
  available either, or a note that PoolWise is lowering it. The amount of
  chlorine is given all the same.
- **How to add it**: with the pump running, spread around the edge of the
  pool or in front of the returns; never mixed with the acid (at least
  30 minutes apart and at different points); nobody in the water until *Safe
  to swim* says so.

The state of the sensor is `liquid`, `granular`, `tablets`, `acid` or
`acid_then_chlorine`; its attributes hold the `suggestions` (product,
amount, unit, reason and steps of each), the `steps` in order, the `amount`
and `unit` of the main one and since when it stands. The notice goes to the
configured notify action once per incident (*Add 560 mL of liquid
chlorine…*), once it has stood for 10 minutes, with a reminder every 12 hours
while nothing changes; see [Notices](#notices). A notify action that is not
there yet or that fails is tried again after 30 seconds, 2 minutes and
10 minutes before the notice falls back to a persistent notification;
`notified_at` is set only once the notice has been delivered. The suggestion
closes
when you log the dose with `poolwise.log_manual_dose` (`product: chlorine`
with `volume` in mL, `granular` or `tablets`) or when the ORP is back in its
range; after a logged dose nothing is suggested for 4 hours, the time it
takes to mix. The amount shown does not flicker with the reading: it stays
until it changes by 10 % or what it is for changes. With the pH below its
range no **trichlor** tablets are proposed, not even to keep the chlorine
up, and the steps say why: they are acid and would lower it further
(dichlor is not held back by this). The card shows the amount and the
steps:

![Chlorine by hand on the status card](docs/images/card-by-hand.png)

An acid pump that failed (out of service, blocked, unconfirmed or with an
empty bottle) with the pH above its range gets the same treatment for the
acid alone.

### Notices

Every notice of PoolWise goes through one place, and nothing is said twice:

- **A stable key** for each notice (what it is, the product, the reason).
  It is sent again only when what it says really changes (another reason,
  or an amount more than 20 % away) or when its reminder is due (*Reminder
  of a notice that has not changed*, 12 h). What was sent is kept across
  restarts. Logging what you added answers its suggestion: a later one is
  new.
- **A suggestion waits** until it has stood for 10 minutes (*Time a
  suggestion must stand before it is sent*). One that is gone before says
  nothing.
- **A withdrawal** (*do not add what was suggested*) only for a suggestion
  with an amount that you were sent, once, after the same wait, and not at
  all if the same suggestion is back by then.
- **Four an hour** at most of the notices that are not critical (*Most
  notices an hour that are not critical*); the rest are sent together in one
  summary when the hour ends.
- **Quiet after a start**: for 15 minutes after Home Assistant starts or the
  integration is loaded again (*Quiet time after a start*), only critical
  notices go; those that still stand are sent afterwards, also those that
  were waiting when Home Assistant stopped. The quiet time always ends: it
  runs from the start of Home Assistant, or from the load of the
  integration when Home Assistant was already running.
- **Still true when its turn comes.** A notice that waited (for the quiet
  time, for the limit of the hour, in the summary) is checked before it is
  sent. A probe that is trusted again, a calibration that is no longer due
  or a task that was closed meanwhile is not announced: it is logged as
  `gone`.
- **Critical notices** skip the wait, the limit and the quiet time, and are not
  repeated for the same incident: a safety stop of the pump, an interlock
  alarm, a pH or ORP out of its alarm range, an empty bottle and a dosing
  pump that failed. A new incident is always sent; only one that flickers
  within 10 minutes is taken for the same.
- **Persistent notifications**, when no notify action is configured, have
  one id per key: a newer notice replaces the one before instead of piling
  up.

The diagnostic sensor `sensor.poolwise_notices` is the time of the last
notice sent, with the last ones sent (`sent`: key, time, title), those held
back or not sent and why (`suppressed`: `repeated`, `unstable`, `limit`,
`grace` or `gone`), those waiting (`pending`) and what will go in the
summary.

| Option (Environment and notifications) | Default | |
|---|---|---|
| Reminder of a notice that has not changed | 12 h | 0: what was said is never repeated |
| Time a suggestion must stand before it is sent | 10 min | Also the wait of a withdrawal |
| Most notices an hour that are not critical | 4 | 0: no limit |
| Quiet time after a start | 15 min | Critical notices are never held back |

### Chlorine added by hand

For pools with tablets in a floater or a skimmer, or granules at hand:

- `poolwise.log_manual_dose` also takes `product: tablets` (with `amount`,
  the number of tablets) and `product: granular` (`amount` in grams).
  `sensor.poolwise_tablets` shows the tablets in the floater and the days
  they have left; a notice comes a day before they run out, and
  `button.poolwise_tablets_removed` empties it.
- Tablets are also suggested as a slow supply when the liquid chlorine does
  not keep up (the daily limit reached, the bottle low or blocked, a heat
  wave, several days away), and granules for a shock in a pool with no
  chlorine pump.
- Trichlor and dichlor add stabiliser: the model counts it (about 0.6 and
  0.9 ppm of cyanuric acid per ppm of chlorine), calcium hypochlorite adds
  hardness, and above the cyanuric acid limit no stabilised granules or
  tablets are suggested.
- The days with chlorine added by hand are left out of the learned chlorine
  demand.

## Boost

`button.poolwise_boost` (or the `poolwise.boost` action) runs the pump now for
`number.poolwise_boost_duration` hours (2 by default). If the SolarSplit
*Manage* switch is configured it is turned off for the boost, and restored
when the boost ends or is cancelled. The boost survives a restart of Home
Assistant and counts as filtered hours.

A boost only starts when it is asked for: the button, the action, or a
manual dose asked with the pump stopped. After a restart PoolWise only goes
on with a boost that was running when Home Assistant stopped and whose end
has not come yet; one that was cancelled or had ended is never started
again, and one whose end came during the restart is closed (pump off and
*Manage* back).

Every start and end says why. `binary_sensor.poolwise_boost_active` has the
attributes `start_cause` (while a boost runs) and, for the last boost that
ended, `last_started_at`, `last_ended_at`, `last_start_cause` and
`last_end_cause`:

| Start cause | Meaning |
|-------------|---------|
| `button` | `button.poolwise_boost` was pressed (the card's *Boost* button presses it) |
| `action` | The `poolwise.boost` action was called |
| `manual_dose` | A manual dose was asked with the pump stopped |

| End cause | Meaning |
|-----------|---------|
| `ended` | Its time was up |
| `cancelled_button` | `button.poolwise_cancel_boost` was pressed |
| `cancelled_action` | The `poolwise.cancel_boost` action was called |
| `ended_while_stopped` | Its time was up while Home Assistant was stopped |

The same goes to the log at `info` level (`Boost started for 2.00 h (cause:
button)`, `Boost resumed after a restart...`, `Boost finished (cause:
ended...)`); set the level of `custom_components.poolwise.boost` to `info`
to see it. To know *who* pressed the button, the logbook of
`button.poolwise_boost` shows the user of each press.

### How a boost hands the control back

When a boost ends or is cancelled, PoolWise does not switch the pump off and
turn *Manage* back on in the same instant: a surplus manager that is put back
in charge while its load is just stopping can take that stop for somebody
switching the pump off by hand, and leave it alone for the rest of the day.
The hand-back is done in steps instead:

1. The pump is switched off.
2. PoolWise waits until the pump switch reports off and, if a *pump running*
   entity is configured, until it reports the pump stopped too. It waits at
   most 30 seconds: if the pump has not confirmed by then, a warning is
   logged and the hand-back goes on.
3. After a settling margin of 15 seconds, *Manage* is turned back on.
4. PoolWise checks that *Manage* is really on. If it is not (the order
   failed, or the switch does not exist yet right after a restart), it asks
   again after 5, 10, 30, 60 and 120 seconds and then every 5 minutes, and
   after the third attempt it notifies you. The hand-back stays pending, and
   saved, until *Manage* is seen on.

So the manager always gets the pump back already stopped and settled,
whichever manager it is. **Expect *Manage* to come back on 15 to 20 seconds
after the boost ends or is cancelled, not in the same instant**: in between
it is off on purpose. While the hand-back is pending:

- `binary_sensor.poolwise_boost_active` is already off and carries the
  attributes `handback_pending`, `handback_phase` (`waiting_pump_off`,
  `settling` or `restoring`) and `handback_since`;
  `sensor.poolwise_filtration_status` has `handback_pending` too.
- A new boost cancels the hand-back: *Manage* stays off and is restored when
  that boost ends. Several boosts in a row always end with *Manage* as it
  was before the first one.
- A restart of Home Assistant does not lose it: the pending hand-back is
  saved and resumed at start-up, so *Manage* is never left off.

*Manage* is only restored if it was on when the boost started; a boost that
did not turn it off does not touch it. Each step is written to the log at
`info` level.

To start or cancel a boost from a push button (Zigbee, Z-Wave, Shelly, a
remote...), import the blueprint:

[![Import the blueprint](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fhorizonteroot%2Fha-poolwise%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fpoolwise%2Fboost_from_button.yaml)

## Bottles

The volume used comes from the increments of the cumulative counter of each
peristaltic pump. That counter is not always monotonic:

- When the controller restarts it goes back to about zero; what it shows
  afterwards was dosed after the restart and is counted.
- Some controllers move it to an arbitrary lower value when a dose starts in
  another mode (seen on a real doser: 800.0 mL, then 729.65 mL and growing
  14.3 mL every 10 seconds). That is not a restart. A drop only counts as one
  when the new value is small enough to have been dosed since the last
  reading: the highest flow of the pump (105 mL/min by default) times the
  time elapsed, with a margin. Otherwise the new value becomes the base and
  nothing is added for the jump.
- Whatever the counter says, the volume counted is capped by the time the
  peristaltic pump was really running (its pump state) times its highest
  flow; anything above is cut and logged.

Every jump is logged with the previous value, the new one and the decision,
and the last ten are in the attribute `counter_jumps` of
`sensor.poolwise_<product>_remaining`, next to the real flow rate of the pump
learned from its doses (`flow_rate`, `flow_rate_max`), which bounds what a
restarted counter can show. `poolwise.adjust_bottle` (`product` and either
`consumed` or `remaining`, in mL, L or kg with `unit`) corrects what the
bottle holds without touching the statistics or anything learned.

**Priming a pump.** After new tubes or a new bottle the peristaltic pump
has to fill its tubes. Take its outlet out of the injector, put it in a
container and press *Prime* on the bottle of the card (or call
`poolwise.prime`): the card asks to confirm where the outlet is, and the
pump then runs for 50 mL (*Priming: volume of a run*; `volume` in the
action), 3 minutes at most (*Priming: longest run*).

```yaml
action: poolwise.prime
data:
  product: chlorine
  volume: 50        # optional
  confirm: true     # the outlet is out of the injector, in a container
```

While it lasts the interlock lets that pump, and only that one, run with
the filtration pump stopped. The other pump is covered as always, and so is
this one as soon as the run ends, is cut at its longest time or is stopped
(*Stop* on the card, `poolwise.cancel_prime`). The explanation says *Priming the chlorine pump:
50 mL, outlet in a container*. What the pump moves is not a dose: it is
not in the statistics, in what is learned or in the daily limit, and it is
not taken from the bottle. Afterwards, what you throw away comes off the
bottle with `poolwise.adjust_bottle` and `wasted` (mL), and what you pour
into the pool is logged with `poolwise.log_manual_dose`.

| | |
| --- | --- |
| <img src="docs/images/card-prime-ask.png" alt="The card asks where the outlet is before priming" width="340"> | <img src="docs/images/card-priming.png" alt="The chlorine pump being primed" width="340"> |

**Bottles sold by weight.** Carboys are usually labelled in kilograms, so
the size of a bottle is entered in kg or in L (23 kg by default) and
kilograms are converted with the density of the product: 23 kg are 19.2 L of
sodium hypochlorite at 1.20 g/mL, 20.9 L of a pH reducer at 1.10 and 19.8 L
of hydrochloric acid at 1.16. The sensors stay in litres and carry the
weight in their attributes (`capacity_kg`, `remaining_kg`, `density`), and
the card shows both. `poolwise.new_bottle` and `poolwise.adjust_bottle`
take mL, L or kg.

Each bottle has its remaining volume and level, its usual daily consumption
(14 days), the days it will last and a *Bottle low* sensor (10 % or 7 days,
configurable). The days left only raise the warning with at least 7 days of
history (configurable), the usual consumption leaves out manual doses and
clips a day far above the usual one, and the sensor says why it is on in its
attributes (`reason`: `percent` or `days`, `threshold`, `value`), as does the
notification (*about 6 days left at the current rate*). A warning is sent
once when a bottle gets low and once when it is empty. Press *New bottle*
after replacing one.

| Option (Products and bottles) | Default | Meaning |
| --- | --- | --- |
| Size of the pH-minus / chlorine bottle, and its unit | 23 kg | What a full bottle holds, in kg or L as on its label |
| Highest flow of the acid / chlorine pump | 105 mL/min | The most the pump can deliver; bounds what the counter can have dosed |
| History before warning by days | 7 days | Until then the bottle only warns by percentage |

## Weather episodes

PoolWise looks ahead for heavy rain, thunderstorms, mud rain (Saharan dust
that comes down with the rain), strong wind, heat and frost, and changes its
plan before, during and after each one. What only a person can do arrives as
a task. All of it is optional and set in *Options → Weather episodes*; the
whole story is in [Weather episodes and the cleaning mode](docs/weather.md).

- **Sources**, each on its own and none of them required: the forecast of
  the weather entity, official warnings from one or more entities (for
  example MeteoAlarm) and from AEMET OpenData with your own key, and the dust
  forecast of Open-Meteo Air Quality (CAMS), which needs no key. One that
  fails is left out and shown in the diagnostics, with one line in the log.
- **`sensor.poolwise_weather_risk`** (`none`, `low`, `medium`, `high`) lists
  every episode with its reason and its plan, the next episode, the
  warnings in force and the state of the sources.
  **`binary_sensor.poolwise_weather_alert`** is on while an official warning
  is in force. The status card shows it all in its *Weather* section, one
  line that opens the detail: *Mud rain: tomorrow 14:00–20:00 · plan
  adjusted (+1 h of filtration)*. The episodes are in the maintenance
  calendar too.
- **The AEMET key** is a password field, never shown again and never
  logged. It expires: PoolWise reads the date from the key, asks you to
  renew it 14 days before (a task and one notification) and, once it has
  expired or AEMET refuses it, raises a repair and leaves AEMET alone until
  the key changes. How to get the key and the zone is in
  [the weather document](docs/weather.md#the-aemet-key-and-the-warning-zone).
- **Before**: the chlorine setpoint goes towards the top of its range (with a
  trusted ORP probe), and you are asked to clean a filter that is close to
  due. **During**: nothing is dosed while it rains, and a thunderstorm stops
  the pump and the dosing until it is over. **After**: more filtration hours
  inside the energy policy, *Empty the skimmer baskets*, a check with the kit
  after the worst ones, and after mud rain *Vacuum the pool* and a closer
  watch of the pH.
- What each episode did to the water is measured and sizes the next
  adjustments.

## Cost

PoolWise keeps the water in its best state first and, among the ways of
doing so, chooses the cheapest. Cost never lowers quality. All of it is
optional, set in *Options → Cost* and in the price numbers of the device;
the whole story is in [Cost](docs/cost.md).

- **Prices**: a sensor or a fixed price for the electricity you buy and for
  your surplus (sensors with `price_00h` … `price_23h` give the whole day),
  and a price and a package size for each product. The solar energy the
  pump uses is valued at the surplus price.
- **What it costs**: `sensor.poolwise_cost_today`, `…_cost_month` and
  `…_cost_year`, with electricity and product apart, the energy of the pump
  and its solar share, and the mean daily cost. Every automatic dose, every
  product logged by hand and every task marked as done is counted.
- **Cheapest hours**: the guaranteed hours never go down; those the sun
  does not cover go in the cheapest hours before the deadline. SolarSplit
  places them when it runs the pump (the protocol is unchanged); without
  it, `sensor.poolwise_cheapest_hours` and
  `binary_sensor.poolwise_cheap_hour` give the plan to whoever runs it.
- **By hand**: the cost of each alternative for the same chlorine, with the
  cheapest marked.
- **Hours against chlorine**: once there is enough data, more hours when
  they cost less than the chlorine they save; never fewer than the water
  needs.

## Cleaning mode

A guided cleaning for a manual vacuum on its own suction line and a filter
with a multiport valve, started from the status card, the buttons or
`poolwise.start_cleaning`:

- **Vacuum**: you set the valves, the pump is kept running for *Time to
  vacuum* (3 h, renewable) and nothing is dosed. A drop of the pump power
  like the one of a dirty filter tells you it is time to backwash.
- **Vacuum to waste**: the same with the multiport valve on waste.
- **Backwash and rinse**: the pump is stopped before every move of the
  multiport valve and waits for you; it runs for *Backwash time* (120 s) and
  *Rinse time* (30 s) and stops by itself. It is logged as a clean filter.

With the [suction](#suction-and-pool-cleaner) already on a pool cleaner
that is always connected, the vacuum steps ask for no valves (only the
multiport valve, when vacuuming to waste), and the task after mud rain is
*Check that the pool cleaner covers the floor*. The guided backwash is the
same, and when it ends the baseline of the position of now starts again and
the others are learned again at their next run.

After mud rain the vacuum is asked for again every day until you say the
floor is clean. See [Weather episodes and the cleaning
mode](docs/weather.md#cleaning-mode).

## Entities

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
| `sensor.poolwise_pool_volume`, `_water_surface`, `_mean_depth`, `_learned_volume` | See [Pool geometry](#pool-geometry) |
| `sensor.poolwise_turnover_time`, `_turnovers_today` | With a pump flow |
| `sensor.poolwise_air_temperature`, `_irradiance`, `_uv_index`, `_irradiation_today`, `_forecast_24h`, `_evaporation`, `select.poolwise_environment_mode` | See [Environment](#environment) |
| `binary_sensor.poolwise_ph_alarm`, `binary_sensor.poolwise_orp_alarm` | Out of the alarm range |
| `sensor.poolwise_chlorine_suggested_dose` | Chlorine that takes the free chlorine to its target; see [Suggested chlorine dose](#suggested-chlorine-dose) |
| `sensor.poolwise_acid_response`, `sensor.poolwise_chlorine_response` | Learned response to the doses, with the learned and the configured ratio in its attributes; see [Dose ratio](#dose-ratio) |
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
| `todo.poolwise_tasks`, `sensor.poolwise_open_tasks` | What PoolWise needs you to do; see [Tasks for you](#tasks-for-you) |
| `calendar.poolwise_maintenance` | What is coming: calibrations, end of life, filter, bottles, tablets, checks |
| `number.poolwise_reference_ph`, `_reference_orp`, `_reference_free_chlorine`, `_reference_total_alkalinity`, `_reference_cyanuric_acid` | Readings of a test kit or photometer |
| `select.poolwise_filtration_mode` | Automatic (default), automatic (shadow), basic or manual |
| `number.poolwise_forced_hours`, `select.poolwise_forced_duration`, `number.poolwise_forced_days`, `switch.poolwise_manual_quality_extras` | The [manual mode](#manual-mode) |
| `sensor.poolwise_smart_hours` | Base hours the model learned for today's water |
| `sensor.poolwise_model_confidence` | Confidence in the model; the learned parameters in its attributes (diagnostic) |
| `sensor.poolwise_water_temperature_forecast`, `sensor.poolwise_tomorrow_hours` | Water temperature and guaranteed hours expected tomorrow |
| `sensor.poolwise_ph_drift`, `sensor.poolwise_chlorine_demand` | Learned drift of the pH and demand of chlorine (diagnostic) |
| `button.poolwise_reset_learning` | Forget everything learned |
| `sensor.poolwise_coordination` | Session with SolarSplit: `independent`, `proposed`, `cooperative` or `degraded`; the requests, the refusals and the plan in its attributes (diagnostic) |
| `select.poolwise_energy_policy` | Automatic, quality first or saving; see [Cooperative mode](#cooperative-mode) |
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
| `sensor.poolwise_pool_cleaner` | The cleaner on the suction: fine, stuck or blocked, taking air, or not watched; see [Suction and pool cleaner](#suction-and-pool-cleaner) |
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

## Actions

| Action | Description |
|--------|-------------|
| `poolwise.boost` | Start a boost (`duration` in hours, optional) |
| `poolwise.cancel_boost` | End the boost in progress |
| `poolwise.set_filtration_hours` | Force the filtration hours: the manual mode (`hours`, optional `duration`: `until_changed`, `today` or `days`, optional `days`) |
| `poolwise.resume_auto` | Leave the manual mode for the mode in use before it |
| `poolwise.new_bottle` | A new bottle was fitted (`product`, optional `consumed` with its `unit`: `ml`, `l` or `kg`, optional `manufactured` date) |
| `poolwise.dose` | Safe manual dose (`product`; `volume` in mL or `use_suggested`, optional `half` and `duration_min`): starts a boost if the pump is stopped, waits for flow, respects the limits |
| `poolwise.log_manual_dose` | Log a dose poured by hand (`product`: `acid` or `chlorine` with `volume`, `tablets`, `granular`, `ph_increaser` or `alkalinity_increaser` with `amount`, which for the pH increaser is grams of a powder or millilitres of the liquid one and for the alkalinity increaser grams; optional `time`) |
| `poolwise.log_water_test` | A test of the water (`ph`, `free_chlorine`, `total_alkalinity`, `calcium_hardness`, `cyanuric_acid`, `tds`; all optional; `source`: `kit`, the default, or `photo`; `doubtful`: the photo was not a good one); returns, when asked, whether each reading could check its probe (`comparisons`, `notes`) |
| `poolwise.analyze_kit_photo` | Read the pH and the free chlorine from a photo of the test kit (`entity_id` of an image or camera, or `media`; optional `positions`); returns the reading |
| `poolwise.shock` | Plan a shock chlorination (optional `now`, and `confirm` to go over the daily limit) |
| `poolwise.tablets_removed`, `poolwise.filter_cleaned` | The floater was emptied; the filter was cleaned (optional `at`: when, if not now) |
| `poolwise.answer_filter_question` | Answer *Have you cleaned the filter or the basket?* (`answer`: `filter_washed`, `basket_only` or `no`) |
| `poolwise.adjust_bottle` | Correct what a bottle holds (`product`, `consumed` or `remaining` with its `unit`: `ml`, `l` or `kg`; `wasted`: millilitres thrown away, taken off the bottle and off nothing else; `unconfirmed`: `refund` or `keep` the doses counted without effect) |
| `poolwise.prime`, `poolwise.cancel_prime` | Prime a peristaltic pump with its outlet in a container (`product`, optional `volume`, `confirm`); stop it |
| `poolwise.reference_reading` | Readings of a test kit or photometer (`ph`, `orp`, `free_chlorine`, `total_alkalinity`, `cyanuric_acid`) |
| `poolwise.log_calibration` | A probe was calibrated (`probe`, optional `kind`: `single`, `mid`, `low`, `high`, `two_point`, `three_point`, `manual` or `clear`) |
| `poolwise.new_probe` | A new probe was fitted (`probe`, optional `probe_type` and `model`) |
| `poolwise.calibrate_probe` | Start the calibration assistant (`probe`, optional `mode`: `calibrate` or `check`, optional `points`) |
| `poolwise.calibration_next`, `poolwise.calibration_wait`, `poolwise.calibration_cancel` | Next step of the assistant (the probe is in the solution, or set the point anyway on a reading that still drifts); keep waiting for that reading; stop it |
| `poolwise.reassess_probe` | Work the health of a probe out again from its last calibration (`probe`), or set it by hand (`health` and `reason`) |
| `poolwise.set_flow_offset` | How a probe is corrected for the pump (`probe`, optional `mode`: `off`, `auto` or `manual`, `value` for manual, `relearn` to drop the samples and learn again from the history); returns the model when a response is asked for |
| `poolwise.set_probe_info` | Write down what is known of a probe without resetting it (`probe`, optional `model`, `lot`, `manufactured`, `notes`) |
| `poolwise.start_cleaning` | Start the cleaning mode (`mode`: `vacuum`, the default, `vacuum_to_waste` or `backwash`) |
| `poolwise.cleaning_next`, `poolwise.stop_cleaning` | The step is done (or more time to vacuum); end the cleaning (optional `floor_clean`) |
| `poolwise.set_suction` | Say where the pump takes its water from after moving the valves (`position`: `skimmers`, `main_drain`, `cleaner` or `mixed`) |
| `poolwise.report_mud_rain` | Confirm or discard a mud rain (`happened`, yes by default) |
| `poolwise.reset_learning` | Forget what was learned (optional `models`: `thermal`, `ph`, `chlorine`, `filtration`, `acid_response`, `chlorine_response`, all of them when empty; optional `import_history`) |
| `poolwise.discard_doses` | Mark the doses of a period as never given (`product`, optional `start` and `end`; `include_manual` for the ones logged by hand too): out of the statistics and of the learning, not of the bottle |

## Documentation

- [Design](docs/design.md): the architecture, one evaluation step by step
  and the pool model.
- [Safety](docs/safety.md): the interlock, the hard limits and the local
  interlock to add in the firmware of the controller.
- [Volume, acid demand and irradiance](docs/chemistry.md): the formulas, their
  references and the checks against known figures.
- [Using PoolWise with SolarSplit](docs/solarsplit.md): what goes in each
  field of the load, the cooperative mode, living with TankWise, and using
  PoolWise without SolarSplit.
- [SolarSplit coordination protocol](docs/coordination-protocol.md): the
  messages PoolWise and SolarSplit exchange in cooperative mode (the same
  document as in SolarSplit and TankWise).
- [Probes](docs/probes.md): life, calibration, the five tests and the
  confidence, the calibration assistant, health, validation and checks on
  demand.
- [Weather episodes and the cleaning mode](docs/weather.md): the sources
  and which of them work today, what counts as an episode, what changes in
  the plan, and the guided vacuum, backwash and rinse.
- [Cost](docs/cost.md): the prices, what is counted, the cheapest hours,
  the cheapest alternative by hand and the balance of hours and chlorine.
- [Migrating from automations and helpers](docs/migration.md): shadow,
  comparison and activation, step by step.
- [Changelog](CHANGELOG.md).

## Development

```bash
uv venv --python 3.14 .venv
uv pip install --python .venv/bin/python -r requirements_test.txt
.venv/bin/pytest
.venv/bin/ruff check .
```

The cards are built with `cd frontend && npm ci && npm run build` (see
[frontend/README.md](frontend/README.md)); the `Frontend` workflow fails when
the committed bundle does not match its sources, when it is not valid ES2019
or when the cards do not load in Chromium 80.

The models in `custom_components/poolwise/model/` are pure Python and do not
import Home Assistant. Every user-facing text lives in `tools/texts.py`, in
English and Spanish; run `.venv/bin/python -m tools.build_translations` after
changing it.
