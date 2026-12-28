"""The cap of free chlorine of the automatic dosing.

The loop only knows the ORP. A pool whose ORP never reaches its setpoint,
because of its stabiliser or its cold water, would be dosed for ever: the
real one of these tests read 607 mV with 2.5 ppm of free chlorine, and its
setpoint of 700 mV stood for more than 5 ppm.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.util import dt as dt_util
import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_mock_service,
)

from custom_components.poolwise.const import (
    CONF_CHLORINE_CONCENTRATION,
    CONF_CHLORINE_DENSITY,
    CONF_CHLORINE_MAX_FREE,
    CONF_FREE_CHLORINE_TARGET,
    CONF_NOTIFY_SERVICE,
    CONF_POOL_VOLUME,
    CONF_SECONDARY_CHLORINE_SENSOR,
    DOMAIN,
)

from .conftest import (
    CHLORINE_PUMP,
    FakeDoser,
    call_dose,
    run,
    set_mode,
    set_sources,
    setup_entry,
)

pytestmark = pytest.mark.chlorine_gate

START = datetime(2026, 12, 28, 13, 39, tzinfo=UTC)
# 43.7 m3 and liquid chlorine at 13 %, 1.20 kg/L: 1 ppm is 280 mL.
PPM_ML = 43.7 / (0.13 * 1.20)


@pytest.fixture
def extra_options() -> dict[str, Any]:
    """Options a test sets on top of those of the example."""
    return {}


@pytest.fixture
def entry_options(
    entry_options: dict[str, Any], extra_options: dict[str, Any]
) -> dict[str, Any]:
    """The pool of the example."""
    return {
        **entry_options,
        CONF_NOTIFY_SERVICE: "notify.phone",
        CONF_POOL_VOLUME: 43.7,
        CONF_CHLORINE_CONCENTRATION: 13.0,
        CONF_CHLORINE_DENSITY: 1.20,
        **extra_options,
    }


def _sensor(hass: HomeAssistant, key: str) -> Any:
    state = hass.states.get(f"sensor.poolwise_{key}")
    assert state is not None, key
    return state


def _status(hass: HomeAssistant) -> str:
    return _sensor(hass, "chlorine_status").state


def _tasks(hass: HomeAssistant) -> list[dict[str, Any]]:
    return _sensor(hass, "open_tasks").attributes["tasks"]


def _chlorine(doser: FakeDoser) -> list[float]:
    return [data["my_volume"] for name, data in doser.calls if name == "chlorine_dose"]


async def _call(hass: HomeAssistant, service: str, **data: Any) -> None:
    await hass.services.async_call(DOMAIN, service, data, blocking=True)
    await hass.async_block_till_done()


async def _start(
    hass: HomeAssistant,
    entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    mode: str = "auto",
) -> None:
    """The pump running, the pH in range and the ORP at 607 mV."""
    freezer.move_to(START)
    async_mock_service(hass, "notify", "phone")
    set_sources(hass, pump="on", ph="7.3", orp="607")
    await setup_entry(hass, entry)
    await set_mode(hass, "chlorine", mode)
    await run(hass, freezer, 20, ph=7.3, orp=607)


async def _doses(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, doser: FakeDoser, hours: int
) -> list[float]:
    """Let the loop dose for some hours; what it gave, dose by dose."""
    if hass.states.get(CHLORINE_PUMP).state == "on":
        # A dose that started with the test that opened the way.
        await run(hass, freezer, 3, ph=7.3, orp=607)
        await doser.finish("chlorine", _chlorine(doser)[-1])
    for _ in range(hours * 60):
        before = len(_chlorine(doser))
        await run(hass, freezer, 1, ph=7.3, orp=607)
        given = _chlorine(doser)
        if len(given) > before:
            await run(hass, freezer, 3, ph=7.3, orp=607)
            await doser.finish("chlorine", given[-1])
    return _chlorine(doser)


async def test_a_test_of_2_5_ppm_leaves_room_for_half_a_ppm(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
) -> None:
    """The real case: 607 mV with 2.5 ppm. Half a ppm more, and it stops."""
    await _start(hass, mock_entry, freezer)
    await _call(hass, "log_water_test", free_chlorine=2.5)

    given = await _doses(hass, freezer, doser, 6)
    assert given
    assert sum(given) <= 0.5 * PPM_ML
    # What does not make a smallest dose is not given.
    assert 0.5 * PPM_ML - sum(given) < 50
    assert _status(hass) == "chlorine_cap"
    status = _sensor(hass, "chlorine_status").attributes
    assert status["free_chlorine_cap"] == 3.0
    assert status["free_chlorine_possible"] == pytest.approx(3.0, abs=0.2)
    assert status["chlorine_gate"] == "cap"
    assert status["chlorine_added_since_test"] == pytest.approx(
        sum(given) / PPM_ML, abs=0.01
    )
    explanation = _sensor(hass, "explanation").attributes["text"]
    assert "nothing is dosed past 3 ppm" in explanation
    # The setpoint asks for more chlorine than is ever dosed to: said, and
    # left as it is.
    assert status["orp_setpoint_above_cap"] is True
    assert status["orp_setpoint_free_chlorine"] > 3.0
    assert "ORP setpoint of 700 mV" in explanation
    assert mock_entry.runtime_data.dosing.controller.settings["chlorine"].setpoint == (
        700.0
    )
    # A low ORP held by the cap is no urgency and asks for no pump.
    assert hass.states.get("binary_sensor.poolwise_urgency").state == "off"


@pytest.mark.parametrize("mode", ["auto", "shadow"])
async def test_a_test_above_the_cap_gives_nothing(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
    mode: str,
) -> None:
    """3.2 ppm by the kit: nothing, with the same status in both modes."""
    await _start(hass, mock_entry, freezer, mode)
    await _call(hass, "log_water_test", free_chlorine=3.2)
    assert await _doses(hass, freezer, doser, 3) == []
    assert _status(hass) == "chlorine_cap"
    assert _sensor(hass, "chlorine_status").attributes["free_chlorine_room"] < 0


async def test_shadow_would_dose_only_what_fits(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
) -> None:
    await _start(hass, mock_entry, freezer, "shadow")
    await _call(hass, "log_water_test", free_chlorine=2.5)
    await run(hass, freezer, 30, ph=7.3, orp=607)
    assert _status(hass) == "would_dose"
    proposed = float(_sensor(hass, "chlorine_proposed_dose").state)
    assert 0 < proposed <= 0.5 * PPM_ML
    assert doser.calls == []


@pytest.mark.parametrize(("mode", "tasks"), [("auto", 1), ("shadow", 0)])
async def test_no_test_in_fifteen_days_gives_nothing(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
    mode: str,
    tasks: int,
) -> None:
    """Waiting for a check; one task to measure, only in automatic."""
    await _start(hass, mock_entry, freezer, mode)
    await _call(hass, "log_water_test", free_chlorine=1.5)
    await _doses(hass, freezer, doser, 0)
    assert _status(hass) != "awaiting_check"

    freezer.move_to(dt_util.utcnow() + timedelta(days=15))
    doser.calls.clear()
    assert await _doses(hass, freezer, doser, 2) == []
    assert _status(hass) == "awaiting_check"
    explanation = _sensor(hass, "explanation").attributes["text"]
    assert "no good test of the last 14 days" in explanation
    asked = [task for task in _tasks(hass) if task["kind"] == "measure_kit"]
    assert len(asked) == tasks

    # The test opens it again.
    await _call(hass, "log_water_test", free_chlorine=1.5)
    await run(hass, freezer, 30, ph=7.3, orp=607)
    assert _status(hass) != "awaiting_check"
    assert [t for t in _tasks(hass) if t.get("reason") == "chlorine_test"] == []


async def test_never_tested_gives_nothing(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
) -> None:
    await _start(hass, mock_entry, freezer)
    assert await _doses(hass, freezer, doser, 2) == []
    assert _status(hass) == "awaiting_check"


async def test_chlorine_added_by_hand_after_the_test_counts(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
) -> None:
    """2 ppm by the kit and 0.9 ppm poured in after it: no room left."""
    await _start(hass, mock_entry, freezer, "shadow")
    await _call(hass, "log_water_test", free_chlorine=2.0)
    await _call(hass, "log_manual_dose", product="chlorine", volume=round(0.9 * PPM_ML))
    await set_mode(hass, "chlorine", "auto")
    assert await _doses(hass, freezer, doser, 6) == []
    assert _status(hass) == "chlorine_cap"
    status = _sensor(hass, "chlorine_status").attributes
    assert status["chlorine_added_since_test"] == pytest.approx(0.9, abs=0.02)
    assert status["free_chlorine_possible"] == pytest.approx(2.9, abs=0.02)


async def test_a_doubtful_test_closes_but_does_not_open(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
) -> None:
    await _start(hass, mock_entry, freezer)
    care = mock_entry.runtime_data.care
    now = dt_util.utcnow()
    care.on_chlorine_test(1.0, now, True)
    assert care.chlorine_gate(now)["status"] == "awaiting_check"
    care.on_chlorine_test(2.0, now, False)
    assert care.chlorine_gate(now)["status"] is None
    care.on_chlorine_test(3.4, now, True)
    gate = care.chlorine_gate(now)
    assert gate["status"] == "chlorine_cap"
    assert gate["possible"] == 3.4


async def test_the_asked_dose_and_the_shock_are_not_capped(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
) -> None:
    """poolwise.dose is the user's own decision: as before."""
    await _start(hass, mock_entry, freezer, "shadow")
    await _call(hass, "log_water_test", free_chlorine=3.2)
    await run(hass, freezer, 20, ph=7.3, orp=607)
    await call_dose(hass, product="chlorine", volume=200)
    assert _chlorine(doser) == [200.0]


