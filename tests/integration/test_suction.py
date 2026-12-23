"""The suction, the pool cleaner on it and the wind that brings leaves."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any
from unittest.mock import patch

from freezegun.api import FrozenDateTimeFactory
from homeassistant.components.media_source import MediaSourceItem
from homeassistant.core import HomeAssistant, ServiceCall, SupportsResponse
from homeassistant.util import dt as dt_util
import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
    async_mock_service,
)

from custom_components.poolwise.config_flow import STEP_CLEANER, validate
from custom_components.poolwise.const import (
    CONF_CLEANER_AI_TASK,
    CONF_CLEANER_CAMERA_CHECK,
    CONF_GUST_SENSOR,
    CONF_NOTIFY_SERVICE,
    CONF_POOL_CAMERA,
    CONF_PUMP_POWER_SENSOR,
    CONF_SUCTION_DEFAULT,
    CONF_WEATHER_ENTITY,
    DEFAULT_PARAMETERS,
    DOMAIN,
)
from custom_components.poolwise.media_source import PoolWiseMediaSource
from custom_components.poolwise.suction import SuctionManager

from .conftest import PUMP, run, set_sources, setup_entry
from .test_episodes import WEATHER, _forecast, _settle

START = datetime(2026, 12, 20, 12, 0, tzinfo=UTC)
POWER = "sensor.pool_pump_power"
GUSTS = "sensor.station_wind_gust"
CAMERA = "camera.pool"
AI_ENTITY = "ai_task.vision"
SELECT = "select.poolwise_suction"


@pytest.fixture
def entry_options(entry_options: dict[str, Any]) -> dict[str, Any]:
    """The power of the pump, and a cleaner that is always on the suction."""
    return {
        **entry_options,
        CONF_NOTIFY_SERVICE: "notify.phone",
        CONF_PUMP_POWER_SENSOR: POWER,
        CONF_SUCTION_DEFAULT: "cleaner",
    }


def _sensor(hass: HomeAssistant, key: str):
    return hass.states.get(f"sensor.poolwise_{key}")


def _tasks(hass: HomeAssistant) -> dict[str, dict[str, Any]]:
    tasks = _sensor(hass, "open_tasks").attributes["tasks"]
    return {task["kind"]: task for task in tasks}


def _power(hass: HomeAssistant, value: float) -> None:
    hass.states.async_set(POWER, str(value), {"unit_of_measurement": "W"})


def _gust(hass: HomeAssistant, value: float) -> None:
    hass.states.async_set(GUSTS, str(value), {"unit_of_measurement": "km/h"})


async def _pump(
    hass: HomeAssistant,
    freezer: FrozenDateTimeFactory,
    minutes: int,
    first: float,
    last: float | None = None,
) -> None:
    """The pump runs, drawing from ``first`` to ``last`` watts."""
    hass.states.async_set(PUMP, "on")
    last = first if last is None else last
    for minute in range(minutes):
        _power(hass, round(first + (last - first) * minute / max(minutes - 1, 1), 1))
        await run(hass, freezer, 1, ph=7.4, orp=700)


async def _stop(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    hass.states.async_set(PUMP, "off")
    _power(hass, 0)
    await run(hass, freezer, 2, ph=7.4, orp=700)


async def _start(
    hass: HomeAssistant, entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> list[ServiceCall]:
    notifications = async_mock_service(hass, "notify", "phone")
    freezer.move_to(START)
    set_sources(hass, pump="off", ph="7.4", orp="700")
    _power(hass, 0)
    await setup_entry(hass, entry)
    return notifications


async def _select(hass: HomeAssistant, option: str) -> None:
    await hass.services.async_call(
        "select", "select_option", {"entity_id": SELECT, "option": option}, True
    )
    await hass.async_block_till_done()


def _about_cleaner(notifications: list[ServiceCall]) -> list[str]:
    return [
        call.data["title"]
        for call in notifications
        if "cleaner" in call.data.get("title", "").lower()
    ]


# --- the position of the suction --------------------------------------------
async def test_the_suction_is_chosen_and_remembered(
    hass: HomeAssistant, mock_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    await _start(hass, mock_entry, freezer)
    select = hass.states.get(SELECT)
    assert select.state == "cleaner"  # the default of the options
    assert select.attributes["options"] == [
        "skimmers",
        "main_drain",
        "cleaner",
        "mixed",
    ]
    await _select(hass, "skimmers")
    assert hass.states.get(SELECT).state == "skimmers"
    await hass.services.async_call(
        DOMAIN, "set_suction", {"position": "main_drain"}, blocking=True
    )
    await hass.async_block_till_done()
    assert hass.states.get(SELECT).state == "main_drain"

    assert await hass.config_entries.async_reload(mock_entry.entry_id)
    await hass.async_block_till_done()
    assert hass.states.get(SELECT).state == "main_drain"
    assert mock_entry.runtime_data.suction.position == "main_drain"


async def test_a_baseline_for_each_position_and_no_false_dirty_filter(
    hass: HomeAssistant, mock_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    notifications = await _start(hass, mock_entry, freezer)
    await _select(hass, "skimmers")
    for _ in range(3):
        await _pump(hass, freezer, 30, 750)
        await _stop(hass, freezer)
    assert _sensor(hass, "filter_state").state == "ok"
    assert float(_sensor(hass, "pump_power_baseline").state) == pytest.approx(750)
    count = len(notifications)

    # The valves go to the cleaner: 12 % less power, and a filter as clean.
    await _select(hass, "cleaner")
    await _pump(hass, freezer, 8, 660)
    filt = _sensor(hass, "filter_state")
    assert filt.state == "learning"
    assert filt.attributes["suction"] == "cleaner"
    assert filt.attributes["learning"] is True
    assert _sensor(hass, "pump_power_deviation").state == "unknown"
    await _pump(hass, freezer, 30, 660)
    filt = _sensor(hass, "filter_state")
    assert filt.state == "ok"
    assert filt.attributes["baselines"] == {"skimmers": 750.0, "cleaner": 660.0}
    assert float(_sensor(hass, "pump_power_deviation").state) == pytest.approx(
        0, abs=0.2
    )
    for _ in range(3):
        await _stop(hass, freezer)
        await _pump(hass, freezer, 30, 660)
    assert _sensor(hass, "filter_state").state == "ok"
    assert hass.states.get("binary_sensor.poolwise_filter_needs_cleaning").state == (
        "off"
    )
    assert "clean_filter" not in _tasks(hass)
    assert len(notifications) == count

    # Back on the skimmers the pump draws what it drew: still clean.
    await _select(hass, "skimmers")
    await _pump(hass, freezer, 30, 750)
    assert _sensor(hass, "filter_state").state == "ok"
    assert float(_sensor(hass, "pump_power_baseline").state) == pytest.approx(750)


async def test_the_real_series_gives_a_baseline_a_trend_and_the_hours_left(
    hass: HomeAssistant, mock_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    await _start(hass, mock_entry, freezer)
    # The pump had been running with the filter dirty, and is still on
    # when the filter is cleaned.
    await _pump(hass, freezer, 40, 455, 423)
    await hass.services.async_call(DOMAIN, "filter_cleaned", {}, blocking=True)
    await _pump(hass, freezer, 60, 531, 524)
    await _stop(hass, freezer)
    assert float(_sensor(hass, "pump_power_baseline").state) == pytest.approx(
        531, abs=1.5
    )
    await _pump(hass, freezer, 180, 518, 513)
    await _stop(hass, freezer)
    await _pump(hass, freezer, 120, 510, 506)

    # 531 W and 518 W just cleaned never give a baseline of 501 W.
    assert float(_sensor(hass, "pump_power_baseline").state) >= 518
    assert float(_sensor(hass, "pump_power_deviation").state) == pytest.approx(
        -4.6, abs=0.7
    )
    filt = _sensor(hass, "filter_state")
    assert filt.state == "getting_dirty"
    assert filt.attributes["trend_percent_per_hour"] == pytest.approx(-0.8, abs=0.2)
    assert "trend_percent_per_day" not in filt.attributes
    left = _sensor(hass, "filter_saturation_hours")
    assert 2.0 <= float(left.state) <= 7.0
    assert left.attributes["suction"] == "cleaner"
    assert left.attributes["threshold_percent"] == -8.0


async def test_no_trend_gives_no_hours(
    hass: HomeAssistant, mock_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    await _start(hass, mock_entry, freezer)
    await _pump(hass, freezer, 30, 531)
    assert _sensor(hass, "filter_saturation_hours").state == "unknown"


# --- the cleaner in the power ----------------------------------------------
async def test_a_step_is_a_blocked_cleaner_and_closes_by_itself(
    hass: HomeAssistant, mock_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    notifications = await _start(hass, mock_entry, freezer)
    await _pump(hass, freezer, 25, 531)
    assert _sensor(hass, "pool_cleaner").state == "ok"
    assert "check_cleaner" not in _tasks(hass)

    # Leaves in the mouth of the cleaner: 7 % less from one minute to the next.
    await _pump(hass, freezer, 4, 494)
    assert "check_cleaner" not in _tasks(hass)  # it has to last
    await _pump(hass, freezer, 4, 494)
    task = _tasks(hass)["check_cleaner"]
    assert task["title"] == (
        "Check the pool cleaner: it looks stuck or its mouth is blocked"
    )
    assert "blades" in task["description"]
    assert "pump basket" in task["description"]
    assert task["reason"] == "power_step"
    cleaner = _sensor(hass, "pool_cleaner")
    assert cleaner.state == "stuck"
    assert cleaner.attributes["power_drop"] == pytest.approx(7.0, abs=0.3)
    assert _about_cleaner(notifications) == ["PoolWise: check the pool cleaner"]

    # It only tells: the pump goes on, and nothing is held stopped.
    assert hass.states.get(PUMP).state == "on"
    assert hass.states.get("binary_sensor.poolwise_safety_stop").state == "off"
    # Not said again while its task is open, however long that is.
    await _pump(hass, freezer, 120, 494)
    assert len(_about_cleaner(notifications)) == 1
    assert "check_cleaner" in _tasks(hass)

    # The leaves are taken out: the power is back, and the task closes.
    await _pump(hass, freezer, 4, 531)
    assert "check_cleaner" not in _tasks(hass)
    assert _sensor(hass, "pool_cleaner").state == "ok"


async def test_the_slow_fall_of_the_filter_is_not_a_step(
    hass: HomeAssistant, mock_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    notifications = await _start(hass, mock_entry, freezer)
    await _pump(hass, freezer, 240, 531, 495)
    assert "check_cleaner" not in _tasks(hass)
    assert _sensor(hass, "pool_cleaner").state == "ok"
    assert _about_cleaner(notifications) == []


async def test_a_step_on_the_skimmers_says_nothing_of_the_cleaner(
    hass: HomeAssistant, mock_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    await _start(hass, mock_entry, freezer)
    await _select(hass, "skimmers")
    await _pump(hass, freezer, 25, 531)
    await _pump(hass, freezer, 10, 494)
    assert "check_cleaner" not in _tasks(hass)
    assert _sensor(hass, "pool_cleaner").state == "not_watched"


async def test_swings_of_the_power_are_air(
    hass: HomeAssistant, mock_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    notifications = await _start(hass, mock_entry, freezer)
    await _pump(hass, freezer, 25, 531)
    assert "cleaner_air" not in _tasks(hass)

    # The hose is out of the water: the power goes up and down in seconds.
    for _ in range(4):
        for watts in (430, 540, 440, 535, 425, 531):
            freezer.tick(timedelta(seconds=10))
            _power(hass, watts)
            await hass.async_block_till_done()
        async_fire_time_changed(hass)
        await hass.async_block_till_done()
    task = _tasks(hass)["cleaner_air"]
    assert task["title"] == "The pool cleaner is taking air"
    assert "hose" in task["description"]
    assert _sensor(hass, "pool_cleaner").state == "air"
    assert _about_cleaner(notifications) == ["PoolWise: the pool cleaner is taking air"]
    assert hass.states.get(PUMP).state == "on"

    # Under water again: the power is steady and the task closes.
    await _pump(hass, freezer, 8, 531)
    assert "cleaner_air" not in _tasks(hass)
    assert len(_about_cleaner(notifications)) == 1


# --- the cleaner in the camera ---------------------------------------------
class FakeVision:
    """An AI task that says whether the cleaner moved, and looks at the files."""

    def __init__(self, hass: HomeAssistant, answers: list[str]) -> None:
        self.hass = hass
        self.answers = answers
        self.calls: list[dict[str, Any]] = []
        self.files: list[Path] = []
        hass.services.async_register(
            "ai_task",
            "generate_data",
            self._handle,
            supports_response=SupportsResponse.ONLY,
        )

    async def _handle(self, call: ServiceCall) -> dict[str, Any]:
        self.calls.append(dict(call.data))
        prefix = f"media-source://{DOMAIN}/"
        for attachment in call.data["attachments"]:
            media_id = attachment["media_content_id"]
            item = MediaSourceItem(
                self.hass, DOMAIN, media_id.removeprefix(prefix), None
            )
            media = await PoolWiseMediaSource(self.hass).async_resolve_media(item)
            assert media.path.read_bytes().startswith(b"image")
            self.files.append(media.path)
        return {"conversation_id": "1", "data": {"moved": self.answers.pop(0)}}


class TestCamera:
    """A cleaner that stands still without changing the flow."""

    @pytest.fixture
    def entry_options(self, entry_options: dict[str, Any]) -> dict[str, Any]:
        return {
            **entry_options,
            CONF_CLEANER_CAMERA_CHECK: True,
            CONF_POOL_CAMERA: CAMERA,
            CONF_CLEANER_AI_TASK: AI_ENTITY,
        }

    @pytest.fixture(autouse=True)
    def images(self) -> Any:
        taken: list[bytes] = []

        async def _image(self: SuctionManager) -> bytes:
            taken.append(f"image {len(taken)}".encode())
            return taken[-1]

        with patch.object(SuctionManager, "_async_image", _image):
            yield taken

    async def _wait(
        self, hass: HomeAssistant, freezer: FrozenDateTimeFactory, minutes: int
    ) -> None:
        for _ in range(minutes):
            await _pump(hass, freezer, 1, 531)
            await hass.async_block_till_done(wait_background_tasks=True)

    async def test_two_answers_of_no_in_a_row_are_a_task(
        self,
        hass: HomeAssistant,
        mock_entry: MockConfigEntry,
        freezer: FrozenDateTimeFactory,
        images: list[bytes],
    ) -> None:
        notifications = await _start(hass, mock_entry, freezer)
        vision = FakeVision(hass, ["no", "no", "yes"])
        # Nothing is looked at before two hours of pump on the cleaner.
        await self._wait(hass, freezer, 115)
        assert images == [] and vision.calls == []
        await self._wait(hass, freezer, 8)
        assert len(images) == 1 and vision.calls == []
        # Ten minutes later, the second image and the question.
        await self._wait(hass, freezer, 11)
        assert len(vision.calls) == 1
        call = vision.calls[0]
        assert call["entity_id"] == AI_ENTITY
        assert len(call["attachments"]) == 2
        assert "changed its place" in call["instructions"]
        assert "check_cleaner" not in _tasks(hass)  # one "no" is not enough
        assert _sensor(hass, "pool_cleaner").attributes["camera_not_moved"] == 1

        # After a "no" it looks again at once.
        await self._wait(hass, freezer, 13)
        assert len(vision.calls) == 2
        task = _tasks(hass)["check_cleaner"]
        assert task["reason"] == "camera"
        assert "same place" in task["description"]
        assert _sensor(hass, "pool_cleaner").state == "stuck"
        assert _about_cleaner(notifications) == ["PoolWise: check the pool cleaner"]
        assert hass.states.get(PUMP).state == "on"

        # No image outlives its check.
        assert len(vision.files) == 4
        assert not any(path.exists() for path in vision.files)
        manager = mock_entry.runtime_data.suction
        assert manager._files == {}
        assert "image" not in str(manager.as_dict())

        # It moves again: the task closes by itself at the next look.
        await self._wait(hass, freezer, 135)
        assert len(vision.calls) == 3
        assert "check_cleaner" not in _tasks(hass)
        assert len(_about_cleaner(notifications)) == 1

    async def test_an_answer_of_yes_is_nothing(
        self,
        hass: HomeAssistant,
        mock_entry: MockConfigEntry,
        freezer: FrozenDateTimeFactory,
    ) -> None:
        notifications = await _start(hass, mock_entry, freezer)
        vision = FakeVision(hass, ["no", "yes", "unknown"])
        await self._wait(hass, freezer, 160)
        assert len(vision.calls) == 2  # the "no", and the look right after it
        cleaner = _sensor(hass, "pool_cleaner")
        assert cleaner.state == "ok"
        assert cleaner.attributes["camera_not_moved"] == 0
        assert cleaner.attributes["camera_last_check"]["moved"] is True
        assert "check_cleaner" not in _tasks(hass)
        assert _about_cleaner(notifications) == []

    async def test_only_with_the_suction_on_the_cleaner(
        self,
        hass: HomeAssistant,
        mock_entry: MockConfigEntry,
        freezer: FrozenDateTimeFactory,
        images: list[bytes],
    ) -> None:
        await _start(hass, mock_entry, freezer)
        vision = FakeVision(hass, ["no", "no"])
        await _select(hass, "skimmers")
        await self._wait(hass, freezer, 150)
        assert images == [] and vision.calls == []


async def test_without_a_camera_the_check_is_not_active(
    hass: HomeAssistant,
    entry_options: dict[str, Any],
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    # Asked for in the form with no camera or no AI task: refused.
    values = {**DEFAULT_PARAMETERS, CONF_CLEANER_CAMERA_CHECK: True}
    assert validate(STEP_CLEANER, values) == {
        CONF_CLEANER_CAMERA_CHECK: "cleaner_camera_needs"
    }
    assert validate(STEP_CLEANER, {**values, CONF_POOL_CAMERA: CAMERA}) == {
        CONF_CLEANER_CAMERA_CHECK: "cleaner_camera_needs"
    }
    ready = {**values, CONF_POOL_CAMERA: CAMERA, CONF_CLEANER_AI_TASK: AI_ENTITY}
    assert validate(STEP_CLEANER, ready) == {}
    assert DEFAULT_PARAMETERS[CONF_CLEANER_CAMERA_CHECK] is False

    # Stored on with the camera gone: it does nothing.
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="PoolWise",
        version=mock_entry.version,
        minor_version=mock_entry.minor_version,
        data={"name": "PoolWise"},
        options={**entry_options, CONF_CLEANER_CAMERA_CHECK: True},
    )
    await _start(hass, entry, freezer)
    vision = FakeVision(hass, ["no", "no"])
    with patch.object(SuctionManager, "_async_image") as image:
        await _pump(hass, freezer, 150, 531)
        await hass.async_block_till_done(wait_background_tasks=True)
    assert image.call_count == 0 and vision.calls == []
    assert entry.runtime_data.suction.camera_active is False
    assert _sensor(hass, "pool_cleaner").attributes["camera_check"] is False


# --- the wind with leaves --------------------------------------------------
class TestLeafWind:
    """Gusts well under a wind episode that fill the pool with leaves."""

    @pytest.fixture
    def entry_options(self, entry_options: dict[str, Any]) -> dict[str, Any]:
        return {
            **entry_options,
            CONF_GUST_SENSOR: GUSTS,
            CONF_WEATHER_ENTITY: WEATHER,
        }

    async def test_measured_gusts_raise_a_task_once_a_day(
        self,
        hass: HomeAssistant,
        mock_entry: MockConfigEntry,
        freezer: FrozenDateTimeFactory,
    ) -> None:
        await hass.config.async_set_time_zone("UTC")
        await _start(hass, mock_entry, freezer)
        _gust(hass, 30)
        await run(hass, freezer, 5, ph=7.4, orp=700)
        assert "leaf_wind" not in _tasks(hass)

        # 46 km/h with the pump stopped: under an episode, over the leaves.
        _gust(hass, 46)
        await run(hass, freezer, 20, ph=7.4, orp=700)
        cleaner = _sensor(hass, "pool_cleaner")
        assert cleaner.attributes["leaf_wind"] is True
        assert cleaner.attributes["filter_watched_closely"] is True
        assert "leaf_wind" not in _tasks(hass)  # when the wind is over
        assert _sensor(hass, "weather_risk").attributes["episodes"] == []
        _gust(hass, 18)
        await run(hass, freezer, 31, ph=7.4, orp=700)
        task = _tasks(hass)["leaf_wind"]
        assert task["title"] == "Check the baskets and the pool cleaner"
        assert "46 km/h" in task["description"]

        coordinator = mock_entry.runtime_data
        await coordinator.tasks.async_complete(task["uid"])
        await hass.async_block_till_done()
        assert "leaf_wind" not in _tasks(hass)

        # It blows again the same day: no second task.
        _gust(hass, 52)
        await run(hass, freezer, 10, ph=7.4, orp=700)
        _gust(hass, 12)
        await run(hass, freezer, 40, ph=7.4, orp=700)
        assert "leaf_wind" not in _tasks(hass)
        assert _sensor(hass, "filter_state").attributes["watched_closely"] is True

        # The day after it does.
        freezer.move_to(START + timedelta(days=1))
        _gust(hass, 40)
        await run(hass, freezer, 5, ph=7.4, orp=700)
        _gust(hass, 10)
        await run(hass, freezer, 31, ph=7.4, orp=700)
        assert "40 km/h" in _tasks(hass)["leaf_wind"]["description"]

    async def test_with_the_pump_running_too(
        self,
        hass: HomeAssistant,
        mock_entry: MockConfigEntry,
        freezer: FrozenDateTimeFactory,
    ) -> None:
        await _start(hass, mock_entry, freezer)
        _gust(hass, 38)
        await _pump(hass, freezer, 10, 531)
        _gust(hass, 15)
        await _pump(hass, freezer, 31, 531)
        assert "leaf_wind" in _tasks(hass)
        assert hass.states.get(PUMP).state == "on"

    async def test_no_sensor_no_task(
        self,
        hass: HomeAssistant,
        mock_entry: MockConfigEntry,
        freezer: FrozenDateTimeFactory,
    ) -> None:
        assert DEFAULT_PARAMETERS.get(CONF_GUST_SENSOR) is None
        options = {k: v for k, v in mock_entry.options.items() if k != CONF_GUST_SENSOR}
        entry = MockConfigEntry(
            domain=DOMAIN,
            title="PoolWise",
            version=mock_entry.version,
            minor_version=mock_entry.minor_version,
            data={"name": "PoolWise"},
            options=options,
        )
        await _start(hass, entry, freezer)
        _gust(hass, 70)
        await run(hass, freezer, 10, ph=7.4, orp=700)
        _gust(hass, 5)
        await run(hass, freezer, 40, ph=7.4, orp=700)
        assert "leaf_wind" not in _tasks(hass)

    async def test_the_forecast_adds_a_line_to_the_weather_of_the_card(
        self,
        hass: HomeAssistant,
        mock_entry: MockConfigEntry,
        freezer: FrozenDateTimeFactory,
    ) -> None:
        freezer.move_to(START)
        # Tomorrow: gusts of 45 km/h, under the 60 of a wind episode.
        hours = {offset: {"wind_gust_speed": 45.0} for offset in (26, 27, 28)}
        hours[27] = {"wind_gust_speed": 48.0}
        with patch("tests.integration.test_episodes.START", START):
            _forecast(hass, hours)
            await _start(hass, mock_entry, freezer)
            await _settle(hass, freezer)
        risk = _sensor(hass, "weather_risk")
        assert risk.state == "none"
        assert risk.attributes["episodes"] == []
        leaves = risk.attributes["leaf_wind"]
        assert leaves["gust"] == 48
        assert leaves["cleaner"] is True
        assert datetime.fromisoformat(leaves["start"]) == START + timedelta(hours=26)

    async def test_a_calm_forecast_adds_nothing(
        self,
        hass: HomeAssistant,
        mock_entry: MockConfigEntry,
        freezer: FrozenDateTimeFactory,
    ) -> None:
        freezer.move_to(START)
        with patch("tests.integration.test_episodes.START", START):
            _forecast(hass, {26: {"wind_gust_speed": 30.0}})
            await _start(hass, mock_entry, freezer)
            await _settle(hass, freezer)
        assert _sensor(hass, "weather_risk").attributes["leaf_wind"] is None

    async def test_wind_teaches_how_fast_the_filter_loads_up(
        self,
        hass: HomeAssistant,
        mock_entry: MockConfigEntry,
        freezer: FrozenDateTimeFactory,
    ) -> None:
        await hass.config.async_set_time_zone("UTC")
        await _start(hass, mock_entry, freezer)
        _gust(hass, 10)
        # A calm day: four hours, 0.2 % an hour.
        await _pump(hass, freezer, 240, 531, 527)
        await _stop(hass, freezer)
        # A windy one: four hours, 1 % an hour.
        _gust(hass, 44)
        await _pump(hass, freezer, 240, 527, 506)
        fouling = mock_entry.runtime_data.suction.fouling
        assert fouling.pace(False) == pytest.approx(0.2, abs=0.08)
        assert fouling.pace(True) == pytest.approx(1.0, abs=0.2)
        assert fouling.ratio() == pytest.approx(5.0, abs=2.0)
        diagnostics = mock_entry.runtime_data.suction.diagnostics()
        days = diagnostics["fouling"]["days"]
        assert days[-1]["windy"] is True and days[-1]["gust"] == 44.0
        assert diagnostics["fouling"]["ratio"] == pytest.approx(fouling.ratio())


# --- the cleaning mode with the cleaner always on ----------------------------
async def test_the_cleaning_mode_asks_for_no_valves(
    hass: HomeAssistant, mock_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    await _start(hass, mock_entry, freezer)
    coordinator = mock_entry.runtime_data
    hass.states.async_set(PUMP, "on")
    await run(hass, freezer, 2, ph=7.4, orp=700)

    # After mud rain the floor is the cleaner's: a person only looks.
    coordinator.cleaning.want_vacuum("mud_rain", dt_util.utcnow())
    await run(hass, freezer, 1, ph=7.4, orp=700)
    task = _tasks(hass)["vacuum"]
    assert task["title"] == "Check that the pool cleaner covers the floor"
    assert "no valves to move" in task["description"]

    await hass.services.async_call(DOMAIN, "start_cleaning", {}, blocking=True)
    await hass.async_block_till_done()
    words = _sensor(hass, "cleaning_assistant").attributes["instructions"]
    assert "already on the pool cleaner" in words
    assert "skimmer" not in words
    await hass.services.async_call(DOMAIN, "stop_cleaning", {}, blocking=True)
    await hass.async_block_till_done()

    # With the suction on the skimmers the valves are asked for, as before.
    await _select(hass, "skimmers")
    await hass.services.async_call(DOMAIN, "start_cleaning", {}, blocking=True)
    await hass.async_block_till_done()
    words = _sensor(hass, "cleaning_assistant").attributes["instructions"]
    assert words.startswith("Close the skimmer valves")
    assert _tasks(hass).get("vacuum") is None  # the cleaning is under way


async def test_a_backwash_starts_the_baselines_again(
    hass: HomeAssistant, mock_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    await _start(hass, mock_entry, freezer)
    await _select(hass, "skimmers")
    await _pump(hass, freezer, 30, 750)
    await _select(hass, "cleaner")
    await _pump(hass, freezer, 30, 660, 640)
    monitor = mock_entry.runtime_data.care.monitor
    assert set(monitor.baselines) == {"skimmers", "cleaner"}

    # The guided backwash ends: a clean filter for every position.
    cleaning = mock_entry.runtime_data.cleaning
    cleaning.mode, cleaning.washed = "backwash", True
    await cleaning._async_finish()
    await hass.async_block_till_done()
    assert monitor.baselines == {}
    filt = _sensor(hass, "filter_state")
    assert filt.state == "learning"
    assert filt.attributes["relearn"] == ["skimmers"]
    assert float(_sensor(hass, "filter_hours").state) == 0

    # The position of now learns at once, from clean.
    await _pump(hass, freezer, 30, 672)
    assert float(_sensor(hass, "pump_power_baseline").state) == pytest.approx(672)
    assert _sensor(hass, "filter_state").attributes["relearn"] == ["skimmers"]
    # The other one at its next run.
    await _select(hass, "skimmers")
    await _pump(hass, freezer, 30, 762)
    assert float(_sensor(hass, "pump_power_baseline").state) == pytest.approx(
        762, abs=2
    )
    assert _sensor(hass, "filter_state").attributes["relearn"] == []
