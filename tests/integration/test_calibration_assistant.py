"""The calibration assistant: a reading that has really settled, the reading
once a point is set, points that do not take, a new probe, and points set by
hand with the buttons of the controller."""

from __future__ import annotations

from collections.abc import Iterator
from datetime import UTC, datetime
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
    CONF_CALIBRATION_MIN_READINGS,
    CONF_CALIBRATION_STABLE_SECONDS,
    CONF_NOTIFY_SERVICE,
    CONF_ORP_CALIBRATION_BUTTONS,
    CONF_PH_CALIBRATION_BUTTONS,
    CONF_PH_PROBE_TYPE,
    CONF_PH_STABLE_TOLERANCE,
    CONFIG_ENTRY_MINOR_VERSION,
    DOMAIN,
)
from custom_components.poolwise.coordinator import entry_settings

from .calibration_fake import FakeController, fake_controller
from .conftest import POOL, set_sources, setup_entry

START = datetime(2026, 12, 24, 10, 0, tzinfo=UTC)
PH7 = "button.g1_ph_calibration_7_00"
PH4 = "button.g1_ph_calibration_4_00"
PH10 = "button.pool_controller_g1_ph_calibration_10_00_2"
CLEAR = "button.pool_controller_g1_ph_calibration_clear"
ORP_BUTTON = "button.pool_controller_orp_calibration_2"


@pytest.fixture
def ph_buttons() -> list[str]:
    """The calibration buttons of the pH circuit: no button to clear it."""
    return [PH7, PH4, PH10]


@pytest.fixture
def extra_options() -> dict[str, Any]:
    """Options a test changes."""
    return {}


@pytest.fixture
def entry_options(
    entry_options: dict[str, Any],
    ph_buttons: list[str],
    extra_options: dict[str, Any],
) -> dict[str, Any]:
    """A pool with a laboratory pH probe and its calibration buttons."""
    return {
        **entry_options,
        **POOL,
        CONF_NOTIFY_SERVICE: "notify.phone",
        CONF_PH_PROBE_TYPE: "atlas_lab",
        CONF_PH_CALIBRATION_BUTTONS: ph_buttons,
        CONF_ORP_CALIBRATION_BUTTONS: [ORP_BUTTON],
        **extra_options,
    }


@pytest.fixture
def controller(hass: HomeAssistant) -> Iterator[FakeController]:
    """The controller of the probes: readings, reports and calibrations."""
    with fake_controller(hass) as fake:
        yield fake


@pytest.fixture
async def pool(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    switch_calls: Any,
) -> list[Any]:
    """The pool set up, with the notifications it sends."""
    freezer.move_to(START)
    notifications = async_mock_service(hass, "notify", "phone")
    set_sources(hass, pump="on", ph="7.4")
    await setup_entry(hass, mock_entry)
    return notifications


def _sensor(hass: HomeAssistant, key: str) -> Any:
    state = hass.states.get(f"sensor.poolwise_{key}")
    assert state is not None, key
    return state


def _assistant(hass: HomeAssistant) -> Any:
    return _sensor(hass, "calibration_assistant")


async def _call(hass: HomeAssistant, service: str, **data: Any) -> None:
    await hass.services.async_call(DOMAIN, service, data, blocking=True)
    await hass.async_block_till_done()


async def _go(hass: HomeAssistant, service: str = "calibration_next") -> None:
    """Tell the assistant to go on, and let it work until it needs the user."""
    await _call(hass, service)
    await hass.async_block_till_done(wait_background_tasks=True)


def _creep(start: float, step: float, count: int) -> list[float]:
    return [round(start + step * index, 3) for index in range(count)]


def _titles(notifications: list[Any]) -> list[str]:
    return [notice.data["title"] for notice in notifications]


