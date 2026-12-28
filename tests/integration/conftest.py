"""Fixtures for the PoolWise integration tests."""

from __future__ import annotations

import asyncio
from collections.abc import Generator
from datetime import timedelta
from typing import Any, ClassVar
from unittest.mock import PropertyMock, patch

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.util import dt as dt_util
import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
    async_mock_service,
)

from custom_components.poolwise.const import (
    CONF_ACID_CAPACITY,
    CONF_ACID_CAPACITY_UNIT,
    CONF_ACID_COUNTER,
    CONF_ACID_DOSE_ACTION,
    CONF_ACID_PUMP_STATE,
    CONF_ACID_STOP_ACTION,
    CONF_CHLORINE_CAPACITY,
    CONF_CHLORINE_CAPACITY_UNIT,
    CONF_CHLORINE_COUNTER,
    CONF_CHLORINE_DOSE_ACTION,
    CONF_CHLORINE_PUMP_STATE,
    CONF_CHLORINE_STOP_ACTION,
    CONF_MANAGE_SWITCH,
    CONF_OCCUPANCY_ENTITY,
    CONF_ORP_SENSOR,
    CONF_PH_SENSOR,
    CONF_POOL_DEPTH_MAX,
    CONF_POOL_DEPTH_MIN,
    CONF_POOL_LENGTH,
    CONF_POOL_SHAPE,
    CONF_POOL_STEPS_DEPTH,
    CONF_POOL_STEPS_RADIUS,
    CONF_POOL_WIDTH,
    CONF_PUMP_SWITCH,
    CONF_WATER_TEMPERATURE_SENSOR,
    CONF_WEATHER_DUST,
    CONFIG_ENTRY_MINOR_VERSION,
    CONFIG_ENTRY_VERSION,
    DEFAULT_PARAMETERS,
    DEFAULT_SETTINGS,
    DOMAIN,
    SETTING_FILTRATION_MODE,
)
from custom_components.poolwise.dosing import DosingManager
from custom_components.poolwise.notifier import Notifier

PUMP = "switch.pool_pump"
WATER = "sensor.pool_temp"
MANAGE = "switch.pool_pump_manage"
PH = "sensor.ph"
ORP = "sensor.orp"
ACID_COUNTER = "sensor.ph_total_volume_dosed"
CHLORINE_COUNTER = "sensor.cl_total_volume_dosed"
ACID_PUMP = "binary_sensor.pump_state_ph"
CHLORINE_PUMP = "binary_sensor.pump_state_cl"
OCCUPANCY = "input_boolean.home_occupied"

ACID_DOSE = "esphome.pool_controller_ph_dose_volume_over_time"
ACID_STOP = "esphome.pool_controller_ph_stop_dosing"
CHLORINE_DOSE = "esphome.pool_controller_cl_dose_volume_over_time"
CHLORINE_STOP = "esphome.pool_controller_cl_stop_dosing"

SOURCES = {
    CONF_PUMP_SWITCH: PUMP,
    CONF_WATER_TEMPERATURE_SENSOR: WATER,
    CONF_MANAGE_SWITCH: MANAGE,
    CONF_PH_SENSOR: PH,
    CONF_ORP_SENSOR: ORP,
    CONF_ACID_COUNTER: ACID_COUNTER,
    CONF_CHLORINE_COUNTER: CHLORINE_COUNTER,
    CONF_ACID_PUMP_STATE: ACID_PUMP,
    CONF_CHLORINE_PUMP_STATE: CHLORINE_PUMP,
    CONF_ACID_DOSE_ACTION: ACID_DOSE,
    CONF_ACID_STOP_ACTION: ACID_STOP,
    CONF_CHLORINE_DOSE_ACTION: CHLORINE_DOSE,
    CONF_CHLORINE_STOP_ACTION: CHLORINE_STOP,
    CONF_OCCUPANCY_ENTITY: OCCUPANCY,
}

