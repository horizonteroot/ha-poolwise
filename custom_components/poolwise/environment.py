"""The weather around the pool: own sensors first, a weather entity behind.

Each variable (air temperature, irradiance, UV index, cloud cover, rain) is
resolved on its own, in this order:

1. its own sensor, when it has a valid and recent value;
2. the attribute of the weather entity;
3. for the irradiance only, an estimate: clear sky from the elevation of the
   sun (Haurwitz), reduced by the cloud cover (Kasten and Czeplak).

The forecast of the next 24 hours is read from the weather entity in the
background. Everything here is optional: with nothing configured every value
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
        }

    def load(self, data: dict[str, Any] | None) -> None:
        """Restore."""
        if not data:
            return
        self.forecast = data.get("forecast")
        self.irradiation_today = float(data.get("irradiation_today") or 0.0)
        self.irradiation_day = data.get("irradiation_day")
        self.irradiation_yesterday = data.get("irradiation_yesterday")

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
            self.irradiation_day = iso
            self.irradiation_today = 0.0
        last, self._last_tick = self._last_tick, now
        irradiance = self.values[IRRADIANCE].value
        if last is None or irradiance is None:
            return
        seconds = (now - last).total_seconds()
        if 0.0 < seconds <= MAX_GAP:
            self.irradiation_today += irradiance * seconds / 3.6e6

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
        self._forecast_requested = now
        self._coordinator.config_entry.async_create_background_task(
            self._hass, self.async_fetch_forecast(), "poolwise environment forecast"
        )

    def _elevation_function(self) -> Any:
        """Elevation of the sun at a time, from the location of Home Assistant."""
        try:
            from astral.sun import elevation
            from homeassistant.helpers.sun import get_astral_location

            location, _ = get_astral_location(self._hass)
        except Exception:  # no location: no irradiation estimate
            return None
        return lambda at: elevation(location.observer, at)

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
                self.forecast = summary
                self._coordinator.async_update_listeners()
                return

    # --- irradiance of a day by itself -------------------------------------
    @staticmethod
    def clear_factor(cloud_coverage: float | None) -> float:
        """Share of the clear-sky irradiance left by a cloud cover."""
        return cloud_factor(cloud_coverage)
