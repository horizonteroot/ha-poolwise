"""Life cycle of the probes: the calibration assistant, the health it shows,
new probes, checks on demand, the tasks for the user and the calendar."""

from __future__ import annotations

from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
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
    CONF_ORP_CALIBRATION_BUTTONS,
    CONF_PH_CALIBRATION_BUTTONS,
    DOMAIN,
)
from custom_components.poolwise.lifecycle import ProbeLifecycle
from custom_components.poolwise.model.calibration import (
    INTERVAL_DRIFT,
    INTERVAL_TYPE,
)

from .calibration_fake import FakeController, fake_controller
from .conftest import (
    POOL,
    FakeDoser,
    checked,
    run,
    seen_low,
    set_mode,
    set_sources,
    setup_entry,
)

START = datetime(2026, 12, 21, 10, 0, tzinfo=UTC)
PH7 = "button.g1_ph_calibration_7_00"
PH4 = "button.g1_ph_calibration_4_00"
ORP_BUTTON = "button.pool_controller_orp_calibration_2"
TASK_TITLES = ("PoolWise: a task for you", "PoolWise: task still open")


@pytest.fixture
def entry_options(entry_options: dict[str, Any]) -> dict[str, Any]:
    """A pool with its calibration buttons."""
    return {
        **entry_options,
        **POOL,
        CONF_NOTIFY_SERVICE: "notify.phone",
        CONF_PH_CALIBRATION_BUTTONS: [PH7, PH4],
        CONF_ORP_CALIBRATION_BUTTONS: [ORP_BUTTON],
    }


@pytest.fixture
def controller(hass: HomeAssistant) -> Iterator[FakeController]:
    """The controller of the probes: readings, reports and calibrations."""
    with fake_controller(hass) as fake:
        yield fake


@pytest.fixture
def presses(controller: FakeController) -> list[str]:
    """Presses of the calibration buttons of the controller."""
    return controller.pressed


def _sensor(hass: HomeAssistant, key: str) -> Any:
    state = hass.states.get(f"sensor.poolwise_{key}")
    assert state is not None, key
    return state


async def _press(hass: HomeAssistant, key: str) -> None:
    await hass.services.async_call(
        "button", "press", {"entity_id": f"button.poolwise_{key}"}, blocking=True
    )


async def _call(hass: HomeAssistant, service: str, **data: Any) -> None:
    await hass.services.async_call(DOMAIN, service, data, blocking=True)
    await hass.async_block_till_done()


async def _settle(hass: HomeAssistant) -> None:
    await hass.async_block_till_done(wait_background_tasks=True)


def _readings(*values: float) -> Iterator[float]:
    """Readings of the probe, the last one repeated for ever."""
    yield from values
    while True:
        yield values[-1]


async def _tasks(hass: HomeAssistant) -> list[dict[str, Any]]:
    result = await hass.services.async_call(
        "todo",
        "get_items",
        {"entity_id": "todo.poolwise_tasks"},
        blocking=True,
        return_response=True,
    )
    return result["todo.poolwise_tasks"]["items"]


def _open(hass: HomeAssistant) -> dict[str, dict[str, Any]]:
    """Open tasks by kind (one per kind is enough here)."""
    tasks = _sensor(hass, "open_tasks").attributes["tasks"]
    return {task["kind"]: task for task in tasks}