# An 8 x 4 m pool with Roman steps at the shallow end, 1.05 to 1.6 m deep
# on a continuous slope: about 43 m3.
POOL = {
    CONF_POOL_SHAPE: "rectangular",
    CONF_POOL_LENGTH: 8.0,
    CONF_POOL_WIDTH: 4.0,
    CONF_POOL_DEPTH_MIN: 1.05,
    CONF_POOL_DEPTH_MAX: 1.6,
    CONF_POOL_STEPS_RADIUS: 1.25,
    CONF_POOL_STEPS_DEPTH: 0.6,
}


@pytest.fixture
def entity_registry_enabled_by_default() -> Generator[None]:
    """Create the entities that are disabled by default as enabled."""
    with patch(
        "homeassistant.helpers.entity.Entity.entity_registry_enabled_default",
        new_callable=PropertyMock,
        return_value=True,
    ):
        yield


@pytest.fixture(autouse=True)
def filtration_mode_default(
    request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Run with the automatic hours in shadow unless a test asks otherwise.

    The tests of everything else expect the hours of the water temperature
    rule. A test marked ``automatic_default`` gets the real default.
    """
    if request.node.get_closest_marker("automatic_default"):
        return
    monkeypatch.setitem(DEFAULT_SETTINGS, SETTING_FILTRATION_MODE, "automatic_shadow")


@pytest.fixture(autouse=True)
def notice_policy(
    request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Send every notice at once unless a test asks for the real policy.

    The tests of everything else look at what a notice says, not at when it
    may be sent. A test marked ``notice_policy`` gets the waits and limits.
    """
    if request.node.get_closest_marker("notice_policy"):
        return
    monkeypatch.setattr(Notifier, "policy", False)


@pytest.fixture(autouse=True)
def chlorine_gate(
    request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Let the chlorine be dosed by itself unless a test asks for the gate.

    Since 0.8.22 the automatic chlorine needs a recent test of the free
    chlorine and stops at a cap. The tests of everything else are about the
    loop itself: for them the pool always has room. A test marked
    ``chlorine_gate`` gets the real thing.
    """
    if request.node.get_closest_marker("chlorine_gate"):
        return
    monkeypatch.setattr(DosingManager, "_chlorine_gate", lambda self, now: ({}, {}))


@pytest.fixture(autouse=True)
def no_dust_forecast(monkeypatch: pytest.MonkeyPatch) -> None:
    """The dust forecast is off unless a test asks for it: no network."""
    monkeypatch.setitem(DEFAULT_PARAMETERS, CONF_WEATHER_DUST, False)


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations: None) -> None:
    """Enable loading the custom integration in every test."""


def set_sources(
    hass: HomeAssistant,
    *,
    pump: str = "off",
    water: str = "24.0",
    manage: str = "on",
    ph: str = "7.4",
    orp: str = "700",
    acid_counter: str = "1000",
    chlorine_counter: str = "3000",
    acid_pump: str = "off",
    chlorine_pump: str = "off",
    occupancy: str = "on",
) -> None:
    """Create the states of the source entities."""
    hass.states.async_set(PUMP, pump)
    hass.states.async_set(WATER, water, {"unit_of_measurement": "°C"})
    hass.states.async_set(MANAGE, manage)
    hass.states.async_set(PH, ph)
    hass.states.async_set(ORP, orp, {"unit_of_measurement": "mV"})
    hass.states.async_set(ACID_COUNTER, acid_counter, {"unit_of_measurement": "mL"})
    hass.states.async_set(
        CHLORINE_COUNTER, chlorine_counter, {"unit_of_measurement": "mL"}
    )
    hass.states.async_set(ACID_PUMP, acid_pump)
    hass.states.async_set(CHLORINE_PUMP, chlorine_pump)
    hass.states.async_set(OCCUPANCY, occupancy)


# Bottles of 20 L, as every installation had before bottles could be sized by
# weight: the tests that are not about the size of a bottle count in litres.
BOTTLES = {
    CONF_ACID_CAPACITY: 20.0,
    CONF_ACID_CAPACITY_UNIT: "l",
    CONF_CHLORINE_CAPACITY: 20.0,
    CONF_CHLORINE_CAPACITY_UNIT: "l",
}


@pytest.fixture
def entry_options() -> dict[str, Any]:
    """Options of the config entry of the tests."""
    return {**DEFAULT_PARAMETERS, **SOURCES, **BOTTLES}


@pytest.fixture
def mock_entry(entry_options: dict[str, Any]) -> MockConfigEntry:
    """Return a PoolWise config entry (not yet added to hass)."""
    return MockConfigEntry(
        domain=DOMAIN,
        title="PoolWise",
        version=CONFIG_ENTRY_VERSION,
        minor_version=CONFIG_ENTRY_MINOR_VERSION,
        data={"name": "PoolWise"},
        options=entry_options,
    )


@pytest.fixture
def switch_calls(hass: HomeAssistant) -> list[ServiceCall]:
    """Mock homeassistant.turn_on/off; the calls change the state like a switch."""
    calls: list[ServiceCall] = []

    def _apply(state: str):
        async def _handler(call: ServiceCall) -> None:
            calls.append(call)
            entity_ids = call.data["entity_id"]
            if isinstance(entity_ids, str):
                entity_ids = [entity_ids]
            for entity_id in entity_ids:
                hass.states.async_set(entity_id, state)

        return _handler

    hass.services.async_register("homeassistant", "turn_on", _apply("on"))
    hass.services.async_register("homeassistant", "turn_off", _apply("off"))
    return calls


@pytest.fixture
def controller_calls(hass: HomeAssistant) -> dict[str, list[ServiceCall]]:
    """Mock the dose and stop actions of the dosing controller."""
    return {
        action: async_mock_service(hass, *action.split(".", 1))
        for action in (ACID_DOSE, ACID_STOP, CHLORINE_DOSE, CHLORINE_STOP)
    }


async def setup_entry(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    """Add and set up the entry."""
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


def checked(entry: MockConfigEntry, *probes: str) -> None:
    """Say the probes agreed with a reference just now.

    A large dose by hand from a probe alone waits for a reference of the
    last 24 hours: with this the amount is given, as after a real check.
    """
    now = dt_util.utcnow().isoformat()
    for probe in probes or ("ph", "orp"):
        entry.runtime_data.probes.lifecycle[probe].checks.append(
            {
                "at": now,
                "source": "kit",
                "value": None,
                "reading": None,
                "deviation": 0.0,
                "agreed": True,
            }
        )


def seen_low(entry: MockConfigEntry, ph: float, days: float = 1.0) -> None:
    """Say the probe already read this pH, settled, some days ago.

    A pH increaser is only suggested from a pH seen low on two different
    days (or by a test): with this the reading of now is the second one.
    """
    at = dt_util.utcnow() - timedelta(days=days)
    entry.runtime_data.care.ph_days.append(
        {
            "day": dt_util.as_local(at).date().isoformat(),
            "at": at.isoformat(),
            "value": ph,
        }
    )


async def advance(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, **delta: float
) -> None:
    """Move the clock forward in steps of at most one minute."""
    remaining = timedelta(**delta)
    step = timedelta(minutes=1)
    while remaining > timedelta(0):
        tick = min(step, remaining)
        freezer.tick(tick)
        async_fire_time_changed(hass)
        await hass.async_block_till_done()
        remaining -= tick


class FakeDoser:
    """A dosing controller: its actions move the pump states and the counters."""

    PUMPS: ClassVar = {"acid": ACID_PUMP, "chlorine": CHLORINE_PUMP}
    COUNTERS: ClassVar = {"acid": ACID_COUNTER, "chlorine": CHLORINE_COUNTER}

    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass
        self.calls: list[tuple[str, dict[str, Any]]] = []
        self.stop_works = True
        self.dose_starts = True
        for product, dose, stop in (
            ("acid", ACID_DOSE, ACID_STOP),
            ("chlorine", CHLORINE_DOSE, CHLORINE_STOP),
        ):
            hass.services.async_register(
                *dose.split(".", 1), self._handler(f"{product}_dose", product, "on")
            )
            hass.services.async_register(
                *stop.split(".", 1), self._handler(f"{product}_stop", product, "off")
            )

    def _handler(self, name: str, product: str, state: str):
        async def _handle(call: ServiceCall) -> None:
            self.calls.append((name, dict(call.data)))
            works = self.dose_starts if state == "on" else self.stop_works
            if works:
                self.hass.states.async_set(self.PUMPS[product], state)

        return _handle

    def names(self) -> list[str]:
        """Names of the actions called so far."""
        return [name for name, _ in self.calls]

    def doses(self) -> list[tuple[str, dict[str, Any]]]:
        """Dose actions called so far."""
        return [call for call in self.calls if call[0].endswith("_dose")]

    async def finish(self, product: str, volume: float) -> None:
        """The peristaltic pump ends its dose: counter up, pump state off."""
        counter = self.COUNTERS[product]
        total = float(self.hass.states.get(counter).state) + volume
        self.hass.states.async_set(counter, str(total), {"unit_of_measurement": "mL"})
        self.hass.states.async_set(self.PUMPS[product], "off")
        await self.hass.async_block_till_done()


@pytest.fixture
def doser(hass: HomeAssistant) -> FakeDoser:
    """Return a fake dosing controller."""
    return FakeDoser(hass)


async def set_mode(hass: HomeAssistant, product: str, mode: str) -> None:
    """Set the mode of a product."""
    await hass.services.async_call(
        "select",
        "select_option",
        {"entity_id": f"select.poolwise_{product}_mode", "option": mode},
        blocking=True,
    )
    await hass.async_block_till_done()


def report(
    hass: HomeAssistant, *, ph: float | None = None, orp: float | None = None
) -> None:
    """The probes report (a fresh reading, even with the same value)."""
    if ph is not None:
        hass.states.async_set(PH, str(ph), force_update=True)
    if orp is not None:
        hass.states.async_set(
            ORP, str(orp), {"unit_of_measurement": "mV"}, force_update=True
        )


async def run(
    hass: HomeAssistant,
    freezer: FrozenDateTimeFactory,
    minutes: int,
    *,
    ph: float | None = None,
    orp: float | None = None,
) -> None:
    """Let minutes pass with the probes reporting every minute."""
    for _ in range(minutes):
        freezer.tick(timedelta(minutes=1))
        report(hass, ph=ph, orp=orp)
        async_fire_time_changed(hass)
        await hass.async_block_till_done()


_DOSE_TASKS: list[asyncio.Task[Any]] = []


@pytest.fixture(autouse=True)
async def cancel_pending_doses() -> Any:
    """Cancel the dose actions a test left waiting."""
    yield
    for task in _DOSE_TASKS:
        if not task.done():
            task.cancel()
    await asyncio.gather(*_DOSE_TASKS, return_exceptions=True)
    _DOSE_TASKS.clear()


async def call_dose(hass: HomeAssistant, **data: Any) -> asyncio.Task[Any]:
    """Call the dose action without waiting for the dose to end.

    The action returns when the dose ends, so it runs as a task: what it
    refuses at once is raised here, and the task is returned to be awaited
    once the dose has ended.
    """
    task = asyncio.ensure_future(
        hass.services.async_call(DOMAIN, "dose", data, blocking=True)
    )
    _DOSE_TASKS.append(task)
    for _ in range(5):
        await asyncio.sleep(0)
    await hass.async_block_till_done()
    if task.done():
        task.result()
    return task
