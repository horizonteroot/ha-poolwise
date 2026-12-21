"""Where the weather episodes come from: the forecast, the warnings, the dust.

Every source is optional and any of them may fail without the others
noticing:

- the forecast of the weather entity already set in the Environment options
  (``weather.get_forecasts``, hourly and daily): rain, wind, temperatures,
  UV index and the condition of each hour;
- official warnings: any number of warning entities of Home Assistant (the
  MeteoAlarm integration, for one) and, with a key of the user, the warnings
  of AEMET OpenData for one zone;
- dust in the air: the forecast of Open-Meteo Air Quality (CAMS), which
  needs no key, for the location of Home Assistant rounded to about a
  kilometre. Asked for every three hours at most and kept between restarts.

A source that fails is told once in the log (and once more when it comes
back), and its state is kept for the diagnostics.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
import logging
from typing import TYPE_CHECKING, Any

from aiohttp import ClientError, ClientTimeout
from homeassistant.const import (
    UnitOfPrecipitationDepth,
    UnitOfSpeed,
    UnitOfTemperature,
)
from homeassistant.core import HomeAssistant, State, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.event import async_call_later
from homeassistant.util import dt as dt_util
from homeassistant.util.unit_conversion import (
    DistanceConverter,
    SpeedConverter,
    TemperatureConverter,
)
import voluptuous as vol

from .const import (
    CONF_AEMET_API_KEY,
    CONF_AEMET_ZONE,
    CONF_WEATHER_ALERT_ENTITIES,
    CONF_WEATHER_DUST,
    CONF_WEATHER_ENTITY,
)
from .inputs import get_state
from .model.episodes import Alert, Dust, Hour
from .model.warnings import from_cap_archive, from_entity, parse_time

if TYPE_CHECKING:
    from .coordinator import PoolWiseCoordinator

_LOGGER = logging.getLogger(__name__)

SOURCE_FORECAST = "forecast"
SOURCE_ALERT_ENTITIES = "alert_entities"
SOURCE_AEMET = "aemet"
SOURCE_DUST = "dust"
SOURCES = [SOURCE_FORECAST, SOURCE_ALERT_ENTITIES, SOURCE_AEMET, SOURCE_DUST]

INTERVALS = {
    SOURCE_FORECAST: timedelta(minutes=60),
    SOURCE_AEMET: timedelta(minutes=30),
    SOURCE_DUST: timedelta(hours=3),
}
# A source that fails is asked again soon, then at its usual pace.
RETRIES = (timedelta(seconds=30), timedelta(minutes=2), timedelta(minutes=10))
# How long the weather entity is waited for after a start before asking anyway.
ENTITY_WAIT = timedelta(minutes=10)
MAX_AGE = {
    SOURCE_FORECAST: timedelta(hours=6),
    SOURCE_AEMET: timedelta(hours=6),
    SOURCE_DUST: timedelta(hours=12),
}
TIMEOUT = ClientTimeout(total=25)
DUST_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"
DUST_DAYS = 5
AEMET_URL = "https://opendata.aemet.es/opendata/api/avisos_cap/ultimoelaborado/area"
AEMET_ALL = "esp"
LOCATION_DECIMALS = 2  # about a kilometre: the dust forecast is far coarser
ERROR_LENGTH = 200


def _float(value: Any) -> float | None:
    return float(value) if isinstance(value, (int, float)) else None


def forecast_hours(
    items: list[dict[str, Any]], weather: State | None, hourly: bool
) -> list[Hour]:
    """The items of ``weather.get_forecasts`` in the units PoolWise works in."""
    attributes = weather.attributes if weather is not None else {}
    temperature_unit = attributes.get("temperature_unit") or UnitOfTemperature.CELSIUS
    rain_unit = (
        attributes.get("precipitation_unit") or UnitOfPrecipitationDepth.MILLIMETERS
    )
    wind_unit = attributes.get("wind_speed_unit") or UnitOfSpeed.KILOMETERS_PER_HOUR

    def _convert(value: float | None, converter: Any, unit: str, to: str) -> Any:
        if value is None or unit == to:
            return value
        try:
            return converter.convert(value, unit, to)
        except HomeAssistantError:
            return value

    def _temperature(value: Any) -> float | None:
        return _convert(
            _float(value),
            TemperatureConverter,
            temperature_unit,
            UnitOfTemperature.CELSIUS,
        )

    def _speed(value: Any) -> float | None:
        return _convert(
            _float(value), SpeedConverter, wind_unit, UnitOfSpeed.KILOMETERS_PER_HOUR
        )

    hours: list[Hour] = []
    for item in items:
        when = dt_util.parse_datetime(str(item.get("datetime", "")))
        if when is None:
            continue
        condition = item.get("condition")
        hours.append(
            Hour(
                at=dt_util.as_utc(when),
                span=timedelta(hours=1) if hourly else timedelta(days=1),
                rain=_convert(
                    _float(item.get("precipitation")),
                    DistanceConverter,
                    rain_unit,
                    UnitOfPrecipitationDepth.MILLIMETERS,
                ),
                probability=_float(item.get("precipitation_probability")),
                wind=_speed(item.get("wind_speed")),
                gust=_speed(item.get("wind_gust_speed")),
                temperature=_temperature(item.get("temperature")),
                low=_temperature(item.get("templow")),
                uv=_float(item.get("uv_index")),
                condition=condition if isinstance(condition, str) else None,
            )
        )
    return sorted(hours, key=lambda hour: hour.at)


def dust_hours(payload: dict[str, Any]) -> list[Dust]:
    """The hours of an answer of Open-Meteo Air Quality."""
    hourly = payload.get("hourly") or {}
    times = hourly.get("time") or []
    dust = hourly.get("dust") or []
    depth = hourly.get("aerosol_optical_depth") or []
    found: list[Dust] = []
    for index, moment in enumerate(times):
        if not isinstance(moment, (int, float)):
            continue
        found.append(
            Dust(
                at=datetime.fromtimestamp(moment, UTC),
                dust=_float(dust[index]) if index < len(dust) else None,
                aod=_float(depth[index]) if index < len(depth) else None,
            )
        )
    return found


class WeatherSources:
    """The sources of the weather episodes of one config entry."""

    def __init__(self, hass: HomeAssistant, coordinator: PoolWiseCoordinator) -> None:
        """Initialise."""
        self._hass = hass
        self._coordinator = coordinator
        self._options = coordinator.options
        self.hourly: list[Hour] = []
        self.daily: list[Hour] = []
        self.dust: list[Dust] = []
        self.aemet: list[Alert] = []
        self.fetched: dict[str, datetime] = {}  # the last good answer of each
        self.status: dict[str, dict[str, Any]] = {}
        self._asked: dict[str, datetime] = {}
        self._failed: set[str] = set()
        self._failures: dict[str, int] = {}  # in a row, of each source
        self._waiting_since: datetime | None = None  # for the weather entity
        self._refreshing = False
        self.changed = True  # something new to detect episodes from

    # --- configuration -----------------------------------------------------
    def configured(self, source: str) -> bool:
        """Whether a source is set."""
        options = self._options
        if source == SOURCE_FORECAST:
            return bool(options.get(CONF_WEATHER_ENTITY))
        if source == SOURCE_ALERT_ENTITIES:
            return bool(options.get(CONF_WEATHER_ALERT_ENTITIES))
        if source == SOURCE_AEMET:
            return bool(options.get(CONF_AEMET_API_KEY))
        # Dust alone is not an episode: it needs the rain of a forecast.
        return bool(options.get(CONF_WEATHER_DUST)) and self.configured(SOURCE_FORECAST)

    @property
    def any_configured(self) -> bool:
        """Whether anything tells of the weather to come."""
        return any(
            self.configured(source)
            for source in (SOURCE_FORECAST, SOURCE_ALERT_ENTITIES, SOURCE_AEMET)
        )

    # --- persistence -------------------------------------------------------
    def as_dict(self) -> dict[str, Any]:
        """Serialise what is worth keeping across a restart."""
        return {
            "dust": [
                [entry.at.isoformat(), entry.dust, entry.aod] for entry in self.dust
            ],
            "aemet": [alert.as_dict() for alert in self.aemet],
            "fetched": {
                source: at.isoformat()
                for source, at in self.fetched.items()
                if source != SOURCE_FORECAST
            },
        }

    def load(self, data: dict[str, Any] | None) -> None:
        """Restore."""
        if not data:
            return
        self.dust = [
            Dust(datetime.fromisoformat(at), dust, aod)
            for at, dust, aod in data.get("dust") or []
        ]
        self.aemet = []
        for item in data.get("aemet") or []:
            start, end = parse_time(item.get("start")), parse_time(item.get("end"))
            if start is not None and end is not None:
                self.aemet.append(
                    Alert(
                        item["kind"],
                        item["level"],
                        start,
                        end,
                        item.get("source") or SOURCE_AEMET,
                        item.get("headline") or "",
                    )
                )
        self.fetched = {
            source: datetime.fromisoformat(at)
            for source, at in (data.get("fetched") or {}).items()
        }
        self._asked = dict(self.fetched)
        self.changed = True

    # --- what is known now -------------------------------------------------
    def _fresh(self, source: str, now: datetime) -> bool:
        at = self.fetched.get(source)
        return at is not None and now - at <= MAX_AGE[source]

    def forecast(self, now: datetime) -> tuple[list[Hour], list[Hour]]:
        """The hourly and the daily forecast while they are recent."""
        if not self._fresh(SOURCE_FORECAST, now):
            return [], []
        return self.hourly, self.daily

    def dust_forecast(self, now: datetime) -> list[Dust]:
        """The dust forecast while it is recent."""
        if not self.configured(SOURCE_DUST) or not self._fresh(SOURCE_DUST, now):
            return []
        return self.dust

    def dust_at(self, now: datetime) -> Dust | None:
        """The dust expected for the hour of now."""
        near = [
            entry
            for entry in self.dust_forecast(now)
            if abs(entry.at - now) <= timedelta(hours=1)
        ]
        return min(near, key=lambda entry: abs(entry.at - now), default=None)

    def alerts(self, now: datetime) -> list[Alert]:
        """Every official warning in force or announced."""
        found: list[Alert] = []
        entities = self._options.get(CONF_WEATHER_ALERT_ENTITIES) or []
        if isinstance(entities, str):
            entities = [entities]
        missing = 0
        for entity_id in entities:
            state = self._hass.states.get(entity_id)
            if state is None or state.state in ("unavailable", "unknown"):
                missing += 1
                continue
            found.extend(
                from_entity(state.state, dict(state.attributes), entity_id, now)
            )
        if entities:
            self._result(
                SOURCE_ALERT_ENTITIES,
                missing < len(entities),
                now,
                error="unavailable" if missing else None,
                items=len(found),
            )
        if self.configured(SOURCE_AEMET) and self._fresh(SOURCE_AEMET, now):
            found.extend(self.aemet)
        return [alert for alert in found if alert.end > now]

    # --- state of the sources ----------------------------------------------
    def _result(
        self,
        source: str,
        ok: bool,
        now: datetime,
        error: str | None = None,
        items: int = 0,
        quiet: bool = False,
    ) -> None:
        """Keep how a source did; the log is told only when that changes.

        ``quiet``: a failure that is about to be tried again is not told.
        """
        previous = self.status.get(source) or {}
        self.status[source] = {
            "ok": ok,
            "at": now.isoformat(),
            "error": None if ok else (error or "failed")[:ERROR_LENGTH],
            "items": items,
            "last_ok": now.isoformat() if ok else previous.get("last_ok"),
        }
        if ok:
            if source in self._failed:
                self._failed.discard(source)
                _LOGGER.info("Weather source %s works again", source)
        elif quiet:
            _LOGGER.debug("Weather source %s failed (%s): retried soon", source, error)
        elif source not in self._failed:
            self._failed.add(source)
            _LOGGER.warning(
                "Weather source %s failed (%s): PoolWise goes on with the "
                "others and says nothing more until it works again",
                source,
                error,
            )

    def diagnostics(self) -> dict[str, Any]:
        """The state of every source."""
        return {
            source: {
                "configured": self.configured(source),
                **(self.status.get(source) or {"ok": None}),
            }
            for source in SOURCES
        }

    # --- refreshing --------------------------------------------------------
    def due(self, source: str, now: datetime) -> bool:
        """Whether a source should be asked again."""
        if not self.configured(source):
            return False
        if source == SOURCE_FORECAST and not self._entity_ready(now):
            return False
        asked = self._asked.get(source)
        if asked is None:
            return True
        failures = self._failures.get(source, 0)
        if 0 < failures <= len(RETRIES):
            return now - asked >= RETRIES[failures - 1]
        return now - asked >= INTERVALS[source]

    def _entity_ready(self, now: datetime) -> bool:
        """Whether the weather entity can be asked for its forecast.

        Right after a start it may not be loaded yet: the first question
        waits for Home Assistant to be running and for the entity to exist,
        for a while; after that it is asked anyway, and the failure is told.
        """
        state = self._hass.states.get(str(self._options[CONF_WEATHER_ENTITY]))
        ready = self._hass.is_running and state is not None
        if ready and state is not None and state.state != "unavailable":
            self._waiting_since = None
            return True
        if self._waiting_since is None:
            self._waiting_since = now
        return now - self._waiting_since >= ENTITY_WAIT

    def request(self, now: datetime) -> None:
        """Ask in the background for whatever is due."""
        if self._refreshing or not any(self.due(source, now) for source in INTERVALS):
            return
        self._refreshing = True
        self._coordinator.config_entry.async_create_background_task(
            self._hass, self.async_refresh(now), "poolwise weather sources"
        )

    async def async_refresh(
        self, now: datetime | None = None, force: bool = False
    ) -> None:
        """Ask every source that is due; none of them can break the others."""
        now = now or dt_util.utcnow()
        self._refreshing = True
        try:
            for source, fetch in (
                (SOURCE_FORECAST, self._async_forecast),
                (SOURCE_AEMET, self._async_aemet),
                (SOURCE_DUST, self._async_dust),
            ):
                if not self.configured(source):
                    continue
                if not force and not self.due(source, now):
                    continue
                self._asked[source] = now
                try:
                    items = await fetch(now)
                except (
                    ClientError,
                    TimeoutError,
                    HomeAssistantError,
                    ValueError,
                    KeyError,
                    TypeError,
                ) as err:
                    failures = self._failures.get(source, 0) + 1
                    self._failures[source] = failures
                    self._result(
                        source,
                        False,
                        now,
                        f"{type(err).__name__}: {err}",
                        quiet=failures <= len(RETRIES),
                    )
                    if failures <= len(RETRIES):
                        self._retry_in(RETRIES[failures - 1])
                    continue
                self._failures.pop(source, None)
                self.fetched[source] = now
                self.changed = True
                self._result(source, True, now, items=items)
        finally:
            self._refreshing = False
        self._coordinator.async_schedule_save()
        self._coordinator.async_evaluate_soon()

    def _retry_in(self, delay: timedelta) -> None:
        """Look again once a retry is due, without waiting for the next minute."""

        @callback
        def _again(_: datetime) -> None:
            self._coordinator.async_evaluate()

        self._coordinator.config_entry.async_on_unload(
            async_call_later(self._hass, delay + timedelta(seconds=1), _again)
        )

    async def _async_forecast(self, now: datetime) -> int:
        entity_id = self._options[CONF_WEATHER_ENTITY]
        weather = get_state(self._hass, entity_id)
        found: dict[str, list[Hour]] = {}
        errors: list[str] = []
        for kind in ("hourly", "daily"):
            try:
                response = await self._hass.services.async_call(
                    "weather",
                    "get_forecasts",
                    {"entity_id": entity_id, "type": kind},
                    blocking=True,
                    return_response=True,
                )
            except (HomeAssistantError, vol.Invalid) as err:
                errors.append(f"{kind}: {err}")
                found[kind] = []
                continue
            items = ((response or {}).get(entity_id) or {}).get("forecast") or []
            found[kind] = forecast_hours(items, weather, kind == "hourly")
        if not found["hourly"] and not found["daily"]:
            raise HomeAssistantError("; ".join(errors) or "no forecast")
        self.hourly, self.daily = found["hourly"], found["daily"]
        return len(self.hourly) + len(self.daily)

    async def _async_dust(self, now: datetime) -> int:
        config = self._hass.config
        session = async_get_clientsession(self._hass)
        async with session.get(
            DUST_URL,
            params={
                "latitude": round(config.latitude, LOCATION_DECIMALS),
                "longitude": round(config.longitude, LOCATION_DECIMALS),
                "hourly": "dust,aerosol_optical_depth",
                "forecast_days": DUST_DAYS,
                "timeformat": "unixtime",
                "timezone": "UTC",
            },
            timeout=TIMEOUT,
        ) as response:
            response.raise_for_status()
            payload = await response.json(content_type=None)
        if not isinstance(payload, dict) or payload.get("error"):
            raise ValueError(str((payload or {}).get("reason") or "no data"))
        hours = dust_hours(payload)
        if not hours:
            raise ValueError("no hours in the answer")
        self.dust = hours
        return len(hours)

    async def _async_aemet(self, now: datetime) -> int:
        zone = str(self._options.get(CONF_AEMET_ZONE) or "").strip() or None
        area = zone[:2] if zone and zone[:2].isdigit() else AEMET_ALL
        session = async_get_clientsession(self._hass)
        headers = {"api_key": str(self._options[CONF_AEMET_API_KEY]).strip()}
        async with session.get(
            f"{AEMET_URL}/{area}", headers=headers, timeout=TIMEOUT
        ) as response:
            response.raise_for_status()
            answer = await response.json(content_type=None)
        if not isinstance(answer, dict) or not answer.get("datos"):
            state = (answer or {}).get("estado") if isinstance(answer, dict) else None
            words = (
                (answer or {}).get("descripcion") if isinstance(answer, dict) else ""
            )
            raise ValueError(f"{state}: {words}")
        async with session.get(str(answer["datos"]), timeout=TIMEOUT) as response:
            response.raise_for_status()
            data = await response.read()
        self.aemet = await self._hass.async_add_executor_job(
            from_cap_archive, data, zone
        )
        return len(self.aemet)


__all__ = [
    "SOURCES",
    "SOURCE_AEMET",
    "SOURCE_ALERT_ENTITIES",
    "SOURCE_DUST",
    "SOURCE_FORECAST",
    "WeatherSources",
    "dust_hours",
    "forecast_hours",
]
