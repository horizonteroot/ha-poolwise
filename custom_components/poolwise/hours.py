"""The hours of the day: the automatic mode and the manual one.

``HoursManager`` works out, at every evaluation, what the automatic mode
asks for today (base x weather factor + quality adjustment) with its whole
breakdown, keeps the forced hours of the manual mode and gives the mode back
when they expire, and learns what each kind of day needs.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta
import logging
from typing import TYPE_CHECKING, Any

from homeassistant.core import HomeAssistant, callback
from homeassistant.util import dt as dt_util

from .const import (
    CONF_ORP_BAND_HIGH,
    CONF_ORP_BAND_LOW,
    CONF_PH_BAND_HIGH,
    CONF_PH_BAND_LOW,
    CONF_QUALITY_MAX_EXTRA_HOURS,
    CONF_QUALITY_MAX_REDUCTION,
    CONF_QUALITY_STABLE_DAYS,
    CONF_RAIN_EXTRA_HOURS,
    CONF_WEATHER_AIR_INCREASE,
    CONF_WEATHER_AIR_MAX_INCREASE,
    CONF_WEATHER_AIR_THRESHOLD,
    CONF_WEATHER_IRRADIATION_HIGH,
    CONF_WEATHER_IRRADIATION_LOW,
    CONF_WEATHER_MAX_INCREASE,
    CONF_WEATHER_UV_HIGH,
    CONF_WEATHER_UV_LOW,
    PRODUCT_ACID,
    PRODUCT_CHLORINE,
    SETTING_FILTRATION_MODE,
    SETTING_FORCED_DAYS,
    SETTING_FORCED_DURATION,
    SETTING_FORCED_HOURS,
    SETTING_MANUAL_QUALITY_EXTRAS,
)
from .messages import number, text
from .model.auto_hours import (
    BASIS_IRRADIATION,
    BASIS_UV,
    DURATION_UNTIL_CHANGED,
    DURATIONS,
    LEVEL_LOW,
    AutomaticHours,
    DayWeather,
    QualityAdjustment,
    QualityInputs,
    QualitySettings,
    WeatherFactor,
    WeatherLearning,
    WeatherSettings,
    automatic_hours,
    forced_days,
    quality_adjustment,
    weather_factor,
)
from .model.filtration import (
    REASON_FALLBACK,
    REASON_SMART,
    basic_hours,
    day_start_datetime,
    round_hours,
)
from .model.pool import (
    LEGACY_FILTRATION_MODES,
    MODE_AUTOMATIC,
    MODE_AUTOMATIC_SHADOW,
    MODE_MANUAL,
    DaySample,
)

if TYPE_CHECKING:
    from .coordinator import PoolWiseCoordinator

_LOGGER = logging.getLogger(__name__)

AT_PROPOSAL_TOLERANCE = 0.25  # h around the hours asked for that count as "at it"
DAYS_KEPT = 3
ORP_HISTORY = timedelta(hours=6)
ORP_SAMPLE_EVERY = timedelta(minutes=10)
ORP_FALLING_OVER = timedelta(hours=2)  # the fall is measured over at least this
ORP_FALLING_DROP = 30.0  # mV
NOTIFY_MANUAL_OVER = "manual_over"


def weather_settings(options: dict[str, Any]) -> WeatherSettings:
    """The coefficients of the weather factor from the options."""
    return WeatherSettings(
        uv_low=float(options[CONF_WEATHER_UV_LOW]),
        uv_high=float(options[CONF_WEATHER_UV_HIGH]),
        irradiation_low=float(options[CONF_WEATHER_IRRADIATION_LOW]),
        irradiation_high=float(options[CONF_WEATHER_IRRADIATION_HIGH]),
        max_increase=float(options[CONF_WEATHER_MAX_INCREASE]) / 100.0,
        air_threshold=float(options[CONF_WEATHER_AIR_THRESHOLD]),
        air_increase=float(options[CONF_WEATHER_AIR_INCREASE]) / 100.0,
        air_max_increase=float(options[CONF_WEATHER_AIR_MAX_INCREASE]) / 100.0,
    )


def quality_settings(options: dict[str, Any]) -> QualitySettings:
    """The limits of the quality adjustment from the options."""
    return QualitySettings(
        max_extra=float(options[CONF_QUALITY_MAX_EXTRA_HOURS]),
        max_reduction=float(options[CONF_QUALITY_MAX_REDUCTION]),
        stable_days=int(float(options[CONF_QUALITY_STABLE_DAYS])),
        rain_extra=float(options[CONF_RAIN_EXTRA_HOURS]),
    )


class HoursManager:
    """Automatic and manual hours of one config entry."""

    def __init__(self, hass: HomeAssistant, coordinator: PoolWiseCoordinator) -> None:
        """Initialise."""
        self._hass = hass
        self._coordinator = coordinator
        self._options = coordinator.options
        self.weather_settings = weather_settings(self._options)
        self.quality_settings = quality_settings(self._options)
        self.learning = WeatherLearning()
        self.stable_days = 0
        # Manual mode: the filtration day it started on and the mode to go
        # back to when the forced hours expire.
        self.manual_since: str | None = None
        self.previous_mode: str = MODE_AUTOMATIC
        # What the automatic mode asked for on the last days, to learn from.
        self.days: dict[str, dict[str, Any]] = {}
        self.weather_missing = False  # warned about once
        self._orp: list[tuple[datetime, float]] = []
        # The last calculation, for the target and for the entities.
        self.base: tuple[float, str] | None = None
        self.weather = DayWeather()
        self.factor = WeatherFactor()
        self.quality = QualityAdjustment()
        self.result: AutomaticHours | None = None

    # --- persistence -------------------------------------------------------
    def as_dict(self) -> dict[str, Any]:
        """Serialise."""
        return {
            "learning": self.learning.as_dict(),
            "stable_days": self.stable_days,
            "manual_since": self.manual_since,
            "previous_mode": self.previous_mode,
            "days": dict(self.days),
            "weather_missing": self.weather_missing,
        }

    def load(self, data: dict[str, Any] | None) -> None:
        """Restore; the names of the modes of older versions are brought up."""
        live = self._coordinator.live
        mode = live.get(SETTING_FILTRATION_MODE)
        if mode in LEGACY_FILTRATION_MODES:
            live[SETTING_FILTRATION_MODE] = LEGACY_FILTRATION_MODES[mode]
        if not data:
            return
        self.learning.load(data.get("learning"))
        self.stable_days = int(data.get("stable_days") or 0)
        self.manual_since = data.get("manual_since")
        self.previous_mode = data.get("previous_mode") or MODE_AUTOMATIC
        self.days = dict(data.get("days") or {})
        self.weather_missing = bool(data.get("weather_missing", False))

    def reset(self) -> None:
        """Forget what was learned about the weather and the stable days."""
        self.learning.reset()
        self.stable_days = 0
        self.days = {}

    # --- mode --------------------------------------------------------------
    @property
    def mode(self) -> str:
        """Automatic, automatic in shadow, basic or manual."""
        return self._coordinator.live.get(SETTING_FILTRATION_MODE, MODE_AUTOMATIC)

    @property
    def manual(self) -> bool:
        """Whether the hours are forced by the user."""
        return self.mode == MODE_MANUAL

    @property
    def forced_hours(self) -> float:
        """Hours a day of the manual mode."""
        hours = float(self._coordinator.live.get(SETTING_FORCED_HOURS) or 0.0)
        return min(max(round_hours(hours), 0.0), 24.0)

    @property
    def quality_extras(self) -> bool:
        """Whether the urgent chemistry may add hours over the forced ones."""
        return bool(self._coordinator.live.get(SETTING_MANUAL_QUALITY_EXTRAS, True))

    def _days(self) -> int | None:
        live = self._coordinator.live
        return forced_days(
            str(live.get(SETTING_FORCED_DURATION) or DURATION_UNTIL_CHANGED),
            float(live.get(SETTING_FORCED_DAYS) or 1.0),
        )

    def forced_until(self) -> datetime | None:
        """When the forced hours end (None: until they are changed)."""
        days = self._days()
        if not self.manual or self.manual_since is None or days is None:
            return None
        coordinator = self._coordinator
        last = date.fromisoformat(self.manual_since) + timedelta(days=days)
        return day_start_datetime(
            last, coordinator.day_start, dt_util.DEFAULT_TIME_ZONE
        )

    @callback
    def force(
        self,
        day: date,
        hours: float | None = None,
        duration: str | None = None,
        days: float | None = None,
    ) -> None:
        """Go to the manual mode from ``day``, with new values if given."""
        live = self._coordinator.live
        if hours is not None:
            live[SETTING_FORCED_HOURS] = float(hours)
        if duration is not None and duration in DURATIONS:
            live[SETTING_FORCED_DURATION] = duration
        if days is not None:
            live[SETTING_FORCED_DAYS] = float(days)
        if not self.manual:
            self.previous_mode = self.mode
        live[SETTING_FILTRATION_MODE] = MODE_MANUAL
        self.manual_since = day.isoformat()

    @callback
    def resume(self) -> str:
        """Leave the manual mode for the one in use before it."""
        if self.manual:
            self._coordinator.live[SETTING_FILTRATION_MODE] = self.previous_mode
        self.manual_since = None
        return self.mode

    def _track_mode(self, day: date) -> None:
        """Follow the mode select; give the mode back when the forcing ends."""
        if not self.manual:
            self.previous_mode = self.mode
            self.manual_since = None
            return
        if self.manual_since is None:
            # Chosen in the select: it starts today.
            self.manual_since = day.isoformat()
        days = self._days()
        if days is None:
            return
        if day < date.fromisoformat(self.manual_since) + timedelta(days=days):
            return
        hours = self.forced_hours
        mode = self.resume()
        hass = self._hass
        _LOGGER.info("The forced hours ended: back to the %s mode", mode)
        hass.async_create_task(
            self._coordinator.notifier.async_send(
                NOTIFY_MANUAL_OVER,
                text(hass, "manual_over_title"),
                text(
                    hass,
                    "manual_over",
                    hours=number(hass, hours),
                    mode=text(hass, f"filtration_mode_{mode}"),
                ),
            )
        )

    # --- the automatic hours -----------------------------------------------
    def _quality_inputs(self, now: datetime) -> QualityInputs:
        coordinator = self._coordinator
        options = self._options
        care = coordinator.care
        ph = care.reading(PRODUCT_ACID, now)
        orp = care.reading(PRODUCT_CHLORINE, now)
        ph_out = ph is not None and not (
            float(options[CONF_PH_BAND_LOW]) <= ph <= float(options[CONF_PH_BAND_HIGH])
        )
        orp_low_limit = float(options[CONF_ORP_BAND_LOW])
        orp_high_limit = float(options[CONF_ORP_BAND_HIGH])
        orp_low = orp is not None and orp < orp_low_limit
        live = coordinator.dosing.values.get(PRODUCT_CHLORINE)
        history = self._orp
        if live is not None and (
            not history or now - history[-1][0] >= ORP_SAMPLE_EVERY
        ):
            history.append((now, live))
        while history and now - history[0][0] > ORP_HISTORY:
            history.pop(0)
        earlier = [value for at, value in history if now - at >= ORP_FALLING_OVER]
        orp_falling = (
            live is not None
            and bool(earlier)
            and max(earlier) - live >= ORP_FALLING_DROP
            and live < (orp_low_limit + orp_high_limit) / 2.0
        )
        known = [value for value in (ph, orp) if value is not None]
        return QualityInputs(
            orp_low=orp_low,
            orp_falling=orp_falling,
            ph_out=ph_out,
            bather_hours=coordinator.smart.accumulator.bather_seconds / 3600.0,
            rain=care.rain_heavy,
            cya_high=bool(care.cya_attributes()["high"]),
            stable_days=self.stable_days,
            in_range=bool(known)
            and not ph_out
            and not orp_low
            and (orp is None or orp <= orp_high_limit),
        )

    @callback
    def evaluate(
        self, now: datetime, day: date, temperature: float | None, floor: float
    ) -> None:
        """Work out what the automatic mode asks for now."""
        coordinator = self._coordinator
        self._track_mode(day)
        settings = coordinator.filtration_settings
        local = dt_util.as_local(now)
        day_end = day_start_datetime(
            day + timedelta(days=1), coordinator.day_start, local.tzinfo
        )
        environment = coordinator.environment
        self.weather = environment.day_weather(now, day_end)
        self.factor = weather_factor(
            self.weather,
            self.weather_settings,
            learned=self.learning.deltas,
            prefer_uv=not environment.irradiance_measured,
        )
        self.quality = quality_adjustment(
            self._quality_inputs(now), self.quality_settings
        )
        self._check_weather()
        if temperature is None:
            self.base = (settings.fallback_hours, REASON_FALLBACK)
            self.result = None
            return
        proposal = coordinator.smart.proposal(temperature)
        if proposal is not None and proposal[1]:
            self.base = (proposal[0], REASON_SMART)
        else:
            self.base = basic_hours(temperature, settings)
        winter = temperature < settings.winter_temperature
        self.result = automatic_hours(
            self.base[0],
            self.factor.factor,
            self.quality.hours,
            min_hours=settings.min_hours,
            max_hours=settings.max_hours,
            floor=floor,
            winter_hours=settings.winter_hours if winter else None,
        )

    def _check_weather(self) -> None:
        """Say once that the automatic hours have no weather to work with."""
        missing = not self.weather.available
        if missing and not self.weather_missing and self.mode == MODE_AUTOMATIC:
            # Sources that are set and give nothing are worth a warning; a
            # pool with none set is only told about it.
            configured = self._coordinator.environment.configured
            _LOGGER.log(
                logging.WARNING if configured else logging.INFO,
                "No weather data (air temperature, irradiance or UV index): "
                "the automatic filtration hours are the base plus the quality "
                "adjustment. %s",
                "The sources set in the Environment options give no value"
                if configured
                else "Set your own sensors or a weather entity in the "
                "Environment options to count the sun and the heat",
            )
            self.weather_missing = True
        elif not missing:
            self.weather_missing = False

    @property
    def acts(self) -> bool:
        """Whether the automatic hours are the ones applied."""
        return self.mode == MODE_AUTOMATIC

    @property
    def shadow(self) -> bool:
        """Whether the automatic hours are only shown."""
        return self.mode == MODE_AUTOMATIC_SHADOW

    def planned(self) -> float | None:
        """Hours the target takes from the automatic mode (None: the rule)."""
        if not self.acts or self.result is None:
            return None
        return self.result.hours

    def tomorrow_hours(self, temperature: float) -> float | None:
        """Hours the automatic mode expects to ask for tomorrow."""
        coordinator = self._coordinator
        settings = coordinator.filtration_settings
        day_end = self.day_end()
        ahead = coordinator.environment.tomorrow(day_end) if day_end else None
        weather = DayWeather(
            irradiation=None if ahead is None else ahead["irradiation"],
            uv_max=None if ahead is None else ahead["uv_max"],
            air_max=None if ahead is None else ahead["max_temperature"],
        )
        if not weather.available:
            weather = self.weather
        factor = weather_factor(
            weather,
            self.weather_settings,
            learned=self.learning.deltas,
            prefer_uv=not coordinator.environment.irradiance_measured,
        )
        proposal = coordinator.smart.proposal(temperature)
        base = (
            proposal[0]
            if proposal is not None and proposal[1]
            else basic_hours(temperature, settings)[0]
        )
        winter = temperature < settings.winter_temperature
        return automatic_hours(
            base,
            factor.factor,
            0.0,
            min_hours=settings.min_hours,
            max_hours=settings.max_hours,
            floor=coordinator.turnover_floor(),
            winter_hours=settings.winter_hours if winter else None,
        ).hours

    def day_end(self) -> datetime | None:
        coordinator = self._coordinator
        day = coordinator.target.day
        if day is None:
            return None
        return day_start_datetime(
            day + timedelta(days=1), coordinator.day_start, dt_util.DEFAULT_TIME_ZONE
        )

    # --- learning ----------------------------------------------------------
    @callback
    def remember(self, day: date) -> None:
        """Keep what the automatic mode asked for today, to learn from it."""
        target = self._coordinator.target
        if target.day != day or not target.automatic:
            self.days.pop(day.isoformat(), None)
            return
        self.days[day.isoformat()] = {
            "level": self.factor.level,
            "hours": target.guaranteed,
        }
        for old in sorted(self.days)[:-DAYS_KEPT]:
            del self.days[old]

    @callback
    def on_day_closed(self, sample: DaySample) -> None:
        """A day ended: count the stable days and learn about its weather."""
        stable = sample.stable
        self.stable_days = self.stable_days + 1 if stable else 0
        kept = self.days.pop(sample.day, None)
        if kept is None or sample.pump_hours is None or sample.away:
            return
        if kept["level"] == LEVEL_LOW:
            return  # nothing of the weather in those hours: the base learns
        at_proposal = sample.pump_hours <= kept["hours"] + AT_PROPOSAL_TOLERANCE
        self.learning.learn(kept["level"], stable, at_proposal)

    # --- for the entities --------------------------------------------------
    def summary(self) -> str | None:
        """One line that tells why today has the hours it has."""
        coordinator = self._coordinator
        hass = self._hass
        target = coordinator.target
        if target.day is None:
            return None
        hours = number(hass, target.guaranteed)
        if target.manual:
            until = self.forced_until()
            if until is None:
                return text(hass, "summary_manual", hours=hours)
            return text(
                hass,
                "summary_manual_until",
                hours=hours,
                date=dt_util.as_local(until).strftime("%d/%m %H:%M"),
            )
        if not target.automatic:
            temperature = (
                "?" if target.temperature is None else number(hass, target.temperature)
            )
            return text(
                hass,
                "summary_rule",
                hours=hours,
                reason=text(
                    hass, f"summary_reason_{target.reason}", temperature=temperature
                ),
            )
        parts = [
            text(hass, "summary_water", temperature=number(hass, target.temperature))
        ]
        weather, factor = self.weather, self.factor
        if factor.basis == BASIS_UV and weather.uv_max is not None:
            parts.append(text(hass, "summary_uv", value=number(hass, weather.uv_max)))
        elif factor.basis == BASIS_IRRADIATION and weather.irradiation is not None:
            parts.append(
                text(
                    hass, "summary_irradiation", value=number(hass, weather.irradiation)
                )
            )
        if weather.air_max is not None:
            parts.append(
                text(hass, "summary_air", value=number(hass, weather.air_max, 0))
            )
        parts.extend(
            text(hass, f"summary_quality_{reason}") for reason in self.quality.reasons
        )
        if target.chemistry_guaranteed > 0:
            parts.append(text(hass, "summary_chemistry"))
        choice = coordinator.cost.balance_choice
        if choice.get("day") == target.day.isoformat() and choice.get("extra_hours"):
            parts.append(
                text(
                    hass,
                    "summary_cost_balance",
                    hours=number(hass, float(choice["extra_hours"])),
                )
            )
        if self.result is not None and self.result.limit is not None:
            parts.append(text(hass, f"summary_limit_{self.result.limit}"))
        if len(parts) > 1:
            listed = text(
                hass, "summary_join", first=", ".join(parts[:-1]), last=parts[-1]
            )
        else:
            listed = parts[0]
        return text(hass, "summary", hours=hours, reasons=listed)

    def attributes(self) -> dict[str, Any]:
        """The breakdown of the hours of the day."""
        coordinator = self._coordinator
        target = coordinator.target
        weather, factor, quality, result = (
            self.weather,
            self.factor,
            self.quality,
            self.result,
        )
        until = self.forced_until()
        base = self.base
        return {
            "mode": self.mode,
            "summary": self.summary(),
            "base_hours": None if base is None else base[0],
            "base_reason": None if base is None else base[1],
            "weather_factor": factor.factor,
            "weather_basis": factor.basis,
            "weather_level": factor.level,
            "weather_available": weather.available,
            "radiation_increase": round(factor.radiation * 100.0, 1),
            "air_increase": round(factor.air * 100.0, 1),
            "learned_adjustment": round(factor.learned * 100.0, 1),
            "irradiation_expected": weather.irradiation,
            "uv_max_expected": weather.uv_max,
            "uv_mean": weather.uv_mean,
            "air_max_expected": weather.air_max,
            "air_mean": weather.air_mean,
            "quality_adjustment": quality.hours,
            "quality_reasons": list(quality.reasons),
            "stable_days": self.stable_days,
            "automatic_hours": None if result is None else result.hours,
            "limit": None if result is None else result.limit,
            "pending_hours": target.pending,
            "forced_hours": self.forced_hours if self.manual else None,
            "forced_until": None if until is None else until.isoformat(),
            "forced_duration": (
                coordinator.live.get(SETTING_FORCED_DURATION) if self.manual else None
            ),
            "quality_extras_in_manual": self.quality_extras,
            "previous_mode": self.previous_mode if self.manual else None,
        }
