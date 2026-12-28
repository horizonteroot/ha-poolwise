"""The smart mode on Home Assistant: feeds the pool model and uses it."""

from __future__ import annotations

from collections.abc import Iterable
from datetime import date, datetime, timedelta
import logging
from typing import TYPE_CHECKING, Any

from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.util import dt as dt_util
import voluptuous as vol

from .const import (
    CONF_AIR_TEMPERATURE_SENSOR,
    CONF_BATHERS_ENTITY,
    CONF_IMPORT_HISTORY,
    CONF_ORP_ALARM_LOW,
    CONF_ORP_BAND_HIGH,
    CONF_ORP_BAND_LOW,
    CONF_ORP_SENSOR,
    CONF_PH_ALARM_HIGH,
    CONF_PH_BAND_HIGH,
    CONF_PH_BAND_LOW,
    CONF_PH_SENSOR,
    CONF_UV_SENSOR,
    CONF_WATER_TEMPERATURE_SENSOR,
    CONF_WEATHER_ENTITY,
    COUNTER_KEYS,
    PROBE_ORP,
    PROBE_PH,
    PRODUCT_ACID,
    PRODUCT_CHLORINE,
    PRODUCT_PROBE,
    PRODUCTS,
    SETTING_ENVIRONMENT_MODE,
    SETTING_FILTRATION_MODE,
)
from .environment import AIR, UV
from .inputs import get_state, read_bool
from .model.chemistry import MODE_AUTO, STATUS_DAILY_LIMIT, chlorine_factor
from .model.filtration import basic_hours
from .model.pool import (
    LEVEL_MEDIUM,
    LEVELS,
    MODE_AUTOMATIC,
    MODE_MANUAL,
    MODEL_CHLORINE,
    MODEL_PH,
    MODEL_THERMAL,
    DayAccumulator,
    DaySample,
    PoolModel,
)
from .model.solar import solar_heating, surface_exchange

if TYPE_CHECKING:
    from .coordinator import PoolWiseCoordinator

_LOGGER = logging.getLogger(__name__)

FORECAST_INTERVAL = timedelta(hours=1)
FORECAST_MAX_AGE = timedelta(hours=12)
FORECAST_URGENCY_HOURS = 6.0  # how far ahead an alarm is looked for
LAST_VALID_MAX_AGE = timedelta(hours=36)
HISTORY_DAYS = 365
FORECAST_PH = "forecast_ph"

# How the weather data is used by the forecast of the water temperature.
ENVIRONMENT_OFF = "off"
ENVIRONMENT_SHADOW = "shadow"  # worked out and scored, not used
ENVIRONMENT_ACTIVE = "active"  # used once it has proved better
ENVIRONMENT_MODES = [ENVIRONMENT_OFF, ENVIRONMENT_SHADOW, ENVIRONMENT_ACTIVE]
ENVIRONMENT_SCORES_KEPT = 30
ENVIRONMENT_MIN_SCORES = 7  # days scored before the balance can be used
ABSORBED_SHARE = 0.6  # of the sun on the surface that ends up heating the water
DAY_MEAN_BELOW_MAX = 4.0  # °C between the maximum of a day and its mean
MAX_BALANCE_CHANGE = 3.0  # °C a day
FORECAST_ORP = "forecast_orp"


def samples_from_history(rows: dict[str, dict[str, float]]) -> list[DaySample]:
    """Daily samples from the daily statistics of the recorder.

    ``rows`` maps an ISO day to the daily means of ``water``, ``air``, ``uv``,
    ``ph`` and ``orp`` and the volumes ``acid_ml`` and ``chlorine_ml`` dosed
    that day. A daily mean sits at the middle of its day, so the change from
    one mean to the next saw half the doses of each of the two days.
    """
    samples: list[DaySample] = []
    for day in sorted(rows):
        before = rows.get((date.fromisoformat(day) - timedelta(days=1)).isoformat())
        if before is None:
            continue
        row = rows[day]
        samples.append(
            DaySample(
                day=day,
                water=row.get("water"),
                water_before=before.get("water"),
                air=row.get("air"),
                uv=row.get("uv"),
                ph_start=before.get("ph"),
                ph_end=row.get("ph"),
                orp_start=before.get("orp"),
                orp_end=row.get("orp"),
                acid_ml=(before.get("acid_ml", 0.0) + row.get("acid_ml", 0.0)) / 2,
                chlorine_ml=(
                    before.get("chlorine_ml", 0.0) + row.get("chlorine_ml", 0.0)
                )
                / 2,
            )
        )
    return samples


