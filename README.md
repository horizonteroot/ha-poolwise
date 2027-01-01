<p align="center">
  <img src="images/banner.png" alt="PoolWise" width="100%">
</p>

# PoolWise

<!-- ha-marketplace:exclude-start -->
[![Validate](https://github.com/horizonteroot/ha-poolwise/actions/workflows/validate.yml/badge.svg)](https://github.com/horizonteroot/ha-poolwise/actions/workflows/validate.yml)
[![Tests](https://github.com/horizonteroot/ha-poolwise/actions/workflows/tests.yml/badge.svg)](https://github.com/horizonteroot/ha-poolwise/actions/workflows/tests.yml)
<!-- ha-marketplace:exclude-end -->

PoolWise is a Home Assistant integration that keeps the water of a swimming
pool at its best, automatically and safely, with as little product and
electricity as possible. It works out **how many hours to filter** from the
water temperature, keeps **pH and ORP** on their setpoints through a dosing
controller (for example an ESPHome device with peristaltic pumps), follows the
**life and calibration of the probes** and the **level of the product
bottles**, and learns the pool to do all of it better.

<p align="center">
  <img src="docs/images/card-status.png" alt="PoolWise status card" width="360">
  &nbsp;
  <img src="docs/images/card-charts.png" alt="PoolWise chart card" width="500">
</p>

> **PoolWise handles acid and chlorine.** Both products start in shadow
> mode: PoolWise computes, logs and explains every dose it would give, and
> gives none, until you switch a product to automatic. Read
> [Safety](docs/safety.md) before you switch anything to automatic.
> PoolWise does not replace an interlock in the dosing controller itself:
> [add it in its firmware](docs/safety.md#add-a-local-interlock-in-the-controller).

## What it does

- **Filtration hours.** The hours of each day come from the water and the
  weather, with a model that learns the pool, a manual mode and a boost.
  PoolWise publishes the hours, a deadline and an urgency; whoever runs the
  pump follows them. See [Filtration](docs/filtration.md).
- **Acid and chlorine.** A closed loop on the pH and the ORP for pools with
  dosing pumps, behind an interlock with the filtration pump and fixed
  limits, and a suggested dose for products added by hand. See
  [Dosing](docs/dosing.md) and [Safety](docs/safety.md).
- **Probes.** Life, calibrations, a confidence from five tests, a guided
  calibration and checks only when there is a reason. No dose is ever
  worked out from a probe that is not trusted. See [Probes](docs/probes.md).
- **Water tests.** A comparator kit read from a photo, the water balance and
  the total alkalinity. See [The test kit read from a photo](docs/kit-photo.md)
  and [Pool care and tasks](docs/care.md).
- **Bottles.** What is left in each product bottle, from the counters of
  the dosing pumps or a scale. See [Bottles](docs/dosing.md#bottles).
- **Tasks for you.** What only a person can do is in one to-do list, each
  task with what to do, how much, why and how. See
  [Tasks for you](docs/care.md#tasks-for-you).
- **Weather episodes and cleaning.** Rain, thunderstorms, mud rain, wind,
  heat and frost change the plan before, during and after; a guided vacuum,
  backwash and rinse. See [Weather episodes and the cleaning mode](docs/weather.md).
- **Cost.** What the pool costs in electricity and product, and the
  cheapest way to the same water quality. See [Cost](docs/cost.md).
- **Two dashboard cards**, served by the integration itself. See
  [Cards](docs/cards.md).

## Design principles

- **PoolWise decides, SolarSplit runs the pump.** In normal operation PoolWise
  never switches the pump: it publishes sensors that the pump's load in
  SolarSplit uses as external entities. It reads neither prices nor surplus.
  The only exception is the boost. Without SolarSplit everything else works
  the same: see [Without SolarSplit](docs/solarsplit.md#without-solarsplit).
- **Safety is not learned.** The hard limits are fixed and the automatic mode
  can never go past them.
- **Everything starts in shadow mode**: PoolWise computes, logs and explains
  what it would do, without acting, until you switch it to automatic.
- **Everything is configured from the UI**, with help in English and Spanish.
- **Every decision is explained**: status sensors with a translated reason and
  a text sensor that says what PoolWise is doing and why.

## What you need

Required:

- Home Assistant 2026.11 or later.
- The switch of the filtration pump. PoolWise only switches it during a
  boost.
- A water temperature sensor.

Optional, and each one adds something:

- **A dosing controller** (for example an ESPHome device with peristaltic
  pumps): pH and ORP probes, the volume dosed by each pump, their running
  state and the dose and stop actions. Without dosing pumps PoolWise
  suggests the doses and you add the product by hand: see
  [Pools without dosing pumps](docs/dosing.md#pools-without-dosing-pumps).
- **What tells that water is really flowing**: a flow switch or the power
  of the pump.
- **The measures of the pool**, to work out its volume. Without a volume
  PoolWise cannot suggest doses.
- **A weather entity**, official warnings, a secondary probe, a scale under
  each bottle, and a notify action for the warnings.
- **[SolarSplit](docs/solarsplit.md)**, to run the pump on solar surplus and
  in the cheapest hours. Without it everything else works the same: see
  [Without SolarSplit](docs/solarsplit.md#without-solarsplit).

<!-- ha-marketplace:exclude-start -->
## Installation

PoolWise needs Home Assistant 2026.11 or later and is installed from the
Marketplace, the successor of HACS that is built into Home Assistant.

[![Open your Home Assistant instance and open a repository in the Marketplace.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=horizonteroot&repository=ha-poolwise&category=integration)

Or by hand:

1. Go to **Settings > Marketplace** and choose **Add from link**.
2. Paste `https://github.com/horizonteroot/ha-poolwise` and install
   **PoolWise**.

Until PoolWise is in the catalog of the Marketplace, adding it from its
link takes an administrator and a GitHub account connected in the
Marketplace.

The first installation needs no restart of Home Assistant. Every update
does: the Marketplace raises a repair with a restart button.
<!-- ha-marketplace:exclude-end -->

## Set up

[![Open your Home Assistant instance and start setting up a new integration.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=poolwise)

Or go to **Settings → Devices & services → Add integration → PoolWise**.
Everything is configured from the UI; nothing goes into
`configuration.yaml`. In the config flow:

- choose the pump switch and the water temperature sensor;
- choose the entities and the dose and stop actions of your dosing
  controller (the usual ones are suggested);
- enter the measures of the pool;
- in the bottles step, enter what has already been used of the bottles
  fitted now.

Every parameter can be changed later in **Configure**, by section.
[Configuration](docs/configuration.md) explains each step.

## First steps

Nothing changes in your pool when PoolWise is installed:

- the filtration mode is **Automatic**: the hours follow the water and the
  weather, and PoolWise does not switch the pump;
- acid and chlorine are in **shadow**: PoolWise computes and explains the
  doses it would give and calls no dose action.

Two things are active from the first moment: the interlock (if a
peristaltic pump runs with the filtration pump stopped, PoolWise calls the
stop action of the controller), and the bottles and the probes, which only
count and warn.

Then:

1. Add the [cards](#cards) to a dashboard.
2. Log a water test and set the installation date of each probe in
   *Configure → Probes*.
3. Let it run in shadow for a few days and compare what it would do with
   what you do.
4. Hand over the filtration hours, then the acid, then the chlorine, one at
   a time.

[Migrating from automations and helpers](docs/migration.md) goes through
all of it step by step, and through going back.

## Cards

PoolWise brings its own two Lovelace cards, a status card and a chart card.
There is nothing to install: the integration serves them and adds them to
the dashboard resources by itself. To add one, edit a dashboard, press
**Add card** and search for *PoolWise*. Both have a visual editor.
[Cards](docs/cards.md) has every option, the themes and the screenshots.

## Safety

- A peristaltic pump never runs while the filtration pump is stopped: the
  interlock has the highest priority and cannot be configured off.
- The hard limits are fixed and the automatic mode can never go past them.
- With a pump power sensor, a pump that is on and moves no water is
  stopped, and nothing is dosed until you acknowledge the safety stop.
- PoolWise runs in Home Assistant, which can be restarted, lose the
  network or stop. The controller must protect itself: add a local
  interlock in its firmware.

[Safety](docs/safety.md) describes all of it, and what PoolWise does not
protect against.

## Documentation

- [Configuration](docs/configuration.md): the steps of the configuration,
  the pool geometry and the environment.
- [Filtration](docs/filtration.md): the filtration hours, the automatic and
  manual modes, the learned model and the boost.
- [Dosing](docs/dosing.md): the suggested acid and chlorine doses, the
  closed loop, the dose ratio, pools without dosing pumps and the bottles.
- [Pool care and tasks](docs/care.md): the tasks for you, the water test
  and balance, the total alkalinity, the filter and the pump power, the
  suction, the notices and the products added by hand.
- [The test kit read from a photo](docs/kit-photo.md).
- [Cards](docs/cards.md): the status card, the chart card and a dashboard
  view.
- [Entities](docs/entities.md) and [Actions](docs/actions.md).
- [Design](docs/design.md): the architecture, one evaluation step by step
  and the pool model.
- [Safety](docs/safety.md): the interlock, the hard limits and the local
  interlock to add in the firmware of the controller.
- [Volume, acid demand and irradiance](docs/chemistry.md): the formulas, their
  references and the checks against known figures.
- [Using PoolWise with SolarSplit](docs/solarsplit.md): what goes in each
  field of the load, the cooperative mode, living with TankWise, and using
  PoolWise without SolarSplit.
- [SolarSplit coordination protocol](docs/coordination-protocol.md): the
  messages PoolWise and SolarSplit exchange in cooperative mode (the same
  document as in SolarSplit and TankWise).
- [Probes](docs/probes.md): life, calibration, the five tests and the
  confidence, the calibration assistant, health, validation and checks on
  demand.
- [Weather episodes and the cleaning mode](docs/weather.md): the sources
  and which of them work today, what counts as an episode, what changes in
  the plan, and the guided vacuum, backwash and rinse.
- [Cost](docs/cost.md): the prices, what is counted, the cheapest hours,
  the cheapest alternative by hand and the balance of hours and chlorine.
- [Migrating from automations and helpers](docs/migration.md): shadow,
  comparison and activation, step by step.
- [Changelog](CHANGELOG.md).

## Help

Questions, problems and ideas go to the
[issues](https://github.com/horizonteroot/ha-poolwise/issues). For a
problem, say the version of PoolWise and of Home Assistant, what you
expected and what happened, and attach the diagnostics of the integration
(**Settings → Devices & services → PoolWise → ⋮ → Download diagnostics**).

<!-- ha-marketplace:exclude-start -->
## Development

```bash
uv venv --python 3.14 .venv
uv pip install --python .venv/bin/python -r requirements_test.txt
.venv/bin/pytest
.venv/bin/ruff check .
```

The cards are built with `cd frontend && npm ci && npm run build` (see
[frontend/README.md](frontend/README.md)); the `Frontend` workflow fails when
the committed bundle does not match its sources, when it is not valid ES2019
or when the cards do not load in Chromium 80.

The models in `custom_components/poolwise/model/` are pure Python and do not
import Home Assistant. Every user-facing text lives in `tools/texts.py`, in
English and Spanish; run `.venv/bin/python -m tools.build_translations` after
changing it.
<!-- ha-marketplace:exclude-end -->
