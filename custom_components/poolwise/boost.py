"""Boost: run the pump now for a while, whatever the plan.

It is the only case in which PoolWise switches the pump. When the load of
the pump is managed by SolarSplit, its "Manage" switch is turned off for the
boost and restored afterwards, so the two do not fight over the relay.

The control is handed back in two steps. The pump is switched off first and
"Manage" is only restored once the pump is seen off, plus a settling margin:
a manager that got "Manage" back in the same instant as the switch-off would
see its load stop while already in charge, and could take that for somebody
switching the pump off by hand.
"""

from __future__ import annotations

import asyncio
from datetime import datetime, timedelta
import logging
from typing import TYPE_CHECKING, Any

from homeassistant.const import (
    ATTR_ENTITY_ID,
    SERVICE_TURN_OFF,
    SERVICE_TURN_ON,
    STATE_OFF,
    STATE_ON,
)
from homeassistant.core import (
    CALLBACK_TYPE,
    Event,
    EventStateChangedData,
    HomeAssistant,
    callback,
)
from homeassistant.helpers.event import (
    async_call_later,
    async_track_point_in_utc_time,
    async_track_state_change_event,
)
from homeassistant.util import dt as dt_util

from .const import CONF_PUMP_POWER_THRESHOLD
from .inputs import read_running
from .messages import text

if TYPE_CHECKING:
    from .coordinator import PoolWiseCoordinator

_LOGGER = logging.getLogger(__name__)

HOMEASSISTANT_DOMAIN = "homeassistant"

# Handing the control back to the manager of the pump after a boost.
PUMP_OFF_TIMEOUT = 30.0  # s to see the pump off before giving up waiting
HANDBACK_SETTLE = 15.0  # s between the pump seen off and "Manage" back on

# "Manage" is checked after it is turned back on, and asked again if it is not on.
RESTORE_RETRY_SECONDS = (5, 10, 30, 60, 120, 300)  # then every 300 s
RESTORE_ATTEMPTS_BEFORE_WARNING = 3

HANDBACK_WAITING_PUMP = "waiting_pump_off"
HANDBACK_SETTLING = "settling"
HANDBACK_RESTORING = "restoring"


