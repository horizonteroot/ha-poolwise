"""Calibration assistant: guides a calibration or a check of a probe, step by
step, and learns from it how the probe is doing.

A calibration goes point by point, always from the midpoint (pH 7) out:

1. *prepare*: stop the pump and close the valves, take the probe out, rinse
   it and put it in the first solution; the user says when it is in;
2. *settling*: PoolWise waits a minimum time and then for a stable reading,
   keeps that reading and the time it took, presses the calibration button
   of the controller for that point and reads again;
3. *rinse*: rinse the probe and put it in the next solution; then 2 again;
4. *done*: the health of the probe is worked out from the readings taken
   before each point was set (offset, slope, response time) and kept.

If a reading never settles, the assistant stops at *slow*: the user can go
on with the last reading (the probe is slow, which is noted) or cancel.

A check is the same without pressing anything: the reading in a standard
solution against its value, a better reference than any test kit.

While it runs, the product of the probe is not dosed and the pump is kept
stopped: a safety stop with the reason ``probe_maintenance`` (SolarSplit is
told in a cooperative session; without it PoolWise keeps the pump off).
"""

from __future__ import annotations

import asyncio
from datetime import datetime
import logging
from typing import TYPE_CHECKING, Any

from homeassistant.const import ATTR_ENTITY_ID
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import ServiceValidationError
from homeassistant.util import dt as dt_util

from .const import (
    CALIBRATION_BUTTON_KEYS,
    CONF_CALIBRATION_MAX_MINUTES,
    CONF_CALIBRATION_MIN_WAIT,
    CONF_CALIBRATION_STABLE_SECONDS,
    CONF_HEALTH_RESPONSE_FAIR,
    CONF_HEALTH_RESPONSE_GOOD,
    CONF_HEALTH_SLOPE_FAIR,
    CONF_HEALTH_SLOPE_GOOD,
    CONF_ORP_STABLE_TOLERANCE,
    CONF_ORP_STANDARD,
    CONF_PH_STABLE_TOLERANCE,
    DOMAIN,
    PROBE_ORP,
    PROBE_PH,
    PROBE_PRODUCT,
    PROBE_SENSOR_KEYS,
)
from .inputs import read_float
from .messages import number, text
from .model.calibration import (
    HEALTH_WORN,
    HealthThresholds,
    PointReading,
    assess,
    stable,
)
from .model.probes import (
    CALIBRATION_HIGH,
    CALIBRATION_LOW,
    CALIBRATION_MID,
    CALIBRATION_SINGLE,
    calibration_kind,
)

if TYPE_CHECKING:
    from .coordinator import PoolWiseCoordinator

_LOGGER = logging.getLogger(__name__)

SAFETY_PROBE_MAINTENANCE = "probe_maintenance"

MODE_CALIBRATE = "calibrate"
MODE_CHECK = "check"
MODES = [MODE_CALIBRATE, MODE_CHECK]

STATE_IDLE = "idle"
STATE_PREPARE = "prepare"
STATE_SETTLING = "settling"
STATE_SLOW = "slow"
STATE_RINSE = "rinse"
STATE_DONE = "done"
STATE_CANCELLED = "cancelled"
STATE_FAILED = "failed"
STATES = [
    STATE_IDLE,
    STATE_PREPARE,
    STATE_SETTLING,
    STATE_SLOW,
    STATE_RINSE,
    STATE_DONE,
    STATE_CANCELLED,
    STATE_FAILED,
]
ACTIVE_STATES = {STATE_PREPARE, STATE_SETTLING, STATE_SLOW, STATE_RINSE}

DEFAULT_PH_POINTS = [7.0, 4.0]
PH_POINTS = (7.0, 4.0, 10.0)
SAMPLE_INTERVAL = 5.0  # s between readings
AFTER_PRESS = 10.0  # s from pressing a calibration button to reading again
SLEEP_SCALE = 1.0  # real seconds slept for each second of the assistant (tests)
POINT_KIND = {7.0: CALIBRATION_MID, 4.0: CALIBRATION_LOW, 10.0: CALIBRATION_HIGH}


def ordered_points(
    probe: str, points: list[float] | None, orp_standard: float
) -> list[float]:
    """Points of a calibration, the midpoint first."""
    if probe == PROBE_ORP:
        return [float(points[0]) if points else orp_standard]
    chosen = [float(p) for p in (points or DEFAULT_PH_POINTS)]
    unknown = [p for p in chosen if p not in PH_POINTS]
    if unknown:
        raise ServiceValidationError(
            translation_domain=DOMAIN,
            translation_key="calibration_points",
            translation_placeholders={"points": ", ".join(map(str, unknown))},
        )
    unique = sorted(set(chosen), key=lambda p: (p != 7.0, PH_POINTS.index(p)))
    return unique


