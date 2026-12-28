"""Coordinator of PoolWise: reads the sources and keeps the models up to date."""

from __future__ import annotations

import asyncio
from dataclasses import asdict
from datetime import date, datetime, time, timedelta
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import Event, EventStateChangedData, HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.event import async_track_state_change_event
from homeassistant.helpers.start import async_at_started
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator
from homeassistant.util import dt as dt_util

from .boost import RUN_ID as BOOST_RUN_ID, BoostManager
from .calibration import CalibrationAssistant
from .care import (
    GATE_NO_TEST,
    GATE_NO_VOLUME,
    MANUAL_ALKALINITY_INCREASER,
    MANUAL_PH_INCREASER,
    CareManager,
)
from .cleaning import CleaningAssistant
from .const import (
    CAPACITY_KEYS,
    CAPACITY_UNIT_KEYS,
    CONF_ACID_CONCENTRATION,
    CONF_ACID_DENSITY,
    CONF_ACID_PRODUCT_CONFIRMED,
    CONF_ACID_RULE_PH,
    CONF_ACID_RULE_VOLUME,
    CONF_ACID_RULE_WATER,
    CONF_ACID_TYPE,
    CONF_AWAY_HOURS,
    CONF_BIG_CORRECTION_SHARE,
    CONF_BOTTLE_LOW_DAYS,
    CONF_BOTTLE_LOW_MIN_HISTORY,
    CONF_BOTTLE_LOW_PERCENT,
    CONF_CHEMISTRY_URGENCY_GRID,
    CONF_CHEMISTRY_URGENCY_MAX_HOURS,
    CONF_CHLORINE_CONCENTRATION,
    CONF_CHLORINE_DENSITY,
    CONF_CHLORINE_MAX_FREE,
    CONF_CHLORINE_MAX_PH,
    CONF_CHLORINE_TEST_DAYS,
    CONF_CHLORINE_TYPE,
    CONF_DAY_START,
    CONF_DEADLINE,
    CONF_DIVISOR,
    CONF_FALLBACK_HOURS,
    CONF_FREE_CHLORINE_MAX_AGE,
    CONF_FREE_CHLORINE_TARGET,
    CONF_MANAGE_SWITCH,
    CONF_MAX_HOURS,
    CONF_MIN_HOURS,
    CONF_MIN_TURNOVERS,
    CONF_NOTICE_GRACE_MINUTES,
    CONF_NOTICE_MAX_PER_HOUR,
    CONF_NOTICE_REMINDER_HOURS,
    CONF_NOTICE_STABLE_MINUTES,
    CONF_NOTIFY_SERVICE,
    CONF_OCCUPANCY_ENTITY,
    CONF_ORP_BAND_LOW,
    CONF_PH_INCREASER_TYPE,
    CONF_PH_SETPOINT,
    CONF_POOL_DEEP_PERCENT,
    CONF_POOL_DEPTH_MAX,
    CONF_POOL_DEPTH_MIN,
    CONF_POOL_DIAMETER,
    CONF_POOL_EXTRA_SURFACE,
    CONF_POOL_LENGTH,
    CONF_POOL_PROFILE,
    CONF_POOL_SHALLOW_PERCENT,
    CONF_POOL_SHAPE,
    CONF_POOL_STEPS_DEPTH,
    CONF_POOL_STEPS_RADIUS,
    CONF_POOL_STEPS_SURFACE,
    CONF_POOL_SURFACE,
    CONF_POOL_VOLUME,
    CONF_POOL_WIDTH,
    CONF_PUMP_FLOW,
    CONF_PUMP_POWER_THRESHOLD,
    CONF_PUMP_RUNNING_ENTITY,
    CONF_PUMP_SWITCH,
    CONF_RECALC_DELTA,
    CONF_SMART_MIN_SHARE,
    CONF_SOLAR_EXTRA_HOURS,
    CONF_TEMPERATURE_MAX_AGE,
    CONF_TEMPERATURE_MIN_RUN,
    CONF_VERY_BAD_ORP,
    CONF_VERY_BAD_PH,
    CONF_WATER_TEMPERATURE_SENSOR,
    CONF_WINTER_HOURS,
    CONF_WINTER_TEMPERATURE,
    COUNTER_KEYS,
    DEFAULT_PARAMETERS,
    DEFAULT_SETTINGS,
    DOMAIN,
    DOSE_FACTOR_KEYS,
    FLOW_OFFSET_MANUAL_KEYS,
    FLOW_OFFSET_MODE_KEYS,
    INITIAL_CONSUMED_KEYS,
    ISSUE_ACID_PRODUCT,
    ISSUE_AEMET_KEY_EXPIRED,
    ISSUE_AEMET_KEY_REJECTED,
    ISSUE_GEOMETRY,
    ISSUE_LEARNED_RATIO,
    ISSUE_LEARNED_VOLUME,
    LEARNED_ACID_RESPONSE,
    LEARNED_CHLORINE,
    LEARNED_CHLORINE_RESPONSE,
    LEARNED_PH,
    MAX_FLOW_RATE_KEYS,
    PROBE_INSTALLED_KEYS,
    PROBE_PH,
    PROBE_TYPE_KEYS,
    PROBES,
    PRODUCT_ACID,
    PRODUCT_CHLORINE,
    PRODUCT_PROBE,
    PRODUCTS,
    PUMP_STATE_KEYS,
    SCALE_KEYS,
    SCALE_TARE_KEYS,
    STATUS_BOOST,
    STATUS_DONE,
    STATUS_GUARANTEED_DONE,
    STATUS_PENDING,
    STATUS_RUNNING,
    UPDATE_INTERVAL_SECONDS,
)
from .cost import CostManager
from .dose_learning import DoseLearning
from .dosing import DosingManager
from .environment import EnvironmentManager
from .episodes import EpisodeManager
from .flow_offset import FlowOffsetManager
from .hours import HoursManager
from .inputs import (
    read_bool,
    read_pump_running,
    read_temperature,
    read_volume_ml,
)
from .kit_photo import KitPhotoManager
from .lifecycle import CHECK_KIT
from .messages import number, refusal_reason, request_reason, text
from .mixing_hold import MixingHold
from .model.acid import (
    DEFAULT_CYANURIC_ACID,
    DEFAULT_TOTAL_ALKALINITY,
    AcidProduct,
    dose_for,
    volume_from_response,
)
from .model.bottles import REASON_DAYS, Bottle, FlowRate
from .model.calibration import increaser_unit
from .model.chemistry import (
    ASSESSMENT_EFFECTIVE,
    MIXING_STATUSES,
    MODE_AUTO,
    ORIGIN_AUTO,
    ORIGIN_LOGGED,
    ORIGIN_MANUAL,
    STATUS_AWAITING_CHECK,
    STATUS_CHLORINE_CAP,
    STATUS_DOSE_REQUESTED,
    STATUS_LOW_CONFIDENCE,
    STATUS_WOULD_DOSE,
)
from .model.correction import Correction
from .model.energy_policy import very_bad
from .model.filtration import (
    REASON_AUTOMATIC,
    REASON_MANUAL,
    REASON_RAIN,
    REASON_WEATHER,
    DailyTarget,
    FiltrationSettings,
    RuntimeCounter,
    WaterTemperature,
    deadline_datetime,
    filtration_day,
)
from .model.geometry import PROFILE_SLOPE, PoolGeometry
from .model.manual_products import MANUAL_GRANULAR, MANUAL_PRODUCTS
from .model.pool import MODEL_FILTRATION, MODELS as POOL_MODELS
from .model.probes import (
    CONFIDENCE_LOW,
    CONFIDENCE_MEDIUM,
    PROBE_ORP,
    UNRELIABLE_VALIDATING,
)
from .model.products import (
    ACID_DEFAULTS,
    CHLORINE_HYPOCHLORITE,
    UNIT_L,
    ChlorineProduct,
    ageing_factor,
    bottle_litres,
    to_kg,
    to_ml,
)
from .model.volume import LearnedVolume
from .notifier import NoticeSettings, Notifier
from .probe_health import ProbeManager
from .pump_link import PumpLink
from .smart import SmartManager
from .storage import PoolWiseStore, StoredData
from .suction import SuctionManager
from .tasks import TaskManager
from .weather_sources import KEY_EXPIRED, KEY_REJECTED

_LOGGER = logging.getLogger(__name__)

type PoolWiseConfigEntry = ConfigEntry[PoolWiseCoordinator]


def entry_settings(entry: ConfigEntry) -> dict[str, Any]:
    """Options of an entry over the defaults."""
    return {**DEFAULT_PARAMETERS, **entry.data, **entry.options}


REFERENCE_TOTAL_ALKALINITY = "total_alkalinity"
REFERENCE_CYANURIC_ACID = "cyanuric_acid"

REASON_NO_VOLUME = "no_volume"
REASON_NO_PH = "no_ph"
REASON_NO_FREE_CHLORINE = "no_free_chlorine"
REASON_PROBE_NOT_TRUSTED = "probe_not_trusted"
REFERENCE_FREE_CHLORINE = "free_chlorine"
AGED_WARNING = 0.9  # a bottle below this share of its strength is "aged"


def _optional(value: Any) -> float | None:
    return float(value) if value not in (None, "") else None


def _rounded(value: float | None, digits: int) -> float | None:
    return None if value is None else round(value, digits)


def geometry_from_options(options: dict[str, Any]) -> PoolGeometry:
    """The pool as the user described it in the options."""
    return PoolGeometry(
        shape=options.get(CONF_POOL_SHAPE),
        length=_optional(options.get(CONF_POOL_LENGTH)),
        width=_optional(options.get(CONF_POOL_WIDTH)),
        diameter=_optional(options.get(CONF_POOL_DIAMETER)),
        surface=_optional(options.get(CONF_POOL_SURFACE)),
        depth_min=_optional(options.get(CONF_POOL_DEPTH_MIN)),
        depth_max=_optional(options.get(CONF_POOL_DEPTH_MAX)),
        profile=options.get(CONF_POOL_PROFILE) or PROFILE_SLOPE,
        shallow_percent=_optional(options.get(CONF_POOL_SHALLOW_PERCENT)) or 0.0,
        deep_percent=_optional(options.get(CONF_POOL_DEEP_PERCENT)) or 0.0,
        steps_radius=_optional(options.get(CONF_POOL_STEPS_RADIUS)),
        steps_surface=_optional(options.get(CONF_POOL_STEPS_SURFACE)),
        steps_depth=_optional(options.get(CONF_POOL_STEPS_DEPTH)),
        extra_surface=_optional(options.get(CONF_POOL_EXTRA_SURFACE)),
        manual_volume=_optional(options.get(CONF_POOL_VOLUME)),
        pump_flow=_optional(options.get(CONF_PUMP_FLOW)),
    )