# --- the secondary probe, the options and what an update finds ---------------

CHLORINE_PROBE = "sensor.free_chlorine"


@pytest.mark.parametrize(
    "extra_options", [{CONF_SECONDARY_CHLORINE_SENSOR: CHLORINE_PROBE}]
)
async def test_a_chlorine_probe_closes_always_and_opens_once_checked(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
) -> None:
    hass.states.async_set(CHLORINE_PROBE, "1.4", {"unit_of_measurement": "ppm"})
    await _start(hass, mock_entry, freezer, "shadow")
    care = mock_entry.runtime_data.care
    # Never compared with a test: it does not stand in for one.
    assert care.chlorine_gate(dt_util.utcnow())["status"] == "awaiting_check"
    # But it can say there is too much, test or no test.
    hass.states.async_set(CHLORINE_PROBE, "3.3", {"unit_of_measurement": "ppm"})
    gate = care.chlorine_gate(dt_util.utcnow())
    assert gate["possible"] == 3.3
    assert gate["status"] == "awaiting_check"

    # A good test it agrees with: from then on it counts as a measure.
    hass.states.async_set(CHLORINE_PROBE, "1.4", {"unit_of_measurement": "ppm"})
    await _call(hass, "log_water_test", free_chlorine=1.5)
    assert care.chlorine_probe_agreed_at is not None
    later = dt_util.utcnow() + timedelta(days=10)
    freezer.move_to(later)
    care.chlorine_tests.pop("valid")
    gate = care.chlorine_gate(later)
    assert gate["status"] is None
    assert gate["possible"] == 1.4
    # Not for ever: the agreement is as old as a test may be.
    later = later + timedelta(days=5)
    freezer.move_to(later)
    assert care.chlorine_gate(later)["status"] == "awaiting_check"
    hass.states.async_set(CHLORINE_PROBE, "3.1", {"unit_of_measurement": "ppm"})
    care.on_chlorine_test(1.0, later, False)
    assert care.chlorine_gate(later)["status"] == "chlorine_cap"


