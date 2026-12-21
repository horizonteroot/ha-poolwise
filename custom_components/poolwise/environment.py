"""The weather around the pool: own sensors first, a weather entity behind.

Each variable (air temperature, irradiance, UV index, cloud cover, rain) is
resolved on its own at every moment, in this order:

1. its own sensor, when it has a valid and recent value;
2. the attribute of the weather entity;
3. for the irradiance only, an estimate: clear sky from the elevation of the
   sun (Haurwitz), reduced by the cloud cover (Kasten and Czeplak).

The forecast is read from the weather entity in the background
(``weather.get_forecasts``: temperature, UV index and cloud cover). With it
and with what was measured so far, ``day_weather`` tells what the whole day
is expected to be like, which the automatic filtration hours use; without a
forecast the day is taken to be like the one before. Everything here is
optional: with nothing configured every value
is None and the rest of PoolWise works as it always did.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta
import logging
from typing import TYPE_CHECKING, Any

from homeassistant.const import (
    ATTR_UNIT_OF_MEASUREMENT,
    LIGHT_LUX,
    UnitOfIrradiance,
    UnitOfSpeed,
    UnitOfTemperature,
)
from homeassistant.core import HomeAssistant, State, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.util import dt as dt_util
from homeassistant.util.unit_conversion import SpeedConverter, TemperatureConverter
import voluptuous as vol

from .const import (
    CONF_AIR_TEMPERATURE_SENSOR,
    CONF_CLOUD_SENSOR,
    CONF_ENVIRONMENT_MAX_AGE,
    CONF_IRRADIANCE_SENSOR,
    CONF_RAIN_SENSOR,
    CONF_UV_SENSOR,
    CONF_WEATHER_ENTITY,
)
from .inputs import get_state, parse_float, read_bool
from .model.auto_hours import DayWeather
from .model.solar import (
    cloud_factor,
    estimated_irradiance,
    evaporation,
    lux_to_irradiance,
)

if TYPE_CHECKING:
    from .coordinator import PoolWiseCoordinator

_LOGGER = logging.getLogger(__name__)

SOURCE_SENSOR = "sensor"
SOURCE_WEATHER = "weather"
SOURCE_ESTIMATED = "estimated"
SOURCES = [SOURCE_SENSOR, SOURCE_WEATHER, SOURCE_ESTIMATED]

AIR = "air_temperature"
IRRADIANCE = "irradiance"
UV = "uv_index"
CLOUD = "cloud_coverage"
RAIN = "rain"
VARIABLES = (AIR, IRRADIANCE, UV, CLOUD, RAIN)

FORECAST_INTERVAL = timedelta(minutes=45)
FORECAST_MAX_AGE = timedelta(hours=6)
FORECAST_HOURS = 24
FORECAST_ITEMS_KEPT = 72
# The mean of a day only stands for it once most of the day has been seen.
MEAN_MIN_SUN_SECONDS = 2 * 3600.0
MEAN_MIN_AIR_SECONDS = 18 * 3600.0
SOURCE_NONE = "none"
MAX_GAP = 600.0  # s; a longer gap between ticks is Home Assistant stopped
SUN_ENTITY = "sun.sun"
RAINY_CONDITIONS = {
    "rainy",
    "pouring",
    "lightning-rainy",
    "snowy-rainy",
    "hail",
}
IRRADIANCE_UNITS = {UnitOfIrradiance.WATTS_PER_SQUARE_METER, "W/m2", "W/m^2"}
LUX_UNITS = {LIGHT_LUX, "lux"}


@dataclass(frozen=True)
class Resolved:
    """The value in use of one variable and where it comes from."""

    value: float | None = None
    source: str | None = None
    entity: str | None = None


def is_irradiance_unit(unit: str | None) -> bool:
    """Whether a unit is one of irradiance (and not of a UV index)."""
    return unit in IRRADIANCE_UNITS or unit in LUX_UNITS


def forecast_summary(
    items: list[dict[str, Any]],
    now: datetime,
    elevation_at: Any,
    hourly: bool,
) -> dict[str, Any] | None:
    """What the next 24 hours bring, from the items of a forecast.

    ``elevation_at`` gives the elevation of the sun at a time (None when it
    is not known: no irradiation is then estimated).
    """
    end = now + timedelta(hours=FORECAST_HOURS)
    temperatures: list[float] = []
    uvs: list[float] = []
    rains: list[float] = []
    clouds: list[tuple[datetime, float | None]] = []
    for item in items:
        when = dt_util.parse_datetime(str(item.get("datetime", "")))
        if when is None:
            continue
        when = dt_util.as_utc(when)
        span = timedelta(hours=1) if hourly else timedelta(days=1)
        if when + span <= now or when >= end:
            continue
        for key, values in (
            ("temperature", temperatures),
            ("uv_index", uvs),
            ("precipitation_probability", rains),
        ):
            value = item.get(key)
            if isinstance(value, (int, float)):
                values.append(float(value))
        cloud = item.get("cloud_coverage")
        clouds.append((when, float(cloud) if isinstance(cloud, (int, float)) else None))
    if not temperatures and not clouds:
        return None

    def _cloud(at: datetime) -> float | None:
        known = [entry for entry in clouds if entry[0] <= at]
        return (known[-1] if known else clouds[0])[1] if clouds else None

    irradiation: float | None = None
    if elevation_at is not None:
        total = 0.0
        for hour in range(FORECAST_HOURS):
            at = now + timedelta(hours=hour, minutes=30)
            estimate = estimated_irradiance(elevation_at(at), _cloud(at))
            total += (estimate or 0.0) / 1000.0
        irradiation = round(total, 2)
    return {
        "at": now.isoformat(),
        "type": "hourly" if hourly else "daily",
        "max_temperature": max(temperatures) if temperatures else None,
        "irradiation": irradiation,
        "uv_max": max(uvs) if uvs else None,
        "rain_probability": max(rains) if rains else None,
    }


def trim_forecast(items: list[dict[str, Any]], hourly: bool) -> list[dict[str, Any]]:
    """Keep of a forecast only what the automatic hours need."""
    kept: list[dict[str, Any]] = []
    for item in items:
        when = dt_util.parse_datetime(str(item.get("datetime", "")))
        if when is None:
            continue
        entry: dict[str, Any] = {"at": dt_util.as_utc(when).isoformat()}
        for key in ("temperature", "uv_index", "cloud_coverage"):
            value = item.get(key)
            if isinstance(value, (int, float)):
                entry[key] = float(value)
        kept.append(entry)
    return kept[:FORECAST_ITEMS_KEPT]


def outlook(
    items: list[dict[str, Any]],
    hourly: bool,
    start: datetime,
    end: datetime,
    elevation_at: Any = None,
) -> dict[str, Any] | None:
    """What a forecast expects between two times.

    Returns the highest air temperature and UV index and, when the
    elevation of the sun is known, the irradiation in kWh/m2 (clear sky
    reduced by the cloud cover forecast). None when the forecast says
    nothing about that time.
    """
    if end <= start:
        return None
    span = timedelta(hours=1) if hourly else timedelta(days=1)
    window = end - start
    enough = min(span, window) / 2
    temperatures: list[float] = []
    uvs: list[float] = []
    clouds: list[tuple[datetime, float]] = []
    covered = False
    for item in items:
        when = datetime.fromisoformat(item["at"])
        overlap = min(when + span, end) - max(when, start)
        if overlap < enough:
            continue
        covered = True
        if "temperature" in item:
            temperatures.append(item["temperature"])
        if "uv_index" in item:
            uvs.append(item["uv_index"])
        if "cloud_coverage" in item:
            clouds.append((when, item["cloud_coverage"]))
    if not covered:
        return None

    def _cloud(at: datetime) -> float | None:
        if not clouds:
            return None
        known = [entry for entry in clouds if entry[0] <= at]
        return (known[-1] if known else clouds[0])[1]

    irradiation: float | None = None
    if elevation_at is not None:
        total, at = 0.0, start
        step = timedelta(minutes=30)
        while at < end:
            piece = min(step, end - at)
            middle = at + piece / 2
            estimate = estimated_irradiance(elevation_at(middle), _cloud(middle))
            total += (estimate or 0.0) / 1000.0 * piece.total_seconds() / 3600.0
            at += piece
        irradiation = round(total, 2)
    return {
        "max_temperature": max(temperatures) if temperatures else None,
        "uv_max": max(uvs) if uvs else None,
        "irradiation": irradiation,
        "cloud_known": bool(clouds),
    }


class EnvironmentManager:
    """Weather inputs of one config entry."""

    def __init__(self, hass: HomeAssistant, coordinator: PoolWiseCoordinator) -> None:
        """Initialise."""
        self._hass = hass
        self._coordinator = coordinator
        self._options = coordinator.options
        self.values: dict[str, Resolved] = {name: Resolved() for name in VARIABLES}
        self.humidity: float | None = None
        self.wind: float | None = None  # m/s
        self.condition: str | None = None
        self.forecast: dict[str, Any] | None = None
        self.irradiation_today = 0.0  # kWh/m2
        self.irradiation_day: str | None = None
        self.irradiation_yesterday: float | None = None
        # The day so far and the one before: highest and mean UV index (of
        # the hours of sun) and air temperature.
        self.stats: dict[str, float] = {}
        self.yesterday: dict[str, float | None] = {}
        self.forecast_items: list[dict[str, Any]] = []
        self.forecast_hourly = True
        self._last_tick: datetime | None = None
        self._forecast_requested: datetime | None = None
        self._warned: set[str] = set()

    # --- configuration -----------------------------------------------------
    @property
    def configured(self) -> bool:
        """Whether any weather input is set."""
        return any(
            self._options.get(key)
            for key in (
                CONF_AIR_TEMPERATURE_SENSOR,
                CONF_IRRADIANCE_SENSOR,
                CONF_UV_SENSOR,
                CONF_CLOUD_SENSOR,
                CONF_RAIN_SENSOR,
                CONF_WEATHER_ENTITY,
            )
        )

    @property
    def weather_entity(self) -> str | None:
        """The weather entity, if one is set."""
        return self._options.get(CONF_WEATHER_ENTITY)

    # --- persistence -------------------------------------------------------
    def as_dict(self) -> dict[str, Any]:
        """Serialise."""
        return {
            "forecast": self.forecast,
            "irradiation_today": self.irradiation_today,
            "irradiation_day": self.irradiation_day,
            "irradiation_yesterday": self.irradiation_yesterday,
            "stats": dict(self.stats),
            "yesterday": dict(self.yesterday),
            "forecast_items": list(self.forecast_items),
            "forecast_hourly": self.forecast_hourly,
        }

    def load(self, data: dict[str, Any] | None) -> None:
        """Restore."""
        if not data:
            return
        self.forecast = data.get("forecast")
        self.irradiation_today = float(data.get("irradiation_today") or 0.0)
        self.irradiation_day = data.get("irradiation_day")
        self.irradiation_yesterday = data.get("irradiation_yesterday")
        self.stats = dict(data.get("stats") or {})
        self.yesterday = dict(data.get("yesterday") or {})
        self.forecast_items = list(data.get("forecast_items") or [])
        self.forecast_hourly = bool(data.get("forecast_hourly", True))

    # --- reading -----------------------------------------------------------
    def _fresh(self, entity_id: str | None, now: datetime) -> State | None:
        """State of a sensor when it is valid and recent."""
        state = get_state(self._hass, entity_id)
        if state is None:
            return None
        max_age = timedelta(minutes=float(self._options[CONF_ENVIRONMENT_MAX_AGE]))
        if now - state.last_reported > max_age:
            return None
        return state

    def _weather(self) -> State | None:
        return get_state(self._hass, self.weather_entity)

    def _weather_number(self, attribute: str) -> float | None:
        weather = self._weather()
        if weather is None:
            return None
        value = weather.attributes.get(attribute)
        return float(value) if isinstance(value, (int, float)) else None

    def _warn_once(self, key: str, message: str, *args: Any) -> None:
        if key in self._warned:
            return
        self._warned.add(key)
        _LOGGER.warning(message, *args)

    def _air(self, now: datetime) -> Resolved:
        entity_id = self._options.get(CONF_AIR_TEMPERATURE_SENSOR)
        state = self._fresh(entity_id, now)
        value = parse_float(state)
        if state is not None and value is not None:
            if (
                state.attributes.get(ATTR_UNIT_OF_MEASUREMENT)
                == UnitOfTemperature.FAHRENHEIT
            ):
                value = TemperatureConverter.convert(
                    value, UnitOfTemperature.FAHRENHEIT, UnitOfTemperature.CELSIUS
                )
            return Resolved(value, SOURCE_SENSOR, entity_id)
        weather = self._weather()
        value = self._weather_number("temperature")
        if weather is not None and value is not None:
            if weather.attributes.get("temperature_unit") == (
                UnitOfTemperature.FAHRENHEIT
            ):
                value = TemperatureConverter.convert(
                    value, UnitOfTemperature.FAHRENHEIT, UnitOfTemperature.CELSIUS
                )
            return Resolved(value, SOURCE_WEATHER, self.weather_entity)
        return Resolved()

    def _irradiance_sensor(self, now: datetime) -> Resolved | None:
        """The irradiance sensor, or a "UV" sensor that really is one."""
        candidates = [self._options.get(CONF_IRRADIANCE_SENSOR)]
        uv_entity = self._options.get(CONF_UV_SENSOR)
        uv_state = get_state(self._hass, uv_entity)
        if uv_state is not None and is_irradiance_unit(
            uv_state.attributes.get(ATTR_UNIT_OF_MEASUREMENT)
        ):
            self._warn_once(
                f"uv_unit_{uv_entity}",
                "%s is set as the UV index but reports %s: it is used as the "
                "irradiance, and the UV index comes from the weather entity. "
                "Move it to the irradiance field in the Environment options",
                uv_entity,
                uv_state.attributes.get(ATTR_UNIT_OF_MEASUREMENT),
            )
            candidates.append(uv_entity)
        for entity_id in candidates:
            state = self._fresh(entity_id, now)
            value = parse_float(state)
            if state is None or value is None:
                continue
            if state.attributes.get(ATTR_UNIT_OF_MEASUREMENT) in LUX_UNITS:
                self._warn_once(
                    f"lux_{entity_id}",
                    "%s reports lux: it is converted to W/m2 approximately "
                    "(%s lux per W/m2)",
                    entity_id,
                    126,
                )
                value = lux_to_irradiance(value)
            return Resolved(max(value, 0.0), SOURCE_SENSOR, entity_id)
        return None

    def _uv(self, now: datetime) -> Resolved:
        entity_id = self._options.get(CONF_UV_SENSOR)
        state = self._fresh(entity_id, now)
        value = parse_float(state)
        if (
            state is not None
            and value is not None
            and not is_irradiance_unit(state.attributes.get(ATTR_UNIT_OF_MEASUREMENT))
        ):
            return Resolved(max(value, 0.0), SOURCE_SENSOR, entity_id)
        value = self._weather_number("uv_index")
        if value is not None:
            return Resolved(value, SOURCE_WEATHER, self.weather_entity)
        return Resolved()

    def _cloud(self, now: datetime) -> Resolved:
        entity_id = self._options.get(CONF_CLOUD_SENSOR)
        value = parse_float(self._fresh(entity_id, now))
        if value is not None:
            return Resolved(min(max(value, 0.0), 100.0), SOURCE_SENSOR, entity_id)
        value = self._weather_number("cloud_coverage")
        if value is not None:
            return Resolved(value, SOURCE_WEATHER, self.weather_entity)
        return Resolved()

    def _rain(self, now: datetime) -> Resolved:
        entity_id = self._options.get(CONF_RAIN_SENSOR)
        state = self._fresh(entity_id, now)
        if state is not None:
            value = parse_float(state)
            raining = (
                value > 0 if value is not None else read_bool(self._hass, entity_id)
            )
            if raining is not None:
                return Resolved(1.0 if raining else 0.0, SOURCE_SENSOR, entity_id)
        weather = self._weather()
        if weather is not None:
            raining = weather.state in RAINY_CONDITIONS
            return Resolved(1.0 if raining else 0.0, SOURCE_WEATHER, weather.entity_id)
        return Resolved()

    def _sun_elevation(self) -> float | None:
        sun = self._hass.states.get(SUN_ENTITY)
        if sun is None:
            return None
        elevation = sun.attributes.get("elevation")
        return float(elevation) if isinstance(elevation, (int, float)) else None

    def _irradiance(self, now: datetime, cloud: Resolved) -> Resolved:
        sensor = self._irradiance_sensor(now)
        if sensor is not None:
            return sensor
        if not self.configured:
            return Resolved()
        estimate = estimated_irradiance(self._sun_elevation(), cloud.value)
        if estimate is None:
            return Resolved()
        return Resolved(round(estimate, 1), SOURCE_ESTIMATED, SUN_ENTITY)

    # --- evaluation --------------------------------------------------------
    @callback
    def evaluate(self, now: datetime, today: date) -> None:
        """Resolve every variable and integrate the irradiance of the day."""
        cloud = self._cloud(now)
        self.values = {
            AIR: self._air(now),
            CLOUD: cloud,
            UV: self._uv(now),
            RAIN: self._rain(now),
            IRRADIANCE: self._irradiance(now, cloud),
        }
        weather = self._weather()
        self.condition = weather.state if weather is not None else None
        self.humidity = self._weather_number("humidity")
        self.wind = self._wind(weather)
        self._integrate(now, today)
        self._request_forecast(now)

    def _wind(self, weather: State | None) -> float | None:
        speed = self._weather_number("wind_speed")
        if weather is None or speed is None:
            return None
        unit = weather.attributes.get("wind_speed_unit") or (
            UnitOfSpeed.KILOMETERS_PER_HOUR
        )
        try:
            return SpeedConverter.convert(speed, unit, UnitOfSpeed.METERS_PER_SECOND)
        except HomeAssistantError:
            return None

    def _integrate(self, now: datetime, today: date) -> None:
        iso = today.isoformat()
        if self.irradiation_day != iso:
            if self.irradiation_day is not None:
                self.irradiation_yesterday = round(self.irradiation_today, 3)
                self.yesterday = {
                    "uv_max": self.stats.get("uv_max"),
                    "uv_mean": self._mean("uv", 0.0),
                    "air_max": self.stats.get("air_max"),
                    "air_mean": self._mean("air", 0.0),
                    "irradiation": (
                        self.irradiation_yesterday
                        if self.stats.get("irradiance_seen")
                        else None
                    ),
                }
            self.irradiation_day = iso
            self.irradiation_today = 0.0
            self.stats = {}
        last, self._last_tick = self._last_tick, now
        seconds = (now - last).total_seconds() if last is not None else 0.0
        if not 0.0 < seconds <= MAX_GAP:
            seconds = 0.0
        stats = self.stats
        irradiance = self.values[IRRADIANCE].value
        if irradiance is not None:
            stats["irradiance_seen"] = 1.0
            self.irradiation_today += irradiance * seconds / 3.6e6
        uv = self.values[UV].value
        if uv is not None:
            stats["uv_max"] = max(stats.get("uv_max", 0.0), uv)
            if uv > 0:
                stats["uv_sum"] = stats.get("uv_sum", 0.0) + uv * seconds
                stats["uv_seconds"] = stats.get("uv_seconds", 0.0) + seconds
        air = self.values[AIR].value
        if air is not None:
            stats["air_max"] = max(stats.get("air_max", air), air)
            stats["air_sum"] = stats.get("air_sum", 0.0) + air * seconds
            stats["air_seconds"] = stats.get("air_seconds", 0.0) + seconds

    def _mean(self, name: str, min_seconds: float) -> float | None:
        """Mean of a variable over the day so far, once enough of it is seen."""
        seconds = self.stats.get(f"{name}_seconds", 0.0)
        if seconds <= 0 or seconds < min_seconds:
            return None
        return round(self.stats[f"{name}_sum"] / seconds, 2)

    # --- the whole day -----------------------------------------------------
    @property
    def uv_max_today(self) -> float | None:
        """Highest UV index seen today."""
        return self.stats.get("uv_max")

    @property
    def air_max_today(self) -> float | None:
        """Highest air temperature seen today."""
        return self.stats.get("air_max")

    def _items(self) -> list[dict[str, Any]]:
        """The items of the forecast while it is recent."""
        return self.forecast_items if self.forecast_24h() is not None else []

    def outlook(self, start: datetime, end: datetime) -> dict[str, Any] | None:
        """What the forecast expects between two times (None: nothing)."""
        items = self._items()
        if not items:
            return None
        return outlook(
            items, self.forecast_hourly, start, end, self._elevation_function()
        )

    def tomorrow(self, day_end: datetime) -> dict[str, Any] | None:
        """What the forecast expects of the day after the current one."""
        return self.outlook(day_end, day_end + timedelta(days=1))

    def day_weather(self, now: datetime, day_end: datetime) -> DayWeather:
        """The weather of the current day: measured so far plus expected.

        The rest of the day comes from the forecast of the weather entity;
        without one the day is taken to be at least like the one before.
        """
        stats, yesterday = self.stats, self.yesterday
        rest = self.outlook(now, day_end)

        def _highest(*values: float | None) -> float | None:
            known = [value for value in values if value is not None]
            return max(known) if known else None

        if rest is not None:
            uv_max = _highest(stats.get("uv_max"), rest["uv_max"])
            air_max = _highest(stats.get("air_max"), rest["max_temperature"])
        else:
            uv_max = _highest(stats.get("uv_max"), yesterday.get("uv_max"))
            air_max = _highest(stats.get("air_max"), yesterday.get("air_max"))
        sun_down = (elevation := self._sun_elevation()) is not None and elevation <= 0
        uv_mean = (
            self._mean("uv", MEAN_MIN_SUN_SECONDS)
            if sun_down and day_end - now < timedelta(hours=12)
            else None
        )
        irradiation: float | None = None
        if stats.get("irradiance_seen"):
            if rest is not None and rest["irradiation"] is not None:
                irradiation = self.irradiation_today + rest["irradiation"]
            else:
                irradiation = _highest(
                    self.irradiation_today, yesterday.get("irradiation")
                )
        elif rest is not None and rest["cloud_known"]:
            irradiation = rest["irradiation"]
        return DayWeather(
            irradiation=None if irradiation is None else round(irradiation, 2),
            uv_max=uv_max,
            uv_mean=uv_mean,
            air_max=air_max,
            air_mean=self._mean("air", MEAN_MIN_AIR_SECONDS),
        )

    @property
    def irradiance_measured(self) -> bool:
        """Whether the irradiance comes from a sensor, not from an estimate."""
        return self.values[IRRADIANCE].source == SOURCE_SENSOR

    def sources(self) -> dict[str, Any]:
        """The source in use of each variable, for the diagnostic sensor."""
        result: dict[str, Any] = {}
        for name in (AIR, IRRADIANCE, UV):
            resolved = self.values[name]
            result[name] = resolved.source or SOURCE_NONE
            result[f"{name}_entity"] = resolved.entity
        result["forecast"] = (
            ("hourly" if self.forecast_hourly else "daily") if self._items() else None
        )
        return result

    def best_source(self) -> str:
        """The best source in use of any of the three variables."""
        used = {self.values[name].source for name in (AIR, IRRADIANCE, UV)}
        for source in SOURCES:
            if source in used:
                return source
        return SOURCE_NONE

    def value(self, name: str) -> float | None:
        """Value in use of a variable."""
        return self.values[name].value

    def raining(self) -> bool | None:
        """Whether it rains, None when nothing tells."""
        value = self.values[RAIN].value
        return None if value is None else value > 0

    def attributes(self, name: str) -> dict[str, Any]:
        """Where a variable comes from, for its sensor."""
        resolved = self.values[name]
        return {"source": resolved.source, "source_entity": resolved.entity}

    def evaporation(self) -> float | None:
        """Estimated evaporation of the pool, in litres per day."""
        coordinator = self._coordinator
        surface = coordinator.geometry.water_surface
        water = coordinator.water.value
        air = self.value(AIR)
        if not surface or water is None or air is None:
            return None
        return evaporation(surface, water, air, self.humidity, self.wind)

    # --- forecast ----------------------------------------------------------
    def forecast_24h(self) -> dict[str, Any] | None:
        """The forecast of the next 24 hours while it is recent."""
        forecast = self.forecast
        if not forecast or not forecast.get("at"):
            return None
        age = dt_util.utcnow() - datetime.fromisoformat(forecast["at"])
        return forecast if age <= FORECAST_MAX_AGE else None

    def _request_forecast(self, now: datetime) -> None:
        if not self.weather_entity:
            return
        if (
            self._forecast_requested is not None
            and now - self._forecast_requested < FORECAST_INTERVAL
        ):
            return
        hass = self._hass
        if not hass.is_running or hass.states.get(self.weather_entity) is None:
            return  # just started: the weather entity is not loaded yet
        self._forecast_requested = now
        self._coordinator.config_entry.async_create_background_task(
            self._hass, self.async_fetch_forecast(), "poolwise environment forecast"
        )

    def _elevation_function(self) -> Any:
        """Elevation of the sun at a time, from the location of Home Assistant."""
        try:
            from astral.sun import elevation

            try:
                from homeassistant.helpers.sun import get_astral_observer

                observer = get_astral_observer(self._hass)
            except ImportError:  # Home Assistant before get_astral_observer
                from homeassistant.helpers.sun import get_astral_location

                observer = get_astral_location(self._hass)[0].observer
        except Exception:  # no location: no irradiation estimate
            return None
        return lambda at: elevation(observer, at)

    async def async_fetch_forecast(self) -> None:
        """Read the hourly forecast, or the daily one when there is none."""
        entity_id = self.weather_entity
        if not entity_id:
            return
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
                _LOGGER.debug("No %s forecast from %s: %s", kind, entity_id, err)
                continue
            items = ((response or {}).get(entity_id) or {}).get("forecast") or []
            summary = forecast_summary(
                items, dt_util.utcnow(), self._elevation_function(), kind == "hourly"
            )
            if summary is not None:
                self.forecast_items = trim_forecast(items, kind == "hourly")
                self.forecast_hourly = kind == "hourly"
                self.forecast = summary
                self._coordinator.async_update_listeners()
                return

    # --- irradiance of a day by itself -------------------------------------
    @staticmethod
    def clear_factor(cloud_coverage: float | None) -> float:
        """Share of the clear-sky irradiance left by a cloud cover."""
        return cloud_factor(cloud_coverage)