class SmartManager:
    """The pool model of one config entry."""

    def __init__(self, hass: HomeAssistant, coordinator: PoolWiseCoordinator) -> None:
        """Initialise."""
        self._hass = hass
        self._coordinator = coordinator
        self._options = coordinator.options
        self.model = PoolModel()
        self.accumulator = DayAccumulator()
        self.forecast: dict[str, Any] | None = None
        self.history_imported = False
        self._forecast_requested: datetime | None = None
        self.last_learned: dict[str, Any] | None = None
        # Forecasts of the water temperature by day, to score them later,
        # and the errors of each way of forecasting.
        self.predictions: dict[str, dict[str, float]] = {}
        self.scores: dict[str, list[float]] = {"model": [], "balance": []}
        # Volumes the controller counted but that never reached the water,
        # by product and ISO day: the history is read without them.
        self.discarded: dict[str, dict[str, float]] = {p: {} for p in PRODUCTS}

    # --- persistence -------------------------------------------------------
    def as_dict(self) -> dict[str, Any]:
        """Serialise."""
        return {
            "model": self.model.as_dict(),
            "accumulator": self.accumulator.as_dict(),
            "forecast": self.forecast,
            "history_imported": self.history_imported,
            "last_learned": self.last_learned,
            "predictions": dict(self.predictions),
            "scores": {key: list(values) for key, values in self.scores.items()},
            "discarded": {p: dict(days) for p, days in self.discarded.items()},
        }

    def load(self, data: dict[str, Any] | None) -> None:
        """Restore."""
        if not data:
            return
        self.model.load(data.get("model"))
        self.accumulator = DayAccumulator.from_dict(data.get("accumulator"))
        self.forecast = data.get("forecast")
        self.history_imported = bool(data.get("history_imported", False))
        self.last_learned = data.get("last_learned")
        self.predictions = dict(data.get("predictions") or {})
        scores = data.get("scores") or {}
        self.scores = {
            key: [float(v) for v in scores.get(key, [])] for key in ("model", "balance")
        }
        discarded = data.get("discarded") or {}
        self.discarded = {
            product: {
                str(day): float(volume)
                for day, volume in (discarded.get(product) or {}).items()
            }
            for product in PRODUCTS
        }

    # --- mode --------------------------------------------------------------
    @property
    def mode(self) -> str:
        """Automatic, automatic in shadow, basic or manual."""
        return self._coordinator.live.get(SETTING_FILTRATION_MODE, MODE_AUTOMATIC)

    @property
    def active(self) -> bool:
        """Whether the model acts (not only shows what it would do).

        Hours forced for a while do not switch off what the automatic mode
        had learned about the chemistry.
        """
        mode = self.mode
        if mode == MODE_MANUAL:
            mode = self._coordinator.hours.previous_mode
        return mode == MODE_AUTOMATIC

    def reset(self, models: Iterable[str] | None = None) -> None:
        """Forget everything learned; the history is not imported again.

        With ``models`` only those of the pool model are forgotten: the day
        being collected and the rest stay.
        """
        if models is not None:
            models = set(models)
            self.model.reset(models)
            if MODEL_THERMAL in models:
                self.predictions = {}
                self.scores = {"model": [], "balance": []}
            self._apply_to_chemistry()
            return
        self.model.reset()
        day = self.accumulator.day
        self.accumulator = DayAccumulator()
        if day is not None:
            self.accumulator.start(day)
        self.last_learned = None
        self.history_imported = True
        self.predictions = {}
        self.scores = {"model": [], "balance": []}
        self._apply_to_chemistry()

    # --- daily learning ----------------------------------------------------
    @callback
    def on_dose(self, product: str, volume_ml: float) -> None:
        """Product dosed (counter of the controller)."""
        self.accumulator.add_dose(product, volume_ml)

    @callback
    def discard(self, product: str, day: date, volume_ml: float) -> None:
        """A volume counted on a day never reached the water."""
        if volume_ml <= 0:
            return
        iso = day.isoformat()
        days = self.discarded[product]
        days[iso] = days.get(iso, 0.0) + volume_ml
        for old in sorted(days)[:-HISTORY_DAYS]:
            del days[old]
        accumulator = self.accumulator
        if accumulator.day == iso:
            key = f"{product}_ml"
            setattr(accumulator, key, max(getattr(accumulator, key) - volume_ml, 0.0))

    def _responses(self, sample: DaySample) -> tuple[float | None, float | None]:
        states = self._coordinator.dosing.controller.states
        acid = states[PRODUCT_ACID].response
        chlorine = states[PRODUCT_CHLORINE].response
        if chlorine is not None:
            chlorine *= chlorine_factor(sample.ph_end, sample.water)
        return acid, chlorine

    @callback
    def evaluate(self, now: datetime, day: date) -> None:
        """Close the day that ended, collect the current one, use the model."""
        coordinator = self._coordinator
        accumulator = self.accumulator
        iso = day.isoformat()
        if accumulator.day is None:
            accumulator.start(iso)
        elif accumulator.day != iso:
            sample = accumulator.sample(
                coordinator.runtime.history.get(accumulator.day)
            )
            if sample is not None:
                acid, chlorine = self._responses(sample)
                learned = self.model.learn(
                    sample,
                    acid_response=acid,
                    chlorine_response=chlorine,
                    settings=coordinator.filtration_settings,
                )
                self.last_learned = {
                    "day": sample.day,
                    "models": learned.models,
                    "stable": sample.stable,
                    "pump_hours": sample.pump_hours,
                }
                self._score_predictions(sample)
                coordinator.hours.on_day_closed(sample)
                coordinator.cost.on_day_closed(sample)
            accumulator.start(iso)

        target = coordinator.target
        if target.day == day:
            accumulator.temperature = target.temperature
            accumulator.proposal = target.base
            accumulator.away = target.away

        dosing = coordinator.dosing
        environment = coordinator.environment
        ph = dosing.values.get(PRODUCT_ACID)
        orp = dosing.values.get(PRODUCT_CHLORINE)
        options = self._options
        trouble = any(
            dosing.alarm(product)
            or dosing.controller.states[product].blocked is not None
            or dosing.statuses.get(product) == STATUS_DAILY_LIMIT
            for product in PRODUCTS
        )
        accumulator.tick(
            now,
            water=None if coordinator.water_stale else coordinator.water.value,
            air=environment.value(AIR),
            uv=environment.value(UV),
            bathers=read_bool(self._hass, options.get(CONF_BATHERS_ENTITY)),
            rain=environment.raining(),
            ph=ph,
            orp=orp,
            ph_in_band=(
                None
                if ph is None
                else float(options[CONF_PH_BAND_LOW])
                <= ph
                <= float(options[CONF_PH_BAND_HIGH])
            ),
            orp_in_band=(
                None
                if orp is None
                else float(options[CONF_ORP_BAND_LOW])
                <= orp
                <= float(options[CONF_ORP_BAND_HIGH])
            ),
            trouble=trouble,
            ph_trusted=coordinator.probes.trusted(PROBE_PH),
            orp_trusted=coordinator.probes.trusted(PROBE_ORP),
        )
        self._apply_to_chemistry()
        self._request_forecast(now)
        self._keep_predictions(day)

    # --- what the model changes --------------------------------------------
    def _trusted_level(self, model: str) -> bool:
        level = self.model.levels()[model]
        return LEVELS.index(level) >= LEVELS.index(LEVEL_MEDIUM)

    def drift_per_hour(self, product: str) -> float | None:
        """Natural change of the reading of a product in an hour, if known."""
        water = self._coordinator.water.value
        if product == PRODUCT_ACID:
            if not self._trusted_level(MODEL_PH):
                return None
            return self.model.ph_drift(water) / 24.0
        if not self._trusted_level(MODEL_CHLORINE):
            return None
        return -self.model.chlorine_demand(water, self.accumulator_uv()) / 24.0

    def accumulator_uv(self) -> float | None:
        """Mean UV index of the day so far."""
        accumulator = self.accumulator
        if not accumulator.uv_seconds:
            return None
        return accumulator.uv_sum / accumulator.uv_seconds

    def _apply_to_chemistry(self) -> None:
        """The dosing loop uses what was learned only when the model acts."""
        coordinator = self._coordinator
        controller = coordinator.dosing.controller
        for product in PRODUCTS:
            if self.active:
                probe = PRODUCT_PROBE[product]
                controller.learned_mixing[product] = coordinator.probes.health[
                    probe
                ].learned_mixing_minutes()
                controller.drift_per_hour[product] = self.drift_per_hour(product)
            else:
                controller.learned_mixing[product] = None
                controller.drift_per_hour[product] = None

    def proposal(self, temperature: float | None) -> tuple[float, bool] | None:
        """Hours the model proposes for a water temperature, and if learned."""
        if temperature is None:
            return None
        return self.model.smart_hours(
            temperature, self._coordinator.filtration_settings
        )

    def hours_for_target(self, temperature: float | None) -> float | None:
        """Hours that replace the basic rule (None: the basic rule stands)."""
        if not self.active:
            return None
        proposal = self.proposal(temperature)
        if proposal is None or not proposal[1]:
            return None
        return proposal[0]

    def forecast_urgency(self, now: datetime) -> list[str]:
        """Reasons to filter now: an alarm is expected before the pump runs.

        Only when the model acts, the pump is stopped and hours of the day
        are still pending: the urgency then brings them forward.
        """
        coordinator = self._coordinator
        if not self.active or coordinator.pump_running is not False:
            return []
        if coordinator.filtered_hours >= coordinator.target.guaranteed:
            return []
        dosing = coordinator.dosing
        if not dosing.master:
            return []
        reasons: list[str] = []
        for product, reason in (
            (PRODUCT_ACID, FORECAST_PH),
            (PRODUCT_CHLORINE, FORECAST_ORP),
        ):
            if dosing.mode(product) != MODE_AUTO or not dosing.configured(product):
                continue
            if not coordinator.probes.trusted(PRODUCT_PROBE[product]):
                continue
            if dosing.capped(product):
                continue  # nothing would be dosed: nothing to bring forward
            per_hour = self.drift_per_hour(product)
            last = dosing.last_valid.get(product)
            if per_hour is None or last is None or now - last[1] > LAST_VALID_MAX_AGE:
                continue
            hours = (now - last[1]).total_seconds() / 3600.0 + FORECAST_URGENCY_HOURS
            expected = last[0] + per_hour * hours
            if product == PRODUCT_ACID:
                if expected >= float(self._options[CONF_PH_ALARM_HIGH]):
                    reasons.append(reason)
            elif expected <= float(self._options[CONF_ORP_ALARM_LOW]):
                reasons.append(reason)
        return reasons

    # --- forecast ----------------------------------------------------------
    def _request_forecast(self, now: datetime) -> None:
        entity_id = self._options.get(CONF_WEATHER_ENTITY)
        if not entity_id:
            return
        if (
            self._forecast_requested is not None
            and now - self._forecast_requested < FORECAST_INTERVAL
        ):
            return
        if not self._hass.is_running or self._hass.states.get(entity_id) is None:
            return  # just started: the weather entity is not loaded yet
        self._forecast_requested = now
        self._coordinator.config_entry.async_create_background_task(
            self._hass,
            self.async_fetch_forecast(),
            "poolwise weather forecast",
        )

    async def async_fetch_forecast(self) -> None:
        """Read the forecast of tomorrow from the weather entity."""
        entity_id = self._options.get(CONF_WEATHER_ENTITY)
        if not entity_id:
            return
        try:
            response = await self._hass.services.async_call(
                "weather",
                "get_forecasts",
                {"entity_id": entity_id, "type": "daily"},
                blocking=True,
                return_response=True,
            )
        except (HomeAssistantError, vol.Invalid) as err:
            _LOGGER.debug("No forecast from %s: %s", entity_id, err)
            return
        forecasts = ((response or {}).get(entity_id) or {}).get("forecast") or []
        tomorrow = dt_util.now().date() + timedelta(days=1)
        for item in forecasts:
            when = dt_util.parse_datetime(str(item.get("datetime", "")))
            if when is None or dt_util.as_local(when).date() != tomorrow:
                continue
            high, low = item.get("temperature"), item.get("templow")
            if not isinstance(high, (int, float)):
                continue
            air = (high + low) / 2 if isinstance(low, (int, float)) else high - 4.0
            uv = item.get("uv_index")
            self.forecast = {
                "day": tomorrow.isoformat(),
                "air": round(float(air), 1),
                "uv": float(uv) if isinstance(uv, (int, float)) else None,
                "at": dt_util.utcnow().isoformat(),
            }
            self._coordinator.async_update_listeners()
            return

    def _air_tomorrow(self) -> tuple[float, float | None, str] | None:
        """Air temperature and UV expected tomorrow, and where they come from."""
        forecast = self.forecast
        if forecast and forecast.get("at"):
            age = dt_util.utcnow() - datetime.fromisoformat(forecast["at"])
            tomorrow = (dt_util.now().date() + timedelta(days=1)).isoformat()
            if age <= FORECAST_MAX_AGE and forecast.get("day") == tomorrow:
                return float(forecast["air"]), forecast.get("uv"), "weather"
        accumulator = self.accumulator
        if accumulator.air_seconds >= 3600:
            # No forecast: tomorrow is taken to be like today.
            return (
                accumulator.air_sum / accumulator.air_seconds,
                self.accumulator_uv(),
                "today",
            )
        return None

    # --- weather in the forecast, first in shadow ----------------------------
    @property
    def environment_mode(self) -> str:
        """Whether the weather forecast is ignored, scored or used."""
        return self._coordinator.live.get(SETTING_ENVIRONMENT_MODE, ENVIRONMENT_SHADOW)

    def balance_forecast(self) -> float | None:
        """Water temperature tomorrow from an energy balance of the surface.

        Sun that the forecast expects on the surface heats the water; the
        difference with the air cools or warms it. It needs the forecast of
        the weather entity and the mean depth of the pool.
        """
        if self.environment_mode == ENVIRONMENT_OFF:
            return None
        coordinator = self._coordinator
        water = coordinator.water.value
        forecast = coordinator.environment.forecast_24h()
        depth = coordinator.geometry.mean_depth(coordinator.learned_volume.accepted)
        if water is None or coordinator.water_stale or not forecast or not depth:
            return None
        irradiation = forecast.get("irradiation")
        maximum = forecast.get("max_temperature")
        if irradiation is None or maximum is None:
            return None
        change = solar_heating(
            ABSORBED_SHARE * float(irradiation), depth
        ) + surface_exchange(float(maximum) - DAY_MEAN_BELOW_MAX - water, depth)
        change = min(max(change, -MAX_BALANCE_CHANGE), MAX_BALANCE_CHANGE)
        return round(water + change, 1)

    def mean_error(self, kind: str) -> float | None:
        """Mean error (°C) of a way of forecasting, None until it is scored."""
        scores = self.scores.get(kind) or []
        if len(scores) < ENVIRONMENT_MIN_SCORES:
            return None
        return round(sum(scores) / len(scores), 2)

    def balance_trusted(self) -> bool:
        """Whether the balance has proved better than the learned model."""
        balance, model = self.mean_error("balance"), self.mean_error("model")
        return balance is not None and (model is None or balance < model)

    def _keep_predictions(self, day: date) -> None:
        """Remember what is forecast for tomorrow, to score it when it comes."""
        forecast = self.water_forecast()
        if forecast is None:
            return
        tomorrow = (day + timedelta(days=1)).isoformat()
        kept: dict[str, float] = {"model": float(forecast["model"])}
        if forecast.get("balance") is not None:
            kept["balance"] = float(forecast["balance"])
        self.predictions[tomorrow] = kept
        for old in sorted(self.predictions)[:-3]:
            del self.predictions[old]

    def _score_predictions(self, sample: DaySample) -> None:
        """Compare the forecasts made for a day with what the water did."""
        predicted = self.predictions.pop(sample.day, None)
        if predicted is None or sample.water is None:
            return
        for kind, value in predicted.items():
            scores = self.scores.setdefault(kind, [])
            scores.append(round(abs(value - sample.water), 2))
            del scores[:-ENVIRONMENT_SCORES_KEPT]

    def water_forecast(self) -> dict[str, Any] | None:
        """Water temperature expected tomorrow."""
        coordinator = self._coordinator
        water = coordinator.water.value
        if water is None or coordinator.water_stale:
            return None
        tomorrow = self._air_tomorrow()
        if tomorrow is None:
            return None
        air, uv, source = tomorrow
        change = self.model.temperature_change(water, air, uv)
        model = round(water + change, 1)
        balance = self.balance_forecast()
        used = model
        if (
            balance is not None
            and self.environment_mode == ENVIRONMENT_ACTIVE
            and self.balance_trusted()
        ):
            used, source = balance, "environment"
        return {
            "temperature": used,
            "model": model,
            "balance": balance,
            "air": round(air, 1),
            "uv": uv,
            "source": source,
        }

    def tomorrow_hours(self) -> float | None:
        """Guaranteed hours expected tomorrow."""
        forecast = self.water_forecast()
        if forecast is None:
            return None
        settings = self._coordinator.filtration_settings
        if self._coordinator.away:
            return settings.away_hours
        hours = self._coordinator.hours
        if hours.manual:
            return hours.forced_hours
        if hours.acts:
            return hours.tomorrow_hours(forecast["temperature"])
        return basic_hours(forecast["temperature"], settings)[0]

    # --- history import ----------------------------------------------------
    @property
    def wants_history(self) -> bool:
        """Whether the history of the recorder is still to be imported."""
        return (
            bool(self._options.get(CONF_IMPORT_HISTORY)) and not self.history_imported
        )

    async def async_import_history(
        self, days: int = HISTORY_DAYS, models: Iterable[str] | None = None
    ) -> int:
        """Start the model from the long-term statistics of the recorder.

        With ``models`` only those are taught again (after forgetting them),
        and the days read do not count as new days of the model.
        """
        only = None if models is None else set(models)
        self.history_imported = True
        try:
            rows = await self._async_daily_statistics(days)
        except Exception:
            _LOGGER.exception("Could not read the history of the recorder")
            return 0
        samples = samples_from_history(rows)
        today = dt_util.now().date().isoformat()
        imported = 0
        for sample in samples:
            if sample.day >= today:
                continue
            acid, chlorine = self._responses(sample)
            learned = self.model.learn(
                sample,
                acid_response=acid,
                chlorine_response=chlorine,
                settings=self._coordinator.filtration_settings,
                filtration=False,
                only=only,
            )
            imported += 1 if learned.models else 0
        if only is None:
            # The days imported are not days lived by the model.
            self.model.imported_days += imported
            self.model.last_day = None
        if imported:
            _LOGGER.info("Imported %s days of history into the pool model", imported)
        await self._coordinator.async_save_now()
        self._coordinator.async_update_listeners()
        return imported

    async def _async_daily_statistics(self, days: int) -> dict[str, dict[str, float]]:
        """Daily means and volumes of the sources, by ISO day."""
        hass = self._hass
        if "recorder" not in hass.config.components:
            return {}
        from homeassistant.components.recorder import get_instance
        from homeassistant.components.recorder.statistics import (
            statistics_during_period,
        )

        options = self._options
        means = {
            "water": options.get(CONF_WATER_TEMPERATURE_SENSOR),
            "air": options.get(CONF_AIR_TEMPERATURE_SENSOR),
            "uv": options.get(CONF_UV_SENSOR),
            "ph": options.get(CONF_PH_SENSOR),
            "orp": options.get(CONF_ORP_SENSOR),
        }
        changes = {
            f"{product}_ml": options.get(COUNTER_KEYS[product]) for product in PRODUCTS
        }
        ids = {entity for entity in (*means.values(), *changes.values()) if entity}
        if not ids:
            return {}
        end = dt_util.start_of_local_day()
        start = end - timedelta(days=days)
        stats = await get_instance(hass).async_add_executor_job(
            statistics_during_period,
            hass,
            start,
            end,
            ids,
            "day",
            None,
            {"mean", "change"},
        )
        rows: dict[str, dict[str, float]] = {}
        for kind, sources in (("mean", means), ("change", changes)):
            for key, entity_id in sources.items():
                factor = self._volume_factor(entity_id) if kind == "change" else 1.0
                for item in stats.get(entity_id or "", []):
                    value = item.get(kind)
                    if value is None:
                        continue
                    day = dt_util.as_local(
                        dt_util.utc_from_timestamp(item["start"])
                    ).date()
                    rows.setdefault(day.isoformat(), {})[key] = max(
                        float(value) * factor, 0.0 if kind == "change" else -1e9
                    )
        # Without what was counted but never dosed.
        for product in PRODUCTS:
            key = f"{product}_ml"
            for day, volume in self.discarded[product].items():
                row = rows.get(day)
                if row is not None and key in row:
                    row[key] = max(row[key] - volume, 0.0)
        return rows

    def _volume_factor(self, entity_id: str | None) -> float:
        state = get_state(self._hass, entity_id)
        unit = state.attributes.get("unit_of_measurement") if state else None
        return 1000.0 if unit in ("L", "l") else 1.0

    # --- for the entities --------------------------------------------------
    def attributes(self) -> dict[str, Any]:
        """Confidence in each model and the learned parameters."""
        return {
            **self.model.levels(),
            **self.model.parameters(),
            "last_learned": self.last_learned,
        }
