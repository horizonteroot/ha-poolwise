# Design

How PoolWise is built and what its pool model does. For what can go wrong
and how it is contained, see [Safety](safety.md).

## Principles

1. **PoolWise decides, SolarSplit runs the pump.** PoolWise publishes hours,
   a deadline and an urgency; it never switches the pump, except for a boost.
   In cooperative mode it does not even do that: it asks SolarSplit, through
   the coordination protocol, and SolarSplit switches.
2. **Safety, then hot water, then the water of the pool, then the cost.**
   That is the order in which the objectives give way to each other.
3. **Safety is not learned.** The interlock, the dose limits and the credible
   ranges are fixed code paths that no learned value can reach.
4. **Everything starts in shadow mode.** Filtration, acid and chlorine each
   have their own mode and each starts computing without acting.
5. **Everything is configured from the UI** and explained in the language of
   Home Assistant.

## Layout

```
custom_components/poolwise/
├── model/            pure Python, no Home Assistant imports
│   ├── filtration.py   valid water temperature, hours of the day, hours filtered
│   ├── chemistry.py    the dosing loop: when, how much, what it answered
│   ├── probes.py       life, calibrations, the five tests, confidence
│   ├── bottles.py      volume used from a counter that may restart
│   ├── auto_hours.py   automatic hours: weather factor, quality adjustment, limits
│   ├── pool.py         the pool model that the automatic mode learns from
│   ├── water_balance.py  Langelier index, stabiliser, turnover, frost, safe to swim
│   ├── manual_chlorine.py  chlorine by hand: free chlorine from the ORP, amount to add
│   ├── manual_products.py  tablets and granules: amounts and side effects
│   ├── filter_power.py   the filter and the flow from the power of the pump
│   ├── energy_policy.py  what the energy policy lets the grid be used for
│   └── alerts.py       debounced warnings, sent once
├── coordinator.py    reads the sources, runs the models, owns the state
├── dosing.py         the interlock and the calls to the dosing controller
├── probe_health.py   calibration buttons, references, guided check
├── hours.py          the automatic hours of the day and the manual mode
├── smart.py          feeds the pool model, forecast, history import
├── boost.py          the only place that switches the pump
├── coordination.py   the session with SolarSplit: hello, heartbeat, states
├── pump_link.py      what is asked of SolarSplit: need, runs, holds, safety stop
├── care.py           probes, frost, rain, balance, filter, shock, chlorine by hand
├── frontend.py       serves the cards and registers the resource
├── websocket_api.py  what the cards ask for
└── sensor.py, binary_sensor.py, button.py, number.py, select.py, switch.py
frontend/             sources of the cards (TypeScript and Lit)
tools/texts.py        every user-facing text, English and Spanish
```

The models take plain values and the time as arguments, so they are tested
without Home Assistant (`tests/model/`). The integration tests
(`tests/integration/`) run them on a real Home Assistant core.

## One evaluation

The coordinator evaluates every 60 seconds and at once when a source changes
(pump, water temperature, occupancy, counters). The interlock does not wait
for it: it has its own state listeners. Each evaluation, in order:

1. **Pump**: is water flowing, and since when.
2. **Hours filtered** of the filtration day.
3. **Water temperature**: a reading only counts after the pump has run for
   10 minutes; the last valid one is kept for 48 hours.
4. **Bottles**: increments of the counters of the controller, which also tell
   the dosing loop how much was really dosed.
5. **Dosing loop**: valid readings, the decision of each product, the dose.
6. **Probes**: the tests are fed with the valid readings.
7. **Pool model**: the day is collected; when it ends it is learned.
8. **Hours of the day**: frozen when the day starts, worked out again when
   the temperature moves 2 °C, the house becomes empty or occupied, the mode
   changes or the options change.
9. **Pool care**: the probes that are not trusted, frost, rain, the water
   balance, the filter and the power of the pump, the shock, the tablets
   and what to add by hand, and whether the pool is safe to swim in.
10. **Urgency**: a correction that needs flow, or an alarm the model expects.
11. **SolarSplit**, in a cooperative session: the need of the day and the
    urgency are sent, and a run is asked for when a reading or a correction
    cannot wait.

## The cooperative mode

`coordination.py` keeps the session: it finds the loaded SolarSplit entry
that switches the same pump, greets it, beats every 60 seconds and works out
the state (`independent`, `proposed`, `cooperative`, `degraded`). It imports
nothing from SolarSplit: the contract is
[coordination-protocol.md](coordination-protocol.md), byte for byte the same
file in the three repositories.

`pump_link.py` is everything PoolWise asks for. A request is answered in the
same bus callback that sent it, often in the middle of an evaluation, so an
answer never evaluates by itself: it marks the coordinator to evaluate
again right after. Three rules keep the two ways of working apart:

- `link.managed` is true only in a cooperative session in which SolarSplit
  says it switches the pump. Everything else checks that one flag, and when
  it is false PoolWise does what it did before the protocol existed.
