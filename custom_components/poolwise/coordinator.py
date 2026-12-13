"""Coordinator of PoolWise: reads the sources and keeps the models up to date."""

from __future__ import annotations

from dataclasses import asdict
from datetime import date, datetime, time, timedelta
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import Event, EventStateChangedData, HomeAssistant, callback
from homeassistant.helpers.event import async_track_state_change_event
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator
from homeassistant.util import dt as dt_util

from .boost import BoostManager
from .const import (
    CAPACITY_KEYS,
    CONF_AWAY_HOURS,
    CONF_BOTTLE_LOW_DAYS,
    CONF_BOTTLE_LOW_PERCENT,
    CONF_DAY_START,
    CONF_DEADLINE,
    CONF_DIVISOR,
    CONF_FALLBACK_HOURS,
    CONF_MANAGE_SWITCH,
    CONF_MAX_HOURS,
    CONF_MIN_HOURS,
    CONF_NOTIFY_SERVICE,
    CONF_OCCUPANCY_ENTITY,
    CONF_PUMP_POWER_THRESHOLD,
    CONF_PUMP_RUNNING_ENTITY,
    CONF_PUMP_SWITCH,
    CONF_RECALC_DELTA,
    CONF_SMART_MIN_SHARE,
    CONF_SOLAR_EXTRA_HOURS,
    CONF_TEMPERATURE_MAX_AGE,
    CONF_TEMPERATURE_MIN_RUN,
    CONF_WATER_TEMPERATURE_SENSOR,
    CONF_WINTER_HOURS,
    CONF_WINTER_TEMPERATURE,
    COUNTER_KEYS,
    DEFAULT_PARAMETERS,
    DEFAULT_SETTINGS,
    DOMAIN,
    INITIAL_CONSUMED_KEYS,
    PROBE_PH,
    PROBES,
    PRODUCT_PROBE,
    PRODUCTS,
    STATUS_BOOST,
    STATUS_DONE,
    STATUS_GUARANTEED_DONE,
    STATUS_PENDING,
    STATUS_RUNNING,
    UPDATE_INTERVAL_SECONDS,
)
from .dosing import DosingManager
from .inputs import read_bool, read_running, read_temperature, read_volume_ml
from .messages import number, text
from .model.bottles import Bottle
from .model.chemistry import STATUS_DOSE_REQUESTED, STATUS_WOULD_DOSE
from .model.filtration import (
    DailyTarget,
    FiltrationSettings,
    RuntimeCounter,
    WaterTemperature,
    deadline_datetime,
    filtration_day,
)
from .model.pool import MODE_SMART_SHADOW
from .notifier import Notifier
from .probe_health import ProbeManager
from .smart import SmartManager
from .storage import PoolWiseStore, StoredData

_LOGGER = logging.getLogger(__name__)

type PoolWiseConfigEntry = ConfigEntry[PoolWiseCoordinator]


