# Filtration

How the hours of each day are worked out, the model that learns the pool
and the boost.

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
