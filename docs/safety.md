# Safety

PoolWise doses acid and chlorine into a pool people swim in. This document
describes what protects against a wrong dose, what is fixed and cannot be
learned or switched off, and what you should add in the firmware of the
dosing controller.

## The interlock with the filtration pump

Acid and chlorine are injected into the return pipe. Without flow the product
stays in the injection chamber: when the pump starts again a concentrated slug
goes into the pool, and acid and hypochlorite that meet undiluted release
chlorine gas. So:

> **A peristaltic pump never runs while the filtration pump is stopped.**

The interlock has the highest priority and is independent of everything else
in PoolWise. It does not depend on the mode of a product (off, shadow or
automatic), on the *Automatic management* switch, on the confidence in the
probes or on anything the model learned. For the doses PoolWise asks for it
cannot be configured off.

1. **No dose without flow.** A dose action is only called when the pump is
   running. It is checked again right before the call.
2. **One source of "pump running".** The interlock, the loop and
   `binary_sensor.poolwise_pump_running` read the same thing: the *pump
   running* source (the pump switch by default, or a running or power
   sensor) **and** the pump switch. The switch can only say no: the moment
   it is off there is no flow, even if a power sensor still reads the pump
   running. A power meter reports a few seconds late (3.7 s in a real test
   on 17 December 2026) and can freeze on its last value; the relay cannot.
3. **Immediate stop, from both sides.** PoolWise listens to state changes
   (it does not poll): to the *pump running* source and the pump switch, and
   to the state of both peristaltic pumps. The moment the pump goes off,
   becomes `unknown` or `unavailable`, or disappears, the stop action of
   **both** peristaltic pumps is called, whether they report they are
   running or not (their state can arrive late). The moment a peristaltic
   pump turns on while the pump is stopped, it is stopped. Only a pump that
   was really dosing counts as a trip, is logged and is notified.
4. **Checked until confirmed.** After a stop PoolWise watches the state of
   the peristaltic pump. `binary_sensor.poolwise_interlock_alarm` is **on
   from the trip until the controller reports the pump stopped** (attributes
   `stopping` and `unconfirmed` name the product), so a stop that is on its
   way is visible too. The stop is called again every 5 seconds. After three
   requests without confirmation you are warned; after twelve (one minute)
   you get a second, plain message (*the chlorine pump is still running
   without flow: check the controller*), the alarm stays on and PoolWise
   keeps asking every 30 seconds for as long as it takes. The alarm clears
   as soon as the pump is seen stopped, or the water flows again.
5. **A backup check every 30 seconds.** Besides the events, PoolWise checks
   "peristaltic pump on and pump off" every 30 seconds and at every
   evaluation, so a state change that was lost, or a pump that simply stays
   on, is still caught (trip reason `periodic_check`).
6. **Bounded doses.** Every dose is asked for with a duration worked out from
   the flow rate of its peristaltic pump (`dose_volume_over_time`), so the
   controller ends it by itself even if Home Assistant goes down right after
   the call. A dose that runs longer than its duration is stopped.
7. **Startup.** When Home Assistant starts, a peristaltic pump that runs while
   the filtration pump does not is stopped at once, and again as soon as the
   pump and the peristaltic pumps report a valid state. The dosing controller
   usually connects after PoolWise, so its stop actions may not exist yet:
   PoolWise then waits for them to be registered and calls them the moment
   they appear, and retries a call that fails with a growing wait (5 s up to
   5 minutes). The log warns once per start, and only if a pump is seen
   dosing without flow meanwhile or the actions are still missing after two
   minutes; a normal start logs nothing.
8. **Doses of others.** The interlock also stops doses that PoolWise did not
   ask for (the controller's own automations, a dose started by hand on the
   controller or from another automation), in any mode, shadow and off
   included, and a peristaltic pump that starts while the filtration is
   stopped. This is the option *Interlock for any dose* (Options → Chemistry:
   common rules), on by default. Switch it off only if something else must
   be able to dose without the filtration pump; the doses of PoolWise are
   stopped all the same.
9. **A record of every trip.** `binary_sensor.poolwise_interlock_alarm` keeps
   the number of trips and the last one (when, which product, the reason,
   the origin of the dose and the mode) in its attributes; each trip is
   logged and notified. A manual dose given with `poolwise.dose` that the
   interlock stops ends with an error.

What the interlock cannot do: Home Assistant can only ask the controller to
stop. Between the pump stopping and the controller obeying there are the
delays of the network and of the controller (a few seconds), and nothing at
all happens if Home Assistant or the network is down. That is why the local
interlock in the firmware (below) is still needed.

