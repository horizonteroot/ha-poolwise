"""Care of the pool beyond the dosing loop.

Frost protection, heavy rain, the water balance (Langelier index, the
stabiliser), shock chlorination, whether the pool can be used, the filter
(hours since it was cleaned, its pressure, the power of the pump), the
probes that have lost their calibration, and the chlorine added by hand
(tablets in a floater and granules).

Most of it only watches and tells. What acts is said where it does: the
frost protection and a shock run the pump (through SolarSplit in a
cooperative session, through the boost otherwise), and a pump that runs with
no flow is stopped.
"""

from __future__ import annotations

import asyncio
from datetime import date, datetime, timedelta
import logging
from typing import TYPE_CHECKING, Any

from homeassistant.const import STATE_ON
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.util import dt as dt_util

from .boost import START_FROST, START_SHOCK
from .const import (
    CONF_BATHERS_ENTITY,
    CONF_CYA_LIMIT,
    CONF_FILTER_CLOG_DROP,
    CONF_FILTER_HOURS,
    CONF_FILTER_NO_FLOW_SHARE,
    CONF_FILTER_NO_FLOW_WATTS,
    CONF_FILTER_PRESSURE_MAX,
    CONF_FILTER_PRESSURE_SENSOR,
    CONF_FILTER_RISE,
    CONF_FREE_CHLORINE_TARGET,
    CONF_FROST_HYSTERESIS,
    CONF_FROST_PROTECTION,
    CONF_FROST_TEMPERATURE,
    CONF_GRANULAR_CONCENTRATION,
    CONF_GRANULAR_ORP,
    CONF_GRANULAR_TYPE,
    CONF_KIT_REMINDER_DAYS,
    CONF_ORP_ALARM_HIGH,
    CONF_ORP_ALARM_LOW,
    CONF_ORP_BAND_HIGH,
    CONF_ORP_BAND_LOW,
    CONF_ORP_SENSOR,
    CONF_PH_BAND_HIGH,
    CONF_PH_BAND_LOW,
    CONF_PH_SENSOR,
    CONF_PROBE_REMINDER_HOURS,
    CONF_PUMP_POWER_SENSOR,
    CONF_PUMP_SWITCH,
    CONF_PUMP_VOLTAGE_SENSOR,
    CONF_RAIN_EXTRA_HOURS,
    CONF_RAIN_SENSOR,
    CONF_RAIN_THRESHOLD,
    CONF_SWIM_WAIT_MINUTES,
    CONF_TABLET_CONCENTRATION,
    CONF_TABLET_DAYS,
    CONF_TABLET_TYPE,
    CONF_TABLET_WEIGHT,
    CONF_WATER_TEST_DAYS,
    DOMAIN,
    PROBE_PRODUCT,
    PROBES,
    PRODUCT_ACID,
    PRODUCT_CHLORINE,
    PRODUCTS,
    SETTING_SHOCK_AUTO,
)
from .inputs import get_state, parse_float, read_bool
from .messages import number, text
from .model.acid import DEFAULT_CYANURIC_ACID, DEFAULT_TOTAL_ALKALINITY
from .model.chemistry import CONFIDENCE_LOW, MODE_AUTO, STATUS_DAILY_LIMIT
from .model.filter_power import (
    EVENT_CLOGGED,
    EVENT_HIGH_POWER,
    EVENT_NO_FLOW,
    FILTER_CLOGGED,
    FILTER_LEARNING,
    FILTER_OK,
    FilterMonitor,
    FilterSettings,
)
from .model.manual_products import (
    ADVICE_GRANULAR,
    ADVICE_LIQUID,
    ADVICE_TABLETS,
    MANUAL_GRANULAR,
    MANUAL_TABLETS,
    Floater,
    TabletSettings,
    grams_for,
    granular_choice,
    ppm_from,
    side_effects,
    swim_wait_hours,
    tablets_choice,
)
from .model.products import chlorine_dose
from .model.water_balance import (
    BALANCE_CORROSIVE,
    BALANCE_SCALING,
    DEFAULT_TDS,
    Hysteresis,
    SwimInputs,
    balance_state,
    langelier,
    min_free_chlorine,
    shock_target,
    swim_reasons,
    turnover_hours,
)
from .pump_link import RUN_FROST

if TYPE_CHECKING:
    from .coordinator import PoolWiseCoordinator

_LOGGER = logging.getLogger(__name__)

REFERENCE_TOTAL_ALKALINITY = "total_alkalinity"
REFERENCE_CYANURIC_ACID = "cyanuric_acid"
REFERENCE_CALCIUM_HARDNESS = "calcium_hardness"
REFERENCE_FREE_CHLORINE = "free_chlorine"
REFERENCE_TDS = "tds"
WATER_TEST_KINDS = (
    "ph",
    REFERENCE_FREE_CHLORINE,
    REFERENCE_TOTAL_ALKALINITY,
    REFERENCE_CALCIUM_HARDNESS,
    REFERENCE_CYANURIC_ACID,
    REFERENCE_TDS,
)

FROST_RUN = timedelta(minutes=30)  # each frost run, renewed while it freezes
FROST_RENEW = timedelta(minutes=10)
RAIN_RATE_MM_PER_HOUR = 2.0  # counted for a source that only says "it rains"
MAX_GAP = 600.0  # s; a longer gap is Home Assistant stopped
READING_MAX_AGE = timedelta(hours=24)
SHOCK_INTERVAL = timedelta(days=7)  # between two shocks started on their own
SHOCK_LOW_ORP = timedelta(hours=6)
SHOCK_HEAT = 30.0  # °C of water
SHOCK_BATHER_HOURS = 6.0
SHOCK_SETTLE = timedelta(hours=2)  # the ORP has not risen yet before this
SHOCK_TIMEOUT = timedelta(hours=48)  # a shock is over by then whatever the ORP
HEAT_WAVE = 30.0  # °C of water
AWAY_DAYS = 3.0
TABLETS_REPLENISH_DAYS = 1.0
DEFAULT_DAILY_DEMAND = 1.5  # ppm of chlorine a day, when nothing better is known
SUN_ENTITY = "sun.sun"

SHOCK_IDLE = "idle"
SHOCK_PENDING = "pending"
SHOCK_DOSING = "dosing"
SHOCK_ACTIVE = "active"
SHOCK_STATES = [SHOCK_IDLE, SHOCK_PENDING, SHOCK_DOSING, SHOCK_ACTIVE]

SAFETY_NO_FLOW = "no_flow"

# Hours of the day, in the buckets the response of the chlorine is kept by.
BUCKETS = {
    "night": (22, 6),
    "morning": (6, 12),
    "afternoon": (12, 18),
    "evening": (18, 22),
}
BUCKET_MIN_SAMPLES = 3