class BoostManager:
    """State and actions of the boost of one config entry."""

    def __init__(
        self,
        hass: HomeAssistant,
        coordinator: PoolWiseCoordinator,
        pump_switch: str | None,
        manage_switch: str | None,
    ) -> None:
        """Initialise."""
        self._hass = hass
        self._coordinator = coordinator
        self._pump_switch = pump_switch
        self._manage_switch = manage_switch
        self._unsub: CALLBACK_TYPE | None = None
        self._handback_unsubs: list[CALLBACK_TYPE] = []
        self._lock = asyncio.Lock()
        self.active = False
        self.started_at: datetime | None = None
        self.ends_at: datetime | None = None
        self.restore_manage = False
        # "Manage" is off and waits to be turned back on after a boost.
        self.handback_pending = False
        self.handback_since: datetime | None = None
        self.handback_phase: str | None = None
        self._restore_attempts = 0
        self._restore_warned = False

    # --- persistence -------------------------------------------------------
    @property
    def can_switch(self) -> bool:
        """Whether there is a pump switch a boost can turn on."""
        return bool(self._pump_switch)

    def as_dict(self) -> dict[str, Any]:
        """Serialise."""
        return {
            "active": self.active,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "ends_at": self.ends_at.isoformat() if self.ends_at else None,
            "restore_manage": self.restore_manage,
            "handback_pending": self.handback_pending,
            "handback_since": (
                self.handback_since.isoformat() if self.handback_since else None
            ),
        }

    def attributes(self) -> dict[str, Any]:
        """Whether the control is still to be handed back, for the entities."""
        return {
            "handback_pending": self.handback_pending,
            "handback_phase": self.handback_phase,
            "handback_since": (
                self.handback_since.isoformat() if self.handback_since else None
            ),
        }

    def load(self, data: dict[str, Any] | None) -> None:
        """Restore what was saved."""
        if not data:
            return
        self.active = bool(data.get("active", False))
        started, ends = data.get("started_at"), data.get("ends_at")
        self.started_at = datetime.fromisoformat(started) if started else None
        self.ends_at = datetime.fromisoformat(ends) if ends else None
        self.restore_manage = bool(data.get("restore_manage", False))
        self.handback_pending = bool(data.get("handback_pending", False))
        since = data.get("handback_since")
        self.handback_since = datetime.fromisoformat(since) if since else None

    async def async_resume(self) -> None:
        """After a restart: go on with a boost in progress, or finish it.

        A hand-back that was cut short is taken up again, so that "Manage"
        is never left off.
        """
        if not self.active:
            if self.handback_pending:
                _LOGGER.info(
                    "Boost: the hand-back of %s was pending at start-up, resuming it",
                    self._manage_switch,
                )
                self._begin_handback()
            return
        if self.ends_at is None or self.ends_at <= dt_util.utcnow():
            await self.async_finish()
            return
        await self._async_switch(self._pump_switch, True)
        self._schedule_end()

    # --- actions -----------------------------------------------------------
    async def async_start(self, hours: float) -> None:
        """Start a boost of ``hours``; a running one gets the new end."""
        async with self._lock:
            now = dt_util.utcnow()
            if not self.active:
                if self.handback_pending:
                    # "Manage" is still off from the boost that just ended:
                    # keep it off and restore it at the end of this one.
                    self._cancel_handback()
                    self.restore_manage = True
                    if self._manage_is_on():
                        # Just turned back on, and not checked yet.
                        await self._async_switch(self._manage_switch, False)
                    _LOGGER.info(
                        "Boost: a new boost starts before %s was restored; "
                        "it will be restored when this one ends",
                        self._manage_switch,
                    )
                else:
                    manage = (
                        self._hass.states.get(self._manage_switch)
                        if self._manage_switch
                        else None
                    )
                    self.restore_manage = (
                        manage is not None and manage.state == STATE_ON
                    )
                    if self.restore_manage:
                        await self._async_switch(self._manage_switch, False)
                self.started_at = now
            self.active = True
            self.ends_at = now + timedelta(hours=hours)
            await self._async_switch(self._pump_switch, True)
            self._schedule_end()
            await self._coordinator.async_save_now()
            self._coordinator.async_evaluate()

    async def async_finish(self) -> None:
        """End or cancel the boost: pump off, then "Manage" as it was.

        "Manage" is not restored here but by the hand-back, once the pump is
        seen off and the settling margin has passed.
        """
        async with self._lock:
            if not self.active:
                return
            self._cancel_timer()
            self.active = False
            self.ends_at = None
            self.started_at = None
            await self._async_switch(self._pump_switch, False)
            if self.restore_manage:
                self.restore_manage = False
                self.handback_pending = True
                self.handback_since = dt_util.utcnow()
                _LOGGER.info(
                    "Boost ended: pump %s switched off, %s will be restored "
                    "once the pump is seen off",
                    self._pump_switch,
                    self._manage_switch,
                )
                self._begin_handback()
            await self._coordinator.async_save_now()
            self._coordinator.async_evaluate()

    def async_shutdown(self) -> None:
        """Forget the timers (the boost and the hand-back stay saved)."""
        self._cancel_timer()
        self._clear_handback_waits()

    # --- internals ---------------------------------------------------------
    def _cancel_timer(self) -> None:
        if self._unsub is not None:
            self._unsub()
            self._unsub = None

    def _schedule_end(self) -> None:
        self._cancel_timer()
        if self.ends_at is None:
            return

        @callback
        def _end(_now: datetime) -> None:
            self._unsub = None
            self._hass.async_create_task(self.async_finish())

        self._unsub = async_track_point_in_utc_time(self._hass, _end, self.ends_at)

    # --- hand-back --------------------------------------------------------
    def _pump_entities(self) -> list[str]:
        """The pump switch and, if it is another entity, the running sensor."""
        entities = [self._pump_switch, self._coordinator.pump_running_entity]
        return list(dict.fromkeys(e for e in entities if e))

    def _pump_is_off(self) -> bool:
        """Whether the switch and the running sensor both report the pump off."""
        switch = self._hass.states.get(self._pump_switch) if self._pump_switch else None
        if switch is None or switch.state != STATE_OFF:
            return False
        running_entity = self._coordinator.pump_running_entity
        if not running_entity or running_entity == self._pump_switch:
            return True
        threshold = float(self._coordinator.options[CONF_PUMP_POWER_THRESHOLD])
        return read_running(self._hass, running_entity, threshold) is False

    def _clear_handback_waits(self) -> None:
        while self._handback_unsubs:
            self._handback_unsubs.pop()()

    def _cancel_handback(self) -> None:
        self._clear_handback_waits()
        self.handback_pending = False
        self.handback_since = None
        self.handback_phase = None
        self._restore_attempts = 0
        self._restore_warned = False

    @callback
    def _begin_handback(self) -> None:
        """Wait for the pump to be seen off, without blocking the loop."""
        self._clear_handback_waits()
        if self._pump_is_off():
            self._begin_settle()
            return
        self.handback_phase = HANDBACK_WAITING_PUMP

        @callback
        def _changed(_event: Event[EventStateChangedData]) -> None:
            if self._pump_is_off():
                self._begin_settle()

        @callback
        def _timeout(_now: datetime) -> None:
            _LOGGER.warning(
                "Boost: the pump %s did not report off within %d s of being "
                "switched off; restoring %s anyway",
                self._pump_switch,
                PUMP_OFF_TIMEOUT,
                self._manage_switch,
            )
            self._clear_handback_waits()
            self._hass.async_create_task(self._async_restore_manage())

        self._handback_unsubs = [
            async_track_state_change_event(self._hass, self._pump_entities(), _changed),
            async_call_later(self._hass, PUMP_OFF_TIMEOUT, _timeout),
        ]

    @callback
    def _begin_settle(self) -> None:
        """The pump is off: leave a margin before giving the control back."""
        self._clear_handback_waits()
        self.handback_phase = HANDBACK_SETTLING

        @callback
        def _settled(_now: datetime) -> None:
            self._handback_unsubs.clear()
            self._hass.async_create_task(self._async_restore_manage())

        self._handback_unsubs = [
            async_call_later(self._hass, HANDBACK_SETTLE, _settled)
        ]
        self._coordinator.async_evaluate()

    def _manage_is_on(self) -> bool:
        state = (
            self._hass.states.get(self._manage_switch) if self._manage_switch else None
        )
        return state is not None and state.state == STATE_ON

    async def _async_restore_manage(self) -> None:
        """Give the control of the pump back: "Manage" on again, and checked.

        The hand-back stays pending (and saved) until "Manage" is seen on: an
        order that fails, or a switch that is not there yet after a restart,
        is tried again, and the user is told if it does not come back.
        """
        async with self._lock:
            if not self.handback_pending or self.active:
                return  # a new boost took over in the meantime
            self._clear_handback_waits()
            self.handback_phase = HANDBACK_RESTORING
            if not self._manage_is_on():
                await self._async_switch(self._manage_switch, True)
            if self._manage_is_on() or not self._manage_switch:
                self._restored()
                await self._coordinator.async_save_now()
                self._coordinator.async_evaluate()
                return
            self._restore_attempts += 1
            if (
                self._restore_attempts >= RESTORE_ATTEMPTS_BEFORE_WARNING
                and not self._restore_warned
            ):
                self._restore_warned = True
                _LOGGER.warning(
                    "Boost: %s is still not on after %d attempts to restore it; "
                    "PoolWise keeps trying",
                    self._manage_switch,
                    self._restore_attempts,
                )
                self._hass.async_create_task(
                    self._coordinator.notifier.async_send(
                        "boost_manage",
                        text(self._hass, "boost_manage_title"),
                        text(self._hass, "boost_manage", entity=self._manage_switch),
                    )
                )
            self._wait_for_manage()
            self._coordinator.async_evaluate()

    @callback
    def _restored(self) -> None:
        self._cancel_handback()
        _LOGGER.info("Boost: control handed back, %s restored", self._manage_switch)

    @callback
    def _wait_for_manage(self) -> None:
        """Wait for "Manage" to be seen on; ask again after a growing wait."""
        delay = RESTORE_RETRY_SECONDS[
            min(self._restore_attempts, len(RESTORE_RETRY_SECONDS)) - 1
        ]

        @callback
        def _changed(_event: Event[EventStateChangedData]) -> None:
            if self.handback_pending and self._manage_is_on():
                # It obeyed after all (its state came late), or somebody turned it on.
                self._restored()
                self._coordinator.async_evaluate()
                self._hass.async_create_task(self._coordinator.async_save_now())

        @callback
        def _again(_now: datetime) -> None:
            self._clear_handback_waits()
            self._hass.async_create_task(self._async_restore_manage())

        self._handback_unsubs = [
            async_track_state_change_event(self._hass, [self._manage_switch], _changed),
            async_call_later(self._hass, delay, _again),
        ]

    async def _async_switch(self, entity_id: str | None, turn_on: bool) -> None:
        if not entity_id:
            return
        try:
            await self._hass.services.async_call(
                HOMEASSISTANT_DOMAIN,
                SERVICE_TURN_ON if turn_on else SERVICE_TURN_OFF,
                {ATTR_ENTITY_ID: entity_id},
                blocking=True,
            )
        except Exception:  # the boost state must stay consistent
            _LOGGER.exception(
                "Could not turn %s %s", "on" if turn_on else "off", entity_id
            )