def entry_settings(entry: ConfigEntry) -> dict[str, Any]:
    """Options of an entry over the defaults."""
    return {**DEFAULT_PARAMETERS, **entry.data, **entry.options}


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
            hass, entry.entry_id, self.options.get(CONF_NOTIFY_SERVICE)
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
        self.boost = BoostManager(
            hass,
            self,
            self.options.get(CONF_PUMP_SWITCH),
            self.options.get(CONF_MANAGE_SWITCH),
        )

        self.dosing = DosingManager(hass, self)
        self.probes = ProbeManager(hass, self)
        self.smart = SmartManager(hass, self)

        self.pump_running: bool | None = None
        self.pump_running_since: datetime | None = None
        self.away = False
        self.deadline: datetime | None = None
        self.urgency = False
        self.urgency_reasons: list[str] = []
        self._loaded = False

    # --- settings ----------------------------------------------------------
    def _capacity_ml(self, product: str) -> float:
        return float(self.options[CAPACITY_KEYS[product]]) * 1000.0

    @property
    def pump_running_entity(self) -> str | None:
        """Entity that tells whether the pump runs (the switch by default)."""
        return self.options.get(CONF_PUMP_RUNNING_ENTITY) or self.options.get(
            CONF_PUMP_SWITCH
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
        self.boost.load(data.get("boost"))
        self.dosing.load(data.get("dosing"))
        self.probes.load(data.get("probes"))
        self.smart.load(data.get("smart"))

    def _data_to_save(self) -> StoredData:
        return {
            "settings": dict(self.live),
            "water": self.water.as_dict(),
            "target": self.target.as_dict(),
            "target_settings": self._target_settings(),
            "runtime": self.runtime.as_dict(),
            "bottles": {p: self.bottles[p].as_dict() for p in PRODUCTS},
            "boost": self.boost.as_dict(),
            "dosing": self.dosing.as_dict(),
            "probes": self.probes.as_dict(),
            "smart": self.smart.as_dict(),
        }

    def _target_settings(self) -> dict[str, Any]:
        """The rules the frozen hours were worked out with."""
        return {**asdict(self.filtration_settings), "day_start": str(self.day_start)}

    def _schedule_save(self) -> None:
        self.store.async_schedule_save(self._data_to_save)

    async def async_save_now(self) -> None:
        """Save immediately (boost changes, unload)."""
        await self.store.async_save(self._data_to_save())

    # --- listeners ---------------------------------------------------------
    @callback
    def async_start_listeners(self) -> None:
        """Re-evaluate as soon as a source changes."""
        # The interlock listens first: it must act before anything else.
        self.dosing.async_start()
        self.probes.async_start()
        entities = {
            self.pump_running_entity,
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

    @callback
    def _handle_source_event(self, _event: Event[EventStateChangedData]) -> None:
        self.async_evaluate()

    # --- evaluation --------------------------------------------------------
    async def _async_update_data(self) -> None:
        self._evaluate(dt_util.utcnow())

    @callback
    def async_evaluate(self) -> None:
        """Evaluate now and tell the entities."""
        if not self._loaded:
            return
        self._evaluate(dt_util.utcnow())
        self.async_update_listeners()

    def _evaluate(self, now: datetime) -> None:
        local = dt_util.as_local(now)
        day = filtration_day(local, self.day_start)
        self._update_pump(now)
        self.runtime.update(now, day, self.pump_running is True)
        self._update_water(now)
        self._update_bottles(now, local.date())
        self.dosing.evaluate(now, local.date())
        self.probes.evaluate(now, local.date())
        self.smart.evaluate(now, day)
        self._update_target(now, day, local)
        self._update_urgency(now)
        self._schedule_save()

    @callback
    def async_read_counters(self, now: datetime) -> None:
        """Read the counters of the controller now (a dose just ended)."""
        self._update_bottles(now, dt_util.as_local(now).date())

    def probe_confidence(self) -> dict[str, str]:
        """Confidence in the probe of each product."""
        return self.probes.confidences()

    def probes_verifying(self) -> dict[str, bool]:
        """Products whose probe is out of the water for a guided check."""
        return {
            product: self.probes.verifying(probe)
            for product, probe in PRODUCT_PROBE.items()
        }

    def _update_urgency(self, now: datetime) -> None:
        reasons = self.dosing.circulation_reasons(now)
        reasons.extend(self._forecast_urgency(now))
        self.urgency_reasons = reasons
        self.urgency = bool(reasons)
        if any(not r.startswith("forecast") for r in reasons):
            self.target.request_circulation(
                self.filtered_hours, self.filtration_settings
            )

    def _forecast_urgency(self, now: datetime) -> list[str]:
        """Urgency because the model expects the chemistry to leave its range."""
        return self.smart.forecast_urgency(now)

    def _update_pump(self, now: datetime) -> None:
        running = read_running(
            self.hass,
            self.pump_running_entity,
            float(self.options[CONF_PUMP_POWER_THRESHOLD]),
        )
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

    def _update_bottles(self, now: datetime, today: date) -> None:
        for product in PRODUCTS:
            bottle = self.bottles[product]
            counter = read_volume_ml(self.hass, self.options.get(COUNTER_KEYS[product]))
            delta = bottle.update(counter, today)
            if delta > 0:
                self.dosing.on_volume(product, now, today, delta)
                self.smart.on_dose(product, delta)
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
                    )
                )
            return
        if not self.bottle_low(product, today) or bottle.low_notified:
            return
        bottle.low_notified = True
        days = bottle.days_remaining(today)
        days_text = (
            text(self.hass, "bottle_low_days", days=round(days))
            if days is not None
            else ""
        )
        self.hass.async_create_task(
            self.notifier.async_send(
                f"{product}_bottle",
                text(self.hass, "bottle_low_title", product=name),
                text(
                    self.hass,
                    "bottle_low",
                    product=name,
                    percent=round(bottle.remaining_percent),
                    liters=number(self.hass, bottle.remaining_ml / 1000.0),
                    days=days_text,
                ),
            )
        )

    def bottle_low(self, product: str, today: date | None = None) -> bool:
        """Whether a bottle is below its low thresholds."""
        return self.bottles[product].is_low(
            today or dt_util.now().date(),
            float(self.options[CONF_BOTTLE_LOW_PERCENT]),
            float(self.options[CONF_BOTTLE_LOW_DAYS]),
        )

    def _smart_hours(self, temperature: float | None) -> float | None:
        """Hours of the smart mode when it acts (None: the basic rule)."""
        return self.smart.hours_for_target(temperature)

    def _update_target(self, now: datetime, day: date, local: datetime) -> None:
        occupied = read_bool(self.hass, self.options.get(CONF_OCCUPANCY_ENTITY))
        self.away = occupied is False
        stale = self.water.is_stale(
            now, timedelta(hours=float(self.options[CONF_TEMPERATURE_MAX_AGE]))
        )
        temperature = None if stale else self.water.value
        smart_hours = self._smart_hours(temperature)
        if self.target.needs_recalculation(
            day,
            temperature,
            self.away,
            smart_hours is not None,
            self.filtration_settings,
        ):
            self.target.freeze(
                day, temperature, self.away, self.filtration_settings, smart_hours
            )
        self.deadline = deadline_datetime(
            day, self.day_start, self.deadline_time, local.tzinfo
        )

    # --- actions -----------------------------------------------------------
    async def async_new_bottle(self, product: str, consumed_ml: float = 0.0) -> None:
        """A new bottle was fitted."""
        self.bottles[product].replace(dt_util.now().date(), consumed_ml)
        self.dosing.resume(product)
        await self.async_save_now()
        self.async_evaluate()

    async def async_resume(self, product: str) -> None:
        """Clear the block of a product."""
        self.dosing.resume(product)
        await self.async_save_now()
        self.async_evaluate()

    async def async_new_probe(self, probe: str) -> None:
        """A new probe was fitted."""
        self.probes.new_probe(probe)
        await self.async_save_now()
        self.async_evaluate()

    async def async_log_calibration(self, probe: str, kind: str) -> None:
        """A calibration was done by hand."""
        self.probes.log_calibration(probe, kind, "manual")
        await self.async_save_now()
        self.async_evaluate()

    async def async_reference(self, readings: dict[str, float]) -> None:
        """Manual readings from a test kit or a photometer."""
        for kind, value in readings.items():
            self.probes.reference(kind, value)
        await self.async_save_now()
        self.async_evaluate()

    async def async_reset_learning(self, import_history: bool = False) -> None:
        """Forget everything learned: the pool model and the dose responses."""
        self.smart.reset()
        self.dosing.controller.reset_learning()
        for health in self.probes.health.values():
            health.settling = []
        if import_history:
            await self.smart.async_import_history()
        await self.async_save_now()
        self.async_evaluate()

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
        parts.append(
            text(hass, f"explain_reason_{self.target.reason}", temperature=temperature)
        )
        parts.extend(self._explain_extra())
        return " ".join(parts)

    def _explain_extra(self) -> list[str]:
        """More sentences of the explanation (chemistry, probes, model)."""
        sentences = [self._explain_product(product) for product in PRODUCTS]
        if (sentence := self._explain_smart()) is not None:
            sentences.insert(0, sentence)
        sentences.extend(
            sentence
            for probe in PROBES
            if (sentence := self.probes.describe(probe)) is not None
        )
        return sentences

    def _explain_smart(self) -> str | None:
        """What the smart mode would do, while it only watches."""
        if self.smart.mode != MODE_SMART_SHADOW or self.away:
            return None
        proposal = self.smart.proposal(self.target.temperature)
        if proposal is None or not proposal[1] or proposal[0] == self.target.base:
            return None
        return text(
            self.hass,
            "explain_smart_shadow",
            smart=number(self.hass, proposal[0]),
            basic=number(self.hass, self.target.base),
        )

    def _explain_product(self, product: str) -> str:
        hass = self.hass
        dosing = self.dosing
        status = dosing.statuses[product]
        probe = PRODUCT_PROBE[product]
        value = dosing.values[product]
        if value is None and (last := dosing.last_valid.get(product)) is not None:
            value = last[0]
        decimals = 2 if probe == PROBE_PH else 0
        volume = dosing.proposals[product]
        if status in (STATUS_WOULD_DOSE, STATUS_DOSE_REQUESTED) and volume is None:
            volume = 0.0
        return text(
            hass,
            f"chem_{status}",
            probe=text(hass, f"probe_{probe}"),
            value="?" if value is None else number(hass, value, decimals),
            product=text(hass, f"product_{product}"),
            volume="?" if volume is None else number(hass, volume, 0),
        )
