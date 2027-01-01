# Dosing

The suggested doses, the closed loop of each product and the bottles.

## Suggested acid dose

`sensor.poolwise_acid_suggested_dose` says how much pH-minus product takes the
pool from its current valid pH to the setpoint. It is worked out from the
carbonate equilibrium of the water (total alkalinity, water temperature and
cyanuric acid), not from a rule of thumb; the formulas, their references and
the checks against known figures are in
[Volume, acid demand and irradiance](chemistry.md).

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
[chemistry](chemistry.md#commercial-ph-reducers)): with the typical rule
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
([chemistry](chemistry.md#chlorine-dose)) and the sensor shows the
strength it assumes now (`concentration_now`).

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

<img src="images/card-reading-settling.png" alt="The pH is still settling after the pump start; the ORP already counts" width="340">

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

<img src="images/card-flow-offset.png" alt="Corrected pH and ORP, with the reading of the probe and the correction under each" width="340"> <img src="images/card-flow-offset-estimated.png" alt="The pump just started: the value of before is held and marked as estimated" width="340">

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
([details and an example](solarsplit.md#the-urgency-never-asks-for-hours-that-cannot-be-done)).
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
[chemistry](chemistry.md#learned-dose-ratio).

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
[Safety](safety.md), together with the local interlock you should still
add to the firmware of the controller.

**Warnings**, sent once each: pH or ORP out of its alarm range for 30 minutes,
daily limit reached, product blocked, a dose stopped by the interlock, and a
peristaltic pump that does not stop.

**Manual doses.** `poolwise.dose` gives a dose safely:

- `volume` in mL, or `use_suggested: true` to give what PoolWise suggests
  (half of it unless `half: false`), cut to the maximum dose and to what is
  left of the daily limit; `duration_min` optionally fixes how long it takes.
- If the filtration pump is stopped it starts a [boost](filtration.md#boost) long enough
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
| <img src="images/card-prime-ask.png" alt="The card asks where the outlet is before priming" width="340"> | <img src="images/card-priming.png" alt="The chlorine pump being primed" width="340"> |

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
