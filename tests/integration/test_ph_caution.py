"""A careful pH increaser, the offset checked against the kit, and the
suggestions that follow from a low pH.

The real case: with a pH of 7.1 by the kit and 7.01 by the probe, the day
after 1,300 g of alkalinity increaser, 790 g of sodium carbonate were
asked for at once (+0.3) in a pool of 43.7 m3.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util
import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_mock_service,
)

from custom_components.poolwise.const import (
    CONF_CHLORINE_CONCENTRATION,
    CONF_CHLORINE_DENSITY,
    CONF_NOTIFY_SERVICE,
    CONF_PH_FLOW_OFFSET_MANUAL,
    CONF_PH_FLOW_OFFSET_MODE,
    CONF_PH_INCREASER_DOSE,
    CONF_POOL_VOLUME,
    CONF_TABLET_TYPE,
    DOMAIN,
)

from .conftest import PUMP, checked, run, seen_low, set_sources, setup_entry

START = datetime(2026, 12, 28, 9, 0, tzinfo=UTC)
SHOWN_PH = "sensor.poolwise_ph"


@pytest.fixture
def extra_options() -> dict[str, Any]:
    """Options a test sets on top of those of the example."""
    return {}


@pytest.fixture
def entry_options(
    entry_options: dict[str, Any], extra_options: dict[str, Any]
) -> dict[str, Any]:
    """43.7 m3; a carbonate of 120 g per 10 m3 for +0.2; trichlor tablets."""
    return {
        **entry_options,
        CONF_NOTIFY_SERVICE: "notify.phone",
        CONF_POOL_VOLUME: 43.7,
        CONF_CHLORINE_CONCENTRATION: 13.0,
        CONF_CHLORINE_DENSITY: 1.20,
        CONF_PH_INCREASER_DOSE: 120,
        CONF_TABLET_TYPE: "trichlor",
        **extra_options,
    }


def _sensor(hass: HomeAssistant, key: str) -> Any:
    state = hass.states.get(f"sensor.poolwise_{key}")
    assert state is not None, key
    return state


def _kinds(hass: HomeAssistant) -> dict[str, dict[str, Any]]:
    suggestions = _sensor(hass, "manual_suggestion").attributes["suggestions"]
    return {s["kind"]: s for s in suggestions}


async def _call(hass: HomeAssistant, service: str, **data: Any) -> None:
    await hass.services.async_call(DOMAIN, service, data, blocking=True)
    await hass.async_block_till_done()


async def _start(
    hass: HomeAssistant,
    entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    ph: float,
    orp: float = 700,
) -> None:
    freezer.move_to(START)
    async_mock_service(hass, "notify", "phone")
    set_sources(hass, pump="on", ph=str(ph), orp=str(orp))
    await setup_entry(hass, entry)
    checked(entry)
    await run(hass, freezer, 20, ph=ph, orp=orp)


# --- the pH increaser ---------------------------------------------------------


async def test_a_ph_inside_the_margin_asks_for_nothing(
    hass: HomeAssistant, mock_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    """7.10 with a range from 7.2 and a margin of 0.1: not yet."""
    await _start(hass, mock_entry, freezer, 7.10)
    seen_low(mock_entry, 7.10)
    await _call(hass, "log_water_test", ph=7.1)
    await run(hass, freezer, 30, ph=7.10)
    assert "ph_up" not in _kinds(hass)
    basis = mock_entry.runtime_data.care.ph_up_basis(dt_util.utcnow())
    assert basis["threshold"] == 7.1
    assert basis["reason"] == "in_margin"


async def test_one_low_reading_is_not_enough(
    hass: HomeAssistant, mock_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    await _start(hass, mock_entry, freezer, 7.01)
    await run(hass, freezer, 6 * 60, ph=7.01)
    assert "ph_up" not in _kinds(hass)
    basis = mock_entry.runtime_data.care.ph_up_basis(dt_util.utcnow())
    assert basis["reason"] == "one_day"


async def test_two_days_ask_for_a_small_batch(
    hass: HomeAssistant, mock_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    """7.01 again the day after: 390 g for +0.15, not the 790 g of +0.3."""
    await _start(hass, mock_entry, freezer, 7.01)
    await run(hass, freezer, 30, ph=7.01)
    assert "ph_up" not in _kinds(hass)
    freezer.move_to(dt_util.utcnow() + timedelta(hours=23))
    await run(hass, freezer, 30, ph=7.01)
    entry = _kinds(hass)["ph_up"]
    # 120 g x 4.37 x 0.15 / 0.2 = 393 g.
    assert entry["amount"] == 390
    assert entry["rise"] == 0.15
    assert "measure the pH again a day later" in entry["steps"][-1]


async def test_a_test_of_the_last_day_is_enough(
    hass: HomeAssistant, mock_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    await _start(hass, mock_entry, freezer, 7.01)
    await _call(hass, "log_water_test", ph=7.0)
    await run(hass, freezer, 5, ph=7.01)
    entry = _kinds(hass)["ph_up"]
    assert entry["amount"] == 390
    # Up to the lower edge of the range, when that is less than the step.
    await _call(hass, "log_water_test", ph=7.08)
    await run(hass, freezer, 5, ph=7.01)
    assert _kinds(hass)["ph_up"]["rise"] == 0.12


async def test_the_kit_of_the_real_case_asks_for_nothing(
    hass: HomeAssistant, mock_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    """7.1 by the kit and 7.01 by the probe, seen the day before too."""
    await _start(hass, mock_entry, freezer, 7.01)
    seen_low(mock_entry, 7.01)
    await _call(hass, "log_water_test", ph=7.1)
    await run(hass, freezer, 5, ph=7.01)
    assert "ph_up" not in _kinds(hass)


async def test_below_6_9_there_is_no_wait_and_the_same_batch(
    hass: HomeAssistant, mock_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    await _start(hass, mock_entry, freezer, 6.85)
    entry = _kinds(hass)["ph_up"]
    assert entry["amount"] == 390
    assert entry["rise"] == 0.15

    # The batch is logged: an hour later the probe reads the same. Nothing.
    await _call(hass, "log_manual_dose", product="ph_increaser", amount=390)
    await run(hass, freezer, 60, ph=6.85)
    assert "ph_up" not in _kinds(hass)
    await run(hass, freezer, 179, ph=6.85)
    assert "ph_up" not in _kinds(hass)
    # Five hours later, a settled reading taken after the wait: another one.
    await run(hass, freezer, 61, ph=6.85)
    entry = _kinds(hass)["ph_up"]
    assert entry["amount"] == 390
    assert entry["rise"] == 0.15


async def test_after_a_batch_only_what_is_measured_a_day_later_counts(
    hass: HomeAssistant, mock_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    """Alkalinity increaser 20 hours ago: nothing, whatever was seen."""
    await _start(hass, mock_entry, freezer, 7.01)
    seen_low(mock_entry, 7.01)
    coordinator = mock_entry.runtime_data
    await coordinator.async_log_manual_dose(
        "alkalinity_increaser", 1300, dt_util.utcnow() - timedelta(hours=20)
    )
    await _call(hass, "log_water_test", total_alkalinity=100)
    await run(hass, freezer, 30, ph=7.01)
    assert "ph_up" not in _kinds(hass)
    assert coordinator.care.ph_up_basis(dt_util.utcnow())["reason"] == "after_batch"

    # Past the day: the reading of today alone is one day.
    await run(hass, freezer, 4 * 60, ph=7.01)
    assert "ph_up" not in _kinds(hass)
    assert coordinator.care.ph_up_basis(dt_util.utcnow())["reason"] == "one_day"
    # And the one of the day after is the second.
    freezer.move_to(dt_util.utcnow() + timedelta(hours=20))
    await run(hass, freezer, 30, ph=7.01)
    assert _kinds(hass)["ph_up"]["amount"] == 390


# --- trichlor tablets with a low pH -------------------------------------------


async def test_no_trichlor_tablets_with_the_ph_below_its_range(
    hass: HomeAssistant, mock_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    """Chlorine by hand is wanted (shadow, low ORP) and the pH is 7.01."""
    await _start(hass, mock_entry, freezer, 7.01, orp=560)
    await run(hass, freezer, 20, ph=7.01, orp=560)
    kinds = _kinds(hass)
    assert "liquid" in kinds
    assert "tablets" not in kinds
    steps = " ".join(_sensor(hass, "manual_suggestion").attributes["steps"])
    assert "No trichlor tablets: the pH is 7.01, below its range" in steps
    assert _sensor(hass, "chlorine_suggested_dose").attributes["tablets"] is None

    # In range again: they are an option like before.
    await run(hass, freezer, 30, ph=7.3, orp=560)
    assert "tablets" in _kinds(hass)


@pytest.mark.parametrize("extra_options", [{CONF_TABLET_TYPE: "dichlor"}])
async def test_dichlor_tablets_are_not_held_by_the_ph(
    hass: HomeAssistant, mock_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    await _start(hass, mock_entry, freezer, 7.01, orp=560)
    await run(hass, freezer, 20, ph=7.01, orp=560)
    assert "tablets" in _kinds(hass)


# --- an amount that does not flicker ------------------------------------------


async def test_an_orp_that_moves_by_a_millivolt_shows_one_amount(
    hass: HomeAssistant, mock_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    """608 and 609 mV are 476 and 474 mL: 480 and 470 once rounded."""
    await _start(hass, mock_entry, freezer, 7.01, orp=608)
    shown: set[float] = set()
    for minute in range(40):
        await run(hass, freezer, 1, ph=7.01, orp=608 + minute % 2)
        shown.add(float(_sensor(hass, "chlorine_suggested_dose").state))
        shown.add(_kinds(hass)["liquid"]["amount"])
    assert len(shown) == 1
    # A real change is shown.
    await run(hass, freezer, 20, ph=7.01, orp=540)
    assert float(_sensor(hass, "chlorine_suggested_dose").state) not in shown


# --- the offset of the pump, checked against the kit --------------------------


async def test_tests_of_two_days_set_the_offset_of_a_probe_that_learns(
    hass: HomeAssistant, mock_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    await _start(hass, mock_entry, freezer, 7.31)
    await _call(hass, "log_water_test", ph=7.1)
    await run(hass, freezer, 5, ph=7.31)
    shown = hass.states.get(SHOWN_PH)
    assert shown.attributes["offset_kit"] is None
    assert shown.attributes["offset_kit_days"] == 1
    assert float(shown.state) == pytest.approx(7.31)

    freezer.move_to(dt_util.utcnow() + timedelta(hours=23))
    await run(hass, freezer, 30, ph=7.37)
    await _call(hass, "log_water_test", ph=7.1)
    await run(hass, freezer, 5, ph=7.37)
    shown = hass.states.get(SHOWN_PH)
    assert shown.attributes["offset_source"] == "kit"
    assert shown.attributes["offset_kit"] == pytest.approx(0.24)
    assert shown.attributes["flow_offset"] == pytest.approx(0.24)
    assert float(shown.state) == pytest.approx(7.13)
    # Nothing learned from the stops: the reading at rest is left as it is
    # and is not one to raise the pH from.
    assert shown.attributes["rest_correction"] is None
    assert mock_entry.runtime_data.flow_offset.rest_trusted("ph") is False
    hass.states.async_set(PUMP, "off")
    await run(hass, freezer, 90, ph=6.8)
    assert float(hass.states.get(SHOWN_PH).state) == pytest.approx(6.8)
    assert "ph_up" not in _kinds(hass)


async def test_a_doubtful_test_is_no_sample(
    hass: HomeAssistant, mock_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    await _start(hass, mock_entry, freezer, 7.31)
    probes = mock_entry.runtime_data.probes
    probes.log_references({"ph": 7.1}, "photo", True)
    model = mock_entry.runtime_data.flow_offset.models["ph"]
    assert model.kit_samples == []
    probes.log_references({"ph": 7.1}, "photo", False)
    assert len(model.kit_samples) == 1


@pytest.mark.parametrize(
    "extra_options",
    [{CONF_PH_FLOW_OFFSET_MODE: "manual", CONF_PH_FLOW_OFFSET_MANUAL: 0.2}],
)
async def test_a_fixed_offset_stays_and_shows_what_the_kit_would_give(
    hass: HomeAssistant, mock_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    await _start(hass, mock_entry, freezer, 7.31)
    await _call(hass, "log_water_test", ph=7.1)
    freezer.move_to(dt_util.utcnow() + timedelta(hours=23))
    await run(hass, freezer, 30, ph=7.37)
    await _call(hass, "log_water_test", ph=7.1)
    await run(hass, freezer, 5, ph=7.37)
    shown = hass.states.get(SHOWN_PH)
    assert shown.attributes["offset_mode"] == "manual"
    assert shown.attributes["offset_source"] == "manual"
    assert shown.attributes["flow_offset"] == 0.2
    assert shown.attributes["offset_kit"] == pytest.approx(0.24)
    assert float(shown.state) == pytest.approx(7.17)
