"""The pump kept on while a product poured in by hand mixes.

A product poured into the pool (acid, liquid or granular chlorine, a pH or
an alkalinity increaser; not the tablets, which dissolve in their floater)
needs the water moving for a while. When one is logged with the pump
running, PoolWise asks for the pump not to be stopped until the mixing time
is over, counted from when the product was added.

It never starts the pump and never switches anything:

- in a cooperative session it is a ``hold`` of the coordination protocol
  (docs/coordination-protocol.md), with an id of its own, no longer than
  the longest hold. A hold never starts a load, and the pump is checked to
  be running right before it is asked for;
- outside a cooperative session nothing can keep the pump on, so the user is
  told once that it may stop before the product has mixed;
- logged with the pump stopped, the user is told that the product is not
  mixing.

One hold for everything: several products logged in a row share it, up to
the latest end. A pump that stops cancels it, and it is not asked for again
when the pump starts. A safety stop always comes first. Once the time is
over nothing is left pending, across a restart either.
"""

from __future__ import annotations

from datetime import datetime, timedelta
import logging
import math
from typing import TYPE_CHECKING, Any

from homeassistant.core import HomeAssistant, callback
from homeassistant.util import dt as dt_util

from .const import CONF_COOPERATIVE, CONF_HOLD_MAX, CONF_MANUAL_MIX_MINUTES
from .messages import refusal_reason, text
from .pump_link import LINK_GRACE, STATUS_ACCEPTED

if TYPE_CHECKING:
    from .coordinator import PoolWiseCoordinator

_LOGGER = logging.getLogger(__name__)

HOLD_ID = "manual_mix"
NOTIFY_MIX = "manual_mix"
ANSWER_TIMEOUT = timedelta(seconds=60)
# A hold granted this much shorter than asked still covers the mixing.
TRIM_MARGIN = timedelta(minutes=1)

TOLD_PUMP_STOPPED = "mix_pump_stopped"
TOLD_MAY_STOP = "mix_may_stop"
TOLD_REJECTED = "mix_hold_rejected"
TOLD_TRIMMED = "mix_hold_trimmed"