- A dose passes through a gate (`DosingManager._hold_gate`) that returns at
  once outside the cooperative mode and otherwise wants a hold granted that
  covers the dose.
- The interlock listens to the pump and to the peristaltic pumps on its own,
  below all of this: it is the same code with or without the protocol.

The state is saved in `.storage` (versioned), 30 seconds after a change and
immediately on a boost, a reset or an unload.

## The dosing loop

For each product, the first of these that applies is its status:

off → management off → dosing → probe being checked → pump stopped, waiting
for flow (15 min), no reading, stale reading, reading out of its credible
range or reading still drifting after the pump start → mixing → blocked → in band (or a reading on the side the product
cannot correct) → pH first, or pH too high for chlorine (7.8) → probe not
trusted → bottle empty → daily limit → pause between products → waiting to
retry a dose that did not start → dose asked for (or "would dose" in shadow,
or "not configured" without the actions of the controller).

A dose is sized as *error ÷ learned response*, between the minimum and the
maximum dose and within what is left of the daily limit. The response is the
median of the last 12 doses that had an effect (at least 2); for chlorine it
is normalised by the share of hypochlorous acid at the pH and temperature of
the dose, since the same chlorine moves the ORP less at a high pH. After the
mixing time the reading is compared with the one before the dose: *effective*,
*no effect* or *reversed*. Two in a row that are not effective block the
product.

Every decision is kept (the last 60) and shown in the diagnostics.

## The pool model

One sample is collected a day and learned when the filtration day ends
(`model/pool.py`). Readings of a probe whose confidence is low are dropped.

| Part | Output | Features | Prior |
| --- | --- | --- | --- |
| Thermal | Change of the water in a day (°C) | 1, air − water, UV index, hours of pump | 0.15 °C per °C |
| pH | Rise of the pH in a day | 1, water − 25 °C, hours of pump | 0.05 a day |
| Chlorine | Fall of the ORP in a day (mV) | 1, water − 25 °C, UV index, hours of bathers, hours of rain | 30 mV a day |
| Filtration | Hours for each 2 °C band of water | hours filtered, stable or not | the basic rule |

**Regressions.** The first three are linear models fitted by recursive least
squares with exponential forgetting (0.98 a day: half the weight is in the
last 35 days), so the model follows the seasons. An error beyond three times
the usual one is clipped (Huber), so one odd day does not move it. The acid
and the chlorine dosed that day are taken out with the response learned by
the dosing loop; a day with doses and no known response teaches nothing.

**Filtration table.** A day is *stable* when at least 90 % of the valid
readings of pH and ORP were inside their ideal bands and there was no alarm,
block or daily limit. For the band of the day's temperature:

- stable at the proposed hours (or fewer), three days in a row: half an hour
  less;
- not stable at the proposed hours (or fewer): one hour more than what was
  filtered, and that level plus half an hour becomes a floor for 60 days;
- stable with more hours than proposed (solar surplus): nothing is learned.

So the hours go down slowly, with evidence, and up at once. In shadow the
model can only propose one step below what is actually filtered.

**Confidence.** Each part is `learning` (fewer than 3 samples), `low`,
`medium` (7 samples) or `high` (21 samples and a small usual error); the
model as a whole is as good as its weakest part.

**Forecast.** The water of tomorrow is today's plus the thermal change with
tomorrow's air temperature and UV index from the weather entity, or today's
air without one.

**History import.** The first start reads up to a year of daily long-term
statistics (water, air, UV, pH, ORP and the two counters) and learns the
thermal, pH and chlorine parts from them. The filtration table is not
imported: the history does not say whether a day was stable because of its
hours.

### Hard limits of the model

| What | Limit |
| --- | --- |
| Learned hours | Between the configured minimum and maximum; never below the configured share of the basic rule (50 % by default) |
| Winter, away and fallback hours | Not learned |
| Change of the water in a day | ±3 °C |
| pH drift | −0.3 to +0.8 a day |
| Chlorine demand | −50 to +400 mV a day |
| Mixing time from the settling of the probe | 20 to 180 minutes |
| Doses | Minimum, maximum and daily limit of the options, always |
| Interlock | Does not read the model |

## The cards

`frontend.py` serves `frontend/poolwise-card.js` at
`/poolwise/poolwise-card.js` and adds it to the dashboard resources, with a
hash of the bundle in the URL so that a new bundle is never served from a
stale cache. The cards ask two websocket commands:

- `poolwise/entries`: the loaded entries, for the editor;
- `poolwise/config`: the entities of an entry by key (so renamed entities
  still work), the source entities worth drawing and the bands of pH and ORP.

Everything else comes from the states, the history and the long-term
statistics of Home Assistant.

## Texts

`tools/texts.py` holds every text of the UI as an (English, Spanish) pair and
`python -m tools.build_translations` writes `strings.json` and
`translations/`. A test fails when they are out of date. The notifications
and the explanation sensor are in `messages.py`.
