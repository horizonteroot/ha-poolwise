"""The last test of the free chlorine places the ORP of this pool.

The real case: 2.5 ppm by the kit at 14:39 with the probe at 607 mV and a
pH of 7.01, in cold water. Three hours later, when the test stopped coming
first, the default table read those 607 mV as 0.3 ppm and 480 mL of
chlorine were asked for again.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
import math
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
    CONF_POOL_VOLUME,
    DOMAIN,
)
from custom_components.poolwise.model.manual_chlorine import hocl_fraction

from .conftest import checked, run, set_sources, setup_entry

START = datetime(2026, 12, 28, 13, 19, tzinfo=UTC)


@pytest.fixture
def entry_options(entry_options: dict[str, Any]) -> dict[str, Any]:
    """The pool of the example: 43.7 m3, liquid chlorine at 13 %."""
    return {
        **entry_options,
        CONF_NOTIFY_SERVICE: "notify.phone",
        CONF_POOL_VOLUME: 43.7,
        CONF_CHLORINE_CONCENTRATION: 13.0,
        CONF_CHLORINE_DENSITY: 1.20,
    }


def _sensor(hass: HomeAssistant, key: str) -> Any:
    state = hass.states.get(f"sensor.poolwise_{key}")
    assert state is not None, key
    return state


def _dose(hass: HomeAssistant) -> Any:
    return _sensor(hass, "chlorine_suggested_dose")


def _kinds(hass: HomeAssistant) -> dict[str, dict[str, Any]]:
    suggestions = _sensor(hass, "manual_suggestion").attributes["suggestions"]
    return {s["kind"]: s for s in suggestions}


async def _call(hass: HomeAssistant, service: str, **data: Any) -> None:
    await hass.services.async_call(DOMAIN, service, data, blocking=True)
    await hass.async_block_till_done()


async def _start(
    hass: HomeAssistant, entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> list[Any]:
    """Chlorine in shadow, cold water, the probes at 7.01 and 607 mV."""
    freezer.move_to(START)
    notifications = async_mock_service(hass, "notify", "phone")
    set_sources(hass, pump="on", water="12.6", ph="7.01", orp="607")
    await setup_entry(hass, entry)
    checked(entry)
    await run(hass, freezer, 20, ph=7.01, orp=607)
    return notifications


async def test_with_no_test_the_table_still_rules(
    hass: HomeAssistant, mock_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    """As before: 607 mV read as 0.3 ppm, and 480 mL to reach 2 ppm."""
    await _start(hass, mock_entry, freezer)
    dose = _dose(hass)
    assert dose.attributes["free_chlorine_source"] == "orp_default"
    assert dose.attributes["free_chlorine"] == pytest.approx(0.3, abs=0.05)
    assert float(dose.state) == 480
    assert _kinds(hass)["liquid"]["amount"] == 480


async def test_three_hours_after_the_test_nothing_is_asked(
    hass: HomeAssistant, mock_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    await _start(hass, mock_entry, freezer)
    await _call(hass, "log_water_test", free_chlorine=2.5)
    await run(hass, freezer, 5, ph=7.01, orp=607)
    assert _dose(hass).attributes["free_chlorine_source"] == "reference"
    assert float(_dose(hass).state) == 0

    # The three hours a test comes first are over: the ORP, placed by it.
    await run(hass, freezer, 180, ph=7.01, orp=607)
    dose = _dose(hass)
    assert dose.attributes["free_chlorine_source"] == "orp_anchored"
    assert dose.attributes["free_chlorine"] == pytest.approx(2.5, abs=0.05)
    assert dose.attributes["free_chlorine_low"] == pytest.approx(2.0, abs=0.05)
    assert dose.attributes["free_chlorine_high"] == pytest.approx(3.0, abs=0.05)
    assert dose.attributes["free_chlorine_anchored_at"] is not None
    assert float(dose.state) == 0
    assert dose.attributes["needed"] is False
    assert "liquid" not in _kinds(hass)
    assert _sensor(hass, "manual_suggestion").state == "none"


async def test_a_lower_orp_asks_for_an_amount_from_its_highest_value(
    hass: HomeAssistant, mock_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    """540 mV: about 0.7 ppm, 0.85 at most. From 0.85 to 2 ppm: 330 mL."""
    await _start(hass, mock_entry, freezer)
    await _call(hass, "log_water_test", free_chlorine=2.5)
    await run(hass, freezer, 185, ph=7.01, orp=607)
    await run(hass, freezer, 30, ph=7.01, orp=540)
    dose = _dose(hass)
    assert dose.attributes["free_chlorine_source"] == "orp_anchored"
    assert dose.attributes["free_chlorine"] == pytest.approx(0.69, abs=0.04)
    assert dose.attributes["free_chlorine_low"] == pytest.approx(0.55, abs=0.04)
    high = dose.attributes["free_chlorine_high"]
    assert high == pytest.approx(0.83, abs=0.04)
    assert dose.attributes["needed"] is True
    # 43.7 m3, 13 % and 1.20 kg/L: 280 mL for each ppm.
    assert float(dose.state) == pytest.approx((2.0 - high) * 280, abs=10)
    liquid = _kinds(hass)["liquid"]
    assert liquid["amount"] == float(dose.state)
    said = str(dict(_sensor(hass, "manual_suggestion").attributes))
    assert "adjusted with the test of 28/12: between" in said


async def test_days_later_tests_that_differ_ask_to_measure(
    hass: HomeAssistant, mock_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    """Zeros of 617, 627 and 576 mV: 607 mV may be 0.6 ppm or 3."""
    await _start(hass, mock_entry, freezer)
    curve = mock_entry.runtime_data.care.curve
    for days, zero in ((8, 617.0), (6, 627.0), (4, 576.0)):
        at = dt_util.utcnow() - timedelta(days=days)
        orp = zero + 120.0 * math.log10(2.0 * hocl_fraction(7.01))
        curve.add(orp, 7.01, 2.0, at, at.date().isoformat())
    await run(hass, freezer, 30, ph=7.01, orp=607)

    dose = _dose(hass)
    assert dose.attributes["free_chlorine_source"] == "orp_anchored"
    assert dose.attributes["free_chlorine_low"] < 1.0
    assert dose.attributes["free_chlorine_high"] > 1.0
    assert dose.attributes["needed"] is False
    suggestion = _sensor(hass, "manual_suggestion")
    assert suggestion.state == "measure"
    entry = _kinds(hass)["measure"]
    assert entry["probe"] == "orp"
    assert entry["reason"] == "chlorine_unsure"
    assert entry["amount"] is None
    assert "liquid" not in _kinds(hass)
    assert "cannot tell whether the free chlorine is above or below" in entry["text"]


async def test_the_anchor_is_kept_over_a_restart(
    hass: HomeAssistant, mock_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    await _start(hass, mock_entry, freezer)
    await _call(hass, "log_water_test", free_chlorine=2.5)
    await run(hass, freezer, 185, ph=7.01, orp=607)
    zeros = list(mock_entry.runtime_data.care.curve.zeros)
    assert len(zeros) == 1

    await mock_entry.runtime_data.async_save_now()
    assert await hass.config_entries.async_reload(mock_entry.entry_id)
    await hass.async_block_till_done()
    checked(mock_entry)
    await run(hass, freezer, 30, ph=7.01, orp=607)
    assert mock_entry.runtime_data.care.curve.zeros == zeros
    dose = _dose(hass)
    assert dose.attributes["free_chlorine_source"] == "orp_anchored"
    assert float(dose.state) == 0


async def test_tests_that_drift_step_by_step_ask_for_a_standard(
    hass: HomeAssistant, mock_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    """Each test 40 mV from the one before, all within the tolerance of the
    curve of the day: the first one of them is still the reference."""
    notifications = await _start(hass, mock_entry, freezer)
    probes = mock_entry.runtime_data.probes
    interval = hass.states.get("sensor.poolwise_orp_calibration_due").state

    def asked() -> int:
        return sum("standard solution" in call.data["title"] for call in notifications)

    for day in range(5):
        orp = 600 + 40 * day
        await run(hass, freezer, 30, ph=7.3, orp=orp)
        await _call(hass, "log_water_test", free_chlorine=2.0)
        await run(hass, freezer, 5, ph=7.3, orp=orp)
        assert probes.references["free_chlorine"]["comparison"] == "compared"
        if day < 4:
            assert asked() == 0
            freezer.move_to(dt_util.utcnow() + timedelta(hours=23))
    assert asked() == 1
    curve = mock_entry.runtime_data.care.curve
    assert curve.drift(dt_util.utcnow()) == pytest.approx(160, abs=2)
    # Told once, and the probe is neither distrusted nor due sooner for it.
    await _call(hass, "log_water_test", free_chlorine=2.0)
    await run(hass, freezer, 5, ph=7.3, orp=760)
    assert asked() == 1
    assert probes.unreliable("orp") is None
    assert hass.states.get("sensor.poolwise_orp_calibration_due").state == interval
