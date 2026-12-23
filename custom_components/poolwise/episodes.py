"""Weather episodes: what is coming, what PoolWise does about it and what it did.

The episodes to come are worked out from the sources (see
``weather_sources``) with the thresholds of the options. Around each one
PoolWise changes its plan:

- *before* (within the lead time): the chlorine goes towards the top of its
  range ahead of heavy rain or heat, as long as the ORP probe is trusted;
  hours of filtration are brought forward ahead of heat; the user is told
  what is coming and what to get ready (a clean filter, the cover);
- *during*: nothing is dosed while it rains hard (the rain dilutes and the
  readings are passing ones); the pump and the dosing stop during a
  thunderstorm (a safety stop with the reason ``storm``, set only when the
  stop is free and taken away only when it is this one); the frost
  protection starts with the forecast, before the cold arrives;
- *after*, once what was measured confirms it: more hours of filtration, a
  fresh reading, and the tasks only a person can do (empty the baskets,
  vacuum the pool after mud rain, measure with the kit).

An episode that started is followed to its end and then confirmed or
dropped with what the rain sensor saw. Mud rain nobody could measure is
asked about, and the user answers with one touch. What each episode did to
the water is kept, and the mean by kind and level sizes the next one.
"""

from __future__ import annotations

from dataclasses import replace
from datetime import date, datetime, timedelta
import logging
import math
from typing import TYPE_CHECKING, Any

from homeassistant.const import ATTR_ENTITY_ID, SERVICE_TURN_ON, STATE_OFF
from homeassistant.core import (
    DOMAIN as HOMEASSISTANT_DOMAIN,
    HomeAssistant,
    callback,
)
from homeassistant.util import dt as dt_util

from .const import (
    CONF_FROST_PROTECTION,
    CONF_FROST_TEMPERATURE,
    CONF_POOL_COVER,
    CONF_PUMP_SWITCH,
    CONF_WEATHER_DUST_THRESHOLD,
    CONF_WEATHER_EXTRA_HOURS,
    CONF_WEATHER_GUST,
    CONF_WEATHER_HEAT,
    CONF_WEATHER_LEAD_HOURS,
    CONF_WEATHER_MUD_HOURS,
    CONF_WEATHER_RAIN_DAY,
    CONF_WEATHER_RAIN_HOUR,
    CONF_WEATHER_STORM_STOP,
    CONF_WEATHER_UV,
    PROBE_ORP,
    PRODUCT_ACID,
    PRODUCT_CHLORINE,
)
from .messages import number, text
from .model.chemistry import STATUS_RAIN_PAUSE
from .model.episodes import (
    ALERT_LEVELS,
    KIND_FROST,
    KIND_HEAT,
    KIND_HEAVY_RAIN,
    KIND_MUD_RAIN,
    KIND_STORM,
    KIND_WIND,
    LEVEL_HIGH,
    LEVEL_LOW,
    LEVEL_MEDIUM,
    LEVEL_NONE,
    MERGE_GAP,
    SOURCE_ALERT,
    SOURCE_STATION,
    SOURCE_USER,
    STORM_CONDITIONS,
    Alert,
    Episode,
    Learned,
    Settings,
    chlorine_share,
    detect,
    extra_hours,
    highest,
    level_index,
    risk,
)
from .model.filtration import filtration_day
from .model.probes import CONFIDENCE_LOW
from .pump_link import STATUS_ACCEPTED
from .weather_sources import (
    KEY_EXPIRED,
    KEY_EXPIRING,
    KEY_REJECTED,
    SOURCE_AEMET,
    SOURCE_ALERT_ENTITIES,
    WeatherSources,
)

if TYPE_CHECKING:
    from .coordinator import PoolWiseCoordinator

_LOGGER = logging.getLogger(__name__)

SAFETY_STORM = "storm"

PHASE_FORECAST = "forecast"  # known, still further than the lead time
PHASE_BEFORE = "before"
PHASE_DURING = "during"
PHASE_AFTER = "after"

STATUS_ACTIVE = "active"
STATUS_OCCURRED = "occurred"
STATUS_UNCONFIRMED = "unconfirmed"  # mud rain nobody could measure
STATUS_MISSED = "missed"

TASK_PREPARE_FILTER = "prepare_filter"
TASK_COVER_POOL = "cover_pool"
TASK_EMPTY_BASKETS = "empty_baskets"
TASK_CONFIRM_MUD = "confirm_mud"
TASK_EPISODE_CHECK = "episode_check"
TASK_RENEW_AEMET_KEY = "renew_aemet_key"

RISK_WITHIN = timedelta(hours=48)
AFTER = timedelta(hours=24)  # an episode that happened is followed this long
UNCONFIRMED_KEPT = timedelta(hours=48)
STILL_RAINING = timedelta(minutes=30)  # an episode goes on while it rains
LONGEST_OVERRUN = timedelta(hours=6)
DETECT_EVERY = timedelta(minutes=5)
RENOTIFY_AFTER = timedelta(hours=12)  # the same kind again counts as another
FIT_BEFORE_DEADLINE = timedelta(hours=3)
PH_WATCH = timedelta(days=3)  # after mud rain
PH_WATCH_RISE = 0.15  # pH over the one before the mud that asks for a check
HISTORY_KEPT = 40
CONFIRM_RAIN_SHARE = 0.3  # of the day threshold, for heavy rain to have happened
CONFIRM_RAIN_MM = 2.0
CONFIRM_MUD_MM = 0.2
CONFIRM_WIND_SHARE = 0.4  # mean wind against the gust threshold
FILTER_NEARLY_DUE = 0.8  # share of its hours from which a filter is "nearly due"
WET_KINDS = (KIND_HEAVY_RAIN, KIND_MUD_RAIN)
RECOVERY_KINDS = (KIND_HEAVY_RAIN, KIND_MUD_RAIN, KIND_WIND)
PREPARE_KINDS = (KIND_HEAVY_RAIN, KIND_MUD_RAIN)
COVER_KINDS = (KIND_HEAVY_RAIN, KIND_MUD_RAIN, KIND_WIND)
CHLORINE_KINDS = (KIND_HEAVY_RAIN, KIND_HEAT)


