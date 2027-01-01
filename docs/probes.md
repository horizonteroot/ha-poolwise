# Probes

A pH or ORP probe is a consumable: it ages, it drifts and one day it dies.
A dosing loop that trusts a wrong reading doses wrongly, so PoolWise follows
each probe and stops dosing on one it cannot trust.

## Day to day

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
   [Water test and balance](care.md#water-test-and-balance)). The free chlorine of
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
[Probes that are not trusted](care.md#probes-that-are-not-trusted).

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

## Life and recalibration

Set the type and the installation date of each probe in *Configure →
Probes*. The typical figures come from the type and can be overridden:

| Probe | Type | Life | Recalibrate every |
| --- | --- | --- | --- |
| pH | Atlas Scientific consumer | 15 months | 12 months |
| pH | Atlas Scientific lab | 30 months | 12 months |
| pH | Atlas Scientific industrial | 48 months | 12 months |
| ORP | Atlas Scientific consumer | 15 months | 3 months |
| ORP | Atlas Scientific lab | 24 months | 12 months |
| ORP | Atlas Scientific industrial | 48 months | 12 months |
| either | Other | 18 months | 6 months |

`sensor.poolwise_ph_probe_age`, `_probe_life` and `_calibration_due` (and the
same for `orp`) follow them. A warning is sent 14 days (configurable) before
a recalibration is due and before the typical life ends; each warning is
sent once. An overdue calibration or a probe past its life is a warning
in the confidence.

Press `button.poolwise_ph_new_probe` (or call `poolwise.new_probe`) when you
fit a new probe: its age, calibrations and tests start again.

## Calibrations

Choose the calibration buttons of your controller in *Configure → Dosing
controller*. A button entity holds the time it was last pressed, so PoolWise
sees each press and logs the calibration by itself:

| In the name of the button | Logged as |
| --- | --- |
| `clear` | Calibration cleared |
| `4`, `low` | Low point (pH 4) |
| `7`, `mid` | Mid point (pH 7) |
| `10`, `high` | High point (pH 10) |
| `verify`, `status`, `read` | Nothing (it calibrates nothing) |
| any other, or any ORP button | Single point |

A calibration done any other way is logged with `poolwise.log_calibration`.
A calibration clears the reference, secondary and model tests (what was
measured before no longer describes the probe) and resumes a blocked product.
A **cleared** calibration makes the confidence low until the probe is
calibrated again.

With an Atlas Scientific EZO pH circuit, calibrate the mid point first: it
clears the other points.

## The five tests

Each test is `ok`, `warn`, `fail` or `unknown`; they are the attributes of
`sensor.poolwise_ph_confidence` and `sensor.poolwise_orp_confidence`.

### 1. Reference reading

Measure the water with a test kit or a photometer and enter the value in
`number.poolwise_reference_ph` or `number.poolwise_reference_orp`, or call
`poolwise.reference_reading` or `poolwise.log_water_test`. It is compared
with the last reading the probe took with flow, at most 30 minutes old. More
than the tolerance away (0.2 pH, 50 mV) is a `fail`; more than half is a
`warn`. The result counts for 30 days.

The kit can also be read from a photo (*Analyse kit photo* on the status
card, or `poolwise.analyze_kit_photo`): PoolWise compares the colour of each
tube with the strips printed next to it and gives the pH and the free
chlorine with their doubt. Logged from there, the check is kept with the
source `photo` instead of `kit`; it counts the same. The kit is found in the
photo by itself, at any angle, and the marks are yours to check. A reading
that was not good can be logged all the same after one more confirmation:
it is kept as `doubtful` and counts for less, with the doubt of the kit
taken as twice as large (0.4 pH, ±1 ppm of free chlorine) and no place in
the curve of the ORP. Each value is doubtful by itself: a reflection on the
pH tube leaves the free chlorine a good reading, and `doubtful` of
`poolwise.log_water_test` takes the list of the doubtful values as well as
`true` for all of them. A reading from a photo in which the kit was not
found with high confidence, analysed without anyone checking the marks, is
doubtful and is never logged by itself. A chlorine tube turned amber, orange
or brown is above its scale: no chlorine is proposed, and the pH read next
to it is doubtful, because phenol red reads false with that much chlorine.
Dilute the sample by half with chlorine-free water, measure again and
multiply the chlorine by two. See [The test kit read from a
photo](kit-photo.md).

The pump does not have to be running. Without a recent reading with flow the
value is kept (`reference_comparison: pending`) and compared with the next
valid reading with flow, if it comes within 3 hours and nothing was dosed or
added by hand in between; else the comparison is left out
(`skipped_no_reading`, `skipped_dose`). A reading with flow is one that
counts: after the minutes of flow, and once it has stopped drifting after
the pump start. Whenever a comparison is left out a notification says why,
and what to do.

The free chlorine of the kit (`number.poolwise_reference_free_chlorine`)
checks the ORP probe. The probe answers to the hypochlorous acid, the share
of the free chlorine that the pH leaves undissociated, so with a pH that can
be trusted (of the kit, else of a trusted pH probe) PoolWise works out the
ORP that chlorine stands for: `684 mV + 120 mV × log10(HOCl)` by default, or
the curve learned from your own tests. A reading more than *ORP deviation
from the free chlorine of the kit* (150 mV) away from it, above or below, is
a `fail` with the detail `free_chlorine`: 2.5 ppm at pH 7.0 should read about
718 mV, so 294 mV is not the water. The curve is rough, so nothing in
between is a warning. Below 0.5 ppm a low ORP is what is expected (without
chlorine the ORP falls much faster than the curve says) and only a reading
that is too high counts. A test that fails the probe does not move the
learned curve.

### 2. Secondary probe

With a second probe configured (*Configure → Environment*), a difference
above the threshold (0.3 pH, 60 mV) that lasts 2 hours is a `warn`, and twice
the threshold a `fail`. A secondary probe that reports nothing changes
nothing. PoolWise does not know which of the two is right: it tells you to
look.

### 3. Coherence with the model

- A dose asked for by PoolWise that had no effect, or the opposite one, is a
  `warn` until a dose works.
- A reading that moves the way it cannot move by itself is a `warn`: a pH
  that falls 0.3 in 6 hours with no acid dosed, an ORP that rises 150 mV with
  no chlorine or acid dosed.

### 4. Signal

- **Flat**: no change at all for 24 hours of pump running (configurable). A
  live probe always moves a little; this one is dead or disconnected: `fail`.
  Time with the pump stopped does not count.
- **Noisy**: a spread of the last 20 readings above 0.15 pH or 40 mV: `warn`.
- **Slow**: PoolWise times how long the reading takes to settle after each
  dose. When the last three take twice as long as usual, the probe is wearing
  out: `warn`.

### 5. Check in a standard solution

*Configure → Check a probe in a standard solution*:

1. Take the probe out of the pipe, rinse it and dip it in the solution (pH
   7.00 or 225 mV by default; enter another value if yours is different).
2. Press *Submit*. PoolWise waits until twelve readings in a row agree (one
   minute), for up to five minutes.
3. It shows the reading, the error and the result, with the same tolerance as
   a reference reading. A reading that never settles is itself a sign of a
   worn or dirty probe.

Dosing of that product is paused during the check and for ten minutes after
it, so the probe can go back into the pipe. Nothing is calibrated: the check
only measures. The result counts for 30 days.

## Confidence

| Tests | Confidence |
| --- | --- |
| None failed, no warnings | **high** |
| One warning | **medium** |
| A failed test, two warnings or a cleared calibration | **low** |

`sensor.poolwise_ph_deviation` is the best estimate of how far the probe
reads from the truth: the newest of the reference, the check and the
secondary probe.

With a **low** confidence:

- a warning is sent, once, with the tests that failed;
- the product of that probe (acid for pH, chlorine for ORP) is **not dosed**
  on its readings: its status is `low_confidence`. Acknowledging the warning
  stops the reminders, not this;
- no dose is suggested from its readings either: a test of the last 24 hours
  stands in for the probe, and with none the suggestion is to measure with
  the kit, with no amount;
- nothing is learned from that probe: neither the response to the doses nor
  the pool model.

A probe whose calibration is **overdue** is treated the same way for the
doses (`unreliable: calibration_overdue`), although its confidence is only
medium.

Calibrating the probe, checking it in a standard solution with a good result
or fitting a new one brings the confidence back.

## The water temperature probe

It only gets the basic checks: a reading counts after the pump has run for 10
minutes, and the last valid one expires after 48 hours (then the fallback
hours apply).

## Calibration assistant and health

`poolwise.calibrate_probe` (or the *Calibrate probe* button of a probe)
guides a calibration point by point, from the midpoint out: pH 7, pH 4 and,
if asked, pH 10; the ORP solution of the options (225 mV by default). While
it runs the product of the probe is not dosed and the pump is kept stopped
with a safety stop (`probe_maintenance`), released at the end, on cancel,
or by a restart of Home Assistant.

### A settled reading

In each solution the assistant waits a minimum time (30 s) and then for a
reading that has stopped moving. It samples the sensor every 5 s and keeps
the time each value was last reported; the reading is settled when, over
the last 60 s (*Settled for*):

- the samples span the whole window;
- the highest less the lowest is within the tolerance (*settled within*:
  0.01 pH, 2 mV);
- they come from at least 3 different reports of the sensor (*New readings
  of the sensor*): a sensor that has not reported again looks perfectly
  stable and says nothing. Set it to 0 for a sensor that only reports when
  its value changes.

A probe that creeps 0.02 pH every 10 s, as a new one does in pH 10 for
several minutes, never passes. After the longest wait (10 min) the
assistant stops at `slow` and asks; it never calibrates by itself:

- *Calibration: keep waiting* (`poolwise.calibration_wait`) gives the
  reading as long again;
- *next step* (*Calibrate anyway* on the card) sets the point on the last
  reading, marked `slow`;
- *cancel* drops everything.

### A point that took

Once the button of the controller is pressed, the assistant waits for two
new reports of the sensor (with *New readings* at 0, 10 s) and reads again.
The probe must now read its solution within *point set within* (0.1 pH,
10 mV). If it does not, the wait is repeated once; if the reading is still
away, the point is `failed`: a notice says so, it is not kept as
calibrated, and a calibration with no point that took is not logged at all.

### A new probe

The first calibration after *New probe* (the probe is still `validating`
and has no calibration) is different in two ways:

- **The controller is cleared first**, when one of the *calibration
  buttons* of the probe is its *clear calibration* button. The readings
  before each point are then the raw ones of the new probe (`cleared` in
  the entry of the history).
- **Without a clear button** the controller still holds the calibration of
  the probe before it, and what the new probe reads through it describes
  neither of them: no offset and no slope are worked out. The health comes
  from the response time and from the reading once each point is set.

A probe out of its storage solution takes a while to wake up: the time of
the first point of that first calibration only counts when it was short
(under the *good* threshold).

### Buttons pressed by hand

The calibration buttons of the controller are watched:

- pressed while the assistant waits in that solution (settling or `slow`),
  it is that point, set by hand (`manual`); the assistant goes on;
- pressed up to 30 minutes after the assistant ended, for a point it set,
  the reading is taken again and the point, the health and the interval are
  worked out again in the same entry of the history;
- any other press is a calibration of its own, as before.

### Health

Only the points that can be relied on count: status `ok`, not `slow`, not
`manual`. From them:

- **offset**: the reading in the midpoint, before it was set, less its
  value;
- **slope**: the answer between the midpoint and each of the other points
  as a share of the ideal one. The points are set one after the other, so
  the other readings are taken with the midpoint already at its standard:
  the answer is measured from what the midpoint reads *once set*,
  `(reading at 4 − reading at 7 once set) / (4 − 7)`. Each side has its own
  slope and the lower one counts. None when the midpoint did not take;
- **response**: the slowest time to settle.

| Health | Slope | Response |
| --- | --- | --- |
| good | ≥ 90 % | < 60 s |
| fair | ≥ 80 % | < 180 s |
| worn | < 80 % | ≥ 180 s |

The worse of both decides (the thresholds are options); with no point to
rely on the health is `unknown`, never worse than it was. A worn probe adds
a warning (`wear`) to the confidence, halves the interval to the next
calibration and gets the task *Replace the probe*.

Example: a consumer pH probe of two and a half years read 8.08 in pH 7.00,
and with that point set took more than four minutes to settle at 4.65 in
pH 4.00: offset +1.08, slope 78 %, slow: worn.

Example of what the rules above avoid: a new laboratory probe on a
controller that still held the calibration of the old one read 6.59 in
pH 7 (6.99 once set, after 190 s), 5.33 in pH 4 (3.99 once set) and was
still climbing past 8.52 in pH 10 when that point was set. Measuring the
slope from the reading in pH 7 *before* it was set, `(5.33 − 6.59) / −3`,
gives 42 %: worn, for a probe that reads 3.99, 6.99 and 10.01 in its three
solutions.

The history keeps one entry for each calibration, with the kind it really
was (`single`, `mid`, `low`, `high`, `two_point`, `three_point`) and each
point with `before`, `after`, `response_s`, `slow`, `status` and `manual`.

### Reassessing a probe

`poolwise.reassess_probe` (`probe`) works the health out again from the
last calibration with readings, with the rules above, and the interval to
the next calibration with it. For a calibration kept by an older version
the status of each point is worked out from its readings: a point whose
reading afterwards is away from its standard counts as `manual` when its
button was pressed again later, and as `failed` otherwise. The answer
carries the health before and after, the slope, the offset, the response
time and the interval with its reason.

With `health` and `reason` the health is set by hand; both are required
together. Every change is kept in `health_history` (when, from, to, source
and reason) and `health_source` says where the current one comes from:
`calibration`, `reassessed` or `manual`. The next calibration by the
assistant works it out again.

A probe judged worn that is kept: marking the task *Replace the probe* as
done, or pressing *Acknowledge* for the probe, records it
(`worn_acknowledged`). The task and the card stop asking for a new probe
(`replace` is false) although the health is still `worn`; a later check
against a reference that fails brings the request back.

The check mode (`mode: check`, *Check in pH 7*) presses nothing: the reading
in the standard against its value is the verification test, and a check
against a reference for the life cycle.

## History

Each probe keeps the probes fitted (type, date, model) and retired (the
dates it was fitted and retired, type, model, lot, date of manufacture and
notes, age, health, last calibration and its kind), every calibration with the readings of each point
and the health they showed, and every check against a reference (kit,
standard solution) with its deviation. The latest ones are in the attributes
of `sensor.poolwise_<probe>_health`; all of them in the diagnostics.

`poolwise.set_probe_info` (`probe`, and any of `model`, `lot`,
`manufactured`, `notes`) writes down what is known of the probe in use
without touching its age, its validation or its calibrations.

## Recalibration interval

The interval starts from the type. With the checks made since the last
calibration, as (days since it, deviation):

- **drift**: a check that deviates by half the tolerance or more gives a
  rate; the probe is calibrated when 80 % of the tolerance would be reached,
  never sooner than 14 days;
- **stable**: two checks or more, all within half the tolerance, the last
  one at least a quarter of the interval after the calibration: up to 1.5
  times the usual interval;
- **health**: a fair probe at 0.75 of it, a worn one at 0.5.

For the **ORP** probe only a check in a standard solution counts as drift.
A test of the free chlorine is compared with a curve that is itself an
estimate, so how far the two are apart says where the curve of the pool
lies, not that the probe has moved: logging a kit never brings the
calibration forward. (A test 108 mV under the default table once took the
next calibration from 361 days to 10.)

## Tests that place the ORP curve

A free chlorine test that is not doubtful, compared with a trusted ORP
probe, places the curve of the pool from the first one (see [Suggested
chlorine dose](dosing.md#suggested-chlorine-dose)). It is compared with the curve as it was
before, so a probe that jumps is still told. Each test only has to agree
with the one before, which would let a probe that drifts slowly drag its
curve along. So the **first** test after the last calibration, or after a
new probe, is kept as the reference: when the curve has moved from it by
more than the *ORP deviation from the free chlorine of the kit* (150 mV),
one notice
asks to check the probe in a standard solution. It changes nothing by
itself: neither the confidence nor the calibration interval.

## Validation of a new probe

*New probe* retires the old probe and starts the validation of the new one.
Until it is calibrated and has agreed with a reference the configured number
of times (2) over at least the configured days (3) from its installation,
the probe counts as not trusted (`validating`): nothing is dosed from it and
the suggestions by hand use the kit. A check that does not agree starts the
count again and sends a notice. Once validated, its product is dosed again
in the mode it had.

## Offset with the pump

A probe in the pipe may read more (or less) with the pump running than at
rest. The reading with flow is corrected by the **flow offset**. Everything
on this page, the reference readings of test 1 included, works on the
corrected value: a test kit that says 6.9 agrees with a probe that reads
7.38 with flow and has an offset of 0.5.

Where the offset comes from (`offset_source`), for a probe in automatic
mode, in this order:

1. **Water tests** (`kit`, pH only). Each pH test that is not doubtful
   gives a sample, the settled reading with flow less the kit, when it is
   logged with the pump running or up to 30 minutes after it stopped (then
   against the reading the run ended at), with nothing added to the water
   around it and after the last calibration; one sample a day, the last.
   With the newest samples of at least two different days within 0.15 of
   each other, their median is the offset. A sample that stands apart from
   the newer ones, and those before it, are left out.
2. **The jump of the pump** (`learned`): the reading at rest, once settled,
   is taken as the reference, and the offset is the median of the last
   samples of the stops and starts.
3. The offset worked out from the history (`seed`), or the manual value,
   until there are three samples.

With an offset from water tests the reading at rest is no longer assumed
to be the water: it is corrected by the jump less the offset
(`rest_correction`), so that the value does not step at a stop. On the pool
of the example (7.37 with flow, 6.96 at rest, kit 7.1; samples of 0.21 and
0.27) the offset is 0.24, the jump 0.44 and the reading at rest is raised
by 0.20. With no valid jump yet the reading at rest is left as it is, and
it is then not used to suggest a pH increaser. In **manual** mode the
value you set is never changed; `offset_kit` shows what the tests would
give, and a reading at rest stops counting for the pH increaser when the
jump seen at the stops differs from your value by more than 0.05.

A test never triggers a dose: it moves the corrected reading, and the acid
keeps every condition it has. Note that the offset from water tests takes
in whatever the probe reads off: a probe that needs a calibration is still
told by its checks in a standard solution, not by this.

The offset is kept apart from the calibration: it does not touch the
controller. A calibration, or a new probe, starts its learning again:
nothing the probe read before that moment makes a sample (the samples kept
are dropped), and neither does a reading outside the valid range of the
probe or, for the pH, outside 6.0 to 8.5, which is a standard solution or
the air and not the pool; the samples of the water tests are dropped too.
Two tests in a row that disagree with the corrected value
send a notice to review it; an offset that is too large or too scattered
is not applied and lowers the confidence in the probe until it is learned
again (`poolwise.set_flow_offset` with `relearn`) or set by hand. See
*A probe that reads more with the pump running* in [Dosing](dosing.md#chemistry).

## Checks on demand

A check against a reference is a task only when there is a reason, in this
order: the validation of a new probe, a calibration done with a button or by
hand, an anomaly (the model, signal or secondary test warns) not checked
since, a large correction with no reference of the last 24 hours, a probe
that is not trusted and has nothing standing in for it, and the routine
interval. The routine interval starts at 14 days, doubles every time a check
agrees up to 60 days (laboratory and industrial probes) or 30 (any other),
and goes back to 14 when one does not.

A large correction (more than half the daily limit of the product, by
default) waits with the status `awaiting_check` until the probe has a
reference of the last 24 hours. A dose by hand follows the same rule: when
its amount comes from the probe alone (the pH for acid and pH increaser, the
free chlorine guessed from the ORP for chlorine in any form) and is that
large, the suggestion is `measure`, with no amount, and the check of the
probe is the task; an amount worked out from a kit reading never waits. For
the pH increaser, which has no daily limit, the share is taken of the most
that is suggested at once (0.3 pH). Marking a dose task as done logs only
the amount that stands at that moment: nothing if the suggestion is gone or
its amount has changed. The comparison with a kit allows for the
doubt of the kit: the tolerance of the probe and that of the kit (0.2 pH)
are combined as `√(probe² + kit²)`; for the ORP the free chlorine of the kit
is taken within ±0.5 ppm and the closest error decides.