class MixingHold:
    """The hold of the pump for what was poured in by hand."""

    def __init__(self, hass: HomeAssistant, coordinator: PoolWiseCoordinator) -> None:
        """Initialise."""
        self._hass = hass
        self._coordinator = coordinator
        self._options = coordinator.options
        # Until when the pump should stay on, and for which product (the
        # last one logged). None: nothing is mixing.
        self.until: datetime | None = None
        self.product: str | None = None
        # The one notice of this mixing, once it was sent: what it said.
        self.told: str | None = None
        # The hold asked of the energy coordinator: the mixing end it was
        # asked for, until when it was asked, and when.
        self._asked_for: datetime | None = None
        self._asked_until: datetime | None = None
        self._asked_at: datetime | None = None
        # After a restart the session takes a moment to come back.
        self._restored_at: datetime | None = None

    # --- persistence -------------------------------------------------------
    def as_dict(self) -> dict[str, Any]:
        """Serialise: only what is needed to finish the mixing under way."""
        if self.until is None:
            return {}
        return {
            "until": self.until.isoformat(),
            "product": self.product,
            "told": self.told,
        }

    def load(self, data: dict[str, Any] | None) -> None:
        """Restore; a mixing whose time is over is not kept."""
        until = (data or {}).get("until")
        if not until:
            return
        now = dt_util.utcnow()
        end = datetime.fromisoformat(until)
        if end <= now:
            return
        self.until = end
        self.product = (data or {}).get("product")
        self.told = (data or {}).get("told")
        self._restored_at = now

    # --- for the entities --------------------------------------------------
    @property
    def minutes(self) -> float:
        """Minutes a product poured in by hand needs to mix; 0: off."""
        return float(self._options.get(CONF_MANUAL_MIX_MINUTES) or 0.0)

    def attributes(self) -> dict[str, Any]:
        """What is mixing, until when, and whether the pump is held for it."""
        link = self._coordinator.link
        hold = link.holds.get(HOLD_ID)
        granted = None
        if hold is not None and hold.status == STATUS_ACCEPTED:
            granted = (hold.accepted_until or hold.until).isoformat()
        return {
            "product": self.product,
            "until": self.until.isoformat() if self.until else None,
            "held_until": granted,
            "told": self.told,
        }

    def describe(self) -> str | None:
        """A sentence for the explanation while the pump is held."""
        granted = self.attributes()["held_until"]
        if granted is None or self.product is None:
            return None
        local = dt_util.as_local(datetime.fromisoformat(granted))
        return text(
            self._hass,
            "explain_mix_hold",
            time=local.strftime("%H:%M"),
            product=text(self._hass, f"poured_{self.product}"),
        )

    # --- a product was logged ----------------------------------------------
    @callback
    def on_poured(self, product: str, at: datetime) -> None:
        """A product poured in by hand was logged, added at ``at``."""
        minutes = self.minutes
        if minutes <= 0:
            return
        now = dt_util.utcnow()
        until = at + timedelta(minutes=minutes)
        if until <= now:
            return  # logged late: it has mixed, or it never will from here
        coordinator = self._coordinator
        if coordinator.link.safety is not None:
            return  # stopped for safety, and told so: nothing to ask for
        if coordinator.read_pump_running() is False:
            # Never started from here: the user is told, and offered Boost.
            self._tell(TOLD_PUMP_STOPPED, product, until, now, once=False)
            return
        if self.until is None:
            self.told = None
            self._restored_at = None
        if self.until is None or until > self.until:
            self.until = until
            self.product = product
        self.evaluate(now)

    # --- every evaluation --------------------------------------------------
    @callback
    def evaluate(self, now: datetime) -> None:
        """Ask for the hold, follow it, and end it when it is over."""
        until = self.until
        if until is None:
            return
        coordinator = self._coordinator
        link = coordinator.link
        if now >= until or link.safety is not None:
            # Over, or a safety stop: that one always comes first.
            self._end()
            return
        running = coordinator.read_pump_running()
        if running is False:
            # The pump stopped: cancelled, and not asked for again when it
            # starts. A hold never starts the pump.
            self._end()
            return
        if running is None:
            return  # not known yet (a restart): neither asked nor dropped
        if not link.managed:
            # Nobody to ask: whoever switches the pump does not listen. A
            # hold left from a session that went away is not kept, so that
            # it is only ever asked for from here, with the pump checked.
            self._drop_hold()
            if self._session_expected(now):
                return
            self._tell(TOLD_MAY_STOP, self.product, until, now)
            return
        hold = link.holds.get(HOLD_ID)
        if hold is None and self._asked_for == until:
            if self._asked_until is not None and now >= self._asked_until:
                # As long a hold as may be asked for, and it is over.
                self._end()
                return
            # Refused, or ended by the coordinator: said once, not retried.
            result = link.last_result or {}
            reason = result.get("reason") if result.get("id") == HOLD_ID else None
            self._tell(TOLD_REJECTED, self.product, until, now, reason=reason)
            return
        if hold is None or self._asked_for != until:
            cap = now + timedelta(minutes=float(self._options[CONF_HOLD_MAX]))
            wanted = min(until, cap)
            self._asked_for, self._asked_until, self._asked_at = until, wanted, now
            hold = link.request_hold(HOLD_ID, wanted, HOLD_ID)
            if hold is None:
                result = link.last_result or {}
                reason = (
                    result.get("reason") if result.get("id") == HOLD_ID else "not_sent"
                )
                self._tell(TOLD_REJECTED, self.product, until, now, reason=reason)
                return
        if hold.status != STATUS_ACCEPTED:
            asked = self._asked_at or now
            if now - asked > ANSWER_TIMEOUT:
                link.release_hold(HOLD_ID)
                self._tell(TOLD_REJECTED, self.product, until, now, reason="no_answer")
            return
        granted = hold.accepted_until or hold.until
        if granted < until - TRIM_MARGIN:
            # Kept on for less than the mixing takes: said in the one notice.
            self._tell(TOLD_TRIMMED, self.product, until, now, granted=granted)

    # --- helpers -----------------------------------------------------------
    def _session_expected(self, now: datetime) -> bool:
        """Whether a cooperative session may still come back after a restart."""
        if self._restored_at is None or not self._options.get(CONF_COOPERATIVE):
            return False
        return now - self._restored_at < LINK_GRACE

    def _drop_hold(self) -> None:
        link = self._coordinator.link
        if HOLD_ID in link.holds:
            link.release_hold(HOLD_ID)
        self._asked_for = self._asked_until = self._asked_at = None

    def _end(self) -> None:
        """The mixing is over, or was cancelled: nothing is left pending."""
        self._coordinator.link.release_hold(HOLD_ID)
        self.until = None
        self.product = None
        self.told = None
        self._asked_for = self._asked_until = self._asked_at = None
        self._restored_at = None
        self._coordinator.async_schedule_save()

    def _tell(
        self,
        what: str,
        product: str | None,
        until: datetime,
        now: datetime,
        *,
        reason: str | None = None,
        granted: datetime | None = None,
        once: bool = True,
    ) -> None:
        """The one notice of a mixing: the pump may not run for all of it."""
        if once:
            if self.told is not None:
                return
            self.told = what
        hass = self._hass
        name = text(hass, f"poured_{product}")
        left = max(math.ceil((until - now).total_seconds() / 60.0), 1)
        placeholders: dict[str, Any] = {"product": name, "minutes": left}
        if what == TOLD_REJECTED:
            placeholders["reason"] = refusal_reason(hass, reason)
        if granted is not None:
            placeholders["granted"] = max(
                math.floor((granted - now).total_seconds() / 60.0), 0
            )
        _LOGGER.info("Product added by hand (%s): %s", product, what)
        hass.async_create_task(
            self._coordinator.notifier.async_send(
                NOTIFY_MIX,
                text(hass, "mix_title", product=name),
                text(hass, what, **placeholders),
                # One matter for each mixing, whatever its figures say.
                reason=f"{what}:{until.isoformat()}",
            )
        )
        self._coordinator.async_schedule_save()
