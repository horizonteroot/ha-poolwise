# Weather episodes and the cleaning mode

PoolWise looks ahead for what the weather is going to do to the pool, changes
its plan before, during and after it, and asks you only for what it cannot do
itself. This page tells where the information comes from, what counts as an
episode, what changes in the plan and how the cleaning mode guides you.

## Sources

Every source is optional and each one is asked on its own. One that fails is
left out, the others go on, and its state is in the `sources` attribute of
`sensor.poolwise_weather_risk` and in the diagnostics. A failure is written
to the log once, and once more when the source works again.

| Source | What it gives | How often | Needs |
|--------|---------------|-----------|-------|
| Weather entity (`weather.get_forecasts`, hourly and daily) | Rain amount and probability, wind and gusts, temperatures, UV index, condition (storms) | 60 min | The weather entity of *Environment* |
| Warning entities | Official warnings: kind, level, start and end | Every step (they are states) | One or more entities in *Official warning entities* |
| AEMET OpenData | Official warnings of Spain for one warning zone | 30 min | Your own key and the zone |
| Open-Meteo Air Quality (CAMS) | Dust (µg/m³) and aerosol optical depth, hour by hour, five days | 3 h at most | A weather entity; no key |

What was read is kept across restarts and used while it is recent (forecast
and warnings 6 hours, dust 12 hours), so a source that is down for a while
does not blind PoolWise at once.

### What works today

Checked on 2026-12-21:

- **Weather entity.** `weather.get_forecasts` with `type: hourly` and
  `type: daily` is the way every weather integration of Home Assistant gives
  its forecast. Units are read from the entity and converted. An integration
  with no hourly forecast still gives heavy rain, heat and frost by the day.
  Gusts are used when the integration gives them (`wind_gust_speed`);
  otherwise the mean wind times 1.6 stands in for them.
- **Open-Meteo Air Quality.** Works without a key:
  `https://air-quality-api.open-meteo.com/v1/air-quality` with
  `hourly=dust,aerosol_optical_depth` returned 120 hourly values for a test
  location (for example latitude 40.42, longitude -3.70). The location of
  Home Assistant is sent rounded to two decimals (about one kilometre; the
  model behind it is far coarser) and nothing else is sent.
- **MeteoAlarm.** The integration of Home Assistant core is still set up in
  YAML as a `binary_sensor` platform. Its entity is on while a warning is in
  force and carries it in its attributes (`awareness_type`,
  `awareness_level`, `onset`, `expires`, `event`, `headline`, `severity`);
  PoolWise reads exactly those. It shows one warning at a time.
- **Other warning entities.** Any entity works if its attributes carry a
  level (`awareness_level`, `severity` or `level`, as a colour or as
  Minor/Moderate/Severe/Extreme), and optionally a kind and times; a list of
  warnings under an `alerts` attribute is read too. The kind is also found
  from the words of `event` or `headline`, in English or Spanish.
- **AEMET OpenData.** The published API still lists
  `/api/avisos_cap/ultimoelaborado/area/{area}`, which answers with the
  address of an archive of CAP files. PoolWise asks for the area of your zone
  (its first two digits; for example `72` for zone `722802`), sends the key
  in the `api_key` header and reads the CAP files of your zone. **This could
  not be tried against the live service**, because it needs a personal key:
  it is written from the published specification and tested with CAP files
  of the documented format. If it fails with your key, the source shows the
  error in the diagnostics and everything else goes on; a warning entity
  gives the same information.

Warnings are normalised to a kind (`rain`, `storm`, `wind`, `heat`, `cold`,
`coastal`, `dust`, `other`) and a level (`yellow`, `orange`, `red`). Yellow is
an episode of medium level; orange and red, of high level.

## Episodes

An episode has a kind, a level (`low`, `medium`, `high`), a start and an end,
the sources that told of it and a reason to read.

