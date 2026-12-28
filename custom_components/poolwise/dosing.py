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

The one exception is **priming**: after new tubes or a new bottle the user
runs a pump with its outlet in a container, out of the injector. While that
lasts, and only for that product, within a volume and a time, the interlock
lets the pump run with the filtration pump stopped; what it moves is not a
dose (see ``async_prime``).

The interlock covers every dose, whoever started it: the automatic loop, the
dose action of PoolWise, the controller itself or another automation. The
``interlock_all_doses`` option only decides whether doses PoolWise did not
ask for are stopped too; PoolWise never starts one without flow.
"""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from datetime import date, datetime, timedelta
from functools import partial
import logging
import math
from typing import TYPE_CHECKING, Any

from homeassistant.const import EVENT_SERVICE_REGISTERED
from homeassistant.core import (
    CALLBACK_TYPE,
    Event,
    EventStateChangedData,
    HomeAssistant,
    callback,
)
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers.event import (
    async_call_later,
    async_track_state_change_event,
    async_track_time_interval,
)
from homeassistant.util import dt as dt_util

from .boost import START_MANUAL_DOSE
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
    CONF_CHLORINE_EVENING,
    CONF_CHLORINE_FIXED_DOSE,
    CONF_CHLORINE_FLOW_RATE,
    CONF_CHLORINE_MAX_DOSE,
    CONF_CHLORINE_MAX_PH,
    CONF_CHLORINE_MIN_DOSE,
    CONF_CHLORINE_MIN_EFFECT,
    CONF_CHLORINE_MIXING_MINUTES,
    CONF_DOSE_DURATION_FIELD,
    CONF_DOSE_FRACTION,
    CONF_DOSE_VOLUME_FIELD,
    CONF_HOLD_MAX,
    CONF_INTERLOCK_ALL_DOSES,
    CONF_MANUAL_DOSE_FLOW_WAIT,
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
    CONF_PRIME_MAX_MINUTES,
    CONF_PRIME_VOLUME,
    CONF_PRODUCT_GAP,
    CONF_PUMP_SWITCH,
    CONF_READING_MAX_AGE,
    CONF_SCALE_TOLERANCE,
    CONF_START_SETTLE_MAX_MINUTES,
    CONF_START_SETTLE_MINUTES,
    CONF_START_SETTLE_ORP,
    CONF_START_SETTLE_PH,
    COUNTER_KEYS,
    DOMAIN,
    DOSE_ACTION_KEYS,
    MODE_SETTINGS,
    OUT_OF_SERVICE_SETTINGS,
    PROBE_SENSOR_KEYS,
    PRODUCT_ACID,
    PRODUCT_CHLORINE,
    PRODUCT_PROBE,
    PRODUCTS,
    PUMP_STATE_KEYS,
    SCALE_KEYS,
    SETTING_MANAGEMENT,
    STOP_ACTION_KEYS,
)
from .inputs import get_state, parse_float, read_bool
from .messages import number, refusal_reason, text
from .model.alerts import Alerts
from .model.chemistry import (
    ASSESSMENT_EFFECTIVE,
    ASSESSMENT_INCONCLUSIVE,
    ASSESSMENT_NO_EFFECT,
    BLOCK_NO_EFFECT,
    CONFIDENCE_LOW,
    MODE_AUTO,
    MODE_OFF,
    MODE_SHADOW,
    NEEDS_FLOW_STATUSES,
    ORIGIN_AUTO,
    ORIGIN_EXTERNAL,
    ORIGIN_MANUAL,
    STATUS_AWAITING_CHECK,
    STATUS_CHLORINE_CAP,
    STATUS_HOLD_REJECTED,
    STATUS_LOW_CONFIDENCE,
    STATUS_OFF,
    STATUS_PH_FIRST,
    STATUS_PH_TOO_HIGH,
    STATUS_SAFETY_STOP,
    STATUS_SCALE_UNCONFIRMED,
    STATUS_STOP_SOON,
    STATUS_VERIFYING,
    STATUS_WAITING_EVENING,
    STATUS_WAITING_HOLD,
    UNPRIMED_DOSES,
    ChemistryController,
    Context,
    DoseCommand,
    LoopSettings,
    ProductSettings,
    Reading,
)
from .model.correction import Correction, plan

if TYPE_CHECKING:
    from .coordinator import PoolWiseCoordinator

_LOGGER = logging.getLogger(__name__)

STOP_RETRY_SECONDS = 5
STOP_ATTEMPTS_BEFORE_WARNING = 3
STOP_ATTEMPTS_UNKNOWN = 6  # retries when the controller does not say its state
STOP_ATTEMPTS_MAX = 12  # quick retries; after them the backup check keeps asking
BACKUP_CHECK = timedelta(seconds=30)  # "peristaltic on, pump off", whatever the events
# A stop that could not be called (the action is missing or fails) while the
# pumps are not seen running is tried again with a growing wait.
QUIET_RETRY_SECONDS = (5, 10, 20, 40, 80, 160, 300)
MISSING_ACTION_GRACE = 120  # s without a stop action before the log warns, once
START_TIMEOUT = timedelta(seconds=90)  # a dose asked for must be seen running
OVERRUN_MARGIN = timedelta(minutes=2)
UNKNOWN_DOSE_MAX = timedelta(minutes=45)  # longest dose not asked for by PoolWise
LAST_VALID_MAX_AGE = timedelta(hours=24)
# Statuses in which more pump hours would not let a product be dosed.
NO_CAPACITY_STATUSES = {
    STATUS_CHLORINE_CAP,
    STATUS_PH_FIRST,
    STATUS_PH_TOO_HIGH,
    STATUS_LOW_CONFIDENCE,
    STATUS_VERIFYING,
}
LOG_BEFORE_MAX_AGE = timedelta(minutes=5)  # a dose logged later has no "before"
BOOST_MARGIN_MINUTES = 10.0  # added to a boost started for a manual dose
FLOW_TIMEOUT = timedelta(minutes=5)  # longest wait for the pump to be seen on
WAIT_TICK_SECONDS = 5
SCALE_MIN_DROP = 20.0  # g; less than this is noise of the scale
OWN_ORIGINS = (ORIGIN_AUTO, ORIGIN_MANUAL)
SCALE_LAG = timedelta(seconds=60)  # a scale may report this late
SCALE_CHECK_SHARE = 0.5  # of the dose, before its weight is looked at
UNCOUNTED_WINDOW = timedelta(minutes=10)  # the counter may still move

# Cooperative mode: the hold asked for around each dose.
HOLD_IDS = {PRODUCT_ACID: "dose_acid", PRODUCT_CHLORINE: "dose_chlorine"}
HOLD_PRODUCTS = {hold_id: product for product, hold_id in HOLD_IDS.items()}
HOLD_CHECK_MINUTES = 5.0  # of flow after the mixing wait, for the reading
HOLD_RETRY = timedelta(minutes=10)  # after a refusal
HOLD_ANSWER_TIMEOUT = timedelta(seconds=60)
HOLD_QUIET_ENDS = ("released", "completed", "cancelled", "expired")
LINK_ACCEPTED = "accepted"
REFUSAL_NO_ANSWER = "no_answer"
REFUSAL_TOO_SHORT = "too_short"
REFUSAL_TOO_LONG = "dose_too_long"
REFUSAL_STOP_NOTICE = "stop_notice"
SUN_ENTITY = "sun.sun"

DOSE_IDLE = "idle"
DOSE_DOSING = "dosing"
DOSE_NO_FLOW = "no_flow"
DOSE_PRIMING = "priming"  # running on purpose with its outlet in a container
DOSE_STATES = [DOSE_IDLE, DOSE_DOSING, DOSE_NO_FLOW, DOSE_PRIMING]

# Priming: why a run ended.
PRIME_DONE = "done"
PRIME_TIMEOUT = "timeout"
PRIME_OVER_VOLUME = "over_volume"
PRIME_CANCELLED = "cancelled"
PRIME_NOT_STARTED = "not_started"
PRIME_FAILED = "failed"
PRIME_VOLUME_MARGIN = 1.5  # times the volume asked for before it is cut
# The counter of the controller may still add what was primed this long after.
PRIME_TAIL = timedelta(minutes=2)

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
            dose_fraction=float(options[CONF_DOSE_FRACTION]) / 100.0,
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
            dose_fraction=float(options[CONF_DOSE_FRACTION]) / 100.0,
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
                settle_minutes=float(options[CONF_START_SETTLE_MINUTES]),
                settle_max_minutes=float(options[CONF_START_SETTLE_MAX_MINUTES]),
                settle_tolerance={
                    PRODUCT_ACID: float(options[CONF_START_SETTLE_PH]),
                    PRODUCT_CHLORINE: float(options[CONF_START_SETTLE_ORP]),
                },
                product_gap_minutes=float(options[CONF_PRODUCT_GAP]),
                chlorine_max_ph=float(options[CONF_CHLORINE_MAX_PH]),
            ),
        )
        self.controller.on_counted = self._counted
        # Whether the chlorine may be dosed by itself and how much fits
        # under the cap of free chlorine: worked out at each step.
        self.chlorine_gate: dict[str, Any] | None = None
        self.alerts = Alerts()
        self.statuses: dict[str, str] = dict.fromkeys(PRODUCTS, STATUS_OFF)
        self.proposals: dict[str, float | None] = dict.fromkeys(PRODUCTS)
        self.values: dict[str, float | None] = dict.fromkeys(PRODUCTS)
        # Last reading taken with flow, kept while the pump is stopped.
        self.last_valid: dict[str, tuple[float, datetime]] = {}
        # Interlock: stop sequences in progress and what they found.
        self._stop_timers: dict[str, CALLBACK_TYPE] = {}
        self._unloaded = False
        self._stop_attempts: dict[str, int] = {}
        self.unconfirmed: dict[str, bool] = dict.fromkeys(PRODUCTS, False)
        # A pump seen dosing without flow was told to stop and has not confirmed yet.
        self.stopping: dict[str, bool] = dict.fromkeys(PRODUCTS, False)
        # Stops that could not be called yet, and the stop actions that do not exist.
        self._quiet_timers: dict[str, CALLBACK_TYPE] = {}
        self._quiet_attempts: dict[str, int] = {}
        self._missing: set[str] = set()
        # Stop actions whose last call failed, with the error; the ones the
        # log has warned about since the start.
        self._call_failed: dict[str, str] = {}
        self._failed_warned: set[str] = set()
        self._failed_timer: CALLBACK_TYPE | None = None
        self._was_flowing: bool | None = None  # at the last pump event
        self._missing_unsub: CALLBACK_TYPE | None = None
        self._missing_timer: CALLBACK_TYPE | None = None
        self._missing_warned = False
        self.interlock_trips = 0
        self.last_interlock: dict[str, Any] | None = None
        # Manual doses asked for through the dose action.
        self._changed = asyncio.Event()
        self._manual_busy: set[str] = set()
        self._scale_before: dict[str, float | None] = {}
        self._scale_checked: dict[str, datetime] = {}  # doses whose weight was fine
        self._discarding: set[str] = set()  # pumps being stopped after a discard
        # What the counter may still add for a dose that was discarded.
        self._uncounted: dict[str, tuple[datetime, float]] = {}
        self.last_warning: dict[str, dict[str, Any] | None] = dict.fromkeys(PRODUCTS)
        # Priming: the run in progress (one pump at a time) and the last one.
        self.priming: dict[str, Any] | None = None
        self.last_prime: dict[str, Any] | None = None
        self._prime_timer: CALLBACK_TYPE | None = None
        self._prime_tail: dict[str, tuple[datetime, float]] = {}
        # Cooperative mode: holds asked for, refusals and the stop announced.
        self._hold_asked: dict[str, datetime] = {}
        self.refusals: dict[str, dict[str, Any]] = {}
        self._stop_at: datetime | None = None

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

    def has_pump(self, product: str) -> bool:
        """Whether a product has a dosing pump PoolWise knows anything about.

        A pool can be dosed by hand, or have a pump for one product only:
        without a counter, a pump state or a dose action there is nothing to
        show or to drive for that product.
        """
        return bool(
            self._entity(COUNTER_KEYS, product)
            or self._entity(PUMP_STATE_KEYS, product)
            or self._entity(DOSE_ACTION_KEYS, product)
        )

    def has_bottle(self, product: str) -> bool:
        """Whether the bottle of a product can be tracked (it has a counter)."""
        return bool(self._entity(COUNTER_KEYS, product))

    def mode(self, product: str) -> str:
        """Mode of a product: off, shadow or auto."""
        if not self.has_pump(product) or self.out_of_service(product):
            return MODE_OFF
        return self._coordinator.live.get(MODE_SETTINGS[product], MODE_OFF)

    def out_of_service(self, product: str) -> bool:
        """Whether the pump of a product was set aside: nothing is dosed by it.

        The mode chosen is kept and comes back when the pump is in service
        again; a dose asked for by hand still goes through, to prime it.
        """
        return bool(self._coordinator.live.get(OUT_OF_SERVICE_SETTINGS[product]))

    @property
    def interlock_all(self) -> bool:
        """Whether doses PoolWise did not ask for are stopped without flow too."""
        return bool(self._options.get(CONF_INTERLOCK_ALL_DOSES, True))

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
            "last_warning": dict(self.last_warning),
            "last_prime": self.last_prime,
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
        # A run of priming never outlives a restart: the interlock is back.
        self.last_prime = data.get("last_prime")
        self.last_warning = {
            product: (data.get("last_warning") or {}).get(product)
            for product in PRODUCTS
        }

    # --- sources -----------------------------------------------------------
    def flow(self) -> bool:
        """Whether water is flowing, read now. Unknown counts as "no"."""
        return self._coordinator.read_pump_running() is True

    @property
    def interlock_alarm(self) -> bool:
        """A peristaltic pump was told to stop without flow and has not confirmed."""
        return any(self.unconfirmed.values()) or any(self.stopping.values())

    def peristaltic(self, product: str) -> bool | None:
        """State of a peristaltic pump: on, off, or None if it is not known."""
        return read_bool(self._hass, self._entity(PUMP_STATE_KEYS, product))

    def known(self, product: str) -> tuple[float, datetime] | None:
        """The newest reading that stands for the water, and when it was taken.

        The last one taken with flow (corrected by the flow offset), or the
        one of the probe at rest once it has settled, which is the reference
        of that correction. The loop never doses from the second: see
        ``values``.
        """
        last = self.last_valid.get(product)
        rest = self._coordinator.flow_offset.rest(product)
        if rest is not None and (last is None or rest[1] > last[1]):
            return rest
        return last

    def at_rest(self, product: str) -> bool:
        """Whether ``known`` is a reading taken with the pump stopped."""
        known = self.known(product)
        return known is not None and known is not self.last_valid.get(product)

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
        # Both the "pump running" source and the pump switch: the switch going
        # off is no flow at once, before a power sensor notices.
        pumps = {
            self._coordinator.pump_running_entity,
            self._options.get(CONF_PUMP_SWITCH),
        }
        pumps.discard(None)
        if pumps:
            entry.async_on_unload(
                async_track_state_change_event(
                    self._hass, sorted(pumps), self._pump_event
                )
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
        # The events are not the only guard: a periodic check as well.
        entry.async_on_unload(
            async_track_time_interval(self._hass, self._backup_check, BACKUP_CHECK)
        )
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
        self._unloaded = True
        if self.priming is not None:
            # The entry goes away during a run of priming: the pump is
            # asked to stop, and the interlock is whole again.
            product, self.priming = self.priming["product"], None
            self._hass.async_create_task(self._async_call_stop(product))
        self._cancel_prime_timer()
        for cancel in (*self._stop_timers.values(), *self._quiet_timers.values()):
            cancel()
        self._stop_timers.clear()
        self._quiet_timers.clear()
        for name in ("_missing_unsub", "_missing_timer", "_failed_timer"):
            if (cancel := getattr(self, name)) is not None:
                cancel()
                setattr(self, name, None)

    # --- interlock ---------------------------------------------------------
    @callback
    def _pump_event(self, _event: Event[EventStateChangedData]) -> None:
        """The "pump running" source changed."""
        self._changed.set()
        was_flowing, self._was_flowing = self._was_flowing, self.flow()
        if self._was_flowing:
            return
        now = dt_util.utcnow()
        for product in PRODUCTS:
            if self.is_priming(product):
                continue  # its outlet is in a container
            dose = self.controller.states[product].active
            if self.peristaltic(product) is not False or dose is not None:
                self._trip(product, now, "pump_stopped")
            elif (
                self.interlock_all
                and product not in self._stop_timers
                # Once per stop of the pump: a power sensor that keeps
                # reporting a stopped pump is not a new stop each time.
                and was_flowing is not False
            ):
                # Nothing is seen dosing, but the state of a pump can arrive
                # late: the stop action is called anyway, quietly.
                self._quiet_stop(product)

    @callback
    def _peristaltic_event(
        self, product: str, _event: Event[EventStateChangedData]
    ) -> None:
        """The state of a peristaltic pump changed."""
        now = dt_util.utcnow()
        running = self.peristaltic(product)
        if self.is_priming(product):
            self._prime_seen(running)
            self._coordinator.async_evaluate()
            return
        if running is True and not self.flow():
            self._trip(product, now, "dosing_without_flow")
        elif running is False and product in self._stop_timers:
            # The controller confirms the stop: no need to wait for the next check.
            self._stop_timers.pop(product)()
            self._stop_confirmed(product)
        elif running is False and (self.stopping[product] or self.unconfirmed[product]):
            self._clear_alarm(product)
        if running is True:
            self._seen_running(product, now)
        elif running is False:
            self._seen_stopped(product, now)
        self._coordinator.async_evaluate()

    @callback
    def _trip(self, product: str, now: datetime, reason: str) -> None:
        """Stop a peristaltic pump because water is not flowing."""
        if self.is_priming(product):
            return  # priming: its outlet is in a container, not in the pipe
        dose = self.controller.states[product].active
        own = dose is not None and dose.origin in OWN_ORIGINS
        if not own and not self.interlock_all:
            return  # the user chose to leave the doses of others alone
        during_dose = dose is not None or self.peristaltic(product) is True
        if self.unconfirmed[product] and product not in self._stop_timers:
            # Every quick retry was spent on this pump already: it is in alarm
            # and the backup check keeps asking. Not a new trip.
            return
        if (
            product not in self._stop_timers
            and during_dose
            and not self.stopping[product]
        ):
            self.interlock_trips += 1
            self.last_interlock = {
                "at": now.isoformat(),
                "product": product,
                "reason": reason,
                "during_dose": during_dose,
                "origin": dose.origin if dose is not None else ORIGIN_EXTERNAL,
                "mode": self.mode(product),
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
        if during_dose and not self.stopping[product]:
            # The alarm is on from now until the controller confirms the stop.
            self.stopping[product] = True
            self._coordinator.async_update_listeners()
        self._cancel_quiet(product)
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
            if attempts >= STOP_ATTEMPTS_MAX:
                # Still running after every quick retry: the alarm stays on and
                # the backup check keeps asking, at its own pace.
                self._stop_attempts.pop(product, None)
                self.unconfirmed[product] = True
                _LOGGER.error(
                    "Interlock: the %s pump still runs without flow after %d "
                    "stop requests; check the controller",
                    product,
                    attempts,
                )
                self._notify(
                    f"interlock_unconfirmed_{product}",
                    "interlock_stuck",
                    product=product,
                )
                self._coordinator.async_update_listeners()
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
        if self._unloaded:
            # The entry is going away (a dose was cut by it): the stop is
            # asked for, and nothing is left behind to ask again.
            return
        self._stop_timers[product] = async_call_later(
            self._hass,
            STOP_RETRY_SECONDS,
            partial(self._stop_attempt, product),
        )

    @callback
    def _stop_confirmed(self, product: str, confirmed: bool = True) -> None:
        self._stop_attempts.pop(product, None)
        if confirmed:
            # Seen stopped (or water flows again): the alarm clears.
            self.unconfirmed[product] = False
            self.stopping[product] = False
        now = dt_util.utcnow()
        if self.controller.states[product].active is not None:
            self._end_dose(product, now)
        self._coordinator.async_evaluate()

    @callback
    def _clear_alarm(self, product: str) -> None:
        """The pump is seen stopped (or water flows) after an unconfirmed stop."""
        self.unconfirmed[product] = False
        self.stopping[product] = False
        self._coordinator.async_evaluate()

    @callback
    def _backup_check(self, _now: datetime | None = None) -> None:
        """Every 30 s: a peristaltic pump on with the pump off, whatever the events.

        It catches what no state change told (an event lost, a pump that
        "stays on"), keeps asking a pump that never confirmed to stop, and
        clears the alarm once it is seen stopped.
        """
        now = dt_util.utcnow()
        flowing = self.flow()
        for product in PRODUCTS:
            if product in self._stop_timers:
                continue  # a stop sequence is at it
            running = self.peristaltic(product)
            alarmed = self.stopping[product] or self.unconfirmed[product]
            if flowing or running is False:
                if alarmed:
                    self._clear_alarm(product)
            elif alarmed:
                self._hass.async_create_task(self._async_call_stop(product))
            elif running is True:
                self._trip(product, now, "periodic_check")

    # --- calling the stop action ---------------------------------------------
    async def _async_call_stop(self, product: str) -> bool:
        """Call the stop action of a product; whether the call went through."""
        action = self._entity(STOP_ACTION_KEYS, product)
        if not action or "." not in action:
            return True  # nothing to call
        domain, name = action.split(".", 1)
        if not self._hass.services.has_service(domain, name):
            self._action_missing(product, action)
            return False
        try:
            await self._hass.services.async_call(domain, name, {}, blocking=True)
        except Exception as err:  # the retry will call it again
            self._call_failed_now(product, action, err)
            return False
        self._call_failed.pop(product, None)
        return True

    @callback
    def _call_failed_now(self, product: str, action: str, err: Exception) -> None:
        """A stop action exists but could not be called (controller offline).

        Like an action that does not exist yet: at start-up the controller
        connects after PoolWise, and with no pump dosing that is not worth a
        warning. The log warns once, at once if a pump is seen dosing without
        flow, else only if the calls still fail after the grace time.
        """
        first = product not in self._call_failed
        self._call_failed[product] = f"{action}: {err}"
        urgent = (
            self.stopping[product]
            or self.unconfirmed[product]
            or self.peristaltic(product) is True
        )
        if urgent:
            self._warn_call_failed(product)
        elif (
            first
            and self._failed_timer is None
            and not self._failed_warned.issuperset(self._call_failed)
        ):
            self._failed_timer = async_call_later(
                self._hass, MISSING_ACTION_GRACE, self._failed_grace_over
            )
        _LOGGER.debug("Could not call %s: %s", action, err)

    @callback
    def _failed_grace_over(self, _now: datetime | None = None) -> None:
        self._failed_timer = None
        if self.flow():
            return  # water flows: nothing needs stopping
        for product in list(self._call_failed):
            self._warn_call_failed(product)

    @callback
    def _warn_call_failed(self, product: str) -> None:
        if product in self._failed_warned or product not in self._call_failed:
            return
        self._failed_warned.add(product)
        _LOGGER.warning(
            "Could not call %s. PoolWise keeps trying", self._call_failed[product]
        )

    @callback
    def _quiet_stop(self, product: str) -> None:
        """Ask a pump not seen dosing to stop; try again if it cannot be asked."""
        self._cancel_quiet(product)
        self._quiet_attempts[product] = 0
        self._hass.async_create_task(self._async_quiet_stop(product))

    async def _async_quiet_stop(self, product: str) -> None:
        if await self._async_call_stop(product):
            self._quiet_attempts.pop(product, None)
            return
        if product in self._stop_timers or product in self._quiet_timers:
            return
        attempt = self._quiet_attempts.get(product, 0)
        self._quiet_attempts[product] = attempt + 1
        delay = QUIET_RETRY_SECONDS[min(attempt, len(QUIET_RETRY_SECONDS) - 1)]
        self._quiet_timers[product] = async_call_later(
            self._hass, delay, partial(self._quiet_retry, product)
        )

    @callback
    def _quiet_retry(self, product: str, _now: datetime | None = None) -> None:
        self._quiet_timers.pop(product, None)
        if self.flow() or product in self._stop_timers:
            self._quiet_attempts.pop(product, None)
            return  # water flows again, or a stop sequence took over
        self._hass.async_create_task(self._async_quiet_stop(product))

    @callback
    def _cancel_quiet(self, product: str) -> None:
        if cancel := self._quiet_timers.pop(product, None):
            cancel()
        self._quiet_attempts.pop(product, None)

    @callback
    def _action_missing(self, product: str, action: str) -> None:
        """A stop action does not exist (yet): wait for it to be registered.

        At start-up the dosing controller connects after PoolWise: that is
        not worth a warning. The log warns once per start, and only if a
        pump is seen dosing without flow or the action stays away.
        """
        self._missing.add(product)
        if self._missing_unsub is None:
            self._missing_unsub = self._hass.bus.async_listen(
                EVENT_SERVICE_REGISTERED, self._service_registered
            )
        if self.stopping[product] or self.peristaltic(product) is True:
            self._warn_missing()
        elif self._missing_timer is None and not self._missing_warned:
            self._missing_timer = async_call_later(
                self._hass, MISSING_ACTION_GRACE, self._missing_grace_over
            )
        _LOGGER.debug("Stop action %s is not registered yet", action)

    @callback
    def _missing_grace_over(self, _now: datetime | None = None) -> None:
        self._missing_timer = None
        if self._missing:
            self._warn_missing()

    @callback
    def _warn_missing(self) -> None:
        if self._missing_warned:
            return
        self._missing_warned = True
        actions = sorted(
            str(self._entity(STOP_ACTION_KEYS, product)) for product in self._missing
        )
        _LOGGER.warning(
            "The stop action of the dosing controller does not exist (%s): the "
            "interlock cannot stop it. It will be called as soon as it is registered",
            ", ".join(actions),
        )

    @callback
    def _service_registered(self, event: Event) -> None:
        """A service appeared: if it is a stop action that was missing, use it now."""
        registered = f"{event.data.get('domain')}.{event.data.get('service')}"
        found = [
            product
            for product in self._missing
            if self._entity(STOP_ACTION_KEYS, product) == registered
        ]
        if not found:
            return
        for product in found:
            self._missing.discard(product)
            self._interlock_check(product, "controller_available")
        if not self._missing:
            for name in ("_missing_unsub", "_missing_timer"):
                if (cancel := getattr(self, name)) is not None:
                    cancel()
                    setattr(self, name, None)

    @callback
    def _interlock_check(self, product: str, reason: str) -> None:
        """Evaluate the interlock of a product again, now that it can be stopped."""
        if self.flow() or self.is_priming(product):
            return
        dose = self.controller.states[product].active
        if product in self._stop_timers:
            self._hass.async_create_task(self._async_call_stop(product))
        elif self.peristaltic(product) is True or dose is not None:
            self._trip(product, dt_util.utcnow(), reason)
        elif self.stopping[product] or self.unconfirmed[product]:
            self._hass.async_create_task(self._async_call_stop(product))
        elif self.interlock_all:
            self._quiet_stop(product)

    # --- what the peristaltic pumps do --------------------------------------
    def _before(self, product: str, now: datetime) -> float | None:
        """Reading to compare a dose against: the plateau it starts from.

        The median of the last minutes of valid readings, so one odd reading
        (the probe jumps when the pump starts or stops) does not count; else
        the last one taken with flow.
        """
        plateau, _ = self.controller.plateau(product, now)
        if plateau is not None:
            return plateau
        if (value := self.values.get(product)) is not None:
            return value
        last = self.last_valid.get(product)
        max_age = timedelta(minutes=float(self._options[CONF_READING_MAX_AGE]))
        if last is not None and now - last[1] <= max_age:
            return last[0]
        return None

    @callback
    def _weigh(self, product: str) -> None:
        """Note what the bottle weighs as a dose starts (if it has a scale)."""
        state = self.controller.states[product]
        if state.active is None and state.pending is None:
            # A dose given while another one mixes is checked with it, and
            # so against the weight the first one started from.
            self._scale_before[product] = self.scale(product)

    def _left_bottle(self, product: str, expected: float) -> bool | None:
        """Whether the scale says the liquid of a dose left the bottle."""
        before = self._scale_before.get(product)
        after = self.scale(product)
        if before is None or after is None:
            return None
        return before - after >= max(SCALE_MIN_DROP, 0.3 * expected)

    def _seen_running(self, product: str, now: datetime) -> None:
        self._weigh(product)
        self.controller.start_dose(
            product,
            now,
            self._before(product, now),
            own=False,
            ph=self.values.get(PRODUCT_ACID),
            temperature=self._coordinator.water.value,
            seen_running=True,
            origin=ORIGIN_EXTERNAL,
            mode=self.mode(product),
        )
        self._changed.set()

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
        self._changed.set()

    @callback
    def on_volume(self, product: str, now: datetime, day: date, volume: float) -> float:
        """The counter of the controller moved; returns the volume counted."""
        primed = self._take_primed(product, now, volume)
        if primed > 0:
            # Priming is not a dose: it leaves no trace in the statistics,
            # in what is learned or in the bottle.
            self._give_back(product, day, primed)
            volume -= primed
            if volume <= 0:
                return 0.0
        ignored = self._take_uncounted(product, now, volume)
        if ignored > 0:
            # The pump turned, but the scale said nothing left the bottle.
            self._give_back(product, day, ignored)
            volume -= ignored
            if volume <= 0:
                return 0.0
        state = self.controller.states[product]
        if state.active is None and state.pending is None:
            # Dosed by something else, with no pump state to tell when.
            self._coordinator.probes.on_dose_ended(product, now)
        self.controller.add_volume(
            product, now, day, volume, self._before(product, now)
        )
        return volume

    def _give_back(self, product: str, day: date, volume: float) -> None:
        """A volume the counter added never left the bottle."""
        bottle = self._coordinator.bottles[product]
        bottle.discard(day, volume)
        bottle.consumed_ml = max(bottle.consumed_ml - volume, 0.0)
        bottle.total_ml = max(bottle.total_ml - volume, 0.0)

    def _take_uncounted(self, product: str, now: datetime, volume: float) -> float:
        """Part of a counter step that belongs to a dose that was discarded."""
        found = self._uncounted.get(product)
        if found is None:
            return 0.0
        until, left = found
        if now > until or left <= 0:
            self._uncounted.pop(product, None)
            return 0.0
        taken = min(left, volume)
        self._uncounted[product] = (until, left - taken)
        return taken

    @callback
    def _reconcile(self, now: datetime) -> None:
        """Bring the doses in progress in line with what the pumps do."""
        for product in PRODUCTS:
            dose = self.controller.states[product].active
            running = self.peristaltic(product)
            known = self._entity(PUMP_STATE_KEYS, product) is not None
            if self.is_priming(product):
                self._prime_seen(running, now)
                continue
            if running is not True:
                self._discarding.discard(product)
            if dose is None:
                if running is True and product not in self._discarding:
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

    def _counted(self, product: str, volume_ml: float) -> None:
        """A volume was counted as dosed: the chlorine goes to the sum of
        what was added since the last test."""
        if product == PRODUCT_CHLORINE:
            self._coordinator.care.on_chlorine_dosed(volume_ml, dt_util.utcnow())

    def _chlorine_gate(self, now: datetime) -> tuple[dict[str, str], dict[str, float]]:
        """What the cap of free chlorine lets the loop do, for its context.

        Only for a chlorine that PoolWise doses or would dose (automatic or
        shadow): the dose asked for by the user and the shock do not pass
        through the loop.
        """
        self.chlorine_gate = None
        if self.mode(PRODUCT_CHLORINE) not in (MODE_AUTO, MODE_SHADOW):
            return {}, {}
        gate = self._coordinator.care.chlorine_gate(now)
        self.chlorine_gate = gate
        if gate["status"] is not None:
            return {PRODUCT_CHLORINE: gate["status"]}, {}
        return {}, {PRODUCT_CHLORINE: float(gate["room_ml"])}

    def capped(self, product: str) -> bool:
        """Whether a product is not dosed for the cap of free chlorine or
        for want of a test: more hours of pump would change nothing."""
        return (
            product == PRODUCT_CHLORINE
            and self.chlorine_gate is not None
            and self.chlorine_gate["status"] is not None
        )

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
        self._check_scales(now, day)
        self._release_holds(now)
        for product in PRODUCTS:
            pending = self.controller.states[product].pending
            if pending is not None:
                pending.left_bottle = self._left_bottle(product, pending.volume_ml)

        ctx = Context(
            pump_running=flowing,
            flow_since=coordinator.pump_running_since,
            # Corrected by what each probe reads more with flow.
            readings={
                p: coordinator.flow_offset.correct(
                    p, self._reading(p), now, coordinator.pump_running
                )
                for p in PRODUCTS
            },
            modes={p: self.mode(p) for p in PRODUCTS},
            master=self.master,
            configured={p: self.configured(p) for p in PRODUCTS},
            bottle_empty={p: coordinator.bottles[p].empty for p in PRODUCTS},
            confidence=coordinator.dosing_confidence(),
            verifying=coordinator.probes_verifying(),
            temperature=coordinator.water.value,
            day=day,
            held=self._held(now),
        )
        ctx.gates, ctx.limits = self._chlorine_gate(now)
        result = self.controller.evaluate(now, ctx)
        self.statuses = result.statuses
        self.proposals = result.proposals
        self.values = result.values
        for product, value in result.values.items():
            if value is not None:
                self.last_valid[product] = (value, now)
        for command in result.commands:
            probe = PRODUCT_PROBE[command.product]
            if coordinator.big_correction(
                command.product
            ) and not coordinator.probes.has_reference(probe, now):
                # A large correction: the probe is checked first (see the
                # task list); a wrong reading would mean a lot of product.
                self.statuses[command.product] = STATUS_AWAITING_CHECK
                continue
            gate = self._hold_gate(command.product, command.volume_ml, now)
            if gate is not None:
                # Not started: the loop proposes it again at the next step.
                self.statuses[command.product] = gate
                continue
            if self.priming is not None:
                continue  # a pump is being primed: proposed again afterwards
            self._execute(command, now, own=True)
        for event in result.events:
            self._notify_event(event)
        self._update_alarms(now)
        self._changed.set()

    @callback
    def _execute(
        self,
        command: DoseCommand,
        now: datetime,
        own: bool,
        origin: str | None = None,
        minutes: int | None = None,
    ) -> None:
        """Start a dose: tell the controller now, call the action right after."""
        product = command.product
        if minutes is None:
            minutes = self.duration_minutes(product, command.volume_ml)
        self._weigh(product)
        self.controller.start_dose(
            product,
            now,
            self._before(product, now),
            own=own,
            commanded_ml=command.volume_ml,
            duration_minutes=minutes,
            ph=self.values.get(PRODUCT_ACID),
            temperature=self._coordinator.water.value,
            origin=origin or (ORIGIN_AUTO if own else ORIGIN_MANUAL),
            mode=self.mode(product),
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

    # --- cooperative mode: holds, stop notices, the evening -----------------
    def _sun_up(self) -> bool | None:
        sun = self._hass.states.get(SUN_ENTITY)
        if sun is None:
            return None
        return sun.state == "above_horizon"

    def defer_evening(self, product: str, now: datetime) -> bool:
        """Chlorine waits for the sun to go down: it lasts longer in the water.

        Only with the pump in the hands of the energy coordinator (which can
        be asked for a run at dusk), never with the water very bad, and not
        with the saving policy, which asks for no run at all.
        """
        if product != PRODUCT_CHLORINE or not self._options.get(CONF_CHLORINE_EVENING):
            return False
        link = self._coordinator.link
        if not link.managed or link.very_bad or not link.allows_requests:
            return False
        return self._sun_up() is True

    def evening_due(self, product: str, now: datetime) -> bool:
        """The chlorine kept for the evening can be given now."""
        if product != PRODUCT_CHLORINE or not self._options.get(CONF_CHLORINE_EVENING):
            return False
        return self._coordinator.link.managed and self._sun_up() is False

    def _refuse(self, product: str, reason: str | None, now: datetime) -> None:
        self.refusals[product] = {
            "reason": reason or "rejected",
            "at": now.isoformat(),
            "retry_at": (now + HOLD_RETRY).isoformat(),
        }
        _LOGGER.info(
            "The %s dose waits: the hold was not granted (%s)", product, reason
        )

    def refusal(
        self, product: str, now: datetime | None = None
    ) -> dict[str, Any] | None:
        """The refusal that keeps a product from being dosed now."""
        found = self.refusals.get(product)
        if found is None:
            return None
        now = now or dt_util.utcnow()
        if datetime.fromisoformat(found["retry_at"]) <= now:
            return None
        return found

    def refusal_text(self, product: str) -> str:
        """Why a dose was not allowed, in words."""
        found = self.refusals.get(product) or {}
        return refusal_reason(self._hass, found.get("reason"))

    def _held(self, now: datetime) -> dict[str, str]:
        """Products that must not be dosed now, whatever the loop says."""
        coordinator = self._coordinator
        link, care = coordinator.link, coordinator.care
        held: dict[str, str] = {}
        pause = coordinator.dosing_pause()
        for product in PRODUCTS:
            if link.safety is not None:
                held[product] = STATUS_SAFETY_STOP
            elif pause is not None:
                # The pool is being cleaned, or it rains hard.
                held[product] = pause
            elif product in care.unconfirmed_scale:
                held[product] = STATUS_SCALE_UNCONFIRMED
            elif not link.managed:
                continue
            elif (refusal := self.refusal(product, now)) is not None:
                held[product] = (
                    STATUS_STOP_SOON
                    if refusal["reason"] == REFUSAL_STOP_NOTICE
                    else STATUS_HOLD_REJECTED
                )
            elif self.defer_evening(product, now):
                held[product] = STATUS_WAITING_EVENING
        return held

    def _hold_gate(
        self, product: str, volume: float, now: datetime, minutes: int | None = None
    ) -> str | None:
        """Ask for the pump not to be stopped during a dose.

        None: the dose may start. Else the status to show while it waits.
        Outside the cooperative mode nothing is asked for and nothing waits.
        """
        link = self._coordinator.link
        if not link.managed:
            return None
        if minutes is None:
            minutes = self.duration_minutes(product, volume)
        dose_end = now + timedelta(minutes=minutes)
        cap = now + timedelta(minutes=float(self._options[CONF_HOLD_MAX]))
        wanted = min(
            dose_end
            + self.controller.mixing(product)
            + timedelta(minutes=HOLD_CHECK_MINUTES),
            cap,
        )
        hold_id = HOLD_IDS[product]
        stop_first = self._stop_at is not None and now < self._stop_at < dose_end
        rejected = STATUS_STOP_SOON if stop_first else STATUS_HOLD_REJECTED
        if cap < dose_end:
            # Longer than any hold: it could be cut at any moment.
            self._refuse(product, REFUSAL_TOO_LONG, now)
            return rejected
        hold = link.holds.get(hold_id)
        if hold is None:
            self._hold_asked[product] = now
            before = self.refusals.get(product)
            hold = link.request_hold(hold_id, wanted, f"dose_{product}")
            if hold is None:
                if self.refusals.get(product) is before:
                    # No answer said why (not sent, session lost).
                    self._refuse(
                        product,
                        REFUSAL_STOP_NOTICE if stop_first else "not_sent",
                        now,
                    )
                elif stop_first:
                    self.refusals[product]["reason"] = REFUSAL_STOP_NOTICE
                return rejected
        if hold.status != LINK_ACCEPTED:
            asked = self._hold_asked.get(product, now)
            if now - asked > HOLD_ANSWER_TIMEOUT:
                link.release_hold(hold_id)
                self._refuse(product, REFUSAL_NO_ANSWER, now)
                return rejected
            return STATUS_WAITING_HOLD
        until = hold.accepted_until or hold.until
        if until < dose_end:
            # Granted, but cut shorter than the dose itself.
            link.release_hold(hold_id)
            self._refuse(product, REFUSAL_TOO_SHORT, now)
            return rejected
        self.refusals.pop(product, None)
        return None

    @callback
    def _release_holds(self, now: datetime) -> None:
        """A hold ends with its dose: given and checked, failed or stopped."""
        link = self._coordinator.link
        for product in PRODUCTS:
            hold_id = HOLD_IDS[product]
            if hold_id not in link.holds or product in self._manual_busy:
                continue
            state = self.controller.states[product]
            asked = self._hold_asked.get(product)
            waiting = asked is not None and now - asked <= HOLD_ANSWER_TIMEOUT
            if state.active is None and state.pending is None and not waiting:
                link.release_hold(hold_id)

    @callback
    def on_stop_notice(self, at: datetime) -> None:
        """The coordinator will stop the pump at a time."""
        self._stop_at = at
        self._changed.set()

    @callback
    def on_hold_over(self, hold_id: str, status: str, reason: str | None) -> None:
        """A hold was refused, broken or ended by the coordinator."""
        product = HOLD_PRODUCTS.get(hold_id)
        if product is None:
            return
        now = dt_util.utcnow()
        if status != "rejected" and reason in HOLD_QUIET_ENDS:
            return
        self._refuse(product, reason, now)
        if self.controller.states[product].active is not None:
            # The pump may stop at any moment: do not keep dosing into it.
            _LOGGER.warning(
                "The hold of the %s dose was broken (%s): stopping the dose",
                product,
                reason,
            )
            self._stop_now(product)
        self._changed.set()

    @callback
    def _stop_now(self, product: str) -> None:
        """Start the stop sequence of a peristaltic pump."""
        self._cancel_quiet(product)
        self._stop_attempts[product] = 0
        self._stop_attempt(product)

    @callback
    def stop_all(self, reason: str) -> None:
        """Stop both peristaltic pumps now (the filtration pump has no flow)."""
        for product in PRODUCTS:
            active = self.controller.states[product].active is not None
            if active or self.peristaltic(product) is True:
                _LOGGER.warning("Stopping the %s pump: %s", product, reason)
                self._stop_now(product)
                self._coordinator.link.release_hold(HOLD_IDS[product])

    async def async_wait_free(
        self, product: str, timeout: timedelta = timedelta(hours=2)
    ) -> None:
        """Wait until a dose of a product can be started."""

        def _free() -> bool:
            return not self._manual_busy and not self._busy(product, dt_util.utcnow())

        if not await self._async_wait(_free, dt_util.utcnow() + timeout):
            raise self._failure("dose_busy")

    # --- doses checked by weight -------------------------------------------
    @callback
    def _check_scales(self, now: datetime, day: date) -> None:
        """A dose whose weight does not leave the bottle is stopped."""
        coordinator = self._coordinator
        tolerance = float(self._options[CONF_SCALE_TOLERANCE]) / 100.0
        for product in PRODUCTS:
            if self._entity(SCALE_KEYS, product) is None:
                continue
            weight = self.scale(product)
            coordinator.care.scale_missing(product, weight is None)
            state = self.controller.states[product]
            dose = state.active or state.pending
            if (
                dose is None
                or dose.origin not in OWN_ORIGINS
                or not dose.commanded_ml
                or not dose.duration_minutes
                or self._scale_checked.get(product) == dose.started_at
            ):
                continue
            before = self._scale_before.get(product)
            density = coordinator.density(product)
            if weight is None or before is None or not density:
                continue
            # Only a weight the scale reported after the liquid should have
            # gone says anything: a scale that reports now and then is not
            # read as "nothing left the bottle".
            reported = self._scale_reported(product)
            if reported is None:
                continue
            total = timedelta(minutes=float(dose.duration_minutes))
            if dose.ended_at is not None and reported >= dose.ended_at:
                share = min((dose.ended_at - dose.started_at) / total, 1.0)
                final = True
            else:
                seen = min(reported, dose.ended_at or reported)
                share = min((seen - dose.started_at - SCALE_LAG) / total, 1.0)
                final = False
                if share < SCALE_CHECK_SHARE:
                    continue
            expected = float(dose.commanded_ml) * density * share
            if expected < 2.0 * SCALE_MIN_DROP:
                continue  # too little for a scale to tell
            dropped = before - weight
            if dropped >= expected * (1.0 - tolerance):
                if final:
                    self._scale_checked[product] = dose.started_at
                continue
            self._scale_failed(product, expected, dropped, now, day)

    def _scale_reported(self, product: str) -> datetime | None:
        """When the scale of a product last reported its weight."""
        state = get_state(self._hass, self._entity(SCALE_KEYS, product))
        return None if state is None else state.last_reported

    @callback
    def _scale_failed(
        self, product: str, expected: float, dropped: float, now: datetime, day: date
    ) -> None:
        coordinator = self._coordinator
        _LOGGER.warning(
            "The %s bottle lost %.0f g of the %.0f g expected: air in the "
            "line or an empty bottle; the dose is stopped and not counted",
            product,
            dropped,
            expected,
        )
        if self.controller.states[product].active is not None:
            self._discarding.add(product)
            self._stop_now(product)
        state = self.controller.states[product]
        dose = state.active or state.pending
        commanded = float(dose.commanded_ml or 0.0) if dose is not None else 0.0
        counted = self.controller.discard_dose(product, now)
        if counted > 0:
            self._give_back(product, day, counted)
        if commanded > counted:
            self._uncounted[product] = (
                now + UNCOUNTED_WINDOW,
                commanded - counted,
            )
        coordinator.link.release_hold(HOLD_IDS[product])
        coordinator.care.scale_unconfirmed(product, expected, dropped, now)

    # --- manual doses ------------------------------------------------------
    def scale(self, product: str) -> float | None:
        """Weight of the bottle of a product, in grams, if it sits on a scale."""
        entity_id = self._entity(SCALE_KEYS, product)
        state = get_state(self._hass, entity_id)
        value = parse_float(state)
        if state is None or value is None:
            return None
        unit = str(state.attributes.get("unit_of_measurement") or "").lower()
        return value * 1000.0 if unit in ("kg", "l") else value

    def suggested(self, product: str) -> float | None:
        """Dose PoolWise would give by hand now, in mL (None: nothing to do).

        For the acid it is the dose of the carbonate model when the volume
        of the pool is known; else, and for the chlorine, the dose the loop
        would give from the response it has learned.
        """
        coordinator = self._coordinator
        if coordinator.probes.unreliable(PRODUCT_PROBE[product]) is not None:
            return None  # never from a probe that is not trusted
        if product == PRODUCT_ACID:
            suggestion = coordinator.suggested_acid()
            if suggestion["value"] is not None:
                if coordinator.acid_product.dry:
                    return None
                return float(suggestion["value"]) or None
        value = self.values.get(product)
        if value is None:
            last = self.known(product)
            if last is None or dt_util.utcnow() - last[1] > LAST_VALID_MAX_AGE:
                return None
            value = last[0]
        settings = self.controller.settings[product]
        if settings.error(value) <= settings.hysteresis:
            return None
        ph = self.values.get(PRODUCT_ACID) if product == PRODUCT_CHLORINE else None
        return self.controller.dose_for(product, value, ph, coordinator.water.value)

    def _refusal(self, key: str, **placeholders: str) -> ServiceValidationError:
        return ServiceValidationError(
            translation_domain=DOMAIN,
            translation_key=key,
            translation_placeholders=placeholders,
        )

    def _failure(self, key: str, **placeholders: str) -> HomeAssistantError:
        return HomeAssistantError(
            translation_domain=DOMAIN,
            translation_key=key,
            translation_placeholders=placeholders,
        )

    def _busy(self, product: str, now: datetime) -> bool:
        other = PRODUCT_CHLORINE if product == PRODUCT_ACID else PRODUCT_ACID
        states = self.controller.states
        gap = timedelta(minutes=self.controller.loop.product_gap_minutes)
        other_end = states[other].last_end
        return (
            self.priming is not None
            or states[product].active is not None
            or states[other].active is not None
            or self.peristaltic(product) is True
            or self.peristaltic(other) is True
            or (other_end is not None and now - other_end < gap)
        )

    @callback
    def _wake(self, _now: datetime) -> None:
        self._changed.set()

    async def _async_wait(
        self, condition: Callable[[], bool], until: datetime | None = None
    ) -> bool:
        """Wait for a condition, looking again at every change and tick."""
        while not condition():
            if until is not None and dt_util.utcnow() >= until:
                return False
            self._changed.clear()
            cancel = async_call_later(self._hass, WAIT_TICK_SECONDS, self._wake)
            try:
                await self._changed.wait()
            finally:
                cancel()
        return True

    def _flow_minutes(self, now: datetime) -> float | None:
        """Minutes the water has been flowing, None when it is not."""
        since = self._coordinator.pump_running_since
        if not self.flow() or since is None:
            return None
        return (now - since).total_seconds() / 60.0

    async def async_manual_dose(
        self,
        product: str,
        volume: float | None = None,
        *,
        use_suggested: bool = False,
        half: bool = True,
        duration_min: float | None = None,
        over_limit: bool = False,
    ) -> dict[str, Any]:
        """Dose by hand, safely: with flow, within the limits, and checked.

        With the filtration pump stopped a boost is started (it takes the
        pump from its manager and hands it back) that covers the dose, the
        mixing time and a valid reading. The dose only starts once the water
        has been flowing for a while. The call returns when the dose ends,
        and fails if the dose could not be given or was stopped.
        """
        coordinator = self._coordinator
        now = dt_util.utcnow()
        settings = self.controller.settings[product]
        state = self.controller.states[product]

        if not self._entity(DOSE_ACTION_KEYS, product):
            raise self._refusal("dose_not_configured")
        if coordinator.bottles[product].empty and self.has_bottle(product):
            raise self._refusal("dose_bottle_empty")
        if state.blocked is not None or product in coordinator.care.unconfirmed_scale:
            raise self._refusal("dose_blocked")
        if coordinator.link.safety is not None:
            raise self._refusal("dose_safety_stop")
        if coordinator.cleaning.active:
            raise self._refusal("dose_cleaning")
        if coordinator.probe_confidence().get(
            product
        ) == CONFIDENCE_LOW or coordinator.probes_verifying().get(product):
            raise self._refusal("dose_probe_not_trusted")
        if use_suggested and coordinator.probes.unreliable(PRODUCT_PROBE[product]):
            # A suggested dose is worked out from the probe: not from this one.
            raise self._refusal("dose_probe_not_trusted")
        remaining = self.controller.remaining_today(product)
        if use_suggested:
            suggested = self.suggested(product)
            if not suggested:
                raise self._refusal("dose_no_suggestion")
            volume = suggested / 2.0 if half else suggested
            # A suggestion is cut to what the limits allow.
            volume = float(int(min(volume, settings.max_dose, remaining)))
            if volume < 1:
                raise self._refusal("dose_daily_limit", remaining=f"{remaining:g}")
        elif volume is None:
            raise self._refusal("dose_volume_required")
        elif volume > settings.max_dose:
            raise self._refusal("dose_above_maximum", maximum=f"{settings.max_dose:g}")
        elif volume > remaining and not over_limit:
            raise self._refusal("dose_daily_limit", remaining=f"{remaining:g}")
        if self._manual_busy or self._busy(product, now):
            raise self._refusal("dose_busy")
        minutes = (
            max(1, math.ceil(duration_min))
            if duration_min
            else self.duration_minutes(product, volume)
        )

        self._manual_busy.add(product)
        try:
            await self._async_ensure_flow(product, minutes)
            await self._async_hold(product, float(volume), minutes)
            now = dt_util.utcnow()
            if self._busy(product, now):
                raise self._failure("dose_busy")
            started = now
            self._execute(
                DoseCommand(product, float(volume)),
                now,
                own=False,
                origin=ORIGIN_MANUAL,
                minutes=minutes,
            )
            coordinator.async_evaluate()
            limit = now + timedelta(minutes=minutes) + OVERRUN_MARGIN + START_TIMEOUT
            await self._async_wait(lambda: state.active is None, limit)
            trip = self.last_interlock
            if (
                trip is not None
                and trip.get("product") == product
                and datetime.fromisoformat(trip["at"]) >= started
            ):
                raise self._failure("dose_interrupted")
            if product in coordinator.care.unconfirmed_scale:
                raise self._failure("dose_scale_unconfirmed")
            if coordinator.link.safety is not None:
                raise self._failure("dose_safety_stop")
            dose = state.pending
            if dose is None or dose.started_at != started:
                raise self._failure("dose_not_started")
            return {
                "product": product,
                "volume": float(volume),
                "dosed": round(dose.own_volume_ml, 1),
                "duration_min": minutes,
            }
        finally:
            self._manual_busy.discard(product)

    async def _async_hold(self, product: str, volume: float, minutes: int) -> None:
        """In the cooperative mode a dose by hand waits for its hold too."""
        link = self._coordinator.link
        if not link.managed:
            return
        # Asking by hand is asking again: an old refusal does not count.
        self.refusals.pop(product, None)
        hold_id = HOLD_IDS[product]
        gate = self._hold_gate(product, volume, dt_util.utcnow(), minutes)
        if gate == STATUS_WAITING_HOLD:

            def _answered() -> bool:
                hold = link.holds.get(hold_id)
                return hold is None or hold.status == LINK_ACCEPTED

            await self._async_wait(_answered, dt_util.utcnow() + HOLD_ANSWER_TIMEOUT)
            gate = self._hold_gate(product, volume, dt_util.utcnow(), minutes)
            if gate == STATUS_WAITING_HOLD:
                link.release_hold(hold_id)
                self._refuse(product, REFUSAL_NO_ANSWER, dt_util.utcnow())
        if gate is not None:
            raise self._failure("dose_hold_rejected", reason=self.refusal_text(product))

    async def _async_ensure_flow(self, product: str, minutes: int) -> None:
        """Make the water flow, and wait until it has for long enough."""
        coordinator = self._coordinator
        wait = float(self._options[CONF_MANUAL_DOSE_FLOW_WAIT])
        if not self.flow():
            if not coordinator.boost.can_switch:
                raise self._refusal("dose_pump_stopped")
            hours = (
                wait
                + minutes
                + self.controller.mixing(product).total_seconds() / 60.0
                + self.controller.loop.min_flow_minutes
                + BOOST_MARGIN_MINUTES
            ) / 60.0
            boost = coordinator.boost
            ends_at = dt_util.utcnow() + timedelta(hours=hours)
            if not boost.active or boost.ends_at is None or boost.ends_at < ends_at:
                _LOGGER.info(
                    "Manual %s dose with the pump stopped: boost of %.0f min",
                    product,
                    hours * 60.0,
                )
                await boost.async_start(hours, START_MANUAL_DOSE)
            started = await self._async_wait(self.flow, dt_util.utcnow() + FLOW_TIMEOUT)
            if not started:
                raise self._failure("dose_no_flow")
            coordinator.async_evaluate()

        def _flowing_long_enough() -> bool:
            flowing = self._flow_minutes(dt_util.utcnow())
            return flowing is None or flowing >= wait

        await self._async_wait(_flowing_long_enough)
        if not self.flow():
            raise self._failure("dose_no_flow")

    @callback
    def log_manual_dose(
        self, product: str, volume: float, at: datetime | None = None
    ) -> None:
        """A dose poured by hand: it counts, shows and teaches like the rest."""
        now = dt_util.utcnow()
        local = dt_util.as_local(at or now)
        recent = at is None or now - at <= LOG_BEFORE_MAX_AGE
        self.controller.log_dose(
            product,
            now,
            local.date(),
            volume,
            before=self._before(product, now) if recent else None,
            at=at,
        )
        self._coordinator.smart.on_dose(product, volume)
        self._coordinator.cost.on_dose(product, volume)
        self._coordinator.probes.on_dose_ended(product, at or now)

    # --- priming -----------------------------------------------------------
    def is_priming(self, product: str) -> bool:
        """Whether a pump is being primed: its outlet is in a container."""
        return self.priming is not None and self.priming["product"] == product

    async def async_prime(
        self, product: str, volume: float | None = None, confirm: bool = False
    ) -> dict[str, Any]:
        """Run a peristaltic pump to fill its tubes, with its outlet out of
        the injector (in a container).

        Only once the user has confirmed where the outlet is. While it
        lasts the interlock lets that pump, and only that one, run with the
        filtration pump stopped; it is cut at the time allowed, and when
        the counter goes well past the volume asked for. Nothing of it is a
        dose: it stays out of the statistics, of what is learned and of
        the bottle.
        """
        options = self._options
        if not confirm:
            raise self._refusal("prime_confirm")
        if not self._entity(DOSE_ACTION_KEYS, product):
            raise self._refusal("dose_not_configured")
        state = self.controller.states[product]
        if (
            self.priming is not None
            or self._manual_busy
            or state.active is not None
            or self.peristaltic(product) is True
            or product in self._stop_timers
        ):
            raise self._refusal("dose_busy")
        now = dt_util.utcnow()
        volume = float(volume or options[CONF_PRIME_VOLUME])
        longest = float(options[CONF_PRIME_MAX_MINUTES])
        minutes = max(1, min(self.duration_minutes(product, volume), int(longest)))
        self.priming = {
            "product": product,
            "target_ml": volume,
            "volume_ml": 0.0,
            "started_at": now.isoformat(),
            "until": (now + timedelta(minutes=longest)).isoformat(),
            "seen_running": False,
        }
        self._prime_timer = async_call_later(
            self._hass, longest * 60.0, self._prime_time_over
        )
        self.controller.log_decision(now, product, "prime", volume=volume)
        _LOGGER.info(
            "Priming the %s pump: %.0f mL, outlet in a container", product, volume
        )
        action = str(self._entity(DOSE_ACTION_KEYS, product))
        domain, name = action.split(".", 1)
        data: dict[str, Any] = {str(options[CONF_DOSE_VOLUME_FIELD]): volume}
        if duration_field := options.get(CONF_DOSE_DURATION_FIELD):
            data[str(duration_field)] = int(minutes)
        try:
            await self._hass.services.async_call(domain, name, data, blocking=True)
        except Exception as err:
            _LOGGER.warning("Could not call %s to prime: %s", action, err)
            self._end_prime(PRIME_FAILED)
            raise self._failure("prime_failed", error=str(err)) from err
        if self.priming is not None and self._entity(PUMP_STATE_KEYS, product) is None:
            # Nothing tells when the pump stops: the run is over once the
            # time it was asked for has passed.
            self._cancel_prime_timer()
            self._prime_timer = async_call_later(
                self._hass, minutes * 60.0, partial(self._end_prime, PRIME_DONE)
            )
        self._coordinator.async_evaluate()
        return {"product": product, "volume": volume, "max_minutes": longest}

    async def async_cancel_prime(self) -> None:
        """Stop the run of priming in progress; the interlock is back at once."""
        if self.priming is None:
            raise self._refusal("prime_not_running")
        self._end_prime(PRIME_CANCELLED)

    def _cancel_prime_timer(self) -> None:
        if (cancel := self._prime_timer) is not None:
            self._prime_timer = None
            cancel()

    @callback
    def _prime_time_over(self, _now: datetime | None = None) -> None:
        self._prime_timer = None
        self._end_prime(PRIME_TIMEOUT)

    @callback
    def _prime_seen(self, running: bool | None, now: datetime | None = None) -> None:
        """What the pump being primed does."""
        prime = self.priming
        if prime is None:
            return
        if running is True:
            prime["seen_running"] = True
        elif running is False and prime["seen_running"]:
            self._end_prime(PRIME_DONE)
        elif (
            running is False
            and now is not None
            and now - datetime.fromisoformat(prime["started_at"]) >= START_TIMEOUT
        ):
            self._end_prime(PRIME_NOT_STARTED)

    def _take_primed(self, product: str, now: datetime, volume: float) -> float:
        """Part of a counter step that was priming, not a dose."""
        prime = self.priming
        if prime is not None and prime["product"] == product:
            prime["volume_ml"] = round(prime["volume_ml"] + volume, 1)
            if prime["volume_ml"] > prime["target_ml"] * PRIME_VOLUME_MARGIN:
                self._end_prime(PRIME_OVER_VOLUME)
            return volume
        found = self._prime_tail.get(product)
        if found is None:
            return 0.0
        until, left = found
        if now > until or left <= 0:
            self._prime_tail.pop(product, None)
            return 0.0
        taken = min(left, volume)
        self._prime_tail[product] = (until, left - taken)
        last = self.last_prime
        if last is not None and last["product"] == product:
            last["volume_ml"] = round(last["volume_ml"] + taken, 1)
        return taken

    @callback
    def _end_prime(self, reason: str, _now: datetime | None = None) -> None:
        """The run of priming is over: the interlock covers the pump again."""
        prime, self.priming = self.priming, None
        self._cancel_prime_timer()
        if prime is None:
            return
        product = prime["product"]
        now = dt_util.utcnow()
        # The counter of the controller may still add a little afterwards.
        left = max(prime["target_ml"] * PRIME_VOLUME_MARGIN - prime["volume_ml"], 0.0)
        self._prime_tail[product] = (now + PRIME_TAIL, left)
        self.last_prime = {
            "product": product,
            "target_ml": prime["target_ml"],
            "volume_ml": prime["volume_ml"],
            "started_at": prime["started_at"],
            "ended_at": now.isoformat(),
            "reason": reason,
        }
        self.controller.log_decision(
            now, product, "prime_end", reason=reason, volume=prime["volume_ml"]
        )
        _LOGGER.info(
            "Priming of the %s pump over (%s): %.0f mL",
            product,
            reason,
            prime["volume_ml"],
        )
        if reason != PRIME_DONE and self.peristaltic(product) is not False:
            # Still running, or nothing tells: it is stopped, as the
            # interlock would, without counting it as one of its trips.
            self._discarding.add(product)
            self._stop_now(product)
        if reason in (PRIME_TIMEOUT, PRIME_OVER_VOLUME, PRIME_NOT_STARTED):
            self._notify(
                f"prime_{product}",
                f"prime_{reason}",
                product=product,
                volume=number(self._hass, prime["volume_ml"], 0),
            )
        self._changed.set()
        self._coordinator.async_schedule_save()
        self._coordinator.async_evaluate()

    # --- the dose in progress, for the entities ------------------------------
    def dose_state(self, product: str) -> str:
        """Idle, dosing, priming, or dosing without flow (from the real pump state)."""
        if self.is_priming(product):
            return DOSE_PRIMING
        running = self.peristaltic(product)
        if self._entity(PUMP_STATE_KEYS, product) is None:
            running = self.controller.states[product].active is not None
        if running is not True:
            return DOSE_IDLE
        return DOSE_DOSING if self.flow() else DOSE_NO_FLOW

    def dose_attributes(self, product: str) -> dict[str, Any]:
        """The dose in progress and the last one that ended."""
        state = self.controller.states[product]
        dose = state.active
        attributes: dict[str, Any] = {
            "volume_ml": None,
            "target_ml": None,
            "started_at": None,
            "origin": None,
            "mode": None,
            "remaining_minutes": None,
            "last_dose": state.last_dose,
            "warning": self.last_warning[product],
            "refusal": self.refusal(product),
            "priming": self.priming if self.is_priming(product) else None,
            "last_prime": (
                self.last_prime
                if self.last_prime and self.last_prime["product"] == product
                else None
            ),
        }
        if dose is None or self.dose_state(product) == DOSE_IDLE:
            return attributes
        remaining: float | None = None
        if dose.duration_minutes:
            elapsed = (dt_util.utcnow() - dose.started_at).total_seconds() / 60.0
            remaining = round(max(dose.duration_minutes - elapsed, 0.0), 1)
        attributes.update(
            volume_ml=round(dose.own_volume_ml, 1),
            target_ml=dose.commanded_ml,
            started_at=dose.started_at.isoformat(),
            origin=dose.origin,
            mode=dose.mode,
            remaining_minutes=remaining,
        )
        return attributes

    def mixing_attributes(self, product: str) -> dict[str, Any]:
        """The dose that is mixing, the minutes left and whether they run.

        The mixing time only runs with the filtration pump running: with it
        stopped the wait is paused, however long ago the dose was given.
        """
        info = self.controller.mixing_info(product)
        if info is None:
            return {
                "mixing_dose": None,
                "mixing_minutes_left": None,
                "mixing_paused": False,
            }
        minutes = info.pop("minutes_left")
        return {
            "mixing_dose": info,
            "mixing_minutes_left": minutes,
            "mixing_paused": not self.flow(),
        }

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
            if self.defer_evening(product, now):
                continue  # kept for the evening: no hours are asked for it now
            if self.capped(product):
                continue  # at the cap of free chlorine: a low ORP is not urgent
            settings = self.controller.settings[product]
            if self.controller.remaining_today(product) < settings.min_dose:
                continue
            last = self.last_valid.get(product)
            if last is None or now - last[1] > LAST_VALID_MAX_AGE:
                continue
            if settings.error(last[0]) > settings.hysteresis:
                reasons.append(f"{product}_correction")
        return reasons

    def corrections(self, now: datetime) -> dict[str, Correction]:
        """What the corrections pending in automatic need, and what fits.

        Only for a product that the loop would dose: automatic, configured,
        not blocked, with product in its bottle, a recent valid reading out
        of its hysteresis and a way to size the correction.
        """
        result: dict[str, Correction] = {}
        if not self.master:
            return result
        coordinator = self._coordinator
        target = coordinator.target
        for product in PRODUCTS:
            if self.mode(product) != MODE_AUTO or not self.configured(product):
                continue
            state = self.controller.states[product]
            if state.blocked or coordinator.bottles[product].empty:
                continue
            if self.statuses.get(product) in NO_CAPACITY_STATUSES:
                continue  # more hours would not let this product be dosed
            if self.capped(product):
                continue
            last = self.last_valid.get(product)
            if last is None or now - last[1] > LAST_VALID_MAX_AGE:
                continue
            settings = self.controller.settings[product]
            value = last[0]
            error = settings.error(value)
            if error <= settings.hysteresis:
                continue
            ph: float | None = None
            if product == PRODUCT_CHLORINE:
                acid = self.last_valid.get(PRODUCT_ACID)
                ph = acid[0] if acid else None
            water = coordinator.water.value
            sizing = self.controller.sizing(product, value, ph, water)
            if sizing is None or sizing.to_setpoint <= 0:
                continue
            # A dose under way or still mixing is not in the reading yet:
            # what it is expected to do is taken out of what is missing,
            # until the reading after the mix says what it really did.
            unmeasured = state.active or state.pending
            mixing = unmeasured.volume_ml if unmeasured is not None else 0.0
            needed = sizing.to_setpoint
            if unmeasured is not None and mixing > 0:
                before = unmeasured.before
                asked = (
                    self.controller.sizing(product, before, ph, water)
                    if before is not None
                    else None
                )
                # From the reading the dose started with when it is known;
                # the reading of now may already show part of the dose.
                reference = asked.to_setpoint if asked is not None else needed
                needed = max(min(needed, reference - mixing), 0.0)
            dose = min(
                self.controller.dose_for(product, value, ph, water), settings.max_dose
            )
            model = coordinator.smart.model
            if product == PRODUCT_ACID:
                drift = model.ph_drift(water)
            else:
                drift = model.chlorine_demand(water, coordinator.smart.accumulator_uv())
            correction = plan(
                needed_ml=needed,
                reading_ml=sizing.to_setpoint,
                mixing_ml=mixing,
                dosed_today_ml=state.dosed_today,
                doses_given=self._doses_given_today(product),
                dose_ml=dose,
                min_dose_ml=settings.min_dose,
                remaining_today_ml=self.controller.remaining_today(product),
                daily_limit_ml=settings.daily_limit,
                dose_minutes=float(self.duration_minutes(product, dose)),
                mixing_minutes=self.controller.mixing(product).total_seconds() / 60.0,
                lead_minutes=self.controller.loop.min_flow_minutes,
                base_hours=target.base,
                filtered_hours=coordinator.filtered_hours,
                day_hours=target.guaranteed,
                drift_ml_per_day=max(drift, 0.0) * sizing.to_setpoint / error,
            )
            if correction is not None:
                result[product] = correction
        return result

    def _doses_given_today(self, product: str) -> int:
        """Doses of the day in the log, whoever gave them."""
        day = self.controller.states[product].day
        if day is None:
            return 0
        count = 0
        for dose in self.controller.doses:
            if dose["product"] != product or dose.get("discarded"):
                continue
            started = dt_util.as_local(datetime.fromisoformat(dose["started_at"]))
            if started.date() == day and float(dose.get("volume_ml") or 0.0) > 0:
                count += 1
        return count

    def waiting_reason(self, product: str) -> str | None:
        """Why the reading of a product does not count now; None: it does."""
        if self.values.get(product) is not None:
            return None
        return self.controller.invalid.get(product)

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
        if event["kind"] == "assessment":
            self._on_assessment(product, event)
        elif event["kind"] == "blocked":
            message = f"blocked_{event['reason']}"
            if event["reason"] == BLOCK_NO_EFFECT:
                # With a scale the warning says where to look.
                left = event.get("left_bottle")
                if left is not None:
                    message += "_left" if left else "_none"
            self._notify(
                f"blocked_{product}",
                message,
                product=product,
                doses=str(event.get("doses") or ""),
                volume=number(self._hass, float(event.get("volume_ml") or 0.0), 0),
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
    def _on_assessment(self, product: str, event: dict[str, Any]) -> None:
        """A dose was checked: learn from it, warn if nothing moved."""
        coordinator = self._coordinator
        coordinator.on_dose_assessed(product, event)
        result = event.get("result")
        origin = event.get("origin")
        if result == ASSESSMENT_EFFECTIVE:
            self.last_warning[product] = None
            return
        if result == ASSESSMENT_INCONCLUSIVE:
            return
        # The pump turned but the reading did not move: is liquid coming out?
        left: bool | None = event.get("left_bottle")
        expected = float(event.get("dose_ml") or event.get("volume_ml") or 0.0)
        counted = float(event.get("volume_ml") or expected)
        self.last_warning[product] = {
            "at": event.get("at"),
            "kind": "no_response",
            "volume_ml": expected,
            "left_the_bottle": left,
        }
        if (
            result == ASSESSMENT_NO_EFFECT
            and left is not True
            and coordinator.dosing.has_bottle(product)
        ):
            # Counted, but maybe never taken from the bottle: kept apart so
            # the user can give it back with "Adjust a bottle".
            coordinator.bottles[product].add_unconfirmed(dt_util.utcnow(), counted)
        self._check_unprimed(product, event)
        if origin != ORIGIN_MANUAL:
            return
        message = "manual_no_response"
        if left is not None:
            message = "manual_no_response_left" if left else "manual_no_response_none"
        _LOGGER.warning(
            "The manual %s dose of %.0f mL did not move the reading", product, expected
        )
        self._notify(
            f"manual_no_response_{product}",
            message,
            product=product,
            probe=text(self._hass, f"probe_{PRODUCT_PROBE[product]}"),
            volume=number(self._hass, expected, 0),
        )

    @callback
    def _check_unprimed(self, product: str, event: dict[str, Any]) -> None:
        """Several doses in a row moved nothing: the pump may turn dry.

        With no scale seeing the liquid leave the bottle, those doses are
        taken for not given: they stay unconfirmed in the bottle (above) and
        leave the usual consumption and what the pool model learns from the
        day. They still count against the daily limit, which is a safety.
        """
        state = self.controller.states[product]
        count = int(event.get("dry_count") or 0)
        if not state.possibly_unprimed or not state.dry_doses:
            return
        first = count == UNPRIMED_DOSES
        self._coordinator.on_dry_doses(product, dict(state.dry_doses))
        volume = sum(state.dry_doses.values())
        # Taken out once: only the count goes on from here.
        state.dry_doses = {}
        self.last_warning[product] = {
            "at": event.get("at"),
            "kind": "possibly_unprimed",
            "doses": count,
            "volume_ml": round(volume, 1),
            "left_the_bottle": event.get("left_bottle"),
        }
        if first:
            # The block of the product, raised by the same doses, tells the
            # user; the log keeps what was done with them.
            _LOGGER.warning(
                "%s %s doses in a row did not move the reading: the pump may "
                "have lost its prime. They are left unconfirmed and out of the "
                "usual consumption",
                count,
                product,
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