class CalibrationAssistant:
    """The calibration or check that is under way, if any."""

    def __init__(self, hass: HomeAssistant, coordinator: PoolWiseCoordinator) -> None:
        """Initialise."""
        self._hass = hass
        self._coordinator = coordinator
        self._options = coordinator.options
        self.state = STATE_IDLE
        self.probe: str | None = None
        self.mode = MODE_CALIBRATE
        self.points: list[float] = []
        self.index = 0
        self.readings: list[PointReading] = []
        self.started_at: datetime | None = None
        self.result: dict[str, Any] | None = None
        self.last_reading: float | None = None
        self.elapsed = 0.0
        self._task: asyncio.Task[None] | None = None
        self._expected: set[str] = set()
        self._set_safety = False

    # --- state -------------------------------------------------------------
    def active(self, probe: str | None = None) -> bool:
        """Whether a calibration or check is under way (of that probe)."""
        if self.state not in ACTIVE_STATES:
            return False
        return probe is None or probe == self.probe

    def expects(self, entity_id: str) -> bool:
        """Whether a press of that button was made by the assistant."""
        return entity_id in self._expected

    @property
    def point(self) -> float | None:
        """Standard solution the probe is in, or goes into next."""
        if not self.points or self.index >= len(self.points):
            return None
        return self.points[self.index]

    def _settings(self) -> tuple[float, float, float, float]:
        options = self._options
        tolerance = float(
            options[
                CONF_PH_STABLE_TOLERANCE
                if self.probe == PROBE_PH
                else CONF_ORP_STABLE_TOLERANCE
            ]
        )
        return (
            float(options[CONF_CALIBRATION_MIN_WAIT]),
            float(options[CONF_CALIBRATION_STABLE_SECONDS]),
            tolerance,
            float(options[CONF_CALIBRATION_MAX_MINUTES]) * 60.0,
        )

    def thresholds(self) -> HealthThresholds:
        """Limits between a good, a fair and a worn probe, from the options."""
        options = self._options
        return HealthThresholds(
            slope_good=float(options[CONF_HEALTH_SLOPE_GOOD]),
            slope_fair=float(options[CONF_HEALTH_SLOPE_FAIR]),
            response_good=float(options[CONF_HEALTH_RESPONSE_GOOD]),
            response_fair=float(options[CONF_HEALTH_RESPONSE_FAIR]),
        )

    def button_for(self, probe: str, point: float) -> str | None:
        """Calibration button of the controller for a point."""
        wanted = CALIBRATION_SINGLE if probe == PROBE_ORP else POINT_KIND.get(point)
        for entity_id in self._options.get(CALIBRATION_BUTTON_KEYS[probe]) or []:
            if calibration_kind(probe, entity_id) == wanted:
                return entity_id
        return None

    # --- actions -----------------------------------------------------------
    async def async_start(
        self, probe: str, points: list[float] | None = None, mode: str = MODE_CALIBRATE
    ) -> None:
        """Start a calibration or a check of a probe."""
        if self.active():
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="calibration_running"
            )
        if not self._options.get(PROBE_SENSOR_KEYS[probe]):
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="calibration_no_probe",
                translation_placeholders={"probe": probe},
            )
        chosen = ordered_points(probe, points, float(self._options[CONF_ORP_STANDARD]))
        if mode == MODE_CALIBRATE:
            missing = [p for p in chosen if self.button_for(probe, p) is None]
            if missing:
                raise ServiceValidationError(
                    translation_domain=DOMAIN,
                    translation_key="calibration_no_button",
                    translation_placeholders={
                        "points": ", ".join(self._point_text(p, probe) for p in missing)
                    },
                )
        self.probe = probe
        self.mode = mode
        self.points = chosen
        self.index = 0
        self.readings = []
        self.result = None
        self.last_reading = None
        self.elapsed = 0.0
        self.started_at = dt_util.utcnow()
        self.state = STATE_PREPARE
        link = self._coordinator.link
        self._set_safety = link.safety is None
        if self._set_safety:
            link.set_safety(SAFETY_PROBE_MAINTENANCE)
        self._notify_step()
        self._changed()

    async def async_next(self) -> None:
        """The user says the probe is in the solution (or goes on when slow)."""
        if self.state in (STATE_PREPARE, STATE_RINSE):
            self._run(self._async_settle())
            self.state = STATE_SETTLING
            self._changed()
            return
        if self.state == STATE_SLOW:
            if self.last_reading is None:
                raise ServiceValidationError(
                    translation_domain=DOMAIN, translation_key="calibration_no_reading"
                )
            self.state = STATE_SETTLING
            self._changed()
            self._run(self._async_take(self.last_reading, self.elapsed, slow=True))
            return
        raise ServiceValidationError(
            translation_domain=DOMAIN, translation_key="calibration_not_waiting"
        )

    async def async_cancel(self) -> None:
        """Stop the calibration or check; nothing is kept."""
        if not self.active():
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="calibration_not_running"
            )
        self._stop_task()
        self.state = STATE_CANCELLED
        self._release()
        self._changed()

    @callback
    def async_shutdown(self) -> None:
        """Home Assistant stops or the entry unloads: drop what is under way."""
        self._stop_task()
        if self.active():
            self.state = STATE_CANCELLED
            self._release()

    @callback
    def restore_safety(self) -> None:
        """A safety stop of an assistant cut by a restart is not kept."""
        link = self._coordinator.link
        if link.safety == SAFETY_PROBE_MAINTENANCE:
            link.clear_safety()

    # --- steps -------------------------------------------------------------
    def _run(self, coro: Any) -> None:
        self._stop_task()
        self._task = self._coordinator.config_entry.async_create_background_task(
            self._hass, coro, "poolwise calibration"
        )

    def _stop_task(self) -> None:
        task, self._task = self._task, None
        if task is not None and not task.done() and task is not asyncio.current_task():
            task.cancel()

    async def _async_settle(self) -> None:
        """Wait for a stable reading in the solution."""
        assert self.probe is not None
        entity_id = self._options[PROBE_SENSOR_KEYS[self.probe]]
        min_wait, window, tolerance, longest = self._settings()
        needed = max(round(window / SAMPLE_INTERVAL), 2)
        samples: list[float] = []
        self.elapsed = 0.0
        while True:
            await asyncio.sleep(SAMPLE_INTERVAL * SLEEP_SCALE)
            self.elapsed += SAMPLE_INTERVAL
            value = read_float(self._hass, entity_id)
            if value is None:
                samples.clear()
                continue
            self.last_reading = value
            samples.append(value)
            del samples[:-needed]
            if (
                self.elapsed >= min_wait
                and len(samples) == needed
                and stable(samples, tolerance)
            ):
                response = max(self.elapsed - window, 0.0)
                await self._async_take(sum(samples) / len(samples), response)
                return
            if self.elapsed >= longest:
                self.state = STATE_SLOW
                self._notify_step()
                self._changed()
                return
            self._coordinator.async_update_listeners()

    async def _async_take(
        self, before: float, response: float, slow: bool = False
    ) -> None:
        """Keep the reading of a point, set it and go on."""
        assert self.probe is not None and self.point is not None
        probe, point = self.probe, self.point
        reading = PointReading(point, before, response, slow=slow)
        if self.mode == MODE_CALIBRATE:
            button = self.button_for(probe, point)
            if button is None:
                self._fail("calibration_no_button")
                return
            self._expected.add(button)
            try:
                await self._async_press(button)
            except Exception as err:  # any failure of the controller ends it
                _LOGGER.warning("Calibration button %s failed: %s", button, err)
                self._fail("calibration_press_failed")
                return
            await asyncio.sleep(AFTER_PRESS * SLEEP_SCALE)
            reading.after = read_float(
                self._hass, self._options[PROBE_SENSOR_KEYS[probe]]
            )
        self.readings.append(reading)
        self.index += 1
        if self.index < len(self.points):
            self.state = STATE_RINSE
            self._notify_step()
            self._changed()
            return
        self._finish()

    async def _async_press(self, entity_id: str) -> None:
        """Press a calibration button of the controller."""
        await self._hass.services.async_call(
            "button", "press", {ATTR_ENTITY_ID: entity_id}, blocking=True
        )

    def _finish(self) -> None:
        assert self.probe is not None
        probe = self.probe
        coordinator = self._coordinator
        probes = coordinator.probes
        if self.mode == MODE_CALIBRATE:
            assessment = assess(probe, self.readings, self.thresholds())
            details = {
                "points": [r.as_dict() for r in self.readings],
                **assessment.as_dict(),
            }
            for reading in self.readings:
                kind = (
                    CALIBRATION_SINGLE
                    if probe == PROBE_ORP
                    else POINT_KIND[reading.standard]
                )
                # One entry in the history, with the last point: the whole
                # calibration and what it showed.
                last = reading is self.readings[-1]
                probes.log_calibration(
                    probe,
                    kind,
                    "assistant",
                    details if last else None,
                    history=last,
                )
            self.result = {"mode": self.mode, **details}
            message = (
                "calibration_done_worn"
                if assessment.health == HEALTH_WORN
                else "calibration_done"
            )
            self._notify(
                message,
                probe=text(self._hass, f"probe_{probe}"),
                health=text(self._hass, f"health_{assessment.health}"),
                offset=self._figure(assessment.offset),
                slope="?"
                if assessment.slope is None
                else number(self._hass, assessment.slope, 0),
                response="?"
                if assessment.response_s is None
                else number(self._hass, assessment.response_s, 0),
            )
        else:
            first = self.readings[0]
            now = dt_util.utcnow()
            status = probes.health[probe].add_verification(
                now, first.standard, first.before
            )
            probes.record_check(
                probe,
                "standard",
                status != "fail",
                first.before - first.standard,
                first.standard,
                first.before,
            )
            self.result = {
                "mode": self.mode,
                "points": [r.as_dict() for r in self.readings],
                "deviation": round(first.before - first.standard, 3),
                "status": status,
            }
            self._notify(
                "check_done",
                probe=text(self._hass, f"probe_{probe}"),
                deviation=self._figure(first.before - first.standard),
                result=text(self._hass, f"check_result_{status}"),
            )
        self.state = STATE_DONE
        self._release()
        self._changed()

    def _fail(self, reason: str) -> None:
        self.state = STATE_FAILED
        self.result = {"mode": self.mode, "error": reason}
        self._release()
        self._notify(reason + "_notice", probe=text(self._hass, f"probe_{self.probe}"))
        self._changed()

    def _release(self) -> None:
        self._expected.clear()
        if self._set_safety:
            link = self._coordinator.link
            if link.safety == SAFETY_PROBE_MAINTENANCE:
                link.clear_safety()
        self._set_safety = False
        if self.probe is not None:
            self._coordinator.dosing.resume(PROBE_PRODUCT[self.probe])

    def _changed(self) -> None:
        self._coordinator.hass.async_create_task(self._coordinator.async_save_now())
        self._coordinator.async_evaluate()

    # --- words -------------------------------------------------------------
    def _figure(self, value: float | None) -> str:
        if value is None:
            return "?"
        return number(self._hass, value, 2 if self.probe == PROBE_PH else 0)

    def _point_text(self, point: float, probe: str | None = None) -> str:
        probe = probe or self.probe
        if probe == PROBE_ORP:
            return f"{number(self._hass, point, 0)} mV"
        return f"pH {number(self._hass, point, 2)}"

    def instructions(self) -> str | None:
        """What the user has to do now, in words."""
        if self.probe is None:
            return None
        hass = self._hass
        name = text(hass, f"probe_{self.probe}")
        point = self.point
        solution = self._point_text(point) if point is not None else ""
        if self.state == STATE_PREPARE:
            return text(hass, "calibration_step_prepare", probe=name, solution=solution)
        if self.state == STATE_SETTLING:
            return text(hass, "calibration_step_settling", solution=solution)
        if self.state == STATE_SLOW:
            return text(hass, "calibration_step_slow", solution=solution)
        if self.state == STATE_RINSE:
            return text(hass, "calibration_step_rinse", probe=name, solution=solution)
        if self.state == STATE_DONE:
            return text(hass, "calibration_step_done", probe=name)
        if self.state == STATE_CANCELLED:
            return text(hass, "calibration_step_cancelled", probe=name)
        if self.state == STATE_FAILED:
            return text(hass, "calibration_step_failed", probe=name)
        return None

    def attributes(self) -> dict[str, Any]:
        """Everything about the assistant, for the attributes of its sensor."""
        return {
            "probe": self.probe,
            "mode": self.mode if self.probe else None,
            "points": list(self.points),
            "point": self.point,
            "step": self.index + 1 if self.active() else None,
            "steps": len(self.points) or None,
            "instructions": self.instructions(),
            "reading": self.last_reading,
            "elapsed_s": round(self.elapsed) if self.active() else None,
            "readings": [r.as_dict() for r in self.readings],
            "result": self.result,
            "started_at": self.started_at.isoformat() if self.started_at else None,
        }

    def _notify_step(self) -> None:
        if self.state == STATE_SLOW:
            self._notify(
                "calibration_slow", solution=self._point_text(self.point or 0.0)
            )

    def _notify(self, message: str, **placeholders: Any) -> None:
        hass = self._hass
        hass.async_create_task(
            self._coordinator.notifier.async_send(
                f"calibration_{self.probe}",
                text(hass, f"{message}_title", **placeholders),
                text(hass, message, **placeholders),
            )
        )