| Episode | Detected when | Level |
|---------|---------------|-------|
| Heavy rain | An hour with *Heavy rain: per hour* (8 mm/h) or a day with *Heavy rain: per day* (20 mm), or a rain warning | High from twice the threshold; low when the rain is less than 40 % likely |
| Thunderstorm | The forecast condition is `lightning` or `lightning-rainy`, or a storm warning | By the warning; medium from the forecast |
| Mud rain | Dust at or above *Mud rain: dust* (100 µg/m³) within *Mud rain: hours between dust and rain* (6 h) of forecast rain | Low; medium from twice the dust threshold (or an optical depth of 0.5); high from 3.5 times |
| Strong wind | Gusts at or above *Strong wind: gusts* (60 km/h), or a wind warning | High from 1.4 times the threshold |
| Heat | Air at or above *Heat: temperature* (35 °C) or UV at or above *Heat: UV index* (11), or a heat warning | High from 4 °C over the threshold |
| Frost | Air at or below the *Frost temperature* of the pool care (3 °C), or a cold warning | High from 3 °C under it |

Dust with no rain near it is not mud rain, and neither is rain with clean
air.

What is observed confirms or discards a forecast:

- With a rain sensor, heavy rain that was forecast and did not fall is
  dropped: no pause, no extra hours, no tasks. Heavy rain nobody forecast
  (the day reaches *Heavy rain from* of the pool care) starts an episode by
  itself.
- A mud rain counts as happened when rain was measured during it. When
  nothing could be measured, a task asks *Did it rain mud?*: done means yes,
  dismissing it means no. *It rained mud* (button) and
  `poolwise.report_mud_rain` also report one the forecast missed.

`sensor.poolwise_weather_risk` is `none`, `low`, `medium` or `high`: the
worst episode under way or starting within 48 hours. Its attributes carry
every episode with its phase, reason and plan, the warnings, the adjustments
in force and the state of the sources. The episodes are also events in
`calendar.poolwise_maintenance`.

## What changes in the plan

An episode is *forecast* until it is closer than *Prepare this long before*
(24 h), then *before*, *during* and, if it happened, *after* for 24 hours.
The status card shows the change in one line (*Plan adjusted: mud rain
tomorrow*) and the explanation sensor tells the rest.

| Episode | Before | During | After |
|---------|--------|--------|-------|
| Heavy rain | Chlorine setpoint raised towards the top of its range (only with an ORP probe that is trusted). Task to clean the filter if it is close to due | No dosing while it rains: the readings are passing ones | Extra filtration hours, a fresh reading asked for, task *Empty the skimmer baskets*, and a check with the kit after a high one |
| Thunderstorm | | With *Stop during a thunderstorm* (on): pump and dosing stopped with the safety stop `storm`, resumed when it is over | |
| Mud rain | Notice, and the task to clean the filter. With *I have a cover*, a task to cover the pool | No dosing while it rains | Extra hours, *Empty the skimmer baskets*, *Vacuum the pool* (the cleaning mode), a check with the kit, and for three days a rise of the pH of 0.15 asks for another check: Saharan dust raises pH and alkalinity |
| Strong wind | With *I have a cover*, a task to cover the pool | | Extra hours and *Empty the skimmer baskets*, which also says when the pump draws less power than usual |
| Heat | Chlorine setpoint raised; more filtration hours | The same | |
| Frost | Frost protection (when it is on) runs the pump from one hour before the forecast frost | The same | |

Details that matter:

- **The chemistry itself does not change.** The chlorine setpoint moves only
  inside its ideal band, and nothing is dosed from a probe that is not
  trusted, exactly as before.
- **Extra hours** are *Extra hours for an episode* (1 h) for a medium
  episode, half for a low one and one and a half times for a high one. They
  are added to the hours of the day (reason `weather`), so in cooperative
  mode SolarSplit buys them as its energy policy says: nothing is forced. In
  the Automatic filtration mode the heat adds none, because that mode already
  follows the forecast temperature and UV.
- **The storm stop** uses the one safety-stop slot of PoolWise: it is set
  only when no other stop is in force and it clears only its own. A yellow
  warning with a clear sky does not stop the pump; the forecast, an orange
  or red warning, or lightning in the current condition do. Without
  SolarSplit, PoolWise starts the pump again if it was running.
- **No dosing while it rains** needs to know that it rains: the rain sensor
  or the condition of the weather entity. If they say it is dry, the dosing
  goes on whatever the forecast said.

## Learning from each episode

