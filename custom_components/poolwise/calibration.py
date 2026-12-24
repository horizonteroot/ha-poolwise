"""Calibration assistant: guides a calibration or a check of a probe, step by
step, and learns from it how the probe is doing.

A calibration goes point by point, always from the midpoint (pH 7) out:

1. *prepare*: stop the pump and close the valves, take the probe out, rinse
   it and put it in the first solution; the user says when it is in;
2. *settling*: PoolWise waits a minimum time and then for a settled reading
   (a whole window with next to no change, over several reports of the
   sensor), keeps that reading and the time it took, presses the
   calibration button of the controller for that point, waits for the
   sensor to report twice and checks that it now reads the standard;
3. *rinse*: rinse the probe and put it in the next solution; then 2 again;
4. *done*: the health of the probe is worked out from the points that can
   be relied on (offset, slope, response time) and kept.

If a reading never settles, the assistant stops at *slow* and asks: keep
waiting, set the point anyway (it then says nothing of the health of the
probe) or cancel. It never sets a point on a reading that still drifts by
itself. A point whose reading stays away from its standard once set is
*failed*: it is said, and it is not kept as calibrated.

The first calibration of a new probe starts by clearing the calibration of
the controller, when it has a button for it: the readings then describe the
new probe, not the correction of the old one. Without that button neither
the offset nor the slope is worked out from them.

A point set by hand with the button of the controller, during the
calibration or shortly after it, is taken in: read again and judged with
the rest.

A check is the same without pressing anything: the reading in a standard
solution against its value, a better reference than any test kit.

While it runs, the product of the probe is not dosed and the pump is kept
stopped: a safety stop with the reason ``probe_maintenance`` (SolarSplit is
told in a cooperative session; without it PoolWise keeps the pump off).
"""

from __future__ import annotations

import asyncio
from datetime import datetime, timedelta
import logging
from typing import TYPE_CHECKING, Any

from homeassistant.const import ATTR_ENTITY_ID
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import ServiceValidationError
from homeassistant.util import dt as dt_util

