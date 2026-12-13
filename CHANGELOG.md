# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.1.0] - 2026-12-13

First version: the core (phase 1 of 6).

### Added

- Config flow in four steps (filtration pump, dosing controller, environment
  and bottles) and options by section, with help in English and Spanish. The
  usual entities and actions of an ESPHome dosing controller are suggested
  when they exist.
- **Valid water temperature**: the probe is only trusted when the pump has
  been running for 10 minutes. The last valid reading is kept across restarts
  and goes stale after 48 hours.
- **Filtration hours, basic mode**: guaranteed hours = temperature / 2,
  rounded to half an hour, between 2 and 12 hours; winter hours below 15 °C;
  fallback hours without a valid temperature; away hours while the house is
  not occupied. The hours are frozen when the filtration day starts and only
  recalculated when the temperature moves 2 °C.
- **Sensors for SolarSplit**: guaranteed hours, maximum hours, deadline,
  hours filtered today (own count, boost included) and urgency.
- **Boost**: button, duration number, cancel button and the `poolwise.boost`
  and `poolwise.cancel_boost` actions. The SolarSplit *Manage* switch is
  turned off for the boost and restored afterwards. It survives a restart.
- **Bottles**: remaining volume and level, average daily consumption, days
  remaining and a *Bottle low* sensor for each product, from the increments
  of the cumulative counters of the controller (a counter that goes back to
  zero does no harm). Warnings when a bottle gets low and when it is empty,
  sent once. *New bottle* button and `poolwise.new_bottle` action.
- Status and explanation sensors: what PoolWise is doing and why, in the
  language of Home Assistant.
- Diagnostics with the configuration and the state of the models.

### When updating

- New installation: add the integration from **Settings → Devices &
  services**. In the bottles step, enter what has already been used of the
  bottles fitted now.
- To let SolarSplit run the pump with these hours, set the daily objective of
  its load to the PoolWise sensors (see the README).
