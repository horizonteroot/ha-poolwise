# Configuration

The steps of the configuration: the pump, the dosing controller, the pool
and what surrounds it.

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
[Pools without dosing pumps](dosing.md#pools-without-dosing-pumps).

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
factor of the [automatic filtration hours](filtration.md#automatic-hours): what was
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
