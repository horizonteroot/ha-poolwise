# Cost

PoolWise has two goals, in this order: the water always in its best state,
and the lowest cost of keeping it there. The order of what rules does not
change: safety, then hot water (SolarSplit and TankWise go first), then the
quality of the water, then cost. **Cost never lowers quality**: the
guaranteed hours, the minimum recirculation, the frost protection, the
storm stop and the limits of the dosing are what they were. Among the ways
of keeping the water well, PoolWise chooses the cheapest.

Everything here is optional and set in *Options → Cost* and in the price
numbers of the device. With no prices nothing changes and the cost sensors
have no value.

## The prices

### Electricity

| Option | Default | Meaning |
| --- | --- | --- |
| *Electricity price sensor* | none | What a kWh from the grid costs, in your currency per kWh |
| *Fixed electricity price* | none | Used with no sensor, or while it has no value |
| *Surplus price sensor* | none | What a kWh of solar surplus is paid at |
| *Fixed surplus price* | none | Used with no sensor, or while it has no value |
| *Grid power sensor* | none | Power at the meter: positive bought, negative exported |
| *Nominal pump power* | none | Used with no pump power sensor, or while it has no value |
| *Balance hours and chlorine* | on | See [Hours against chlorine](#hours-against-chlorine) |

A price sensor that has the attributes `price_00h` … `price_23h` (the
ESIOS/PVPC sensors do) gives the price of every hour of the day; any other
sensor gives the price of now, taken as the price of the rest of the day.
When the form is opened for the first time, `sensor.pvpc` and
`sensor.esios_injection_price` are suggested if they exist; nothing is
fixed in the code.

**Solar energy is not free.** What the pump takes from the sun is valued
at the surplus price: it is what you no longer earn by exporting it. With
no surplus price it counts as zero.

How the energy of the pump is split between grid and sun, in order:

1. With a **grid power sensor**: while you export with the pump running,
   all of it is solar; while you buy less than the pump takes, what you buy
   is grid and the rest is solar; while you buy more, all of it is grid.
2. Without it, in **cooperative mode**: what SolarSplit says about the
   pump. Running because of the surplus is solar; a grid fill, a run
   PoolWise asked for, a hold, a safety stop or a manual run is grid.
3. Without either, all of it counts as bought.

### Products

Each product has two numbers on the device, in the configuration category:

| Number | Default | Unit |
| --- | --- | --- |
| `number.poolwise_acid_price`, `number.poolwise_chlorine_price` | none | your currency per bottle |
| `number.poolwise_acid_package`, `number.poolwise_chlorine_package` | the size of the bottle in use | L |
| `number.poolwise_granular_price` | none | your currency per tub |
| `number.poolwise_granular_package` | 5 | kg |
| `number.poolwise_tablets_price` | none | your currency per tub |
| `number.poolwise_tablets_package` | 25 | tablets |
| `number.poolwise_ph_increaser_price` | none | your currency per tub |
| `number.poolwise_ph_increaser_package` | 5 | kg, or L with the liquid increaser |
| `number.poolwise_alkalinity_increaser_price` | none | your currency per tub |
| `number.poolwise_alkalinity_increaser_package` | 5 | kg |

With the liquid pH increaser its price is per litre; a size already set
keeps its number when the type changes. Their attributes give the price
per unit (per litre, per kilogram or per tablet) and where the price comes from. Instead of the price number you
can choose, in the options, an entity of yours with the price of the
package (*Price sensor: …*); it wins over the number while it has a value.

## What is counted

- **Electricity**: the energy of the pump (its power sensor, or the nominal
  power while it runs) at the price of each moment, grid and sun apart.
- **Product**: every dose of a dosing pump (the volume really dosed; with a
  scale under the bottle, what the scale says left it, and the doses are
  then not counted twice), every product logged with
  `poolwise.log_manual_dose` and every task to add a product marked as
  done, each at its price per unit.

| Entity | What it is |
| --- | --- |
| `sensor.poolwise_cost_today` | Cost of today; attributes: electricity (grid and solar apart), product, cost and amount by product, energy, solar share, prices now, the month so far, the daily average and the prices per unit |
| `sensor.poolwise_cost_month`, `sensor.poolwise_cost_year` | Cost of the month and of the year, with the same breakdown |
| `sensor.poolwise_electricity_cost_today`, `sensor.poolwise_product_cost_today` | The two parts of today |
| `sensor.poolwise_pump_energy_today` | Energy of the pump today, in kWh |
| `sensor.poolwise_pump_solar_share` | Share of that energy that came from the sun |
| `sensor.poolwise_cost_daily_average` | Mean daily cost of the last 30 days |
| `sensor.poolwise_cheapest_hours` | When the next cheap period starts; attributes with the plan |
| `binary_sensor.poolwise_cheap_hour` | On during an hour of that plan |
| `sensor.poolwise_hours_chlorine_balance` | What has been learned about hours and chlorine (diagnostic) |

The cost and energy sensors have long-term statistics. The amounts are in
the currency of Home Assistant; the attribute `cost_eur` of the suggestions
keeps that name whatever the currency. The diagnostics carry the whole
breakdown.

## The cheapest way, with the same quality

### Filtration

The guaranteed hours never go down. The hours the sun is not expected to
cover go in the cheapest hours before the deadline, by the prices of the
day, and the explanation says which: *The 2 h the sun is not expected to
cover go in the cheapest hours before the deadline: 03:00–05:00, at 0.09
EUR/kWh on average.*

Who places those hours depends on who runs the pump:

- **With SolarSplit** (cooperative mode), SolarSplit runs the pump and
  places the grid hours; PoolWise asks for them with the policy `cheapest`
  as before. The coordination protocol is unchanged. PoolWise shows the
  plan SolarSplit sends, prices it with its own forecast and counts what it
  costs.
- **Without SolarSplit**, PoolWise never switches the pump for filtration.
  It works out the cheapest hours itself and publishes them in
  `sensor.poolwise_cheapest_hours` and `binary_sensor.poolwise_cheap_hour`,
  for the automation or the timer that runs the pump.

The energy policy (*automatic*, *quality first* or *saving*) rules as
before: it decides whether PoolWise may ask for pump runs of its own and
when the water may take hours from the grid beyond the cheapest ones. Cost
changes neither.

### Dosing

Doses go with the pump already running for the filtration. PoolWise does
not ask for the pump only to dose unless the water needs it; when it does
and the reading is not far out of range, the run waits for a cheaper hour
if one comes within three hours. An urgent correction, and the evening
run, do not wait. The learned best times of day are kept.

### By hand

A suggestion to add chlorine by hand that has an alternative (liquid or
granular, for the same rise of the chlorine) carries the cost of each one
(`cost_eur`), and the cheapest is marked in the text, in the attributes
(`cheapest`) and on the card. The tablets that follow keep the chlorine up
afterwards: they have their cost but are not compared. The pH increaser
and the acid have their cost too.

### Shock

An automatic shock is still planned only when the water asks for it. Its
estimated cost is in the explanation and in the attribute `estimated_cost`
of `sensor.poolwise_shock`.

### Hours against chlorine

Every day PoolWise keeps the hours filtered, the chlorine dosed, the
temperature of the water and the UV. With at least 30 days, and days that
differ enough in their hours, it works out how much chlorine an hour more
of filtration saves. When that chlorine costs more than the hour, it adds
hours to the automatic hours of the day: at most 2 h, never past the
maximum hours and never past the most hours it has seen. It **only adds
hours**; it never takes any from what the water needs. Without enough
data, or with data too noisy to tell, it only records.
`sensor.poolwise_hours_chlorine_balance` says where it stands (*Not enough
data*, *Learning*, *Learned*) with what it learned, its confidence and
what it chose today. *Balance hours and chlorine* turns it off.

## The forecast at startup

Not about cost, but fixed in the same version: after a restart the first
forecast is asked for once Home Assistant has started and the weather
entity exists. A query that fails is tried again after 30 seconds, 2
minutes and 10 minutes instead of an hour later, with a single warning in
the log if all of them fail.