# --- a reading that has really settled ---------------------------------------
async def test_a_reading_that_drifts_slowly_is_not_calibrated_on(
    hass: HomeAssistant, pool: list[Any], controller: FakeController
) -> None:
    """It rises 0.02 every ten seconds for five minutes, as in a cold
    solution: the point is set on the plateau, not on the way up."""
    controller.report_every = 2  # the sensor reports every 10 s
    rise = _creep(9.4, 0.02, 30)
    # The midpoint first, as always: that one is steady.
    await _call(hass, "calibrate_probe", probe="ph", points=[7, 10])
    controller.put(7.0, 7.0)
    await _go(hass)
    assert controller.pressed == [PH7]
    controller.put(10.0, *rise, 10.0)
    await _go(hass)

    assert controller.pressed == [PH7, PH10]
    high = _assistant(hass).attributes["result"]["points"][1]
    assert high["before"] == 10.0
    assert high["after"] == 10.0
    assert high["status"] == "ok"
    # The five minutes of the way up are the time the probe took.
    assert 290 <= high["response_s"] <= 330


async def test_a_reading_that_never_settles_asks_and_never_sets_it_alone(
    hass: HomeAssistant, pool: list[Any], controller: FakeController
) -> None:
    notifications = pool
    await _call(hass, "calibrate_probe", probe="ph", points=[7, 10])
    controller.put(7.0, 7.01)
    await _go(hass)
    controller.put(10.0, *_creep(8.0, 0.005, 2000))
    await _go(hass)

    # Ten minutes and it still drifts: the user is asked, nothing is set.
    assistant = _assistant(hass)
    assert assistant.state == "slow"
    assert controller.pressed == [PH7]
    assert "Keep waiting" in assistant.attributes["instructions"]
    assert "PoolWise: the reading still drifts" in _titles(notifications)
    with pytest.raises(ServiceValidationError):
        await _call(hass, "calibration_wait", config_entry_id="missing")

    # Keep waiting: another ten minutes, and it asks again.
    await _go(hass, "calibration_wait")
    assistant = _assistant(hass)
    assert assistant.state == "slow"
    assert assistant.attributes["elapsed_s"] == 1200
    assert controller.pressed == [PH7]

    # It settles at last: now the point is set, on the settled reading.
    controller.put(10.0, 9.4)
    await _go(hass, "calibration_wait")
    assistant = _assistant(hass)
    assert assistant.state == "done"
    assert controller.pressed == [PH7, PH10]
    high = assistant.attributes["result"]["points"][1]
    assert (high["before"], high["after"], high["slow"]) == (9.39, 10.0, False)
    # Waiting is only offered while the assistant asks.
    with pytest.raises(ServiceValidationError) as error:
        await _call(hass, "calibration_wait")
    assert error.value.translation_key == "calibration_not_slow"


async def test_a_point_set_anyway_does_not_lower_the_health(
    hass: HomeAssistant, pool: list[Any], controller: FakeController
) -> None:
    """The user sets a point on a reading that still drifts: it is their
    call, and that point says nothing about the probe."""
    await _call(hass, "calibrate_probe", probe="ph", points=[7, 10])
    controller.put(7.0, 7.01)
    await _go(hass)
    controller.put(10.0, *_creep(8.0, 0.005, 2000))
    await _go(hass)
    assert _assistant(hass).state == "slow"
    await _go(hass)  # calibrate anyway

    result = _assistant(hass).attributes["result"]
    high = result["points"][1]
    assert high["slow"] is True
    assert high["status"] == "ok"
    # Neither its "slope" (far too low on a reading on its way up) nor the
    # ten minutes count: the health is the one of the steady point.
    assert result["slope"] is None
    assert result["health"] == "good"
    assert _sensor(hass, "ph_health").state == "good"
    assert _sensor(hass, "ph_calibration_due").attributes["interval_reason"] == "type"


async def test_a_sensor_that_does_not_report_is_not_a_settled_reading(
    hass: HomeAssistant, pool: list[Any], controller: FakeController
) -> None:
    """The same value over and over from a sensor that has gone quiet is
    one reading, not a steady one."""
    await _call(hass, "calibrate_probe", probe="ph", points=[7])
    controller.put(7.0, 7.0)
    controller.sample()
    controller.silent = True
    await _go(hass)
    assert _assistant(hass).state == "slow"
    assert controller.pressed == []