@pytest.mark.parametrize("extra_options", [{CONF_POOL_VOLUME: None}])
async def test_without_the_volume_nothing_is_dosed(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
) -> None:
    await _start(hass, mock_entry, freezer)
    await _call(hass, "log_water_test", free_chlorine=1.0)
    assert await _doses(hass, freezer, doser, 2) == []
    assert _status(hass) == "chlorine_cap"
    status = _sensor(hass, "chlorine_status").attributes
    assert status["chlorine_gate"] == "no_volume"
    explanation = _sensor(hass, "explanation").attributes["text"]
    assert "Without the volume of the pool" in explanation


async def test_a_stabiliser_that_asks_for_more_than_the_cap_is_told(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
) -> None:
    await _start(hass, mock_entry, freezer, "shadow")
    await _call(hass, "log_water_test", free_chlorine=2.9, cyanuric_acid=60)
    await run(hass, freezer, 30, ph=7.3, orp=607)
    care = mock_entry.runtime_data.care
    assert care.min_free_chlorine() > 3.0
    status = _sensor(hass, "chlorine_status").attributes
    assert status["free_chlorine_cap"] == 3.0
    assert status["free_chlorine_minimum_above_cap"] == care.min_free_chlorine()
    explanation = _sensor(hass, "explanation").attributes["text"]
    assert "more than the cap of 3 ppm: the cap is kept" in explanation


