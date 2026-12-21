"""The filtration pump as a load of SolarSplit: needs, requests and stops.

In a cooperative session SolarSplit is the only one that switches the pump.
PoolWise asks: it sends the hours of the day (``load_need``) and its urgency,
asks for the pump to run now (``run_request``), not to be switched off while
a dose mixes (``hold``) and to be stopped at once (``safety_stop``). It never
touches the relay nor SolarSplit's "Manage" switch while the session is
cooperative and SolarSplit says it manages the load.

Outside a cooperative session, and while SolarSplit says the load is not
managed, ``managed`` is False and everything in PoolWise works as it does
alone: the boost with the "Manage" switch, and the pump switched directly
for a safety stop.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
import logging
from typing import TYPE_CHECKING, Any

from homeassistant.const import (
    ATTR_ENTITY_ID,
    SERVICE_TURN_OFF,
    STATE_ON,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.util import dt as dt_util

from .const import (
    CONF_COOPERATIVE,
    CONF_PUMP_SWITCH,
    CONF_READING_REQUEST_HOURS,
    DOMAIN,
    PRODUCTS,
    SETTING_ENERGY_POLICY,
)
from .coordination import (
    MESSAGE_HOLD,
    MESSAGE_LOAD_NEED,
    MESSAGE_LOAD_PLAN,
    MESSAGE_LOAD_STATE,
    MESSAGE_REQUEST_RESULT,
    MESSAGE_RUN_REQUEST,
    MESSAGE_SAFETY_STOP,
    MESSAGE_STOP_NOTICE,
    MESSAGE_URGENCY,
    Coordination,
)
from .model.chemistry import MODE_AUTO
from .model.energy_policy import (
    GRID_ALLOWED,
    KIND_FROST,
    KIND_WATER_QUALITY,
    LEVEL_CRITICAL,
    LEVEL_NONE,
    POLICY_AUTOMATIC,
    POLICY_SAVING,
    Decision,
    decide,
)

if TYPE_CHECKING:
    from .coordinator import PoolWiseCoordinator

_LOGGER = logging.getLogger(__name__)

HOMEASSISTANT_DOMAIN = "homeassistant"

RUN_BOOST = "boost"
RUN_DOSE = "dose"
RUN_READING = "reading"
RUN_SHOCK = "shock"
RUN_FROST = "frost"

STATUS_PENDING = "pending"
STATUS_ACCEPTED = "accepted"
STATUS_REJECTED = "rejected"

END_CANCELLED = "cancelled"
END_RELEASED = "released"
END_COMPLETED = "completed"
END_ACKNOWLEDGED = "acknowledged"
# Ends that are nobody's refusal: nothing to tell the user about.
QUIET_ENDS = (END_CANCELLED, END_RELEASED, END_COMPLETED, "expired")

READING_MARGIN_MINUTES = 10.0
READING_RETRY = timedelta(minutes=30)
DOSE_RUN_WAIT = timedelta(hours=3)  # the most a dose run waits for a cheaper hour
DOSE_RUN_RETRY = timedelta(hours=2)
PLAN_SOON = timedelta(hours=3)  # a planned run this close is waited for
LINK_GRACE = timedelta(minutes=2)  # a session may come back (a reload)
RESULTS_KEPT = timedelta(hours=6)  # a refusal is shown this long


@dataclass
class Request:
    """A run or a hold PoolWise wants."""

    id: str
    reason: str
    until: datetime  # what was asked for
    status: str = STATUS_PENDING
    accepted_until: datetime | None = None
    trimmed: bool = False

    def as_dict(self) -> dict[str, Any]:
        """For the entities."""
        until = self.accepted_until or self.until
        return {
            "id": self.id,
            "reason": self.reason,
            "status": self.status,
            "until": until.isoformat(),
            "trimmed": self.trimmed,
        }


def _time(value: Any) -> datetime | None:
    if not isinstance(value, str):
        return None
    parsed = dt_util.parse_datetime(value)
    return None if parsed is None else dt_util.as_utc(parsed)


def _need_changed(old: dict[str, Any], new: dict[str, Any]) -> bool:
    """The hours done move all the time: they alone are not a change."""
    if {**old, "done_h": 0} != {**new, "done_h": 0}:
        return True
    return abs(float(old["done_h"]) - float(new["done_h"])) >= 0.25


class PumpLink:
    """PoolWise's side of the ``switched`` profile for the filtration pump."""

    def __init__(self, hass: HomeAssistant, coordinator: PoolWiseCoordinator) -> None:
        """Initialise."""
        self._hass = hass
        self._coordinator = coordinator
        options = coordinator.options
        self._pump_switch: str | None = options.get(CONF_PUMP_SWITCH)
        self.session = Coordination(
            hass,
            domain=DOMAIN,
            entry_id=coordinator.config_entry.entry_id,
            cooperative=bool(options.get(CONF_COOPERATIVE, False)),
            entities=lambda: [self._pump_switch] if self._pump_switch else [],
            on_message=self._on_message,
            on_change=self._on_change,
        )
        self.runs: dict[str, Request] = {}
        self.holds: dict[str, Request] = {}
        self.safety: str | None = None  # reason of the safety stop wanted
        self.safety_status: str | None = None
        self.last_result: dict[str, Any] | None = None  # a refusal or a break
        self.stop_notice: dict[str, Any] | None = None
        self.decision = Decision("cheapest", LEVEL_NONE, True)
        self.very_bad = False
        self._was_managed = False
        self._peer: Any = None
        self._lost_since: datetime | None = None
        self._retry: dict[str, datetime] = {}
        self._reading_wanted = False

    # --- life cycle --------------------------------------------------------
    @callback
    def async_start(self) -> None:
        """Open the session."""
        self.session.async_start()
        self._coordinator.config_entry.async_on_unload(self.session.async_stop)

    # --- state -------------------------------------------------------------
    @property
    def load_state(self) -> dict[str, Any] | None:
        """What SolarSplit last said about the load; None outside cooperative."""
        return self.session.received(MESSAGE_LOAD_STATE)

    @property
    def managed(self) -> bool:
        """SolarSplit switches the pump for PoolWise now."""
        state = self.load_state
        return state is not None and state.get("managed") is True

    @property
    def unmanaged_reason(self) -> str | None:
        """Why SolarSplit does not manage the load in a cooperative session."""
        state = self.load_state
        if state is None or state.get("managed") is True:
            return None
        reason = state.get("reason")
        return reason if isinstance(reason, str) else None

    def lost_for(self, now: datetime) -> timedelta | None:
        """How long SolarSplit has not been managing the load; None: it is."""
        if self.managed:
            return None
        return timedelta(0) if self._lost_since is None else now - self._lost_since

    def plan(self) -> dict[str, Any] | None:
        """The plan of the load, as SolarSplit sent it."""
        return self.session.received(MESSAGE_LOAD_PLAN)

    def pump_expected(self, now: datetime, within: timedelta = PLAN_SOON) -> bool:
        """Whether the plan counts on the pump running soon."""
        plan = self.plan()
        if plan is None:
            return False
        if _time(plan.get("running_until")) is not None:
            return True
        for slot in plan.get("slots") or []:
            start, end = _time(slot.get("start")), _time(slot.get("end"))
            if start is None or end is None or end <= now:
                continue
            if start <= now + within:
                return True
        return False

    # --- requests ----------------------------------------------------------
    def request_run(self, run_id: str, seconds: float, reason: str) -> bool:
        """Ask for the pump to run now. False: not asked, or refused at once."""
        if not self.managed or seconds <= 0:
            return False
        now = dt_util.utcnow()
        request = Request(run_id, reason, now + timedelta(seconds=seconds))
        self.runs[run_id] = request
        sent = self.session.send(
            MESSAGE_RUN_REQUEST,
            {
                "id": run_id,
                "action": "start",
                "duration_s": round(seconds),
                "reason": reason,
                "expires": None,
            },
        )
        if not sent:
            self.runs.pop(run_id, None)
            return False
        return run_id in self.runs

    def cancel_run(self, run_id: str) -> None:
        """Cancel a run that was asked for."""
        if self.runs.pop(run_id, None) is None:
            return
        self.session.send(MESSAGE_RUN_REQUEST, {"id": run_id, "action": "cancel"})

    def request_hold(
        self, hold_id: str, until: datetime, reason: str
    ) -> Request | None:
        """Ask for the pump not to be switched off. None: refused or not asked."""
        if not self.managed:
            return None
        request = Request(hold_id, reason, until)
        self.holds[hold_id] = request
        sent = self.session.send(
            MESSAGE_HOLD,
            {
                "id": hold_id,
                "action": "start",
                "until": until.isoformat(),
                "reason": reason,
            },
        )
        if not sent:
            self.holds.pop(hold_id, None)
            return None
        return self.holds.get(hold_id)

    def release_hold(self, hold_id: str) -> None:
        """Release a hold."""
        if self.holds.pop(hold_id, None) is None:
            return
        self.session.send(MESSAGE_HOLD, {"id": hold_id, "action": "release"})

    def retry_after(self, key: str, now: datetime) -> bool:
        """Whether a refused request is still waiting to be asked again."""
        until = self._retry.get(key)
        return until is not None and now < until

    def set_retry(self, key: str, until: datetime) -> None:
        """Do not ask for something again before a time."""
        self._retry[key] = until

    # --- safety stop -------------------------------------------------------
    def set_safety(self, reason: str) -> None:
        """Stop the pump now and keep it stopped."""
        if self.safety == reason:
            return
        self.safety = reason
        self.safety_status = None
        _LOGGER.warning("Safety stop of the filtration pump: %s", reason)
        self._send_safety()
        self.enforce_safety()

    def clear_safety(self) -> None:
        """The cause of the safety stop is over or was acknowledged."""
        if self.safety is None:
            return
        self.safety = None
        if self.safety_status == STATUS_ACCEPTED:
            self.session.send(MESSAGE_SAFETY_STOP, {"action": "release"})
        self.safety_status = None

    def _send_safety(self) -> None:
        if self.safety is None or not self.session.is_cooperative:
            return
        self.safety_status = STATUS_PENDING
        if not self.session.send(
            MESSAGE_SAFETY_STOP, {"action": "stop", "reason": self.safety}
        ):
            self.safety_status = None

    @callback
    def enforce_safety(self) -> None:
        """Without SolarSplit doing it, PoolWise switches the pump off itself."""
        if self.safety is None or self.safety_status == STATUS_ACCEPTED:
            return
        state = self._hass.states.get(self._pump_switch) if self._pump_switch else None
        if state is None or state.state != STATE_ON:
            return
        self._hass.async_create_task(
            self._hass.services.async_call(
                HOMEASSISTANT_DOMAIN,
                SERVICE_TURN_OFF,
                {ATTR_ENTITY_ID: self._pump_switch},
                blocking=False,
            )
        )

    # --- messages from SolarSplit -----------------------------------------
    @callback
    def _on_change(self) -> None:
        """The session changed (a hello, a heartbeat, a tick)."""
        session = self.session
        if session.peer is not self._peer:
            # A hello: SolarSplit may have lost what it had.
            self._peer = session.peer
            self._forget_answers()
        self._track_managed()

    def _forget_answers(self) -> None:
        for request in (*self.runs.values(), *self.holds.values()):
            request.status = STATUS_PENDING
            request.accepted_until = None
        if self.safety is not None:
            self.safety_status = None
        self._was_managed = False

    def _track_managed(self) -> None:
        managed = self.managed
        now = dt_util.utcnow()
        if managed:
            self._lost_since = None
        elif self._lost_since is None:
            self._lost_since = now
        if managed and not self._was_managed:
            self._resend(now)
        self._was_managed = managed

    def _resend(self, now: datetime) -> None:
        """SolarSplit manages the load (again): ask again for what is wanted."""
        if self.safety is not None and self.safety_status != STATUS_ACCEPTED:
            self._send_safety()
        for run in list(self.runs.values()):
            left = (run.until - now).total_seconds()
            self.runs.pop(run.id, None)
            if left > 0:
                self.request_run(run.id, left, run.reason)
        for hold in list(self.holds.values()):
            self.holds.pop(hold.id, None)
            if hold.until > now:
                self.request_hold(hold.id, hold.until, hold.reason)

    @callback
    def _on_message(self, kind: str, payload: dict[str, Any]) -> None:
        coordinator = self._coordinator
        if kind == MESSAGE_LOAD_STATE:
            self._track_managed()
            if self.safety is not None and self.safety_status is None:
                self._send_safety()
        elif kind == MESSAGE_STOP_NOTICE:
            at = _time(payload.get("at"))
            if at is not None:
                self.stop_notice = {
                    "at": at.isoformat(),
                    "reason": payload.get("reason"),
                }
                coordinator.dosing.on_stop_notice(at)
        elif kind == MESSAGE_REQUEST_RESULT:
            self._on_result(payload)
        # Not from here: an answer often arrives while the request is still
        # being sent, in the middle of an evaluation.
        coordinator.async_evaluate_soon()

    def _on_result(self, payload: dict[str, Any]) -> None:
        request, status = payload.get("request"), payload.get("status")
        request_id, reason = payload.get("id"), payload.get("reason")
        until = _time(payload.get("until"))
        coordinator = self._coordinator
        if request == MESSAGE_SAFETY_STOP:
            if status == STATUS_ACCEPTED:
                self.safety_status = STATUS_ACCEPTED
            elif status == STATUS_REJECTED:
                self.safety_status = STATUS_REJECTED
                self.enforce_safety()
            elif status == "ended" and self.safety is not None:
                self.safety_status = None
                if reason == END_ACKNOWLEDGED:
                    # Acknowledged in SolarSplit: it counts here too.
                    self.safety = None
                    coordinator.care.on_safety_acknowledged()
            return
        table = self.runs if request == MESSAGE_RUN_REQUEST else self.holds
        if request not in (MESSAGE_RUN_REQUEST, MESSAGE_HOLD):
            return
        if not isinstance(request_id, str) or request_id not in table:
            return
        wanted = table[request_id]
        if status == STATUS_ACCEPTED:
            wanted.status = STATUS_ACCEPTED
            wanted.accepted_until = until
            wanted.trimmed = bool(payload.get("trimmed", False))
            if self.last_result and self.last_result.get("id") == request_id:
                self.last_result = None
            return
        table.pop(request_id, None)
        why = reason if isinstance(reason, str) else None
        if status == STATUS_REJECTED or why not in QUIET_ENDS:
            self.last_result = {
                "request": request,
                "id": request_id,
                "what": wanted.reason,
                "status": status,
                "reason": why,
                "at": dt_util.utcnow().isoformat(),
            }
            _LOGGER.info(
                "SolarSplit %s the %s %s: %s", status, request, request_id, why
            )
        if request == MESSAGE_RUN_REQUEST:
            coordinator.on_run_over(request_id, str(status), why)
        else:
            coordinator.dosing.on_hold_over(request_id, str(status), why)

    # --- every evaluation --------------------------------------------------
    def policy(self) -> str:
        """The energy policy chosen."""
        return str(self._coordinator.live.get(SETTING_ENERGY_POLICY, POLICY_AUTOMATIC))

    @property
    def allows_requests(self) -> bool:
        """Whether the energy policy lets PoolWise ask for runs of its own."""
        return self.policy() != POLICY_SAVING

    def want_reading(self) -> None:
        """Something happened to the water (rain): a fresh reading is wanted."""
        self._reading_wanted = True
        self._retry.pop(RUN_READING, None)

    def update_decision(self) -> None:
        """Apply the energy policy to the state of the water."""
        coordinator = self._coordinator
        self.very_bad = coordinator.water_very_bad()
        self.decision = decide(
            self.policy(),
            needs=coordinator.urgency,
            bad=self.very_bad,
            summer=coordinator.summer,
        )

    @callback
    def evaluate(self, now: datetime) -> None:
        """Send the need and the urgency, and ask for what the water needs."""
        coordinator = self._coordinator
        self.update_decision()
        for table in (self.runs, self.holds):
            for request_id in [k for k, r in table.items() if r.until <= now]:
                table.pop(request_id, None)
        if self.stop_notice is not None:
            at = _time(self.stop_notice["at"])
            if at is None or at < now - timedelta(minutes=1):
                self.stop_notice = None
        if self.last_result is not None:
            at = _time(self.last_result["at"])
            if at is None or now - at > RESULTS_KEPT:
                self.last_result = None
        self.enforce_safety()
        if not self.session.is_cooperative:
            return
        self._track_managed()
        target = coordinator.target
        deadline = coordinator.deadline
        guaranteed = target.guaranteed if self.decision.guarantee_extra else target.base
        self.session.publish(
            MESSAGE_LOAD_NEED,
            {
                "guaranteed_h": round(guaranteed, 2),
                "maximum_h": round(max(target.maximum, guaranteed), 2),
                "deadline": deadline.isoformat() if deadline else None,
                "done_h": round(coordinator.filtered_hours, 3),
                "policy": self.decision.grid,
            },
            changed=_need_changed,
        )
        frost = coordinator.care.frost_active
        level = LEVEL_CRITICAL if frost else self.decision.level
        reasons = coordinator.urgency_reasons
        self.session.publish(
            MESSAGE_URGENCY,
            {
                "level": level,
                "reason": (
                    KIND_FROST
                    if frost
                    else (reasons[0] if reasons and level != LEVEL_NONE else None)
                ),
                "until": None,
                "kind": KIND_FROST if frost else KIND_WATER_QUALITY,
            },
        )
        if self.managed:
            self._ask_reading(now)
            self._ask_dose_run(now)

    def _auto_products(self) -> list[str]:
        dosing = self._coordinator.dosing
        if not dosing.master:
            return []
        return [
            product
            for product in PRODUCTS
            if dosing.mode(product) == MODE_AUTO and dosing.configured(product)
        ]

    def _ask_reading(self, now: datetime) -> None:
        """A reading too old, with the pump stopped: run it for a fresh one."""
        coordinator = self._coordinator
        hours = float(coordinator.options.get(CONF_READING_REQUEST_HOURS) or 0.0)
        if coordinator.pump_running is not False:
            self._reading_wanted = False  # the pump runs: the reading comes
            return
        if self._reading_wanted:
            hours = min(hours, 1.0) if hours > 0 else 1.0
        if hours <= 0:
            return
        if RUN_READING in self.runs or self.retry_after(RUN_READING, now):
            return
        dosing = coordinator.dosing
        stale = [
            product
            for product in self._auto_products()
            if (last := dosing.last_valid.get(product)) is None
            or now - last[1] > timedelta(hours=hours)
        ]
        if not stale:
            return
        minutes = dosing.controller.loop.min_flow_minutes + READING_MARGIN_MINUTES
        self.set_retry(RUN_READING, now + READING_RETRY)
        self._reading_wanted = False
        self.request_run(RUN_READING, minutes * 60.0, RUN_READING)

    def _ask_dose_run(self, now: datetime) -> None:
        """The water needs a correction and no run is planned: ask for one.

        Only when the energy policy lets the grid be used now, or for the
        chlorine kept for the evening. Never with the saving policy: the
        correction then waits for the next run of the pump. With the prices
        of the day, and unless the water is very bad, the run waits for an
        hour clearly cheaper that comes soon.
        """
        coordinator = self._coordinator
        dosing = coordinator.dosing
        if coordinator.pump_running is not False or RUN_DOSE in self.runs:
            return
        if self.retry_after(RUN_DOSE, now) or self.policy() == POLICY_SAVING:
            return
        if coordinator.dosing_pause() is not None:
            return  # nothing would be dosed in that run
        wanted = [
            product
            for product in self._auto_products()
            if f"{product}_correction" in coordinator.urgency_reasons
        ]
        if not wanted:
            return
        evening = any(dosing.evening_due(product, now) for product in wanted)
        if not (self.decision.grid == GRID_ALLOWED or evening):
            return
        if self.pump_expected(now):
            return
        if (
            not self.very_bad
            and not evening
            and coordinator.cost.cheaper_soon(now, DOSE_RUN_WAIT)
        ):
            return  # not that urgent: the run waits for a cheaper hour
        product = wanted[0]
        settings = dosing.controller.settings[product]
        minutes = (
            dosing.controller.loop.min_flow_minutes
            + dosing.duration_minutes(product, settings.max_dose)
            + dosing.controller.mixing(product).total_seconds() / 60.0
            + READING_MARGIN_MINUTES
        )
        self.set_retry(RUN_DOSE, now + DOSE_RUN_RETRY)
        self.request_run(RUN_DOSE, minutes * 60.0, RUN_DOSE)

    # --- for the entities --------------------------------------------------
    def attributes(self) -> dict[str, Any]:
        """Attributes of the Coordination sensor."""
        state = self.load_state
        return {
            **self.session.attributes(),
            "managed": self.managed,
            "unmanaged_reason": self.unmanaged_reason,
            "load_on": None if state is None else state.get("on"),
            "load_cause": None if state is None else state.get("cause"),
            "runs": [run.as_dict() for run in self.runs.values()],
            "holds": [hold.as_dict() for hold in self.holds.values()],
            "safety_stop": self.safety,
            "safety_stop_status": self.safety_status,
            "last_result": self.last_result,
            "stop_notice": self.stop_notice,
            "plan": self.plan(),
            "energy_policy": self.policy(),
            "grid_policy": self.decision.grid,
            "water_very_bad": self.very_bad,
        }

    def active_request(self) -> dict[str, Any] | None:
        """The run or hold in force that ends last, for the card."""
        requests = [
            {"kind": kind, **request.as_dict()}
            for kind, table in (("run", self.runs), ("hold", self.holds))
            for request in table.values()
            if request.status == STATUS_ACCEPTED
        ]
        return max(requests, key=lambda r: r["until"], default=None)


__all__ = [
    "LINK_GRACE",
    "RUN_BOOST",
    "RUN_DOSE",
    "RUN_FROST",
    "RUN_READING",
    "RUN_SHOCK",
    "STATUS_ACCEPTED",
    "STATUS_PENDING",
    "STATUS_REJECTED",
    "PumpLink",
    "Request",
]
