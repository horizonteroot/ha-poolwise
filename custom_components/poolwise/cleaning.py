"""Cleaning mode: the pool vacuum and the backwash of the filter, step by step.

Three things a person does with their hands on the valves, with PoolWise
looking after the pump and the dosing meanwhile:

- *vacuum*: 1) close the skimmer valves and open the one of the vacuum;
  2) PoolWise keeps the pump running (a run and a hold, longer than the
  ones of a dose and renewable) while the floor is vacuumed; 3) open the
  skimmers again and close the vacuum valve;
- *vacuum to waste*, for a lot of mud: the same with the multiport valve on
  waste, so the mud never reaches the filter. Water is lost and the pool
  has to be topped up afterwards;
- *backwash*: backwash and rinse, each for its time, and back to filter.

The multiport valve is never moved with the pump running: before every
change of position PoolWise stops the pump (a safety stop with the reason
``cleaning``, set only when the stop is free and taken away only when it is
this one), waits for the user to say the valve is in place, runs the pump
for the time of the step and stops it again.

Nothing is dosed from the start to the end. While the floor is vacuumed the
power of the pump is watched: a drop like the one of a dirty filter means
it is time to backwash. A finished backwash counts as a clean filter.

With the suction already on a pool cleaner that hangs from it all the time
there are no valves to move to vacuum: the steps say so, and only the
multiport valve is asked for.
"""

from __future__ import annotations

import asyncio
from datetime import datetime, timedelta
import logging
from typing import TYPE_CHECKING, Any

from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.util import dt as dt_util

from .boost import END_CLEANING, START_CLEANING
from .const import (
    CONF_BACKWASH_SECONDS,
    CONF_CLEANING_HOLD_HOURS,
    CONF_FILTER_CLOG_DROP,
    CONF_PUMP_POWER_SENSOR,
    CONF_RINSE_SECONDS,
    DOMAIN,
)
from .inputs import get_state, parse_float
from .messages import number, text
from .model.chemistry import STATUS_CLEANING

if TYPE_CHECKING:
    from .coordinator import PoolWiseCoordinator

_LOGGER = logging.getLogger(__name__)

SAFETY_CLEANING = "cleaning"
HOLD_ID = "cleaning"

MODE_VACUUM = "vacuum"
MODE_WASTE = "vacuum_to_waste"
MODE_BACKWASH = "backwash"
MODES = [MODE_VACUUM, MODE_WASTE, MODE_BACKWASH]
VACUUM_MODES = (MODE_VACUUM, MODE_WASTE)

STATE_IDLE = "idle"
STATE_VALVES = "valves"
STATE_TO_WASTE = "to_waste"
STATE_VACUUMING = "vacuuming"
STATE_RESTORE = "restore"
STATE_FROM_WASTE = "from_waste"
STATE_TO_BACKWASH = "to_backwash"
STATE_BACKWASHING = "backwashing"
STATE_TO_RINSE = "to_rinse"
STATE_RINSING = "rinsing"
STATE_TO_FILTER = "to_filter"
STATE_DONE = "done"
STATE_CANCELLED = "cancelled"
STATES = [
    STATE_IDLE,
    STATE_VALVES,
    STATE_TO_WASTE,
    STATE_VACUUMING,
    STATE_RESTORE,
    STATE_FROM_WASTE,
    STATE_TO_BACKWASH,
    STATE_BACKWASHING,
    STATE_TO_RINSE,
    STATE_RINSING,
    STATE_TO_FILTER,
    STATE_DONE,
    STATE_CANCELLED,
]
STEPS = {
    MODE_VACUUM: [STATE_VALVES, STATE_VACUUMING, STATE_RESTORE],
    MODE_WASTE: [STATE_TO_WASTE, STATE_VACUUMING, STATE_FROM_WASTE],
    MODE_BACKWASH: [
        STATE_TO_BACKWASH,
        STATE_BACKWASHING,
        STATE_TO_RINSE,
        STATE_RINSING,
        STATE_TO_FILTER,
    ],
}
# The steps in which the multiport valve is moved: the pump is held stopped.
STOPPED_STATES = {
    STATE_TO_WASTE,
    STATE_FROM_WASTE,
    STATE_TO_BACKWASH,
    STATE_TO_RINSE,
    STATE_TO_FILTER,
}
# The steps that wait for the user to say they are done.
WAITING_STATES = {STATE_VALVES, STATE_RESTORE, *STOPPED_STATES}
TIMED_STATES = {STATE_BACKWASHING, STATE_RINSING}
ACTIVE_STATES = {*WAITING_STATES, STATE_VACUUMING, *TIMED_STATES}
# The step that puts everything back, for each mode.
LAST_STEP = {
    MODE_VACUUM: STATE_RESTORE,
    MODE_WASTE: STATE_FROM_WASTE,
    MODE_BACKWASH: STATE_TO_FILTER,
}