async def test_the_cap_cannot_be_set_below_what_the_water_needs(
    hass: HomeAssistant, mock_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    await _start(hass, mock_entry, freezer, "shadow")
    await _call(hass, "log_water_test", cyanuric_acid=40)  # asks for 3 ppm

    async def section(step: str, **changes: Any) -> dict[str, Any]:
        result = await hass.config_entries.options.async_init(mock_entry.entry_id)
        result = await hass.config_entries.options.async_configure(
            result["flow_id"], {"next_step_id": step}
        )
        user_input = {
            key.schema: key.description["suggested_value"]
            for key in result["data_schema"].schema
            if key.description and "suggested_value" in key.description
        }
        return await hass.config_entries.options.async_configure(
            result["flow_id"], {**user_input, **changes}
        )

    minimum = mock_entry.runtime_data.care.min_free_chlorine()
    assert minimum == pytest.approx(3.0)
    result = await section("chemistry", **{CONF_CHLORINE_MAX_FREE: 1.5})
    assert result["errors"] == {CONF_CHLORINE_MAX_FREE: "chlorine_cap_below_target"}
    result = await section("chemistry", **{CONF_CHLORINE_MAX_FREE: 2.5})
    assert result["errors"] == {CONF_CHLORINE_MAX_FREE: "chlorine_cap_below_minimum"}
    result = await section("learning", **{CONF_FREE_CHLORINE_TARGET: 3.5})
    assert result["errors"] == {CONF_FREE_CHLORINE_TARGET: "chlorine_target_above_cap"}
    result = await section("chemistry", **{CONF_CHLORINE_MAX_FREE: 4.0})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert mock_entry.options[CONF_CHLORINE_MAX_FREE] == 4.0


async def test_an_update_starts_from_the_last_stored_test(
    hass: HomeAssistant, mock_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    """What 0.8.21 kept of the real case: 2.5 ppm at 607 mV, 108 mV under
    the table. It is the test the cap looks at and it places the curve; the
    tests before it are not made up again."""
    await _start(hass, mock_entry, freezer, "shadow")
    coordinator = mock_entry.runtime_data
    care, probes = coordinator.care, coordinator.probes
    at = (dt_util.utcnow() - timedelta(hours=4)).isoformat()
    probes.references["free_chlorine"] = {
        "value": 2.5,
        "at": at,
        "source": "kit",
        "comparison": "compared",
        "compared_at": at,
        "reading": 607.0,
        "error": -108.0,
        "expected": 715.0,
    }
    probes.lifecycle["orp"].checks.append(
        {
            "at": at,
            "source": "kit",
            "value": 2.5,
            "reading": 607.0,
            "deviation": -108.0,
            "agreed": True,
        }
    )
    stored = care.as_dict()
    stored.pop("chlorine_tests")
    stored["orp_curve"] = {"zero": 640.0, "samples": 2}
    care.load(stored)
    assert care.chlorine_tests == {}
    assert not care.curve.anchored

    care.migrate_chlorine(stored)
    assert care.chlorine_tests == {"valid": {"at": at, "value": 2.5, "added": 0.0}}
    assert [item["zero"] for item in care.curve.zeros] == [576.0]
    assert care.curve.reference == {"at": at, "zero": 576.0}
    now = dt_util.utcnow()
    # The pH of this test is 7.3: the same 607 mV hide a little more.
    known = care.chlorine_known(now)
    assert known["source"] == "orp_anchored"
    assert known["value"] == pytest.approx(2.86, abs=0.05)
    assert care.chlorine_gate(now)["status"] is None
    # Once only: what is stored from now on is not migrated again.
    care.curve.zeros.clear()
    care.migrate_chlorine(care.as_dict())
    assert care.curve.zeros == []


async def test_a_doubtful_stored_test_migrates_as_doubtful(
    hass: HomeAssistant, mock_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    await _start(hass, mock_entry, freezer, "shadow")
    coordinator = mock_entry.runtime_data
    care = coordinator.care
    at = dt_util.utcnow().isoformat()
    coordinator.probes.references["free_chlorine"] = {
        "value": 2.5,
        "at": at,
        "source": "photo",
        "doubtful": True,
        "comparison": "compared",
        "reading": 607.0,
        "error": -108.0,
    }
    stored = care.as_dict()
    stored.pop("chlorine_tests")
    care.load(stored)
    care.migrate_chlorine(stored)
    assert list(care.chlorine_tests) == ["doubtful"]
    assert not care.curve.anchored
    assert care.chlorine_gate(dt_util.utcnow())["status"] == "awaiting_check"
