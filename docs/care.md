# Pool care and tasks

What PoolWise asks of you and the good practice around the water.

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
  [Weather episodes](weather.md)).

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

A probe with low confidence (see [Probes](probes.md)) has a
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

![Low alkalinity on the status card](images/card-alkalinity.png)

![Estimated alkalinity on the status card](images/card-alkalinity-estimated.png)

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

  <img src="images/card-filter-question.png" alt="The task that asks whether the filter or the basket were cleaned" width="340">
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

  <img src="images/card-safety-stop.png" alt="The warning of a pump that was switched on and drew no power" width="340">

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
  [Suggested chlorine dose](dosing.md#suggested-chlorine-dose) for where the free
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

![Chlorine by hand on the status card](images/card-by-hand.png)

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