@pytest.mark.parametrize("extra_options", [{CONF_CALIBRATION_MIN_READINGS: 0}])
async def test_the_reports_can_be_left_out_of_it(
    hass: HomeAssistant, pool: list[Any], controller: FakeController
) -> None:
    """For a sensor that only reports when its value changes."""
    await _call(hass, "calibrate_probe", probe="ph", points=[7])
    controller.put(7.0, 7.03)
    controller.sample()
    controller.silent = True
    await _go(hass)
    assert _assistant(hass).state == "done"
    assert controller.pressed == [PH7]


# --- the reading once the point is set ---------------------------------------
@pytest.mark.parametrize("delay", [1, 3])
async def test_the_reading_after_waits_for_the_controller(
    hass: HomeAssistant, pool: list[Any], controller: FakeController, delay: int
) -> None:
    """The sensor shows the calibration a report or more after the button:
    the reading kept is the one that has it, not the one from before."""
    controller.delay = delay
    await _call(hass, "calibrate_probe", probe="ph", points=[7])
    controller.put(7.0, 6.59)
    await _go(hass)

    point = _assistant(hass).attributes["result"]["points"][0]
    assert point["before"] == 6.59
    assert point["after"] == 7.0
    assert point["status"] == "ok"


async def test_a_point_that_does_not_take_is_failed_and_not_kept(
    hass: HomeAssistant,
    pool: list[Any],
    mock_entry: MockConfigEntry,
    controller: FakeController,
) -> None:
    notifications = pool
    controller.dead = {PH10}  # its calibration does nothing
    await _call(hass, "calibrate_probe", probe="ph", points=[7, 4, 10])
    controller.put(7.0, 7.02)
    await _go(hass)
    controller.put(4.0, 4.05)
    await _go(hass)
    controller.put(10.0, 9.2)
    await _go(hass)

    assistant = _assistant(hass)
    assert assistant.state == "done"
    result = assistant.attributes["result"]
    assert [p["status"] for p in result["points"]] == ["ok", "ok", "failed"]
    assert result["points"][2]["after"] == pytest.approx(9.18)
    # It is said, and it is not kept as calibrated: two points, not three.
    assert "PoolWise: a calibration point did not take" in _titles(notifications)
    assert "PoolWise: calibration finished with a failed point" in _titles(
        notifications
    )
    assert result["kind"] == "two_point"
    logged = mock_entry.runtime_data.probes.health["ph"].calibrations
    assert [(c["kind"], c["points"]) for c in logged] == [("two_point", [7.0, 4.0])]
    # Nor does it lower the health: 8.4 points of pH "missing" in pH 10
    # would be a dead probe, and this one answers 99 % on the other side.
    assert result["health"] == "good"
    assert result["slope"] == pytest.approx(99.0, abs=0.1)
    assert _sensor(hass, "ph_health").state == "good"


async def test_no_point_takes_nothing_is_kept(
    hass: HomeAssistant,
    pool: list[Any],
    mock_entry: MockConfigEntry,
    controller: FakeController,
) -> None:
    notifications = pool
    controller.dead = {PH7}
    await _call(hass, "calibrate_probe", probe="ph", points=[7])
    controller.put(7.0, 7.6)
    await _go(hass)

    assistant = _assistant(hass)
    assert assistant.state == "failed"
    assert assistant.attributes["result"]["error"] == "calibration_points_failed"
    assert mock_entry.runtime_data.probes.health["ph"].calibrations == []
    assert _sensor(hass, "ph_health").attributes["last_calibrations"] == []
    assert "PoolWise: calibration failed" in _titles(notifications)
    assert mock_entry.runtime_data.link.safety is None