@pytest.mark.usefixtures("switch_calls")
async def test_calibration_assistant_7_then_4(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    controller: FakeController,
    presses: list[str],
) -> None:
    freezer.move_to(START)
    notifications = async_mock_service(hass, "notify", "phone")
    set_sources(hass, pump="on", ph="7.4")
    await setup_entry(hass, mock_entry)
    coordinator = mock_entry.runtime_data

    await _press(hass, "ph_calibrate")
    await hass.async_block_till_done()
    assistant = _sensor(hass, "calibration_assistant")
    assert assistant.state == "prepare"
    assert assistant.attributes["points"] == [7.0, 4.0]
    assert "pH 7" in assistant.attributes["instructions"]
    # The pump is kept stopped and the acid is not dosed meanwhile.
    assert coordinator.link.safety == "probe_maintenance"
    assert hass.states.get("switch.pool_pump").state == "off"
    assert coordinator.probes_verifying()["acid"] is True

    # In pH 7 the probe reads 7.02, stable: the point is set.
    controller.put(7.0, 7.02)
    await _press(hass, "calibration_next")
    await _settle(hass)
    assert presses == [PH7]
    assert _sensor(hass, "calibration_assistant").state == "rinse"
    assert "pH 4" in _sensor(hass, "calibration_assistant").attributes["instructions"]

    # With pH 7 set, 4.03 in pH 4: 99 % of the ideal answer.
    controller.put(4.0, 4.05)
    await _press(hass, "calibration_next")
    await _settle(hass)

    assert presses == [PH7, PH4]
    assistant = _sensor(hass, "calibration_assistant")
    assert assistant.state == "done"
    assert assistant.attributes["result"]["health"] == "good"
    assert assistant.attributes["result"]["slope"] == pytest.approx(99.0, abs=0.1)
    assert coordinator.link.safety is None
    health = _sensor(hass, "ph_health")
    assert health.state == "good"
    assert health.attributes["offset"] == pytest.approx(0.02)
    # One entry in the history for the whole calibration, from the assistant.
    calibrations = health.attributes["last_calibrations"]
    assert len(calibrations) == 1
    assert calibrations[0]["source"] == "assistant"
    assert calibrations[0]["kind"] == "two_point"
    assert [p["standard"] for p in calibrations[0]["points"]] == [7.0, 4.0]
    # Once set, each point reads its solution.
    assert [p["after"] for p in calibrations[0]["points"]] == [7.0, 4.0]
    assert [p["status"] for p in calibrations[0]["points"]] == ["ok", "ok"]
    # Its presses were not logged again as button calibrations: the whole
    # calibration is one, of two points.
    logged = coordinator.probes.health["ph"].calibrations
    assert [(c["source"], c["kind"], c["points"]) for c in logged] == [
        ("assistant", "two_point", [7.0, 4.0])
    ]
    assert _sensor(hass, "ph_confidence").attributes["last_calibration_kind"] == (
        "two_point"
    )
    # A calibration by the assistant needs no check to confirm it.
    assert "check_standard" not in _open(hass)
    assert any("probe calibrated" in n.data["title"] for n in notifications), (
        notifications
    )


@pytest.mark.usefixtures("switch_calls")
async def test_the_worn_probe_is_slow_and_worn(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    controller: FakeController,
) -> None:
    """A worn probe: four minutes to settle in pH 7, and 70 % of the answer."""
    freezer.move_to(START)
    notifications = async_mock_service(hass, "notify", "phone")
    set_sources(hass, pump="on", ph="8.3")
    await setup_entry(hass, mock_entry)

    # It creeps for four minutes before it settles at 8.08.
    creep = [round(8.6 - 0.01 * step, 2) for step in range(48)]
    controller.put(7.0, *creep, 8.08)
    await _call(hass, "calibrate_probe", probe="ph")
    await _call(hass, "calibration_next")
    await _settle(hass)
    assert _sensor(hass, "calibration_assistant").state == "rinse"
    # With pH 7 set it reads 4.9 in pH 4.
    controller.put(4.0, 5.98)
    await _call(hass, "calibration_next")
    await _settle(hass)

    result = _sensor(hass, "calibration_assistant").attributes["result"]
    assert result["health"] == "worn"
    assert result["offset"] == pytest.approx(1.08, abs=0.01)
    assert result["slope"] == pytest.approx(70.0, abs=0.5)
    assert result["response_s"] >= 240
    assert _sensor(hass, "ph_health").state == "worn"
    # Worn: trusted less, calibrated more often, and to be replaced.
    confidence = _sensor(hass, "ph_confidence")
    assert confidence.state == "medium"
    assert confidence.attributes["wear"] == "warn"
    due = _sensor(hass, "ph_calibration_due")
    assert due.attributes["interval_reason"] == "health"
    assert "replace_probe" in _open(hass)
    assert any("worn" in n.data["title"] for n in notifications)


@pytest.mark.usefixtures("switch_calls")
async def test_cancel_releases_the_pump(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    presses: list[str],
) -> None:
    freezer.move_to(START)
    async_mock_service(hass, "notify", "phone")
    set_sources(hass, pump="on")
    await setup_entry(hass, mock_entry)
    coordinator = mock_entry.runtime_data

    await _call(hass, "calibrate_probe", probe="orp")
    assert coordinator.link.safety == "probe_maintenance"
    with pytest.raises(ServiceValidationError):
        await _call(hass, "calibrate_probe", probe="ph")
    await _press(hass, "calibration_cancel")
    await _settle(hass)

    assert _sensor(hass, "calibration_assistant").state == "cancelled"
    assert coordinator.link.safety is None
    assert presses == []
    assert _sensor(hass, "orp_health").attributes["last_calibrations"] == []
    with pytest.raises(ServiceValidationError):
        await _call(hass, "calibration_cancel")