def _iso(value: datetime | None) -> str | None:
    return value.isoformat() if value else None


def _when(value: Any) -> datetime | None:
    return datetime.fromisoformat(value) if value else None


class EpisodeManager:
    """The weather episodes of one pool and the plan around them."""

    def __init__(self, hass: HomeAssistant, coordinator: PoolWiseCoordinator) -> None:
        """Initialise."""
        self._hass = hass
        self._coordinator = coordinator
        options = coordinator.options
        self._options = options
        self.sources = WeatherSources(hass, coordinator)
        self.settings = Settings(
            rain_hour=float(options[CONF_WEATHER_RAIN_HOUR]),
            rain_day=float(options[CONF_WEATHER_RAIN_DAY]),
            dust=float(options[CONF_WEATHER_DUST_THRESHOLD]),
            mud_hours=float(options[CONF_WEATHER_MUD_HOURS]),
            gust=float(options[CONF_WEATHER_GUST]),
            heat=float(options[CONF_WEATHER_HEAT]),
            uv=float(options[CONF_WEATHER_UV]),
            frost=float(options[CONF_FROST_TEMPERATURE]),
        )
        self.lead = timedelta(hours=float(options[CONF_WEATHER_LEAD_HOURS]))
        self.episodes: list[Episode] = []  # the forecast
        self.alerts: list[Alert] = []
        self.tracked: dict[str, dict[str, Any]] = {}  # started, by id
        self.history: list[dict[str, Any]] = []
        self.learned = Learned()
        self.ph_watch_until: datetime | None = None
        self._ph_watch_base: float | None = None  # the pH before the mud
        self._ph_watch_since: datetime | None = None
        self.chlorine_setpoint: float | None = None  # raised ahead of an episode
        self.storm_stop = False
        self._storm_resume = False  # the pump ran when the storm stopped it
        self._chlorine_base: Any = None
        self._detected_at: datetime | None = None
        self._notified: dict[str, str] = {}  # kind -> start of the one told
        self._done: dict[str, str] = {}  # task -> not asked again before
        self._rain_seen: tuple[str | None, float] = (None, 0.0)

    # --- persistence -------------------------------------------------------
    def as_dict(self) -> dict[str, Any]:
        """Serialise."""
        return {
            "sources": self.sources.as_dict(),
            "tracked": {key: dict(record) for key, record in self.tracked.items()},
            "history": [dict(item) for item in self.history],
            "learned": self.learned.as_dict(),
            "ph_watch_until": _iso(self.ph_watch_until),
            "ph_watch_base": self._ph_watch_base,
            "ph_watch_since": _iso(self._ph_watch_since),
            "notified": dict(self._notified),
            "storm_resume": self._storm_resume,
            "done": dict(self._done),
        }

    def load(self, data: dict[str, Any] | None) -> None:
        """Restore."""
        if not data:
            return
        self.sources.load(data.get("sources"))
        self.tracked = {k: dict(v) for k, v in (data.get("tracked") or {}).items()}
        self.history = [dict(item) for item in data.get("history") or []]
        self.learned.load(data.get("learned"))
        self.ph_watch_until = _when(data.get("ph_watch_until"))
        self._ph_watch_base = data.get("ph_watch_base")
        self._ph_watch_since = _when(data.get("ph_watch_since"))
        self._notified = dict(data.get("notified") or {})
        self._storm_resume = bool(data.get("storm_resume", False))
        self._done = dict(data.get("done") or {})

    @callback
    def restore_safety(self) -> None:
        """A storm stop cut by a restart is not kept: it is set again if it
        still storms."""
        link = self._coordinator.link
        if link.safety == SAFETY_STORM:
            link.clear_safety()

    def reset_learning(self) -> None:
        """Forget what the episodes taught."""
        self.learned.reset()
        self.history = []

    # --- phases ------------------------------------------------------------
    def phase(self, episode: Episode, now: datetime) -> str:
        """Where an episode of the forecast is: far, before or under way."""
        if episode.start <= now < episode.end:
            return PHASE_DURING
        if now >= episode.start - self.lead:
            return PHASE_BEFORE
        return PHASE_FORECAST

    def _coming(self, now: datetime, kinds: tuple[str, ...]) -> list[Episode]:
        """Episodes of some kinds inside their lead time, not started yet."""
        return [
            episode
            for episode in self.episodes
            if episode.kind in kinds and self.phase(episode, now) == PHASE_BEFORE
        ]

    def _records(self, status: str, kinds: tuple[str, ...] | None = None) -> list[dict]:
        return [
            record
            for record in self.tracked.values()
            if record["status"] == status and (kinds is None or record["kind"] in kinds)
        ]

    def active(self, kind: str) -> dict[str, Any] | None:
        """The episode of a kind that is under way."""
        return next(iter(self._records(STATUS_ACTIVE, (kind,))), None)

    # --- evaluation --------------------------------------------------------
    @callback
    def evaluate(self, now: datetime, day: date) -> None:
        """One step: the sources, the episodes, the plan."""
        self.sources.request(now)
        self._detect(now)
        rain = self._rain_since_last()
        self._begin_from_forecast(now)
        self._begin_from_station(now)
        for record in list(self.tracked.values()):
            self._follow(record, now, rain)
        self._apply_storm(now)
        self._apply_chlorine(now)
        self._notify_coming(now)
        for key, until in list(self._done.items()):
            if now >= datetime.fromisoformat(until):
                self._done.pop(key)
        if self.ph_watch_until is not None and now >= self.ph_watch_until:
            self.ph_watch_until = None
            self._ph_watch_base = self._ph_watch_since = None
        if self.ph_watch_until is not None and self._ph_watch_base is None:
            # No reading when the mud came down: the first one after it.
            self._ph_watch_base = self._coordinator.care.reading(PRODUCT_ACID, now)

    def _detect(self, now: datetime) -> None:
        sources = self.sources
        alerts = sources.alerts(now)
        if (
            not sources.changed
            and self._detected_at is not None
            and now - self._detected_at < DETECT_EVERY
        ):
            return
        hourly, daily = sources.forecast(now)
        self.episodes = detect(
            now,
            hourly,
            daily,
            sources.dust_forecast(now),
            alerts,
            self.settings,
            dt_util.get_default_time_zone(),
        )
        self.alerts = alerts
        self._detected_at = now
        sources.changed = False

    def _rain_since_last(self) -> float:
        """Rain fallen since the last step, from the rain of the day."""
        care = self._coordinator.care
        day, seen = self._rain_seen
        total = care.rain_mm
        self._rain_seen = (care.rain_day, total)
        if day != care.rain_day:
            return max(total, 0.0) if day is not None else 0.0
        return max(total - seen, 0.0)

    def _snapshot(self) -> dict[str, Any]:
        care = self._coordinator.care
        return {
            "orp": care.reading(PRODUCT_CHLORINE),
            "ph": care.reading(PRODUCT_ACID),
            "power": care.monitor.deviation,
        }

    def _begin(self, episode: Episode, now: datetime) -> dict[str, Any]:
        """An episode started: it is followed from here on."""
        snapshot = self._snapshot()
        record = {
            **episode.as_dict(),
            "id": f"{episode.kind}_{episode.start.isoformat()}",
            "status": STATUS_ACTIVE,
            "begun": now.isoformat(),
            "rain_mm": 0.0,
            "wind_max": None,
            "before": snapshot,
            "orp_min": snapshot["orp"],
            "ph_last": snapshot["ph"],
            "done": [],
        }
        self.tracked[record["id"]] = record
        _LOGGER.info(
            "Weather episode under way: %s (%s) until %s",
            episode.kind,
            episode.level,
            episode.end.isoformat(),
        )
        return record

    def _followed(self, kind: str, start: datetime, end: datetime) -> bool:
        """Whether an episode of a kind is already followed around a time."""
        for record in self.tracked.values():
            if record["kind"] != kind:
                continue
            begun = datetime.fromisoformat(record["start"])
            over = datetime.fromisoformat(record.get("ended") or record["end"])
            if begun - MERGE_GAP <= end and start <= over + MERGE_GAP:
                return True
        return False

    def _begin_from_forecast(self, now: datetime) -> None:
        for episode in self.episodes:
            if episode.kind == KIND_FROST:
                continue  # a frost leaves nothing behind: the forecast is enough
            if not episode.start <= now < episode.end:
                continue
            if not self._followed(episode.kind, episode.start, episode.end):
                self._begin(episode, now)

    def _begin_from_station(self, now: datetime) -> None:
        """Heavy rain nobody forecast: the rain of the day says it."""
        care = self._coordinator.care
        if not care.rain_heavy or self._followed(KIND_HEAVY_RAIN, now - AFTER, now):
            return
        threshold = float(self._options[CONF_WEATHER_RAIN_DAY])
        level = (
            LEVEL_HIGH
            if threshold > 0 and care.rain_mm >= 2.0 * threshold
            else LEVEL_MEDIUM
        )
        record = self._begin(
            Episode(
                KIND_HEAVY_RAIN,
                level,
                now,
                now + STILL_RAINING,
                (SOURCE_STATION,),
                {"mm_day": care.rain_mm},
            ),
            now,
        )
        record["rain_mm"] = care.rain_mm

    def _follow(self, record: dict[str, Any], now: datetime, rain: float) -> None:
        care = self._coordinator.care
        status = record["status"]
        end = datetime.fromisoformat(record["end"])
        if status == STATUS_UNCONFIRMED:
            if now >= end + UNCONFIRMED_KEPT:
                self._close(record, now, STATUS_MISSED)
            return
        orp = care.reading(PRODUCT_CHLORINE, now)
        if orp is not None:
            lowest = record.get("orp_min")
            record["orp_min"] = orp if lowest is None else min(lowest, orp)
        ph = care.reading(PRODUCT_ACID, now)
        if ph is not None:
            record["ph_last"] = ph
        if status == STATUS_OCCURRED:
            if now >= datetime.fromisoformat(record["closes"]):
                self._close(record, now, STATUS_OCCURRED)
            return
        record["rain_mm"] = round(float(record["rain_mm"]) + rain, 2)
        wind = self._coordinator.environment.wind
        if wind is not None:
            record["wind_max"] = max(record.get("wind_max") or 0.0, wind * 3.6)
        start = datetime.fromisoformat(record["start"])
        match = next(
            (
                episode
                for episode in self.episodes
                if episode.kind == record["kind"]
                and episode.overlaps(start, end + MERGE_GAP)
            ),
            None,
        )
        if match is not None:
            record["level"] = highest([record["level"], match.level])
            record["sources"] = sorted({*record["sources"], *match.sources})
            record["data"] = {**record["data"], **match.as_dict()["data"]}
            if match.end > now:
                end = match.end
        raining = self._coordinator.environment.raining()
        if (
            now >= end - STILL_RAINING
            and record["kind"] in WET_KINDS
            and raining is True
            and now + STILL_RAINING - end <= LONGEST_OVERRUN
        ):
            end = max(end, now + STILL_RAINING)
        record["end"] = end.isoformat()
        if now >= end:
            self._finish(record, now)

    def _rain_known(self) -> bool:
        return self._coordinator.environment.raining() is not None

    def _finish(self, record: dict[str, Any], now: datetime) -> None:
        """The time of an episode is over: did it happen?"""
        kind, rain = record["kind"], float(record["rain_mm"])
        happened: bool | None = True
        if kind == KIND_HEAVY_RAIN and self._rain_known():
            threshold = float(self._options[CONF_WEATHER_RAIN_DAY])
            happened = rain >= max(threshold * CONFIRM_RAIN_SHARE, CONFIRM_RAIN_MM)
        elif kind == KIND_MUD_RAIN:
            # Rain was seen: the dust came down. Nothing was seen: ask.
            happened = True if rain >= CONFIRM_MUD_MM else None
        elif kind == KIND_WIND and record.get("wind_max") is not None:
            gust = float(self._options[CONF_WEATHER_GUST])
            happened = float(record["wind_max"]) >= gust * CONFIRM_WIND_SHARE
        record["ended"] = now.isoformat()
        if happened is None:
            record["status"] = STATUS_UNCONFIRMED
            return
        if not happened:
            self._close(record, now, STATUS_MISSED)
            return
        self._occurred(record, now)

    def _occurred(self, record: dict[str, Any], now: datetime) -> None:
        coordinator = self._coordinator
        kind, level = record["kind"], record["level"]
        record["status"] = STATUS_OCCURRED
        record["closes"] = (now + AFTER).isoformat()
        record["extra_hours"] = 0.0
        if kind in RECOVERY_KINDS:
            record["extra_hours"] = extra_hours(
                float(self._options[CONF_WEATHER_EXTRA_HOURS]),
                level,
                self.learned.factor(kind, level),
            )
            day = filtration_day(dt_util.as_local(now), coordinator.day_start)
            deadline = coordinator.deadline
            if deadline is not None and deadline - now < FIT_BEFORE_DEADLINE:
                day += timedelta(days=1)  # no room left today: tomorrow
            record["extra_day"] = day.isoformat()
        if kind in WET_KINDS:
            coordinator.link.want_reading()
        if kind == KIND_MUD_RAIN:
            self.ph_watch_until = now + PH_WATCH
            before = (record.get("before") or {}).get("ph")
            self._ph_watch_base = (
                before
                if before is not None
                else coordinator.care.reading(PRODUCT_ACID, now)
            )
            self._ph_watch_since = now
            coordinator.cleaning.want_vacuum(KIND_MUD_RAIN, now)
        _LOGGER.info("Weather episode happened: %s (%s)", kind, level)

    def _close(self, record: dict[str, Any], now: datetime, status: str) -> None:
        """An episode leaves the list; what it did is kept and learned from."""
        self.tracked.pop(record["id"], None)
        effect: dict[str, Any] = {}
        if status == STATUS_OCCURRED:
            before = record.get("before") or {}
            power = self._coordinator.care.monitor.deviation
            orp, lowest = before.get("orp"), record.get("orp_min")
            ph, last = before.get("ph"), record.get("ph_last")
            effect = {
                "orp_drop": None
                if orp is None or lowest is None
                else round(orp - lowest, 1),
                "ph_change": None
                if ph is None or last is None
                else round(last - ph, 3),
                "rain_mm": record.get("rain_mm"),
                "power_drop": None
                if before.get("power") is None or power is None
                else round(before["power"] - power, 2),
                "extra_hours": record.get("extra_hours"),
            }
            self.learned.add(record["kind"], record["level"], effect)
        self.history.append(
            {
                "kind": record["kind"],
                "level": record["level"],
                "start": record["start"],
                "end": record.get("ended") or record["end"],
                "sources": record["sources"],
                "status": status,
                "confirmed_by": record.get("confirmed_by"),
                "effect": effect,
            }
        )
        del self.history[:-HISTORY_KEPT]

    # --- the plan ----------------------------------------------------------
    def dosing_pause(self, now: datetime | None = None) -> str | None:
        """Why nothing is dosed now because of the weather; None: it is."""
        if not self._records(STATUS_ACTIVE, WET_KINDS):
            return None
        if self._coordinator.environment.raining() is False:
            return None  # the forecast said rain and it is not raining
        return STATUS_RAIN_PAUSE

    def ph_rise(self, now: datetime) -> float | None:
        """How far the pH went up since the mud rain, while it is watched.

        Saharan dust is alkaline: for some days after it a rise of the pH
        that would otherwise pass as noise asks for a look with the kit.
        """
        if self.ph_watch_until is None or self._ph_watch_base is None:
            return None
        ph = self._coordinator.care.reading(PRODUCT_ACID, now)
        return None if ph is None else round(ph - self._ph_watch_base, 2)

    @property
    def readings_transient(self) -> bool:
        """Whether the readings of now are passing ones (it rains hard)."""
        return self.dosing_pause() is not None

    def frost_expected(self, now: datetime) -> bool:
        """Whether the forecast expects a frost now or within the hour."""
        return any(
            episode.kind == KIND_FROST
            and episode.start - timedelta(hours=1) <= now < episode.end
            for episode in self.episodes
        )

    def extra_hours(self, now: datetime, day: date) -> float:
        """Hours of filtration the episodes add to a filtration day."""
        base = float(self._options[CONF_WEATHER_EXTRA_HOURS])
        hours = [
            float(record.get("extra_hours") or 0.0)
            for record in self._records(STATUS_OCCURRED, RECOVERY_KINDS)
            if record.get("extra_day") == day.isoformat()
        ]
        for episode in self.episodes:
            if self._heat_counted():
                break
            if episode.kind == KIND_HEAT and self.phase(episode, now) in (
                PHASE_BEFORE,
                PHASE_DURING,
            ):
                hours.append(
                    extra_hours(
                        base,
                        episode.level,
                        self.learned.factor(KIND_HEAT, episode.level),
                    )
                )
        return max(hours, default=0.0)

    def _heat_counted(self) -> bool:
        """The automatic hours already follow the forecast heat and UV."""
        return self._coordinator.hours.planned() is not None

    def _storm_now(self, now: datetime) -> bool:
        record = self.active(KIND_STORM)
        if record is None:
            return False
        lightning = self._coordinator.environment.condition in STORM_CONDITIONS
        only_warned = set(record["sources"]) == {SOURCE_ALERT}
        if only_warned and record["level"] != LEVEL_HIGH:
            return lightning  # a yellow warning alone does not stop the pump
        return True

    def _apply_storm(self, now: datetime) -> None:
        coordinator = self._coordinator
        link = coordinator.link
        wanted = bool(self._options[CONF_WEATHER_STORM_STOP]) and self._storm_now(now)
        if wanted and link.safety is None:
            coordinator.dosing.stop_all(SAFETY_STORM)
            self._storm_resume = coordinator.pump_running is True
            link.set_safety(SAFETY_STORM)
            self._notify("storm", "storm_stop")
        elif not wanted and link.safety == SAFETY_STORM:
            # With SolarSplit, releasing the stop is enough: it follows its
            # plan again. Alone, PoolWise stopped the pump itself, so it is
            # PoolWise that starts it again if it was running.
            alone = link.safety_status != STATUS_ACCEPTED
            link.clear_safety()
            if alone and self._storm_resume:
                self._start_pump()
            self._storm_resume = False
            self._notify("storm", "storm_over")
        self.storm_stop = link.safety == SAFETY_STORM

    def _start_pump(self) -> None:
        entity_id = self._options.get(CONF_PUMP_SWITCH)
        state = self._hass.states.get(entity_id) if entity_id else None
        if state is None or state.state != STATE_OFF:
            return
        self._hass.async_create_task(
            self._hass.services.async_call(
                HOMEASSISTANT_DOMAIN, SERVICE_TURN_ON, {ATTR_ENTITY_ID: entity_id}
            )
        )

    def _apply_chlorine(self, now: datetime) -> None:
        """Ahead of rain or heat, the chlorine goes up within its range."""
        coordinator = self._coordinator
        settings = coordinator.dosing.controller.settings
        if self._chlorine_base is None:
            self._chlorine_base = settings[PRODUCT_CHLORINE]
        base = self._chlorine_base
        share = 0.0
        trusted = (
            coordinator.probes.unreliable(PROBE_ORP) is None
            and coordinator.dosing_confidence().get(PRODUCT_CHLORINE) != CONFIDENCE_LOW
        )
        if trusted:
            for episode in self.episodes:
                phase = self.phase(episode, now)
                ahead = phase == PHASE_BEFORE or (
                    phase == PHASE_DURING and episode.kind == KIND_HEAT
                )
                if episode.kind in CHLORINE_KINDS and ahead:
                    share = max(
                        share,
                        chlorine_share(
                            episode.level,
                            self.learned.factor(episode.kind, episode.level),
                        ),
                    )
        room = max(base.band_high - base.setpoint, 0.0)
        raised = base.setpoint + share * room if share > 0 and room > 0 else None
        self.chlorine_setpoint = None if raised is None else round(raised, 1)
        settings[PRODUCT_CHLORINE] = (
            base if raised is None else replace(base, setpoint=round(raised, 1))
        )

    # --- words -------------------------------------------------------------
    def kind_name(self, kind: str) -> str:
        """An episode in words."""
        return text(self._hass, f"episode_{kind}")

    def when(self, start: datetime, end: datetime, now: datetime) -> str:
        """When an episode is, in words: now, today, tomorrow, in some days."""
        hass = self._hass
        if start <= now < end:
            return text(hass, "when_now")
        days = (dt_util.as_local(start).date() - dt_util.as_local(now).date()).days
        if days <= 0:
            return text(hass, "when_today")
        if days == 1:
            return text(hass, "when_tomorrow")
        return text(hass, "when_days", days=days)

    def figures(self, data: dict[str, Any]) -> str:
        """The figures behind an episode, in words."""
        hass = self._hass
        parts: list[str] = []
        for key, decimals in (
            ("mm_day", 0),
            ("mm_hour", 0),
            ("dust", 0),
            ("gust", 0),
            ("temperature", 0),
            ("temperature_min", 0),
            ("uv", 0),
            ("probability", 0),
        ):
            if data.get(key) is not None:
                parts.append(
                    text(
                        hass,
                        f"figure_{key}",
                        value=number(hass, float(data[key]), decimals),
                    )
                )
        if data.get("alert"):
            parts.append(text(hass, f"figure_alert_{int(data['alert'])}"))
        return ", ".join(parts)

    def reason(
        self,
        kind: str,
        start: datetime,
        end: datetime,
        data: dict[str, Any],
        now: datetime,
    ) -> str:
        """Why an episode is expected, to read."""
        hass = self._hass
        figures = self.figures(data)
        return text(
            hass,
            "episode_reason" if figures else "episode_reason_plain",
            episode=self.kind_name(kind).capitalize(),
            when=self.when(start, end, now),
            figures=figures,
        )

    def _plan_hours(self, kind: str, level: str) -> float:
        """The filtration hours an episode of this kind and level adds."""
        factor = self.learned.factor(kind, level)
        return extra_hours(
            float(self._options[CONF_WEATHER_EXTRA_HOURS]), level, factor
        )

    def plan(self, kind: str, level: str, phase: str) -> list[str]:
        """What PoolWise does about an episode in a phase, in sentences."""
        hass = self._hass
        hours = number(hass, self._plan_hours(kind, level))
        return [
            text(hass, key, hours=hours) for key in self.plan_keys(kind, level, phase)
        ]

    def plan_keys(self, kind: str, level: str, phase: str) -> list[str]:
        """What PoolWise does about an episode in a phase, as keys."""
        options = self._options
        keys: list[str] = []
        if phase == PHASE_BEFORE:
            if kind in CHLORINE_KINDS:
                keys.append("plan_chlorine_up")
            if kind == KIND_HEAT and not self._heat_counted():
                keys.append("plan_hours_ahead")
            if kind in WET_KINDS:
                keys.append("plan_no_dosing_rain")
            if kind in RECOVERY_KINDS:
                keys.append("plan_hours_after")
            if kind == KIND_MUD_RAIN:
                keys.append("plan_mud_vacuum")
            if kind == KIND_STORM and options[CONF_WEATHER_STORM_STOP]:
                keys.append("plan_storm_stop")
            if kind == KIND_FROST and options.get(CONF_FROST_PROTECTION):
                keys.append("plan_frost")
        elif phase == PHASE_DURING:
            if kind in WET_KINDS:
                keys.append("plan_no_dosing_rain")
            if kind == KIND_STORM and options[CONF_WEATHER_STORM_STOP]:
                keys.append("plan_storm_stop")
            if kind == KIND_HEAT:
                keys.append("plan_chlorine_up")
                if not self._heat_counted():
                    keys.append("plan_hours_ahead")
            if kind == KIND_FROST and options.get(CONF_FROST_PROTECTION):
                keys.append("plan_frost")
        elif phase == PHASE_AFTER:
            if kind in RECOVERY_KINDS:
                keys.append("plan_hours_after")
            if kind in WET_KINDS:
                keys.append("plan_reading_after")
            if kind == KIND_MUD_RAIN:
                keys.extend(("plan_mud_vacuum", "plan_mud_ph"))
        return keys

    def _doing(self, kind: str, level: str, phase: str) -> dict[str, Any]:
        """The plan of an episode in a shape for cards and automations."""
        keys = self.plan_keys(kind, level, phase)
        more = any(key in ("plan_hours_ahead", "plan_hours_after") for key in keys)
        return {
            "plan": self.plan(kind, level, phase),
            "actions": [key.removeprefix("plan_") for key in keys],
            "extra_hours": round(self._plan_hours(kind, level), 1) if more else 0.0,
        }

    def _listed(self, now: datetime) -> list[dict[str, Any]]:
        """Every episode known, with its phase, its reason and its plan."""
        listed: list[dict[str, Any]] = []
        for record in self.tracked.values():
            start = datetime.fromisoformat(record["start"])
            end = datetime.fromisoformat(record.get("ended") or record["end"])
            phase = PHASE_DURING if record["status"] == STATUS_ACTIVE else PHASE_AFTER
            listed.append(
                {
                    "kind": record["kind"],
                    "level": record["level"],
                    "start": record["start"],
                    "end": end.isoformat(),
                    "sources": list(record["sources"]),
                    "status": record["status"],
                    "phase": phase,
                    "rain_mm": record.get("rain_mm"),
                    "reason": self.reason(
                        record["kind"], start, end, record["data"], now
                    )
                    if phase == PHASE_DURING
                    else text(
                        self._hass,
                        "episode_after",
                        episode=self.kind_name(record["kind"]),
                    ),
                    **self._doing(record["kind"], record["level"], phase),
                }
            )
        for episode in self.episodes:
            if episode.kind != KIND_FROST and self._followed(
                episode.kind, episode.start, episode.end
            ):
                continue
            phase = self.phase(episode, now)
            listed.append(
                {
                    **episode.as_dict(),
                    "status": PHASE_FORECAST,
                    "phase": phase,
                    "reason": self.reason(
                        episode.kind, episode.start, episode.end, episode.data, now
                    ),
                    # Still far away: what will be done when it comes closer.
                    **self._doing(
                        episode.kind,
                        episode.level,
                        PHASE_BEFORE if phase == PHASE_FORECAST else phase,
                    ),
                }
            )
        return listed

    def level(self, now: datetime) -> str:
        """The weather risk now: the worst episode under way or about to start."""
        under_way = [r["level"] for r in self._records(STATUS_ACTIVE)]
        return highest([risk(self.episodes, now, RISK_WITHIN), *under_way])

    def summary(self, now: datetime) -> str | None:
        """One line for the card: the change of plan and why."""
        changing = [
            item
            for item in self._listed(now)
            if item["plan"] and item["phase"] != PHASE_FORECAST
        ]
        if not changing:
            return None
        order = {PHASE_DURING: 0, PHASE_BEFORE: 1, PHASE_AFTER: 2}
        first = min(
            changing,
            key=lambda item: (
                order[item["phase"]],
                -level_index(item["level"]),
                item["start"],
            ),
        )
        hass = self._hass
        name = self.kind_name(first["kind"])
        if first["phase"] == PHASE_AFTER:
            return text(hass, "plan_adjusted_after", episode=name)
        return text(
            hass,
            "plan_adjusted",
            episode=name,
            when=self.when(
                datetime.fromisoformat(first["start"]),
                datetime.fromisoformat(first["end"]),
                now,
            ),
        )

    def describe(self, now: datetime) -> list[str]:
        """Sentences for the explanation."""
        sentences: list[str] = []
        summary = self.summary(now)
        if summary is not None:
            sentences.append(summary + ".")
        if self.storm_stop:
            sentences.append(text(self._hass, "explain_storm_stop"))
        if self.readings_transient:
            sentences.append(text(self._hass, "explain_rain_pause"))
        return sentences

    def active_alerts(self, now: datetime) -> list[dict[str, Any]]:
        """The official warnings in force now, the worst first."""
        active = [alert for alert in self.alerts if alert.start <= now < alert.end]
        active.sort(key=lambda a: (-ALERT_LEVELS.index(a.level), a.end))
        return [
            {
                "kind": alert.kind,
                "level": alert.level,
                "start": alert.start.isoformat(),
                "end": alert.end.isoformat(),
                "area": alert.area or None,
                "headline": alert.headline or None,
            }
            for alert in active
        ]

    def alert_on(self, now: datetime | None = None) -> bool | None:
        """Whether an official warning is in force; None with no source of them."""
        sources = self.sources
        if not (
            sources.configured(SOURCE_ALERT_ENTITIES)
            or sources.configured(SOURCE_AEMET)
        ):
            return None
        return bool(self.active_alerts(now or dt_util.utcnow()))

    def alert_attributes(self) -> dict[str, Any]:
        """The warnings in force, for the binary sensor."""
        alerts = self.active_alerts(dt_util.utcnow())
        return {
            "max_level": alerts[0]["level"] if alerts else None,
            "alerts": alerts,
        }

    def next_episode(self, now: datetime) -> dict[str, Any] | None:
        """The episode under way, or the first to come within 48 hours."""
        near: list[dict[str, Any]] = []
        for item in self._listed(now):
            if item["phase"] == PHASE_AFTER:
                continue
            start = datetime.fromisoformat(item["start"])
            if item["phase"] == PHASE_DURING or start - now <= RISK_WITHIN:
                near.append(item)
        if not near:
            return None
        first = min(
            near,
            key=lambda item: (
                item["phase"] != PHASE_DURING,
                item["start"],
                -level_index(item["level"]),
            ),
        )
        return {
            "kind": first["kind"],
            "level": first["level"],
            "start": first["start"],
            "end": first["end"],
            "phase": first["phase"],
            "reason": first["reason"],
            # The plan is changed from the lead time on, not before.
            "adjusts": bool(first["plan"]) and first["phase"] != PHASE_FORECAST,
            "extra_hours": first["extra_hours"],
        }

    def attributes(self) -> dict[str, Any]:
        """Everything about the weather risk, for its sensor."""
        now = dt_util.utcnow()
        coordinator = self._coordinator
        day = filtration_day(dt_util.as_local(now), coordinator.day_start)
        failing = self.sources.failing()
        expires = self.sources.key_expires
        return {
            "summary": self.summary(now),
            "next_episode": self.next_episode(now),
            "leaf_wind": coordinator.suction.leaf_wind_forecast(now),
            "active_alerts": self.active_alerts(now),
            "sources_ok": not failing,
            "sources_failing": failing,
            "aemet_key_expires": _iso(expires),
            "aemet_key_notice": self.sources.key_notice(now) is not None,
            "episodes": self._listed(now),
            "alerts": [alert.as_dict() for alert in self.alerts],
            "adjustments": {
                "chlorine_setpoint": self.chlorine_setpoint,
                "extra_hours": self.extra_hours(now, day),
                "dosing_paused": self.dosing_pause() is not None,
                "readings_transient": self.readings_transient,
                "storm_stop": self.storm_stop,
                "frost_ahead": self.frost_expected(now),
                "ph_watch_until": _iso(self.ph_watch_until),
                "ph_rise": self.ph_rise(now),
            },
            "sources": self.sources.diagnostics(),
        }

    def diagnostics(self) -> dict[str, Any]:
        """The episodes, their history and what was learned from them."""
        attributes = self.attributes()
        # The zone of a warning, in words, says where the pool is.
        for key in ("alerts", "active_alerts"):
            attributes[key] = [
                {k: v for k, v in alert.items() if k not in ("area", "headline")}
                for alert in attributes[key]
            ]
        return {
            **attributes,
            "tracked": {key: dict(record) for key, record in self.tracked.items()},
            "history": [dict(item) for item in self.history],
            "learned": self.learned.summary(),
            "thresholds": {
                "rain_hour": self.settings.rain_hour,
                "rain_day": self.settings.rain_day,
                "dust": self.settings.dust,
                "mud_hours": self.settings.mud_hours,
                "gust": self.settings.gust,
                "heat": self.settings.heat,
                "uv": self.settings.uv,
                "frost": self.settings.frost,
            },
        }

    # --- notices -----------------------------------------------------------
    def _notify(self, key: str, message: str, **placeholders: Any) -> None:
        hass = self._hass
        hass.async_create_task(
            self._coordinator.notifier.async_send(
                key,
                text(hass, f"{message}_title", **placeholders),
                text(hass, message, **placeholders),
            )
        )

    def _notify_coming(self, now: datetime) -> None:
        """Tell once what is coming, why, and what PoolWise will do."""
        hass = self._hass
        for episode in self.episodes:
            if self.phase(episode, now) == PHASE_FORECAST or episode.level == LEVEL_LOW:
                continue
            told = _when(self._notified.get(episode.kind))
            if told is not None and abs(episode.start - told) < RENOTIFY_AFTER:
                continue
            self._notified[episode.kind] = episode.start.isoformat()
            phase = self.phase(episode, now)
            lines = [
                self.reason(episode.kind, episode.start, episode.end, episode.data, now)
                + ".",
                *self.plan(episode.kind, episode.level, phase),
            ]
            for task in self._tasks_before(now, [episode]):
                lines.append(task["title"] + ".")
            hass.async_create_task(
                self._coordinator.notifier.async_send(
                    f"episode_{episode.kind}",
                    text(
                        hass,
                        "episode_title",
                        episode=self.kind_name(episode.kind),
                        when=self.when(episode.start, episode.end, now),
                    ),
                    "\n".join(lines),
                )
            )

    # --- tasks for the user ------------------------------------------------
    def _filter_nearly_due(self) -> bool:
        care = self._coordinator.care
        if care.filter_state() in ("clogged", "dirty"):
            return True
        limit = care.filter_attributes()["hours_limit"]
        return limit > 0 and care.filter_hours >= FILTER_NEARLY_DUE * limit

    def _tasks_before(
        self, now: datetime, episodes: list[Episode]
    ) -> list[dict[str, Any]]:
        hass = self._hass
        tasks: list[dict[str, Any]] = []
        prepare = [
            e for e in episodes if e.kind in PREPARE_KINDS and e.level != LEVEL_LOW
        ]
        # A clogged filter already has its own task.
        if (
            prepare
            and TASK_PREPARE_FILTER not in self._done
            and self._filter_nearly_due()
            and self._coordinator.care.filter_state() != "clogged"
        ):
            first = prepare[0]
            tasks.append(
                {
                    "key": TASK_PREPARE_FILTER,
                    "title": text(
                        hass,
                        "task_prepare_filter",
                        episode=self.kind_name(first.kind),
                    ),
                    "description": text(hass, "task_prepare_filter_how"),
                    "reason": first.kind,
                    "until": first.end + AFTER,
                }
            )
        cover = [e for e in episodes if e.kind in COVER_KINDS and e.level != LEVEL_LOW]
        if (
            cover
            and self._options.get(CONF_POOL_COVER)
            and TASK_COVER_POOL not in self._done
        ):
            first = cover[0]
            tasks.append(
                {
                    "key": TASK_COVER_POOL,
                    "title": text(
                        hass, "task_cover_pool", episode=self.kind_name(first.kind)
                    ),
                    "description": text(hass, "task_cover_pool_how"),
                    "reason": first.kind,
                    "until": first.end,
                }
            )
        return tasks

    def tasks(self, now: datetime) -> list[dict[str, Any]]:
        """What the episodes ask the user to do now."""
        hass = self._hass
        coordinator = self._coordinator
        tasks = self._tasks_before(now, self._coming(now, (*COVER_KINDS,)))
        happened = self._records(STATUS_OCCURRED)
        baskets = [
            record
            for record in happened
            if record["kind"] in RECOVERY_KINDS
            and TASK_EMPTY_BASKETS not in record["done"]
        ]
        if baskets:
            record = max(baskets, key=lambda r: level_index(r["level"]))
            power = coordinator.care.monitor.deviation
            description = text(hass, "task_empty_baskets_how")
            if (
                power is not None
                and power <= -coordinator.care.monitor.settings.clog_drop / 2.0
            ):
                description += " " + text(hass, "task_empty_baskets_power")
            tasks.append(
                {
                    "key": TASK_EMPTY_BASKETS,
                    "title": text(hass, "task_empty_baskets"),
                    "description": text(
                        hass,
                        "task_after_episode",
                        episode=self.kind_name(record["kind"]),
                    )
                    + " "
                    + description,
                    "reason": record["kind"],
                }
            )
        if self._records(STATUS_UNCONFIRMED, (KIND_MUD_RAIN,)):
            tasks.append(
                {
                    "key": TASK_CONFIRM_MUD,
                    "title": text(hass, "task_confirm_mud"),
                    "description": text(hass, "task_confirm_mud_how"),
                    "reason": KIND_MUD_RAIN,
                }
            )
        tested = coordinator.care.last_water_test()
        checks = [
            record
            for record in happened
            if TASK_EPISODE_CHECK not in record["done"]
            and (
                (record["kind"] == KIND_HEAVY_RAIN and record["level"] == LEVEL_HIGH)
                or (record["kind"] == KIND_MUD_RAIN and record["level"] != LEVEL_LOW)
            )
            and (tested is None or tested < datetime.fromisoformat(record["ended"]))
        ]
        if checks:
            record = checks[0]
            tasks.append(
                {
                    "key": TASK_EPISODE_CHECK,
                    "title": text(hass, "task_episode_check"),
                    "description": text(
                        hass,
                        f"task_episode_check_{record['kind']}",
                    )
                    + " "
                    + text(hass, "task_episode_check_how"),
                    "reason": record["kind"],
                }
            )
        notice = self.sources.key_task(now)
        if notice is not None:
            left = self.sources.key_days_left(now)
            why = {
                KEY_EXPIRING: text(
                    hass,
                    "task_renew_aemet_key_expiring",
                    days=max(math.ceil(left or 0), 1),
                ),
                KEY_EXPIRED: text(hass, "task_renew_aemet_key_expired"),
                KEY_REJECTED: text(hass, "task_renew_aemet_key_rejected"),
            }[notice]
            tasks.append(
                {
                    "key": TASK_RENEW_AEMET_KEY,
                    "title": text(hass, "task_renew_aemet_key"),
                    "description": why + "\n" + text(hass, "task_renew_aemet_key_how"),
                    "reason": "aemet_key",
                }
            )
        rise = self.ph_rise(now)
        since = self._ph_watch_since
        if (
            not checks
            and rise is not None
            and rise >= PH_WATCH_RISE
            and since is not None
            and (tested is None or tested < since)
        ):
            tasks.append(
                {
                    "key": TASK_EPISODE_CHECK,
                    "title": text(hass, "task_episode_check"),
                    "description": text(
                        hass, "task_ph_watch", rise=number(hass, rise, 2)
                    )
                    + " "
                    + text(hass, "task_episode_check_how"),
                    "reason": KIND_MUD_RAIN,
                }
            )
        return tasks

    def task_done(self, key: str, now: datetime) -> None:
        """The user did one of the tasks of the episodes."""
        if key == TASK_RENEW_AEMET_KEY:
            self.sources.key_task_closed()
            return
        if key in (TASK_PREPARE_FILTER, TASK_COVER_POOL):
            ends = [
                episode.end
                for episode in self.episodes
                if episode.kind in COVER_KINDS and episode.end > now
            ]
            until = max(ends, default=now) + AFTER
            self._done[key] = until.isoformat()
            return
        for record in self._records(STATUS_OCCURRED):
            if key not in record["done"]:
                record["done"].append(key)
        if key == TASK_EPISODE_CHECK and self.ph_watch_until is not None:
            # Looked at: the watch goes on from the pH of now.
            ph = self._coordinator.care.reading(PRODUCT_ACID, now)
            if ph is not None:
                self._ph_watch_base = max(ph, self._ph_watch_base or ph)
            self._ph_watch_since = now

    # --- answers of the user -----------------------------------------------
    async def async_report_mud(self, happened: bool = True) -> None:
        """The user says whether it rained mud (one touch).

        With an episode waiting for an answer, that one is confirmed or
        dropped. With none, saying it happened starts one now: the forecast
        missed it and the floor of the pool still has to be cleaned.
        """
        now = dt_util.utcnow()
        waiting = self._records(STATUS_UNCONFIRMED, (KIND_MUD_RAIN,))
        if not waiting and happened:
            followed = self._records(STATUS_OCCURRED, (KIND_MUD_RAIN,))
            if not followed:
                dust = self.sources.dust_at(now)
                record = self._begin(
                    Episode(
                        KIND_MUD_RAIN,
                        LEVEL_MEDIUM,
                        now,
                        now,
                        (SOURCE_USER,),
                        {"dust": dust.dust}
                        if dust is not None and dust.dust is not None
                        else {},
                    ),
                    now,
                )
                record["ended"] = now.isoformat()
                waiting = [record]
        for record in waiting:
            record["confirmed_by"] = SOURCE_USER
            if happened:
                self._occurred(record, now)
            else:
                self._close(record, now, STATUS_MISSED)
        await self._coordinator.async_save_now()
        self._coordinator.async_evaluate()

    # --- calendar ----------------------------------------------------------
    def calendar(self, now: datetime) -> list[tuple[date, str, str, str]]:
        """The episodes as events: day, id, summary and description."""
        hass = self._hass
        events: list[tuple[date, str, str, str]] = []
        today = dt_util.as_local(now).date()
        for item in self._listed(now):
            if item["phase"] == PHASE_AFTER:
                continue
            first = max(
                dt_util.as_local(datetime.fromisoformat(item["start"])).date(), today
            )
            last = dt_util.as_local(
                datetime.fromisoformat(item["end"]) - timedelta(seconds=1)
            ).date()
            day = first
            while day <= max(last, first) and (day - first).days < 5:
                events.append(
                    (
                        day,
                        f"episode_{item['kind']}_{day.isoformat()}",
                        text(
                            hass,
                            "event_episode",
                            episode=self.kind_name(item["kind"]).capitalize(),
                            level=text(hass, f"risk_{item['level']}"),
                        ),
                        "\n".join([item["reason"] + ".", *item["plan"]]),
                    )
                )
                day += timedelta(days=1)
        return events


__all__ = [
    "LEVEL_NONE",
    "PHASE_AFTER",
    "PHASE_BEFORE",
    "PHASE_DURING",
    "SAFETY_STORM",
    "TASK_CONFIRM_MUD",
    "TASK_COVER_POOL",
    "TASK_EMPTY_BASKETS",
    "TASK_EPISODE_CHECK",
    "TASK_PREPARE_FILTER",
    "EpisodeManager",
]
