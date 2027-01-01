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
  in the `api_key` header and reads the CAP files of your zone. It works
  against the live service with a real key. If it fails with your key, the
  source shows the error in the diagnostics and everything else goes on; a
  warning entity gives the same information. See
  [The AEMET key and the warning zone](#the-aemet-key-and-the-warning-zone).

Warnings are normalised to a kind (`rain`, `storm`, `wind`, `heat`, `cold`,
`coastal`, `dust`, `other`) and a level (`yellow`, `orange`, `red`). Yellow is
an episode of medium level; orange and red, of high level.

## The AEMET key and the warning zone

**The key.** Ask for it at [AEMET OpenData](https://opendata.aemet.es)
(*Obtención de API Key*): you give an e-mail address, confirm the message
you receive and the key arrives in a second message. It is free and
personal. Paste it in *Options → Weather episodes → AEMET OpenData key*.

- The field is a password field and **the stored key is never shown
  again**. The description of the form only says whether a key is stored
  and until when it is valid. Leave the field empty to keep the key while
  you change other options; paste another one to replace it; tick *Remove
  the AEMET key* to delete it.
- The key travels in a header of the request, never in its address. It is
  never written to the log, to an attribute or to the diagnostics.

**The warning zone.** AEMET warns by zones smaller than a province, each
with a code of six digits. Find yours in a warning of your area: every CAP
file names its zone in words and gives its code as *AEMET-Meteoalerta
zona*:

```xml
<area>
  <areaDesc>Example zone</areaDesc>
  <geocode>
    <valueName>AEMET-Meteoalerta zona</valueName>
    <value>722802</value>
  </geocode>
</area>
```

The same codes are in the list of warning zones that AEMET publishes with
its Meteoalerta plan. The first two digits are the area PoolWise asks for;
only the warnings of your six digits count. With no zone, every warning of
the country counts, which is rarely what you want.

**The key expires.** An AEMET OpenData key is valid for a limited time
(about three months), and the date is inside the key itself: PoolWise reads
it from there (the `exp` field of the token; nothing else is read and the
signature is not checked) and shows it as `aemet_key_expires` on
`sensor.poolwise_weather_risk`.

- **Before it expires** (*Warn before the AEMET key expires*, 14 days by
  default; 0 turns it off): the task *Renew the AEMET key*, with the steps,
  and one notification by your notify action. It is told once, not
  reminded every day.
- **Once expired, or when AEMET answers 401 or 403**: a repair in
  *Settings → Repairs*, the source `aemet` in error in the diagnostics with
  its reason (`key expired` or `key rejected`), one line in the log, and
  AEMET is not asked again until the key changes. A key that AEMET refuses
  is tried once a day, in case it works again. Every other source goes on.
- **To renew it**: ask for another key at AEMET OpenData with the same
  e-mail address and paste it in the options. The task and the repair close
  by themselves with the new key.

## The weather at a glance

**On the sensor.** `sensor.poolwise_weather_risk` has, next to the full
lists, attributes made for cards and automations:

| Attribute | What it is |
|-----------|------------|
| `next_episode` | The episode under way or the first within 48 hours: `kind`, `level`, `start`, `end`, `phase`, `reason` (in your language), `adjusts` (the plan is changed for it) and `extra_hours` |
| `active_alerts` | The official warnings in force now, the worst first: `kind`, `level` (`yellow`, `orange`, `red`), `start`, `end`, `area` (the zone in words, when the source gives it) and `headline` |
| `sources_ok` | `true` while no source that is set is failing |
| `sources_failing` | The sources in error, each with a word for its reason: `key_expired`, `key_rejected`, `unavailable` or `no_answer` |
| `aemet_key_expires` | When the AEMET key expires; empty with no key or a key that does not say |
| `aemet_key_notice` | `true` when the key is to be renewed: close to its date, expired or refused |

**`binary_sensor.poolwise_weather_alert`** (*Official weather warning*) is
on while an official warning is in force for your zone, with `max_level`
and the list of warnings in its attributes. It has no state when neither a
warning entity nor an AEMET key is set. For example:

```yaml
triggers:
  - trigger: state
    entity_id: binary_sensor.poolwise_weather_alert
    to: "on"
conditions:
  - condition: state
    entity_id: binary_sensor.poolwise_weather_alert
    attribute: max_level
    state: ["orange", "red"]
actions:
  - action: notify.notify
    data:
      message: "Official weather warning: check the pool cover."
```

**On the status card**, the *Weather* section is one compact line:

- With an official warning in force, or an episode within 48 hours: a chip
  with the icon of what is coming, in the colour of its level (yellow,
  orange or red for a warning; the colours of the card for the low, medium
  and high level of an episode), and one line: *Mud rain: tomorrow
  14:00–20:00 · plan adjusted (+1 h of filtration)* or *Orange warning for
  rain: today until 18:00*. A warning in force comes before an episode.
- Touch it for the detail: every warning and every episode, what PoolWise
  does about each one (more hours, the chlorine up, the dosing paused, the
  stop for a thunderstorm) and the state of each source.
- A source that fails, or an AEMET key close to its date, adds a discreet
  line: *AEMET: the key expires in 9 days*, *AEMET has no data: key
  expired*.
- A line too long for a narrow card is cut short with an ellipsis and read
  whole in the detail.
- With nothing to tell, the section takes no room. The option
  `show_weather` of the card chooses: `auto` (the default: as above),
  `always` (also *No warnings or episodes in 48 h*) or `off` (neither the
  section nor the line of the air temperature). `true` and `false`, of
  older cards, mean `auto` and `off`.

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

## Wind with leaves

A wind episode starts at gusts of 60 km/h. With a tree next to the pool,
far less is enough to fill it with leaves: *Wind with leaves: gusts*
(35 km/h by default, 0 to switch it off) is a threshold of its own and
changes nothing about the episodes.

- **Measured.** With a *Measured gusts sensor* (a station that reports the
  gusts; other units of speed are converted), gusts over the threshold mark
  the wind as blowing. Thirty minutes after the last such gust it is over,
  and the task *Check the baskets and the pool cleaner* arrives, once a day
  at most. It does not matter whether the pump was running.
- **A closer watch.** For 12 hours after the last gust, with the suction on
  the pool cleaner, a drop of the pump power under the dirty-filter
  threshold counts after 20 minutes instead of an hour.
- **Learned.** Every half hour of filtration gives one point of the power
  of the pump; what the filter lost between two points is filed under
  *after wind* (gusts over the threshold within the last 24 hours) or
  *calm*. The ratio between the two paces, never under one, shortens the
  estimate of `sensor.poolwise_filter_saturation_hours` when the forecast
  brings such gusts within a day and the pace of now is one of calm. The
  diagnostics list the days with their highest gust, the hours filtered and
  what the filter lost.
- **Forecast.** Gusts over the threshold in the next 48 hours, on a day
  with no wind episode, add the `leaf_wind` attribute to
  `sensor.poolwise_weather_risk` and a low-level line to the weather of the
  card.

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

With the [suction](care.md#suction-and-pool-cleaner) already on a pool cleaner
that is always connected, the vacuum steps ask for no valves (only the
multiport valve, when vacuuming to waste), and the task after mud rain is
*Check that the pool cleaner covers the floor*. The guided backwash is the
same, and when it ends the baseline of the position of now starts again and
the others are learned again at their next run.

After mud rain the task *Vacuum the pool* is open. A cleaning that ends
without *The floor is clean* brings it back the next day, until you say the
floor is clean (the button, `floor_clean` in `poolwise.stop_cleaning`, or
*Done* on the task).

## Options

*Options → Weather episodes*:

| Option | Default | What it does |
|--------|---------|--------------|
| Official warning entities | none | Entities with official warnings (for example MeteoAlarm) |
| AEMET OpenData key | none | Your own key; without it AEMET is not asked. A password field: the stored key is not shown, and an empty field keeps it |
| Remove the AEMET key | off | Deletes the stored key (shown only when there is one) |
| AEMET warning zone | none | The six digits of your zone (for example `722802`); empty takes every zone |
| Warn before the AEMET key expires | 14 d | Days ahead of the task and the notification; 0: no notice ahead |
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

The AEMET key, the warning zone and the name of the zone in the warnings
are left out of the diagnostics; the date the key expires is all they tell
about it. The address asked is cut out of the error of a source, because
that of the dust forecast carries the location.
