"""The suction of the pump, the pool cleaner on it and the leaves of the wind.

Where the pump takes its water from is chosen by hand with valves: the
skimmers, the main drain, the port of the pool cleaner, or a mix. PoolWise
cannot see the valves, so the user says where they are (a select, the card
or the ``set_suction`` action) and the filter monitor keeps one baseline for
each position.

With the suction on a cleaner that hangs from it all the time, the power
of the pump also tells about the cleaner:

- a fall of a few percent within minutes that stays: its mouth or its hose
  are blocked;
- the power swinging up and down: the pump swallows air, the hose is out
  of the water or loose;
- and, for a cleaner that stands still without changing the flow, which the
  power cannot see, two images of a camera a few minutes apart and an AI
  task that says whether it has moved. The images live only for the check.

Wind well under a wind episode is enough to fill a pool with leaves: the
gusts a station measures raise a task when the wind is over, the filter is
watched closer for some hours, and how much faster it loads up after wind
is learned.

Nothing here stops the pump or the dosing: it only tells.
"""

from __future__ import annotations

import asyncio
from datetime import datetime, timedelta
import logging
import os
from pathlib import Path
import tempfile
from typing import TYPE_CHECKING, Any
from uuid import uuid4

from homeassistant.const import ATTR_UNIT_OF_MEASUREMENT, UnitOfSpeed
from homeassistant.core import Event, EventStateChangedData, HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.event import async_track_state_change_event
from homeassistant.util import dt as dt_util
from homeassistant.util.unit_conversion import SpeedConverter

from .const import (
    CONF_CLEANER_AI_TASK,
    CONF_CLEANER_AIR_MINUTES,
    CONF_CLEANER_AIR_SWING,
    CONF_CLEANER_CAMERA_CHECK,
    CONF_CLEANER_CAMERA_EVERY,
    CONF_CLEANER_CAMERA_GAP,
    CONF_CLEANER_STEP_DROP,
    CONF_CLEANER_STEP_MINUTES,
    CONF_GUST_SENSOR,
    CONF_LEAF_WIND_GUST,
    CONF_POOL_CAMERA,
    CONF_PUMP_POWER_SENSOR,
    CONF_PUMP_VOLTAGE_SENSOR,
    CONF_SUCTION_DEFAULT,
    DOMAIN,
    SETTING_SUCTION,
)
from .inputs import get_state, parse_float
from .messages import number, text
from .model.cleaner import (
    EVENT_AIR,
    EVENT_STUCK,
    AirDetector,
    Fouling,
    StepDetector,
)
from .model.episodes import GUST_FACTOR, KIND_WIND
from .model.filter_power import (
    CLEANER_POSITIONS,
    SUCTION_CLEANER,
    SUCTION_POSITIONS,
    SUCTION_SKIMMERS,
    normalised,
)

if TYPE_CHECKING:
    from .coordinator import PoolWiseCoordinator

_LOGGER = logging.getLogger(__name__)

CLEANER_OK = "ok"
CLEANER_STUCK = "stuck"
CLEANER_AIR = "air"
CLEANER_NOT_WATCHED = "not_watched"
CLEANER_STATES = [CLEANER_OK, CLEANER_STUCK, CLEANER_AIR, CLEANER_NOT_WATCHED]

TASK_CHECK_CLEANER = "check_cleaner"
TASK_CLEANER_AIR = "cleaner_air"
TASK_LEAF_WIND = "leaf_wind"

REASON_POWER = "power_step"
REASON_CAMERA = "camera"

WIND_OVER = timedelta(minutes=30)  # with no gust over the threshold
WINDY_FOR = timedelta(hours=24)  # leaves keep coming down and in
FINE_WATCH = timedelta(hours=12)  # the filter is watched closer this long
LEAF_TASK_KEPT = timedelta(hours=48)
FORECAST_AHEAD = timedelta(hours=48)
QUICKEN_WITHIN = timedelta(hours=24)  # wind this near shortens the estimate
NOT_MOVING = 2  # answers of "it has not moved" in a row
CAMERA_KEPT = 10

