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

Measure the water with a test kit or a photometer **with the pump running**
and enter the value in `number.poolwise_reference_ph` or
`number.poolwise_reference_orp`, or call `poolwise.reference_reading`. It is
compared with the last reading the probe took with flow, at most 30 minutes
old. More than the tolerance away (0.2 pH, 50 mV) is a `fail`; more than half
is a `warn`. The result counts for 30 days.

`number.poolwise_reference_free_chlorine` keeps the free chlorine you
measured; it is not compared with anything.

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
  on its readings: its status is `low_confidence`. In *Configure → Probes*
  you can choose minimum doses instead;
- nothing is learned from that probe: neither the response to the doses nor
  the pool model.

Calibrating the probe, checking it in a standard solution with a good result
or fitting a new one brings the confidence back.

## The water temperature probe

It only gets the basic checks: a reading counts after the pump has run for 10
minutes, and the last valid one expires after 48 hours (then the fallback
hours apply).