from .const import (
    CALIBRATION_BUTTON_KEYS,
    CONF_CALIBRATION_MAX_MINUTES,
    CONF_CALIBRATION_MIN_READINGS,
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
from .inputs import get_state, parse_float
from .messages import number, text
from .model.calibration import (
    HEALTH_UNKNOWN,
    HEALTH_WORN,
    POINT_FAILED,
    POINT_OK,
    HealthThresholds,
    PointReading,
    assess,
    near,
    settled,
)
from .model.probes import (
    CALIBRATION_CLEAR,
    CALIBRATION_HIGH,
    CALIBRATION_LOW,
    CALIBRATION_MID,
    CALIBRATION_SINGLE,
    CALIBRATION_THREE_POINT,
    CALIBRATION_TWO_POINT,
    WEAR_CALIBRATION,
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
AFTER_PRESS = 10.0  # s to read again when the reports of the sensor are not counted
AFTER_INTERVAL = 1.0  # s between looks at the sensor once a point is set
AFTER_REPORTS = 2  # new reports of the sensor waited for once a point is set
AFTER_TIMEOUT = 60.0  # s waited for them, each time
SLEEP_SCALE = 1.0  # real seconds slept for each second of the assistant (tests)
# A point set by hand this long after the assistant ended is still taken in.
FOLLOW_UP = timedelta(minutes=30)
PHASE_SETTLE = "settle"
PHASE_TAKE = "take"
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
        self._recheck: asyncio.Task[None] | None = None
        self._expected: set[str] = set()
        self._set_safety = False
        self._phase: str | None = None
        self.new_probe = False  # the first calibration of a probe just fitted
        self.cleared = False  # the calibration of the controller was cleared
        self._entry: dict[str, Any] | None = None  # the calibration as kept
        self.finished_at: datetime | None = None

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

    def _settings(self) -> tuple[float, float, float, float, int]:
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
            int(options[CONF_CALIBRATION_MIN_READINGS]),
        )

    def _sample(self) -> tuple[float | None, Any]:
        """What the probe reads now, and what tells this report of the
        sensor from the next one (when it last reported)."""
        assert self.probe is not None
        state = get_state(self._hass, self._options[PROBE_SENSOR_KEYS[self.probe]])
        if state is None:
            return None, None
        return parse_float(state), state.last_reported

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

    def clear_button(self, probe: str) -> str | None:
        """Button of the controller that clears the calibration, if any."""
        for entity_id in self._options.get(CALIBRATION_BUTTON_KEYS[probe]) or []:
            if calibration_kind(probe, entity_id) == CALIBRATION_CLEAR:
                return entity_id
        return None

    def _is_new(self, probe: str) -> bool:
        """Whether this is the first calibration of a probe just fitted."""
        probes = self._coordinator.probes
        return probes.lifecycle[probe].validating and not any(
            calibration["kind"] != CALIBRATION_CLEAR
            for calibration in probes.health[probe].calibrations
        )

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
        self.finished_at = None
        self._entry = None
        self._phase = None
        self.new_probe = mode == MODE_CALIBRATE and self._is_new(probe)
        self.cleared = False
        self.state = STATE_PREPARE
        link = self._coordinator.link
        self._set_safety = link.safety is None
        if self._set_safety:
            link.set_safety(SAFETY_PROBE_MAINTENANCE)
        if self.new_probe:
            await self._async_clear(probe)
        self._notify_step()
        self._changed()

    async def _async_clear(self, probe: str) -> None:
        """A new probe: the calibration of the old one goes first."""
        button = self.clear_button(probe)
        if button is None:
            return
        self._expected.add(button)
        try:
            await self._async_press(button)
        except Exception as err:  # the calibration goes on without it
            _LOGGER.warning("Could not clear the calibration with %s: %s", button, err)
            return
        self.cleared = True
        self._coordinator.probes.log_calibration(probe, CALIBRATION_CLEAR, "assistant")

    async def async_next(self) -> None:
        """The user says the probe is in the solution (or sets it anyway when slow)."""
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

    async def async_wait(self) -> None:
        """The reading still drifts and the user gives it more time."""
        if self.state != STATE_SLOW:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="calibration_not_slow"
            )
        self.state = STATE_SETTLING
        self._run(self._async_settle(resume=True))
        self._changed()

    async def async_cancel(self) -> None:
        """Stop the calibration or check; nothing is kept."""
        if not self.active():
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="calibration_not_running"
            )
        self._stop_task()
        self._stop_recheck()
        self._phase = None
        self.state = STATE_CANCELLED
        self._release()
        self._changed()

    @callback
    def async_shutdown(self) -> None:
        """Home Assistant stops or the entry unloads: drop what is under way."""
        self._stop_task()
        self._stop_recheck()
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

    def _stop_recheck(self) -> None:
        task, self._recheck = self._recheck, None
        if task is not None and not task.done() and task is not asyncio.current_task():
            task.cancel()

    async def _async_sleep(self, seconds: float) -> None:
        await asyncio.sleep(seconds * SLEEP_SCALE)

    async def _async_settle(self, resume: bool = False) -> None:
        """Wait for a settled reading in the solution.

        ``resume``: the user gave a slow reading more time; the time it has
        taken so far still counts.
        """
        assert self.probe is not None
        min_wait, window, tolerance, longest, reports = self._settings()
        samples: list[tuple[float, float, Any]] = []
        self._phase = PHASE_SETTLE
        if not resume:
            self.elapsed = 0.0
        deadline = self.elapsed + longest
        while True:
            await self._async_sleep(SAMPLE_INTERVAL)
            self.elapsed += SAMPLE_INTERVAL
            value, report = self._sample()
            if value is None:
                samples.clear()
            else:
                self.last_reading = value
                samples.append((self.elapsed, value, report))
                while self.elapsed - samples[0][0] > window:
                    samples.pop(0)
                if self.elapsed >= min_wait and settled(
                    samples, window, tolerance, reports
                ):
                    values = [sample[1] for sample in samples]
                    response = max(self.elapsed - window, 0.0)
                    await self._async_take(sum(values) / len(values), response)
                    return
            if self.elapsed >= deadline:
                # It still drifts: the user decides, never the assistant.
                self._phase = None
                self.state = STATE_SLOW
                self._notify_step()
                self._changed()
                return
            self._coordinator.async_update_listeners()

    async def _async_after(self, report: Any) -> tuple[float | None, Any]:
        """The reading once a point is set: the controller needs a moment to
        apply it and the sensor to report it, so it is the reading of the
        second report after ``report`` (the one seen when it was set).
        """
        if int(self._options[CONF_CALIBRATION_MIN_READINGS]) <= 0:
            # The reports of this sensor are not counted: a plain wait.
            await self._async_sleep(AFTER_PRESS)
            return self._sample()
        value: float | None = None
        seen, waited = 0, 0.0
        while waited < AFTER_TIMEOUT and seen < AFTER_REPORTS:
            await self._async_sleep(AFTER_INTERVAL)
            waited += AFTER_INTERVAL
            found, latest = self._sample()
            if found is None or latest == report:
                continue
            value, report = found, latest
            seen += 1
        if seen == 0:
            # Nothing new was reported: the reading stayed where it was.
            return self._sample()
        return value, report

    async def _async_verify(self, reading: PointReading, report: Any) -> None:
        """Read a point that was just set and judge it against its standard."""
        assert self.probe is not None
        tolerance = self._coordinator.probes.accept_tolerance(self.probe)
        after, report = await self._async_after(report)
        if not near(after, reading.standard, tolerance):
            # Once more: a controller may take a little longer to apply it.
            after, report = await self._async_after(report)
        reading.after = after
        reading.status = (
            POINT_OK if near(after, reading.standard, tolerance) else POINT_FAILED
        )

    async def _async_take(
        self,
        before: float,
        response: float,
        slow: bool = False,
        manual: bool = False,
    ) -> None:
        """Keep the reading of a point, set it and go on.

        ``manual``: the user set it with the button of the controller.
        """
        assert self.probe is not None and self.point is not None
        probe, point = self.probe, self.point
        self._phase = PHASE_TAKE
        reading = PointReading(point, before, response, slow=slow, manual=manual)
        if self.mode == MODE_CALIBRATE:
            _, report = self._sample()
            if not manual:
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
            await self._async_verify(reading, report)
            if reading.status == POINT_FAILED:
                _LOGGER.warning(
                    "Calibration of the %s probe: it reads %s in %s once set",
                    probe,
                    reading.after,
                    point,
                )
                self._notify(
                    "calibration_point_failed",
                    probe=text(self._hass, f"probe_{probe}"),
                    solution=self._point_text(point),
                    reading=self._figure(reading.after),
                )
        self._phase = None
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

    # --- points set by hand ------------------------------------------------
    def _standard_of(self, kind: str) -> float | None:
        """The point of this calibration a button of the controller sets."""
        if self.probe == PROBE_ORP:
            return self.points[0] if self.points else None
        for standard, known in POINT_KIND.items():
            if known == kind and standard in self.points:
                return standard
        return None

    @callback
    def manual_press(self, probe: str, kind: str) -> bool:
        """A calibration button was pressed by hand: whether the assistant
        takes it in (during the calibration, or shortly after it ended)."""
        if probe != self.probe or self.mode != MODE_CALIBRATE:
            return False
        if kind == CALIBRATION_CLEAR:
            return False
        standard = self._standard_of(kind)
        if standard is None:
            return False
        if self.state in (STATE_SETTLING, STATE_SLOW) and self.point == standard:
            if self._phase == PHASE_TAKE:
                return True  # being read already
            # The point in hand, set by the user: read it and go on.
            self.state = STATE_SETTLING
            self._run(
                self._async_take(
                    standard if self.last_reading is None else self.last_reading,
                    self.elapsed,
                    manual=True,
                )
            )
            self._changed()
            return True
        index = next(
            (i for i, r in enumerate(self.readings) if r.standard == standard), None
        )
        if index is None:
            return False
        recent = (
            self.state == STATE_DONE
            and self.finished_at is not None
            and dt_util.utcnow() - self.finished_at <= FOLLOW_UP
        )
        if self.state != STATE_RINSE and not recent:
            return False
        self._stop_recheck()
        self._recheck = self._coordinator.config_entry.async_create_background_task(
            self._hass, self._async_recheck(index), "poolwise calibration recheck"
        )
        return True

    async def _async_recheck(self, index: int) -> None:
        """A point already taken was set again by hand: read it again."""
        reading = self.readings[index]
        _, report = self._sample()
        reading.manual = True
        await self._async_verify(reading, report)
        if self.state == STATE_DONE:
            self._store(notify=True)
        self._changed()

    # --- result ------------------------------------------------------------
    def _kind(self, points: list[PointReading]) -> str:
        """Kind of the calibration, by the points that were set."""
        if self.probe == PROBE_ORP:
            return CALIBRATION_SINGLE
        if len(points) >= 3:
            return CALIBRATION_THREE_POINT
        if len(points) == 2:
            return CALIBRATION_TWO_POINT
        return POINT_KIND[points[0].standard]

    def _store(self, notify: bool) -> None:
        """Keep the calibration, or what a point set by hand changed in it."""
        assert self.probe is not None
        probe = self.probe
        probes = self._coordinator.probes
        done = [r for r in self.readings if r.status == POINT_OK]
        assessment = assess(
            probe,
            self.readings,
            self.thresholds(),
            new_probe=self.new_probe,
            raw=not self.new_probe or self.cleared,
        )
        details = {
            "points": [r.as_dict() for r in self.readings],
            "new_probe": self.new_probe,
            "cleared": self.cleared,
            **assessment.as_dict(),
        }
        kind = self._kind(done)
        standards = [r.standard for r in done]
        if self._entry is None:
            probes.log_calibration(probe, kind, "assistant", details, points=standards)
            self._entry = probes.lifecycle[probe].calibrations[-1]
        else:
            # The same calibration, with a point set again by hand.
            self._entry.update({"kind": kind, **details})
            probes.log_calibration(
                probe, kind, "assistant", history=False, points=standards
            )
            probes.set_wear(
                probe,
                None if assessment.health == HEALTH_UNKNOWN else assessment.health,
                WEAR_CALIBRATION,
            )
        self.result = {"mode": self.mode, "kind": kind, **details}
        if not notify:
            return
        failed = [r for r in self.readings if r.status == POINT_FAILED]
        message = "calibration_done"
        if failed:
            message = "calibration_done_failed"
        elif assessment.health == HEALTH_WORN:
            message = "calibration_done_worn"
        elif assessment.health == HEALTH_UNKNOWN:
            message = "calibration_done_unknown"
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
            points=", ".join(self._point_text(r.standard) for r in failed),
        )

    def _finish(self) -> None:
        assert self.probe is not None
        probe = self.probe
        coordinator = self._coordinator
        probes = coordinator.probes
        if self.mode == MODE_CALIBRATE:
            if not any(r.status == POINT_OK for r in self.readings):
                # No point took: nothing is kept as calibrated.
                self.result = {
                    "mode": self.mode,
                    "error": "calibration_points_failed",
                    "points": [r.as_dict() for r in self.readings],
                }
                self.state = STATE_FAILED
                self._release()
                self._notify(
                    "calibration_points_failed_notice",
                    probe=text(self._hass, f"probe_{probe}"),
                )
                self._changed()
                return
            self._store(notify=True)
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
        self.finished_at = dt_util.utcnow()
        self._release()
        self._changed()

    def _fail(self, reason: str) -> None:
        self._phase = None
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
            "new_probe": self.new_probe if self.probe else None,
            "calibration_cleared": self.cleared if self.probe else None,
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