# --- a new probe -------------------------------------------------------------
async def test_a_new_probe_with_the_old_calibration_in_the_controller(
    hass: HomeAssistant,
    pool: list[Any],
    mock_entry: MockConfigEntry,
    controller: FakeController,
) -> None:
    """The maintenance of 24 December: a new laboratory probe on a controller
    that still corrected the old one by 1.1, and no button to clear it. The
    readings before each point are not the probe's: no slope from them."""
    controller.offset = 1.1
    await _call(hass, "new_probe", probe="ph", probe_type="atlas_lab")
    await _call(hass, "calibrate_probe", probe="ph", points=[7, 4, 10])
    assistant = _assistant(hass)
    assert assistant.attributes["new_probe"] is True
    assert assistant.attributes["calibration_cleared"] is False

    # First use, cold solution: over three minutes to settle at 6.588.
    controller.put(7.0, *_creep(5.108, 0.01, 38), 5.488)
    await _go(hass)
    controller.put(4.0, 2.49)
    await _go(hass)
    controller.put(10.0, 8.52)
    await _go(hass)

    result = _assistant(hass).attributes["result"]
    seven = result["points"][0]
    assert seven["before"] == pytest.approx(6.588, abs=0.002)
    assert seven["response_s"] >= 180
    assert [p["after"] for p in result["points"]] == [7.0, 4.0, 10.0]
    assert result["kind"] == "three_point"
    assert result["new_probe"] is True
    # With the old logic: (4.002 - 6.588) / -3 = 86 %, and 190 s: worn.
    assert result["slope"] is None
    assert result["offset"] is None
    assert result["response_s"] < 60
    assert result["health"] == "good"
    assert _sensor(hass, "ph_health").state == "good"
    due = _sensor(hass, "ph_calibration_due")
    assert due.attributes["interval_reason"] == "type"
    assert float(due.state) == pytest.approx(365, abs=1)
    logged = mock_entry.runtime_data.probes.health["ph"].calibrations
    assert [c["kind"] for c in logged] == ["three_point"]
    assert _sensor(hass, "ph_confidence").attributes["last_calibration_kind"] == (
        "three_point"
    )


@pytest.mark.parametrize("ph_buttons", [[PH7, PH4, PH10, CLEAR]])
async def test_a_new_probe_starts_by_clearing_the_controller(
    hass: HomeAssistant,
    pool: list[Any],
    mock_entry: MockConfigEntry,
    controller: FakeController,
) -> None:
    """With a button to clear the calibration the readings are the probe's
    own from the first one, and its offset and slope are worked out."""
    controller.offset = 1.1
    await _call(hass, "new_probe", probe="ph", probe_type="atlas_lab")
    await _call(hass, "calibrate_probe", probe="ph", points=[7, 4])
    assert controller.pressed == [CLEAR]
    assert controller.offset == 0.0
    assert _assistant(hass).attributes["calibration_cleared"] is True

    controller.put(7.0, 6.95)
    await _go(hass)
    controller.put(4.0, 4.01)
    await _go(hass)

    assert controller.pressed == [CLEAR, PH7, PH4]
    result = _assistant(hass).attributes["result"]
    assert result["offset"] == pytest.approx(-0.05)
    assert result["slope"] == pytest.approx(98.0, abs=0.1)
    assert result["health"] == "good"
    logged = mock_entry.runtime_data.probes.health["ph"].calibrations
    assert [(c["kind"], c["source"]) for c in logged] == [
        ("clear", "assistant"),
        ("two_point", "assistant"),
    ]


@pytest.mark.parametrize("ph_buttons", [[PH7, PH4, PH10, CLEAR]])
async def test_a_probe_in_use_keeps_its_calibration_until_it_is_set_again(
    hass: HomeAssistant, pool: list[Any], controller: FakeController
) -> None:
    await _call(hass, "calibrate_probe", probe="ph", points=[7])
    assert controller.pressed == []
    assert _assistant(hass).attributes["new_probe"] is False


