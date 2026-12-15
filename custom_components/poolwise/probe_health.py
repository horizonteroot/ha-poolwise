"""Probe health on Home Assistant: calibrations, references and warnings."""

from __future__ import annotations

import asyncio
from datetime import date, datetime, timedelta
from functools import partial
import logging
from typing import TYPE_CHECKING, Any

from homeassistant.core import Event, EventStateChangedData, HomeAssistant, callback
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.event import async_track_state_change_event
from homeassistant.util import dt as dt_util

from .const import (
    CALIBRATION_BUTTON_KEYS,
    CONF_FLAT_HOURS,
    CONF_PROBE_WARNING_DAYS,
    CONF_SECONDARY_CHLORINE_SENSOR,
    CONF_SECONDARY_HOURS,
    DOMAIN,
    PROBE_INSTALLED_KEYS,
    PROBE_LIFE_KEYS,
    PROBE_PRODUCT,
    PROBE_RECALIBRATION_KEYS,
    PROBE_SENSOR_KEYS,
    PROBE_TYPE_KEYS,
    PROBES,
    PRODUCT_ACID,
    PRODUCT_PROBE,
    REFERENCE_TOLERANCE_KEYS,
    SECONDARY_SENSOR_KEYS,
    SECONDARY_THRESHOLD_KEYS,
)
from .inputs import INVALID_STATES, read_float
from .messages import number, text
from .model.alerts import Alerts
from .model.probes import (
    CALIBRATION_CLEAR,
    CONFIDENCE_HIGH,
    CONFIDENCE_LOW,
    ORP_DEFAULTS,
    PH_DEFAULTS,
    PROBE_PH,
    RESULT_FAIL,
    RESULT_WARN,
    ProbeHealth,
    ProbeSettings,
    calibration_kind,
)

if TYPE_CHECKING:
    from .coordinator import PoolWiseCoordinator

_LOGGER = logging.getLogger(__name__)

REFERENCE_FREE_CHLORINE = "free_chlorine"
REFERENCE_MAX_AGE = timedelta(minutes=30)  # of the probe reading compared
BUTTON_PRESS_MAX_AGE = timedelta(minutes=5)
VERIFY_INTERVAL = 5.0  # s between readings of the guided check
VERIFY_STABLE_SAMPLES = 12  # readings that must agree (one minute)
VERIFY_TIMEOUT = 300.0  # s
VERIFY_HOLD = timedelta(minutes=10)  # dosing stays paused after the check
VERIFY_TOLERANCE = {PROBE_PH: 0.02, "orp": 3.0}
NO_DELAY = timedelta(0)


def probe_settings(options: dict[str, Any], probe: str) -> ProbeSettings:
    """Health parameters of a probe from the options."""
    base = PH_DEFAULTS if probe == PROBE_PH else ORP_DEFAULTS
    life = options.get(PROBE_LIFE_KEYS[probe])
    recalibration = options.get(PROBE_RECALIBRATION_KEYS[probe])
    return ProbeSettings(
        probe=probe,
        probe_type=options[PROBE_TYPE_KEYS[probe]],
        life_months=float(life) if life else None,
        recalibration_months=float(recalibration) if recalibration else None,
        reference_tolerance=float(options[REFERENCE_TOLERANCE_KEYS[probe]]),
        secondary_threshold=float(options[SECONDARY_THRESHOLD_KEYS[probe]]),
        secondary_hours=float(options[CONF_SECONDARY_HOURS]),
        flat_hours=float(options[CONF_FLAT_HOURS]),
        resolution=base.resolution,
        noise=base.noise,
        trend_threshold=base.trend_threshold,
        trend_hours=base.trend_hours,
        trend_direction=base.trend_direction,
        settle_tolerance=base.settle_tolerance,
        warning_days=float(options[CONF_PROBE_WARNING_DAYS]),
    )


