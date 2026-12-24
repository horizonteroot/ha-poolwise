"""The health of a probe worked out again or set by hand, a worn probe the
user has taken note of, what is known of a probe, and the retired ones."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_mock_service,
)

from custom_components.poolwise.const import (
    CONF_NOTIFY_SERVICE,
    CONF_PH_PROBE_TYPE,
    DOMAIN,
)

from .conftest import POOL, run, set_sources, setup_entry

START = datetime(2026, 12, 24, 10, 0, tzinfo=UTC)
CALIBRATED = START + timedelta(minutes=44)
# What the assistant of 0.8.13 kept on 24 December for a new laboratory
# probe: the controller still held the calibration of the old one, and the
# reading taken after pH 10 was the one from before the controller applied it.
POINTS_0_8_13 = [
    {"standard": 7, "before": 6.588, "after": 6.994, "response_s": 190, "slow": False},
    {"standard": 4, "before": 5.326, "after": 3.989, "response_s": 30, "slow": False},
    {"standard": 10, "before": 8.522, "after": 8.55, "response_s": 100, "slow": False},
]


@pytest.fixture
def entry_options(entry_options: dict[str, Any]) -> dict[str, Any]:
    """A pool with a laboratory pH probe."""
    return {
        **entry_options,
        **POOL,
        CONF_NOTIFY_SERVICE: "notify.phone",
        CONF_PH_PROBE_TYPE: "atlas_lab",
    }


def _sensor(hass: HomeAssistant, key: str) -> Any:
    state = hass.states.get(f"sensor.poolwise_{key}")
    assert state is not None, key
    return state


async def _call(hass: HomeAssistant, service: str, **data: Any) -> Any:
    result = await hass.services.async_call(
        DOMAIN, service, data, blocking=True, return_response=service in RESPONSES
    )
    await hass.async_block_till_done()
    return result


RESPONSES = ("reassess_probe", "set_probe_info")


def _open(hass: HomeAssistant) -> dict[str, dict[str, Any]]:
    tasks = _sensor(hass, "open_tasks").attributes["tasks"]
    return {task["kind"]: task for task in tasks}


async def _start(
    hass: HomeAssistant, entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    freezer.move_to(START)
    async_mock_service(hass, "notify", "phone")
    set_sources(hass, pump="on", ph="7.4")
    await setup_entry(hass, entry)
    await run(hass, freezer, 5, ph=7.4)


def _as_kept_by_0_8_13(entry: MockConfigEntry, by_hand: bool = True) -> None:
    """The state of the probe as 0.8.13 left it after that calibration."""
    probes = entry.runtime_data.probes
    health, lifecycle = probes.health["ph"], probes.lifecycle["ph"]
    at = CALIBRATED.isoformat()
    lifecycle.calibrations.append(
        {
            "at": at,
            "kind": "high",
            "source": "assistant",
            "points": [dict(point) for point in POINTS_0_8_13],
            "health": "worn",
            "offset": -0.412,
            "slope": 42.1,
            "response_s": 190,
        }
    )
    for kind in ("mid", "low", "high"):
        health.calibrations.append({"at": at, "kind": kind, "source": "assistant"})
    if by_hand:
        # pH 10 set again by hand seven minutes later, the reading steady.
        again = (CALIBRATED + timedelta(minutes=7)).isoformat()
        health.calibrations.append({"at": again, "kind": "high", "source": "button"})
        lifecycle.calibrations.append({"at": again, "kind": "high", "source": "button"})
    health.wear = "worn"
    health.wear_source = "calibration"


async def test_a_probe_marked_worn_by_a_doubtful_point_is_good_again(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    await _start(hass, mock_entry, freezer)
    await _call(hass, "new_probe", probe="ph", probe_type="atlas_lab")
    freezer.move_to(CALIBRATED + timedelta(minutes=30))
    _as_kept_by_0_8_13(mock_entry)
    await run(hass, freezer, 2, ph=7.4)
    assert _sensor(hass, "ph_health").state == "worn"
    due = _sensor(hass, "ph_calibration_due")
    assert due.attributes["interval_reason"] == "health"
    assert float(due.state) == pytest.approx(183, abs=1)
    assert "replace_probe" in _open(hass)

    result = await _call(hass, "reassess_probe", probe="ph")

    # The slope came from readings taken with the calibration of the old
    # probe, pH 10 was set by hand afterwards and the first point of a new
    # probe is slow by nature: what is left is 30 s in pH 4.
    assert result["previous"] == "worn"
    assert result["health"] == "good"
    assert (result["slope"], result["offset"], result["response_s"]) == (None, None, 30)
    assert result["interval_days"] == 365
    assert result["interval_reason"] == "type"
    health = _sensor(hass, "ph_health")
    assert health.state == "good"
    assert health.attributes["health_source"] == "reassessed"
    assert health.attributes["slope"] is None
    log = health.attributes["health_history"]
    assert (log[-1]["previous"], log[-1]["health"], log[-1]["source"]) == (
        "worn",
        "good",
        "reassessed",
    )
    points = health.attributes["last_calibrations"][0]["points"]
    assert [p["status"] for p in points] == ["ok", "ok", "ok"]
    assert [p["manual"] for p in points] == [False, False, True]
    due = _sensor(hass, "ph_calibration_due")
    assert due.attributes["interval_reason"] == "type"
    assert float(due.state) == pytest.approx(365, abs=1)
    assert _sensor(hass, "ph_confidence").attributes["wear"] == "ok"
    await run(hass, freezer, 2, ph=7.4)
    assert "replace_probe" not in _open(hass)


async def test_a_point_that_never_took_counts_for_nothing_either(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    """The same calibration, pH 10 never set again: that point failed."""
    await _start(hass, mock_entry, freezer)
    await _call(hass, "new_probe", probe="ph")
    freezer.move_to(CALIBRATED + timedelta(minutes=30))
    _as_kept_by_0_8_13(mock_entry, by_hand=False)

    result = await _call(hass, "reassess_probe", probe="ph")

    assert result["health"] == "good"
    points = _sensor(hass, "ph_health").attributes["last_calibrations"][0]["points"]
    assert [p["status"] for p in points] == ["ok", "ok", "failed"]


async def test_a_probe_with_no_calibration_to_judge_is_not_known(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    await _start(hass, mock_entry, freezer)
    probes = mock_entry.runtime_data.probes
    probes.health["ph"].wear = "worn"
    result = await _call(hass, "reassess_probe", probe="ph")
    assert result["health"] == "unknown"
    assert _sensor(hass, "ph_health").state == "unknown"


async def test_the_health_set_by_hand_is_kept_with_its_reason(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    await _start(hass, mock_entry, freezer)
    with pytest.raises(ServiceValidationError) as error:
        await _call(hass, "reassess_probe", probe="ph", health="good")
    assert error.value.translation_key == "reassess_reason"

    reason = "New probe: pH 10 was calibrated while it still drifted"
    result = await _call(
        hass, "reassess_probe", probe="ph", health="fair", reason=reason
    )
    assert (result["health"], result["source"]) == ("fair", "manual")
    health = _sensor(hass, "ph_health")
    assert health.state == "fair"
    assert health.attributes["health_source"] == "manual"
    assert health.attributes["health_history"][-1] == {
        "at": health.attributes["health_history"][-1]["at"],
        "health": "fair",
        "source": "manual",
        "reason": reason,
    }
    # Fair: calibrated more often than the type alone asks for.
    assert result["interval_reason"] == "health"
    # It survives a restart.
    await run(hass, freezer, 2, ph=7.4)
    await hass.config_entries.async_reload(mock_entry.entry_id)
    await hass.async_block_till_done()
    health = _sensor(hass, "ph_health")
    assert health.state == "fair"
    assert health.attributes["health_history"][-1]["reason"] == reason


async def test_a_worn_probe_taken_note_of_is_not_asked_for_again(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    await _start(hass, mock_entry, freezer)
    await _call(hass, "reassess_probe", probe="ph", health="worn", reason="Slow")
    await run(hass, freezer, 2, ph=7.4)
    assert "replace_probe" in _open(hass)
    assert _sensor(hass, "ph_health").attributes["replace"] is True

    await hass.services.async_call(
        "button",
        "press",
        {"entity_id": "button.poolwise_ph_acknowledge_probe"},
        blocking=True,
    )
    await run(hass, freezer, 2, ph=7.4)
    # The health does not change, and the card stops asking.
    health = _sensor(hass, "ph_health")
    assert health.state == "worn"
    assert health.attributes["replace"] is False
    assert health.attributes["worn_acknowledged"] is True
    assert "replace_probe" not in _open(hass)
    freezer.tick(timedelta(days=5))
    await run(hass, freezer, 2, ph=7.4)
    assert "replace_probe" not in _open(hass)

    # A check that agrees changes nothing...
    await _call(hass, "log_water_test", ph=7.4)
    await run(hass, freezer, 2, ph=7.4)
    assert "replace_probe" not in _open(hass)
    # ... and one that does not confirms it: the warning is back.
    freezer.tick(timedelta(days=1))
    await run(hass, freezer, 2, ph=7.4)
    await _call(hass, "log_water_test", ph=6.9)
    await run(hass, freezer, 2, ph=7.4)
    assert _sensor(hass, "ph_health").attributes["replace"] is True
    assert "replace_probe" in _open(hass)


async def test_marking_the_task_as_done_takes_note_too(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    await _start(hass, mock_entry, freezer)
    await _call(hass, "reassess_probe", probe="ph", health="worn", reason="Slow")
    await run(hass, freezer, 2, ph=7.4)
    task = _open(hass)["replace_probe"]
    await hass.services.async_call(
        "todo",
        "update_item",
        {
            "entity_id": "todo.poolwise_tasks",
            "item": task["uid"],
            "status": "completed",
        },
        blocking=True,
    )
    await run(hass, freezer, 2, ph=7.4)
    freezer.tick(timedelta(days=30))
    await run(hass, freezer, 2, ph=7.4)
    assert _sensor(hass, "ph_health").state == "worn"
    assert "replace_probe" not in _open(hass)


# --- what is known of a probe, and the retired ones --------------------------
async def test_the_details_of_a_probe_without_starting_it_again(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    await _start(hass, mock_entry, freezer)
    await _call(hass, "new_probe", probe="ph", probe_type="atlas_lab")
    await hass.async_block_till_done()
    await _call(hass, "log_calibration", probe="ph", kind="mid")
    freezer.tick(timedelta(days=40))
    await run(hass, freezer, 2, ph=7.4)
    probes = mock_entry.runtime_data.probes
    before = _sensor(hass, "ph_health").attributes
    installed_on = probes.health["ph"].installed_on
    assert float(_sensor(hass, "ph_probe_age").state) == 40

    with pytest.raises(ServiceValidationError) as error:
        await _call(hass, "set_probe_info", probe="ph")
    assert error.value.translation_key == "probe_info_empty"
    result = await _call(
        hass,
        "set_probe_info",
        probe="ph",
        model="ENV-40-pH",
        lot="2026-33",
        manufactured="2026-08-15",
        notes="Laboratory grade, BNC",
    )

    assert result["model"] == "ENV-40-pH"
    after = _sensor(hass, "ph_health").attributes
    assert after["installed"] == {
        **before["installed"],
        "model": "ENV-40-pH",
        "lot": "2026-33",
        "manufactured": "2026-08-15",
        "notes": "Laboratory grade, BNC",
    }
    # Neither its age nor its calibrations moved.
    assert after["installed"]["on"] == before["installed"]["on"]
    assert after["last_calibrations"] == before["last_calibrations"]
    assert probes.health["ph"].installed_on == installed_on
    assert float(_sensor(hass, "ph_probe_age").state) == 40
    assert after["validating"] is before["validating"]
    # One detail alone leaves the rest.
    await _call(hass, "set_probe_info", probe="ph", notes="")
    installed = _sensor(hass, "ph_health").attributes["installed"]
    assert (installed["model"], installed["notes"]) == ("ENV-40-pH", None)


async def test_a_new_probe_retires_the_one_before(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    """Even a probe PoolWise never knew the installation date of, as the one
    replaced on 24 December."""
    await _start(hass, mock_entry, freezer)
    probes = mock_entry.runtime_data.probes
    assert probes.health["ph"].installed_on is None
    await _call(hass, "new_probe", probe="ph", probe_type="atlas_lab")
    await hass.async_block_till_done()
    first = _sensor(hass, "ph_health").attributes["retired"]
    assert len(first) == 1
    assert (first[0]["on"], first[0]["installed_on"]) == ("2026-12-24", None)

    await _call(hass, "set_probe_info", probe="ph", model="ENV-40-pH", lot="33")
    await _call(hass, "log_calibration", probe="ph", kind="mid")
    await _call(hass, "reassess_probe", probe="ph", health="fair", reason="Seen")
    calibrated = _sensor(hass, "ph_health").attributes["last_calibrations"][-1]["at"]
    freezer.tick(timedelta(days=400))
    await run(hass, freezer, 2, ph=7.4)

    await _call(hass, "new_probe", probe="ph", model="ENV-50-pH")
    await hass.async_block_till_done()

    health = _sensor(hass, "ph_health")
    retired = health.attributes["retired"][-1]
    assert retired == {
        "on": "2028-01-28",
        "installed_on": "2026-12-24",
        "probe_type": "atlas_lab",
        "model": "ENV-40-pH",
        "lot": "33",
        "age_days": 400,
        "health": "fair",
        "last_calibration": calibrated,
        "last_calibration_kind": "mid",
    }
    assert len(health.attributes["retired"]) == 2
    assert health.attributes["installed"]["model"] == "ENV-50-pH"
    assert health.state == "unknown"