def bucket_of(hour: int) -> str:
    """The part of the day an hour falls in."""
    for name, (start, end) in BUCKETS.items():
        if start <= hour < end or (start > end and (hour >= start or hour < end)):
            return name
    return "night"


def _iso(value: datetime | None) -> str | None:
    return None if value is None else value.isoformat()


def _when(value: Any) -> datetime | None:
    return datetime.fromisoformat(value) if isinstance(value, str) and value else None


class CareManager:
    """Everything that looks after the pool around the dosing loop."""

    def __init__(self, hass: HomeAssistant, coordinator: PoolWiseCoordinator) -> None:
        """Initialise."""
        self._hass = hass
        self._coordinator = coordinator
        options = coordinator.options
        self._options = options
        self.frost = Hysteresis()
        self._frost_until: datetime | None = None
        # Rain of the day.
        self.rain_day: str | None = None
        self.rain_mm = 0.0
        self.rain_heavy = False
        # Filter.
        self.filter_hours = 0.0  # of pump since the filter was cleaned
        self.filter_cleaned_at: datetime | None = None
        self.monitor = FilterMonitor(
            FilterSettings(
                clog_drop=float(options[CONF_FILTER_CLOG_DROP]),
                no_flow_share=float(options[CONF_FILTER_NO_FLOW_SHARE]),
                no_flow_watts=float(options[CONF_FILTER_NO_FLOW_WATTS]),
                rise=float(options[CONF_FILTER_RISE]),
            )
        )
        # Chlorine by hand.
        self.floater = Floater()
        self.tablets = TabletSettings(
            product_type=str(options[CONF_TABLET_TYPE]),
            concentration=options.get(CONF_TABLET_CONCENTRATION),
            weight=float(options[CONF_TABLET_WEIGHT]),
            days=float(options[CONF_TABLET_DAYS]),
        )
        self.cya_added = 0.0  # ppm estimated since the last test
        self.hardness_added = 0.0
        self.last_manual: dict[str, Any] | None = None
        # Shock.
        self.shock: dict[str, Any] = {"state": SHOCK_IDLE}
        self.last_shock_at: datetime | None = None
        self._shock_task: asyncio.Task[None] | None = None
        # Probes that lost their calibration: one incident each.
        self.incidents: dict[str, dict[str, Any]] = {}
        # Bookkeeping.
        self._notified: dict[str, str] = {}  # key -> what it was notified for
        self._tick_at: datetime | None = None
        self._flow_since_dose = 0.0  # s of flow since the last dose
        self._dose_seen: datetime | None = None
        self._away_since: datetime | None = None
        self._low_orp_since: datetime | None = None
        self._bather_seconds = 0.0
        self._bather_day: str | None = None
        self._scale_warned: set[str] = set()
        self.unconfirmed_scale: dict[str, dict[str, Any]] = {}
        self.dose_hours: dict[str, dict[str, float]] = {}
        self.suggestions: list[dict[str, Any]] = []
        self.swim: list[str] = []

    # --- persistence -------------------------------------------------------
    def as_dict(self) -> dict[str, Any]:
        """Serialise."""
        return {
            "frost": self.frost.active,
            "rain": {
                "day": self.rain_day,
                "mm": round(self.rain_mm, 2),
                "heavy": self.rain_heavy,
            },
            "filter": {
                "hours": round(self.filter_hours, 3),
                "cleaned_at": _iso(self.filter_cleaned_at),
                "monitor": self.monitor.as_dict(),
            },
            "floater": self.floater.as_dict(),
            "cya_added": round(self.cya_added, 2),
            "hardness_added": round(self.hardness_added, 2),
            "last_manual": self.last_manual,
            "shock": dict(self.shock),
            "last_shock_at": _iso(self.last_shock_at),
            "incidents": {k: dict(v) for k, v in self.incidents.items()},
            "notified": dict(self._notified),
            "away_since": _iso(self._away_since),
            "unconfirmed_scale": dict(self.unconfirmed_scale),
            "dose_hours": {k: dict(v) for k, v in self.dose_hours.items()},
            "safety": self._coordinator.link.safety,
        }

    def load(self, data: dict[str, Any] | None) -> None:
        """Restore."""
        if not data:
            return
        self.frost.active = bool(data.get("frost", False))
        rain = data.get("rain") or {}
        self.rain_day = rain.get("day")
        self.rain_mm = float(rain.get("mm") or 0.0)
        self.rain_heavy = bool(rain.get("heavy", False))
        filt = data.get("filter") or {}
        self.filter_hours = float(filt.get("hours") or 0.0)
        self.filter_cleaned_at = _when(filt.get("cleaned_at"))
        self.monitor.load(filt.get("monitor"))
        self.floater.load(data.get("floater"))
        self.cya_added = float(data.get("cya_added") or 0.0)
        self.hardness_added = float(data.get("hardness_added") or 0.0)
        self.last_manual = data.get("last_manual")
        shock = dict(data.get("shock") or {"state": SHOCK_IDLE})
        if shock.get("state") == SHOCK_DOSING:
            # The doses were cut by a restart: what was given still counts.
            shock["state"] = SHOCK_ACTIVE
        self.shock = shock
        self.last_shock_at = _when(data.get("last_shock_at"))
        self.incidents = {k: dict(v) for k, v in (data.get("incidents") or {}).items()}
        self._notified = dict(data.get("notified") or {})
        self._away_since = _when(data.get("away_since"))
        self.unconfirmed_scale = dict(data.get("unconfirmed_scale") or {})
        self.dose_hours = {
            k: dict(v) for k, v in (data.get("dose_hours") or {}).items()
        }
        if data.get("safety"):
            # A pump stopped for safety stays stopped across a restart.
            self._coordinator.link.safety = str(data["safety"])

    # --- helpers -----------------------------------------------------------
    def _notify(self, key: str, message: str, **placeholders: Any) -> None:
        hass = self._hass
        hass.async_create_task(
            self._coordinator.notifier.async_send(
                key,
                text(hass, f"{message}_title", **placeholders),
                text(hass, message, **placeholders),
            )
        )

    def _once(self, key: str, token: str | None) -> bool:
        """True the first time a key is seen with a token; None clears it."""
        if token is None:
            self._notified.pop(key, None)
            return False
        if self._notified.get(key) == token:
            return False
        self._notified[key] = token
        return True

    def reading(self, product: str, now: datetime | None = None) -> float | None:
        """Reading of a probe: the one of now, else the last valid one."""
        dosing = self._coordinator.dosing
        value = dosing.values.get(product)
        if value is not None:
            return value
        last = dosing.last_valid.get(product)
        now = now or dt_util.utcnow()
        if last is not None and now - last[1] <= READING_MAX_AGE:
            return last[0]
        return None

    def reference(self, kind: str) -> tuple[float | None, str | None]:
        """A value of the last water test and when it was measured."""
        found = self._coordinator.probes.references.get(kind)
        if found is None:
            return None, None
        return float(found["value"]), found.get("at")

    def _sun_up(self) -> bool:
        sun = self._hass.states.get(SUN_ENTITY)
        return sun is not None and sun.state == "above_horizon"

    # --- water balance -----------------------------------------------------
    @property
    def cyanuric_acid(self) -> float | None:
        """Stabiliser: the last test plus what the stabilised chlorine added."""
        measured, _ = self.reference(REFERENCE_CYANURIC_ACID)
        if measured is None:
            return self.cya_added if self.cya_added > 0 else None
        return measured + self.cya_added

    @property
    def calcium_hardness(self) -> float | None:
        """Calcium hardness: the last test plus what cal-hypo added."""
        measured, _ = self.reference(REFERENCE_CALCIUM_HARDNESS)
        return None if measured is None else measured + self.hardness_added

    def langelier_index(self) -> float | None:
        """Langelier index with the pH and the temperature of now."""
        ph = self.reading(PRODUCT_ACID)
        if ph is None:
            ph, _ = self.reference("ph")
        hardness = self.calcium_hardness
        alkalinity, _ = self.reference(REFERENCE_TOTAL_ALKALINITY)
        temperature = self._coordinator.water.value
        if ph is None or hardness is None or alkalinity is None or temperature is None:
            return None
        tds, _ = self.reference(REFERENCE_TDS)
        return langelier(
            ph,
            temperature,
            hardness,
            alkalinity,
            self.cyanuric_acid or 0.0,
            tds or DEFAULT_TDS,
        )

    def balance_attributes(self) -> dict[str, Any]:
        """What the Langelier index was worked out from, and what to do."""
        index = self.langelier_index()
        state = balance_state(index)
        alkalinity, alkalinity_at = self.reference(REFERENCE_TOTAL_ALKALINITY)
        _, hardness_at = self.reference(REFERENCE_CALCIUM_HARDNESS)
        advice = None
        if state in (BALANCE_CORROSIVE, BALANCE_SCALING):
            advice = text(self._hass, f"balance_advice_{state}")
        return {
            "state": state,
            "ph": self.reading(PRODUCT_ACID),
            "water_temperature": self._coordinator.water.value,
            "total_alkalinity": alkalinity,
            "total_alkalinity_measured_at": alkalinity_at,
            "calcium_hardness": self.calcium_hardness,
            "calcium_hardness_measured_at": hardness_at,
            "cyanuric_acid": self.cyanuric_acid,
            "target_low": -0.3,
            "target_high": 0.3,
            "advice": advice,
        }

    def cya_attributes(self) -> dict[str, Any]:
        """The stabiliser and the chlorine it asks for."""
        measured, at = self.reference(REFERENCE_CYANURIC_ACID)
        limit = float(self._options[CONF_CYA_LIMIT])
        cya = self.cyanuric_acid
        return {
            "cyanuric_acid": None if cya is None else round(cya, 1),
            "measured": measured,
            "measured_at": at,
            "estimated_added": round(self.cya_added, 1),
            "limit": limit,
            "high": cya is not None and cya > limit,
        }

    def log_water_test(self, readings: dict[str, float]) -> None:
        """A test of the water: the estimates start again from what it says."""
        if REFERENCE_CYANURIC_ACID in readings:
            self.cya_added = 0.0
        if REFERENCE_CALCIUM_HARDNESS in readings:
            self.hardness_added = 0.0
        self._notified.pop("water_test", None)
        self._notified.pop("balance", None)
        self._notified.pop("cya", None)

    def last_water_test(self) -> datetime | None:
        """When a value of the water test was last entered."""
        times = [
            _when(self.reference(kind)[1])
            for kind in (
                REFERENCE_TOTAL_ALKALINITY,
                REFERENCE_CALCIUM_HARDNESS,
                REFERENCE_CYANURIC_ACID,
                REFERENCE_FREE_CHLORINE,
            )
        ]
        return max((t for t in times if t is not None), default=None)

    def _update_balance(self, now: datetime) -> None:
        hass = self._hass
        index = self.langelier_index()
        state = balance_state(index)
        if state in (BALANCE_CORROSIVE, BALANCE_SCALING) and index is not None:
            if self._once("balance", state):
                self._notify(
                    "water_balance",
                    f"balance_{state}",
                    index=number(hass, index, 2),
                    advice=text(hass, f"balance_advice_{state}"),
                )
        else:
            self._once("balance", None)
        cya = self.cyanuric_acid
        limit = float(self._options[CONF_CYA_LIMIT])
        if cya is not None and cya > limit:
            if self._once("cya", "high"):
                self._notify(
                    "cyanuric_acid",
                    "cya_high",
                    value=number(hass, cya, 0),
                    limit=number(hass, limit, 0),
                    minimum=number(hass, min_free_chlorine(cya), 1),
                )
        else:
            self._once("cya", None)
        days = float(self._options[CONF_WATER_TEST_DAYS])
        last = self.last_water_test()
        due = days > 0 and last is not None and now - last > timedelta(days=days)
        if due and last is not None and self._once("water_test", last.isoformat()):
            self._notify("water_test", "water_test_due", days=number(hass, days, 0))
        kit = float(self._options[CONF_KIT_REMINDER_DAYS])
        if kit > 0:
            for probe in PROBES:
                if not self._options.get(
                    CONF_PH_SENSOR if probe == "ph" else CONF_ORP_SENSOR
                ):
                    continue
                kind = probe if probe == "ph" else REFERENCE_FREE_CHLORINE
                checked = _when(self.reference(kind)[1])
                if checked is None or now - checked <= timedelta(days=kit):
                    continue
                if self._once(f"kit_{probe}", checked.isoformat()):
                    self._notify(
                        f"kit_{probe}",
                        "kit_check_due",
                        probe=text(hass, f"probe_{probe}"),
                        days=number(hass, kit, 0),
                    )

    # --- probes ------------------------------------------------------------
    def decalibrated(self, probe: str) -> bool:
        """A probe is not trusted and the user has not acknowledged it."""
        incident = self.incidents.get(probe)
        return incident is not None and not incident.get("acknowledged")

    def acknowledged(self, probe: str) -> bool:
        """The user has taken note: the product is dosed again."""
        incident = self.incidents.get(probe)
        return incident is not None and bool(incident.get("acknowledged"))

    def probe_attributes(self, probe: str) -> dict[str, Any]:
        """Why a probe is not trusted."""
        incident = self.incidents.get(probe) or {}
        return {
            "since": incident.get("since"),
            "reasons": incident.get("reasons", []),
            "acknowledged": bool(incident.get("acknowledged", False)),
            "reminded_at": incident.get("notified_at"),
        }

    async def async_acknowledge_probe(self, probe: str) -> None:
        """The user knows about the probe and wants its product dosed again."""
        if probe in self.incidents:
            self.incidents[probe]["acknowledged"] = True
        await self._coordinator.async_save_now()
        self._coordinator.async_evaluate()

    def _update_probes(self, now: datetime, today: date) -> None:
        hass = self._hass
        probes = self._coordinator.probes
        reminder = timedelta(hours=float(self._options[CONF_PROBE_REMINDER_HOURS]))
        for probe in PROBES:
            health = probes.health[probe]
            low = health.confidence(now, today) == CONFIDENCE_LOW
            incident = self.incidents.get(probe)
            if not low:
                self.incidents.pop(probe, None)
                continue
            reasons = [
                test
                for test, result in health.results(now, today).items()
                if result.status in ("warn", "fail")
            ]
            if incident is None:
                # The first notice of the incident is sent by the probe
                # manager; the reminders are sent from here.
                self.incidents[probe] = {
                    "since": now.isoformat(),
                    "notified_at": now.isoformat(),
                    "reasons": reasons,
                    "acknowledged": False,
                }
                continue
            incident["reasons"] = reasons
            if incident.get("acknowledged") or reminder <= timedelta(0):
                continue
            notified = _when(incident.get("notified_at")) or now
            if now - notified >= reminder:
                incident["notified_at"] = now.isoformat()
                self._notify(
                    f"{probe}_decalibrated",
                    "probe_decalibrated",
                    probe=text(hass, f"probe_{probe}"),
                    product=text(hass, f"product_{PROBE_PRODUCT[probe]}"),
                    reasons=", ".join(
                        text(hass, f"probe_test_{test}") for test in reasons
                    ),
                    advice=text(hass, f"probe_advice_{probe}"),
                )

    # --- frost -------------------------------------------------------------
    @property
    def frost_active(self) -> bool:
        """Whether the frost protection wants the pump running."""
        return bool(self._options.get(CONF_FROST_PROTECTION)) and self.frost.active

    def air_temperature(self) -> float | None:
        """Air temperature, from the environment sources."""
        return self._coordinator.environment.value("air_temperature")

    def _update_frost(self, now: datetime) -> None:
        coordinator = self._coordinator
        link, boost = coordinator.link, coordinator.boost
        if not self._options.get(CONF_FROST_PROTECTION):
            self.frost.active = False
        else:
            self.frost.update(
                self.air_temperature(),
                float(self._options[CONF_FROST_TEMPERATURE]),
                float(self._options[CONF_FROST_HYSTERESIS]),
            )
        if not self.frost.active:
            if self._frost_until is not None:
                self._frost_until = None
                link.cancel_run(RUN_FROST)
                if boost.active and boost.start_cause == START_FROST:
                    self._hass.async_create_task(boost.async_finish("frost_over"))
            self._once("frost", None)
            return
        if self._once("frost", "on"):
            self._notify(
                "frost",
                "frost_on",
                temperature=number(self._hass, self.air_temperature() or 0.0, 1),
            )
        if link.safety is not None:
            return  # a pump stopped for safety is not started, even for frost
        if self._frost_until is not None and self._frost_until - now > FROST_RENEW:
            return
        seconds = FROST_RUN.total_seconds()
        if link.managed:
            if link.request_run(RUN_FROST, seconds, RUN_FROST):
                self._frost_until = now + FROST_RUN
            return
        # Without SolarSplit in charge, PoolWise runs the pump itself.
        if not boost.can_switch:
            return
        if boost.active and boost.start_cause != START_FROST:
            return  # somebody's boost already keeps the pump running
        self._frost_until = now + FROST_RUN
        self._hass.async_create_task(boost.async_start(seconds / 3600.0, START_FROST))

    # --- rain --------------------------------------------------------------
    def _update_rain(self, now: datetime, today: date, elapsed: float) -> None:
        iso = today.isoformat()
        if self.rain_day != iso:
            self.rain_day, self.rain_mm, self.rain_heavy = iso, 0.0, False
        state = get_state(self._hass, self._options.get(CONF_RAIN_SENSOR))
        value = parse_float(state)
        unit = (
            str(state.attributes.get("unit_of_measurement") or "").lower()
            if state is not None
            else ""
        )
        if value is not None and unit == "mm":
            self.rain_mm = max(self.rain_mm, value)  # the total of the day
        elif value is not None and unit in ("mm/h", "mm/hr"):
            self.rain_mm += value * elapsed / 3600.0
        elif self._coordinator.environment.raining():
            self.rain_mm += RAIN_RATE_MM_PER_HOUR * elapsed / 3600.0
        threshold = float(self._options[CONF_RAIN_THRESHOLD])
        if threshold > 0 and self.rain_mm >= threshold and not self.rain_heavy:
            self.rain_heavy = True
            self._coordinator.link.want_reading()
            self._notify(
                "rain",
                "rain_heavy",
                rain=number(self._hass, self.rain_mm, 0),
                hours=number(self._hass, float(self._options[CONF_RAIN_EXTRA_HOURS])),
            )

    @property
    def rain_extra_hours(self) -> float:
        """Hours the rain of today adds to the filtration."""
        return float(self._options[CONF_RAIN_EXTRA_HOURS]) if self.rain_heavy else 0.0

    # --- filter ------------------------------------------------------------
    async def async_filter_cleaned(self) -> None:
        """The filter was cleaned: its hours and its baseline start again."""
        self.filter_hours = 0.0
        self.filter_cleaned_at = dt_util.utcnow()
        self.monitor.cleaned()
        for key in ("filter_hours", "filter_pressure"):
            self._notified.pop(key, None)
        await self._coordinator.async_save_now()
        self._coordinator.async_evaluate()

    @property
    def power_configured(self) -> bool:
        """Whether the power of the pump is watched."""
        return bool(self._options.get(CONF_PUMP_POWER_SENSOR))

    def filter_state(self) -> str:
        """State of the filter: from the power, else from its hours."""
        if self.power_configured:
            state = self.monitor.state
            if state not in (FILTER_OK, FILTER_LEARNING):
                return state
            if self.filter_due():
                return FILTER_CLOGGED
            return state
        return FILTER_CLOGGED if self.filter_due() else FILTER_OK

    def filter_due(self) -> bool:
        """The filter has run its hours, or its pressure is too high."""
        limit = float(self._options[CONF_FILTER_HOURS])
        if limit > 0 and self.filter_hours >= limit:
            return True
        return self._pressure_high()

    def _pressure_high(self) -> bool:
        maximum = self._options.get(CONF_FILTER_PRESSURE_MAX)
        pressure = parse_float(
            get_state(self._hass, self._options.get(CONF_FILTER_PRESSURE_SENSOR))
        )
        return bool(maximum) and pressure is not None and pressure >= float(maximum)

    def filter_attributes(self) -> dict[str, Any]:
        """The filter, for its sensor."""
        monitor = self.monitor
        cleaned = self.filter_cleaned_at
        trend = monitor.trend_per_day()
        return {
            "hours_since_cleaning": round(self.filter_hours, 1),
            "hours_limit": float(self._options[CONF_FILTER_HOURS]),
            "cleaned_at": _iso(cleaned),
            "pressure_high": self._pressure_high(),
            "baseline_runs": monitor.baseline_runs,
            "runs": len(monitor.runs),
            "high_power": monitor.high_power,
            "trend_percent_per_day": None if trend is None else round(trend, 2),
            "safety_stop": self._coordinator.link.safety,
        }

    def days_since_cleaning(self, now: datetime | None = None) -> float | None:
        """Days since the filter was last cleaned."""
        if self.filter_cleaned_at is None:
            return None
        now = now or dt_util.utcnow()
        return (now - self.filter_cleaned_at).total_seconds() / 86400.0

    def _update_filter(self, now: datetime, elapsed: float) -> None:
        coordinator = self._coordinator
        hass = self._hass
        if coordinator.pump_running is True:
            self.filter_hours += elapsed / 3600.0
        limit = float(self._options[CONF_FILTER_HOURS])
        if (
            limit > 0
            and self.filter_hours >= limit
            and self._once("filter_hours", "due")
        ):
            self._notify(
                "filter",
                "filter_hours_due",
                hours=number(hass, self.filter_hours, 0),
            )
        if self._pressure_high():
            if self._once("filter_pressure", "high"):
                self._notify("filter", "filter_pressure_high")
        else:
            self._once("filter_pressure", None)
        if not self.power_configured:
            return
        switch = hass.states.get(str(self._options.get(CONF_PUMP_SWITCH)))
        switched_on = switch is not None and switch.state == STATE_ON
        power = parse_float(get_state(hass, self._options.get(CONF_PUMP_POWER_SENSOR)))
        voltage = parse_float(
            get_state(hass, self._options.get(CONF_PUMP_VOLTAGE_SENSOR))
        )
        for event in self.monitor.feed(now, switched_on, power, voltage):
            if event == EVENT_NO_FLOW:
                self._no_flow(power)
            elif event == EVENT_CLOGGED:
                self._notify(
                    "filter",
                    "filter_clogged",
                    deviation=number(hass, self.monitor.deviation or 0.0, 0),
                )
            elif event == EVENT_HIGH_POWER:
                self._notify(
                    "filter",
                    "filter_high_power",
                    deviation=number(hass, self.monitor.deviation or 0.0, 0),
                )

    def _no_flow(self, power: float | None) -> None:
        """The pump is on and moves no water: stop everything, and say so."""
        coordinator = self._coordinator
        _LOGGER.warning(
            "The filtration pump is on and draws %s W: no flow, stopping it", power
        )
        coordinator.dosing.stop_all("no_flow")
        coordinator.link.set_safety(SAFETY_NO_FLOW)
        self._notify(
            "pump_no_flow", "pump_no_flow", power=number(self._hass, power or 0.0, 0)
        )

    async def async_acknowledge_stop(self) -> None:
        """The user has looked at the pump: it may run again."""
        self.monitor.acknowledge()
        self._coordinator.link.clear_safety()
        await self._coordinator.async_save_now()
        self._coordinator.async_evaluate()

    @callback
    def on_safety_acknowledged(self) -> None:
        """The stop was acknowledged in SolarSplit: it counts here too."""
        self.monitor.acknowledge()

    # --- chlorine by hand --------------------------------------------------
    def _volume(self) -> float | None:
        return self._coordinator.pool_volume()[0]

    async def async_log_manual(
        self, product: str, amount: float, at: datetime | None = None
    ) -> None:
        """Tablets put in the floater, or granules poured in."""
        coordinator = self._coordinator
        now = at or dt_util.utcnow()
        volume = self._volume() or 0.0
        if product == MANUAL_TABLETS:
            self._account_floater(now)
            self.floater.add(now, amount, self.tablets, volume)
            self._notified.pop("tablets", None)
            self.last_manual = {
                "product": MANUAL_TABLETS,
                "type": self.tablets.product_type,
                "amount": amount,
                "at": now.isoformat(),
            }
        else:
            product_type = str(self._options[CONF_GRANULAR_TYPE])
            concentration = self._options.get(CONF_GRANULAR_CONCENTRATION)
            added = ppm_from(volume, amount, product_type, concentration)
            self._side_effects(product_type, added)
            free, _, _ = coordinator.free_chlorine(now)
            self.last_manual = {
                "product": MANUAL_GRANULAR,
                "type": product_type,
                "amount": amount,
                "at": now.isoformat(),
                "ppm": round(added, 2),
                "swim_wait_hours": swim_wait_hours((free or 0.0) + added),
            }
            if added >= shock_target(self.cyanuric_acid) / 2.0:
                self.shock = {
                    "state": SHOCK_ACTIVE,
                    "cause": "granular",
                    "at": now.isoformat(),
                }
                self.last_shock_at = now
        coordinator.smart.accumulator.external_chlorine = True
        await coordinator.async_save_now()
        coordinator.async_evaluate()

    async def async_tablets_removed(self) -> None:
        """The floater was emptied."""
        now = dt_util.utcnow()
        self._account_floater(now)
        self.floater.remove(now)
        await self._coordinator.async_save_now()
        self._coordinator.async_evaluate()

    def _side_effects(self, product_type: str | None, chlorine_ppm: float) -> None:
        effects = side_effects(product_type, chlorine_ppm)
        self.cya_added += effects["cyanuric_acid"]
        self.hardness_added += effects["calcium_hardness"]

    def _account_floater(self, now: datetime) -> None:
        supplied = self.floater.account(now)
        if supplied > 0:
            self._side_effects(self.floater.product_type, supplied)

    def tablets_attributes(self, now: datetime | None = None) -> dict[str, Any]:
        """The floater, for its sensor."""
        now = now or dt_util.utcnow()
        floater = self.floater
        left = floater.days_left(now)
        return {
            "product_type": floater.product_type,
            "added_at": _iso(floater.added_at),
            "ends_at": _iso(floater.ends_at),
            "days_left": None if left is None else round(left, 1),
            "chlorine_ppm_per_day": round(floater.supply(now), 2),
        }

    def _update_tablets(self, now: datetime) -> None:
        floater = self.floater
        if floater.count <= 0:
            return
        self._account_floater(now)
        if floater.active(now):
            self._coordinator.smart.accumulator.external_chlorine = True
        left = floater.days_left(now)
        if left is None or left <= TABLETS_REPLENISH_DAYS:
            token = _iso(floater.added_at) or "tablets"
            if self._once("tablets", token):
                self._notify("tablets", "tablets_replenish")
        if not floater.active(now):
            floater.count = 0.0

    def _chlorine_unavailable(self) -> str | None:
        """Why the chlorine pump cannot be counted on; None when it can."""
        coordinator = self._coordinator
        dosing = coordinator.dosing
        product = PRODUCT_CHLORINE
        if not dosing.configured(product):
            return "no_pump"
        state = dosing.controller.states[product]
        if state.blocked is not None:
            return "blocked"
        if product in self.unconfirmed_scale:
            return "unconfirmed"
        if dosing.has_bottle(product) and (
            coordinator.bottles[product].empty or coordinator.bottle_low(product)
        ):
            return "bottle"
        return None

    def _update_suggestions(self, now: datetime) -> None:
        """What to add by hand, with the amount."""
        coordinator = self._coordinator
        options = self._options
        hass = self._hass
        volume = self._volume()
        suggestions: list[dict[str, Any]] = []
        self.suggestions = suggestions
        if not volume:
            return
        cya, limit = self.cyanuric_acid, float(options[CONF_CYA_LIMIT])
        unavailable = self._chlorine_unavailable()
        water = coordinator.water.value
        target = float(options[CONF_FREE_CHLORINE_TARGET])
        # Tablets: a slow supply when the liquid chlorine does not keep up.
        if coordinator.away:
            self._away_since = self._away_since or now
        else:
            self._away_since = None
        away_days = (
            (now - self._away_since).total_seconds() / 86400.0
            if self._away_since
            else 0.0
        )
        reason = None
        if coordinator.dosing.statuses.get(PRODUCT_CHLORINE) == STATUS_DAILY_LIMIT:
            reason = "demand"
        elif unavailable in ("blocked", "unconfirmed", "bottle"):
            reason = unavailable
        elif water is not None and water >= HEAT_WAVE:
            reason = "heat"
        elif away_days >= AWAY_DAYS:
            reason = "away"
        if reason is not None and not self.floater.active(now):
            daily = max(target, DEFAULT_DAILY_DEMAND)
            if tablets_choice(self.tablets, cya, limit) == ADVICE_TABLETS:
                count = self.tablets.tablets_for(volume, daily)
                suggestions.append(
                    {
                        "kind": ADVICE_TABLETS,
                        "reason": reason,
                        "product_type": self.tablets.product_type,
                        "amount": count,
                        "unit": "tablets",
                        "text": text(
                            hass,
                            "suggest_tablets",
                            count=count,
                            product=text(hass, f"chlorine_{self.tablets.product_type}"),
                            why=text(hass, f"suggest_why_{reason}"),
                        ),
                    }
                )
            else:
                suggestions.append(
                    {
                        "kind": ADVICE_LIQUID,
                        "reason": reason,
                        "product_type": None,
                        "amount": None,
                        "unit": None,
                        "text": text(
                            hass,
                            "suggest_no_stabilised",
                            cya=number(hass, cya or 0.0, 0),
                            limit=number(hass, limit, 0),
                        ),
                    }
                )
        # Granules: the ORP is very low and no pump can raise it, or a shock
        # is wanted and there is no chlorine pump.
        orp = self.reading(PRODUCT_CHLORINE, now)
        low = orp is not None and orp < float(options[CONF_GRANULAR_ORP])
        shock = self.shock.get("state") == SHOCK_PENDING and unavailable is not None
        if (low and unavailable is not None) or shock:
            free, _, _ = coordinator.free_chlorine(now)
            goal = shock_target(cya) if shock else target
            rise = max(goal - (free or 0.0), 0.5)
            product_type, _ = granular_choice(
                str(options[CONF_GRANULAR_TYPE]), cya, limit
            )
            concentration = (
                options.get(CONF_GRANULAR_CONCENTRATION)
                if product_type == options[CONF_GRANULAR_TYPE]
                else None
            )
            grams = (
                round(grams_for(volume, rise, product_type, concentration) / 10.0)
                * 10.0
            )
            wait = swim_wait_hours((free or 0.0) + rise)
            suggestions.append(
                {
                    "kind": ADVICE_GRANULAR,
                    "reason": "shock" if shock else "orp_low",
                    "product_type": product_type,
                    "amount": grams,
                    "unit": "g",
                    "swim_wait_hours": wait,
                    "text": text(
                        hass,
                        "suggest_granular",
                        grams=number(hass, grams, 0),
                        product=text(hass, f"chlorine_{product_type}"),
                        rise=number(hass, rise, 1),
                        hours=number(hass, wait, 1),
                    ),
                }
            )
        token = "|".join(f"{s['kind']}:{s['reason']}" for s in suggestions) or None
        if self._once("suggestions", token):
            self._notify(
                "manual_product",
                "manual_suggestion",
                suggestion=" ".join(s["text"] for s in suggestions),
            )

    # --- shock -------------------------------------------------------------
    @property
    def shock_state(self) -> str:
        """State of the shock chlorination."""
        return str(self.shock.get("state", SHOCK_IDLE))

    def shock_volume(self, now: datetime) -> float | None:
        """Liquid chlorine of a shock, in mL; None when it cannot be told."""
        coordinator = self._coordinator
        volume = self._volume()
        if not volume or coordinator.chlorine_product.dry:
            return None
        free, _, _ = coordinator.free_chlorine(now)
        product = coordinator.learning.chlorine_product(now)
        return chlorine_dose(
            product,
            volume,
            free or 0.0,
            shock_target(self.cyanuric_acid),
            coordinator.chlorine_ageing(),
        )

    def _ph_ready(self, now: datetime) -> bool:
        ph = self.reading(PRODUCT_ACID, now)
        return ph is not None and ph <= float(self._options[CONF_PH_BAND_HIGH])

    async def async_shock(
        self, *, confirm: bool = False, at_once: bool = False, cause: str = "action"
    ) -> None:
        """Ask for a shock: at night, with the pH in range first."""
        coordinator = self._coordinator
        now = dt_util.utcnow()
        if self.shock_state in (SHOCK_DOSING,):
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="shock_running"
            )
        if not coordinator.dosing.configured(PRODUCT_CHLORINE):
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="shock_no_pump"
            )
        if self.shock_volume(now) is None:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="shock_no_volume"
            )
        if at_once and not self._ph_ready(now):
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="shock_ph_first",
                translation_placeholders={
                    "limit": f"{float(self._options[CONF_PH_BAND_HIGH]):g}"
                },
            )
        self.shock = {
            "state": SHOCK_PENDING,
            "cause": cause,
            "confirm": confirm,
            "at_once": at_once,
            "at": now.isoformat(),
        }
        await coordinator.async_save_now()
        coordinator.async_evaluate()

    async def async_cancel_shock(self) -> None:
        """Forget a shock that has not started, or stop its doses."""
        if self._shock_task is not None:
            self._shock_task.cancel()
        self.shock = {"state": SHOCK_IDLE}
        await self._coordinator.async_save_now()
        self._coordinator.async_evaluate()

    def _auto_shock_cause(self, now: datetime) -> str | None:
        coordinator = self._coordinator
        if not coordinator.live.get(SETTING_SHOCK_AUTO):
            return None
        dosing = coordinator.dosing
        if dosing.mode(PRODUCT_CHLORINE) != MODE_AUTO or not dosing.master:
            return None
        if self.last_shock_at is not None and now - self.last_shock_at < SHOCK_INTERVAL:
            return None
        if self.rain_heavy:
            return "rain"
        if self._bather_seconds / 3600.0 >= SHOCK_BATHER_HOURS:
            return "bathers"
        water = coordinator.water.value
        if water is not None and water >= SHOCK_HEAT:
            return "heat"
        if (
            self._low_orp_since is not None
            and now - self._low_orp_since >= SHOCK_LOW_ORP
        ):
            return "orp_low"
        return None

    def _update_shock(self, now: datetime, today: date, elapsed: float) -> None:
        coordinator = self._coordinator
        options = self._options
        iso = today.isoformat()
        if self._bather_day != iso:
            self._bather_day, self._bather_seconds = iso, 0.0
        if read_bool(self._hass, options.get(CONF_BATHERS_ENTITY)):
            self._bather_seconds += elapsed
        orp = coordinator.dosing.values.get(PRODUCT_CHLORINE)
        if orp is not None:
            if orp < float(options[CONF_ORP_ALARM_LOW]):
                self._low_orp_since = self._low_orp_since or now
            else:
                self._low_orp_since = None
        state = self.shock_state
        if state == SHOCK_IDLE:
            cause = self._auto_shock_cause(now)
            if cause is not None and coordinator.dosing.configured(PRODUCT_CHLORINE):
                self.shock = {
                    "state": SHOCK_PENDING,
                    "cause": cause,
                    "confirm": False,
                    "at_once": False,
                    "at": now.isoformat(),
                }
                self._notify(
                    "shock", "shock_planned", why=text(self._hass, f"shock_why_{cause}")
                )
            return
        if state == SHOCK_PENDING:
            if not coordinator.dosing.configured(PRODUCT_CHLORINE):
                return  # a shock by hand: the suggestion says how much
            night = self.shock.get("at_once") or not self._sun_up()
            if night and self._ph_ready(now) and self._shock_task is None:
                self._start_shock(now)
            return
        if state == SHOCK_ACTIVE:
            started = _when(self.shock.get("at")) or now
            # The ORP takes a while to show the chlorine just added.
            back = (
                now - started >= SHOCK_SETTLE
                and orp is not None
                and orp <= float(options[CONF_ORP_BAND_HIGH])
            )
            if back or now - started > SHOCK_TIMEOUT:
                self.shock = {"state": SHOCK_IDLE}

    def _start_shock(self, now: datetime) -> None:
        coordinator = self._coordinator
        total = self.shock_volume(now)
        if not total or total < 1:
            self.shock = {"state": SHOCK_IDLE}
            return
        confirm = bool(self.shock.get("confirm"))
        self.shock = {
            **self.shock,
            "state": SHOCK_DOSING,
            "at": now.isoformat(),
            "given_ml": 0.0,
            "total_ml": round(total, 1),
        }
        self.last_shock_at = now
        self._shock_task = coordinator.config_entry.async_create_background_task(
            self._hass, self._async_run_shock(total, confirm), "poolwise shock"
        )

    async def _async_run_shock(self, total: float, confirm: bool) -> None:
        """Give the chlorine of a shock, dose by dose, within the limits."""
        coordinator = self._coordinator
        dosing = coordinator.dosing
        product = PRODUCT_CHLORINE
        settings = dosing.controller.settings[product]
        hass = self._hass
        given = 0.0
        try:
            doses = max(1, -(-int(total) // max(int(settings.max_dose), 1)))
            minutes = (
                doses
                * (
                    dosing.duration_minutes(product, settings.max_dose)
                    + dosing.controller.loop.product_gap_minutes
                )
                + dosing.controller.mixing(product).total_seconds() / 60.0
                + dosing.controller.loop.min_flow_minutes
            )
            await coordinator.boost.async_start(minutes / 60.0, START_SHOCK)
            while total - given >= max(settings.min_dose, 1.0):
                volume = min(total - given, settings.max_dose)
                if not confirm:
                    volume = min(volume, dosing.controller.remaining_today(product))
                    if volume < max(settings.min_dose, 1.0):
                        break  # the daily limit: the rest is not given
                await dosing.async_wait_free(product)
                result = await dosing.async_manual_dose(
                    product, float(int(volume)), over_limit=confirm
                )
                given += float(result.get("dosed") or volume)
            self._notify(
                "shock",
                "shock_done" if total - given < settings.min_dose else "shock_partial",
                given=number(hass, given, 0),
                total=number(hass, total, 0),
            )
        except (HomeAssistantError, ServiceValidationError) as err:
            _LOGGER.warning(
                "The shock stopped after %.0f of %.0f mL: %s", given, total, err
            )
            self._notify(
                "shock",
                "shock_failed",
                given=number(hass, given, 0),
                total=number(hass, total, 0),
                error=str(err),
            )
        finally:
            self._shock_task = None
            if self.shock_state == SHOCK_DOSING:
                self.shock = {
                    **self.shock,
                    "state": SHOCK_ACTIVE if given > 0 else SHOCK_IDLE,
                    "given_ml": round(given, 1),
                    "total_ml": round(total, 1),
                }
            coordinator.async_evaluate()

    def shock_attributes(self) -> dict[str, Any]:
        """The shock, for its sensor."""
        return {
            "cause": self.shock.get("cause"),
            "since": self.shock.get("at"),
            "given_ml": self.shock.get("given_ml"),
            "total_ml": self.shock.get("total_ml"),
            "last_shock_at": _iso(self.last_shock_at),
            "target_free_chlorine": shock_target(self.cyanuric_acid),
        }

    # --- safe to swim ------------------------------------------------------
    def _last_dose(self, now: datetime) -> datetime | None:
        states = self._coordinator.dosing.controller.states
        times = [states[p].last_end for p in PRODUCTS if states[p].last_end is not None]
        if any(states[p].active is not None for p in PRODUCTS):
            times.append(now)
        manual = self.last_manual
        if manual and manual.get("product") == MANUAL_GRANULAR:
            at = _when(manual.get("at"))
            if at is not None:
                times.append(at)
        return max(times, default=None)

    def _update_swim(self, now: datetime, elapsed: float) -> None:
        coordinator = self._coordinator
        options = self._options
        last = self._last_dose(now)
        if last != self._dose_seen:
            self._dose_seen, self._flow_since_dose = last, 0.0
        elif coordinator.pump_running is True:
            self._flow_since_dose += elapsed
        turnover = turnover_hours(self._volume(), coordinator.geometry.pump_flow)
        wait = float(options[CONF_SWIM_WAIT_MINUTES])
        mixed = True
        if turnover is not None and last is not None:
            mixed = self._flow_since_dose >= turnover * 3600.0
        free, _, _ = coordinator.free_chlorine(now)
        self.swim = swim_reasons(
            SwimInputs(
                ph=self.reading(PRODUCT_ACID, now),
                orp=self.reading(PRODUCT_CHLORINE, now),
                ph_range=(
                    float(options[CONF_PH_BAND_LOW]),
                    float(options[CONF_PH_BAND_HIGH]),
                ),
                orp_range=(
                    float(options[CONF_ORP_BAND_LOW]),
                    float(options[CONF_ORP_ALARM_HIGH]),
                ),
                minutes_since_dose=(
                    None if last is None else (now - last).total_seconds() / 60.0
                ),
                wait_minutes=wait,
                mixed=mixed,
                shock=self.shock_state in (SHOCK_DOSING, SHOCK_ACTIVE),
                free_chlorine=free,
                safety_stop=coordinator.link.safety is not None,
                has_ph=bool(options.get(CONF_PH_SENSOR)),
                has_orp=bool(options.get(CONF_ORP_SENSOR)),
            )
        )

    @property
    def safe_to_swim(self) -> bool:
        """Whether the pool can be used now."""
        return not self.swim

    def swim_attributes(self) -> dict[str, Any]:
        """Why the pool should not be used."""
        return {
            "reasons": list(self.swim),
            "last_dose_at": _iso(self._dose_seen),
            "wait_minutes": float(self._options[CONF_SWIM_WAIT_MINUTES]),
        }

    # --- learning: the best hours to dose ----------------------------------
    @callback
    def on_dose_assessed(self, product: str, event: dict[str, Any]) -> None:
        """Keep how much each mL did, by the part of the day it was given in."""
        change, volume = event.get("change"), event.get("volume_ml")
        started = event.get("started_at")
        if change is None or not volume or not started or event.get("own") is False:
            return
        if event.get("result") != "effective":
            return
        hour = dt_util.as_local(datetime.fromisoformat(started)).hour
        key = f"{product}_{bucket_of(hour)}"
        stats = self.dose_hours.setdefault(key, {"count": 0.0, "mean": 0.0})
        effect = abs(float(change)) / float(volume)
        stats["count"] += 1.0
        stats["mean"] += (effect - stats["mean"]) / min(stats["count"], 20.0)

    def best_dosing(self, product: str) -> str | None:
        """Part of the day in which a product has worked best; None: not known."""
        known = {
            key.split("_", 1)[1]: stats["mean"]
            for key, stats in self.dose_hours.items()
            if key.startswith(f"{product}_") and stats["count"] >= BUCKET_MIN_SAMPLES
        }
        if len(known) < 2:
            return None
        return max(known, key=lambda bucket: known[bucket])

    def dosing_attributes(self) -> dict[str, Any]:
        """What was learned about when to dose."""
        return {
            product: {
                "best": self.best_dosing(product),
                "by_part_of_day": {
                    key.split("_", 1)[1]: {
                        "samples": int(stats["count"]),
                        "effect_per_ml": round(stats["mean"], 4),
                    }
                    for key, stats in sorted(self.dose_hours.items())
                    if key.startswith(f"{product}_")
                },
            }
            for product in PRODUCTS
        }

    # --- scale -------------------------------------------------------------
    def scale_missing(self, product: str, missing: bool) -> None:
        """A scale that stopped reporting is ignored, and said once."""
        if not missing:
            self._scale_warned.discard(product)
            return
        if product in self._scale_warned:
            return
        self._scale_warned.add(product)
        _LOGGER.warning(
            "The scale of the %s bottle does not report: doses are not "
            "checked by weight until it does",
            product,
        )

    def scale_unconfirmed(
        self, product: str, expected: float, dropped: float, now: datetime
    ) -> None:
        """A dose whose weight did not leave the bottle."""
        self.unconfirmed_scale[product] = {
            "at": now.isoformat(),
            "expected_g": round(expected, 1),
            "dropped_g": round(dropped, 1),
        }
        self._notify(
            f"{product}_scale",
            "scale_unconfirmed",
            product=text(self._hass, f"product_{product}"),
            expected=number(self._hass, expected, 0),
            dropped=number(self._hass, dropped, 0),
        )

    def scale_cleared(self, product: str) -> None:
        """The block of a product was acknowledged."""
        self.unconfirmed_scale.pop(product, None)

    # --- evaluation --------------------------------------------------------
    @callback
    def evaluate(self, now: datetime, today: date) -> None:
        """One step of everything."""
        last, self._tick_at = self._tick_at, now
        elapsed = 0.0
        if last is not None:
            gap = (now - last).total_seconds()
            elapsed = gap if 0.0 < gap <= MAX_GAP else 0.0
        self._update_frost(now)
        self._update_rain(now, today, elapsed)
        self._update_probes(now, today)
        self._update_balance(now)
        self._update_filter(now, elapsed)
        self._update_tablets(now)
        self._update_shock(now, today, elapsed)
        self._update_suggestions(now)
        self._update_swim(now, elapsed)

    def min_free_chlorine(self) -> float:
        """Free chlorine the stabiliser of this pool asks for."""
        return min_free_chlorine(self.cyanuric_acid)

    def describe(self) -> list[str]:
        """Sentences for the explanation."""
        hass = self._hass
        sentences: list[str] = []
        link = self._coordinator.link
        if link.safety is not None:
            sentences.append(text(hass, "explain_safety_stop"))
        if self.frost_active:
            sentences.append(text(hass, "explain_frost"))
        if self.shock_state != SHOCK_IDLE:
            sentences.append(text(hass, f"explain_shock_{self.shock_state}"))
        for product, info in self.unconfirmed_scale.items():
            sentences.append(
                text(
                    hass,
                    "explain_scale_unconfirmed",
                    product=text(hass, f"product_{product}"),
                    expected=number(hass, float(info["expected_g"]), 0),
                )
            )
        sentences.extend(s["text"] for s in self.suggestions)
        return sentences


__all__ = [
    "DEFAULT_CYANURIC_ACID",
    "DEFAULT_TOTAL_ALKALINITY",
    "SHOCK_STATES",
    "WATER_TEST_KINDS",
    "CareManager",
    "bucket_of",
]