AI_DOMAIN = "ai_task"
AI_SERVICE = "generate_data"
AI_TASK_NAME = "PoolWise pool cleaner check"
JPEG_TYPE = "image/jpeg"
MOVED_YES = "yes"
MOVED_NO = "no"
MOVED_UNKNOWN = "unknown"
AI_INSTRUCTIONS = (
    "The two images show the same swimming pool from the same camera, the "
    "second taken {minutes} minutes after the first. There is an automatic "
    "pool cleaner on the floor of the pool. Has the cleaner changed its "
    "place between the first image and the second? Answer 'yes' if it is "
    "clearly somewhere else, 'no' if it is in the same place, and 'unknown' "
    "if you cannot see the cleaner in both images (darkness, reflections, "
    "it is out of view)."
)
AI_STRUCTURE: dict[str, Any] = {
    "moved": {
        "description": "Whether the pool cleaner changed its place",
        "required": True,
        "selector": {"select": {"options": [MOVED_YES, MOVED_NO, MOVED_UNKNOWN]}},
    },
    "notes": {
        "description": "Anything worth knowing about the images, in a few words",
        "selector": {"text": {}},
    },
}


def _iso(value: datetime | None) -> str | None:
    return value.isoformat() if value else None


def _when(value: Any) -> datetime | None:
    return datetime.fromisoformat(value) if isinstance(value, str) and value else None


def _write_temporary(data: bytes) -> Path:
    handle, name = tempfile.mkstemp(prefix="poolwise_cleaner_", suffix=".jpg")
    with os.fdopen(handle, "wb") as file:
        file.write(data)
    return Path(name)


def _remove(paths: list[Path]) -> None:
    for path in paths:
        path.unlink(missing_ok=True)