When an episode that happened is 24 hours old, what it did is kept: how far
the ORP fell, how the pH moved, the rain measured, the drop in pump power and
the extra hours given. From the second episode of a kind and level, their
mean against a usual one (40 mV, 0.2 pH, 8 % of power) scales the next
adjustments between half and twice: the extra hours and how far the chlorine
goes up. The history and what was learned are in the diagnostics, and
`poolwise.reset_learning` with no models forgets them.

## Cleaning mode

For a pool with a manual vacuum on its own suction line and a filter with a
multiport valve. Start it from the status card, the buttons or
`poolwise.start_cleaning`; `sensor.poolwise_cleaning_assistant` shows the
step and tells what to do in its `instructions` attribute. Nothing is dosed
from the first step to the last.

**Vacuum** (`vacuum`):

1. Close the skimmer valves, open the vacuum valve, connect the vacuum.
   *Next*.
2. The pump is kept running for *Time to vacuum* (3 h): a run, and in
   cooperative mode a hold with the reason `cleaning`. *Next* gives the same
   time again; *Stop* when you finish.
3. Open the skimmers again, close the vacuum valve. *Next*.

**Vacuum to waste** (`vacuum_to_waste`) is the same with the multiport valve
on waste, and the pump stopped while you move it. The water vacuumed is
thrown away: watch the level and top the pool up afterwards.

**Backwash and rinse** (`backwash`):

1. The pump stops. Put the valve on backwash. *Next*.
2. The pump runs for *Backwash time* (120 s) and stops.
3. Put the valve on rinse. *Next*.
4. The pump runs for *Rinse time* (30 s) and stops.
5. Put the valve back on filter. *Next*: the pump goes back to its plan, and
   the backwash is logged as a clean filter.

**The multiport valve never moves with the pump running.** Every step that
asks you to move it starts by stopping the pump and holding it stopped with
the safety stop `cleaning` (SolarSplit is told, or PoolWise switches the pump
off itself), and waits for you as long as you take. The stop is set only when
no other stop is in force, and the cleaning does not start over a stop of
another reason. Stopping the cleaning half way, or a restart of Home
Assistant in the middle, goes to the step that puts the valve back, with the
pump stopped until you confirm.

While you vacuum, the power of the pump is watched (with a pump power
sensor): a drop like the one of a dirty filter says so on the card, sends a
notice and leaves the task *Backwash the filter*.

After mud rain the task *Vacuum the pool* is open. A cleaning that ends
without *The floor is clean* brings it back the next day, until you say the
floor is clean (the button, `floor_clean` in `poolwise.stop_cleaning`, or
*Done* on the task).

## Options

*Options → Weather episodes*:

| Option | Default | What it does |
|--------|---------|--------------|
| Official warning entities | none | Entities with official warnings (for example MeteoAlarm) |
| AEMET OpenData key | none | Your own key; without it AEMET is not asked |
| AEMET warning zone | none | The six digits of your zone (for example `722802`); empty takes every zone |
| Saharan dust forecast | on | Asks Open-Meteo for dust and optical depth |
| Prepare this long before | 24 h | When the plan starts to change ahead of an episode |
| Heavy rain: per hour | 8 mm/h | Hourly rain that counts as heavy |
| Heavy rain: per day | 20 mm | Daily rain that counts as heavy |
| Mud rain: dust | 100 µg/m³ | Dust from which rain is mud rain |
| Mud rain: hours between dust and rain | 6 h | How close the rain has to be to the dust |
| Strong wind: gusts | 60 km/h | Gusts that count as strong wind |
| Heat: temperature | 35 °C | Air temperature of a heat episode |
| Heat: UV index | 11 | UV index of a heat episode |
| Extra hours for an episode | 1 h | Filtration added for a medium episode |
| Stop during a thunderstorm | on | Pump and dosing stopped while it lasts |
| I have a cover | off | Asks to cover the pool before rain, mud or wind |

*Options → Cleaning mode*:

| Option | Default | What it does |
|--------|---------|--------------|
| Time to vacuum | 3 h | How long the pump is kept running; renewable |
| Backwash time | 120 s | Pump run with the valve on backwash |
| Rinse time | 30 s | Pump run with the valve on rinse |

The AEMET key and the warning zone are left out of the diagnostics.