**Replacing an external safety automation.** If you had an automation that
calls the stop actions when the pump stops, PoolWise now does the same for
any dose. Check it once on your installation: start a dose, stop the
filtration pump and see both stop actions arrive and the trip appear in the
sensor. Then delete the automation, so two things do not act on the same
event. Keep the local interlock in the firmware of the controller (below):
it is the one that still works when Home Assistant is down.

When the controller does not publish the state of its peristaltic pumps,
PoolWise cannot confirm a stop: it calls the stop actions whenever the
filtration pump stops, and once more five seconds later.

### What "pump running" should be

By default it is the switch of the pump, but a switch that is on does not
prove water is moving: the breaker may have tripped, the pump may have lost
its prime or a valve may be closed. Prefer, in this order:

1. a **flow switch** in the pipe, next to the injection points;
2. a **power sensor** of the pump, with a threshold above its idle power
   (*Pump running power threshold*, 100 W by default);
3. the switch of the pump.

## Add a local interlock in the controller

Home Assistant can be restarting, the Wi-Fi can drop and the controller can
lose its API connection in the middle of a dose. PoolWise bounds that worst
case with the duration of each dose, but the right place for an interlock is
next to the pumps. **Add one in the firmware of the dosing controller**, so
that it holds even when Home Assistant is not there.

The best input is a flow switch wired to the controller. A generic ESPHome
example (adapt the pins and the IDs to your device):

```yaml
binary_sensor:
  - platform: gpio
    id: flow
    name: "Flow"
    pin:
      number: GPIO27
      mode: INPUT_PULLUP
      inverted: true
    filters:
      - delayed_on: 10s      # flow must be steady before dosing is allowed
      - delayed_off: 2s
    on_release:              # flow lost: stop both pumps at once
      - ezo_pmp.stop_dosing: ph_pump
      - ezo_pmp.stop_dosing: cl_pump

interval:
  - interval: 5s             # and keep them stopped while there is no flow
    then:
      - if:
          condition:
            binary_sensor.is_off: flow
          then:
            - ezo_pmp.stop_dosing: ph_pump
            - ezo_pmp.stop_dosing: cl_pump

api:
  actions:
    - action: ph_dose_volume_over_time
      variables:
        my_volume: float
        my_duration: int
      then:
        - if:
            condition:
              binary_sensor.is_on: flow   # refuse a dose without flow
            then:
              - ezo_pmp.dose_volume_over_time:
                  id: ph_pump
                  volume: !lambda "return my_volume;"
                  duration: !lambda "return my_duration;"
```

Without a flow switch, the controller can read the state of the pump from
Home Assistant. It is weaker, because it depends on the connection, so treat
a lost connection as "no flow":

```yaml
binary_sensor:
  - platform: homeassistant
    id: flow
    entity_id: switch.pool_pump
    on_release:
      - ezo_pmp.stop_dosing: ph_pump
      - ezo_pmp.stop_dosing: cl_pump

api:
  on_client_disconnected:
    - ezo_pmp.stop_dosing: ph_pump
    - ezo_pmp.stop_dosing: cl_pump
```

Then use that same flow sensor as the *Pump running source* of PoolWise.

## Hard limits

These are fixed by your options and nothing learned can go past them:

| Limit | Default | Where |
|-------|---------|-------|
| Maximum dose | 300 mL | *pH and acid*, *ORP and chlorine* |
| Daily limit per product | 1000 mL | same; it counts everything the controller dosed, whoever asked |
| Credible range of a reading | pH 6.0–9.0, ORP 150–950 mV | same; a reading outside is a probe fault and nothing is dosed on it |
| Flow before trusting the probes | 15 min | *Chemistry: common rules* |
| After a pump start, the reading must have stopped drifting | 0.02 pH, 5 mV over 10 min; 90 min at most | same |
| Reading valid for | 10 min | same |
| Never two products at once; pause between products | 15 min | same |
| Highest pH to dose chlorine | 7.8 | same |
| Highest free chlorine to dose to | 3 ppm | same; before each automatic dose of chlorine the free chlorine the water may have is taken on the high side (the last test plus everything added since, or the highest value of the estimate from the ORP), and the dose is cut or not given. In shadow too. `poolwise.dose` and the shock are not capped |
| A free chlorine test allows dosing for | 14 days | same; with no good test in them no chlorine is dosed by itself, and one task asks to measure |

