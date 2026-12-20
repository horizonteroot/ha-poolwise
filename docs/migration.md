# Migrating from automations and helpers

Most pools that reach PoolWise already run on a handful of automations and
helpers: a template for the hours, an automation or two that dose, counters
for the bottles, some notifications. This guide moves them over one at a
time, with PoolWise in shadow first, so that at no point two things dose or
nothing does.

The rule for the whole migration: **never let two things dose the same
product**, and **switch one thing at a time**.

## 0. Before installing

Write down:

- what has been used of the bottles fitted now (for example 18 617 mL of
  chlorine and 5 478 mL of acid), to carry the count on;
- when each probe was installed and last calibrated;
- which automations and helpers do what. A typical list:

| What you have | What replaces it |
| --- | --- |
| Template or helper with the filtration hours (temperature ÷ 2) | `sensor.poolwise_guaranteed_hours` and `sensor.poolwise_maximum_hours` |
| Helper with the last water temperature taken with the pump running | `sensor.poolwise_water_temperature` |
| Counter of the hours filtered today | `sensor.poolwise_filtered_hours_today` |
| Automations that dose acid or chlorine on a threshold | The dosing loop, `select.poolwise_acid_mode` and `select.poolwise_chlorine_mode` |
| Automation that stops the dosing when the pump stops | The interlock (always on) |
| Counters and helpers of the bottles, "bottle low" notifications | The bottle entities and their warnings |
| Script or button that runs the pump for a while | The boost |
| Notifications of pH or ORP out of range | The warnings of PoolWise |
| Reminders to calibrate the probes | The probe entities and their warnings |

## 1. Install, in shadow

Install PoolWise and add the integration. In the config flow:

- choose the pump switch and the water temperature sensor;
- choose the entities and the dose and stop actions of your dosing
  controller (the usual ones are suggested);
- in the bottles step, enter what you wrote down as *already used*.

Then, in *Configure → Probes*, set the installation date of each probe.

Nothing changes in your pool at this point:

- the filtration mode is **Automatic**: the hours follow the water and the
  weather, and PoolWise does not switch the pump (set it to **Automatic
  (shadow)** or **Basic** first if you want to compare with the hours you
  had);
- acid and chlorine are in **shadow**: PoolWise computes and explains the
  doses it would give and calls no dose action.

Two things are active from the first moment:

- **The interlock.** If a peristaltic pump runs with the filtration pump
  stopped, PoolWise calls the stop action of the controller. This only adds
  safety to your automations. Read [Safety](safety.md) and add the local
  interlock to the firmware of the controller.
- **The bottles and the probes.** They only count and warn.

**You can disable already:** the helpers and counters of the bottles and
their notifications, the calibration reminders, and the helper with the last
valid water temperature (if nothing else uses it).

## 2. Compare

Leave it some days, a week if you can, and compare:

| Compare | With |
| --- | --- |
| `sensor.poolwise_guaranteed_hours` | The hours of your template |
| `sensor.poolwise_filtered_hours_today` | Your counter of hours, at the end of the day |
| `sensor.poolwise_acid_status`, `sensor.poolwise_chlorine_status` and their `proposed_dose` | When and how much your automations dose |
| `sensor.poolwise_acid_dosed_today`, `sensor.poolwise_chlorine_dosed_today` | What the controller says it dosed |
| `sensor.poolwise_explanation` | What you would have done |

While your automations dose, PoolWise learns the real response of the pool
from their doses (`sensor.poolwise_acid_response`,
`sensor.poolwise_chlorine_response`), so its first own doses are already
sized for your pool. Add the status card and the chart card to a dashboard:
the comparison is much easier to see there.

Adjust the options until what PoolWise proposes is what you want: setpoints,
hysteresis, minimum and maximum dose, daily limit, mixing time, the flow rate
of the peristaltic pumps.

Check a probe against a test kit now (`number.poolwise_reference_ph`): it is
the best moment to find out that a probe needed calibrating.

## 3. Hand over the filtration hours

Set the daily objective of the pump's load in SolarSplit to the PoolWise
sensors ([Using PoolWise with SolarSplit](solarsplit.md)), or point your own
automation at them.

**You can disable now:** the template or helper of the hours, the counter of
hours filtered and whatever fed the old objective.

## 4. Hand over the acid

1. Disable the automation that doses acid.
2. Set `select.poolwise_acid_mode` to **Automatic**.
3. Watch the first doses: the status goes *dose asked for → dosing → mixing →
   in band*. The check of each dose is in the attributes of the status
   sensor.

Leave the chlorine as it was for a few days. If something looks wrong, set
the mode back to shadow and enable your automation again: nothing else needs
undoing.

## 5. Hand over the chlorine

The same, with the automation of the chlorine and
`select.poolwise_chlorine_mode`. PoolWise doses acid first and chlorine only
with the pH below 7.8, so the first days it may wait for the pH.

**You can disable now:** the dosing automations, the automation that stopped
the dosing with the pump (after checking the interlock of PoolWise and the
firmware one), the notifications of pH and ORP out of range and the script of
the manual filtration (use the boost, or the
[blueprint](../blueprints/automation/poolwise/boost_from_button.yaml) for a
push button).

## 6. Let the model learn

After some weeks `sensor.poolwise_model_confidence` leaves `learning`.
In the **Automatic** filtration mode the base of the hours then comes from
what the model learned (`sensor.poolwise_smart_hours`); in **Automatic
(shadow)** it is only shown. The hours can
go down slowly, never below the configured minimum nor the configured share
of the basic rule, and go back up at once the day the chemistry is not
stable.

## Summary

| Step | Switch on | Disable |
| --- | --- | --- |
| 1. Install | Nothing (shadow) | Bottle counters and notifications, calibration reminders |
| 3. Hours | PoolWise sensors in SolarSplit | Hours template, hours counter |
| 4. Acid | `select.poolwise_acid_mode` = Automatic | Acid dosing automation |
| 5. Chlorine | `select.poolwise_chlorine_mode` = Automatic | Chlorine dosing automation, stop-with-pump automation, pH and ORP notifications, manual filtration script |
| 6. Model | `select.poolwise_filtration_mode` = Automatic (the default) | |

## Going back

Every step is undone by its own switch: a mode back to shadow or off, the
master switch `switch.poolwise_automatic_management` off to stop all dosing
at once, the fixed hours back in SolarSplit. Disable your old automations
instead of deleting them until you are sure.