class SuctionManager:
    """The position of the suction and what it lets PoolWise watch."""

    def __init__(self, hass: HomeAssistant, coordinator: PoolWiseCoordinator) -> None:
        """Initialise."""
        self._hass = hass
        self._coordinator = coordinator
        options = coordinator.options
        self._options = options
        self.step = StepDetector(
            float(options[CONF_CLEANER_STEP_DROP]),
            float(options[CONF_CLEANER_STEP_MINUTES]),
        )
        self.air = AirDetector(
            float(options[CONF_CLEANER_AIR_SWING]),
            float(options[CONF_CLEANER_AIR_MINUTES]),
        )
        self.fouling = Fouling()
        self._watching = False
        self._sampled: datetime | None = None
        # The camera.
        self.not_moved = 0  # answers of "no" in a row
        self.camera_stuck = False
        self.camera_checks: list[dict[str, Any]] = []
        self._camera_seconds = 0.0  # of pump on the cleaner since the last
        self._camera_first: tuple[datetime, bytes] | None = None
        self._camera_task: asyncio.Task[None] | None = None
        self._files: dict[str, Path] = {}
        self._tick: datetime | None = None
        # The wind.
        self.wind_active = False
        self.wind_peak: float | None = None
        self.wind_last: datetime | None = None  # last gust over the threshold
        self.wind_task: dict[str, Any] | None = None
        # When the power last said the cleaner was blocked or taking air:
        # a power that comes back after that is the cleaner, not the filter.
        self.troubled_at: datetime | None = None
        self.wind_task_day: str | None = None

    # --- persistence -------------------------------------------------------
    def as_dict(self) -> dict[str, Any]:
        """Serialise: never an image."""
        return {
            "step": self.step.as_dict(),
            "air": self.air.as_dict(),
            "fouling": self.fouling.as_dict(),
            "not_moved": self.not_moved,
            "camera_stuck": self.camera_stuck,
            "camera_checks": [dict(item) for item in self.camera_checks],
            "camera_seconds": round(self._camera_seconds, 1),
            "wind": {
                "active": self.wind_active,
                "peak": self.wind_peak,
                "last": _iso(self.wind_last),
                "task": self.wind_task,
                "task_day": self.wind_task_day,
            },
        }

    def load(self, data: dict[str, Any] | None) -> None:
        """Restore."""
        if not data:
            return
        self.step.load(data.get("step"))
        self.air.load(data.get("air"))
        self.fouling.load(data.get("fouling"))
        self.not_moved = int(data.get("not_moved") or 0)
        self.camera_stuck = bool(data.get("camera_stuck"))
        self.camera_checks = [dict(item) for item in data.get("camera_checks") or []]
        self._camera_seconds = float(data.get("camera_seconds") or 0.0)
        wind = data.get("wind") or {}
        self.wind_active = bool(wind.get("active"))
        self.wind_peak = wind.get("peak")
        self.wind_last = _when(wind.get("last"))
        self.wind_task = wind.get("task") or None
        self.wind_task_day = wind.get("task_day")

    @callback
    def async_start(self) -> None:
        """Listen to the power between evaluations: a swing lasts seconds."""
        sensor = self._options.get(CONF_PUMP_POWER_SENSOR)
        if sensor:
            self._coordinator.config_entry.async_on_unload(
                async_track_state_change_event(self._hass, [sensor], self._on_power)
            )

    @callback
    def async_shutdown(self) -> None:
        """The entry unloads: the check under way goes, and its images."""
        task, self._camera_task = self._camera_task, None
        if task is not None and not task.done():
            task.cancel()
        self._camera_first = None

    # --- the position ------------------------------------------------------
    @property
    def position(self) -> str:
        """Where the valves are: what the user said, else the default."""
        chosen = self._coordinator.live.get(SETTING_SUCTION)
        if chosen in SUCTION_POSITIONS:
            return str(chosen)
        default = self._options.get(CONF_SUCTION_DEFAULT)
        return str(default) if default in SUCTION_POSITIONS else SUCTION_SKIMMERS

    @property
    def on_cleaner(self) -> bool:
        """Whether the pool cleaner is sucking (alone or in a mix)."""
        return self.position in CLEANER_POSITIONS

    async def async_set_position(self, position: str) -> None:
        """The user moved the valves."""
        self._coordinator.set_live(SETTING_SUCTION, position)
        await self._coordinator.async_save_now()

    @callback
    def on_position_changed(self) -> None:
        """Another flow: what was usual is no longer so."""
        self.step.reset()
        self.air.reset()
        self._clear_camera()

    @callback
    def on_filter_cleaned(self) -> None:
        """A clean filter moves more water: the usual power starts again."""
        self.step.reset()
        self.air.reset()

    # --- the power ---------------------------------------------------------
    @property
    def power_watched(self) -> bool:
        """Whether the power of the pump can tell about the cleaner."""
        return bool(self._options.get(CONF_PUMP_POWER_SENSOR))

    def _steady(self) -> bool:
        coordinator = self._coordinator
        monitor = coordinator.care.monitor
        return (
            self.power_watched
            and self.on_cleaner
            and monitor.steady
            and not monitor.no_flow
            and not coordinator.cleaning.active
        )

    @callback
    def _on_power(self, event: Event[EventStateChangedData]) -> None:
        """A reading between two evaluations."""
        if not self._watching:
            return
        power = parse_float(event.data["new_state"])
        if power is None:
            return
        voltage = parse_float(
            get_state(self._hass, self._options.get(CONF_PUMP_VOLTAGE_SENSOR))
        )
        now = dt_util.utcnow()
        if self._sample(now, normalised(power, voltage)):
            self._coordinator.async_evaluate_soon()

    def _sample(self, now: datetime, value: float) -> bool:
        """One steady reading for both detectors; True: something changed."""
        self._sampled = now
        hass = self._hass
        changed = False
        event = self.step.feed(now, value)
        if event is not None:
            changed = True
            if event == EVENT_STUCK and not self.camera_stuck:
                self._notify(
                    TASK_CHECK_CLEANER,
                    "cleaner_stuck",
                    percent=number(hass, self.step.fall or 0.0, 0),
                )
        event = self.air.feed(now, value)
        if event is not None:
            changed = True
            if event == EVENT_AIR:
                self._notify(
                    TASK_CLEANER_AIR,
                    "cleaner_air",
                    percent=number(hass, self.air.spread or 0.0, 0),
                )
        return changed

    # --- every evaluation --------------------------------------------------
    @callback
    def evaluate(self, now: datetime) -> None:
        """One step: the cleaner, the camera, the wind and what it teaches."""
        coordinator = self._coordinator
        elapsed = 0.0
        if self._tick is not None:
            elapsed = min(max((now - self._tick).total_seconds(), 0.0), 300.0)
        self._tick = now
        watching = self._steady()
        if self._watching and not watching:
            self.step.new_run()
            self.air.new_run()
        self._watching = watching
        power = coordinator.care.monitor.power
        if watching and power is not None and self._sampled != now:
            self._sample(now, power)
        if self.step.stuck or self.air.air:
            self.troubled_at = now
        self._update_wind(now)
        self._learn(now)
        self._update_camera(now, elapsed)

    def _learn(self, now: datetime) -> None:
        """What the filter lost lately, filed under wind or under calm."""
        segments = self._coordinator.care.monitor.take_segments()
        if not segments:
            return
        windy = self.windy(now)
        day = dt_util.as_local(now).date().isoformat()
        for segment in segments:
            self.fouling.add(
                day, segment["drop"], segment["hours"], windy, self.wind_peak
            )

    # --- the wind ----------------------------------------------------------
    @property
    def leaf_gust(self) -> float:
        """Gusts from which leaves are expected, in km/h; 0: off."""
        return float(self._options.get(CONF_LEAF_WIND_GUST) or 0.0)

    def measured_gust(self) -> float | None:
        """The gusts the station measures now, in km/h."""
        state = get_state(self._hass, self._options.get(CONF_GUST_SENSOR))
        value = parse_float(state)
        if value is None or state is None:
            return None
        unit = state.attributes.get(ATTR_UNIT_OF_MEASUREMENT)
        if unit and unit != UnitOfSpeed.KILOMETERS_PER_HOUR:
            try:
                return SpeedConverter.convert(
                    value, unit, UnitOfSpeed.KILOMETERS_PER_HOUR
                )
            except HomeAssistantError:
                return value
        return value

    def _update_wind(self, now: datetime) -> None:
        limit = self.leaf_gust
        task = self.wind_task
        if task is not None and now - datetime.fromisoformat(task["since"]) >= (
            LEAF_TASK_KEPT
        ):
            self.wind_task = None
        if limit <= 0 or not self._options.get(CONF_GUST_SENSOR):
            self.wind_active = False
            return
        gust = self.measured_gust()
        if gust is not None and gust >= limit:
            if not self.wind_active:
                self.wind_active = True
                self.wind_peak = gust
            self.wind_peak = max(gust, self.wind_peak or 0.0)
            self.wind_last = now
            return
        if not self.wind_active or gust is None:
            # A station that says nothing has not said the wind is over.
            return
        if self.wind_last is not None and now - self.wind_last < WIND_OVER:
            return
        self.wind_active = False
        day = dt_util.as_local(now).date().isoformat()
        if self.wind_task_day == day:
            return  # one a day at most
        self.wind_task_day = day
        self.wind_task = {
            "since": now.isoformat(),
            "gust": round(self.wind_peak or 0.0, 1),
        }

    def windy(self, now: datetime) -> bool:
        """Whether leaves are about: wind now, or within the last day."""
        if self.wind_active:
            return True
        return self.wind_last is not None and now - self.wind_last <= WINDY_FOR

    def fine_watch(self, now: datetime) -> bool:
        """Whether the filter is watched closer: after wind, with the
        cleaner picking up what the wind brought."""
        if not self.on_cleaner:
            return False
        if self.wind_active:
            return True
        return self.wind_last is not None and now - self.wind_last <= FINE_WATCH

    def leaf_wind_forecast(self, now: datetime) -> dict[str, Any] | None:
        """The first gusts over the leaves threshold the forecast brings,
        unless a wind episode already tells about that day."""
        limit = self.leaf_gust
        if limit <= 0:
            return None
        episodes = self._coordinator.episodes
        hourly, daily = episodes.sources.forecast(now)
        covered = {
            dt_util.as_local(episode.start).date()
            for episode in episodes.episodes
            if episode.kind == KIND_WIND
        }
        for item in hourly or daily:
            if item.end <= now or item.at - now > FORECAST_AHEAD:
                continue
            gust = item.gust
            if gust is None and item.wind is not None:
                gust = item.wind * GUST_FACTOR
            if gust is None or gust < limit:
                continue
            start = max(item.at, now)
            day = dt_util.as_local(start).date()
            if day in covered:
                continue
            same_day = [
                other.gust
                for other in hourly or daily
                if other.gust is not None
                and dt_util.as_local(max(other.at, now)).date() == day
            ]
            return {
                "start": start.isoformat(),
                "gust": round(max([gust, *same_day]), 0),
                "cleaner": self.on_cleaner,
            }
        return None

    # --- the filter --------------------------------------------------------
    def wind_factor(self, now: datetime) -> float:
        """How much faster the filter is expected to load up: the learned
        ratio when wind is forecast and the pace of now is one of calm."""
        if self.windy(now):
            return 1.0  # the pace of now already has the leaves in it
        coming = self.leaf_wind_forecast(now)
        if coming is None:
            return 1.0
        if datetime.fromisoformat(coming["start"]) - now > QUICKEN_WITHIN:
            return 1.0
        return self.fouling.ratio() or 1.0

    def saturation_hours(self, now: datetime | None = None) -> float | None:
        """Hours of filtration until the filter counts as clogged."""
        now = now or dt_util.utcnow()
        hours = self._coordinator.care.monitor.hours_to_saturation(
            self.wind_factor(now)
        )
        return None if hours is None else round(hours, 1)

    def saturation_attributes(self) -> dict[str, Any]:
        """What the estimate is made of."""
        now = dt_util.utcnow()
        monitor = self._coordinator.care.monitor
        trend = monitor.trend_per_hour()
        ratio = self.fouling.ratio()
        return {
            "suction": self.position,
            "trend_percent_per_hour": None if trend is None else round(trend, 3),
            "threshold_percent": -monitor.settings.clog_drop,
            "wind_factor": round(self.wind_factor(now), 2),
            "learned_wind_ratio": None if ratio is None else round(ratio, 2),
            "leaf_wind_expected": self.leaf_wind_forecast(now) is not None,
        }

    # --- the camera --------------------------------------------------------
    @property
    def ai_entity(self) -> str | None:
        """The AI task that compares the images, if any."""
        return self._options.get(CONF_CLEANER_AI_TASK) or None

    @property
    def camera_active(self) -> bool:
        """Whether the cleaner is looked at: asked for, and both there."""
        options = self._options
        return bool(
            options.get(CONF_CLEANER_CAMERA_CHECK)
            and options.get(CONF_POOL_CAMERA)
            and self.ai_entity
        )

    def file_of(self, image_id: str) -> Path | None:
        """The temporary file of an image, while the AI task looks at it."""
        return self._files.get(image_id)

    def _clear_camera(self) -> None:
        self.not_moved = 0
        self.camera_stuck = False
        self._camera_first = None
        self._camera_seconds = 0.0

    def _camera_possible(self) -> bool:
        coordinator = self._coordinator
        return (
            self.camera_active
            and self.position == SUCTION_CLEANER
            and coordinator.pump_running is True
            and not coordinator.cleaning.active
        )

    def _update_camera(self, now: datetime, elapsed: float) -> None:
        if not self._camera_possible():
            # The pump stopped or the valves moved: a first image is no
            # longer of any use, and it is not kept.
            self._camera_first = None
            return
        if self._camera_task is not None and not self._camera_task.done():
            return
        first = self._camera_first
        gap = timedelta(minutes=float(self._options[CONF_CLEANER_CAMERA_GAP]))
        if first is not None:
            if now - first[0] >= gap:
                self._run(self._async_compare(now, first))
            return
        self._camera_seconds += elapsed
        every = float(self._options[CONF_CLEANER_CAMERA_EVERY]) * 3600.0
        # After a "no" the next look comes at once: two in a row decide.
        again = self.not_moved and not self.camera_stuck
        if self._camera_seconds >= every or again:
            self._run(self._async_first(now))

    def _run(self, coro: Any) -> None:
        self._camera_task = self._coordinator.config_entry.async_create_background_task(
            self._hass, coro, "poolwise cleaner camera"
        )

    async def _async_image(self) -> bytes | None:
        from homeassistant.components import camera

        entity_id = str(self._options[CONF_POOL_CAMERA])
        try:
            return (await camera.async_get_image(self._hass, entity_id)).content
        except HomeAssistantError as err:
            _LOGGER.debug("No image from %s: %s", entity_id, err)
            return None

    async def _async_first(self, now: datetime) -> None:
        image = await self._async_image()
        self._camera_seconds = 0.0
        if image is None:
            self._log_check(now, None, "no_image")
            return
        self._camera_first = (now, image)

    async def _async_compare(
        self, now: datetime, first: tuple[datetime, bytes]
    ) -> None:
        """The second image, the question, and what the answer means."""
        self._camera_first = None
        image = await self._async_image()
        if image is None:
            self._log_check(now, None, "no_image")
            return
        minutes = (now - first[0]).total_seconds() / 60.0
        moved, error = await self._async_ask([first[1], image], minutes)
        self._log_check(now, moved, error)
        if moved is None:
            return  # nothing seen: it counts neither way
        if moved:
            self.not_moved = 0
            self.camera_stuck = False
        else:
            self.not_moved += 1
            if self.not_moved >= NOT_MOVING and not self.camera_stuck:
                self.camera_stuck = True
                if not self.step.stuck:
                    self._notify(TASK_CHECK_CLEANER, "cleaner_not_moving")
        self._coordinator.async_schedule_save()
        self._coordinator.async_evaluate()

    async def _async_ask(
        self, images: list[bytes], minutes: float
    ) -> tuple[bool | None, str | None]:
        """Ask the AI task whether the cleaner moved between the images."""
        hass = self._hass
        entry_id = self._coordinator.config_entry.entry_id
        paths: list[Path] = []
        ids: list[str] = []
        try:
            for image in images:
                path = await hass.async_add_executor_job(_write_temporary, image)
                paths.append(path)
                image_id = uuid4().hex
                ids.append(image_id)
                self._files[image_id] = path
            response = await hass.services.async_call(
                AI_DOMAIN,
                AI_SERVICE,
                {
                    "task_name": AI_TASK_NAME,
                    "entity_id": self.ai_entity,
                    "instructions": AI_INSTRUCTIONS.format(minutes=round(minutes)),
                    "structure": AI_STRUCTURE,
                    "attachments": [
                        {
                            "media_content_id": (
                                f"media-source://{DOMAIN}/{entry_id}/{image_id}"
                            ),
                            "media_content_type": JPEG_TYPE,
                        }
                        for image_id in ids
                    ],
                },
                blocking=True,
                return_response=True,
            )
        except asyncio.CancelledError:
            raise
        except Exception as err:  # whatever the AI task raises
            _LOGGER.warning("The AI task %s gave no answer: %s", self.ai_entity, err)
            return None, str(err) or type(err).__name__
        finally:
            for image_id in ids:
                self._files.pop(image_id, None)
            await hass.async_add_executor_job(_remove, paths)
        data = (response or {}).get("data")
        answer = data.get("moved") if isinstance(data, dict) else None
        if isinstance(answer, bool):
            return answer, None
        answer = str(answer or "").strip().lower()
        if answer == MOVED_YES:
            return True, None
        if answer == MOVED_NO:
            return False, None
        return None, None if answer == MOVED_UNKNOWN else "no_answer"

    def _log_check(self, now: datetime, moved: bool | None, error: str | None) -> None:
        self.camera_checks.append(
            {"at": now.isoformat(), "moved": moved, "error": error}
        )
        del self.camera_checks[:-CAMERA_KEPT]

    # --- what it asks of the user ------------------------------------------
    @property
    def stuck(self) -> bool:
        """Whether the cleaner looks stuck, by the power or by the camera."""
        return self.on_cleaner and (self.step.stuck or self.camera_stuck)

    @property
    def taking_air(self) -> bool:
        """Whether the cleaner is taking air."""
        return self.on_cleaner and self.air.air

    def state(self) -> str:
        """The cleaner, for its sensor."""
        if not self.on_cleaner or not (self.power_watched or self.camera_active):
            return CLEANER_NOT_WATCHED
        if self.taking_air:
            return CLEANER_AIR
        if self.stuck:
            return CLEANER_STUCK
        return CLEANER_OK

    def tasks(self, now: datetime) -> list[dict[str, Any]]:
        """What the cleaner and the wind ask the user to do now."""
        hass = self._hass
        tasks: list[dict[str, Any]] = []
        if self.stuck:
            by_power = self.step.stuck
            why = (
                text(
                    hass,
                    "task_check_cleaner_why_power",
                    percent=number(hass, self.step.fall or 0.0, 0),
                )
                if by_power
                else text(hass, "task_check_cleaner_why_camera")
            )
            tasks.append(
                {
                    "key": TASK_CHECK_CLEANER,
                    "title": text(hass, "task_check_cleaner"),
                    "description": why + "\n" + text(hass, "task_check_cleaner_how"),
                    "reason": REASON_POWER if by_power else REASON_CAMERA,
                }
            )
        if self.taking_air:
            tasks.append(
                {
                    "key": TASK_CLEANER_AIR,
                    "title": text(hass, "task_cleaner_air"),
                    "description": text(hass, "task_cleaner_air_how"),
                    "reason": "air",
                }
            )
        if self.wind_task is not None:
            tasks.append(
                {
                    "key": TASK_LEAF_WIND,
                    "title": text(hass, "task_leaf_wind"),
                    "description": text(
                        hass,
                        "task_leaf_wind_how",
                        gust=number(hass, float(self.wind_task["gust"]), 0),
                    ),
                    "reason": "wind",
                }
            )
        return tasks

    @callback
    def task_done(self, key: str) -> None:
        """The user did what was asked: the watch starts again from now."""
        if key == TASK_CHECK_CLEANER:
            self.step.reset()
            self._clear_camera()
        elif key == TASK_CLEANER_AIR:
            self.air.reset()
        elif key == TASK_LEAF_WIND:
            self.wind_task = None

    def _notify(self, key: str, message: str, **placeholders: Any) -> None:
        hass = self._hass
        hass.async_create_task(
            self._coordinator.notifier.async_send(
                key,
                text(hass, f"{message}_title", **placeholders),
                text(hass, message, **placeholders),
            )
        )

    # --- for the sensors ---------------------------------------------------
    def attributes(self) -> dict[str, Any]:
        """The cleaner and the wind, for the attributes of the sensor."""
        now = dt_util.utcnow()
        checks = self.camera_checks
        return {
            "suction": self.position,
            "power_watched": self.power_watched and self.on_cleaner,
            "usual_power": self.step.level,
            "blocked_since": _iso(self.step.since),
            "power_drop": self.step.fall,
            "taking_air_since": _iso(self.air.since),
            "power_swing": self.air.spread,
            "camera_check": self.camera_active,
            "camera_not_moved": self.not_moved,
            "camera_last_check": checks[-1] if checks else None,
            "leaf_wind": self.wind_active,
            "leaf_wind_gust": self.wind_peak if self.windy(now) else None,
            "leaf_wind_last": _iso(self.wind_last),
            "filter_watched_closely": self.fine_watch(now),
        }

    def diagnostics(self) -> dict[str, Any]:
        """Everything, with the history of wind against fouling."""
        now = dt_util.utcnow()
        fouling = self.fouling
        return {
            **self.attributes(),
            "state": self.state(),
            "camera_checks": list(self.camera_checks),
            "leaf_wind_threshold": self.leaf_gust,
            "leaf_wind_forecast": self.leaf_wind_forecast(now),
            "fouling": {
                "pace_after_wind": fouling.pace(True),
                "pace_calm": fouling.pace(False),
                "ratio": fouling.ratio(),
                "hours_after_wind": round(fouling.windy["hours"], 2),
                "hours_calm": round(fouling.calm["hours"], 2),
                "days": list(fouling.days),
            },
        }