class ProbeManager:
    """Health of the probes of one config entry."""

    def __init__(self, hass: HomeAssistant, coordinator: PoolWiseCoordinator) -> None:
        """Initialise."""
        self._hass = hass
        self._coordinator = coordinator
        self._options = coordinator.options
        self.health: dict[str, ProbeHealth] = {
            probe: ProbeHealth(probe_settings(self._options, probe)) for probe in PROBES
        }
        self.alerts = Alerts()
        self.references: dict[str, dict[str, Any]] = {}
        self._installed_seen: dict[str, str | None] = {}
        self._button_seen: dict[str, str] = {}
        self._verifying_until: dict[str, datetime] = {}
        self._assessed_at: dict[str, str | None] = {}

    # --- persistence -------------------------------------------------------
    def as_dict(self) -> dict[str, Any]:
        """Serialise."""
        return {
            "probes": {probe: self.health[probe].as_dict() for probe in PROBES},
            "alerts": self.alerts.as_dict(),
            "references": dict(self.references),
            "installed_seen": dict(self._installed_seen),
            "button_seen": dict(self._button_seen),
        }

    def load(self, data: dict[str, Any] | None) -> None:
        """Restore; a new installation date in the options replaces the saved one."""
        data = data or {}
        self.alerts.load(data.get("alerts"))
        self.references = dict(data.get("references", {}))
        self._installed_seen = dict(data.get("installed_seen", {}))
        self._button_seen = dict(data.get("button_seen", {}))
        for probe in PROBES:
            health = self.health[probe]
            health.load(data.get("probes", {}).get(probe))
            configured = self._options.get(PROBE_INSTALLED_KEYS[probe])
            if configured and configured != self._installed_seen.get(probe):
                try:
                    health.installed_on = date.fromisoformat(str(configured))
                except ValueError:
                    _LOGGER.warning("Invalid installation date: %s", configured)
            self._installed_seen[probe] = configured

    # --- calibration buttons -----------------------------------------------
    @callback
    def async_start(self) -> None:
        """Watch the calibration buttons of the controller."""
        entry = self._coordinator.config_entry
        for probe in PROBES:
            buttons = self._options.get(CALIBRATION_BUTTON_KEYS[probe]) or []
            if not buttons:
                continue
            for entity_id in buttons:
                state = self._hass.states.get(entity_id)
                if state is not None and state.state not in INVALID_STATES:
                    self._button_seen.setdefault(entity_id, state.state)
            entry.async_on_unload(
                async_track_state_change_event(
                    self._hass, list(buttons), partial(self._button_event, probe)
                )
            )

    @callback
    def _button_event(self, probe: str, event: Event[EventStateChangedData]) -> None:
        """A calibration button changed: its state is the time it was pressed."""
        new = event.data["new_state"]
        entity_id = event.data["entity_id"]
        if new is None or new.state in INVALID_STATES:
            return
        seen = self._button_seen.get(entity_id)
        self._button_seen[entity_id] = new.state
        if new.state == seen:
            return  # back from unavailable with the same press
        pressed = dt_util.parse_datetime(new.state)
        now = dt_util.utcnow()
        if pressed is not None and now - pressed > BUTTON_PRESS_MAX_AGE:
            return  # an old press, learned late
        kind = calibration_kind(probe, entity_id)
        if kind is None:
            return
        self.log_calibration(probe, kind, "button")
        self._coordinator.async_evaluate()

    # --- actions -----------------------------------------------------------
    @callback
    def log_calibration(self, probe: str, kind: str, source: str) -> None:
        """A calibration was done."""
        now = dt_util.utcnow()
        self.health[probe].log_calibration(now, kind, source)
        for key in ("calibration_due", "confidence_low"):
            self.alerts.update(f"{probe}_{key}", False, now, NO_DELAY)
        if kind != CALIBRATION_CLEAR:
            self._coordinator.dosing.resume(PROBE_PRODUCT[probe])

    @callback
    def new_probe(self, probe: str) -> None:
        """A new probe was fitted."""
        now = dt_util.utcnow()
        self.health[probe].new_probe(dt_util.now().date())
        for key in ("calibration_due", "life_end", "confidence_low"):
            self.alerts.update(f"{probe}_{key}", False, now, NO_DELAY)
        self._coordinator.dosing.resume(PROBE_PRODUCT[probe])

    @callback
    def reference(self, kind: str, value: float) -> str | None:
        """A manual reading from a kit or photometer; returns the test result."""
        now = dt_util.utcnow()
        self.references[kind] = {"value": value, "at": now.isoformat()}
        if kind not in PROBE_PRODUCT:
            # Free chlorine, total alkalinity, cyanuric acid: kept, not a
            # check of a probe.
            return None
        product = PROBE_PRODUCT[kind]
        last = self._coordinator.dosing.last_valid.get(product)
        if last is None or now - last[1] > REFERENCE_MAX_AGE:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="reference_no_reading"
            )
        return self.health[kind].add_reference(now, value, last[0])

    # --- guided check ------------------------------------------------------
    def verifying(self, probe: str) -> bool:
        """Whether the probe is out of the water for a guided check."""
        until = self._verifying_until.get(probe)
        return until is not None and dt_util.utcnow() < until

    async def async_verify(self, probe: str, standard: float) -> dict[str, Any]:
        """Wait for a stable reading in a standard solution and judge it."""
        entity_id = self._options.get(PROBE_SENSOR_KEYS[probe])
        tolerance = VERIFY_TOLERANCE[probe]
        self._verifying_until[probe] = (
            dt_util.utcnow() + timedelta(seconds=VERIFY_TIMEOUT) + VERIFY_HOLD
        )
        self._coordinator.async_evaluate()
        samples: list[float] = []
        waited = 0.0
        reading: float | None = None
        while waited < VERIFY_TIMEOUT:
            await asyncio.sleep(VERIFY_INTERVAL)
            waited += VERIFY_INTERVAL
            value = read_float(self._hass, entity_id)
            if value is None:
                samples.clear()
                continue
            samples.append(value)
            del samples[:-VERIFY_STABLE_SAMPLES]
            if (
                len(samples) == VERIFY_STABLE_SAMPLES
                and max(samples) - min(samples) <= tolerance
            ):
                reading = sum(samples) / len(samples)
                break
        now = dt_util.utcnow()
        # Give the probe time to go back into the pipe and settle.
        self._verifying_until[probe] = now + VERIFY_HOLD
        if reading is None:
            return {"stable": False, "standard": standard}
        status = self.health[probe].add_verification(now, standard, reading)
        self._coordinator.async_evaluate()
        return {
            "stable": True,
            "standard": standard,
            "reading": reading,
            "error": reading - standard,
            "status": status,
        }

    # --- evaluation --------------------------------------------------------
    @callback
    def on_dose_ended(self, product: str, now: datetime) -> None:
        """A dose ended: time how long the reading takes to settle."""
        probe = PRODUCT_PROBE[product]
        self.health[probe].settle.start(now)
        self.health[probe].product_dosed()
        if product == PRODUCT_ACID:
            # Acid raises the ORP: its trend starts again too.
            self.health["orp"].product_dosed()

    @callback
    def evaluate(self, now: datetime, today: date) -> None:
        """Feed the tests with the valid readings and send the warnings."""
        dosing = self._coordinator.dosing
        for probe in PROBES:
            product = PROBE_PRODUCT[probe]
            health = self.health[probe]
            value = dosing.values.get(product)
            state = dosing.controller.states[product]
            if value is None:
                health.settle.cancel()
            else:
                health.feed(now, value)
                secondary = read_float(
                    self._hass, self._options.get(SECONDARY_SENSOR_KEYS[probe])
                )
                health.feed_secondary(now, value, secondary)
            assessment = state.last_assessment
            if assessment and assessment["at"] != self._assessed_at.get(probe):
                self._assessed_at[probe] = assessment["at"]
                if assessment.get("own"):
                    health.dose_assessed(now, assessment["result"])
            self._warn(probe, health, now, today)

    def _warn(
        self, probe: str, health: ProbeHealth, now: datetime, today: date
    ) -> None:
        hass = self._hass
        name = text(hass, f"probe_{probe}")
        warning_days = health.settings.warning_days
        due = health.calibration_due_days(today)
        if self.alerts.update(
            f"{probe}_calibration_due",
            None if due is None else due <= warning_days,
            now,
            NO_DELAY,
        ):
            key = "calibration_overdue" if (due or 0) < 0 else "calibration_due"
            self._notify(probe, key, probe=name, days=round(abs(due or 0)))
        left = health.life_days_left(today)
        if self.alerts.update(
            f"{probe}_life_end",
            None if left is None else left <= warning_days,
            now,
            NO_DELAY,
        ):
            key = "life_ended" if (left or 0) < 0 else "life_ending"
            self._notify(probe, key, probe=name, days=round(abs(left or 0)))
        low = health.confidence(now, today) == CONFIDENCE_LOW
        if self.alerts.update(f"{probe}_confidence_low", low, now, NO_DELAY):
            reasons = [
                text(hass, f"probe_test_{test}")
                for test, result in health.results(now, today).items()
                if result.status in (RESULT_WARN, RESULT_FAIL)
            ]
            self._notify(
                probe,
                "confidence_low",
                probe=name,
                reasons=", ".join(reasons),
                product=text(hass, f"product_{PROBE_PRODUCT[probe]}"),
            )

    def _notify(self, key: str, message: str, /, **placeholders: Any) -> None:
        self._hass.async_create_task(
            self._coordinator.notifier.async_send(
                f"{key}_{message}",
                text(self._hass, f"{message}_title", **placeholders),
                text(self._hass, message, **placeholders),
            )
        )

    # --- derived state -----------------------------------------------------
    def confidence(self, probe: str) -> str:
        """Confidence in a probe now."""
        return self.health[probe].confidence(dt_util.utcnow(), dt_util.now().date())

    def confidences(self) -> dict[str, str]:
        """Confidence in the probe of each product."""
        return {PROBE_PRODUCT[probe]: self.confidence(probe) for probe in PROBES}

    def trusted(self, probe: str) -> bool:
        """Whether the readings of a probe can be learned from."""
        return self.confidence(probe) != CONFIDENCE_LOW

    def secondary_chlorine(self) -> float | None:
        """Free chlorine of the secondary probe, in ppm."""
        return read_float(self._hass, self._options.get(CONF_SECONDARY_CHLORINE_SENSOR))

    def test_attributes(self, probe: str) -> dict[str, Any]:
        """Result of every test, for the attributes of the confidence sensor."""
        now = dt_util.utcnow()
        results = self.health[probe].results(now, dt_util.now().date())
        attributes: dict[str, Any] = {}
        for test, result in results.items():
            attributes[test] = result.status
            if result.detail:
                attributes[f"{test}_detail"] = result.detail
            if result.value is not None:
                attributes[f"{test}_value"] = round(result.value, 3)
        last = self.health[probe].last_calibration
        attributes["last_calibration"] = last["at"] if last else None
        attributes["last_calibration_kind"] = last["kind"] if last else None
        return attributes

    def describe(self, probe: str) -> str | None:
        """Sentence for the explanation when a probe is not fully trusted."""
        confidence = self.confidence(probe)
        if confidence == CONFIDENCE_HIGH:
            return None
        deviation = self.health[probe].deviation(dt_util.utcnow())
        return text(
            self._hass,
            f"probe_confidence_{confidence}",
            probe=text(self._hass, f"probe_{probe}"),
            deviation=(
                "?"
                if deviation is None
                else number(self._hass, deviation, 2 if probe == PROBE_PH else 0)
            ),
        )