@pytest.mark.usefixtures("switch_calls")
async def test_check_in_a_standard_solution(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    controller: FakeController,
    presses: list[str],
) -> None:
    """Nothing is pressed: the reading in pH 7 is compared with 7.00."""
    freezer.move_to(START)
    async_mock_service(hass, "notify", "phone")
    set_sources(hass, pump="on", ph="7.4")
    await setup_entry(hass, mock_entry)

    await _press(hass, "ph_check")
    controller.put(7.0, 7.31)
    await _press(hass, "calibration_next")
    await _settle(hass)

    assert presses == []
    result = _sensor(hass, "calibration_assistant").attributes["result"]
    assert result["mode"] == "check"
    assert result["deviation"] == pytest.approx(0.31)
    assert result["status"] == "fail"
    confidence = _sensor(hass, "ph_confidence")
    assert confidence.attributes["verification"] == "fail"
    assert confidence.attributes["unreliable"] == "decalibrated"
    checks = _sensor(hass, "ph_health").attributes["last_checks"]
    assert checks[-1]["source"] == "standard"
    assert checks[-1]["agreed"] is False


async def test_no_button_for_a_point(
    hass: HomeAssistant, mock_entry: MockConfigEntry
) -> None:
    async_mock_service(hass, "notify", "phone")
    set_sources(hass)
    await setup_entry(hass, mock_entry)
    with pytest.raises(ServiceValidationError) as error:
        await _call(hass, "calibrate_probe", probe="ph", points=[7, 10])
    assert error.value.translation_key == "calibration_no_button"
    with pytest.raises(ServiceValidationError) as error:
        await _call(hass, "calibrate_probe", probe="ph", points=[7, 9])
    assert error.value.translation_key == "calibration_points"


@pytest.mark.usefixtures("switch_calls")
async def test_a_new_probe_is_validated_before_it_doses(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    controller: FakeController,
    doser: FakeDoser,
) -> None:
    freezer.move_to(START)
    notifications = async_mock_service(hass, "notify", "phone")
    set_sources(hass, pump="on", ph="7.4")
    await setup_entry(hass, mock_entry)
    await set_mode(hass, "acid", "auto")
    await run(hass, freezer, 5, ph=7.4)

    await _call(hass, "new_probe", probe="ph", model="ENV-40-pH")
    await run(hass, freezer, 2, ph=7.4)
    confidence = _sensor(hass, "ph_confidence")
    assert confidence.attributes["unreliable"] == "validating"
    health = _sensor(hass, "ph_health")
    assert health.attributes["validating"] is True
    assert health.attributes["installed"]["model"] == "ENV-40-pH"
    assert "calibrate_new" in _open(hass)
    assert any(n.data["title"] == TASK_TITLES[0] for n in notifications)

    # Calibrated with the assistant: now it has to agree with a reference.
    await _call(hass, "calibrate_probe", probe="ph")
    await _call(hass, "calibration_next")
    await _settle(hass)
    controller.put(4.0)
    await _call(hass, "calibration_next")
    await _settle(hass)
    # The probe is back in its place and the pump runs again.
    hass.states.async_set("switch.pool_pump", "on")
    await run(hass, freezer, 2, ph=7.4)
    assert "calibrate_new" not in _open(hass)
    check = _open(hass)["check_standard"]
    assert check["reason"] == "validation"
    assert _sensor(hass, "ph_confidence").attributes["unreliable"] == "validating"

    # Even far from the setpoint nothing is dosed from it yet.
    await run(hass, freezer, 30, ph=7.9)
    assert doser.doses() == []

    # Two checks that agree, three days apart.
    await _call(hass, "log_water_test", ph=7.85)
    await run(hass, freezer, 2, ph=7.9)
    assert _sensor(hass, "ph_confidence").attributes["unreliable"] == "validating"
    freezer.tick(timedelta(days=3))
    await run(hass, freezer, 30, ph=7.4)
    await _call(hass, "log_water_test", ph=7.45)
    await run(hass, freezer, 2, ph=7.4)
    assert _sensor(hass, "ph_confidence").attributes["unreliable"] is None
    assert _sensor(hass, "ph_health").attributes["validating"] is False
    assert any("validated" in n.data["title"] for n in notifications)
    assert "check_standard" not in _open(hass)


