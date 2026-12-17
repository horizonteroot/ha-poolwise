# Using PoolWise with SolarSplit

PoolWise decides **how many hours** the pool needs today and **by when**.
[SolarSplit](https://github.com/horizonteroot/ha-solarsplit) decides **which
hours**: the sunny ones first, the cheapest ones from the grid for what is
missing before the deadline, and surplus only above the guaranteed hours.
PoolWise reads neither prices nor surplus, and in normal operation it never
switches the pump.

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
  dosed, mixed or measured, or, with the smart mode acting, when the model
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

- **Minimum hours** = the hours of the rule (basic or smart) + the part of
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
| `rule_hours`, `rule_reason` | Hours of the rule of the day and why (`winter`, `temperature`, `smart`...) |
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