# --- points set by hand ------------------------------------------------------
async def test_a_point_set_by_hand_after_the_assistant_is_taken_in(
    hass: HomeAssistant,
    pool: list[Any],
    mock_entry: MockConfigEntry,
    controller: FakeController,
) -> None:
    """pH 10 did not take; the user sets it again with the button of the
    controller, the probe still in the solution: it counts, in the same
    calibration."""
    controller.dead = {PH10}
    await _call(hass, "calibrate_probe", probe="ph", points=[7, 4, 10])
    controller.put(7.0, 7.02)
    await _go(hass)
    controller.put(4.0, 4.05)
    await _go(hass)
    controller.put(10.0, 9.2)
    await _go(hass)
    assert _assistant(hass).attributes["result"]["kind"] == "two_point"

    controller.dead = set()
    controller.press_by_hand(PH10)
    await hass.async_block_till_done(wait_background_tasks=True)

    result = _assistant(hass).attributes["result"]
    ten = result["points"][2]
    assert (ten["status"], ten["after"], ten["manual"]) == ("ok", 10.0, True)
    assert result["kind"] == "three_point"
    assert result["health"] == "good"
    # One calibration in the history, now of three points: the press is not
    # a calibration of its own.
    history = _sensor(hass, "ph_health").attributes["last_calibrations"]
    assert len(history) == 1
    assert history[0]["kind"] == "three_point"
    assert history[0]["points"][2]["manual"] is True
    probes = mock_entry.runtime_data.probes
    assert probes.health["ph"].calibrations[-1]["points"] == [7.0, 4.0, 10.0]
    assert probes.lifecycle["ph"].calibrated_pending is None


async def test_the_point_in_hand_set_with_the_button_is_read_and_goes_on(
    hass: HomeAssistant, pool: list[Any], controller: FakeController
) -> None:
    """The assistant is asking about a reading that drifts and the user
    presses the button of the controller instead: it is that point, set."""
    await _call(hass, "calibrate_probe", probe="ph", points=[7, 10])
    controller.put(7.0, 7.01)
    await _go(hass)
    controller.put(10.0, *_creep(8.0, 0.005, 2000))
    await _go(hass)
    assert _assistant(hass).state == "slow"

    controller.press_by_hand(PH10)
    await hass.async_block_till_done(wait_background_tasks=True)

    assistant = _assistant(hass)
    assert assistant.state == "done"
    assert controller.pressed == [PH7, PH10]  # not pressed a second time
    ten = assistant.attributes["result"]["points"][1]
    assert (ten["status"], ten["manual"]) == ("ok", True)
    assert assistant.attributes["result"]["health"] == "good"
    assert len(_sensor(hass, "ph_health").attributes["last_calibrations"]) == 1


async def test_a_button_pressed_with_no_assistant_is_a_calibration_of_its_own(
    hass: HomeAssistant,
    pool: list[Any],
    mock_entry: MockConfigEntry,
    controller: FakeController,
) -> None:
    controller.press_by_hand(PH7)
    await hass.async_block_till_done(wait_background_tasks=True)
    logged = mock_entry.runtime_data.probes.health["ph"].calibrations
    assert [(c["kind"], c["source"]) for c in logged] == [("mid", "button")]


@pytest.mark.parametrize(
    ("stored", "seconds", "tolerance"),
    [
        # The old defaults, saved as they came: the new ones take their place.
        (
            {CONF_CALIBRATION_STABLE_SECONDS: 30, CONF_PH_STABLE_TOLERANCE: 0.02},
            60,
            0.01,
        ),
        # What the user chose stays.
        (
            {CONF_CALIBRATION_STABLE_SECONDS: 45, CONF_PH_STABLE_TOLERANCE: 0.05},
            45,
            0.05,
        ),
    ],
)
async def test_the_old_idea_of_settled_is_migrated(
    hass: HomeAssistant,
    freezer: FrozenDateTimeFactory,
    entry_options: dict[str, Any],
    stored: dict[str, Any],
    seconds: float,
    tolerance: float,
) -> None:
    freezer.move_to(START)
    set_sources(hass, pump="on", ph="7.2", orp="700")
    entry = MockConfigEntry(
        domain=DOMAIN,
        title=POOL,
        minor_version=3,
        data={"name": POOL},
        options={**entry_options, **stored},
    )
    await setup_entry(hass, entry)
    assert entry.minor_version == CONFIG_ENTRY_MINOR_VERSION
    settings = entry_settings(entry)
    assert settings[CONF_CALIBRATION_STABLE_SECONDS] == seconds
    assert settings[CONF_PH_STABLE_TOLERANCE] == tolerance
