"""Dosing on Home Assistant: the pump interlock and the closed loop.

Two things live here, on purpose apart:

* The **interlock**. A peristaltic pump must never run while the filtration
  pump is stopped, or product piles up in the injection chamber. It listens
  to the "pump running" source and to the state of the peristaltic pumps, and
  it does not depend on the mode of the products, on the master switch or on
  what the model thinks: whenever water is not flowing and a peristaltic pump
  runs (or may run), it calls the stop action and retries until the
  controller confirms.
* The **loop**. It feeds ``ChemistryController`` with valid readings and
  carries out the doses it asks for, each with a bounded duration.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta
from functools import partial
import logging
import math
from typing import TYPE_CHECKING, Any

from homeassistant.core import (
    CALLBACK_TYPE,
    Event,
    EventStateChangedData,
    HomeAssistant,
    callback,
)
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.event import async_call_later, async_track_state_change_event
from homeassistant.util import dt as dt_util

from .const import (
    CONF_ACID_DAILY_LIMIT,
    CONF_ACID_FIXED_DOSE,
    CONF_ACID_FLOW_RATE,
    CONF_ACID_MAX_DOSE,
    CONF_ACID_MIN_DOSE,
    CONF_ACID_MIN_EFFECT,
    CONF_ACID_MIXING_MINUTES,
    CONF_ALARM_DELAY,
    CONF_CHLORINE_DAILY_LIMIT,
    CONF_CHLORINE_FIXED_DOSE,
    CONF_CHLORINE_FLOW_RATE,
    CONF_CHLORINE_MAX_DOSE,
    CONF_CHLORINE_MAX_PH,
    CONF_CHLORINE_MIN_DOSE,
    CONF_CHLORINE_MIN_EFFECT,
    CONF_CHLORINE_MIXING_MINUTES,
    CONF_DOSE_DURATION_FIELD,
    CONF_DOSE_VOLUME_FIELD,
    CONF_LOW_CONFIDENCE_POLICY,
    CONF_MIN_FLOW_MINUTES,
    CONF_ORP_ALARM_HIGH,
    CONF_ORP_ALARM_LOW,
    CONF_ORP_BAND_HIGH,
    CONF_ORP_BAND_LOW,
    CONF_ORP_HYSTERESIS,
    CONF_ORP_SETPOINT,
    CONF_ORP_VALID_MAX,
    CONF_ORP_VALID_MIN,
    CONF_PH_ALARM_HIGH,
    CONF_PH_ALARM_LOW,
    CONF_PH_BAND_HIGH,
    CONF_PH_BAND_LOW,
    CONF_PH_HYSTERESIS,
    CONF_PH_SETPOINT,
    CONF_PH_VALID_MAX,
    CONF_PH_VALID_MIN,
    CONF_PRODUCT_GAP,
    CONF_PUMP_POWER_THRESHOLD,
    CONF_READING_MAX_AGE,
    COUNTER_KEYS,
    DOMAIN,
    DOSE_ACTION_KEYS,
    MODE_SETTINGS,
    PROBE_SENSOR_KEYS,
    PRODUCT_ACID,
    PRODUCT_CHLORINE,
    PRODUCT_PROBE,
    PRODUCTS,
    PUMP_STATE_KEYS,
    SETTING_MANAGEMENT,
    STOP_ACTION_KEYS,
)
from .inputs import get_state, parse_float, read_bool, read_running
from .messages import number, text
from .model.alerts import Alerts
from .model.chemistry import (
    MODE_AUTO,
    MODE_OFF,
    NEEDS_FLOW_STATUSES,
    STATUS_OFF,
    ChemistryController,
    Context,
    DoseCommand,
    LoopSettings,
    ProductSettings,
    Reading,
)

if TYPE_CHECKING:
    from .coordinator import PoolWiseCoordinator

_LOGGER = logging.getLogger(__name__)

STOP_RETRY_SECONDS = 5
STOP_ATTEMPTS_BEFORE_WARNING = 3
STOP_ATTEMPTS_UNKNOWN = 6  # retries when the controller does not say its state
START_TIMEOUT = timedelta(seconds=90)  # a dose asked for must be seen running
OVERRUN_MARGIN = timedelta(minutes=2)
UNKNOWN_DOSE_MAX = timedelta(minutes=45)  # longest dose not asked for by PoolWise
LAST_VALID_MAX_AGE = timedelta(hours=24)

ALARM_KEYS = {
    PRODUCT_ACID: (CONF_PH_ALARM_LOW, CONF_PH_ALARM_HIGH),
    PRODUCT_CHLORINE: (CONF_ORP_ALARM_LOW, CONF_ORP_ALARM_HIGH),
}
FLOW_RATE_KEYS = {
    PRODUCT_ACID: CONF_ACID_FLOW_RATE,
    PRODUCT_CHLORINE: CONF_CHLORINE_FLOW_RATE,
}


def product_settings(options: dict[str, Any]) -> dict[str, ProductSettings]:
    """Loop parameters of each product from the options."""
    return {
        PRODUCT_ACID: ProductSettings(
            setpoint=float(options[CONF_PH_SETPOINT]),
            hysteresis=float(options[CONF_PH_HYSTERESIS]),
            direction=1,
            band_low=float(options[CONF_PH_BAND_LOW]),
            band_high=float(options[CONF_PH_BAND_HIGH]),
            valid_min=float(options[CONF_PH_VALID_MIN]),
            valid_max=float(options[CONF_PH_VALID_MAX]),
            min_dose=float(options[CONF_ACID_MIN_DOSE]),
            max_dose=float(options[CONF_ACID_MAX_DOSE]),
            fixed_dose=float(options[CONF_ACID_FIXED_DOSE]),
            daily_limit=float(options[CONF_ACID_DAILY_LIMIT]),
            mixing_minutes=float(options[CONF_ACID_MIXING_MINUTES]),
            min_effect=float(options[CONF_ACID_MIN_EFFECT]),
        ),
        PRODUCT_CHLORINE: ProductSettings(
            setpoint=float(options[CONF_ORP_SETPOINT]),
            hysteresis=float(options[CONF_ORP_HYSTERESIS]),
            direction=-1,
            band_low=float(options[CONF_ORP_BAND_LOW]),
            band_high=float(options[CONF_ORP_BAND_HIGH]),
            valid_min=float(options[CONF_ORP_VALID_MIN]),
            valid_max=float(options[CONF_ORP_VALID_MAX]),
            min_dose=float(options[CONF_CHLORINE_MIN_DOSE]),
            max_dose=float(options[CONF_CHLORINE_MAX_DOSE]),
            fixed_dose=float(options[CONF_CHLORINE_FIXED_DOSE]),
            daily_limit=float(options[CONF_CHLORINE_DAILY_LIMIT]),
            mixing_minutes=float(options[CONF_CHLORINE_MIXING_MINUTES]),
            min_effect=float(options[CONF_CHLORINE_MIN_EFFECT]),
        ),
    }


class DosingManager:
    """Interlock and closed loop of one config entry."""

    def __init__(self, hass: HomeAssistant, coordinator: PoolWiseCoordinator) -> None:
        """Initialise."""
        self._hass = hass
        self._coordinator = coordinator
        options = coordinator.options
        self._options = options
        self.controller = ChemistryController(
            product_settings(options),
            LoopSettings(
                min_flow_minutes=float(options[CONF_MIN_FLOW_MINUTES]),
                reading_max_age_minutes=float(options[CONF_READING_MAX_AGE]),
                product_gap_minutes=float(options[CONF_PRODUCT_GAP]),
                chlorine_max_ph=float(options[CONF_CHLORINE_MAX_PH]),
                low_confidence_policy=str(options[CONF_LOW_CONFIDENCE_POLICY]),
            ),
        )
        self.alerts = Alerts()
        self.statuses: dict[str, str] = dict.fromkeys(PRODUCTS, STATUS_OFF)
        self.proposals: dict[str, float | None] = dict.fromkeys(PRODUCTS)
        self.values: dict[str, float | None] = dict.fromkeys(PRODUCTS)
        # Last reading taken with flow, kept while the pump is stopped.
        self.last_valid: dict[str, tuple[float, datetime]] = {}
        # Interlock: stop sequences in progress and what they found.
        self._stop_timers: dict[str, CALLBACK_TYPE] = {}
        self._stop_attempts: dict[str, int] = {}
        self.unconfirmed: dict[str, bool] = dict.fromkeys(PRODUCTS, False)
        self.interlock_trips = 0
        self.last_interlock: dict[str, Any] | None = None

    # --- configuration -----------------------------------------------------
    def _entity(self, keys: dict[str, str], product: str) -> str | None:
        return self._options.get(keys[product])

    def configured(self, product: str) -> bool:
        """Whether PoolWise can dose a product (it has its actions and its probe)."""
        return bool(
            self._entity(DOSE_ACTION_KEYS, product)
            and self._entity(STOP_ACTION_KEYS, product)
            and self._options.get(PROBE_SENSOR_KEYS[PRODUCT_PROBE[product]])
        )

    def mode(self, product: str) -> str:
        """Mode of a product: off, shadow or auto."""
        return self._coordinator.live.get(MODE_SETTINGS[product], MODE_OFF)

    @property
    def master(self) -> bool:
        """Whether the automatic management is on."""
        return bool(self._coordinator.live.get(SETTING_MANAGEMENT, True))

    def duration_minutes(self, product: str, volume_ml: float) -> int:
        """Bounded duration of a dose, from the flow rate of its pump."""
        rate = max(float(self._options[FLOW_RATE_KEYS[product]]), 1.0)
        return max(1, math.ceil(volume_ml / rate))

    # --- persistence -------------------------------------------------------
    def as_dict(self) -> dict[str, Any]:
        """Serialise."""
        return {
            "controller": self.controller.as_dict(),
            "alerts": self.alerts.as_dict(),
            "last_valid": {
                product: {"value": value, "at": at.isoformat()}
                for product, (value, at) in self.last_valid.items()
            },
            "interlock_trips": self.interlock_trips,
            "last_interlock": self.last_interlock,
        }

    def load(self, data: dict[str, Any] | None) -> None:
        """Restore."""
        if not data:
            return
        self.controller.load(data.get("controller"))
        self.alerts.load(data.get("alerts"))
        self.last_valid = {
            product: (float(item["value"]), datetime.fromisoformat(item["at"]))
            for product, item in data.get("last_valid", {}).items()
        }
        self.interlock_trips = int(data.get("interlock_trips", 0))
        self.last_interlock = data.get("last_interlock")

    # --- sources -----------------------------------------------------------
    def flow(self) -> bool:
        """Whether water is flowing, read now. Unknown counts as "no"."""
        return (
            read_running(
                self._hass,
                self._coordinator.pump_running_entity,
                float(self._options[CONF_PUMP_POWER_THRESHOLD]),
            )
            is True
        )

    def peristaltic(self, product: str) -> bool | None:
        """State of a peristaltic pump: on, off, or None if it is not known."""
        return read_bool(self._hass, self._entity(PUMP_STATE_KEYS, product))

    def _reading(self, product: str) -> Reading:
        state = get_state(
            self._hass, self._options.get(PROBE_SENSOR_KEYS[PRODUCT_PROBE[product]])
        )
        value = parse_float(state)
        if state is None or value is None:
            return Reading()
        return Reading(value, state.last_reported)

    # --- start and stop ----------------------------------------------------
    @callback
    def async_start(self) -> None:
        """Listen to the pump and to the peristaltic pumps; check them now."""
        entry = self._coordinator.config_entry
        pump = self._coordinator.pump_running_entity
        if pump:
            entry.async_on_unload(
                async_track_state_change_event(self._hass, [pump], self._pump_event)
            )
        for product in PRODUCTS:
            entity = self._entity(PUMP_STATE_KEYS, product)
            if entity:
                entry.async_on_unload(
                    async_track_state_change_event(
                        self._hass,
                        [entity],
                        partial(self._peristaltic_event, product),
                    )
                )
        entry.async_on_unload(self._cancel_stop_timers)
        # Home Assistant just started: a peristaltic pump running without
        # flow is stopped at once.
        now = dt_util.utcnow()
        if not self.flow():
            for product in PRODUCTS:
                if self.peristaltic(product) is True:
                    self._trip(product, now, "startup")
        self._reconcile(now)

    @callback
    def _cancel_stop_timers(self) -> None:
        for cancel in self._stop_timers.values():
            cancel()
        self._stop_timers.clear()

    # --- interlock ---------------------------------------------------------
    @callback
    def _pump_event(self, _event: Event[EventStateChangedData]) -> None:
        """The "pump running" source changed."""
        if self.flow():
            return
        now = dt_util.utcnow()
        for product in PRODUCTS:
            dose = self.controller.states[product].active
            if self.peristaltic(product) is not False or dose is not None:
                self._trip(product, now, "pump_stopped")

    @callback
    def _peristaltic_event(
        self, product: str, _event: Event[EventStateChangedData]
    ) -> None:
        """The state of a peristaltic pump changed."""
        now = dt_util.utcnow()
        running = self.peristaltic(product)
        if running is True and not self.flow():
            self._trip(product, now, "dosing_without_flow")
        if running is True:
            self._seen_running(product, now)
        elif running is False:
            self._seen_stopped(product, now)
        self._coordinator.async_evaluate()

    @callback
    def _trip(self, product: str, now: datetime, reason: str) -> None:
        """Stop a peristaltic pump because water is not flowing."""
        dose = self.controller.states[product].active
        during_dose = dose is not None or self.peristaltic(product) is True
        if product not in self._stop_timers and during_dose:
            self.interlock_trips += 1
            self.last_interlock = {
                "at": now.isoformat(),
                "product": product,
                "reason": reason,
                "during_dose": during_dose,
            }
            self.controller.decisions.append(
                {**self.last_interlock, "kind": "interlock"}
            )
            _LOGGER.warning(
                "Interlock: stopping the %s pump, water is not flowing (%s)",
                product,
                reason,
            )
            self._notify(f"interlock_{product}", "interlock", product=product)
        self._stop_attempts[product] = 0
        self._stop_attempt(product)

    @callback
    def _stop_attempt(self, product: str, _now: datetime | None = None) -> None:
        """Call the stop action and check again in a few seconds."""
        if cancel := self._stop_timers.pop(product, None):
            cancel()
        attempts = self._stop_attempts.get(product, 0)
        if attempts > 0:
            state = self.peristaltic(product)
            if state is False or self.flow():
                self._stop_confirmed(product)
                return
            known = self._entity(PUMP_STATE_KEYS, product) is not None
            if state is None and (not known or attempts >= STOP_ATTEMPTS_UNKNOWN):
                # Nothing tells whether it stopped: it was asked several times.
                self._stop_confirmed(product, confirmed=known is False)
                return
            if attempts == STOP_ATTEMPTS_BEFORE_WARNING and state is True:
                self.unconfirmed[product] = True
                self._notify(
                    f"interlock_unconfirmed_{product}",
                    "interlock_unconfirmed",
                    product=product,
                )
                self._coordinator.async_update_listeners()
        self._stop_attempts[product] = attempts + 1
        self._hass.async_create_task(self._async_call_stop(product))
        self._stop_timers[product] = async_call_later(
            self._hass,
            STOP_RETRY_SECONDS,
            partial(self._stop_attempt, product),
        )

    @callback
    def _stop_confirmed(self, product: str, confirmed: bool = True) -> None:
        self._stop_attempts.pop(product, None)
        if self.unconfirmed[product] and confirmed:
            self.unconfirmed[product] = False
        now = dt_util.utcnow()
        if self.controller.states[product].active is not None:
            self._end_dose(product, now)
        self._coordinator.async_evaluate()

    async def _async_call_stop(self, product: str) -> None:
        action = self._entity(STOP_ACTION_KEYS, product)
        if not action or "." not in action:
            return
        domain, name = action.split(".", 1)
        try:
            await self._hass.services.async_call(domain, name, {}, blocking=True)
        except Exception as err:  # the retry will call it again
            _LOGGER.warning("Could not call %s: %s", action, err)

    # --- what the peristaltic pumps do --------------------------------------
    def _before(self, product: str, now: datetime) -> float | None:
        """Reading to compare a dose against: the last one taken with flow."""
        if (value := self.values.get(product)) is not None:
            return value
        last = self.last_valid.get(product)
        max_age = timedelta(minutes=float(self._options[CONF_READING_MAX_AGE]))
        if last is not None and now - last[1] <= max_age:
            return last[0]
        return None

    @callback
    def _seen_running(self, product: str, now: datetime) -> None:
        self.controller.start_dose(
            product,
            now,
            self._before(product, now),
            own=False,
            ph=self.values.get(PRODUCT_ACID),
            temperature=self._coordinator.water.value,
            seen_running=True,
        )

    @callback
    def _seen_stopped(self, product: str, now: datetime) -> None:
        dose = self.controller.states[product].active
        if dose is None:
            return
        if not dose.seen_running and now - dose.started_at < START_TIMEOUT:
            return  # asked for a moment ago and not started yet
        self._end_dose(product, now)

    @callback
    def _end_dose(self, product: str, now: datetime) -> None:
        has_counter = self._entity(COUNTER_KEYS, product) is not None
        self._coordinator.async_read_counters(now)
        self.controller.end_dose(product, now, has_counter=has_counter)
        self._coordinator.probes.on_dose_ended(product, now)

    @callback
    def on_volume(self, product: str, now: datetime, day: date, volume: float) -> None:
        """The counter of the controller moved."""
        state = self.controller.states[product]
        if state.active is None and state.pending is None:
            # Dosed by something else, with no pump state to tell when.
            self._coordinator.probes.on_dose_ended(product, now)
        self.controller.add_volume(
            product, now, day, volume, self._before(product, now)
        )

    @callback
    def _reconcile(self, now: datetime) -> None:
        """Bring the doses in progress in line with what the pumps do."""
        for product in PRODUCTS:
            dose = self.controller.states[product].active
            running = self.peristaltic(product)
            known = self._entity(PUMP_STATE_KEYS, product) is not None
            if dose is None:
                if running is True:
                    self._seen_running(product, now)
                continue
            age = now - dose.started_at
            duration = (
                timedelta(minutes=dose.duration_minutes)
                if dose.duration_minutes
                else UNKNOWN_DOSE_MAX
            )
            if running is True:
                dose.seen_running = True
                if age > duration + OVERRUN_MARGIN and product not in self._stop_timers:
                    # It runs longer than it was asked to: stop it.
                    _LOGGER.warning("The %s dose ran over its duration", product)
                    self._stop_attempts[product] = 0
                    self._stop_attempt(product)
                continue
            if not known:
                if age >= duration:
                    self._end_dose(product, now)
                continue
            if running is False:
                if dose.seen_running:
                    self._end_dose(product, now)
                elif age >= START_TIMEOUT:
                    self._dose_failed(product, now)
            elif age > duration + OVERRUN_MARGIN:
                # The controller went away during the dose.
                self._end_dose(product, now)

    @callback
    def _dose_failed(self, product: str, now: datetime) -> None:
        self._coordinator.async_read_counters(now)
        event = self.controller.dose_failed(product, now)
        if event is not None:
            self._notify_event(event)

    # --- evaluation --------------------------------------------------------
    @callback
    def evaluate(self, now: datetime, day: date) -> None:
        """One step of the loop."""
        coordinator = self._coordinator
        flowing = coordinator.pump_running is True
        if not flowing:
            for product in PRODUCTS:
                if (
                    self.peristaltic(product) is True
                    and product not in self._stop_timers
                ):
                    self._trip(product, now, "dosing_without_flow")
        self._reconcile(now)

        ctx = Context(
            pump_running=flowing,
            flow_since=coordinator.pump_running_since,
            readings={p: self._reading(p) for p in PRODUCTS},
            modes={p: self.mode(p) for p in PRODUCTS},
            master=self.master,
            configured={p: self.configured(p) for p in PRODUCTS},
            bottle_empty={p: coordinator.bottles[p].empty for p in PRODUCTS},
            confidence=coordinator.probe_confidence(),
            verifying=coordinator.probes_verifying(),
            temperature=coordinator.water.value,
            day=day,
        )
        result = self.controller.evaluate(now, ctx)
        self.statuses = result.statuses
        self.proposals = result.proposals
        self.values = result.values
        for product, value in result.values.items():
            if value is not None:
                self.last_valid[product] = (value, now)
        for command in result.commands:
            self._execute(command, now, own=True)
        for event in result.events:
            self._notify_event(event)
        self._update_alarms(now)

    @callback
    def _execute(self, command: DoseCommand, now: datetime, own: bool) -> None:
        """Start a dose: tell the controller now, call the action right after."""
        product = command.product
        minutes = self.duration_minutes(product, command.volume_ml)
        self.controller.start_dose(
            product,
            now,
            self._before(product, now),
            own=own,
            commanded_ml=command.volume_ml,
            duration_minutes=minutes,
            ph=self.values.get(PRODUCT_ACID),
            temperature=self._coordinator.water.value,
        )
        self._hass.async_create_task(
            self._async_call_dose(product, command.volume_ml, minutes)
        )

    async def _async_call_dose(self, product: str, volume: float, minutes: int) -> None:
        action = self._entity(DOSE_ACTION_KEYS, product) or ""
        # Last check, right before the call: never dose without flow.
        if not self.flow() or "." not in action:
            self.controller.states[product].active = None
            self._coordinator.async_evaluate()
            return
        domain, name = action.split(".", 1)
        data: dict[str, Any] = {
            str(self._options[CONF_DOSE_VOLUME_FIELD]): float(volume)
        }
        if duration_field := self._options.get(CONF_DOSE_DURATION_FIELD):
            data[str(duration_field)] = int(minutes)
        try:
            await self._hass.services.async_call(domain, name, data, blocking=True)
        except Exception as err:
            _LOGGER.warning("Could not call %s: %s", action, err)
            self._dose_failed(product, dt_util.utcnow())
            self._coordinator.async_evaluate()

    async def async_manual_dose(self, product: str, volume: float) -> None:
        """Dose by hand, within the interlock and the limits."""
        now = dt_util.utcnow()
        settings = self.controller.settings[product]
        other = PRODUCT_CHLORINE if product == PRODUCT_ACID else PRODUCT_ACID

        def _refuse(key: str, **placeholders: str) -> ServiceValidationError:
            return ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key=key,
                translation_placeholders=placeholders,
            )

        if not self._entity(DOSE_ACTION_KEYS, product):
            raise _refuse("dose_not_configured")
        if not self.flow():
            raise _refuse("dose_pump_stopped")
        if volume > settings.max_dose:
            raise _refuse("dose_above_maximum", maximum=f"{settings.max_dose:g}")
        if volume > self.controller.remaining_today(product):
            raise _refuse(
                "dose_daily_limit",
                remaining=f"{self.controller.remaining_today(product):g}",
            )
        if self._coordinator.bottles[product].empty:
            raise _refuse("dose_bottle_empty")
        states = self.controller.states
        gap = timedelta(minutes=self.controller.loop.product_gap_minutes)
        other_end = states[other].last_end
        if (
            states[product].active is not None
            or states[other].active is not None
            or self.peristaltic(product) is True
            or self.peristaltic(other) is True
            or (other_end is not None and now - other_end < gap)
        ):
            raise _refuse("dose_busy")
        self._execute(DoseCommand(product, float(volume)), now, own=False)
        self._coordinator.async_evaluate()

    @callback
    def resume(self, product: str) -> None:
        """Clear the block of a product."""
        self.controller.resume(product, dt_util.utcnow())
        self.alerts.update(f"blocked_{product}", False, dt_util.utcnow(), timedelta(0))

    # --- urgency -----------------------------------------------------------
    def circulation_reasons(self, now: datetime) -> list[str]:
        """Why chemistry needs the pump to run (automatic products only)."""
        reasons: list[str] = []
        if not self.master:
            return reasons
        for product in PRODUCTS:
            if self.mode(product) != MODE_AUTO or not self.configured(product):
                continue
            state = self.controller.states[product]
            if state.active is not None or state.pending is not None:
                reasons.append(f"{product}_mixing")
                continue
            if state.blocked or self._coordinator.bottles[product].empty:
                continue
            settings = self.controller.settings[product]
            if self.controller.remaining_today(product) < settings.min_dose:
                continue
            last = self.last_valid.get(product)
            if last is None or now - last[1] > LAST_VALID_MAX_AGE:
                continue
            if settings.error(last[0]) > settings.hysteresis:
                reasons.append(f"{product}_correction")
        return reasons

    def waiting_for_flow(self, product: str) -> bool:
        """Whether a product is only waiting for water to flow."""
        return self.statuses.get(product) in NEEDS_FLOW_STATUSES

    # --- warnings ----------------------------------------------------------
    def alarm(self, product: str) -> bool:
        """Whether the reading of a product has been out of its alarm range."""
        probe = PRODUCT_PROBE[product]
        return self.alerts.is_on(f"{probe}_high") or self.alerts.is_on(f"{probe}_low")

    @callback
    def _update_alarms(self, now: datetime) -> None:
        delay = timedelta(minutes=float(self._options[CONF_ALARM_DELAY]))
        for product in PRODUCTS:
            probe = PRODUCT_PROBE[product]
            low, high = (float(self._options[key]) for key in ALARM_KEYS[product])
            value = self.values.get(product)
            for side, active in (
                ("low", None if value is None else value < low),
                ("high", None if value is None else value > high),
            ):
                if self.alerts.update(f"{probe}_{side}", active, now, delay):
                    decimals = 2 if product == PRODUCT_ACID else 0
                    self._notify(
                        f"{probe}_alarm",
                        f"{probe}_{side}",
                        value=number(self._hass, value or 0.0, decimals),
                        limit=number(self._hass, low if side == "low" else high, 2),
                    )

    @callback
    def _notify_event(self, event: dict[str, Any]) -> None:
        product = event["product"]
        if event["kind"] == "blocked":
            self._notify(
                f"blocked_{product}", f"blocked_{event['reason']}", product=product
            )
        elif event["kind"] == "daily_limit":
            limit = self.controller.settings[product].daily_limit
            self._notify(
                f"daily_limit_{product}",
                "daily_limit",
                product=product,
                limit=number(self._hass, limit, 0),
            )

    @callback
    def _notify(self, key: str, message: str, **placeholders: Any) -> None:
        if "product" in placeholders:
            placeholders["product"] = text(
                self._hass, f"product_{placeholders['product']}"
            )
        self._hass.async_create_task(
            self._coordinator.notifier.async_send(
                key,
                text(self._hass, f"{message}_title", **placeholders),
                text(self._hass, message, **placeholders),
            )
        )