def acid_product_from_options(options: dict[str, Any]) -> AcidProduct:
    """The pH-minus product set in the options."""
    return AcidProduct(
        acid_type=options.get(CONF_ACID_TYPE) or "hydrochloric",
        concentration=_optional(options.get(CONF_ACID_CONCENTRATION)),
        density=_optional(options.get(CONF_ACID_DENSITY)),
        rule_volume=_optional(options.get(CONF_ACID_RULE_VOLUME)),
        rule_ph=_optional(options.get(CONF_ACID_RULE_PH)),
        rule_water=_optional(options.get(CONF_ACID_RULE_WATER)),
        factor=_optional(options.get(DOSE_FACTOR_KEYS[PRODUCT_ACID])) or 1.0,
    )


def chlorine_product_from_options(options: dict[str, Any]) -> ChlorineProduct:
    """The chlorine product set in the options."""
    return ChlorineProduct(
        chlorine_type=options.get(CONF_CHLORINE_TYPE) or CHLORINE_HYPOCHLORITE,
        concentration=_optional(options.get(CONF_CHLORINE_CONCENTRATION)),
        density=_optional(options.get(CONF_CHLORINE_DENSITY)),
        factor=_optional(options.get(DOSE_FACTOR_KEYS[PRODUCT_CHLORINE])) or 1.0,
    )


def product_density(options: dict[str, Any], product: str) -> float | None:
    """Density of a product in g/mL: the configured one, else the typical.

    None for a dry product, which is counted in grams.
    """
    if product == PRODUCT_ACID:
        acid = acid_product_from_options(options)
        if acid.dry:
            return None
        return acid.density or ACID_DEFAULTS[acid.acid_type]["density"]
    return chlorine_product_from_options(options).mass_density


def capacity_ml(options: dict[str, Any], product: str) -> float:
    """Capacity of a bottle in mL, from its size in kg or in L."""
    litres = bottle_litres(
        float(options[CAPACITY_KEYS[product]]),
        str(options.get(CAPACITY_UNIT_KEYS[product]) or UNIT_L),
        product_density(options, product),
    )
    return litres * 1000.0


def _parse_time(value: Any, default: str) -> time:
    parsed = dt_util.parse_time(str(value)) if value else None
    return parsed or dt_util.parse_time(default) or time(0, 0)