| Filtration hours | 2 h to 12 h | *Filtration*; the automatic mode stays between them, whatever the weather and the water say. Only the hours forced in the manual mode can be outside |
| Learned hours lower limit | 50 % of the basic rule | *Filtration*; the learned base never goes below it |
| Weather factor | 1 to 1.4 by default, plus at most 20 % learned | *Automatic hours*; a dull day takes no hours away |
| Quality adjustment | +2 h to −1 h | *Automatic hours*; never under the minimum hours, one turnover or the winter hours |
| Minimum turnovers a day | 1 | *Good practice*; with a pump flow, the guaranteed hours never go below it |
| No flow: power of the pump | under 40 % of the clean-filter power, or under 50 W | *Filter and pump power*; the 50 W limit works before anything is learned |
| Frost temperature | 3 °C, off 1 °C above | *Good practice* |
| Scale tolerance | 50 % of the expected weight | *Good practice*; a dose that weighs less than that is stopped and not counted |
| Longest hold for a dose | 60 min | *Energy coordination (SolarSplit)* |
| Keep the pump on after adding by hand | 60 min, 0: off | *Manual products*; in cooperative mode a hold, never longer than the longest hold for a dose |
| Alkalinity increaser in one batch | at most 15 ppm, then a test after 24 h | *Manual products*; only from a test of the last 30 days |
| pH increaser in one batch | at most +0.15 and up to the lower edge of the range, then a measure after 24 h | *Manual products*; only below the range by more than the margin (0.1), from a test of the last day or settled readings of two days |