async def test_a_check_that_fails_keeps_the_new_probe_out(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    freezer.move_to(START)
    notifications = async_mock_service(hass, "notify", "phone")
    set_sources(hass, pump="on", ph="7.4")
    await setup_entry(hass, mock_entry)
    await _call(hass, "new_probe", probe="ph")
    await _call(hass, "log_calibration", probe="ph", kind="mid")
    await run(hass, freezer, 15, ph=7.4)
    await _call(hass, "log_water_test", ph=7.0)
    await run(hass, freezer, 2, ph=7.4)
    assert any("does not agree" in n.data["title"] for n in notifications)
    lifecycle = mock_entry.runtime_data.probes.lifecycle["ph"]
    assert lifecycle.validating
    assert lifecycle.validation["checks"] == []


async def test_a_new_probe_of_another_type_changes_the_options(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    freezer.move_to(START)
    async_mock_service(hass, "notify", "phone")
    set_sources(hass)
    await setup_entry(hass, mock_entry)
    await _call(hass, "new_probe", probe="ph", probe_type="atlas_lab")
    await hass.async_block_till_done()
    assert mock_entry.options["ph_probe_type"] == "atlas_lab"
    assert mock_entry.options["ph_probe_installed"] == "2026-12-21"


async def test_a_large_correction_waits_for_a_check(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
) -> None:
    """8.3 in 43 m3 is litres of acid: the probe is checked first."""
    freezer.move_to(START)
    notifications = async_mock_service(hass, "notify", "phone")
    set_sources(hass, pump="on", ph="8.3")
    await setup_entry(hass, mock_entry)
    await set_mode(hass, "acid", "auto")
    await run(hass, freezer, 40, ph=8.3)

    assert doser.doses() == []
    assert _sensor(hass, "acid_status").state == "awaiting_check"
    check = _open(hass)["check_standard"]
    assert check["reason"] == "big_correction"
    assert any(
        n.data["title"] == TASK_TITLES[0] and "large correction" in n.data["message"]
        for n in notifications
    )

    # The kit agrees with the probe: the acid is dosed.
    await _call(hass, "log_water_test", ph=8.25)
    await run(hass, freezer, 10, ph=8.3)
    assert [name for name, _ in doser.doses()] == ["acid_dose"]
    assert "check_standard" not in _open(hass)


async def test_raise_the_ph_by_hand(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    freezer.move_to(START)
    notifications = async_mock_service(hass, "notify", "phone")
    set_sources(hass, pump="on", ph="7.0")
    await setup_entry(hass, mock_entry)
    checked(mock_entry)
    seen_low(mock_entry, 7.0)
    await run(hass, freezer, 20, ph=7.0)

    suggestion = _sensor(hass, "manual_suggestion")
    assert suggestion.state == "ph_up"
    entry = suggestion.attributes["suggestions"][0]
    assert entry["unit"] == "g"
    assert 600 <= entry["amount"] <= 700  # 0.15 at a time in about 43 m3
    task = _open(hass)["raise_ph"]
    assert str(int(entry["amount"])) in task["title"]
    assert any("something to add by hand" in n.data["title"] for n in notifications)
    # Its notice is the one of the suggestion: no second one for the task.
    assert not [n for n in notifications if n.data["title"] in TASK_TITLES]

    # Done in the to-do list: the dose is logged and the task closed.
    items = await _tasks(hass)
    uid = next(i["uid"] for i in items if i["summary"] == task["title"])
    await hass.services.async_call(
        "todo",
        "update_item",
        {"entity_id": "todo.poolwise_tasks", "item": uid, "status": "completed"},
        blocking=True,
    )
    await hass.async_block_till_done()
    care = mock_entry.runtime_data.care
    assert care.last_manual["product"] == "ph_increaser"
    assert care.last_manual["amount"] == entry["amount"]
    assert "raise_ph" not in _open(hass)
    assert _sensor(hass, "manual_suggestion").state == "none"
    items = await _tasks(hass)
    assert [i["status"] for i in items if i["uid"] == uid] == ["completed"]


async def test_tasks_close_by_themselves_and_are_not_repeated(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    freezer.move_to(START)
    async_mock_service(hass, "notify", "phone")
    set_sources(hass, pump="on", ph="7.0")
    await setup_entry(hass, mock_entry)
    checked(mock_entry)
    seen_low(mock_entry, 7.0)
    await run(hass, freezer, 20, ph=7.0)
    tasks = _sensor(hass, "open_tasks").attributes["tasks"]
    assert [t["kind"] for t in tasks].count("raise_ph") == 1
    await run(hass, freezer, 10, ph=7.05)
    tasks = _sensor(hass, "open_tasks").attributes["tasks"]
    assert [t["kind"] for t in tasks].count("raise_ph") == 1

    # Logged by hand elsewhere: the task closes on its own.
    await _call(hass, "log_manual_dose", product="ph_increaser", amount=1300)
    await run(hass, freezer, 2, ph=7.05)
    assert "raise_ph" not in _open(hass)
    items = await _tasks(hass)
    assert any(i["status"] == "completed" for i in items)

    # The filter: a task that the button closes.
    coordinator = mock_entry.runtime_data
    coordinator.care.filter_hours = 1000.0
    await run(hass, freezer, 1, ph=7.05)
    assert "clean_filter" in _open(hass)
    await _press(hass, "filter_cleaned")
    await run(hass, freezer, 1, ph=7.05)
    assert "clean_filter" not in _open(hass)


async def test_routine_checks_double_and_restart(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    freezer.move_to(START)
    async_mock_service(hass, "notify", "phone")
    set_sources(hass, pump="on", ph="7.4", orp="700")
    await setup_entry(hass, mock_entry)
    await run(hass, freezer, 15, ph=7.4)
    lifecycle = mock_entry.runtime_data.probes.lifecycle["ph"]
    assert lifecycle.check_interval == 14

    await _call(hass, "log_water_test", ph=7.4)
    assert lifecycle.check_interval == 28
    await run(hass, freezer, 2, ph=7.4)
    assert "check_standard" not in _open(hass)

    freezer.tick(timedelta(days=29))
    await run(hass, freezer, 2, ph=7.4)
    assert _open(hass)["check_standard"]["reason"] == "interval"

    await _call(hass, "log_water_test", ph=7.9)
    assert lifecycle.check_interval == 14


async def test_maintenance_calendar(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    freezer.move_to(START)
    async_mock_service(hass, "notify", "phone")
    set_sources(hass, pump="on")
    await setup_entry(hass, mock_entry)
    await _call(hass, "new_probe", probe="orp")
    await run(hass, freezer, 2)
    result = await hass.services.async_call(
        "calendar",
        "get_events",
        {
            "entity_id": "calendar.poolwise_maintenance",
            "start_date_time": START.isoformat(),
            "end_date_time": (START + timedelta(days=800)).isoformat(),
        },
        blocking=True,
        return_response=True,
    )
    summaries = [
        e["summary"] for e in result["calendar.poolwise_maintenance"]["events"]
    ]
    assert "Calibrate the ORP probe" in summaries
    assert "End of life of the ORP probe" in summaries
    assert "Validation of the new ORP probe" in summaries
    assert "Clean the filter" in summaries
    assert hass.states.get("calendar.poolwise_maintenance") is not None


def test_only_a_standard_shows_the_drift_of_an_orp_probe() -> None:
    """The real case: a test of the free chlorine 108 mV under the table
    brought the calibration of the ORP probe from 361 days to 10."""
    since = datetime(2026, 12, 1, 9, 0, tzinfo=UTC)
    health = SimpleNamespace(
        last_calibration={"at": since.isoformat(), "kind": "one_point"}, wear=None
    )

    def check(days: int, source: str, deviation: float) -> dict[str, Any]:
        return {
            "at": (since + timedelta(days=days)).isoformat(),
            "source": source,
            "value": None,
            "reading": None,
            "deviation": deviation,
            "agreed": True,
        }

    orp = ProbeLifecycle("orp")
    orp.checks = [check(27, "kit", -108.0), check(27, "photo", -65.0)]
    assert orp.recalibration(health, 365.0, 150.0) == (365.0, INTERVAL_TYPE)
    # A standard solution is what tells of the probe itself.
    orp.checks.append(check(27, "standard", -108.0))
    days, reason = orp.recalibration(health, 365.0, 150.0)
    assert reason == INTERVAL_DRIFT
    assert days < 60
    # The pH is tested directly: its kit still counts.
    ph = ProbeLifecycle("ph")
    ph.checks = [check(30, "kit", 0.1)]
    days, reason = ph.recalibration(health, 365.0, 0.2)
    assert reason == INTERVAL_DRIFT
    assert days == pytest.approx(48.0)
