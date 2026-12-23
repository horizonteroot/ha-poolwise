# Probes

A pH or ORP probe is a consumable: it ages, it drifts and one day it dies.
A dosing loop that trusts a wrong reading doses wrongly, so PoolWise follows
each probe and stops dosing on one it cannot trust.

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
source `photo` instead of `kit`; it counts the same. A photo that was not
good can be logged all the same after one more confirmation: that reading
is kept as `doubtful` and counts for less, with the doubt of the kit taken
as twice as large (0.4 pH, ±1 ppm of free chlorine) and no place in the
curve of the ORP. See *The test kit read from a photo* in the README.

The pump does not have to be running. Without a recent reading with flow the
value is kept (`reference_comparison: pending`) and compared with the next
valid reading with flow, if it comes within 3 hours and nothing was dosed or
added by hand in between; else the comparison is left out
(`skipped_no_reading`, `skipped_dose`).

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
if asked, pH 10; the ORP solution of the options (225 mV by default). In
each solution it waits a minimum time (30 s) and then for a reading that
stays within a tolerance (0.02 pH, 2 mV) for 30 s; it keeps that reading and
the time it took, presses the calibration button of the controller for that
point and reads again. A reading that does not settle within 10 minutes
stops at `slow`: *next step* goes on with the last reading, *cancel* drops
everything. While it runs the product of the probe is not dosed and the
pump is kept stopped with a safety stop (`probe_maintenance`), released at
the end, on cancel, or by a restart of Home Assistant.

The readings before each point tell how the probe is:

- **offset**: the reading in the midpoint less its value;
- **slope**: the answer between the midpoint and the farthest point as a
  share of the ideal one (`(reading at 4 − reading at 7) / (4 − 7)`);
- **response**: the slowest time to settle; a point that never settled
  counts as slow.

| Health | Slope | Response |
| --- | --- | --- |
| good | ≥ 90 % | < 60 s |
| fair | ≥ 80 % | < 180 s |
| worn | < 80 % | ≥ 180 s |

The worse of both decides (the thresholds are options). A worn probe adds a
warning (`wear`) to the confidence, halves the interval to the next
calibration and gets the task *Replace the probe*.

Example: a consumer pH probe of two and a half years read 8.08 in pH 7.00
and took more than four minutes to reach 5.73 in pH 4.00: offset +1.08,
slope 78 %, slow: worn.

The check mode (`mode: check`, *Check in pH 7*) presses nothing: the reading
in the standard against its value is the verification test, and a check
against a reference for the life cycle.

## History

Each probe keeps the probes fitted (type, date, model) and retired (age,
health, last calibration), every calibration with the readings of each point
and the health they showed, and every check against a reference (kit,
standard solution) with its deviation. The latest ones are in the attributes
of `sensor.poolwise_<probe>_health`; all of them in the diagnostics.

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

## Validation of a new probe

*New probe* retires the old probe and starts the validation of the new one.
Until it is calibrated and has agreed with a reference the configured number
of times (2) over at least the configured days (3) from its installation,
the probe counts as not trusted (`validating`): nothing is dosed from it and
the suggestions by hand use the kit. A check that does not agree starts the
count again and sends a notice. Once validated, its product is dosed again
in the mode it had.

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