PUMP_TIMEOUT = 90.0  # s for the pump to be seen running (or stopped)
RUN_MARGIN = 120.0  # s asked for over a timed run: it is ended from here
POWER_SETTLE = timedelta(minutes=2)  # before the power of a run is a reference
POWER_LOW_FOR = timedelta(seconds=90)
HISTORY_KEPT = 20
NEXT_DAY_HOUR = 8  # a floor still dirty is asked about again from this hour
# The steps that ask for the valves of the vacuum, or to push it around.
CLEANER_STEPS = {
    STATE_VALVES,
    STATE_TO_WASTE,
    STATE_VACUUMING,
    STATE_RESTORE,
    STATE_FROM_WASTE,
}


def _iso(value: datetime | None) -> str | None:
    return value.isoformat() if value else None


def _when(value: Any) -> datetime | None:
    return datetime.fromisoformat(value) if value else None


class CleaningAssistant:
    """The cleaning under way, if any, and what is still to be cleaned."""

    def __init__(self, hass: HomeAssistant, coordinator: PoolWiseCoordinator) -> None:
        """Initialise."""
        self._hass = hass
        self._coordinator = coordinator
        self._options = coordinator.options
        self.state = STATE_IDLE
        self.mode: str | None = None
        self.started_at: datetime | None = None
        self.run_started: datetime | None = None
        self.run_ends: datetime | None = None
        self.floor_clean = False
        self.vacuumed = False
        self.washed = False
        self.power_drop = False
        self.problem: str | None = None
        # What is still to be done by hand.
        self.vacuum_wanted: dict[str, Any] | None = None
        self.vacuum_snoozed: datetime | None = None
        self.backwash_due = False
        self.last: dict[str, Any] | None = None
        self.history: list[dict[str, Any]] = []
        self._task: asyncio.Task[None] | None = None
        self._power_reference: float | None = None
        self._power_low_since: datetime | None = None
        self._ending = False

    # --- persistence -------------------------------------------------------
    def as_dict(self) -> dict[str, Any]:
        """Serialise."""
        return {
            "state": self.state,
            "mode": self.mode,
            "started_at": _iso(self.started_at),
            "floor_clean": self.floor_clean,
            "vacuumed": self.vacuumed,
            "washed": self.washed,
            "power_drop": self.power_drop,
            "vacuum_wanted": self.vacuum_wanted,
            "vacuum_snoozed": _iso(self.vacuum_snoozed),
            "backwash_due": self.backwash_due,
            "last": self.last,
            "history": [dict(item) for item in self.history],
        }

    def load(self, data: dict[str, Any] | None) -> None:
        """Restore. A cleaning cut by a restart goes to its last step: the
        valves may be anywhere, and only the user can say they are back."""
        if not data:
            return
        self.mode = data.get("mode")
        self.started_at = _when(data.get("started_at"))
        self.floor_clean = bool(data.get("floor_clean"))
        self.vacuumed = bool(data.get("vacuumed"))
        self.washed = bool(data.get("washed"))
        self.power_drop = bool(data.get("power_drop"))
        self.vacuum_wanted = data.get("vacuum_wanted") or None
        self.vacuum_snoozed = _when(data.get("vacuum_snoozed"))
        self.backwash_due = bool(data.get("backwash_due"))
        self.last = data.get("last") or None
        self.history = [dict(item) for item in data.get("history") or []]
        state = data.get("state") or STATE_IDLE
        if state in ACTIVE_STATES and self.mode in LAST_STEP:
            state = LAST_STEP[self.mode]
            self.problem = "restarted"
        self.state = state if state in STATES else STATE_IDLE

    @callback
    def restore_safety(self) -> None:
        """After a restart: the pump stays stopped only while the multiport
        valve may still be out of its place."""
        link = self._coordinator.link
        if self.state in STOPPED_STATES:
            if link.safety is None:
                link.safety = SAFETY_CLEANING
        elif link.safety == SAFETY_CLEANING:
            link.clear_safety()

    # --- state -------------------------------------------------------------
    @property
    def active(self) -> bool:
        """Whether a cleaning is under way."""
        return self.state in ACTIVE_STATES

    def dosing_pause(self) -> str | None:
        """Why nothing is dosed now; None: the cleaning does not stop it."""
        return STATUS_CLEANING if self.active else None

    def _error(self, key: str) -> ServiceValidationError:
        return ServiceValidationError(translation_domain=DOMAIN, translation_key=key)

    def _hold_hours(self) -> float:
        return float(self._options[CONF_CLEANING_HOLD_HOURS])

    def _seconds(self, state: str) -> float:
        key = (
            CONF_BACKWASH_SECONDS if state == STATE_BACKWASHING else CONF_RINSE_SECONDS
        )
        return float(self._options[key])

    # --- the pump ----------------------------------------------------------
    def _hold_pump_stopped(self) -> None:
        """Stop the pump and keep it stopped; never over another stop."""
        link = self._coordinator.link
        if link.safety is None:
            link.set_safety(SAFETY_CLEANING)

    def _let_pump_run(self) -> None:
        link = self._coordinator.link
        if link.safety == SAFETY_CLEANING:
            link.clear_safety()

    async def _async_stop_pump(self, hold: bool) -> None:
        """End the run of the cleaning; ``hold`` keeps the pump stopped."""
        coordinator = self._coordinator
        coordinator.link.release_hold(HOLD_ID)
        if hold:
            self._hold_pump_stopped()
        boost = coordinator.boost
        if boost.active and boost.start_cause == START_CLEANING:
            await boost.async_finish(END_CLEANING)

    async def _async_run_pump(self, seconds: float) -> None:
        """Run the pump for the cleaning: a run, and a hold over it."""
        coordinator = self._coordinator
        link = coordinator.link
        self._let_pump_run()
        boost = coordinator.boost
        await boost.async_start(seconds / 3600.0, START_CLEANING)
        # A boost that was already running is the one of the cleaning now.
        boost.start_cause = START_CLEANING
        if link.managed:
            link.release_hold(HOLD_ID)
            link.request_hold(
                HOLD_ID, dt_util.utcnow() + timedelta(seconds=seconds), SAFETY_CLEANING
            )

    # --- actions -----------------------------------------------------------
    async def async_start(self, mode: str = MODE_VACUUM) -> None:
        """Start a cleaning; while the floor is vacuumed, it gets more time."""
        if self.active:
            if mode == self.mode and self.state == STATE_VACUUMING:
                await self.async_next()
                return
            raise self._error("cleaning_running")
        if mode not in MODES:
            raise self._error("cleaning_mode")
        coordinator = self._coordinator
        if coordinator.link.safety is not None or coordinator.calibration.active():
            raise self._error("cleaning_safety_stop")
        coordinator.dosing.stop_all(SAFETY_CLEANING)
        now = dt_util.utcnow()
        self.mode = mode
        self.state = STEPS[mode][0]
        self.started_at = now
        self.run_started = self.run_ends = None
        self.floor_clean = self.vacuumed = self.washed = False
        self.power_drop = False
        self.problem = None
        self._power_reference = self._power_low_since = None
        if self.state in STOPPED_STATES:
            boost = coordinator.boost
            self._hold_pump_stopped()
            if boost.active:
                await boost.async_finish(END_CLEANING)
        await self._async_changed()

    async def async_next(self) -> None:
        """The user says the step is done (or asks for more time to vacuum)."""
        state = self.state
        if state == STATE_VACUUMING:
            await self._async_vacuum()
            return
        if state not in WAITING_STATES:
            raise self._error("cleaning_not_waiting")
        self.problem = None
        if state in (STATE_VALVES, STATE_TO_WASTE):
            await self._async_vacuum()
        elif state in (STATE_TO_BACKWASH, STATE_TO_RINSE):
            timed = STATE_BACKWASHING if state == STATE_TO_BACKWASH else STATE_RINSING
            self.state = timed
            self._run(self._async_timed(timed, state))
            await self._async_changed()
        else:
            await self._async_finish()

    async def async_stop(self, floor_clean: bool = False) -> None:
        """End the cleaning from wherever it is.

        Whatever was started is put back first: from any step that may have
        left the multiport valve out of its place, the next thing is the
        last step, with the pump stopped until the user says it is back.
        """
        if not self.active:
            raise self._error("cleaning_not_running")
        self.floor_clean = self.floor_clean or floor_clean
        state, mode = self.state, self.mode
        assert mode is not None
        self._stop_task()
        if state == STATE_VALVES:
            self.state = STATE_CANCELLED
            await self._async_release()
            await self._async_changed()
            return
        if state == LAST_STEP[mode]:
            await self._async_finish()
            return
        await self._async_stop_pump(hold=LAST_STEP[mode] in STOPPED_STATES)
        self.run_started = self.run_ends = None
        self.state = LAST_STEP[mode]
        await self._async_changed()

    @callback
    def async_shutdown(self) -> None:
        """Home Assistant stops or the entry unloads: the timers go."""
        self._stop_task()

    # --- steps -------------------------------------------------------------
    def _run(self, coro: Any) -> None:
        self._stop_task()
        self._task = self._coordinator.config_entry.async_create_background_task(
            self._hass, coro, "poolwise cleaning"
        )

    def _stop_task(self) -> None:
        task, self._task = self._task, None
        if task is not None and not task.done() and task is not asyncio.current_task():
            task.cancel()

    async def _async_vacuum(self) -> None:
        """Run the pump for the vacuum, or give it its time again."""
        seconds = self._hold_hours() * 3600.0
        try:
            await self._async_run_pump(seconds)
        except HomeAssistantError:
            if self.state in STOPPED_STATES:
                self._hold_pump_stopped()
            raise
        now = dt_util.utcnow()
        if self.state != STATE_VACUUMING:
            self.run_started = now
            self._power_reference = self._power_low_since = None
        self.state = STATE_VACUUMING
        self.vacuumed = True
        self.run_ends = now + timedelta(seconds=seconds)
        await self._async_changed()

    async def _async_end_vacuum(self, reason: str) -> None:
        """The time to vacuum is over, or the pump was stopped by somebody."""
        if self.state != STATE_VACUUMING or self.mode is None or self._ending:
            return
        self._ending = True
        try:
            last = LAST_STEP[self.mode]
            await self._async_stop_pump(hold=last in STOPPED_STATES)
            self.run_started = self.run_ends = None
            self.state = last
            self._notify(
                "cleaning_time_over" if reason == "time" else "cleaning_pump_stopped"
            )
            await self._async_changed()
        finally:
            self._ending = False

    async def _async_timed(self, state: str, back: str) -> None:
        """One timed run: pump on, its seconds, pump off and held stopped."""
        coordinator = self._coordinator
        seconds = self._seconds(state)
        try:
            await self._async_run_pump(seconds + RUN_MARGIN)
        except HomeAssistantError as err:
            _LOGGER.warning("Cleaning: the pump could not be started: %s", err)
            await self._async_fail(back, "pump_refused")
            return
        waited = 0.0
        while coordinator.read_pump_running() is not True:
            if waited >= PUMP_TIMEOUT:
                await self._async_fail(back, "pump_not_started")
                return
            await asyncio.sleep(1.0)
            waited += 1.0
        now = dt_util.utcnow()
        self.run_started, self.run_ends = now, now + timedelta(seconds=seconds)
        coordinator.async_update_listeners()
        await asyncio.sleep(seconds)
        await self._async_stop_pump(hold=True)
        self.run_started = self.run_ends = None
        if state == STATE_BACKWASHING:
            self.washed = True
            self.state = STATE_TO_RINSE
        else:
            self.state = STATE_TO_FILTER
        await self._async_changed()

    async def _async_fail(self, back: str, problem: str) -> None:
        """A timed run could not be given: back to waiting, pump stopped."""
        await self._async_stop_pump(hold=True)
        self.run_started = self.run_ends = None
        self.problem = problem
        self.state = back
        self._notify("cleaning_pump_failed")
        await self._async_changed()

    async def _async_release(self) -> None:
        await self._async_stop_pump(hold=False)
        self._let_pump_run()

    async def _async_finish(self) -> None:
        """Everything is back in its place: log it and go back to normal."""
        coordinator = self._coordinator
        now = dt_util.utcnow()
        mode = self.mode
        await self._async_release()
        self.last = {
            "mode": mode,
            "started_at": _iso(self.started_at),
            "ended_at": now.isoformat(),
            "vacuumed": self.vacuumed,
            "floor_clean": self.floor_clean,
            "backwashed": self.washed,
            "power_drop": self.power_drop,
        }
        self.history.append(dict(self.last))
        del self.history[:-HISTORY_KEPT]
        if self.vacuumed:
            if self.floor_clean:
                self.vacuum_wanted = None
                self.vacuum_snoozed = None
            elif self.vacuum_wanted is not None:
                self.vacuum_snoozed = self._next_day(now)
        self.run_started = self.run_ends = None
        self.state = STATE_DONE
        if self.washed:
            # A backwash counts as a clean filter, for its hours and for the
            # power the pump is expected to draw.
            self.backwash_due = False
            await coordinator.care.async_filter_cleaned()
        _LOGGER.info("Cleaning finished: %s", self.last)
        await self._async_changed()

    def _next_day(self, now: datetime) -> datetime:
        local = dt_util.as_local(now)
        tomorrow = (local + timedelta(days=1)).replace(
            hour=NEXT_DAY_HOUR, minute=0, second=0, microsecond=0
        )
        return dt_util.as_utc(tomorrow)

    async def _async_changed(self) -> None:
        await self._coordinator.async_save_now()
        self._coordinator.async_evaluate()

    # --- every evaluation --------------------------------------------------
    @callback
    def evaluate(self, now: datetime) -> None:
        """The time to vacuum and the power of the pump meanwhile."""
        if self.state != STATE_VACUUMING:
            return
        coordinator = self._coordinator
        boost = coordinator.boost
        over = self.run_ends is not None and now >= self.run_ends
        stopped = not boost.active or boost.start_cause != START_CLEANING
        if over or stopped:
            self._hass.async_create_task(
                self._async_end_vacuum("time" if over else "stopped")
            )
            return
        self._watch_power(now)

    def _watch_power(self, now: datetime) -> None:
        """A drop like the one of a dirty filter: it is time to backwash."""
        if self.power_drop or self.run_started is None:
            return
        coordinator = self._coordinator
        power = parse_float(
            get_state(self._hass, self._options.get(CONF_PUMP_POWER_SENSOR))
        )
        if power is None or coordinator.pump_running is not True:
            return
        if now - self.run_started < POWER_SETTLE:
            return
        if self._power_reference is None:
            self._power_reference = power
            return
        drop = float(self._options[CONF_FILTER_CLOG_DROP]) / 100.0
        if power > self._power_reference * (1.0 - drop):
            self._power_low_since = None
            return
        if self._power_low_since is None:
            self._power_low_since = now
        elif now - self._power_low_since >= POWER_LOW_FOR:
            self.power_drop = True
            self.backwash_due = True
            self._notify(
                "cleaning_power_drop",
                percent=number(
                    self._hass,
                    (1.0 - power / self._power_reference) * 100.0,
                    0,
                ),
            )

    # --- what is still to be cleaned ---------------------------------------
    def want_vacuum(self, reason: str, now: datetime) -> None:
        """The floor needs the vacuum (after mud rain, or on request)."""
        if self.vacuum_wanted is None:
            self.vacuum_wanted = {"reason": reason, "since": now.isoformat()}
        self.vacuum_snoozed = None

    async def async_floor_clean(self) -> None:
        """The user says the floor is clean: the vacuum is not asked again."""
        self.vacuum_wanted = None
        self.vacuum_snoozed = None
        if self.active and self.mode in VACUUM_MODES:
            await self.async_stop(floor_clean=True)
            return
        await self._async_changed()

    def vacuum_task(self, now: datetime) -> dict[str, Any] | None:
        """The task of vacuuming the pool, when it is due."""
        if self.vacuum_wanted is None or (self.active and self.mode in VACUUM_MODES):
            return None
        if self.vacuum_snoozed is not None and now < self.vacuum_snoozed:
            return None
        return dict(self.vacuum_wanted)

    def backwash_task(self) -> bool:
        """Whether the filter should be backwashed (the power dropped)."""
        return self.backwash_due and not (self.active and self.mode == MODE_BACKWASH)

    # --- words -------------------------------------------------------------
    def instructions(self) -> str | None:
        """What the user has to do now, in words."""
        hass = self._hass
        state = self.state
        if state == STATE_IDLE or self.mode is None:
            return None
        ends = (
            dt_util.as_local(self.run_ends).strftime("%H:%M") if self.run_ends else "?"
        )
        key = f"cleaning_step_{state}"
        if state in CLEANER_STEPS and self._coordinator.suction.on_cleaner:
            # The cleaner is already sucking: no valves to move for it.
            key += "_cleaner"
        words = text(
            hass,
            key,
            time=ends,
            hours=number(hass, self._hold_hours()),
            backwash=number(hass, float(self._options[CONF_BACKWASH_SECONDS]), 0),
            rinse=number(hass, float(self._options[CONF_RINSE_SECONDS]), 0),
        )
        if state == STATE_VACUUMING and self.mode == MODE_WASTE:
            words += " " + text(hass, "cleaning_waste_note")
        if state == STATE_VACUUMING and self.power_drop:
            words += " " + text(hass, "cleaning_power_note")
        if self.problem is not None and self.active:
            words = text(hass, f"cleaning_problem_{self.problem}") + " " + words
        return words

    def attributes(self) -> dict[str, Any]:
        """Everything about the cleaning, for the attributes of its sensor."""
        steps = STEPS.get(self.mode or "", [])
        return {
            "mode": self.mode if self.state != STATE_IDLE else None,
            "step": steps.index(self.state) + 1 if self.state in steps else None,
            "steps": len(steps) or None,
            "instructions": self.instructions(),
            "waiting": self.state in WAITING_STATES,
            "pump_held_stopped": self._coordinator.link.safety == SAFETY_CLEANING,
            "ends_at": _iso(self.run_ends),
            "started_at": _iso(self.started_at) if self.active else None,
            "power_drop": self.power_drop,
            "problem": self.problem if self.active else None,
            "vacuum_wanted": self.vacuum_wanted,
            "vacuum_asked_again_at": _iso(self.vacuum_snoozed),
            "backwash_due": self.backwash_due,
            "last": self.last,
        }

    def _notify(self, message: str, **placeholders: Any) -> None:
        hass = self._hass
        hass.async_create_task(
            self._coordinator.notifier.async_send(
                "cleaning",
                text(hass, f"{message}_title", **placeholders),
                text(hass, message, **placeholders),
            )
        )
