"""Boost: run the pump now for a while, whatever the plan.

It is the only case in which PoolWise switches the pump. When the load of
the pump is managed by SolarSplit, its "Manage" switch is turned off for the
boost and restored afterwards, so the two do not fight over the relay.
"""

from __future__ import annotations

from datetime import datetime, timedelta
import logging
from typing import TYPE_CHECKING, Any

from homeassistant.const import (
    ATTR_ENTITY_ID,
    SERVICE_TURN_OFF,
    SERVICE_TURN_ON,
    STATE_ON,
)
from homeassistant.core import CALLBACK_TYPE, HomeAssistant, callback
from homeassistant.helpers.event import async_track_point_in_utc_time
from homeassistant.util import dt as dt_util

if TYPE_CHECKING:
    from .coordinator import PoolWiseCoordinator

_LOGGER = logging.getLogger(__name__)

HOMEASSISTANT_DOMAIN = "homeassistant"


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
        self.active = False
        self.started_at: datetime | None = None
        self.ends_at: datetime | None = None
        self.restore_manage = False

    # --- persistence -------------------------------------------------------
    def as_dict(self) -> dict[str, Any]:
        """Serialise."""
        return {
            "active": self.active,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "ends_at": self.ends_at.isoformat() if self.ends_at else None,
            "restore_manage": self.restore_manage,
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

    async def async_resume(self) -> None:
        """After a restart: go on with a boost in progress, or finish it."""
        if not self.active:
            return
        if self.ends_at is None or self.ends_at <= dt_util.utcnow():
            await self.async_finish()
            return
        await self._async_switch(self._pump_switch, True)
        self._schedule_end()

    # --- actions -----------------------------------------------------------
    async def async_start(self, hours: float) -> None:
        """Start a boost of ``hours``; a running one gets the new end."""
        now = dt_util.utcnow()
        if not self.active:
            manage = (
                self._hass.states.get(self._manage_switch)
                if self._manage_switch
                else None
            )
            self.restore_manage = manage is not None and manage.state == STATE_ON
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
        """End or cancel the boost: pump off and "Manage" as it was."""
        if not self.active:
            return
        self._cancel_timer()
        self.active = False
        self.ends_at = None
        self.started_at = None
        await self._async_switch(self._pump_switch, False)
        if self.restore_manage:
            await self._async_switch(self._manage_switch, True)
        self.restore_manage = False
        await self._coordinator.async_save_now()
        self._coordinator.async_evaluate()

    def async_shutdown(self) -> None:
        """Forget the timer (the boost itself stays saved)."""
        self._cancel_timer()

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