class PoolWiseCoordinator(DataUpdateCoordinator[None]):
    """Keep the state of one pool."""

    config_entry: PoolWiseConfigEntry

    def __init__(self, hass: HomeAssistant, entry: PoolWiseConfigEntry) -> None:
        """Initialise."""
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=timedelta(seconds=UPDATE_INTERVAL_SECONDS),
        )
        self.sw_version: str | None = None
        self.options: dict[str, Any] = entry_settings(entry)
        self.live: dict[str, Any] = dict(DEFAULT_SETTINGS)
        self.store = PoolWiseStore(hass, entry.entry_id)
        self.notifier = Notifier(
            hass,
            entry.entry_id,
            self.options.get(CONF_NOTIFY_SERVICE),
            NoticeSettings(
                reminder=timedelta(
                    hours=float(self.options[CONF_NOTICE_REMINDER_HOURS])
                ),
                stable=timedelta(
                    minutes=float(self.options[CONF_NOTICE_STABLE_MINUTES])
                ),
                per_hour=int(self.options[CONF_NOTICE_MAX_PER_HOUR]),
                grace=timedelta(minutes=float(self.options[CONF_NOTICE_GRACE_MINUTES])),
            ),
            self._notices_changed,
        )

        self.filtration_settings = FiltrationSettings(
            divisor=float(self.options[CONF_DIVISOR]),
            min_hours=float(self.options[CONF_MIN_HOURS]),
            max_hours=float(self.options[CONF_MAX_HOURS]),
            winter_temperature=float(self.options[CONF_WINTER_TEMPERATURE]),
            winter_hours=float(self.options[CONF_WINTER_HOURS]),
            solar_extra_hours=float(self.options[CONF_SOLAR_EXTRA_HOURS]),
            fallback_hours=float(self.options[CONF_FALLBACK_HOURS]),
            away_hours=float(self.options[CONF_AWAY_HOURS]),
            recalc_delta=float(self.options[CONF_RECALC_DELTA]),
            smart_min_share=float(self.options[CONF_SMART_MIN_SHARE]) / 100.0,
            chemistry_max_extra_hours=float(
                self.options[CONF_CHEMISTRY_URGENCY_MAX_HOURS]
            ),
            chemistry_grid=bool(self.options[CONF_CHEMISTRY_URGENCY_GRID]),
        )
        self.day_start: time = _parse_time(
            self.options.get(CONF_DAY_START), DEFAULT_PARAMETERS[CONF_DAY_START]
        )
        self.deadline_time: time = _parse_time(
            self.options.get(CONF_DEADLINE), DEFAULT_PARAMETERS[CONF_DEADLINE]
        )

        self.water = WaterTemperature()
        self.target = DailyTarget()
        self.runtime = RuntimeCounter()
        self.bottles: dict[str, Bottle] = {
            product: Bottle(capacity_ml=self._capacity_ml(product))
            for product in PRODUCTS
        }
        self.flow_rates: dict[str, FlowRate] = {p: FlowRate() for p in PRODUCTS}
        # Time each peristaltic pump has run since its counter last moved.
        self._pump_seconds: dict[str, float | None] = dict.fromkeys(PRODUCTS, 0.0)
        self._pump_seen: dict[str, tuple[datetime, bool | None]] = {}
        self.geometry = geometry_from_options(self.options)
        self.acid_product = acid_product_from_options(self.options)
        self.chlorine_product = chlorine_product_from_options(self.options)
        self.learned_volume = LearnedVolume()
        # The session with the energy coordinator, if there is one: the
        # boost, the doses and the safety stop go through it.
        self.link = PumpLink(hass, self)
        self.boost = BoostManager(
            hass,
            self,
            self.options.get(CONF_PUMP_SWITCH),
            self.options.get(CONF_MANAGE_SWITCH),
        )

        self.flow_offset = FlowOffsetManager(hass, self)
        self.dosing = DosingManager(hass, self)
        self.calibration = CalibrationAssistant(hass, self)
        self.probes = ProbeManager(hass, self)
        self.environment = EnvironmentManager(hass, self)
        self.smart = SmartManager(hass, self)
        self.learning = DoseLearning(hass, self)
        self.dosing.controller.sizer = self.learning.sizer
        self.care = CareManager(hass, self)
        self.mixing = MixingHold(hass, self)
        self.episodes = EpisodeManager(hass, self)
        self.cleaning = CleaningAssistant(hass, self)
        self.suction = SuctionManager(hass, self)
        self.hours = HoursManager(hass, self)
        self.cost = CostManager(hass, self)
        self.tasks = TaskManager(hass, self)
        self.notifier.still_true = self._notice_stands
        self.kit_photo = KitPhotoManager(hass, self)
        self._evaluating = False
        self._soon: asyncio.Handle | None = None

        self.pump_running: bool | None = None
        self.pump_running_since: datetime | None = None
        self.away = False
        self.deadline: datetime | None = None
        self.urgency = False
        self.urgency_reasons: list[str] = []
        self.corrections: dict[str, Correction] = {}
        self.chemistry_hours_needed = 0.0
        self._loaded = False

    # --- settings ----------------------------------------------------------
    def _capacity_ml(self, product: str) -> float:
        return capacity_ml(self.options, product)

    def density(self, product: str) -> float | None:
        """Density of a product in g/mL (None: a dry one, counted in grams)."""
        return product_density(self.options, product)

    def amount_ml(self, product: str, amount: float, unit: str) -> float:
        """An amount of a product given in mL, L or kg, as mL."""
        return to_ml(amount, unit, self.density(product))

    @property
    def pump_running_entity(self) -> str | None:
        """Entity that tells whether the pump runs (the switch by default)."""
        return self.options.get(CONF_PUMP_RUNNING_ENTITY) or self.options.get(
            CONF_PUMP_SWITCH
        )

    def read_pump_running(self) -> bool | None:
        """Whether the pump runs, read now: the one source of the interlock,
        of the loop and of the "pump running" sensor."""
        return read_pump_running(
            self.hass,
            self.pump_running_entity,
            self.options.get(CONF_PUMP_SWITCH),
            float(self.options[CONF_PUMP_POWER_THRESHOLD]),
        )

    def set_live(self, key: str, value: Any) -> None:
        """Change a setting kept in the store (numbers, selects, switches)."""
        self.live[key] = value
        self._schedule_save()
        self.async_evaluate()

    # --- persistence -------------------------------------------------------
    async def async_load(self) -> None:
        """Restore the saved state; a new entry starts from the migration values."""
        data = await self.store.async_load()
        if data:
            self._restore(data)
        else:
            today = dt_util.now().date()
            for product in PRODUCTS:
                initial = float(self.options.get(INITIAL_CONSUMED_KEYS[product]) or 0)
                self.bottles[product].replace(today, initial)
                self.bottles[product].replaced_on = None
            self.probes.load(None)
        self._loaded = True
        await self.boost.async_resume()

    def _restore(self, data: StoredData) -> None:
        self.live.update(data.get("settings", {}))
        self.water = WaterTemperature.from_dict(data.get("water"))
        self.target = DailyTarget.from_dict(data.get("target"))
        if data.get("target_settings") != self._target_settings():
            # The rules changed in the options: work the hours out again.
            self.target.day = None
        self.runtime = RuntimeCounter.from_dict(data.get("runtime"))
        bottles = data.get("bottles", {})
        for product in PRODUCTS:
            self.bottles[product] = Bottle.from_dict(
                bottles.get(product), self._capacity_ml(product)
            )
        flow_rates = data.get("flow_rates", {})
        for product in PRODUCTS:
            self.flow_rates[product] = FlowRate.from_dict(flow_rates.get(product))
        self.learned_volume = LearnedVolume.from_dict(data.get("learned_volume"))
        if data.get("geometry") != self.geometry.signature():
            # The measures changed: the choice made about the learned volume
            # was about the old ones.
            self.learned_volume.accepted = None
            self.learned_volume.ignored = None
        self.environment.load(data.get("environment"))
        self.boost.load(data.get("boost"))
        self.dosing.load(data.get("dosing"))
        self.flow_offset.load(data.get("flow_offset"))
        self.notifier.load(data.get("notices"))
        self.probes.load(data.get("probes"))
        self.smart.load(data.get("smart"))
        self.learning.load(data.get("dose_learning"))
        self.care.load(data.get("care"))
        self.care.migrate_chlorine(data.get("care"))
        self.mixing.load(data.get("mixing_hold"))
        self.calibration.restore_safety()
        self.episodes.load(data.get("episodes"))
        self.episodes.restore_safety()
        self.cleaning.load(data.get("cleaning"))
        self.suction.load(data.get("suction"))
        self.cleaning.restore_safety()
        self.hours.load(data.get("hours"))
        self.cost.load(data.get("cost"))
        self.tasks.load(data.get("tasks"))
        self.kit_photo.load(data.get("kit_photo"))

    def _data_to_save(self) -> StoredData:
        return {
            "settings": dict(self.live),
            "water": self.water.as_dict(),
            "target": self.target.as_dict(),
            "target_settings": self._target_settings(),
            "runtime": self.runtime.as_dict(),
            "bottles": {p: self.bottles[p].as_dict() for p in PRODUCTS},
            "flow_rates": {p: self.flow_rates[p].as_dict() for p in PRODUCTS},
            "learned_volume": self.learned_volume.as_dict(),
            "geometry": self.geometry.signature(),
            "environment": self.environment.as_dict(),
            "boost": self.boost.as_dict(),
            "dosing": self.dosing.as_dict(),
            "flow_offset": self.flow_offset.as_dict(),
            "notices": self.notifier.as_dict(),
            "probes": self.probes.as_dict(),
            "smart": self.smart.as_dict(),
            "dose_learning": self.learning.as_dict(),
            "care": self.care.as_dict(),
            "mixing_hold": self.mixing.as_dict(),
            "episodes": self.episodes.as_dict(),
            "cleaning": self.cleaning.as_dict(),
            "suction": self.suction.as_dict(),
            "hours": self.hours.as_dict(),
            "cost": self.cost.as_dict(),
            "tasks": self.tasks.as_dict(),
            "kit_photo": self.kit_photo.as_dict(),
        }

    def _target_settings(self) -> dict[str, Any]:
        """The rules the frozen hours were worked out with."""
        return {
            **asdict(self.filtration_settings),
            **asdict(self.hours.weather_settings),
            **asdict(self.hours.quality_settings),
            "day_start": str(self.day_start),
            "min_turnovers": float(self.options[CONF_MIN_TURNOVERS]),
        }

    def _schedule_save(self) -> None:
        self.store.async_schedule_save(self._data_to_save)

    @callback
    def _notices_changed(self) -> None:
        """A notice was sent, or kept for the summary: remembered and shown."""
        self._schedule_save()
        self.async_update_listeners()

    @callback
    def async_schedule_save(self) -> None:
        """Save soon: something worth keeping changed."""
        self._schedule_save()

    async def async_save_now(self) -> None:
        """Save immediately (boost changes, unload)."""
        await self.store.async_save(self._data_to_save())

    # --- listeners ---------------------------------------------------------
    @callback
    def async_start_listeners(self) -> None:
        """Re-evaluate as soon as a source changes."""
        # The interlock listens first: it must act before anything else.
        self.dosing.async_start()
        # A probe corrected for the flow that never learned: from the history.
        self.config_entry.async_on_unload(
            async_at_started(self.hass, self._seed_flow_offset)
        )
        self.probes.async_start()
        self.link.async_start()
        self.suction.async_start()
        self.config_entry.async_on_unload(self._cancel_soon)
        self.config_entry.async_on_unload(self.suction.async_shutdown)
        entities = {
            self.pump_running_entity,
            self.options.get(CONF_PUMP_SWITCH),
            self.options.get(CONF_WATER_TEMPERATURE_SENSOR),
            self.options.get(CONF_OCCUPANCY_ENTITY),
            *(self.options.get(COUNTER_KEYS[p]) for p in PRODUCTS),
        }
        entities.discard(None)
        if entities:
            self.config_entry.async_on_unload(
                async_track_state_change_event(
                    self.hass, list(entities), self._handle_source_event
                )
            )
        self.config_entry.async_on_unload(self.boost.async_shutdown)
        self.config_entry.async_on_unload(self.calibration.async_shutdown)
        self.config_entry.async_on_unload(self.cleaning.async_shutdown)
        self.config_entry.async_on_unload(self.notifier.async_close)
        self.config_entry.async_on_unload(self.kit_photo.async_shutdown)

    @callback
    def async_notice_delivered(self) -> None:
        """A notice that was waiting has been delivered: keep and show it."""
        self._schedule_save()
        self.async_update_listeners()

    @callback
    def _handle_source_event(self, _event: Event[EventStateChangedData]) -> None:
        self.async_evaluate()

    @callback
    def _seed_flow_offset(self, _hass: HomeAssistant) -> None:
        self.flow_offset.async_seed_missing()

    # --- evaluation --------------------------------------------------------
    async def _async_update_data(self) -> None:
        self._evaluate(dt_util.utcnow())

    @callback
    def async_evaluate(self) -> None:
        """Evaluate now and tell the entities."""
        if not self._loaded:
            return
        if self._evaluating:
            # Asked for from inside an evaluation (an answer of the energy
            # coordinator that arrived at once): right after this one.
            self.async_evaluate_soon()
            return
        self._evaluate(dt_util.utcnow())
        self.async_update_listeners()

    @callback
    def async_evaluate_soon(self) -> None:
        """Evaluate at the next turn of the loop, never nested in another."""
        if self._soon is None:
            self._soon = self.hass.loop.call_soon(self._evaluate_later)

    @callback
    def _evaluate_later(self) -> None:
        self._soon = None
        self.async_evaluate()

    @callback
    def _cancel_soon(self) -> None:
        if self._soon is not None:
            self._soon.cancel()
            self._soon = None

    def _evaluate(self, now: datetime) -> None:
        if self._evaluating:
            self.async_evaluate_soon()
            return
        self._evaluating = True
        try:
            self._evaluate_step(now)
        finally:
            self._evaluating = False

    def _evaluate_step(self, now: datetime) -> None:
        local = dt_util.as_local(now)
        day = filtration_day(local, self.day_start)
        self._update_pump(now)
        self.runtime.update(now, day, self.pump_running is True)
        self.cost.evaluate(now)
        self._update_water(now)
        self._update_bottles(now, local.date())
        self.dosing.evaluate(now, local.date())
        self.probes.evaluate(now, local.date())
        self.environment.evaluate(now, day)
        self.learning.evaluate(now)
        self.smart.evaluate(now, day)
        self.care.evaluate(now, local.date())
        self.suction.evaluate(now)
        self.episodes.evaluate(now, day)
        self.cleaning.evaluate(now)
        self._update_target(now, day, local)
        self._update_urgency(now)
        # Before the link drops the holds whose time is over: this one is
        # released by name when the mixing ends.
        self.mixing.evaluate(now)
        self.link.evaluate(now)
        self.boost.check_link(now)
        self.tasks.evaluate(now, local.date())
        self._update_issues()
        self._schedule_save()

    @callback
    def async_read_counters(self, now: datetime) -> None:
        """Read the counters of the controller now (a dose just ended)."""
        self._update_bottles(now, dt_util.as_local(now).date())

    def dosing_confidence(self) -> dict[str, str]:
        """Confidence in the probe of each product, for the doses PoolWise
        works out by itself.

        Nothing is worked out from a probe that is decalibrated, of low
        confidence or overdue for calibration, whatever the user has
        acknowledged: it counts as low.
        """
        confidences = self.probes.confidences()
        for product, probe in PRODUCT_PROBE.items():
            if self.probes.unreliable(probe) is not None:
                confidences[product] = CONFIDENCE_LOW
            if self.flow_offset.problem(probe) is not None:
                # What the probe reads more with flow is not known well
                # enough to correct it: its reading is not the pH of the pool.
                confidences[product] = CONFIDENCE_LOW
        return confidences

    def dosing_pause(self) -> str | None:
        """Why nothing is dosed now whatever the readings say; None: it is.

        While the pool is being cleaned, and while it rains hard (the rain
        dilutes the water and the readings are passing ones).
        """
        return self.cleaning.dosing_pause() or self.episodes.dosing_pause()

    def probe_confidence(self) -> dict[str, str]:
        """Confidence in the probe of each product, for a dose asked by hand.

        A probe that lost its calibration refuses a dose of a given volume;
        once the user has acknowledged the warning it is given again, as
        with a probe of medium confidence. The volume is then the user's:
        PoolWise never works one out from such a probe.
        """
        confidences = self.probes.confidences()
        for product, probe in PRODUCT_PROBE.items():
            if confidences.get(product) == CONFIDENCE_LOW and self.care.acknowledged(
                probe
            ):
                confidences[product] = CONFIDENCE_MEDIUM
        return confidences

    def water_very_bad(self) -> bool:
        """Whether the water is bad enough for the pump to run on the grid."""
        orp_limit = self.options.get(CONF_VERY_BAD_ORP)
        if orp_limit is None:
            orp_limit = self.options[CONF_ORP_BAND_LOW]
        return very_bad(
            self.care.reading(PRODUCT_ACID),
            self.care.reading(PRODUCT_CHLORINE),
            float(self.options[CONF_VERY_BAD_PH]),
            float(orp_limit),
        )

    @property
    def summer(self) -> bool:
        """The water is above the winter threshold of the filtration rule."""
        water = self.water.value
        return (
            water is not None and water >= self.filtration_settings.winter_temperature
        )

    @callback
    def on_run_over(self, run_id: str, status: str, reason: str | None) -> None:
        """The energy coordinator refused or ended a run PoolWise asked for."""
        if run_id == BOOST_RUN_ID:
            self.boost.on_run_over(status, reason)

    def turnover_floor(self) -> float:
        """Hours a day the water needs for the turnovers wanted; 0: unknown."""
        turnover = self.geometry.turnover_hours(self.learned_volume.accepted)
        wanted = float(self.options[CONF_MIN_TURNOVERS])
        if turnover is None or wanted <= 0:
            return 0.0
        return turnover * wanted

    def scale_remaining_ml(self, product: str) -> float | None:
        """What is left in a bottle that sits on a scale with a known tare."""
        tare = self.options.get(SCALE_TARE_KEYS[product])
        density = self.density(product)
        if tare is None or not density or not self.options.get(SCALE_KEYS[product]):
            return None
        weight = self.dosing.scale(product)
        if weight is None:
            return None
        return max(weight - float(tare), 0.0) / density

    def probes_verifying(self) -> dict[str, bool]:
        """Products whose probe is out of the water for a guided check."""
        return {
            product: self.probes.verifying(probe)
            for product, probe in PRODUCT_PROBE.items()
        }

    def _update_urgency(self, now: datetime) -> None:
        reasons = self.dosing.circulation_reasons(now)
        circulation = bool(reasons)
        # A correction that does not fit in the hours of the day asks for
        # more of them at once, so that whoever plans the pump knows in time.
        self.corrections = self.dosing.corrections(now)
        needed = 0.0
        for product, correction in self.corrections.items():
            if correction.fits:
                continue
            needed = max(needed, correction.extra_hours)
            reasons.append(f"{product}_capacity")
        self.chemistry_hours_needed = needed
        reasons.extend(self._forecast_urgency(now))
        if self.care.rain_heavy:
            reasons.append("rain")
        self.urgency_reasons = reasons
        self.urgency = bool(reasons)
        # Only what still fits before the deadline is guaranteed; the rest
        # goes to the maximum hours.
        hours_left = (
            (self.deadline - now).total_seconds() / 3600.0
            if self.deadline is not None
            else None
        )
        if self.target.manual and not self.hours.quality_extras:
            return  # forced hours with no extras: only frost and safety add
        if needed > 0:
            self.target.request_chemistry(
                needed, self.filtration_settings, self.filtered_hours, hours_left
            )
        if circulation:
            self.target.request_circulation(
                self.filtered_hours, self.filtration_settings, hours_left
            )

    def urgency_attributes(self) -> dict[str, Any]:
        """Why the filtration is urgent and the extra hours it asks for."""
        settings = self.filtration_settings
        return {
            "reasons": list(self.urgency_reasons),
            "extra_hours_needed": self.chemistry_hours_needed,
            "extra_hours": min(
                self.target.chemistry_extra, settings.chemistry_max_extra_hours
            ),
            "extra_hours_guaranteed": self.target.chemistry_guaranteed,
            "extra_hours_to_maximum": self.target.chemistry_to_maximum,
            "extra_hours_maximum": settings.chemistry_max_extra_hours,
            "extra_hours_from_grid": settings.chemistry_grid,
            "corrections": {
                product: {
                    **correction.as_dict(),
                    "slow": correction.slow,
                    "waiting_for_reading": correction.waiting,
                    "manual_dose_ml": self.manual_dose_for(product, correction),
                }
                for product, correction in self.corrections.items()
            },
        }

    def manual_dose_for(self, product: str, correction: Correction) -> float | None:
        """Manual dose worth giving when the loop alone would take too long.

        Half of what is missing, as the suggested acid dose does: the rest
        once the first half has mixed and the reading has been taken again.
        Nothing (0) while a dose is still to be measured: what it did is not
        known yet. None when the loop needs no help.
        """
        if correction.waiting:
            return 0.0
        if not correction.slow:
            return None
        if product == PRODUCT_ACID:
            add_now = self.suggested_acid().get("add_now")
            if add_now:
                return float(add_now)
        return float(round(correction.needed_ml / 2.0, -1))

    def _explain_slow(self, product: str) -> str | None:
        """Warn that a correction will take days at the rate of the loop."""
        correction = self.corrections.get(product)
        if correction is None:
            return None
        hass = self.hass
        if correction.waiting:
            # Somebody already helped the loop (or it dosed itself): no
            # other manual dose before the reading after the mix. Said when
            # the loop alone would have been slow, or a dose over its own
            # size was given.
            biggest = self.dosing.controller.settings[product].max_dose
            if not correction.slow and correction.mixing_ml <= biggest:
                return None
            return text(
                hass,
                "chem_slow_wait",
                product=text(hass, f"product_{product}"),
                dosed=number(hass, correction.today_ml, 0),
                mixing=number(hass, correction.mixing_ml, 0),
            )
        if not correction.slow:
            return None
        probe = PRODUCT_PROBE[product]
        settings = self.dosing.controller.settings[product]
        return text(
            hass,
            "chem_slow" if correction.days is not None else "chem_slow_never",
            probe=text(hass, f"probe_{probe}"),
            product=text(hass, f"product_{product}"),
            setpoint=number(hass, settings.setpoint, 2 if probe == PROBE_PH else 0),
            days=number(hass, correction.days or 0.0, 0),
            daily=number(hass, correction.daily_ml, 0),
            volume=number(hass, self.manual_dose_for(product, correction) or 0.0, 0),
        )

    def _forecast_urgency(self, now: datetime) -> list[str]:
        """Urgency because the model expects the chemistry to leave its range."""
        return self.smart.forecast_urgency(now)

    def _update_pump(self, now: datetime) -> None:
        running = self.read_pump_running()
        if running is True:
            if self.pump_running is not True or self.pump_running_since is None:
                self.pump_running_since = now
        else:
            self.pump_running_since = None
        self.pump_running = running

    def _update_water(self, now: datetime) -> None:
        reading = read_temperature(
            self.hass, self.options.get(CONF_WATER_TEMPERATURE_SENSOR)
        )
        self.water.update(
            now,
            reading,
            self.pump_running_since,
            timedelta(minutes=float(self.options[CONF_TEMPERATURE_MIN_RUN])),
        )

    @property
    def water_stale(self) -> bool:
        """Whether the last valid water temperature is too old to be used."""
        return self.water.is_stale(
            dt_util.utcnow(),
            timedelta(hours=float(self.options[CONF_TEMPERATURE_MAX_AGE])),
        )

    def _pump_time(self, product: str, now: datetime) -> float | None:
        """Seconds the peristaltic pump has run since its counter last moved.

        None when the controller does not tell (or did not for a while): the
        counter then cannot be bounded by the time of the pump.
        """
        if not self.options.get(PUMP_STATE_KEYS[product]):
            return None
        running = self.dosing.peristaltic(product)
        seen = self._pump_seen.get(product)
        self._pump_seen[product] = (now, running)
        total = self._pump_seconds[product]
        if seen is None or seen[1] is None or running is None:
            total = None
        elif total is not None and seen[1]:
            total += max((now - seen[0]).total_seconds(), 0.0)
        self._pump_seconds[product] = total
        return total

    def _by_hand(self, product: str, origin: str | None) -> bool:
        """Whether a volume says nothing about the usual consumption.

        Doses asked for by hand never count for the daily average. One that
        was started elsewhere does not either while the loop of PoolWise is
        the one dosing; when it is not, the controller doses by itself and
        that is the usual consumption.
        """
        if origin == ORIGIN_AUTO:
            return False
        if origin in (ORIGIN_MANUAL, ORIGIN_LOGGED):
            return True
        return self.dosing.mode(product) == MODE_AUTO

    def _update_bottles(self, now: datetime, today: date) -> None:
        for product in PRODUCTS:
            if not self.dosing.has_bottle(product):
                continue
            bottle = self.bottles[product]
            counter = read_volume_ml(self.hass, self.options.get(COUNTER_KEYS[product]))
            pump_seconds = self._pump_time(product, now)
            moved = counter is not None and counter != bottle.last_counter
            state = self.dosing.controller.states[product]
            dose = state.active or state.pending
            known = {id(jump) for jump in bottle.jumps}
            delta = bottle.update(
                counter,
                today,
                now,
                manual=self._by_hand(product, dose.origin if dose else None),
                max_rate=float(self.options[MAX_FLOW_RATE_KEYS[product]]),
                pump_seconds=pump_seconds,
                learned_rate=self.flow_rates[product].maximum,
            )
            if moved:
                # The pump time counted so far belongs to this reading.
                self._pump_seconds[product] = 0.0
            for jump in (j for j in bottle.jumps if id(j) not in known):
                _LOGGER.warning(
                    "The %s counter jumped from %s to %s mL: %s, %s mL counted",
                    product,
                    jump["previous"],
                    jump["new"],
                    jump["decision"],
                    jump["counted"],
                )
            if delta > 0:
                counted = self.dosing.on_volume(product, now, today, delta)
                if counted > 0:
                    self.smart.on_dose(product, counted)
                    self.cost.on_dose(product, counted)
            weighed = self.scale_remaining_ml(product)
            self.cost.on_scale(product, weighed)
            if weighed is not None:
                # With a scale what is left is what the bottle weighs.
                bottle.consumed_ml = min(
                    max(bottle.capacity_ml - weighed, 0.0), bottle.capacity_ml
                )
            self._notify_bottle(product, bottle, today)

    def _notify_bottle(self, product: str, bottle: Bottle, today: date) -> None:
        name = text(self.hass, f"product_{product}")
        if bottle.empty:
            if not bottle.empty_notified:
                bottle.empty_notified = True
                bottle.low_notified = True
                self.hass.async_create_task(
                    self.notifier.async_send(
                        f"{product}_bottle",
                        text(self.hass, "bottle_empty_title", product=name),
                        text(self.hass, "bottle_empty", product=name),
                        critical=True,
                    )
                )
            return
        reason = self.bottle_low_reason(product, today)
        if reason is None or bottle.low_notified:
            return
        bottle.low_notified = True
        by_days = reason["reason"] == REASON_DAYS
        self.hass.async_create_task(
            self.notifier.async_send(
                f"{product}_bottle",
                text(self.hass, "bottle_low_title", product=name),
                text(
                    self.hass,
                    "bottle_low_by_days" if by_days else "bottle_low_by_percent",
                    product=name,
                    percent=round(bottle.remaining_percent),
                    liters=number(self.hass, bottle.remaining_ml / 1000.0),
                    days=round(reason["value"]) if by_days else "",
                    threshold=number(self.hass, float(reason["threshold"]), 0),
                ),
            )
        )

    def bottle_low_reason(
        self, product: str, today: date | None = None
    ) -> dict[str, Any] | None:
        """Why a bottle is below its low thresholds, None when it is not."""
        if not self.dosing.has_bottle(product):
            return None
        return self.bottles[product].low_reason(
            today or dt_util.now().date(),
            float(self.options[CONF_BOTTLE_LOW_PERCENT]),
            float(self.options[CONF_BOTTLE_LOW_DAYS]),
            float(self.options[CONF_BOTTLE_LOW_MIN_HISTORY]),
        )

    def bottle_low(self, product: str, today: date | None = None) -> bool:
        """Whether a bottle is below its low thresholds."""
        return self.bottle_low_reason(product, today) is not None

    # --- pool volume and suggested dose ------------------------------------
    def pool_volume(self) -> tuple[float | None, str | None]:
        """Volume of the pool in use (m3) and where it comes from."""
        return self.geometry.volume(self.learned_volume.accepted)

    def water_test(self, kind: str, default: float) -> tuple[float, bool, str | None]:
        """A value of the last water test: value, whether assumed, and when."""
        reference = self.probes.references.get(kind)
        if reference is None:
            return default, True, None
        return float(reference["value"]), False, reference.get("at")

    def suggested_acid(self) -> dict[str, Any]:
        """Acid that takes the pool from its pH to the setpoint.

        ``value`` is in the unit of the product (mL, or grams for a dry
        one); None with a ``reason`` when the volume of the pool or a valid
        pH is missing. It only informs: nothing is dosed from here.
        """
        volume, source = self.pool_volume()
        now = dt_util.utcnow()
        # Never from a probe that is not trusted: a recent test, or nothing.
        known = self.care.ph_known(now)
        ph, ph_at = known["value"], known["at"]
        target = float(self.options[CONF_PH_SETPOINT])
        alkalinity, alkalinity_assumed, alkalinity_at = self.water_test(
            REFERENCE_TOTAL_ALKALINITY, DEFAULT_TOTAL_ALKALINITY
        )
        # Increaser added after the test: the suggestion works with the
        # estimate and says so. The doses PoolWise gives by itself do not.
        estimate = self.care.alkalinity_known()
        measured_alkalinity = None if alkalinity_assumed else alkalinity
        if estimate["estimated"]:
            alkalinity = float(estimate["value"])
        cyanuric, cyanuric_assumed, _ = self.water_test(
            REFERENCE_CYANURIC_ACID, DEFAULT_CYANURIC_ACID
        )
        # With the learned ratio when it is in use; else as configured.
        product = self.learning.acid_product(now)
        ratio = self.learning.ratio(PRODUCT_ACID, now)
        result: dict[str, Any] = {
            "value": None,
            "reason": None,
            "unit": product.unit,
            "ratio": "learned" if ratio.learned else "configured",
            "equivalents_per_unit": round(product.equivalents_per_unit, 3),
            "add_now": None,
            "ph_from": ph,
            "ph_target": target,
            "ph_measured_at": ph_at.isoformat() if ph_at else None,
            "ph_source": known["source"],
            # Which reading it is: probe_corrected, probe_resting, estimated
            # (the last one of the probe, held) or kit.
            "ph_working_source": known["work"],
            # Read with the pump stopped, once the reading had settled.
            "ph_at_rest": bool(known.get("at_rest")),
            "volume_m3": None if volume is None else round(volume, 1),
            "volume_source": source,
            "total_alkalinity": alkalinity,
            "total_alkalinity_assumed": alkalinity_assumed,
            "total_alkalinity_measured_at": alkalinity_at,
            "total_alkalinity_estimated": estimate["estimated"],
            "total_alkalinity_measured": measured_alkalinity,
            "total_alkalinity_added": estimate["added_ppm"],
            "cyanuric_acid": cyanuric,
            "cyanuric_acid_assumed": cyanuric_assumed,
            "water_temperature": self.water.value,
            "acid_type": product.acid_type,
            "concentration": product.strength,
        }
        if volume is None:
            result["reason"] = REASON_NO_VOLUME
            return result
        if ph is None:
            result["reason"] = (
                REASON_PROBE_NOT_TRUSTED if known["reason"] else REASON_NO_PH
            )
            result["probe_unreliable"] = known["reason"]
            return result
        amount = 0.0
        if ph > target:
            amount = dose_for(
                product, volume, ph, target, alkalinity, self.water.value, cyanuric
            )
        # Rounded to what can be measured out: 10 mL or 10 g.
        result["value"] = round(amount / 10.0) * 10.0
        result["add_now"] = round(amount / 20.0) * 10.0
        return result

    def chlorine_ageing(self, today: date | None = None) -> float:
        """Share of its labelled strength the chlorine bottle still has.

        An approximation, and only for sodium hypochlorite whose date of
        manufacture was given with the new bottle; 1 otherwise.
        """
        return ageing_factor(
            self.chlorine_product,
            self.bottles[PRODUCT_CHLORINE].manufactured_on,
            today or dt_util.now().date(),
            self.environment.value("air_temperature"),
        )

    def free_chlorine(
        self, now: datetime | None = None
    ) -> tuple[float | None, str | None, str | None]:
        """Free chlorine known now: value, when it was measured and its source.

        A recent reference reading (a kit or a photometer), else a chlorine
        probe. The ORP alone does not tell the free chlorine.
        """
        now = now or dt_util.utcnow()
        reference = self.probes.references.get(REFERENCE_FREE_CHLORINE)
        max_age = timedelta(hours=float(self.options[CONF_FREE_CHLORINE_MAX_AGE]))
        if reference is not None:
            at = datetime.fromisoformat(reference["at"])
            if now - at <= max_age:
                return float(reference["value"]), reference["at"], "reference"
        probe = self.probes.secondary_chlorine()
        if probe is not None:
            return probe, now.isoformat(), "probe"
        return None, None, None

    def suggested_chlorine(self) -> dict[str, Any]:
        """Chlorine that takes the pool to its free chlorine target.

        ``value`` is in the unit of the product (mL, or grams for a dry
        one); None with a ``reason`` when the volume of the pool or the free
        chlorine is not known. It only informs: nothing is dosed from here.
        """
        now = dt_util.utcnow()
        volume, source = self.pool_volume()
        info = self.care.chlorine_by_hand(now)
        free, free_source, measured_at = self.care.free_chlorine_now(now)
        target = float(self.options[CONF_FREE_CHLORINE_TARGET])
        if info is not None:
            target = info["target"]
        product = self.learning.chlorine_product(now)
        ratio = self.learning.ratio(PRODUCT_CHLORINE, now)
        ageing = self.chlorine_ageing()
        manufactured = self.bottles[PRODUCT_CHLORINE].manufactured_on
        ph = self.care.ph_known(now)["value"]
        orp_unreliable = self.probes.unreliable(PROBE_ORP)
        warnings: list[str] = []
        if ageing < AGED_WARNING:
            warnings.append("aged_product")
        if ph is not None and ph >= float(self.options[CONF_CHLORINE_MAX_PH]):
            warnings.append("ph_high")
        result: dict[str, Any] = {
            "value": None,
            "reason": None,
            "unit": product.unit,
            "add_now": None,
            "free_chlorine": free,
            "free_chlorine_target": target,
            "free_chlorine_measured_at": measured_at,
            "free_chlorine_source": free_source,
            "volume_m3": None if volume is None else round(volume, 1),
            "volume_source": source,
            "chlorine_type": product.chlorine_type,
            "concentration": product.strength,
            "concentration_now": round(product.strength * ageing, 1),
            "manufactured_on": manufactured.isoformat() if manufactured else None,
            "ratio": "learned" if ratio.learned else "configured",
            "warnings": warnings,
        }
        if volume is None:
            result["reason"] = REASON_NO_VOLUME
            return result
        if info is None:
            result["reason"] = (
                REASON_PROBE_NOT_TRUSTED if orp_unreliable else REASON_NO_FREE_CHLORINE
            )
            result["probe_unreliable"] = orp_unreliable
            return result
        acid = self.dosing.controller.settings[PRODUCT_ACID]
        ph_now = info["ph"]
        result.update(
            {
                # Rounded to what can be measured out: 10 mL or 10 g.
                "value": info["amount"],
                "add_now": round(info["amount"] / 20.0) * 10.0,
                "free_chlorine": info["current"],
                "free_chlorine_estimated": info["estimated"],
                # The range of an estimate from the ORP placed by a test,
                # and the test that placed it.
                "free_chlorine_low": info["low"],
                "free_chlorine_high": info["high"],
                "free_chlorine_anchored_at": info["anchored_at"],
                "free_chlorine_minimum": info["minimum"],
                "rise_ppm": info["rise"],
                "active_chlorine_g": info["grams"],
                "granular_g": info["granular_g"],
                "granular_type": info["granular_type"],
                "tablets": info["tablets"],
                "tablet_type": info["tablet_type"],
                "orp": info["orp"],
                "ph": ph_now,
                "ph_first": ph_now is not None and ph_now > acid.band_high,
                "needed": info["needed"],
                "dosed_by_poolwise": self.care.unavailable(PRODUCT_CHLORINE) is None,
                "unavailable_reason": self.care.unavailable(PRODUCT_CHLORINE),
                "steps": list(self.care.advice.get("steps", [])),
            }
        )
        return result

    def bottle_attributes(self, product: str) -> dict[str, Any]:
        """The bottle in litres and in kilos, and its unconfirmed doses."""
        bottle = self.bottles[product]
        density = self.density(product)
        attributes: dict[str, Any] = {
            "capacity_ml": round(bottle.capacity_ml),
            "capacity_kg": _rounded(to_kg(bottle.capacity_ml, density), 2),
            "remaining_kg": _rounded(to_kg(bottle.remaining_ml, density), 2),
            "density": density,
            "from_scale": self.scale_remaining_ml(product) is not None,
            "scale_unconfirmed": self.care.unconfirmed_scale.get(product),
            "unconfirmed_ml": round(bottle.unconfirmed_ml, 1),
            "unconfirmed_doses": list(bottle.unconfirmed),
        }
        if product == PRODUCT_CHLORINE:
            ageing = self.chlorine_ageing()
            attributes["manufactured_on"] = (
                bottle.manufactured_on.isoformat() if bottle.manufactured_on else None
            )
            attributes["concentration"] = self.chlorine_product.strength
            attributes["concentration_now"] = round(
                self.chlorine_product.strength * ageing, 1
            )
        return attributes

    @callback
    def on_dose_assessed(self, product: str, event: dict[str, Any]) -> None:
        """A dose was checked: learn the flow of the pump and the volume."""
        self.learning.on_assessment(product, event)
        self.care.on_dose_assessed(product, event)
        seconds = event.get("dose_seconds")
        dosed = event.get("dose_ml")
        if seconds and dosed and self.dosing.has_bottle(product):
            self.flow_rates[product].add(float(dosed), float(seconds))
        if product != PRODUCT_ACID or event.get("result") != ASSESSMENT_EFFECTIVE:
            return
        alkalinity, assumed, _ = self.water_test(
            REFERENCE_TOTAL_ALKALINITY, DEFAULT_TOTAL_ALKALINITY
        )
        if assumed or self.care.alkalinity_known()["estimated"]:
            # The volume cannot be told without a measured alkalinity: not
            # from an assumed one, nor from one estimated after an increaser.
            return
        cyanuric, _, _ = self.water_test(REFERENCE_CYANURIC_ACID, DEFAULT_CYANURIC_ACID)
        before = event.get("before")
        change = event.get("change")
        volume_ml = event.get("volume_ml")
        if before is None or change is None or not volume_ml:
            return
        estimate = volume_from_response(
            self.acid_product,
            float(volume_ml),
            float(before),
            float(before) - float(change),
            alkalinity,
            event.get("temperature"),
            cyanuric,
        )
        if self.learned_volume.add(estimate):
            _LOGGER.debug("Learned pool volume sample: %.1f m3", estimate)

    def _update_issues(self) -> None:
        """Repair issues: geometry missing, learned volume far from it."""
        entry_id = self.config_entry.entry_id
        geometry_issue = f"{ISSUE_GEOMETRY}_{entry_id}"
        if self.geometry.configured:
            ir.async_delete_issue(self.hass, DOMAIN, geometry_issue)
        else:
            ir.async_create_issue(
                self.hass,
                DOMAIN,
                geometry_issue,
                is_fixable=True,
                is_persistent=False,
                severity=ir.IssueSeverity.WARNING,
                translation_key=ISSUE_GEOMETRY,
                translation_placeholders={"name": self.config_entry.title},
                data={"entry_id": entry_id},
            )
        # The key of the official warnings: expired, or refused by AEMET.
        problem = self.episodes.sources.key_problem(dt_util.utcnow())
        for issue, reason in (
            (ISSUE_AEMET_KEY_EXPIRED, KEY_EXPIRED),
            (ISSUE_AEMET_KEY_REJECTED, KEY_REJECTED),
        ):
            issue_id = f"{issue}_{entry_id}"
            if problem != reason:
                ir.async_delete_issue(self.hass, DOMAIN, issue_id)
                continue
            ir.async_create_issue(
                self.hass,
                DOMAIN,
                issue_id,
                is_fixable=False,
                is_persistent=False,
                severity=ir.IssueSeverity.WARNING,
                translation_key=issue,
                translation_placeholders={"name": self.config_entry.title},
            )
        product_issue = f"{ISSUE_ACID_PRODUCT}_{entry_id}"
        if self.options.get(CONF_ACID_PRODUCT_CONFIRMED, True):
            ir.async_delete_issue(self.hass, DOMAIN, product_issue)
        else:
            ir.async_create_issue(
                self.hass,
                DOMAIN,
                product_issue,
                is_fixable=True,
                is_persistent=False,
                severity=ir.IssueSeverity.WARNING,
                translation_key=ISSUE_ACID_PRODUCT,
                translation_placeholders={"name": self.config_entry.title},
                data={"entry_id": entry_id},
            )
        now = dt_util.utcnow()
        for product in PRODUCTS:
            ratio_issue = f"{ISSUE_LEARNED_RATIO}_{product}_{entry_id}"
            far = self.learning.differs(product, now)
            if far is None:
                ir.async_delete_issue(self.hass, DOMAIN, ratio_issue)
                continue
            ir.async_create_issue(
                self.hass,
                DOMAIN,
                ratio_issue,
                is_fixable=True,
                is_persistent=False,
                severity=ir.IssueSeverity.WARNING,
                translation_key=ISSUE_LEARNED_RATIO,
                translation_placeholders={
                    "name": self.config_entry.title,
                    "product": text(self.hass, f"product_{product}"),
                    "percent": f"{far * 100.0:+.0f}",
                    "limit": f"{self.learning.max_deviation * 100.0:.0f}",
                },
                data={"entry_id": entry_id, "product": product},
            )
        learned_issue = f"{ISSUE_LEARNED_VOLUME}_{entry_id}"
        configured, _ = self.geometry.volume()
        learned = self.learned_volume
        if learned.accepted is None and learned.disagrees(configured):
            assert learned.value is not None and configured is not None
            ir.async_create_issue(
                self.hass,
                DOMAIN,
                learned_issue,
                is_fixable=True,
                is_persistent=False,
                severity=ir.IssueSeverity.WARNING,
                translation_key=ISSUE_LEARNED_VOLUME,
                translation_placeholders={
                    "name": self.config_entry.title,
                    "configured": f"{configured:.1f}",
                    "learned": f"{learned.value:.1f}",
                    "samples": str(len(learned.samples)),
                },
                data={"entry_id": entry_id},
            )
        else:
            ir.async_delete_issue(self.hass, DOMAIN, learned_issue)

    async def async_accept_learned_volume(self, accept: bool) -> None:
        """Use the learned volume from now on, or keep the configured one."""
        learned = self.learned_volume
        if learned.value is None:
            return
        if accept:
            learned.accepted = round(learned.value, 1)
            learned.ignored = None
        else:
            learned.ignored = learned.value
        await self.async_save_now()
        self.async_evaluate()

    def _update_target(self, now: datetime, day: date, local: datetime) -> None:
        occupied = read_bool(self.hass, self.options.get(CONF_OCCUPANCY_ENTITY))
        self.away = occupied is False
        stale = self.water.is_stale(
            now, timedelta(hours=float(self.options[CONF_TEMPERATURE_MAX_AGE]))
        )
        temperature = None if stale else self.water.value
        floor = self.turnover_floor()
        self.deadline = deadline_datetime(
            day, self.day_start, self.deadline_time, local.tzinfo
        )
        hours, target, settings = self.hours, self.target, self.filtration_settings
        hours.evaluate(now, day, temperature, floor)
        if hours.manual:
            forced = hours.forced_hours
            if target.day != day or not target.manual or target.base != forced:
                target.force(day, forced, settings, hours.quality_extras)
            return
        planned = hours.planned()
        automatic = planned is not None and not self.away
        # Hours a weather episode adds: after rain, mud or wind, and ahead of
        # heat. They go into the hours of the day like any others, so whoever
        # runs the pump buys them as the energy policy says.
        episode = self.episodes.extra_hours(now, day)
        observed = self.care.rain_extra_hours
        if planned is not None and episode > 0:
            # The automatic mode already counts the heavy rain it saw.
            counted = hours.quality_settings.rain_extra if self.care.rain_heavy else 0.0
            planned = min(
                planned + max(episode - counted, 0.0),
                max(settings.max_hours, planned),
            )
        if planned is not None and automatic:
            # Hours that cost less than the chlorine they save, once that has
            # been learned: only ever more hours, within the maximum.
            planned += self.cost.extra_hours(now, day, planned, settings.max_hours)
        rain = 0.0 if automatic else max(observed, episode)
        extra_reason = REASON_WEATHER if episode > observed else REASON_RAIN
        if (
            target.needs_recalculation(day, temperature, self.away, False, settings)
            or target.manual
            or target.automatic != automatic
            or abs(target.floor - floor) > 1e-6
            or abs(target.rain_extra - rain) > 1e-6
        ):
            target.freeze(
                day,
                temperature,
                self.away,
                settings,
                floor=floor,
                rain_extra=rain,
                planned=planned,
                extra_reason=extra_reason,
            )
        elif automatic:
            # The day is under way: more hours only as far as they still fit
            # before the deadline, and none already guaranteed taken back.
            target.replan(
                planned,
                settings,
                self.filtered_hours,
                (self.deadline - now).total_seconds() / 3600.0,
            )
        hours.remember(day)

    async def async_set_filtration_hours(
        self, hours: float, duration: str | None = None, days: float | None = None
    ) -> None:
        """Force the hours of the day: the manual mode, from today."""
        day = filtration_day(dt_util.now(), self.day_start)
        self.hours.force(day, hours, duration, days)
        await self.async_save_now()
        self.async_evaluate()

    async def async_resume_auto(self) -> None:
        """Leave the manual mode for the one in use before it."""
        self.hours.resume()
        await self.async_save_now()
        self.async_evaluate()

    # --- actions -----------------------------------------------------------
    async def async_new_bottle(
        self,
        product: str,
        consumed_ml: float = 0.0,
        manufactured_on: date | None = None,
    ) -> None:
        """A new bottle was fitted."""
        self.bottles[product].replace(
            dt_util.now().date(), consumed_ml, manufactured_on
        )
        self.dosing.resume(product)
        # It may hold another product: what was learned is trusted less.
        self.learning.on_new_bottle(product)
        await self.async_save_now()
        self.async_evaluate()

    async def async_adjust_bottle(
        self,
        product: str,
        consumed_ml: float | None = None,
        remaining_ml: float | None = None,
        refund_unconfirmed: bool | None = None,
        wasted_ml: float | None = None,
    ) -> None:
        """Correct what a bottle holds; statistics and learning stay.

        ``wasted_ml`` is product that left the bottle and never reached the
        pool (thrown away after priming, spilled): it comes off the bottle
        and counts for nothing else.

        ``refund_unconfirmed`` settles the doses that were counted but had
        no effect: True gives them back to the bottle, False keeps them
        counted; None leaves them as they are.
        """
        bottle = self.bottles[product]
        if refund_unconfirmed is not None:
            bottle.settle_unconfirmed(refund_unconfirmed)
        bottle.adjust(consumed_ml=consumed_ml, remaining_ml=remaining_ml)
        if wasted_ml:
            bottle.adjust(consumed_ml=bottle.consumed_ml + wasted_ml)
        await self.async_save_now()
        self.async_evaluate()

    async def async_log_manual_dose(
        self, product: str, volume: float, at: datetime | None = None
    ) -> None:
        """A dose poured by hand, tablets put in the floater or granules."""
        if product == MANUAL_PH_INCREASER:
            moment = at or dt_util.utcnow()
            self.care.on_increaser_logged(moment)
            self.care.last_manual = {
                "product": MANUAL_PH_INCREASER,
                "amount": volume,
                "unit": increaser_unit(str(self.options[CONF_PH_INCREASER_TYPE])),
                "at": (at or dt_util.utcnow()).isoformat(),
            }
            self.cost.on_dose(MANUAL_PH_INCREASER, volume)
            self.mixing.on_poured(MANUAL_PH_INCREASER, moment)
            await self.async_save_now()
            self.async_evaluate()
            return
        if product == MANUAL_ALKALINITY_INCREASER:
            moment = at or dt_util.utcnow()
            ppm = self.care.on_alkalinity_logged(moment, volume)
            self.care.last_manual = {
                "product": MANUAL_ALKALINITY_INCREASER,
                "amount": volume,
                "unit": "g",
                "at": moment.isoformat(),
                "ppm": round(ppm, 1),
            }
            self.cost.on_dose(MANUAL_ALKALINITY_INCREASER, volume)
            self.mixing.on_poured(MANUAL_ALKALINITY_INCREASER, moment)
            await self.async_save_now()
            self.async_evaluate()
            return
        # Chlorine in any of its forms answers the suggestion to add it.
        self.care.on_manual_logged(
            PRODUCT_ACID if product == PRODUCT_ACID else PRODUCT_CHLORINE, at
        )
        if product in MANUAL_PRODUCTS:
            self.cost.on_dose(product, volume)
            if product == MANUAL_GRANULAR:
                # Granules are poured in; tablets dissolve in their floater.
                self.mixing.on_poured(product, at or dt_util.utcnow())
            await self.care.async_log_manual(product, volume, at)
            return
        self.dosing.log_manual_dose(product, volume, at)
        self.mixing.on_poured(product, at or dt_util.utcnow())
        await self.async_save_now()
        self.async_evaluate()

    async def async_dose_suggested(self, product: str) -> None:
        """Give the suggested dose (half of it) in the background.

        What can be told at once (no suggestion, limits, a block) is raised
        to whoever pressed the button; what fails later is notified.
        """

        async def _run() -> None:
            try:
                await self.dosing.async_manual_dose(product, use_suggested=True)
            except HomeAssistantError as err:
                if not started:
                    raise
                _LOGGER.warning("The suggested %s dose failed: %s", product, err)
                name = text(self.hass, f"product_{product}")
                await self.notifier.async_send(
                    f"manual_dose_{product}",
                    text(self.hass, "manual_dose_failed_title", product=name),
                    text(self.hass, "manual_dose_failed", product=name, error=str(err)),
                )

        started = False
        task = self.config_entry.async_create_background_task(
            self.hass, _run(), f"poolwise suggested {product} dose"
        )
        await asyncio.sleep(0)
        started = True
        if task.done() and (error := task.exception()) is not None:
            raise error

    async def async_resume(self, product: str) -> None:
        """Clear the block of a product."""
        self.dosing.resume(product)
        self.care.scale_cleared(product)
        await self.async_save_now()
        self.async_evaluate()

    async def async_new_probe(
        self, probe: str, probe_type: str | None = None, model: str | None = None
    ) -> None:
        """A new probe was fitted (of another type, maybe)."""
        self.probes.new_probe(probe, probe_type, model)
        self.care.incidents.pop(probe, None)
        await self.async_save_now()
        self.async_evaluate()
        entry = self.config_entry
        if probe_type and probe_type != entry.options.get(PROBE_TYPE_KEYS[probe]):
            # The type sets the life and the intervals: the entry reloads.
            self.hass.config_entries.async_update_entry(
                entry,
                options={
                    **entry.options,
                    PROBE_TYPE_KEYS[probe]: probe_type,
                    PROBE_INSTALLED_KEYS[probe]: dt_util.now().date().isoformat(),
                },
            )
            self.hass.config_entries.async_schedule_reload(entry.entry_id)

    def big_correction(self, product: str) -> bool:
        """Whether the correction pending is large enough to check the probe first.

        Larger than a share of the daily limit of the product: a wrong
        reading would then mean a lot of product in the water.
        """
        correction = self.corrections.get(product)
        if correction is None:
            # Not worked out yet in this evaluation (the first dose of a
            # correction): from the readings of now.
            correction = self.dosing.corrections(dt_util.utcnow()).get(product)
        if correction is None:
            return False
        settings = self.dosing.controller.settings[product]
        share = float(self.options[CONF_BIG_CORRECTION_SHARE]) / 100.0
        return share > 0 and correction.reading_ml > share * settings.daily_limit

    async def async_reassess_probe(
        self, probe: str, health: str | None = None, reason: str | None = None
    ) -> dict[str, Any]:
        """Work the health of a probe out again, or set it by hand."""
        result = self.probes.reassess(probe, health, reason)
        await self.async_save_now()
        self.async_evaluate()
        return result

    async def async_set_probe_info(
        self, probe: str, info: dict[str, Any]
    ) -> dict[str, Any]:
        """What is known of the probe fitted; its age and calibrations stay."""
        result = self.probes.set_info(probe, info)
        await self.async_save_now()
        self.async_update_listeners()
        return result

    async def async_set_flow_offset(
        self,
        probe: str,
        mode: str | None = None,
        value: float | None = None,
        relearn: bool = False,
    ) -> dict[str, Any]:
        """Change how a probe is corrected for the flow, or learn it again.

        The mode and the manual value are options: they are kept there and
        the entry is loaded again. ``relearn`` drops the samples and learns
        the offset again from the history of the recorder.
        """
        entry = self.config_entry
        changes: dict[str, Any] = {}
        if mode is not None and mode != self.options[FLOW_OFFSET_MODE_KEYS[probe]]:
            changes[FLOW_OFFSET_MODE_KEYS[probe]] = mode
        if value is not None and value != float(
            self.options[FLOW_OFFSET_MANUAL_KEYS[probe]]
        ):
            changes[FLOW_OFFSET_MANUAL_KEYS[probe]] = value
        manager = self.flow_offset
        manager.configure(probe, mode, value)
        if relearn:
            manager.forget(probe)
            await manager.async_seed(probe)
        await self.async_save_now()
        self.async_evaluate()
        result = manager.state(probe)
        if changes:
            self.hass.config_entries.async_update_entry(
                entry, options={**entry.options, **changes}
            )
            self.hass.config_entries.async_schedule_reload(entry.entry_id)
        return result

    async def async_log_calibration(self, probe: str, kind: str) -> None:
        """A calibration was done by hand."""
        self.probes.log_calibration(probe, kind, "manual")
        await self.async_save_now()
        self.async_evaluate()

    async def async_reference(
        self,
        readings: dict[str, float],
        source: str = CHECK_KIT,
        doubtful: bool | list[str] = False,
    ) -> dict[str, Any]:
        """Manual readings from a test kit (or a photo of it) or a photometer.

        ``doubtful``: read from a photo that was not good, and logged by
        the user all the same; True for every reading, or the names of
        those it is true of. Returns what became of the checks of the
        probes, with notes for the user when a reading checked nothing.
        """
        result = self.probes.log_references(readings, source, doubtful)
        for kind, value in readings.items():
            self.learning.on_reference(kind, value, dt_util.utcnow())
        self.care.log_water_test(readings)
        await self.async_save_now()
        self.async_evaluate()
        return result

    async def async_reset_learning(
        self, import_history: bool = False, models: list[str] | None = None
    ) -> None:
        """Forget what was learned: everything, or only some of the models.

        ``models`` takes the names of ``LEARNED_MODELS``; empty or None is
        everything, flow rates and settling times included.
        """
        if not models:
            self.smart.reset()
            self.hours.reset()
            self.dosing.controller.reset_learning()
            self.learning.reset()
            self.learned_volume.reset()
            self.care.curve.reset()
            self.episodes.reset_learning()
            for flow_rate in self.flow_rates.values():
                flow_rate.samples.clear()
            for health in self.probes.health.values():
                health.settling = []
            if import_history:
                await self.smart.async_import_history()
            await self.async_save_now()
            self.async_evaluate()
            return
        wanted = set(models)
        pool_models = wanted & set(POOL_MODELS)
        products = [
            product
            for product, name in (
                (PRODUCT_ACID, LEARNED_ACID_RESPONSE),
                (PRODUCT_CHLORINE, LEARNED_CHLORINE_RESPONSE),
            )
            if name in wanted
        ]
        if pool_models:
            self.smart.reset(pool_models)
        if MODEL_FILTRATION in pool_models:
            self.hours.reset()
        if products or LEARNED_PH in wanted:
            self.dosing.controller.reset_learning(products)
            self.learning.reset(products, drift=LEARNED_PH in wanted)
        if PRODUCT_ACID in products:
            # The learned volume of the pool comes from the acid response.
            self.learned_volume.reset()
        if import_history and pool_models:
            await self.smart.async_import_history(models=pool_models)
        _LOGGER.info("Learning reset: %s", ", ".join(sorted(wanted)))
        await self.async_save_now()
        self.async_evaluate()

    async def async_discard_doses(
        self,
        product: str,
        start: datetime | None = None,
        end: datetime | None = None,
        include_manual: bool = False,
    ) -> dict[str, Any]:
        """Mark the doses of a period as never given.

        The controller counted them but the product never reached the water
        (a pump that lost its prime). They leave PoolWise's own statistics
        (dosed today, usual consumption, days left) and what was learned
        from those days is worked out again without them. The bottle is not
        touched: that is what "Adjust a bottle" is for.

        The doses poured by hand and logged are kept (they did reach the
        water) unless ``include_manual`` asks for them too.
        """
        now = dt_util.utcnow()
        end = min(end, now) if end is not None else now
        controller = self.dosing.controller
        kept = 0
        if not include_manual:
            kept = sum(
                1
                for dose in controller.doses
                if dose["product"] == product
                and dose.get("origin") == ORIGIN_LOGGED
                and not dose.get("discarded")
                and (
                    start is None or datetime.fromisoformat(dose["started_at"]) >= start
                )
                and datetime.fromisoformat(dose["started_at"]) <= end
            )
        discarded = controller.discard_doses(product, start, end, include_manual)
        today = controller.states[product].day
        by_day: dict[date, float] = {}
        for dose in discarded:
            started = datetime.fromisoformat(dose["started_at"])
            day = dt_util.as_local(started).date()
            by_day[day] = by_day.get(day, 0.0) + float(dose["volume_ml"] or 0.0)
        volume = self._discard_volumes(product, by_day, today=today)
        samples = self.learning.discard(product, start, end)
        # The model that learned from those volumes starts again from the
        # history, read without them.
        model = LEARNED_PH if product == PRODUCT_ACID else LEARNED_CHLORINE
        relearned = 0
        if discarded:
            self.smart.reset([model])
            relearned = await self.smart.async_import_history(models=[model])
        _LOGGER.info(
            "Discarded %s %s doses (%.0f mL) as never dosed",
            len(discarded),
            product,
            volume,
        )
        await self.async_save_now()
        self.async_evaluate()
        return {
            "product": product,
            "doses": len(discarded),
            "manual_doses_kept": kept,
            "volume_ml": round(volume, 1),
            "days": sorted(day.isoformat() for day in by_day),
            "response_samples_dropped": samples,
            "model_relearned": model if discarded else None,
            "days_relearned": relearned,
        }

    def _discard_volumes(
        self, product: str, by_day: dict[date, float], today: date | None = None
    ) -> float:
        """Take volumes out of the statistics of PoolWise, never of the bottle.

        ``today`` is the day of the daily counter, when it must come down
        too: it does for doses discarded by hand, not for the ones PoolWise
        only suspects, which still count against the daily limit.
        """
        total = 0.0
        for day, volume in by_day.items():
            if volume <= 0:
                continue
            total += volume
            self.bottles[product].discard(day, volume)
            self.smart.discard(product, day, volume)
            if today is not None and day == today:
                self.dosing.controller.discard_today(product, volume)
        return total

    @callback
    def on_dry_doses(self, product: str, doses: dict[str, float]) -> None:
        """Doses that seem never to have left the bottle: out of the statistics."""
        by_day: dict[date, float] = {}
        for started, volume in doses.items():
            day = dt_util.as_local(datetime.fromisoformat(started)).date()
            by_day[day] = by_day.get(day, 0.0) + volume
        self._discard_volumes(product, by_day)

    # --- derived state -----------------------------------------------------
    @property
    def filtered_hours(self) -> float:
        """Hours filtered in the current filtration day."""
        return self.runtime.hours

    @property
    def filtration_status(self) -> str:
        """What the filtration is doing."""
        if self.boost.active:
            return STATUS_BOOST
        if self.pump_running:
            return STATUS_RUNNING
        if self.filtered_hours < self.target.guaranteed:
            return STATUS_PENDING
        if self.filtered_hours < self.target.maximum:
            return STATUS_GUARANTEED_DONE
        return STATUS_DONE

    @property
    def explanation(self) -> str:
        """What PoolWise is doing and why, in the language of Home Assistant."""
        hass = self.hass
        parts: list[str] = []
        if self.boost.active and self.boost.ends_at is not None:
            end = dt_util.as_local(self.boost.ends_at).strftime("%H:%M")
            parts.append(text(hass, "explain_boost", time=end))
        elif self.pump_running is True:
            parts.append(text(hass, "explain_running"))
        elif self.pump_running is False:
            parts.append(text(hass, "explain_stopped"))
        else:
            parts.append(text(hass, "explain_unknown"))
        parts.append(
            text(
                hass,
                "explain_hours",
                done=number(hass, self.filtered_hours),
                target=number(hass, self.target.guaranteed),
                maximum=number(hass, self.target.maximum),
            )
        )
        temperature = (
            number(hass, self.target.temperature)
            if self.target.temperature is not None
            else "?"
        )
        if self.target.reason in (REASON_AUTOMATIC, REASON_MANUAL):
            parts.append(text(hass, "explain_summary", summary=self.hours.summary()))
        else:
            parts.append(
                text(
                    hass,
                    f"explain_reason_{self.target.reason}",
                    temperature=temperature,
                )
            )
        parts.extend(self._explain_extra())
        return " ".join(parts)

    def _explain_extra(self) -> list[str]:
        """More sentences of the explanation (chemistry, probes, model)."""
        sentences = []
        for product in PRODUCTS:
            sentences.append(self._explain_product(product))
            if (slow := self._explain_slow(product)) is not None:
                sentences.append(slow)
        if (sentence := self._explain_smart()) is not None:
            sentences.insert(0, sentence)
        sentences[0:0] = self.episodes.describe(dt_util.utcnow())
        if self.cleaning.active:
            sentences.insert(0, text(self.hass, "explain_cleaning"))
        if (prime := self.dosing.priming) is not None:
            sentences.insert(
                0,
                text(
                    self.hass,
                    "explain_priming",
                    product=text(self.hass, f"product_{prime['product']}"),
                    volume=number(self.hass, prime["target_ml"], 0),
                ),
            )
        sentences.extend(self._explain_link())
        if (sentence := self.mixing.describe()) is not None:
            sentences.append(sentence)
        sentences.extend(self.cost.describe(dt_util.utcnow()))
        sentences.extend(self.care.describe())
        sentences.extend(
            sentence
            for probe in PROBES
            if (sentence := self.probes.describe(probe)) is not None
        )
        return sentences

    def _explain_link(self) -> list[str]:
        """What the energy coordinator granted or refused."""
        hass = self.hass
        link = self.link
        sentences: list[str] = []
        if not link.session.is_cooperative:
            return sentences
        if (reason := link.unmanaged_reason) is not None:
            sentences.append(
                text(hass, "explain_unmanaged", reason=refusal_reason(hass, reason))
            )
        active = link.active_request()
        if active is not None:
            until = dt_util.as_local(datetime.fromisoformat(active["until"]))
            sentences.append(
                text(
                    hass,
                    f"explain_{active['kind']}_active",
                    what=request_reason(hass, active["reason"]),
                    time=until.strftime("%H:%M"),
                )
            )
        result = link.last_result
        if result is not None:
            sentences.append(
                text(
                    hass,
                    "explain_request_refused",
                    what=request_reason(hass, result.get("what")),
                    reason=refusal_reason(hass, result.get("reason")),
                )
            )
        for product in PRODUCTS:
            if self.dosing.refusal(product) is not None and (
                result is None or result.get("id") != f"dose_{product}"
            ):
                sentences.append(
                    text(
                        hass,
                        "explain_dose_refused",
                        product=text(hass, f"product_{product}"),
                        reason=self.dosing.refusal_text(product),
                    )
                )
        return sentences

    def _explain_smart(self) -> str | None:
        """What the automatic mode would do, while it only watches."""
        result = self.hours.result
        if not self.hours.shadow or self.away or result is None:
            return None
        if result.hours == self.target.base:
            return None
        return text(
            self.hass,
            "explain_automatic_shadow",
            automatic=number(self.hass, result.hours),
            basic=number(self.hass, self.target.base),
        )

    def _explain_product(self, product: str) -> str:
        hass = self.hass
        dosing = self.dosing
        status = dosing.statuses[product]
        probe = PRODUCT_PROBE[product]
        value = dosing.values[product]
        if value is None and (last := dosing.known(product)) is not None:
            value = last[0]
        decimals = 2 if probe == PROBE_PH else 0
        volume = dosing.proposals[product]
        if status in (STATUS_WOULD_DOSE, STATUS_DOSE_REQUESTED) and volume is None:
            volume = 0.0
        key = f"chem_{status}"
        if (
            status == STATUS_LOW_CONFIDENCE
            and self.probes.unreliable(probe) == UNRELIABLE_VALIDATING
        ):
            # A new probe waiting for its checks is not a probe gone wrong.
            key = "chem_validating"
        elif (
            status == STATUS_LOW_CONFIDENCE
            and self.probes.unreliable(probe) is None
            and self.flow_offset.problem(probe) is not None
        ):
            key = "chem_flow_offset"
        time, minutes = "", ""
        mixing = dosing.mixing_attributes(product)
        if mixing["mixing_dose"] is not None and status in MIXING_STATUSES:
            # Which dose is being waited for and for how long: "mixing" alone
            # reads as if product were still going in.
            ended = datetime.fromisoformat(mixing["mixing_dose"]["ended_at"])
            time = dt_util.as_local(ended).strftime("%H:%M")
            minutes = str(mixing["mixing_minutes_left"])
            if mixing["mixing_paused"]:
                key = "chem_mixing_paused"
            elif mixing["mixing_minutes_left"] > 0:
                key = "chem_mixing_dose"
            else:
                key = "chem_mixing_settling"
        gate = dosing.chlorine_gate if product == PRODUCT_CHLORINE else None
        extra: dict[str, str] = {}
        if gate is not None:
            possible = gate["possible"]
            extra = {
                "cap": number(hass, gate["cap"], 1),
                "free": "?" if possible is None else number(hass, possible, 1),
                "days": number(hass, float(self.options[CONF_CHLORINE_TEST_DAYS]), 0),
            }
            if status == STATUS_AWAITING_CHECK and gate["reason"] == GATE_NO_TEST:
                key = "chem_awaiting_chlorine_test"
            elif status == STATUS_CHLORINE_CAP and gate["reason"] == GATE_NO_VOLUME:
                key = "chem_chlorine_cap_no_volume"
        said = text(
            hass,
            key,
            time=time,
            minutes=minutes,
            probe=text(hass, f"probe_{probe}"),
            value="?" if value is None else number(hass, value, decimals),
            product=text(hass, f"product_{product}"),
            volume="?" if volume is None else number(hass, volume, 0),
            **extra,
        )
        above = self.setpoint_above_cap() if gate is not None else None
        if above is not None:
            # The setpoint is left as it is: the user is told what it means.
            said = " ".join(
                (
                    said,
                    text(
                        hass,
                        "chem_setpoint_above_cap",
                        setpoint=number(hass, above["setpoint"], 0),
                        free=number(hass, above["free_chlorine"], 1),
                        cap=number(hass, above["cap"], 1),
                    ),
                )
            )
        minimum = self.care.minimum_above_cap() if gate is not None else None
        if minimum is not None:
            said = " ".join(
                (
                    said,
                    text(
                        hass,
                        "chem_minimum_above_cap",
                        minimum=number(hass, minimum, 1),
                        cap=number(hass, gate["cap"], 1),
                    ),
                )
            )
        return said

    def _notice_stands(self, key: str) -> bool:
        """Whether a notice that waited to be sent is still true.

        A notice may wait for the grace of a start, for the limit of an
        hour or for the summary; by then the probe may be trusted again or
        the task closed. What nobody answers for is sent.
        """
        for stands in (self.probes.notice_stands, self.tasks.notice_stands):
            answer = stands(key)
            if answer is not None:
                return answer
        return True

    def setpoint_above_cap(self) -> dict[str, float] | None:
        """The ORP setpoint, when by the tests of this pool it stands for
        more free chlorine than is ever dosed to; None when it does not."""
        cap = float(self.options[CONF_CHLORINE_MAX_FREE])
        free = self.care.setpoint_free_chlorine(dt_util.utcnow())
        if free is None or free <= cap:
            return None
        settings = self.dosing.controller.settings[PRODUCT_CHLORINE]
        return {
            "setpoint": settings.setpoint,
            "free_chlorine": round(min(free, 99.0), 1),
            "cap": cap,
        }

    def chlorine_gate_attributes(self) -> dict[str, Any]:
        """The cap of free chlorine, for the status of the chlorine."""
        gate = self.dosing.chlorine_gate
        above = self.setpoint_above_cap()
        return {
            "free_chlorine_cap": float(self.options[CONF_CHLORINE_MAX_FREE]),
            "free_chlorine_possible": gate["possible"] if gate else None,
            "free_chlorine_room": gate["room_ppm"] if gate else None,
            "chlorine_gate": gate["reason"] if gate else None,
            "last_chlorine_test": gate["test_at"] if gate else None,
            "chlorine_added_since_test": gate["added_ppm"] if gate else None,
            "orp_setpoint_free_chlorine": above["free_chlorine"] if above else None,
            "orp_setpoint_above_cap": above is not None,
            "free_chlorine_minimum_above_cap": self.care.minimum_above_cap(),
        }
