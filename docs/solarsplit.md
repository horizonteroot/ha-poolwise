# Using PoolWise with SolarSplit

PoolWise decides **how many hours** the pool needs today and **by when**.
[SolarSplit](https://github.com/horizonteroot/ha-solarsplit) decides **which
hours**: the sunny ones first, the cheapest ones from the grid for what is
missing before the deadline, and surplus only above the guaranteed hours.
PoolWise reads neither prices nor surplus, and in normal operation it never
switches the pump.

There are two ways of working together. With **entities** (the default, and
the only one before 0.8.0) SolarSplit reads the sensors of PoolWise. In
[**cooperative mode**](#cooperative-mode) the two talk to each other, and
PoolWise can also ask for the pump when a dose, a reading or the frost needs
it.

## The load of the pump in SolarSplit

The filtration pump is a relay load in SolarSplit. Open its options and set
these fields:

**Daily objective**

| SolarSplit field | Value |
| --- | --- |
| Minimum hours entity | `sensor.poolwise_guaranteed_hours` |
| Maximum hours entity | `sensor.poolwise_maximum_hours` |
| Deadline entity | `sensor.poolwise_filtration_deadline` |
| Hours done sensor | `sensor.poolwise_filtered_hours_today` |
| Day start | The same as the day start of PoolWise (00:00 by default) |
| Priority until the minimum | Your choice; 1 makes the pump the first to take the surplus until its guaranteed hours are done |

**Control**

| SolarSplit field | Value |
| --- | --- |
| Urgency entity | `binary_sensor.poolwise_urgency` |
| Urgency priority | Your choice; 1 lets a chemical correction go first |

What each one does:

- **Minimum hours**: the hours SolarSplit guarantees before the deadline,
  from the grid if the sun does not give them. PoolWise works them out from
  the water temperature (or the learned model) and raises them, up to the
  configured maximum, while a correction in automatic mode needs circulation.
- **Maximum hours**: the guaranteed hours plus the *extra hours with solar
  surplus* (2 by default). Above the minimum, SolarSplit only runs the pump
  on surplus.
- **Deadline**: a timestamp, the first *deadline* time (17:00 by default)
  after the day starts.
- **Hours done**: PoolWise's own count, boost included, so both integrations
  agree on what is done whoever switched the pump.
- **Urgency**: on while acid or chlorine in automatic mode needs flow to be
  dosed, mixed or measured, or, in the Automatic filtration mode, when the model
  expects an alarm before the pending hours are filtered. It is also on
  when the correction pending does not fit in the guaranteed hours left
  (`acid_capacity`, `chlorine_capacity`): the hours missing are then added
  to the minimum, up to *Maximum extra hours for a chemical correction*
  (2 by default), or only to the maximum when *Chemical correction hours
  from the grid* is off, so that they run on surplus alone. Its `reasons`
  attribute says which, and `extra_hours_needed` and `extra_hours` how
  many hours.

### The urgency never asks for hours that cannot be done

The minimum hours are a promise SolarSplit has to keep before the deadline,
so the urgency only adds to them **what still fits between now and the
deadline**:

- **Minimum hours** = the hours of the day (automatic, basic or forced) + the part of
  the urgency's extra hours that the pump can still do before the deadline.
  What it can still do is the hours already filtered today plus the time
  left to the deadline, less a quarter of an hour of margin, rounded down
  to the half hour.
- **What does not fit goes to the maximum hours** only, so it runs on
  surplus. After the deadline the urgency raises the maximum alone.
- The minimum never goes below the rule of the day, and what was added to
  it earlier in the day, with time ahead, stays: it is not lowered in the
  afternoon, and it is not raised above what is possible either.

`binary_sensor.poolwise_urgency` works as before: it is on for the same
reasons and for as long, whatever happens to the hours.

`sensor.poolwise_guaranteed_hours` says where its hours come from:

| Attribute | Meaning |
|-----------|---------|
| `rule_hours`, `rule_reason` | Hours of the day before the urgency and why (`automatic`, `winter`, `temperature`, `manual`...) |
| `urgency_hours_guaranteed` | Extra hours of the urgency that fitted before the deadline: they are in the minimum |
| `urgency_hours_to_maximum` | Extra hours that did not fit: they are only in the maximum |

An example, from a real winter day with a rule of 2 hours and the deadline
at 17:00. At 15:37, with the 2 hours done, a correction asked for 1.5 hours
more and 1 h 23 min were left:

| | Minimum | Maximum | At 17:00, with 3.38 h filtered |
|---|---|---|---|
| Up to 0.7.4 | 2 + 1.5 = 3.5 h | 5.5 h | Not met: 3.5 h could not be done any more |
| Now | 2 + 1 = 3 h | 3 + 2 + 0.5 = 5.5 h | Met; the half hour left runs on surplus |

The same urgency at 9:00 would have raised the minimum to 3.5 h: there was
the whole day to do them.

The fixed hours and deadline of the load in SolarSplit are no longer used
once the entities are set.

## What PoolWise needs from SolarSplit

Two optional fields in *Configure → Filtration pump* of PoolWise:

| PoolWise field | SolarSplit entity | What for |
| --- | --- | --- |
| SolarSplit Manage switch | The *Manage* switch of the pump's load | A boost turns it off so that SolarSplit does not switch the pump off, and restores it when the boost ends or is cancelled, once the pump is seen off and after a short settling margin ([how](../README.md#how-a-boost-hands-the-control-back)) |
| SolarSplit plan sensor | The *Estimated cost* sensor of the pump's load (its `plan` attribute holds the planned hours) | The status card draws the plan of the day: hours with solar surplus and hours from the grid |

## Cooperative mode

With SolarSplit 0.13.0 or later, PoolWise can be a **participant** of the
SolarSplit coordination protocol
([coordination-protocol.md](coordination-protocol.md), the same document in
both repositories) with the profile of a relay load (`switched`). In a
cooperative session **SolarSplit is the only one that switches the pump**:
PoolWise tells it what the water needs and asks for what it cannot wait for,
and never touches the pump switch nor the *Manage* switch of the load.

### Turning it on

1. Set up the load of the pump in SolarSplit as described above (the entities
   are still used whenever the session is not cooperative).
2. In SolarSplit: *Configure → Cooperative mode* on.
3. In PoolWise: *Configure → Energy coordination (SolarSplit)* → *Cooperative
   mode* on.

It is **off by default** on both sides. When PoolWise finds a SolarSplit that
manages its pump and the mode is off here, a repair notice says it is
available; nothing turns it on by itself. PoolWise finds SolarSplit on its
own: a loaded SolarSplit entry whose load switches the pump switch of
PoolWise (or an entity of the same device).

`sensor.poolwise_coordination` shows the session:

| State | Meaning |
| --- | --- |
| `independent` | No SolarSplit that manages this pump, or no protocol version in common (a repair issue asks to update) |
| `proposed` | Both are there, and cooperative mode is off on one side |
| `cooperative` | Both on: the messages below are exchanged |
| `degraded` | No heartbeat from SolarSplit for 5 minutes: PoolWise works on its own until it comes back, and the session is then restored by itself |

Its attributes say whether SolarSplit switches the pump now (`managed`, and
`unmanaged_reason` when it does not: shadow mode, the master switch,
*Manage* off, a manual change...), the requests in force (`runs`, `holds`,
`active_request`), the last one refused and why (`last_result`), the stop
SolarSplit announced (`stop_notice`), the plan of the load (`plan`) and what
the energy policy decided (`energy_policy`, `grid_policy`,
`water_very_bad`).

**Outside a cooperative session, and whenever SolarSplit says it does not
switch the pump, PoolWise works exactly as it does without the protocol**:
the entities above, Boost through the *Manage* switch, and no request at
all. The interlock is the same with or without the protocol: a peristaltic
pump never runs with the filtration pump stopped.

### What PoolWise sends

- **The need of the day** (`load_need`): guaranteed hours, maximum hours,
  deadline, hours done and the energy policy for the grid hours (below). It
  replaces the entities of the daily objective of the load.
- **The urgency** (`urgency`), of the kind `water_quality`, or `frost` while
  the frost protection wants the pump running.
- **Run requests** (`run_request`), each with its reason: `boost` (the Boost
  button and action), `dose` (a dose asked by hand with the pump stopped, or
  an automatic correction with no run planned in the next 3 hours),
  `reading` (no valid pH or ORP reading for *Ask for a reading after* hours,
  12 by default, or after heavy rain), `shock` and `frost`. Cancelling Boost
  cancels its request.
- **Holds** (`hold`): when a dose starts, PoolWise asks SolarSplit not to
  stop the pump for the dose, its mixing wait and the reading that checks
  it, up to *Longest hold for a dose* (60 minutes by default; keep it at or
  below the *Longest hold* of the load in SolarSplit). The hold is released
  when that time is over or the dose fails. A product poured in by hand and
  logged with the pump running asks for a hold of its own (`manual_mix`)
  for its mixing time, under the same limit; it never starts the pump, and
  if SolarSplit shortens or refuses it you are told once.
- **Safety stop** (`safety_stop`): the pump is on and moves no water (see
  [the filter and the pump power](../README.md#filter-and-pump-power)).
  SolarSplit stops it at once and nothing starts it again until it is
  acknowledged, here or in SolarSplit.

### Doses never start into a pump that is about to stop

- An automatic dose only starts with the pump running (as always) **and its
  hold granted**. Doses therefore happen inside the hours SolarSplit plans
  (`load_plan`), and the hold keeps the pump on past the end of a planned
  period when the mixing needs it.
- When SolarSplit announces a stop (`stop_notice`) before the dose would
  end, the dose is not started unless a hold is granted first.
- A request refused, or a hold broken while dosing, means **no dose**: the
  peristaltic pump is stopped if it was running, and the reason (for example
  `water_heater_priority`: hot water at risk comes first) is in the
  explanation sensor, in the `refusal` attribute of
  `sensor.poolwise_<product>_dose` and on the card. PoolWise asks again a few
  minutes later.
- **Chlorine at dusk** (on by default): the automatic chlorine waits for the
  sun to go down, when sunlight no longer burns it off, unless the water is
  very bad or the energy policy is *Saving*. If no pump run is planned then,
  PoolWise asks for one.

### Energy policy

`select.poolwise_energy_policy` (also usable from automations):

| Option | Guaranteed hours | Hours from the grid outside the cheapest |
| --- | --- | --- |
| **Automatic** (default) | Rule of the day plus the extra of a correction | Only in summer (water above the *winter* temperature) **and** with very bad water |
| **Quality first** | The same | Whenever the water needs it |
| **Saving** | Rule of the day only, in the cheapest hours | Never: the extra of a correction runs on surplus alone, and PoolWise asks for no dose or reading runs |

*Very bad water* is a pH above *Very bad water: pH above* (7.8 by default)
or an ORP below *Very bad water: ORP below* (the low end of the ORP range by
default). The policy travels in `load_need` as `cheapest` or `grid_allowed`;
SolarSplit only uses the grid outside the cheapest hours while the urgency
is `critical` and guaranteed hours are missing.

### Order of the objectives

Safety first (the interlock, the safety stop, frost), then hot water (the
requests of PoolWise give way to a water heater at risk, with the reason
`water_heater_priority`), then the quality of the water, then the cost.

## Living with a water heater (TankWise)

[TankWise](https://github.com/horizonteroot/ha-tankwise) does for a water
heater what PoolWise does for the pool, and it also hands the execution to
SolarSplit. The two do not know about each other and do not need to: each
publishes the needs of its own load and SolarSplit shares the surplus between
them by priority.

A setting that works well, after the example of the SolarSplit
documentation:

| Load | Priority | Priority until the minimum | Urgency priority |
| --- | --- | --- | --- |
| Pool pump (PoolWise) | 3 | 1 | 1 |
| Water heater (TankWise) | 2 | | 1 |

- Until its guaranteed hours are done, the pump (about 530 W) takes the
  surplus first and the heater the rest.
- After that the heater goes first until it is hot, and the pump filters its
  extra hours on what is left.
- An urgency of either one wins over the other's normal priority. With the
  same urgency priority, SolarSplit breaks the tie by its own rules.

Each boost only touches its own load: the boost of PoolWise turns off the
*Manage* switch of the pump, never the heater's, and the other way round.

## Without SolarSplit

Everything in PoolWise works the same except the choice of the hours: the
chemistry, the interlock, the probes, the bottles, the model and the cards do
not depend on SolarSplit. You only need something that runs the pump for the
guaranteed hours. Two ways:

**A schedule or timer you already have.** Keep it, and let the pump run at
least as long as `sensor.poolwise_guaranteed_hours` says on the hottest days.
PoolWise counts the hours and doses while there is flow.

**An automation that follows PoolWise.** It starts the pump at a fixed time
and stops it when the hours are done; the urgency starts it too.

```yaml
automation:
  - alias: Pool filtration from PoolWise
    mode: restart
    triggers:
      - trigger: time
        at: "10:00:00"
        id: start
      - trigger: state
        entity_id: binary_sensor.poolwise_urgency
        to: "on"
        id: start
      - trigger: template
        value_template: >-
          {{ states('sensor.poolwise_filtered_hours_today') | float(0)
             >= states('sensor.poolwise_guaranteed_hours') | float(24) }}
        id: done
    conditions:
      - condition: state
        entity_id: binary_sensor.poolwise_boost_active
        state: "off"
    actions:
      - choose:
          - conditions:
              - condition: trigger
                id: start
              - condition: template
                value_template: >-
                  {{ states('sensor.poolwise_filtered_hours_today') | float(0)
                     < states('sensor.poolwise_guaranteed_hours') | float(0)
                     or is_state('binary_sensor.poolwise_urgency', 'on') }}
            sequence:
              - action: switch.turn_on
                target:
                  entity_id: switch.pool_pump
          - conditions:
              - condition: trigger
                id: done
              - condition: state
                entity_id: binary_sensor.poolwise_urgency
                state: "off"
            sequence:
              - action: switch.turn_off
                target:
                  entity_id: switch.pool_pump
```

Leave the *SolarSplit Manage switch* and the *plan sensor* empty in PoolWise.
The boost then simply switches the pump on and off.