The learned response and the learned dose ratio only size a dose **between
the minimum and the maximum dose**. The learned ratio is used only in active
learning mode, with a high confidence and within the configured distance
from the configured ratio (50 % by default); an automatic acid dose gives a
share of the dose worked out (60 % by default) and never aims below the low
end of the ideal band, allowing for the uncertainty of the ratio. A learned mixing time only changes how long PoolWise waits between
doses, between 20 and 180 minutes. The automatic mode works out the filtration
hours inside the limits above, and its winter, away and fallback hours are
never learned; its predictions are clamped as well (see
[Design](design.md#hard-limits-of-the-model)). The interlock reads nothing
that was learned.

The power of the pump with a clean filter is learned (the first three runs
after a cleaning, then slowly), and it only moves the relative no-flow
limit; the absolute one is an option. The part of the day in which the doses
work best (`sensor.poolwise_<product>_best_time`) is learned and only
informs: it changes no dose. The days with chlorine added by hand are left
out of the learned chlorine demand, so that tablets do not teach the model
that the pool needs less.

The cap of free chlorine is there because the loop only sees the ORP: in
a pool whose ORP cannot reach its setpoint (stabiliser, cold water, a tired
probe) every dose looks like one that was not enough. The cap needs your
tests to mean anything, so it stops the automatic chlorine when there are
none: **after updating to 0.8.22, an installation with no good free
chlorine test of the last 14 days doses no chlorine until one is logged.**
The cap does not change a mode, a setpoint or a band, and it does not
touch the interlock, the safety stop, the daily limits, the minimum and
maximum dose or the waits.

## Priming a peristaltic pump

The one case in which a peristaltic pump may turn with the filtration pump
stopped. After new tubes or a new bottle the tubes are empty, and the pump
has to run with its outlet **out of the injector, in a container**:
`poolwise.prime` (`product`, optional `volume`, `confirm: true`), or
*Prime* on the bottle of the card, which asks where the outlet is first.
Without the confirmation nothing runs.

- The exception is for that pump only: the other one is stopped by the
  interlock as always, and nothing else is dosed while it lasts.
- It ends when the volume asked for is reached (50 mL by default), when
  the pump stops, at the longest time (3 min by default) or on
  `poolwise.cancel_prime`. A pump that did not stop by itself is stopped,
  with the same sequence as an interlock trip, and a notice says why; a
  pump that never started is told as well.
- The volume is capped too: a run that goes past one and a half times what
  was asked for is cut.
- The moment it ends the interlock covers that pump again. Nothing of a
  run is an interlock trip.
- What the pump moved is not a dose: it does not enter the log of doses,
  the statistics, what is learned, the daily limit or the bottle. What the
  counter still adds for two minutes after a run was cut is taken as
  priming as well.

Afterwards, what is thrown away is taken off the bottle with
`poolwise.adjust_bottle` and `wasted`, and what is poured into the pool is
logged with `poolwise.log_manual_dose`. `poolwise.discard_doses` leaves the
doses logged by hand alone unless it is called with `include_manual`.

## The pump moves no water

With a *Pump power* sensor, a pump that is on and draws almost nothing
(closed valve, lost prime, empty skimmer) is stopped: both peristaltic pumps
first, then the filtration pump. In a cooperative session with SolarSplit
the stop is a `safety_stop` message, which goes over everything there; if
SolarSplit refuses it, or outside a cooperative session, PoolWise switches
the pump off itself and keeps switching it off if something turns it on.
Nothing is dosed and no pump run is asked for (not even for frost) until
*Acknowledge safety stop* is pressed in PoolWise or in SolarSplit.

A pump that draws under 15 W did not start at all: the relay was switched
on with the manual switch of the pump off, or with its circuit breaker
tripped. The stop is the same, and it says what it is (`detail`:
`no_power`, against `no_flow` for a pump that turns and moves no water):
*the pump was switched on and drew no power: check its manual switch or
the circuit breaker*, in the notice, in the explanation and on the card,
which has the button to acknowledge in the warning itself. There is one
notice for each stop, not one for every time the relay is switched off
again. Once acknowledged the warning stays as `watching` and goes by itself
the first time the pump is past its start and draws as a pump that moves
water does; if it still draws nothing, that is a new stop.

## In cooperative mode

The interlock does not change: it listens to the pump and to the
peristaltic pumps by itself and stops a dose without flow whoever switched
the pump. What the cooperative mode adds is on top of it: a dose only
starts with a hold granted for its whole length, a stop announced before the
dose would end keeps it from starting, and a hold broken by SolarSplit (hot
water at risk, a safety stop, the contracted power) stops the dose in
progress.

## When a dose does not work

After each dose PoolWise waits for the water to mix and measures again. If a
dose, whoever gave it (the loop, a manual dose or another automation), moves
the reading less than the *smallest change that counts as effect*, or moves
it the wrong way, **twice in a row**, the automatic dosing of the product is
blocked and you get a warning with the volume counted: the suction tube may
not reach the liquid, the peristaltic pump may have lost its prime, the
bottle may be empty or the probe may be wrong. More product would not fix
any of those. With a scale under the bottle one dose is enough when the
weight says nothing left the bottle. The volume counted without effect is
kept as unconfirmed in the bottle, to be given back or kept with
`poolwise.adjust_bottle`. Three doses in a row that never start (the controller does not
answer) block the product too.

A blocked product stays blocked until you press its *Resume* button, press
*New bottle* or log a calibration of its probe.

## Shadow mode first

Each product starts in **shadow** mode: PoolWise computes, logs and explains
the dose it would give, and calls no dose action. Compare it for some days
with what your current automations or the controller do, and only then switch
the product to automatic. The interlock works in every mode.

## Products added by hand

Nothing added by hand moves a pump or a dosing pump:

- Logging a product never triggers an automatic dose, and the limits and
  interlocks of the automatic doses do not change.
- **The mixing wait never starts the pump.** After a poured product is
  logged PoolWise only asks that a pump already running stays on: with a
  hold in cooperative mode, with a single notice otherwise. If the pump is
  stopped, or stops half-way, the wait ends and is not taken up again.
- **A safety stop always comes first.** No hold is asked during one, and a
  hold in progress is dropped.
- The hold is released when the time is over; nothing is left pending after
  a restart.
- The alkalinity increaser is only suggested from a recent test, in batches
  of at most 15 ppm, with a new test before the next one, and never together
  with the pH increaser. Above the maximum PoolWise only informs: it never
  suggests acid to lower the alkalinity.
- The pH increaser is only suggested from a pH seen low twice (a test of
  the last day that is not doubtful, or settled readings of two different
  days; one settled reading below 6.9), in batches of at most +0.15, and
  after a batch only from what is measured a day later. A water test moves
  the offset of the pH probe and so the corrected reading, but it never
  starts a dose: the acid keeps every condition it has.
- With the pH below its range no trichlor tablets are proposed: they are
  acid.
- With the pump stopped a suggestion says to wait until it is running.
- Never mix the increaser with the acid or the chlorine: 30 minutes apart
  and at another point of the pool.

## What PoolWise does not protect against

- A probe that reads a credible but wrong value. Keep the probes calibrated
  and check them against a test kit; the probe health checks of PoolWise help
  but do not replace it.
- Bottles connected to the wrong pump.
- A leak or a siphon in the injection line. Fit injection check valves.
- The chemistry itself: store acid and chlorine apart, never mix them.
