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
    CONF_ALKALINITY_INCREASER_DOSE,
    CONF_ALKALINITY_MAX,
    CONF_ALKALINITY_MAX_STEP,
    CONF_ALKALINITY_MIN,
    CONF_ALKALINITY_PH_FIRST,
    CONF_ALKALINITY_TARGET,
    CONF_ALKALINITY_TEST_DAYS,
    CONF_BATHERS_ENTITY,
    CONF_BIG_CORRECTION_SHARE,
    CONF_CHLORINE_MAX_FREE,
    CONF_CHLORINE_TEST_DAYS,
    CONF_CYA_LIMIT,
    CONF_FILTER_CLEANED_RISE,
    CONF_FILTER_CLOG_DROP,
    CONF_FILTER_HOURS,
    CONF_FILTER_NO_FLOW_SHARE,
    CONF_FILTER_NO_FLOW_WATTS,
    CONF_FILTER_PRESSURE_MAX,
    CONF_FILTER_PRESSURE_SENSOR,
    CONF_FILTER_RISE,
    CONF_FREE_CHLORINE_MAX_AGE,
    CONF_FREE_CHLORINE_TARGET,
    CONF_FROST_HYSTERESIS,
    CONF_FROST_PROTECTION,
    CONF_FROST_TEMPERATURE,
    CONF_GRANULAR_CONCENTRATION,
    CONF_GRANULAR_TYPE,
    CONF_KIT_CHLORINE_UNCERTAINTY,
    CONF_KIT_PRIORITY_HOURS,
    CONF_ORP_ALARM_HIGH,
    CONF_ORP_ALARM_LOW,
    CONF_ORP_ANCHOR_HOURS,
    CONF_ORP_BAND_HIGH,
    CONF_ORP_BAND_LOW,
    CONF_ORP_SENSOR,
    CONF_PH_BAND_HIGH,
    CONF_PH_BAND_LOW,
    CONF_PH_INCREASER_DOSE,
    CONF_PH_INCREASER_TYPE,
    CONF_PH_SENSOR,
    CONF_PH_UP_MARGIN,
    CONF_PH_UP_MAX_STEP,
    CONF_PROBE_REMINDER_HOURS,
    CONF_PUMP_POWER_SENSOR,
    CONF_PUMP_SWITCH,
    CONF_PUMP_VOLTAGE_SENSOR,
    CONF_RAIN_EXTRA_HOURS,
    CONF_RAIN_SENSOR,
    CONF_RAIN_THRESHOLD,
    CONF_SUCTION_DEFAULT,
    CONF_SWIM_WAIT_MINUTES,
    CONF_TABLET_CONCENTRATION,
    CONF_TABLET_DAYS,
    CONF_TABLET_TYPE,
    CONF_TABLET_WEIGHT,
    CONF_WATER_TEST_DAYS,
    CONF_ZERO_CHLORINE_ORP,
    DOMAIN,
    PROBE_ORP,
    PROBE_PH,
    PROBE_PRODUCT,
    PROBES,
    PRODUCT_ACID,
    PRODUCT_CHLORINE,
    PRODUCTS,
    SETTING_SHOCK_AUTO,
)
from .inputs import get_state, parse_float, read_bool
from .lifecycle import CHECK_BIG_CORRECTION
from .messages import number, text
from .model.acid import DEFAULT_CYANURIC_ACID, DEFAULT_TOTAL_ALKALINITY
from .model.calibration import (
    increaser_amount,
    increaser_liquid,
    increaser_unit,
)
from .model.chemistry import (
    CONFIDENCE_LOW,
    MODE_AUTO,
    STATUS_AWAITING_CHECK,
    STATUS_CHLORINE_CAP,
    STATUS_DAILY_LIMIT,
)
from .model.filter_power import (
    EVENT_CLOGGED,
    EVENT_HIGH_POWER,
    EVENT_NO_FLOW,
    EVENT_POWER_UP,
    FILTER_CLOGGED,
    FILTER_LEARNING,
    FILTER_OK,
    SUCTION_POSITIONS,
    SUCTION_SKIMMERS,
    FilterMonitor,
    FilterSettings,
)
from .model.flow_offset import PHASE_RESTING_SETTLING, PHASE_RUNNING_SETTLING
from .model.manual_chlorine import (
    CURVE_MEMORY,
    CURVE_MIN_FREE_CHLORINE,
    CURVE_MIN_SAMPLES,
    DEFAULT_ORP_ZERO,
    ORP_ZERO_LIMITS,
    SOURCE_KIT,
    SOURCE_ORP_ANCHORED,
    SOURCE_ORP_VERY_LOW,
    SOURCE_PROBE,
    VERDICT_ENOUGH,
    VERDICT_MEASURE,
    VERDICT_SHORT,
    OrpCurve,
    chlorine_need,
    measure,
)
from .model.manual_products import (
    ADVICE_ACID,
    ADVICE_ACID_THEN_CHLORINE,
    ADVICE_DOSE,
    ADVICE_GRANULAR,
    ADVICE_LIQUID,
    ADVICE_MEASURE,
    ADVICE_TABLETS,
    MANUAL_GRANULAR,
    MANUAL_TABLETS,
    Floater,
    TabletSettings,
    allowed,
    grams_for,
    granular_choice,
    ppm_from,
    side_effects,
    swim_wait_hours,
    tablets_choice,
)
from .model.probes import UNRELIABLE_LOW_CONFIDENCE, UNRELIABLE_VALIDATING
from .model.products import chlorine_dose
from .model.water_balance import (
    ALKALINITY_AFTER_INCREASER,
    ALKALINITY_HIGH,
    ALKALINITY_LOW,
    ALKALINITY_MEASURE,
    ALKALINITY_NO_TEST,
    ALKALINITY_OK,
    ALKALINITY_RETEST_HOURS,
    ALKALINITY_TEST_OLD,
    ALKALINITY_WAITING,
    BALANCE_CORROSIVE,
    BALANCE_SCALING,
    DEFAULT_TDS,
    Hysteresis,
    SwimInputs,
    alkalinity_increaser_amount,
    alkalinity_rise,
    balance_state,
    langelier,
    min_free_chlorine,
    shock_target,
    swim_reasons,
    turnover_hours,
)
from .notifier import AMOUNT_CHANGE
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
# A water test older than this stands in for no probe.
KIT_MAX_AGE = timedelta(hours=24)
# Where the value to work with comes from.
WORK_PROBE_CORRECTED = "probe_corrected"  # settled with flow, offset taken off
WORK_PROBE_RESTING = "probe_resting"  # settled with the pump stopped
WORK_ESTIMATED = "estimated"  # the last reading of the probe, held
WORK_KIT = "kit"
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

# A suggestion to add chlorine by hand: reminded while nothing changes, kept
# quiet after a dose was logged until it has mixed, and one incident across a
# reading that comes and goes around the edge of its range.
MANUAL_SETTLE = timedelta(hours=4)
# The pH increaser by hand: see ``ph_up_basis``.
PH_UP_NO_WAIT = 6.9  # below it one settled reading is enough
PH_UP_AGAIN = timedelta(hours=24)  # after a batch, what is measured later counts
PH_UP_KIT_AGE = timedelta(hours=24)
PH_UP_DAYS = timedelta(days=3)  # how far back the reading of another day may be
PH_DAYS_KEPT = 7
# A suggested amount stays as shown until it changes by this share.
STEADY_SHARE = 0.10
# The free chlorine guessed from the ORP may or may not be enough.
REASON_CHLORINE_UNSURE = "chlorine_unsure"
# The tests of the free chlorine the cap of the automatic dosing looks at.
TEST_VALID = "valid"
TEST_DOUBTFUL = "doubtful"
GATE_MIN_TEST_DAYS = 3  # days with a good test before the ORP estimate counts
GATE_TEST_STANDS = timedelta(hours=24)  # a test plus what was added, for a day
GATE_NO_TEST = "no_test"
GATE_NO_VOLUME = "no_volume"
GATE_CAP = "cap"
SUGGESTION_CLEAR = timedelta(hours=1)
# Its own key: a notice still on its way is not replaced by another one.
NOTIFY_BY_HAND = "manual_by_hand"
NOTIFY_WITHDRAWN = f"{NOTIFY_BY_HAND}_withdrawn"
NOTIFY_PRODUCT = "manual_product"
# A large correction by hand waits for a check: once decided either way the
# decision holds until the amount is this share past the threshold, so an
# amount that wavers around it does not swing between the two.
BIG_HYSTERESIS = 0.1
SETTLING_PHASES = (PHASE_RUNNING_SETTLING, PHASE_RESTING_SETTLING)
# A pH increaser added by hand, and the suggestion that asks for it.
MANUAL_PH_INCREASER = "ph_increaser"
# Sodium bicarbonate, to raise the total alkalinity: a product of its own,
# whatever the pH increaser is.
MANUAL_ALKALINITY_INCREASER = "alkalinity_increaser"
ALKALINITY_INCREASER_TYPE = "sodium_bicarbonate"
ADVICE_ALKALINITY_UP = "alkalinity_up"
ADVICE_MEASURE_ALKALINITY = "measure_alkalinity"
REASON_ALKALINITY_LOW = "alkalinity_low"
ALKALINITY_RETEST = timedelta(hours=ALKALINITY_RETEST_HOURS)
ALKALINITY_ADDED_KEPT = 30  # additions remembered, the newest ones
# What holds the alkalinity suggestion back while the pH goes first.
HELD_PH_FIRST = "ph_first"
HELD_PH_UNKNOWN = "ph_unknown"


def increaser_text(hass: HomeAssistant, amount: float, unit: str) -> str:
    """An amount of pH increaser: grams, millilitres, or litres from 1 L."""
    if unit == "mL" and amount >= 1000:
        return f"{number(hass, amount / 1000.0, 1)} L"
    return f"{number(hass, amount, 0)} {unit}"


ADVICE_PH_UP = "ph_up"
# Reasons the acid pump is out for, for which acid alone is suggested by hand.
ACID_FAULTS = ("out_of_service", "blocked", "unconfirmed", "bottle")

SHOCK_IDLE = "idle"
SHOCK_PENDING = "pending"
SHOCK_DOSING = "dosing"
SHOCK_ACTIVE = "active"
SHOCK_STATES = [SHOCK_IDLE, SHOCK_PENDING, SHOCK_DOSING, SHOCK_ACTIVE]

SAFETY_NO_FLOW = "no_flow"
# What a pump that is on and moves no water draws: next to nothing means it
# never started (its own switch is off, a breaker tripped); more than that,
# it turns dry or blocked.
STOP_NO_POWER = "no_power"
STOP_NO_FLOW = "no_flow"
NO_POWER_WATTS = 15.0

# What made the power of the pump come back up after a stop.
FILTER_ANSWER_WASHED = "filter_washed"
FILTER_ANSWER_BASKET = "basket_only"
FILTER_ANSWER_NO = "no"
FILTER_ANSWERS = [FILTER_ANSWER_WASHED, FILTER_ANSWER_BASKET, FILTER_ANSWER_NO]
FILTER_QUESTION_KEPT = timedelta(hours=24)  # unanswered, it closes by itself
CLEANER_TROUBLE = timedelta(minutes=2)  # before the stop, it counts as at it
# Stops that are told in their own words (a storm, a cleaning under way).
OWN_SAFETY_WORDS = ("storm", "cleaning")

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


def _far(before: Any, amount: Any) -> bool:
    """Whether an amount is another one: more than a fifth from the one before."""
    if before is None or amount is None:
        return before != amount
    if before == amount:
        return False
    return abs(float(amount) - float(before)) > AMOUNT_CHANGE * abs(float(before))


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
        self.basket_cleaned_at: datetime | None = None
        # The power came back up after a stop: was something cleaned?
        self.filter_question: dict[str, Any] | None = None
        default = options.get(CONF_SUCTION_DEFAULT)
        self.monitor = FilterMonitor(
            FilterSettings(
                clog_drop=float(options[CONF_FILTER_CLOG_DROP]),
                no_flow_share=float(options[CONF_FILTER_NO_FLOW_SHARE]),
                no_flow_watts=float(options[CONF_FILTER_NO_FLOW_WATTS]),
                rise=float(options[CONF_FILTER_RISE]),
                cleaned_rise=float(options.get(CONF_FILTER_CLEANED_RISE) or 0.0),
            ),
            default if default in SUCTION_POSITIONS else SUCTION_SKIMMERS,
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
        # Alkalinity increaser added by hand: when, how much and the ppm it
        # was worth. The estimate adds those that came after the last test.
        self.alkalinity_added: list[dict[str, Any]] = []
        self.last_manual: dict[str, Any] | None = None
        # Shock.
        self.shock: dict[str, Any] = {"state": SHOCK_IDLE}
        self.last_shock_at: datetime | None = None
        self._shock_task: asyncio.Task[None] | None = None
        # The last safety stop of the pump, until its cause is seen gone.
        self.stop_notice: dict[str, Any] | None = None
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
        self.suggestions_measures: list[dict[str, Any]] = []
        # Chlorine by hand: the curve of the ORP, the open suggestion and
        # when a product was last logged as added by hand.
        self.curve = OrpCurve()
        self.incident: dict[str, Any] | None = None
        # Whether a large correction by hand waits for a check, by probe.
        self._big_decided: dict[str, bool] = {}
        # What the suggestions were last worked out from.
        self._suggested_from: tuple[Any, ...] | None = None
        # The last settled reading of the pH of each day, newest last.
        self.ph_days: list[dict[str, Any]] = []
        # The amounts shown, kept until they really change: see ``_steady``.
        self._shown: dict[str, tuple[float, Any]] = {}
        # A suggestion being withdrawn: what it said, while that is pending.
        self._withdrawn: tuple[str, float | None] | None = None
        self.manual_logged: dict[str, str] = {}
        self.advice: dict[str, Any] = {}
        # Probes whose large dose by hand waits for a reference.
        self.big_by_hand: dict[str, dict[str, Any]] = {}
        self.swim: list[str] = []
        # Why the alkalinity suggestion is held back, while it is.
        self._alkalinity_held: str | None = None
        # The last test of the free chlorine that was a good one and the
        # last doubtful one, each with the chlorine added since (ppm): what
        # the cap of the automatic dosing is worked out from.
        self.chlorine_tests: dict[str, dict[str, Any]] = {}
        # When the chlorine probe last agreed with a test that was not
        # doubtful: only then does its reading count as a measure.
        self.chlorine_probe_agreed_at: str | None = None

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
                "basket_cleaned_at": _iso(self.basket_cleaned_at),
                "question": self.filter_question,
                "monitor": self.monitor.as_dict(),
            },
            "floater": self.floater.as_dict(),
            "cya_added": round(self.cya_added, 2),
            "hardness_added": round(self.hardness_added, 2),
            "alkalinity_added": [dict(entry) for entry in self.alkalinity_added],
            "last_manual": self.last_manual,
            "shock": dict(self.shock),
            "last_shock_at": _iso(self.last_shock_at),
            "incidents": {k: dict(v) for k, v in self.incidents.items()},
            "stop_notice": self.stop_notice,
            "notified": dict(self._notified),
            "away_since": _iso(self._away_since),
            "unconfirmed_scale": dict(self.unconfirmed_scale),
            "dose_hours": {k: dict(v) for k, v in self.dose_hours.items()},
            "safety": self._coordinator.link.safety,
            "orp_curve": self.curve.as_dict(),
            "chlorine_tests": {k: dict(v) for k, v in self.chlorine_tests.items()},
            "ph_days": list(self.ph_days),
            "chlorine_probe_agreed_at": self.chlorine_probe_agreed_at,
            "suggestion_incident": self.incident,
            "suggestion_withdrawn": self._withdrawn,
            "manual_logged": dict(self.manual_logged),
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
        self.basket_cleaned_at = _when(filt.get("basket_cleaned_at"))
        self.filter_question = filt.get("question") or None
        self.monitor.load(filt.get("monitor"))
        self.floater.load(data.get("floater"))
        self.cya_added = float(data.get("cya_added") or 0.0)
        self.hardness_added = float(data.get("hardness_added") or 0.0)
        self.alkalinity_added = [
            dict(entry) for entry in (data.get("alkalinity_added") or [])
        ]
        self.last_manual = data.get("last_manual")
        shock = dict(data.get("shock") or {"state": SHOCK_IDLE})
        if shock.get("state") == SHOCK_DOSING:
            # The doses were cut by a restart: what was given still counts.
            shock["state"] = SHOCK_ACTIVE
        self.shock = shock
        self.last_shock_at = _when(data.get("last_shock_at"))
        self.incidents = {k: dict(v) for k, v in (data.get("incidents") or {}).items()}
        self.stop_notice = data.get("stop_notice") or None
        self._notified = dict(data.get("notified") or {})
        self._away_since = _when(data.get("away_since"))
        self.unconfirmed_scale = dict(data.get("unconfirmed_scale") or {})
        self.dose_hours = {
            k: dict(v) for k, v in (data.get("dose_hours") or {}).items()
        }
        self.curve.load(data.get("orp_curve"))
        self.chlorine_tests = {
            k: dict(v) for k, v in (data.get("chlorine_tests") or {}).items()
        }
        self.chlorine_probe_agreed_at = data.get("chlorine_probe_agreed_at")
        self.ph_days = [dict(entry) for entry in data.get("ph_days") or []]
        self.incident = data.get("suggestion_incident") or None
        withdrawn = data.get("suggestion_withdrawn")
        self._withdrawn = (withdrawn[0], withdrawn[1]) if withdrawn else None
        if self.incident:
            # A notice that was still on its way when Home Assistant stopped
            # is sent again.
            self.incident.pop("attempted_at", None)
        self.manual_logged = dict(data.get("manual_logged") or {})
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
        ph = self.ph_for_balance()
        hardness = self.calcium_hardness
        # The estimate, when increaser was added after the test.
        alkalinity = self.alkalinity_known()["value"]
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
        known = self.alkalinity_known()
        _, hardness_at = self.reference(REFERENCE_CALCIUM_HARDNESS)
        advice = None
        if state in (BALANCE_CORROSIVE, BALANCE_SCALING):
            advice = text(self._hass, f"balance_advice_{state}")
        return {
            "state": state,
            "ph": self.ph_for_balance(),
            "water_temperature": self._coordinator.water.value,
            "total_alkalinity": known["value"],
            "total_alkalinity_measured_at": known["measured_at"],
            # Measured, or the test plus the increaser added after it.
            "total_alkalinity_estimated": known["estimated"],
            "total_alkalinity_measured": known["measured"],
            "total_alkalinity_added": known["added_ppm"],
            "calcium_hardness": self.calcium_hardness,
            "calcium_hardness_measured_at": hardness_at,
            "cyanuric_acid": self.cyanuric_acid,
            "target_low": -0.3,
            "target_high": 0.3,
            "advice": advice,
        }

    # --- total alkalinity --------------------------------------------------
    def alkalinity_known(self) -> dict[str, Any]:
        """The total alkalinity: the last test, plus what was added after it.

        ``measured`` is what the test said and is never changed from here;
        ``value`` adds the ppm of the alkalinity increaser logged with a
        time after that test, and is then an estimate (``estimated``). What
        was logged with a time before the test is in the test already.
        """
        measured, at = self.reference(REFERENCE_TOTAL_ALKALINITY)
        tested = _when(at)
        later = [
            entry
            for entry in self.alkalinity_added
            if tested is not None and datetime.fromisoformat(entry["at"]) > tested
        ]
        ppm = sum(float(entry["ppm"]) for entry in later)
        grams = sum(float(entry["grams"]) for entry in later)
        estimated = measured is not None and ppm > 0
        return {
            "value": None if measured is None else round(measured + ppm, 1),
            "measured": measured,
            "measured_at": at,
            "estimated": estimated,
            "added_ppm": round(ppm, 1) if estimated else 0.0,
            "added_grams": round(grams, 1) if estimated else 0.0,
            "added": [dict(entry) for entry in later] if estimated else [],
        }

    def alkalinity_ever(self) -> bool:
        """Whether an alkalinity or its increaser was ever logged here."""
        return (
            self.reference(REFERENCE_TOTAL_ALKALINITY)[0] is not None
            or self._logged(MANUAL_ALKALINITY_INCREASER) is not None
        )

    def alkalinity_status(self, now: datetime) -> dict[str, Any]:
        """Where the alkalinity stands, and whether a test is needed first.

        An amount of increaser only ever comes from a recent test with
        nothing added since. After a batch nothing else is suggested until a
        test made at least 24 hours later: the estimate is not enough.
        """
        options = self._options
        known = self.alkalinity_known()
        measured = known["measured"]
        tested = _when(known["measured_at"])
        low_limit = float(options[CONF_ALKALINITY_MIN])
        high_limit = float(options[CONF_ALKALINITY_MAX])
        days = float(options[CONF_ALKALINITY_TEST_DAYS])
        last = self._logged(MANUAL_ALKALINITY_INCREASER)
        retest = None if last is None else last + ALKALINITY_RETEST
        state, reason = ALKALINITY_OK, None
        valid = False  # a test that still says something of the water
        if measured is None or tested is None:
            state, reason = ALKALINITY_MEASURE, ALKALINITY_NO_TEST
        elif now - tested > timedelta(days=days):
            state, reason = ALKALINITY_MEASURE, ALKALINITY_TEST_OLD
        elif retest is not None and tested < retest:
            valid = True
            if now < retest:
                state = ALKALINITY_WAITING
            else:
                state, reason = ALKALINITY_MEASURE, ALKALINITY_AFTER_INCREASER
        elif measured < low_limit:
            valid, state = True, ALKALINITY_LOW
        elif measured > high_limit:
            valid, state = True, ALKALINITY_HIGH
        else:
            valid = True
        return {
            **known,
            "state": state,
            "reason": reason,
            # The last test was below the range and still counts: the pH
            # increaser waits for the alkalinity to be settled first.
            "low": valid and measured is not None and measured < low_limit,
            "last_added_at": _iso(last),
            "retest_at": _iso(retest) if state == ALKALINITY_WAITING else None,
            "test_age_days": (
                None if tested is None else (now - tested).total_seconds() / 86400.0
            ),
        }

    def alkalinity_attributes(self, now: datetime | None = None) -> dict[str, Any]:
        """The alkalinity for the entities: measured or estimated, and why."""
        options = self._options
        status = self.alkalinity_status(now or dt_util.utcnow())
        suggestion = next(
            (s for s in self.suggestions if s["kind"] == ADVICE_ALKALINITY_UP), None
        )
        return {
            "source": (
                None
                if status["value"] is None
                else "estimated"
                if status["estimated"]
                else "measured"
            ),
            "estimated": status["estimated"],
            "measured": status["measured"],
            "measured_at": status["measured_at"],
            "added_ppm": status["added_ppm"],
            "added_grams": status["added_grams"],
            "added": status["added"],
            "last_added_at": status["last_added_at"],
            "state": status["state"],
            "reason": status["reason"],
            "retest_at": status["retest_at"],
            "minimum": float(options[CONF_ALKALINITY_MIN]),
            "target": float(options[CONF_ALKALINITY_TARGET]),
            "maximum": float(options[CONF_ALKALINITY_MAX]),
            "suggested_grams": None if suggestion is None else suggestion["amount"],
            "held_by": self._alkalinity_held,
        }

    def on_alkalinity_logged(self, at: datetime, grams: float) -> float:
        """Alkalinity increaser was added by hand; returns the ppm it is worth.

        Worked out with the volume and the dose of the label of this moment,
        and kept with its time: logged afterwards with a time before the
        last test, it is not added to it.
        """
        dose = self._options.get(CONF_ALKALINITY_INCREASER_DOSE)
        ppm = alkalinity_rise(
            self._volume() or 0.0, grams, float(dose) if dose else None
        )
        self.alkalinity_added.append(
            {"at": at.isoformat(), "grams": grams, "ppm": round(ppm, 2)}
        )
        self.alkalinity_added.sort(key=lambda entry: entry["at"])
        del self.alkalinity_added[:-ALKALINITY_ADDED_KEPT]
        # Only the last batch matters to what comes next: an older one
        # logged afterwards does not move it back.
        last = self._logged(MANUAL_ALKALINITY_INCREASER)
        if last is None or at > last:
            self.manual_logged[MANUAL_ALKALINITY_INCREASER] = at.isoformat()
        self._answered(NOTIFY_PRODUCT)
        return ppm

    def _alkalinity_text_age(self, at: datetime, now: datetime) -> str:
        days = (now - at).total_seconds() / 86400.0
        if days < 2:
            return self.age_text(at, now)
        return text(self._hass, "age_days", n=number(self._hass, days, 0))

    def _alkalinity_suggestions(
        self, now: datetime, volume: float | None
    ) -> list[dict[str, Any]]:
        """The alkalinity is below its range: its increaser, from a test.

        One thing at a time: with the pH low as well the alkalinity goes
        first, unless the pH is below ``alkalinity_ph_first``, which takes a
        pH that can be trusted. Above the range nothing is suggested: it is
        only told. Without a test that counts, a test is asked for, and only
        of those who have ever logged an alkalinity or its increaser.
        """
        hass = self._hass
        options = self._options
        self._alkalinity_held = None
        status = self.alkalinity_status(now)
        if status["state"] == ALKALINITY_MEASURE:
            if not self.alkalinity_ever():
                return []  # a task asks for it; no notice for it
            reason = str(status["reason"])
            if reason == ALKALINITY_TEST_OLD and self._water_test_due(now):
                # The reminder of the water test already asks for it: one
                # notice for one matter. The task stays.
                return []
            sentence = text(
                hass,
                f"suggest_measure_alkalinity_{reason}",
                days=number(hass, float(status["test_age_days"] or 0.0), 0),
            )
            return [
                {
                    "kind": ADVICE_MEASURE_ALKALINITY,
                    "product": None,
                    "product_type": None,
                    "reason": f"alkalinity_{reason}",
                    "amount": None,
                    "unit": None,
                    "text": sentence,
                    "steps": [sentence, text(hass, "task_measure_alkalinity_how")],
                }
            ]
        if status["state"] != ALKALINITY_LOW or not volume:
            return []
        known = self.ph_known(now)
        ph = known["value"]
        if ph is None and known["reason"] is not None:
            # The probe is not trusted and no test stands in: the pH could
            # be the one that has to go first. Measure it.
            self._alkalinity_held = HELD_PH_UNKNOWN
            return self._measure_suggestions(now, (PROBE_PH,))
        if ph is not None and ph < float(options[CONF_ALKALINITY_PH_FIRST]):
            self._alkalinity_held = HELD_PH_FIRST
            return []
        dose = options.get(CONF_ALKALINITY_INCREASER_DOSE)
        label = float(dose) if dose else None
        measured = float(status["measured"])
        grams = alkalinity_increaser_amount(
            volume,
            measured,
            float(options[CONF_ALKALINITY_TARGET]),
            float(options[CONF_ALKALINITY_MAX_STEP]),
            label,
        )
        if grams <= 0:
            return []
        rise = alkalinity_rise(volume, grams, label)
        running = self._coordinator.pump_running is True
        shown = number(hass, grams, 0)
        tested = datetime.fromisoformat(status["measured_at"])
        sentence = text(
            hass,
            "suggest_alkalinity_up" if running else "suggest_alkalinity_up_stopped",
            value=number(hass, measured, 0),
            age=self._alkalinity_text_age(tested, now),
            grams=shown,
            rise=number(hass, rise, 0),
        )
        steps = [
            text(hass, "alkalinity_step_dissolve", grams=shown),
            text(hass, "alkalinity_step_pour"),
            text(hass, "alkalinity_step_apart"),
            text(hass, "alkalinity_step_measure"),
        ]
        if not running:
            # Never as if it could be poured in now: the pump comes first.
            steps.insert(0, text(hass, "alkalinity_step_wait_pump"))
        return [
            {
                "kind": ADVICE_ALKALINITY_UP,
                "product": MANUAL_ALKALINITY_INCREASER,
                "product_type": ALKALINITY_INCREASER_TYPE,
                "reason": REASON_ALKALINITY_LOW,
                "amount": grams,
                "unit": "g",
                "alkalinity": measured,
                "alkalinity_measured_at": status["measured_at"],
                "rise_ppm": round(rise, 1),
                "pump_running": running,
                "text": sentence,
                "steps": steps,
            }
        ]

    def _ph_up_waits(self, now: datetime, ph: float) -> bool:
        """Whether the pH increaser waits for the alkalinity to be settled.

        The alkalinity was measured below its range: its increaser goes
        first and raises the pH a little too, so the pH increaser waits for
        the test that follows the batch. Not below ``alkalinity_ph_first``.
        """
        if ph < float(self._options[CONF_ALKALINITY_PH_FIRST]):
            return False
        return bool(self.alkalinity_status(now)["low"])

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
        if REFERENCE_TOTAL_ALKALINITY in readings:
            # A new test starts the estimate again: what was added before
            # it is in what it measured.
            tested = _when(self.reference(REFERENCE_TOTAL_ALKALINITY)[1])
            if tested is not None:
                self.alkalinity_added = [
                    entry
                    for entry in self.alkalinity_added
                    if datetime.fromisoformat(entry["at"]) > tested
                ]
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

    def _water_test_due(self, now: datetime) -> bool:
        """Whether the whole water test is overdue, and its reminder is due."""
        days = float(self._options[CONF_WATER_TEST_DAYS])
        last = self.last_water_test()
        return days > 0 and last is not None and now - last > timedelta(days=days)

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
        due = self._water_test_due(now)
        if due and last is not None and self._once("water_test", last.isoformat()):
            self._notify("water_test", "water_test_due", days=number(hass, days, 0))
        # The probes are checked against the kit only when there is a reason:
        # see ``ProbeLifecycle.check_reason`` and the task list.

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
        """The user knows about the probe and wants its product dosed again.

        A worn probe is not asked to be replaced again either, until a
        later check confirms it.
        """
        if probe in self.incidents:
            self.incidents[probe]["acknowledged"] = True
        self._coordinator.probes.acknowledge_worn(probe)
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
                # Trusted again before it was said: nothing to say.
                for notice in ("decalibrated", "confidence_low"):
                    self._coordinator.notifier.async_cancel(f"{probe}_{notice}")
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
            if coordinator.episodes.frost_expected(now):
                # The forecast expects the frost: before the cold arrives.
                self.frost.active = True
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
    async def async_filter_cleaned(self, at: datetime | None = None) -> None:
        """The filter was cleaned: its hours start again, and so does the
        baseline of every position of the suction (the one of now at once,
        the others at their next run).

        ``at``: it was cleaned then and is only told now. The hours of pump
        since count, and what the power read since belongs to the clean
        filter.
        """
        now = dt_util.utcnow()
        if at is not None:
            at = min(dt_util.as_utc(at), now)
        self.monitor.cleaned(at)
        if at is None:
            self.filter_hours = 0.0
        elif self.power_configured:
            self.filter_hours = min(self.filter_hours, self.monitor.hours)
        else:
            self.filter_hours = min(
                self.filter_hours, (now - at).total_seconds() / 3600.0
            )
        self.filter_cleaned_at = at or now
        self.filter_question = None
        self._coordinator.suction.on_filter_cleaned()
        for key in ("filter_hours", "filter_pressure"):
            self._notified.pop(key, None)
        await self._coordinator.async_save_now()
        self._coordinator.async_evaluate()

    async def async_answer_filter_question(self, answer: str) -> None:
        """The user says what made the power of the pump come back up.

        The filter was washed: it is logged as cleaned when the pump
        started. Only the basket: the filter keeps its hours and its
        baselines, and the trend starts again. Nothing: nothing changes.
        """
        question = self.filter_question
        if question is None:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="no_filter_question"
            )
        at = datetime.fromisoformat(question["at"])
        if answer == FILTER_ANSWER_WASHED:
            await self.async_filter_cleaned(at)
            return
        self.filter_question = None
        if answer == FILTER_ANSWER_BASKET:
            self.monitor.basket_cleaned(at)
            self.basket_cleaned_at = at
        await self._coordinator.async_save_now()
        self._coordinator.async_evaluate()

    def _ask_whether_cleaned(self, now: datetime) -> None:
        """The pump draws clearly more than when it last stopped."""
        up = self.monitor.power_up
        if up is None:
            return
        runs = self.monitor.runs
        stopped = datetime.fromisoformat(runs[-1]["at"]) if runs else None
        troubled = self._coordinator.suction.troubled_at
        if (
            stopped is not None
            and troubled is not None
            and troubled >= stopped - CLEANER_TROUBLE
        ):
            # The cleaner was blocked or taking air when the pump stopped:
            # freeing it brings the power back, and that has its own task.
            return
        self.filter_question = {**up, "asked": now.isoformat()}
        self._notify(
            "filter_question",
            "filter_question",
            percent=number(self._hass, float(up["percent"]), 0),
        )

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
        trend = monitor.trend_per_hour()
        suction = self._coordinator.suction
        return {
            "hours_since_cleaning": round(self.filter_hours, 1),
            "hours_limit": float(self._options[CONF_FILTER_HOURS]),
            "cleaned_at": _iso(cleaned),
            "basket_cleaned_at": _iso(self.basket_cleaned_at),
            "cleaning_question": self.filter_question is not None,
            "pressure_high": self._pressure_high(),
            "suction": monitor.position,
            "learning": self.power_configured and monitor.learning,
            "baseline_runs": monitor.baseline_runs,
            "baselines": {
                position: item["value"]
                for position, item in monitor.baselines.items()
                if item.get("value")
            },
            "relearn": sorted(monitor.relearn - {monitor.position}),
            "runs": len(monitor.runs),
            "high_power": monitor.high_power,
            "trend_percent_per_hour": None if trend is None else round(trend, 3),
            "hours_to_saturation": suction.saturation_hours(),
            "watched_closely": suction.fine_watch(dt_util.utcnow()),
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
        question = self.filter_question
        if (
            question is not None
            and now - datetime.fromisoformat(question["asked"]) >= FILTER_QUESTION_KEPT
        ):
            # Not answered: closed, and nothing changes.
            self.filter_question = None
        if not self.power_configured:
            return
        monitor = self.monitor
        position = coordinator.suction.position
        if position != monitor.position:
            # The valves were moved: another flow, another baseline.
            monitor.set_position(now, position)
            coordinator.suction.on_position_changed()
        if coordinator.cleaning.active:
            # With the vacuum on, or the valve on backwash, the power of the
            # pump says nothing about the filter: the run ends here, so that
            # nothing measured before a backwash counts after it.
            monitor.pause(now)
            return
        switch = hass.states.get(str(self._options.get(CONF_PUMP_SWITCH)))
        switched_on = switch is not None and switch.state == STATE_ON
        power = parse_float(get_state(hass, self._options.get(CONF_PUMP_POWER_SENSOR)))
        voltage = parse_float(
            get_state(hass, self._options.get(CONF_PUMP_VOLTAGE_SENSOR))
        )
        fine = coordinator.suction.fine_watch(now)
        events = monitor.feed(now, switched_on, power, voltage, fine)
        notice = self.stop_notice
        if notice is not None and notice.get("acknowledged_at") and monitor.drawing:
            # Acknowledged, and the pump now starts and draws as it should:
            # the cause is gone, and so is the warning.
            _LOGGER.info("The pump draws power again: the safety stop is closed")
            self.stop_notice = None
        for event in events:
            if event == EVENT_NO_FLOW:
                self._no_flow(power)
            elif event == EVENT_CLOGGED:
                self._notify(
                    "filter",
                    "filter_clogged",
                    deviation=number(hass, self.monitor.deviation or 0.0, 0),
                )
            elif event == EVENT_POWER_UP:
                self._ask_whether_cleaned(now)
            elif event == EVENT_HIGH_POWER:
                self._notify(
                    "filter",
                    "filter_high_power",
                    deviation=number(hass, self.monitor.deviation or 0.0, 0),
                )

    def _no_flow(self, power: float | None) -> None:
        """The pump is on and moves no water: stop everything, and say so.

        Told once for each stop: the warning stays on the card until the
        user acknowledges it and the pump is seen to draw power again.
        """
        coordinator = self._coordinator
        _LOGGER.warning(
            "The filtration pump is on and draws %s W: no flow, stopping it", power
        )
        detail = (
            STOP_NO_POWER
            if power is not None and power < NO_POWER_WATTS
            else STOP_NO_FLOW
        )
        self.stop_notice = {
            "at": dt_util.utcnow().isoformat(),
            "detail": detail,
            "power": None if power is None else round(power, 1),
            "acknowledged_at": None,
        }
        coordinator.dosing.stop_all("no_flow")
        coordinator.link.set_safety(SAFETY_NO_FLOW)
        self._notify(
            "pump_no_flow",
            "pump_no_power" if detail == STOP_NO_POWER else "pump_no_flow",
            power=number(self._hass, power or 0.0, 0),
        )

    def _stop_acknowledged(self) -> None:
        notice = self.stop_notice
        if notice is not None and not notice.get("acknowledged_at"):
            notice["acknowledged_at"] = dt_util.utcnow().isoformat()

    async def async_acknowledge_stop(self) -> None:
        """The user has looked at the pump: it may run again."""
        self.monitor.acknowledge()
        self._stop_acknowledged()
        self._coordinator.link.clear_safety()
        await self._coordinator.async_save_now()
        self._coordinator.async_evaluate()

    @callback
    def on_safety_acknowledged(self) -> None:
        """The stop was acknowledged in SolarSplit: it counts here too."""
        self.monitor.acknowledge()
        self._stop_acknowledged()

    def stop_attributes(self) -> dict[str, Any]:
        """Why the pump was stopped for safety, for the card.

        ``detail`` tells a pump that never started (``no_power``) from one
        that turns and moves no water (``no_flow``); once acknowledged the
        notice stays, as ``watching``, until the pump draws power again.
        """
        notice = self.stop_notice
        safety = self._coordinator.link.safety
        if notice is None or (safety is not None and safety != SAFETY_NO_FLOW):
            return {"detail": None, "power": None, "since": None, "watching": False}
        return {
            "detail": notice["detail"],
            "power": notice["power"],
            "since": notice["at"],
            "watching": bool(notice.get("acknowledged_at")),
        }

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
        self.on_chlorine_added(chlorine_ppm)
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

    def _other_suggestions(self, now: datetime) -> list[dict[str, Any]]:
        """Tablets as a slow supply, and granules for a shock with no pump."""
        coordinator = self._coordinator
        options = self._options
        hass = self._hass
        volume = self._volume()
        suggestions: list[dict[str, Any]] = []
        if not volume:
            return suggestions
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
        held = self.trichlor_held(now)
        if reason is not None and not self.floater.active(now):
            daily = max(target, DEFAULT_DAILY_DEMAND)
            if held is not None:
                suggestions.append(
                    {
                        "kind": ADVICE_LIQUID,
                        "product": None,
                        "reason": reason,
                        "product_type": None,
                        "amount": None,
                        "unit": None,
                        "text": text(
                            hass, "suggest_no_trichlor", ph=number(hass, held, 2)
                        ),
                    }
                )
            elif tablets_choice(self.tablets, cya, limit) == ADVICE_TABLETS:
                count = self.tablets.tablets_for(volume, daily)
                suggestions.append(
                    {
                        "kind": ADVICE_TABLETS,
                        "product": MANUAL_TABLETS,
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
                        "product": None,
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
        # Granules: a shock is wanted and there is no chlorine pump for it.
        if self.shock.get("state") == SHOCK_PENDING and unavailable is not None:
            free, _, _ = coordinator.free_chlorine(now)
            rise = max(shock_target(cya) - (free or 0.0), 0.5)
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
                    "product": MANUAL_GRANULAR,
                    "reason": "shock",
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
        suggestions.extend(self._ph_up_suggestions(now, volume))
        return suggestions

    def _others(self, now: datetime) -> list[dict[str, Any]]:
        """Everything by hand that is not the dose of acid or chlorine."""
        others = self._other_suggestions(now)
        for entry in self._alkalinity_suggestions(now, self._volume()):
            same = any(
                entry["kind"] == ADVICE_MEASURE
                and other["kind"] == ADVICE_MEASURE
                and other.get("probe") == entry.get("probe")
                for other in (*self.suggestions_measures, *others)
            )
            if not same:
                others.append(entry)
        return others

    def _ph_settled(self, now: datetime) -> tuple[float, datetime] | None:
        """A settled reading of the pH probe that stands for the water.

        With flow and corrected, or at rest; not one held from before, not
        from a probe of low confidence, and not one at rest while the flow
        offset says nothing of the reading at rest (see ``rest_trusted``).
        """
        if self.probe_blocked(PROBE_PH) is not None:
            return None
        probe = self._probe_value(PRODUCT_ACID, now)
        if probe is None or probe["work"] == WORK_ESTIMATED:
            return None
        if probe["work"] == WORK_PROBE_RESTING and not (
            self._coordinator.flow_offset.rest_trusted(PROBE_PH)
        ):
            return None
        return float(probe["value"]), probe["at"]

    def _note_ph(self, now: datetime) -> None:
        """Keep the last settled reading of the pH of each day."""
        found = self._ph_settled(now)
        if found is None:
            return
        day = dt_util.as_local(found[1]).date().isoformat()
        self.ph_days = [entry for entry in self.ph_days if entry["day"] != day]
        self.ph_days.append(
            {"day": day, "at": found[1].isoformat(), "value": round(found[0], 3)}
        )
        self.ph_days = self.ph_days[-PH_DAYS_KEPT:]

    def _ph_kit(self, now: datetime) -> tuple[float, datetime] | None:
        """A test of the pH good enough to add a pH increaser from."""
        entry = self._coordinator.probes.references.get(PROBE_PH)
        test = self._test(PROBE_PH)
        if entry is None or test is None or entry.get("doubtful"):
            return None
        if now - test[1] > PH_UP_KIT_AGE:
            return None
        return test

    def ph_up_basis(self, now: datetime) -> dict[str, Any]:
        """Whether a pH increaser may be suggested, and from what pH.

        Not until the pH is below its range by ``ph_up_margin``, and seen
        there twice: by a test of the last day that is not doubtful, or by
        settled readings of the probe on two different days. After a batch
        of pH increaser or of alkalinity increaser only what is measured a
        day later counts. Below ``PH_UP_NO_WAIT`` one settled reading is
        enough, once the batch before it has mixed (``MANUAL_SETTLE``).
        """
        settings = self._coordinator.dosing.controller.settings[PRODUCT_ACID]
        # Rounded: 7.2 less 0.1 is not quite 7.1 in floating point.
        threshold = round(
            settings.band_low - float(self._options[CONF_PH_UP_MARGIN]), 4
        )
        result: dict[str, Any] = {
            "ph": None,
            "source": None,
            "threshold": round(threshold, 2),
            "allowed": False,
            "reason": "no_reading",
            "known": None,
        }
        # The alkalinity increaser raises the pH a little too: the same wait
        # after either of them, and nothing measured before counts.
        logged = max(
            (
                at
                for at in (
                    self._logged(MANUAL_PH_INCREASER),
                    self._logged(MANUAL_ALKALINITY_INCREASER),
                )
                if at is not None
            ),
            default=None,
        )
        kit = self._ph_kit(now)
        reading = self._ph_settled(now)
        known = self.ph_known(now)
        if known["source"] == SOURCE_KIT:
            if kit is None:
                return result
            ph, at, by_kit = kit[0], kit[1], True
        elif reading is not None:
            ph, at, by_kit = reading[0], reading[1], False
            known = {**known, "value": ph, "at": at}
        else:
            return result
        result.update(ph=ph, source=SOURCE_KIT if by_kit else SOURCE_PROBE, known=known)
        if ph >= threshold:
            result["reason"] = "in_margin"
            return result
        urgent = ph < PH_UP_NO_WAIT
        since: datetime | None = None
        if logged is not None:
            since = logged + (MANUAL_SETTLE if urgent else PH_UP_AGAIN)
            if now < since or at < since:
                result["reason"] = "after_batch"
                return result
        if urgent or by_kit:
            result.update(allowed=True, reason=None)
            return result
        if (
            kit is not None
            and kit[0] < threshold
            and (since is None or kit[1] >= since)
        ):
            result.update(allowed=True, reason=None)
            return result
        today = dt_util.as_local(at).date().isoformat()
        oldest = now - PH_UP_DAYS
        for entry in self.ph_days:
            seen = datetime.fromisoformat(entry["at"])
            if (
                entry["day"] != today
                and seen >= oldest
                and (since is None or seen >= since)
                and float(entry["value"]) < threshold
            ):
                result.update(allowed=True, reason=None)
                return result
        result["reason"] = "one_day"
        return result

    def _ph_up_suggestions(self, now: datetime, volume: float) -> list[dict[str, Any]]:
        """The pH is below its range: a pH increaser by hand, never from a guess.

        Only from a pH that was seen twice (see ``ph_up_basis``), and a
        little at a time: up to the lower edge of the range and never more
        than ``ph_up_max_step`` in one batch, then a day and a new measure.
        With trichlor tablets in the floater, which lower the pH, one of
        them should come out too.
        """
        hass = self._hass
        basis = self.ph_up_basis(now)
        if not basis["allowed"]:
            return []
        ph = float(basis["ph"])
        known = basis["known"]
        settings = self._coordinator.dosing.controller.settings[PRODUCT_ACID]
        if self._ph_up_waits(now, ph):
            return []
        product_type = str(self._options[CONF_PH_INCREASER_TYPE])
        dose = self._options.get(CONF_PH_INCREASER_DOSE)
        step = float(self._options[CONF_PH_UP_MAX_STEP])
        amount = increaser_amount(
            volume,
            ph,
            settings.band_low,
            product_type,
            float(dose) if dose else None,
            step,
        )
        if amount <= 0:
            return []
        liquid = increaser_liquid(product_type)
        unit = increaser_unit(product_type)
        shown = increaser_text(hass, amount, unit)
        sentence = text(
            hass,
            "suggest_ph_up",
            ph=number(hass, ph, 2),
            amount=shown,
            product=text(hass, f"increaser_{product_type}"),
            source=self.source_text(known, now),
        )
        if liquid:
            # A caustic liquid: poured as it is, away from the skimmers, and
            # never together with the acid or the chlorine.
            steps = [
                text(hass, "ph_up_liquid_step_pour", amount=shown),
                text(hass, "ph_up_liquid_step_caustic"),
                text(hass, "ph_up_liquid_step_apart"),
                text(hass, "ph_up_step_measure_day"),
            ]
        else:
            steps = [
                text(hass, "ph_up_step_dissolve", grams=number(hass, amount, 0)),
                text(hass, "ph_up_step_pour"),
                text(hass, "ph_up_step_measure_day"),
            ]
        entries: list[dict[str, Any]] = [
            {
                "kind": ADVICE_PH_UP,
                "product": MANUAL_PH_INCREASER,
                "product_type": product_type,
                "reason": "ph_low",
                "amount": amount,
                "unit": unit,
                "ph": ph,
                "rise": round(min(settings.band_low - ph, step), 2),
                "text": sentence,
                "steps": steps,
            }
        ]
        if self.floater.active(now) and self.tablets.product_type == "trichlor":
            entries.append(
                {
                    "kind": "remove_tablet",
                    "product": MANUAL_TABLETS,
                    "product_type": self.tablets.product_type,
                    "reason": "ph_low",
                    "amount": 1,
                    "unit": "tablets",
                    "text": text(hass, "suggest_remove_tablet"),
                    "steps": [text(hass, "suggest_remove_tablet")],
                }
            )
        return entries

    def migrate_chlorine(self, data: dict[str, Any] | None) -> None:
        """What a version before the anchor and the cap kept, put to use.

        The last test of the free chlorine becomes the test the cap looks
        at. It places the curve too when it was a good one compared with
        the probe: not doubtful, and agreed. Older tests are left alone:
        nothing says they were not doubtful.
        """
        if not data or "chlorine_tests" in data:
            return
        probes = self._coordinator.probes
        entry = probes.references.get(REFERENCE_FREE_CHLORINE)
        if entry is None:
            return
        at = datetime.fromisoformat(entry["at"])
        doubtful = bool(entry.get("doubtful"))
        self.chlorine_tests[TEST_DOUBTFUL if doubtful else TEST_VALID] = {
            "at": entry["at"],
            "value": float(entry["value"]),
            "added": 0.0,
        }
        checks = probes.lifecycle[PROBE_ORP].checks
        last = checks[-1] if checks else None
        if (
            doubtful
            or self.curve.anchored
            or entry.get("error") is None
            or entry.get("reading") is None
            or float(entry["value"]) < CURVE_MIN_FREE_CHLORINE
            or last is None
            or not last.get("agreed")
            or probes.unreliable(PROBE_ORP) is not None
        ):
            return
        # The error was taken against the curve as it was before the test:
        # the table, or what had been learned from three tests or more.
        zero = DEFAULT_ORP_ZERO
        if self.curve.samples - 1 >= CURVE_MIN_SAMPLES:
            # The average kept has this test in it already: taken out again.
            weight = min(float(self.curve.samples), CURVE_MEMORY)
            zero = self.curve.zero - float(entry["error"]) / weight
        low, high = ORP_ZERO_LIMITS
        placed = min(max(zero + float(entry["error"]), low), high)
        self.curve.zeros = [
            {
                "at": entry["at"],
                "day": dt_util.as_local(at).date().isoformat(),
                "zero": round(placed, 1),
                "free_chlorine": round(float(entry["value"]), 2),
            }
        ]
        self.curve.reference = {"at": entry["at"], "zero": round(placed, 1)}

    # --- the cap of free chlorine of the automatic dosing ------------------
    def on_chlorine_test(self, value: float, at: datetime, doubtful: bool) -> None:
        """A test of the free chlorine was logged.

        A good one is what the cap is worked out from. A doubtful one never
        lets the chlorine be dosed, but it can still say there is too much.
        """
        entry = {"at": at.isoformat(), "value": float(value), "added": 0.0}
        if doubtful:
            self.chlorine_tests[TEST_DOUBTFUL] = entry
            return
        self.chlorine_tests[TEST_VALID] = entry
        self.chlorine_tests.pop(TEST_DOUBTFUL, None)
        probe = self._coordinator.probes.secondary_chlorine()
        doubt = float(self._options[CONF_KIT_CHLORINE_UNCERTAINTY])
        if probe is not None and abs(probe - value) <= doubt:
            self.chlorine_probe_agreed_at = at.isoformat()

    def on_chlorine_added(self, ppm: float) -> None:
        """Chlorine went into the water: by a pump, by hand, as granules or
        from the tablets as they dissolve."""
        if ppm <= 0:
            return
        for entry in self.chlorine_tests.values():
            entry["added"] = round(float(entry.get("added") or 0.0) + ppm, 4)

    def chlorine_ppm_per_ml(self, now: datetime) -> float | None:
        """Free chlorine one mL (or gram) of the chlorine of the pump adds."""
        volume = self._volume()
        if not volume:
            return None
        coordinator = self._coordinator
        product = coordinator.learning.chlorine_product(now)
        per_unit = product.ppm_per_unit(volume, coordinator.chlorine_ageing())
        return per_unit if per_unit > 0 else None

    def on_chlorine_dosed(self, volume_ml: float, now: datetime) -> None:
        """Liquid chlorine counted as dosed, by the pump or by hand."""
        per_ml = self.chlorine_ppm_per_ml(now)
        if per_ml is not None:
            self.on_chlorine_added(volume_ml * per_ml)

    def chlorine_gate(self, now: datetime) -> dict[str, Any]:
        """Whether the chlorine may be dosed by itself, and how much fits.

        The loop only knows the ORP, and an ORP that never reaches its
        setpoint would have it dose for ever. So the free chlorine the water
        may have is worked out, on the high side, and nothing is dosed past
        ``chlorine_max_free``:

        * with fewer than three days of good tests: the last test plus all
          the chlorine added since, with nothing taken off for what the
          pool used up;
        * with three or more: the highest value of the estimate from the
          ORP, and for a day after a test that same sum as well;
        * a doubtful test and a chlorine probe can only say there is too
          much, never that there is room, unless the probe agreed with a
          good test within the days a test counts for.

        With no good test in ``chlorine_test_days`` nothing is dosed.
        """
        options = self._options
        probes = self._coordinator.probes
        cap = float(options[CONF_CHLORINE_MAX_FREE])
        keeps = timedelta(days=float(options[CONF_CHLORINE_TEST_DAYS]))
        gate: dict[str, Any] = {
            "status": None,
            "reason": None,
            "cap": cap,
            "possible": None,
            "room_ppm": None,
            "room_ml": None,
            "test_at": None,
            "added_ppm": None,
        }

        def recent(entry: dict[str, Any] | None) -> dict[str, Any] | None:
            if entry is None or now - datetime.fromisoformat(entry["at"]) > keeps:
                return None
            return entry

        valid = recent(self.chlorine_tests.get(TEST_VALID))
        doubtful = recent(self.chlorine_tests.get(TEST_DOUBTFUL))
        probe = probes.secondary_chlorine()
        agreed = _when(self.chlorine_probe_agreed_at)
        probe_counts = (
            probe is not None and agreed is not None and now - agreed <= keeps
        )
        # What can only close the gate.
        possible: list[float] = []
        if probe is not None:
            possible.append(probe)
        if doubtful is not None:
            possible.append(float(doubtful["value"]) + float(doubtful["added"]))
        if valid is None and not probe_counts:
            gate["possible"] = round(max(possible), 2) if possible else None
            gate["status"], gate["reason"] = STATUS_AWAITING_CHECK, GATE_NO_TEST
            return gate
        if valid is not None:
            at = datetime.fromisoformat(valid["at"])
            since_test = float(valid["value"]) + float(valid["added"])
            gate["test_at"], gate["added_ppm"] = valid["at"], round(valid["added"], 2)
            estimate = None
            if self.curve.days() >= GATE_MIN_TEST_DAYS:
                known = self.chlorine_known(now)
                if known["value"] is not None and known["source"] in (
                    SOURCE_ORP_ANCHORED,
                    SOURCE_KIT,
                ):
                    estimate = float(known["high"])
            if estimate is None:
                possible.append(since_test)
            else:
                possible.append(estimate)
                if now - at < GATE_TEST_STANDS:
                    possible.append(since_test)
        most = max(possible)
        room = cap - most
        gate["possible"], gate["room_ppm"] = round(most, 2), round(room, 2)
        per_ml = self.chlorine_ppm_per_ml(now)
        if per_ml is None:
            # A dose cannot be turned into ppm without the volume of the pool.
            gate["status"], gate["reason"] = STATUS_CHLORINE_CAP, GATE_NO_VOLUME
            gate["room_ml"] = 0.0
            return gate
        gate["room_ml"] = round(max(room, 0.0) / per_ml, 1)
        settings = self._coordinator.dosing.controller.settings[PRODUCT_CHLORINE]
        if gate["room_ml"] < settings.min_dose:
            gate["status"], gate["reason"] = STATUS_CHLORINE_CAP, GATE_CAP
        return gate

    def minimum_above_cap(self) -> float | None:
        """The least free chlorine the stabiliser asks for, when it is more
        than is ever dosed to; None when it is not. The cap stands."""
        minimum = min_free_chlorine(self.cyanuric_acid)
        if minimum <= float(self._options[CONF_CHLORINE_MAX_FREE]):
            return None
        return round(minimum, 2)

    def setpoint_free_chlorine(self, now: datetime) -> float | None:
        """Free chlorine the ORP setpoint stands for by the tests of this
        pool; None while no test places the curve or the pH is not known."""
        ph = self.ph_known(now)["value"]
        if ph is None:
            return None
        settings = self._coordinator.dosing.controller.settings[PRODUCT_CHLORINE]
        return self.curve.free_chlorine_at(settings.setpoint, ph, now, self.anchor_age)

    # --- chlorine by hand, whenever PoolWise will not dose it --------------
    def unavailable(self, product: str) -> str | None:
        """Why PoolWise will not dose a product by itself; None when it will.

        A pump that is out of service, off or in shadow, one that was blocked
        (its doses did nothing, for one), a dose the scale did not confirm,
        an empty bottle, or a day whose limit is already spent.
        """
        coordinator = self._coordinator
        dosing = coordinator.dosing
        if not dosing.configured(product):
            return "no_pump"
        if dosing.out_of_service(product):
            return "out_of_service"
        if not dosing.master:
            return "management_off"
        mode = dosing.mode(product)
        if mode != MODE_AUTO:
            return str(mode)
        if dosing.controller.states[product].blocked is not None:
            return "blocked"
        if product in self.unconfirmed_scale:
            return "unconfirmed"
        if dosing.has_bottle(product) and coordinator.bottles[product].empty:
            return "bottle"
        if dosing.statuses.get(product) == STATUS_DAILY_LIMIT:
            return "daily_limit"
        return None

    def _logged(self, product: str) -> datetime | None:
        return _when(self.manual_logged.get(product))

    def logged_at(self, product: str) -> datetime | None:
        """When a product was last added by hand, if it ever was."""
        return self._logged(product)

    def added_since(self, kind: str, at: datetime) -> bool:
        """Whether something that changes what a test measured was added later.

        ``kind`` is the pH or the free chlorine. By a pump or by hand: the
        water is then no longer the one that was tested.
        """
        if kind == PROBE_PH:
            pumped = PRODUCT_ACID
            by_hand = (PRODUCT_ACID, MANUAL_PH_INCREASER, MANUAL_ALKALINITY_INCREASER)
        else:
            pumped, by_hand = PRODUCT_CHLORINE, (PRODUCT_CHLORINE,)
        state = self._coordinator.dosing.controller.states[pumped]
        if state.active is not None:
            return True
        if state.last_end is not None and state.last_end > at:
            return True
        return any(
            logged is not None and logged > at
            for logged in (self._logged(product) for product in by_hand)
        )

    def _test(self, kind: str) -> tuple[float, datetime] | None:
        """The last water test of a kind, while it still tells the water."""
        found = self._coordinator.probes.references.get(kind)
        if found is None:
            return None
        at = datetime.fromisoformat(found["at"])
        if self.added_since(kind, at):
            return None
        return float(found["value"]), at

    def _kit_first(self) -> timedelta:
        """How long a water test comes before the probe."""
        return timedelta(hours=float(self._options[CONF_KIT_PRIORITY_HOURS]))

    def probe_blocked(self, probe: str) -> str | None:
        """Why the reading of a probe is not a value to work with; None: it is.

        A probe of low confidence: decalibrated, overdue, out of the water
        for a calibration, or with an offset for the pump that cannot be
        applied. A new probe still being validated is not one of them: it
        reads the water, and only the doses PoolWise gives by itself wait
        for its checks.
        """
        coordinator = self._coordinator
        reason = coordinator.probes.unreliable(probe)
        if reason == UNRELIABLE_VALIDATING:
            reason = None
        if reason is None and coordinator.flow_offset.problem(probe) is not None:
            reason = UNRELIABLE_LOW_CONFIDENCE
        return reason

    def _probe_value(self, product: str, now: datetime) -> dict[str, Any] | None:
        """What the probe of a product says of the water, and how it knows."""
        dosing = self._coordinator.dosing
        value = dosing.values.get(product)
        if value is not None:
            # Settled with flow, and corrected for it.
            return {"value": value, "at": now, "work": WORK_PROBE_CORRECTED}
        last = dosing.known(product)
        if last is None or now - last[1] > READING_MAX_AGE:
            return None
        at_rest = dosing.at_rest(product)
        return {
            "value": last[0],
            "at": last[1],
            # Settled with the pump stopped, or the last one there was.
            "work": WORK_PROBE_RESTING if at_rest else WORK_ESTIMATED,
        }

    def age_text(self, at: datetime, now: datetime) -> str:
        """How long ago something was measured, in words."""
        hass = self._hass
        minutes = max((now - at).total_seconds() / 60.0, 0.0)
        if minutes < 1:
            return text(hass, "age_now")
        if minutes < 90:
            return text(hass, "age_minutes", n=number(hass, minutes, 0))
        return text(hass, "age_hours", n=number(hass, minutes / 60.0, 0))

    def source_text(self, known: dict[str, Any], now: datetime) -> str:
        """Where the pH to work with comes from and how old it is, in words."""
        hass = self._hass
        work = known.get("work")
        if work is None:
            return ""
        key = f"work_{work}"
        if work == WORK_PROBE_CORRECTED and not (
            self._coordinator.flow_offset.active(PROBE_PH)
        ):
            key = "work_probe"
        source = text(hass, key)
        at = known.get("at")
        if at is None:
            return source
        return text(hass, "work_with_age", source=source, age=self.age_text(at, now))

    def added_by_hand_since(self, probe: str, at: datetime) -> bool:
        """Whether something that moves a probe was added by hand after a time."""
        products = [PRODUCT_ACID]
        if probe != "ph":
            products.append(PRODUCT_CHLORINE)  # the pH moves the ORP too
        return any(
            logged is not None and logged > at
            for logged in (self._logged(product) for product in products)
        )

    # --- readings a dose may be worked out from ----------------------------
    def ph_known(self, now: datetime | None = None) -> dict[str, Any]:
        """The pH everything by hand is worked out from, and where it is from.

        One choice for the suggestions, the suggested doses, the pH that
        holds the chlorine back and the texts:

        1. a water test of the last hours (``kit_priority_hours``), with
           nothing added since that changes the pH;
        2. the probe, corrected and settled, unless its confidence is low;
        3. an older test, for a probe with no reading or of low confidence.

        A test is never used once something was added after it. ``source``
        is the probe or the test; ``work`` says which reading of the probe
        (corrected with flow, at rest, or the last one held); ``reason``
        why there is no pH at all. The doses PoolWise gives by itself never
        come from here: see ``DosingManager.values``.
        """
        now = now or dt_util.utcnow()
        test = self._test(PROBE_PH)
        if test is not None and now - test[1] > KIT_MAX_AGE:
            test = None
        reason = self.probe_blocked(PROBE_PH)
        probe = None if reason is not None else self._probe_value(PRODUCT_ACID, now)
        recent = test is not None and now - test[1] <= self._kit_first()
        if test is not None and (
            recent
            or probe is None
            # Neither is of now: the newer of the two.
            or (probe["work"] == WORK_ESTIMATED and test[1] > probe["at"])
        ):
            return {
                "value": test[0],
                "source": SOURCE_KIT,
                "work": WORK_KIT,
                "at": test[1],
                "reason": None,
                "at_rest": False,
            }
        if probe is not None:
            return {
                "value": probe["value"],
                "source": SOURCE_PROBE,
                "work": probe["work"],
                "at": probe["at"],
                "reason": None,
                # Read with the pump stopped, once settled: no dose is given
                # from it by PoolWise, but a suggestion may say so.
                "at_rest": probe["work"] == WORK_PROBE_RESTING,
            }
        return {
            "value": None,
            "source": None,
            "work": None,
            "at": None,
            "reason": reason,
            "at_rest": False,
        }

    def ph_for_balance(self) -> float | None:
        """The pH for the Langelier index: the newest one that can be trusted.

        The probe while it reads; with the pump stopped a test entered after
        its last reading counts at once.
        """
        now = dt_util.utcnow()
        known = self.ph_known(now)
        if known["source"] == SOURCE_PROBE:
            live = self._coordinator.dosing.values.get(PRODUCT_ACID) is not None
            kit = self._coordinator.probes.kit("ph", now)
            if not live and kit is not None and kit[1] > known["at"]:
                return kit[0]
            return known["value"]
        if known["value"] is None and known["reason"] is None:
            value, _ = self.reference("ph")  # an old test is better than none
            return value
        return known["value"]

    def measures_wanted(self, now: datetime) -> dict[str, str]:
        """Probes that cannot be used and have no recent test instead: why."""
        wanted: dict[str, str] = {}
        known = self.ph_known(now)
        if known["value"] is None and known["reason"] is not None:
            wanted["ph"] = known["reason"]
        reason = self.probe_blocked(PROBE_ORP)
        if reason is not None and self.free_chlorine_now(now)[0] is None:
            wanted["orp"] = reason
        elif self._chlorine_unsure(now):
            wanted["orp"] = REASON_CHLORINE_UNSURE
        for probe in self.big_by_hand:
            wanted.setdefault(probe, CHECK_BIG_CORRECTION)
        return wanted

    def _chlorine_unsure(self, now: datetime) -> bool:
        """Whether the free chlorine guessed from the ORP may or may not
        reach the least wanted, with PoolWise not dosing it by itself: a
        test is asked for then, and no amount."""
        if self.unavailable(PRODUCT_CHLORINE) is None:
            return False
        logged = self._logged(PRODUCT_CHLORINE)
        if logged is not None and now - logged < MANUAL_SETTLE:
            return False
        info = self.chlorine_by_hand(now)
        return bool(info and info["verdict"] == VERDICT_MEASURE)

    def _big(self, probe: str, product: str, amount: float, now: datetime) -> bool:
        """Whether a dose by hand from a probe is too large to give unchecked.

        Larger than the share of the daily limit of the product that makes a
        correction a large one, with no reference of the probe newer than a
        day. It is then kept in ``big_by_hand``: the probe is checked first.
        """
        coordinator = self._coordinator
        share = float(self._options[CONF_BIG_CORRECTION_SHARE]) / 100.0
        limit = coordinator.dosing.controller.settings[product].daily_limit
        return self._waits(probe, product, amount, share * limit, now)

    def _waits(
        self, probe: str, product: str, amount: float, threshold: float, now: datetime
    ) -> bool:
        if threshold <= 0 or self._coordinator.probes.has_reference(probe, now):
            self._big_decided.pop(probe, None)
            return False
        waiting = self._big_decided.get(probe)
        if waiting is None:
            waiting = amount > threshold
        elif waiting:
            waiting = amount > threshold * (1.0 - BIG_HYSTERESIS)
        else:
            waiting = amount > threshold * (1.0 + BIG_HYSTERESIS)
        self._big_decided[probe] = waiting
        if not waiting:
            return False
        self.big_by_hand[probe] = {
            "product": product,
            "amount": amount,
            "threshold": round(threshold, 1),
        }
        return True

    def on_manual_logged(self, product: str, at: datetime | None = None) -> None:
        """Something was added by hand: its suggestion is answered."""
        now = at or dt_util.utcnow()
        self.manual_logged[product] = now.isoformat()
        self.incident = None
        # Answered: one that comes later is another suggestion.
        self._answered(NOTIFY_BY_HAND)

    def on_increaser_logged(self, at: datetime) -> None:
        """A pH increaser was added by hand: its suggestion is answered."""
        self.manual_logged[MANUAL_PH_INCREASER] = at.isoformat()
        self._answered(NOTIFY_PRODUCT)

    def _answered(self, key: str) -> None:
        notifier = self._coordinator.notifier
        notifier.async_cancel(key)
        notifier.forget(key)

    @property
    def anchor_age(self) -> timedelta:
        """How long the last test of the free chlorine is, alone, the curve."""
        return timedelta(hours=float(self._options[CONF_ORP_ANCHOR_HOURS]))

    def free_chlorine_now(
        self, now: datetime
    ) -> tuple[float | None, str | None, str | None]:
        """Free chlorine now: value, where it comes from and when measured."""
        known = self.chlorine_known(now)
        return known["value"], known["source"], known["measured_at"]

    def chlorine_known(self, now: datetime) -> dict[str, Any]:
        """Free chlorine now, with the range it may be in.

        The same order as for the pH (see ``ph_known``): a test of the last
        hours, a chlorine probe, a guess from the ORP and the pH (none with
        a very low ORP), and an older test when the ORP tells nothing. A
        test older than the last chlorine added, by a pump or by hand, no
        longer tells what the water has.

        The guess from the ORP is placed by the tests of this pool (see
        ``OrpCurve``) and comes with its lowest and its highest value.
        """
        coordinator = self._coordinator

        def known(
            value: float | None,
            source: str | None,
            at: str | None,
            low: float | None = None,
            high: float | None = None,
            anchored_at: datetime | None = None,
        ) -> dict[str, Any]:
            return {
                "value": value,
                "source": source,
                "measured_at": at,
                "low": value if low is None else low,
                "high": value if high is None else high,
                "anchored_at": anchored_at,
            }

        test = self._test(REFERENCE_FREE_CHLORINE)
        max_age = timedelta(hours=float(self._options[CONF_FREE_CHLORINE_MAX_AGE]))
        if test is not None and now - test[1] > max_age:
            test = None
        if test is not None and now - test[1] <= self._kit_first():
            return known(test[0], SOURCE_KIT, test[1].isoformat())
        probe = coordinator.probes.secondary_chlorine()
        if probe is not None:
            return known(probe, SOURCE_PROBE, now.isoformat())
        orp = self.orp_known(now)
        if orp is not None:
            if orp < float(self._options[CONF_ZERO_CHLORINE_ORP]):
                return known(0.0, SOURCE_ORP_VERY_LOW, None)
            estimate = self.curve.estimate(
                orp,
                self.ph_known(now)["value"],
                now,
                float(self._options[CONF_KIT_CHLORINE_UNCERTAINTY]),
                self.anchor_age,
            )
            return known(
                estimate.value,
                estimate.source,
                None,
                estimate.low,
                estimate.high,
                estimate.anchored_at,
            )
        if test is not None:
            # An older test, with no ORP to tell the chlorine from.
            return known(test[0], SOURCE_KIT, test[1].isoformat())
        return known(None, None, None)

    def orp_known(self, now: datetime) -> float | None:
        """The ORP a dose may be worked out from: none of an untrusted probe."""
        if self.probe_blocked(PROBE_ORP) is not None:
            return None
        return self.reading(PRODUCT_CHLORINE, now)

    def chlorine_by_hand(self, now: datetime | None = None) -> dict[str, Any] | None:
        """Chlorine the pool is short of and what it is in each product.

        None while the volume of the pool is not known, or with neither a
        test of the free chlorine nor an ORP to guess it from.
        """
        now = now or dt_util.utcnow()
        coordinator = self._coordinator
        options = self._options
        volume = self._volume()
        if not volume:
            return None
        known = self.chlorine_known(now)
        current, source = known["value"], known["source"]
        measured_at = known["measured_at"]
        if current is None or source is None:
            return None
        cya, limit = self.cyanuric_acid, float(options[CONF_CYA_LIMIT])
        minimum = min_free_chlorine(cya)
        target = max(float(options[CONF_FREE_CHLORINE_TARGET]), minimum)
        settings = coordinator.dosing.controller.settings[PRODUCT_CHLORINE]
        orp = self.orp_known(now)
        orp_low = orp is not None and orp < settings.band_low
        ph = self.ph_known(now)
        verdict: str | None = None
        if source == SOURCE_ORP_ANCHORED:
            # A curve placed by the tests of this pool has a range, and the
            # range decides: with even its lowest value at the least free
            # chlorine wanted nothing is asked for, however low the ORP
            # reads; with even its highest value short of it the amount is
            # worked out from that highest value, not to overshoot; with
            # the least in between, a test is asked for and no amount.
            if known["low"] >= minimum:
                verdict = VERDICT_ENOUGH
            elif known["high"] < minimum:
                verdict = VERDICT_SHORT
            else:
                verdict = VERDICT_MEASURE
            need = chlorine_need(volume, target, known["high"], source)
            needed = verdict == VERDICT_SHORT
        else:
            need = chlorine_need(volume, target, current, source, orp_low)
            # A test (or a chlorine probe) says what the water has: with it
            # in range nothing is asked for, whatever the ORP reads.
            needed = orp_low if need.estimated else current < minimum
        product = coordinator.learning.chlorine_product(now)
        per_unit = product.grams_per_unit(coordinator.chlorine_ageing())
        amount = measure(need.grams / per_unit) if per_unit > 0 else 0.0
        why = (verdict, source, product.unit, product.chlorine_type)
        amount = self._steady("chlorine", amount, why)
        granular_type = str(options[CONF_GRANULAR_TYPE])
        granular = None
        if allowed(granular_type, cya, limit):
            granular = measure(
                grams_for(
                    volume,
                    need.rise,
                    granular_type,
                    options.get(CONF_GRANULAR_CONCENTRATION),
                )
            )
            granular = self._steady("granular", granular, (*why, granular_type))
        tablets = None
        stabilised = allowed(self.tablets.product_type, cya, limit)
        trichlor_ph = self.trichlor_held(now)
        if stabilised and trichlor_ph is None:
            tablets = self.tablets.tablets_for(
                volume, max(target, DEFAULT_DAILY_DEMAND)
            )
        return {
            "needed": need.rise > 0 and needed,
            "volume_m3": round(volume, 1),
            "orp": orp,
            "ph": ph["value"],
            "ph_source": ph["source"],
            "target": round(target, 2),
            "minimum": round(minimum, 2),
            "current": round(current, 2),
            "low": round(known["low"], 2),
            "high": round(known["high"], 2),
            "verdict": verdict,
            "anchored_at": known["anchored_at"].isoformat()
            if known["anchored_at"]
            else None,
            "source": source,
            "estimated": need.estimated,
            "measured_at": measured_at,
            "rise": round(need.rise, 2),
            "grams": round(need.grams, 1),
            "amount": amount,
            "unit": product.unit,
            "dry": product.dry,
            "chlorine_type": product.chlorine_type,
            "concentration": product.strength,
            "granular_g": granular,
            "granular_type": granular_type,
            "tablets": tablets,
            "tablet_type": self.tablets.product_type,
            "stabilised_excluded": granular is None or not stabilised,
            "trichlor_held_ph": trichlor_ph,
            "cyanuric_acid": cya,
            "cya_limit": limit,
        }

    def _chlorine_source(self, info: dict[str, Any], now: datetime) -> str:
        """Where the free chlorine comes from; a test with its age."""
        if info["source"] == SOURCE_ORP_ANCHORED and info.get("anchored_at"):
            at = dt_util.as_local(datetime.fromisoformat(info["anchored_at"]))
            return text(
                self._hass,
                "byhand_source_orp_anchored",
                date=f"{at.day}/{at.month}",
                low=number(self._hass, info["low"], 1),
                high=number(self._hass, info["high"], 1),
            )
        source = text(self._hass, f"byhand_source_{info['source']}")
        if info["source"] != SOURCE_KIT or not info.get("measured_at"):
            return source
        at = datetime.fromisoformat(info["measured_at"])
        return text(
            self._hass, "work_with_age", source=source, age=self.age_text(at, now)
        )

    def _why(self, product: str, reason: str) -> str:
        hass = self._hass
        return text(
            hass, f"byhand_why_{reason}", product=text(hass, f"product_{product}")
        )

    def _acid_by_hand(self, now: datetime) -> dict[str, Any] | None:
        """The pH is above its range and no pump will lower it: acid by hand."""
        coordinator = self._coordinator
        known = self.ph_known(now)
        ph = known["value"]
        settings = coordinator.dosing.controller.settings[PRODUCT_ACID]
        if ph is None or ph <= settings.band_high:
            return None
        reason = self.unavailable(PRODUCT_ACID)
        logged = self._logged(PRODUCT_ACID)
        if reason is None or (logged is not None and now - logged < MANUAL_SETTLE):
            return None
        suggested = coordinator.suggested_acid()
        if not suggested["value"]:
            return None
        return {
            "kind": ADVICE_ACID,
            "product": PRODUCT_ACID,
            "product_type": suggested["acid_type"],
            "reason": reason,
            "amount": suggested["value"],
            "add_now": suggested["add_now"],
            "unit": suggested["unit"],
            "ph": ph,
            "ph_source": known["source"],
            "ph_work": known["work"],
            "ph_source_text": self.source_text(known, now),
        }

    def _measure_suggestions(
        self, now: datetime, only: tuple[str, ...] | None = None
    ) -> list[dict[str, Any]]:
        """Measure with the kit: a probe is not trusted and no test stands in.

        Never an amount: no dose is worked out from such a probe. The same
        for a large dose from a probe with no reference of the last day.
        """
        hass = self._hass
        entries: list[dict[str, Any]] = []
        for probe, reason in self.measures_wanted(now).items():
            if only is not None and probe not in only:
                continue
            name = text(hass, f"probe_{probe}")
            sentence = text(
                hass,
                f"byhand_measure_{probe}",
                probe=name,
                why=text(hass, f"byhand_probe_{reason}", probe=name),
            )
            entries.append(
                {
                    "kind": ADVICE_MEASURE,
                    "product": PROBE_PRODUCT[probe],
                    "product_type": None,
                    "probe": probe,
                    "reason": reason,
                    "amount": None,
                    "unit": None,
                    "text": sentence,
                    "steps": [
                        sentence,
                        text(
                            hass,
                            "byhand_then_amount"
                            if reason in (CHECK_BIG_CORRECTION, REASON_CHLORINE_UNSURE)
                            else "byhand_recalibrate",
                            probe=name,
                        ),
                    ],
                }
            )
        return entries

    def _chlorine_suggestions(self, now: datetime) -> list[dict[str, Any]]:
        """What to do by hand: doses from what can be trusted, else measure."""
        doses = self._dose_suggestions(now)
        measures = self._measure_suggestions(now)
        if not measures:
            return doses
        steps = [step for entry in measures for step in entry["steps"]]
        if not self.advice:
            self.advice = {
                "state": ADVICE_MEASURE,
                "headline": measures[0]["text"],
                "amount": None,
                "unit": None,
                "steps": steps,
                "probes": [],
            }
        else:
            self.advice["steps"] = [*steps, *self.advice["steps"]]
        return [*measures, *doses]

    def _dose_suggestions(self, now: datetime) -> list[dict[str, Any]]:
        """Chlorine by hand while the pool needs it and PoolWise will not dose it."""
        hass = self._hass
        self.advice = {}
        info = self.chlorine_by_hand(now)
        reason = self.unavailable(PRODUCT_CHLORINE)
        logged = self._logged(PRODUCT_CHLORINE)
        settled = logged is None or now - logged >= MANUAL_SETTLE
        wanted = bool(info and info["needed"] and reason is not None and settled)
        acid = self._acid_by_hand(now)
        # A large dose worked out from a probe alone waits for a reference:
        # a wrong reading would mean a lot of product poured by hand.
        self.big_by_hand = {}
        if (
            wanted
            and info is not None
            and info["estimated"]
            and self._big(PROBE_ORP, PRODUCT_CHLORINE, info["amount"], now)
        ):
            wanted = False
        if (
            acid is not None
            and acid["ph_source"] == SOURCE_PROBE
            and self._big(PROBE_PH, PRODUCT_ACID, acid["amount"], now)
        ):
            acid = None
        if acid is not None and not wanted and acid["reason"] not in ACID_FAULTS:
            acid = None  # acid alone only for a pump that failed
        if not wanted and acid is None:
            return []

        def figure(value: float, decimals: int = 0) -> str:
            return number(hass, value, decimals)

        entries: list[dict[str, Any]] = []
        steps: list[str] = []
        safety = [text(hass, "byhand_how"), text(hass, "byhand_apart")]
        if acid is not None:
            sentence = text(
                hass,
                "byhand_ph_acid" if wanted else "byhand_acid_only",
                ph=figure(acid["ph"], 2),
                source=acid["ph_source_text"],
                amount=figure(acid["amount"]),
                unit=acid["unit"],
                why=self._why(PRODUCT_ACID, acid["reason"]),
            )
            steps.append(sentence)
            entries.append(
                {
                    **acid,
                    "text": sentence,
                    "steps": [sentence, text(hass, "acid_safety_note")],
                }
            )
        if not wanted or info is None or reason is None:
            self.advice = {
                "state": ADVICE_ACID,
                "headline": steps[0],
                "amount": acid["amount"] if acid else None,
                "unit": acid["unit"] if acid else None,
                "steps": [*steps, *safety, text(hass, "byhand_log")],
                "probes": ["ph"] if acid and acid["ph_source"] == SOURCE_PROBE else [],
            }
            return entries
        ph = info["ph"]
        acid_settings = self._coordinator.dosing.controller.settings[PRODUCT_ACID]
        if acid is None and ph is not None and ph > acid_settings.band_high:
            steps.append(text(hass, "byhand_ph_wait", ph=figure(ph, 2)))
        name = text(hass, f"chlorine_{info['chlorine_type']}")
        kind = ADVICE_GRANULAR if info["dry"] else ADVICE_LIQUID
        placeholders = {
            "amount": figure(info["amount"]),
            "unit": info["unit"],
            "product": name,
            "strength": figure(info["concentration"], 1),
            "why": self._why(PRODUCT_CHLORINE, reason),
        }
        headline = text(hass, "byhand_headline", **placeholders)
        basis = text(
            hass,
            "byhand_basis",
            current=figure(info["current"], 1),
            source=self._chlorine_source(info, now),
            target=figure(info["target"], 1),
            rise=figure(info["rise"], 1),
            grams=figure(info["grams"]),
            volume=figure(info["volume_m3"], 1),
        )
        steps.append(
            text(
                hass,
                "byhand_step_chlorine_after_acid" if acid else "byhand_step_chlorine",
                **placeholders,
            )
        )
        swim = text(hass, "byhand_swim")
        entries.append(
            {
                "kind": kind,
                "product": PRODUCT_CHLORINE,
                "product_type": info["chlorine_type"],
                "reason": reason,
                "amount": info["amount"],
                "unit": info["unit"],
                "text": f"{headline} {basis}",
                "steps": [*safety, swim],
            }
        )
        if info["granular_g"] and not (
            info["dry"] and info["granular_type"] == info["chlorine_type"]
        ):
            sentence = text(
                hass,
                "byhand_alt_granular",
                grams=figure(info["granular_g"]),
                product=text(hass, f"chlorine_{info['granular_type']}"),
            )
            steps.append(sentence)
            entries.append(
                {
                    "kind": ADVICE_GRANULAR,
                    "product": MANUAL_GRANULAR,
                    "product_type": info["granular_type"],
                    "reason": reason,
                    "amount": info["granular_g"],
                    "unit": "g",
                    "text": sentence,
                    "steps": [*safety, swim],
                }
            )
        if info["tablets"] and not self.floater.active(now):
            sentence = text(
                hass,
                "byhand_alt_tablets"
                if info["tablets"] > 1
                else "byhand_alt_tablets_one",
                count=info["tablets"],
                product=text(hass, f"chlorine_{info['tablet_type']}"),
            )
            steps.append(sentence)
            entries.append(
                {
                    "kind": ADVICE_TABLETS,
                    "product": MANUAL_TABLETS,
                    "product_type": info["tablet_type"],
                    "reason": reason,
                    "amount": info["tablets"],
                    "unit": "tablets",
                    "text": sentence,
                    "steps": [sentence],
                }
            )
        if info["trichlor_held_ph"] is not None and not self.floater.active(now):
            steps.append(
                text(
                    hass,
                    "byhand_no_trichlor",
                    ph=number(hass, info["trichlor_held_ph"], 2),
                )
            )
        if info["stabilised_excluded"]:
            steps.append(
                text(
                    hass,
                    "byhand_no_stabilised",
                    cya=figure(info["cyanuric_acid"] or 0.0),
                    limit=figure(info["cya_limit"]),
                )
            )
        self.advice = {
            "state": ADVICE_ACID_THEN_CHLORINE if acid else kind,
            "reason": reason,
            "headline": headline,
            "basis": basis,
            "amount": info["amount"],
            "unit": info["unit"],
            "steps": [*steps, *safety, swim, text(hass, "byhand_log")],
            "probes": [
                probe
                for probe, used in (
                    (
                        "ph",
                        SOURCE_PROBE
                        in (info["ph_source"], acid["ph_source"] if acid else None),
                    ),
                    ("orp", info["estimated"]),
                )
                if used
            ],
        }
        return entries

    def _withdraw(self, now: datetime) -> None:
        """A dose was suggested from a probe whose confidence is now low.

        Not a new probe still being validated: it was read for the dose in
        the first place. Said once for a suggestion that was really sent,
        after the same wait as a suggestion, and not at all if the same
        suggestion is back by then.
        """
        incident = self.incident
        if incident is None or incident.get("kind", ADVICE_DOSE) != ADVICE_DOSE:
            return
        lost = [p for p in incident.get("probes", PROBES) if self.probe_blocked(p)]
        if not lost:
            return
        self.incident = None
        hass = self._hass
        notifier = self._coordinator.notifier
        # Delivered under this incident, or the same suggestion delivered
        # before it (then not said again, but still in the user's hands).
        told = incident.get("notified_at") or notifier.sent(NOTIFY_BY_HAND)
        if not told or not incident.get("amount"):
            # Nothing with an amount reached the user: nothing to take back.
            notifier.async_cancel(NOTIFY_BY_HAND)
            return
        self._withdrawn = (str(incident.get("sent_reason")), incident.get("amount"))

        probe = text(hass, f"probe_{lost[0]}")
        hass.async_create_task(
            notifier.async_send(
                NOTIFY_WITHDRAWN,
                text(hass, "manual_withdrawn_title", probe=probe),
                text(hass, "manual_withdrawn", probe=probe),
                reason=str(incident.get("opened_at")),
                stable=True,
                # Taken back: the same suggestion, if it comes again, is new.
                forgets=NOTIFY_BY_HAND,
            )
        )

    def _update_incident(self, now: datetime) -> None:
        """Say a suggestion once, and remind of it while it stands."""
        advice = self.advice
        self._withdraw(now)
        incident = self.incident
        kind = ADVICE_DOSE
        if advice and advice["state"] == ADVICE_MEASURE:
            kind = ADVICE_MEASURE
        if incident is not None and advice and incident.get("kind", kind) != kind:
            incident = self.incident = None  # another matter: said anew
        notifier = self._coordinator.notifier
        if not advice:
            cancelled = notifier.async_cancel(NOTIFY_BY_HAND)
            if incident is None:
                return
            if cancelled:
                # Gone before it was said: it is said if it comes back.
                incident.pop("attempted_at", None)
            cleared = _when(incident.get("cleared_at"))
            if cleared is None:
                incident["cleared_at"] = now.isoformat()
            elif now - cleared >= SUGGESTION_CLEAR:
                self.incident = None
            return
        title = "manual_acid_title"
        if advice["state"] != ADVICE_ACID:
            title = "manual_chlorine_title"
        if incident is None:
            incident = self.incident = {"opened_at": now.isoformat(), "reminders": 0}
        else:
            incident.pop("cleared_at", None)
        incident["kind"] = kind
        incident["probes"] = list(advice.get("probes", []))
        if kind == ADVICE_MEASURE:
            # The notice of the probe already says to measure with the kit,
            # and its reminders do the rest. A dose still held back is not said.
            notifier.async_cancel(NOTIFY_BY_HAND)
            return
        reason = f"{advice['state']}:{advice.get('reason')}"
        amount = advice.get("amount")
        withdrawn, self._withdrawn = self._withdrawn, None
        if (
            withdrawn is not None
            and withdrawn[0] == reason
            and not _far(withdrawn[1], amount)
        ):
            # The same suggestion is back before its withdrawal was said:
            # nothing changed for the user, nothing is said.
            notifier.async_cancel(NOTIFY_WITHDRAWN)
        incident["amount"] = amount
        notified = _when(incident.get("notified_at"))
        # A notice on its way, or one that ended as a persistent notification
        # because the notify action never worked, is not sent again until the
        # reminder is due.
        last = max(
            (at for at in (notified, _when(incident.get("attempted_at"))) if at),
            default=None,
        )
        changed = incident.get("sent_reason") != reason or _far(
            incident.get("sent_amount"), amount
        )
        reminder = notifier.settings.reminder
        due = last is None or (reminder > timedelta(0) and now - last >= reminder)
        if not due and not changed:
            return
        incident["sent_reason"], incident["sent_amount"] = reason, amount
        if notified is not None and not changed:
            incident["reminders"] = int(incident.get("reminders", 0)) + 1
            title = "manual_reminder_title"
        incident["attempted_at"] = now.isoformat()
        hass = self._hass
        lines = [advice["headline"]]
        if advice.get("basis"):
            lines.append(advice["basis"])
        lines.extend(
            f"{index}. {step}" for index, step in enumerate(advice["steps"], start=1)
        )

        def _sent() -> None:
            # Only a notice that was really delivered counts as notified.
            if self.incident is not incident:
                return
            incident["notified_at"] = dt_util.utcnow().isoformat()
            self._coordinator.async_notice_delivered()

        hass.async_create_task(
            notifier.async_send(
                NOTIFY_BY_HAND,
                text(hass, title),
                "\n".join(lines),
                on_sent=_sent,
                reason=reason,
                amount=amount,
                stable=True,
            )
        )

    def suggestion_attributes(self) -> dict[str, Any]:
        """The suggestions, the steps in order and the notice that is open."""
        advice = self.advice
        incident = self.incident or {}
        return {
            "suggestions": list(self.suggestions),
            "headline": advice.get("headline"),
            "amount": advice.get("amount"),
            "unit": advice.get("unit"),
            "steps": list(advice.get("steps", [])),
            "cost_eur": advice.get("cost_eur"),
            "cheapest": advice.get("cheapest"),
            "currency": self._coordinator.cost.currency,
            "since": incident.get("opened_at"),
            "notified_at": incident.get("notified_at"),
        }

    def suggestion_state(self) -> str | None:
        """What the suggestion is about; None with nothing to add."""
        if self.advice:
            return str(self.advice["state"])
        return self.suggestions[0]["kind"] if self.suggestions else None

    def _price_suggestions(self) -> None:
        """What every suggestion costs, and the cheapest way to add chlorine.

        The liquid and the granular chlorine of a suggestion raise the free
        chlorine by the same amount: with their prices the cheapest is
        marked, in the attributes and in the steps. The tablets that follow
        keep the chlorine up afterwards, so they have their cost but are not
        compared. Without prices nothing changes.
        """
        hass = self._hass
        cost = self._coordinator.cost
        currency = cost.currency
        costs: dict[int, float | None] = {}
        for index, entry in enumerate(self.suggestions):
            product, amount = entry.get("product"), entry.get("amount")
            price = cost.of(product, amount) if product and amount else None
            entry["cost_eur"] = price
            entry["cheapest"] = False
            if (
                price is not None
                and entry["kind"] in (ADVICE_LIQUID, ADVICE_GRANULAR)
                and entry.get("reason") != "shock"
                and bool(self.advice)
            ):
                costs[index] = price
        if self.advice:
            self.advice["cost_eur"] = next(
                (
                    entry["cost_eur"]
                    for entry in self.suggestions
                    if entry.get("amount") is not None
                    and entry.get("amount") == self.advice.get("amount")
                    and entry.get("unit") == self.advice.get("unit")
                ),
                None,
            )
        if len(costs) < 2:
            return
        best = min(costs, key=lambda index: costs[index])
        entry = self.suggestions[best]
        entry["cheapest"] = True
        product_type = entry.get("product_type")
        sentence = text(
            hass,
            "byhand_cheapest",
            amount=number(hass, float(entry["amount"]), 0),
            unit=entry["unit"],
            product=text(hass, f"chlorine_{product_type}"),
            cost=number(hass, float(costs[best] or 0.0), 2),
            currency=currency,
            others=", ".join(
                text(
                    hass,
                    "byhand_cost_other",
                    product=text(
                        hass, f"chlorine_{self.suggestions[index].get('product_type')}"
                    ),
                    cost=number(hass, float(costs[index] or 0.0), 2),
                    currency=currency,
                )
                for index in costs
                if index != best
            ),
        )
        self.advice["cheapest"] = {
            "kind": entry["kind"],
            "product": entry["product"],
            "product_type": product_type,
            "amount": entry["amount"],
            "unit": entry["unit"],
            "cost_eur": costs[best],
            "text": sentence,
        }
        if self.advice.get("steps"):
            self.advice["steps"] = [*self.advice["steps"], sentence]

    def refresh_suggestions(self, now: datetime) -> None:
        """Work the suggestions out again, from the readings of this moment."""
        self._update_suggestions(now)

    def _inputs(self) -> tuple[Any, ...]:
        """What a suggestion is worked out from, besides the readings.

        A test, something added by hand or by a pump, a calibration, a mode,
        the pump: when one of them changes, the suggestions are worked out
        again whatever the probes are doing.
        """
        coordinator = self._coordinator
        dosing = coordinator.dosing
        probes = coordinator.probes
        return (
            tuple(sorted(self.manual_logged.items())),
            len(self.alkalinity_added),
            # What only the clock changes: a test that gets old, the day
            # after a batch.
            tuple(
                self.alkalinity_status(dt_util.utcnow())[key]
                for key in ("state", "reason")
            ),
            tuple(
                sorted(
                    (kind, entry.get("at"), entry.get("value"))
                    for kind, entry in probes.references.items()
                )
            ),
            tuple((probe, probes.lifecycle[probe].last_check_at()) for probe in PROBES),
            tuple(
                (
                    probe,
                    (probes.health[probe].calibrations or [{}])[-1].get("at"),
                    probes.unreliable(probe),
                )
                for probe in PROBES
            ),
            tuple(
                (
                    product,
                    dosing.controller.states[product].last_end,
                    self.unavailable(product),
                )
                for product in (PRODUCT_ACID, PRODUCT_CHLORINE)
            ),
            coordinator.pump_running,
        )

    def _settling(self) -> bool:
        """Whether a probe reads, but only has a value held from before.

        After a start or a stop, until its reading settles. A probe that
        gives no reading at all is not settling: there is nothing to wait for.
        """
        offsets = self._coordinator.flow_offset
        for probe in PROBES:
            estimate = offsets.estimate(probe)
            if (
                estimate is not None
                and estimate.estimated
                and estimate.raw is not None
                and estimate.phase in SETTLING_PHASES
            ):
                return True
        return False

    def _steady(self, key: str, amount: float, why: Any) -> float:
        """An amount to show: the one shown before unless it really changed.

        A reading that moves by a hair moves the amount by one step of the
        measuring jug, back and forth. The amount shown stays until the new
        one differs by ``STEADY_SHARE`` or what it is for changes.
        """
        shown = self._shown.get(key)
        if (
            shown is not None
            and shown[1] == why
            and shown[0] > 0
            and amount > 0
            and abs(amount - shown[0]) < STEADY_SHARE * shown[0]
        ):
            return shown[0]
        self._shown[key] = (amount, why)
        return amount

    def trichlor_held(self, now: datetime) -> float | None:
        """The pH that keeps trichlor tablets out of the water; None: none.

        Trichlor is acid: with the pH already below its range it is not
        proposed, not even to keep the chlorine up.
        """
        if self.tablets.product_type != "trichlor":
            return None
        ph = self.ph_known(now)["value"]
        settings = self._coordinator.dosing.controller.settings[PRODUCT_ACID]
        if ph is None or ph >= settings.band_low:
            return None
        return float(ph)

    def _update_suggestions(self, now: datetime) -> None:
        """What to add by hand, with the amount.

        While a probe is settling after a start or a stop its value is one
        held from before: what was published stands, rather than being
        worked out again from it, until something it depends on changes.
        """
        self._note_ph(now)
        inputs = self._inputs()
        if (
            self._suggested_from is not None
            and inputs == self._suggested_from
            and self._settling()
        ):
            self._update_incident(now)
            return
        self._suggested_from = inputs
        chlorine = self._chlorine_suggestions(now)
        # A measure already asked for with the doses is not asked for twice.
        self.suggestions_measures = [s for s in chlorine if s["kind"] == ADVICE_MEASURE]
        others = self._others(now)
        if any(
            s["product"] == PRODUCT_CHLORINE and s["kind"] != ADVICE_MEASURE
            for s in chlorine
        ):
            # The chlorine suggestion already says what to do with tablets.
            others = [
                s
                for s in others
                if s["reason"] in ("shock", "ph_low", CHECK_BIG_CORRECTION)
                or s["kind"] in (ADVICE_ALKALINITY_UP, ADVICE_MEASURE_ALKALINITY)
                or s["kind"] == ADVICE_MEASURE
            ]
        self.suggestions = [*chlorine, *others]
        self._price_suggestions()
        self._update_incident(now)
        token = "|".join(f"{s['kind']}:{s['reason']}" for s in others) or None
        notifier = self._coordinator.notifier
        if token is None:
            # Gone before it was said: nothing is sent.
            notifier.async_cancel(NOTIFY_PRODUCT)
        amounts = [s["amount"] for s in others if s.get("amount")]
        amount = float(sum(amounts)) if amounts else None
        # Something else, another amount, or its reminder is due.
        if self._once("suggestions", token) or (
            token is not None and notifier.wants(NOTIFY_PRODUCT, token, amount)
        ):
            hass = self._hass
            suggestion = " ".join(s["text"] for s in others)
            hass.async_create_task(
                notifier.async_send(
                    NOTIFY_PRODUCT,
                    text(hass, "manual_suggestion_title", suggestion=suggestion),
                    text(hass, "manual_suggestion", suggestion=suggestion),
                    reason=token,
                    amount=amount,
                    stable=True,
                )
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
        if coordinator.probes.unreliable("orp") is not None:
            # No shock is started on an ORP probe that is not trusted.
            self._low_orp_since = None
        elif orp is not None:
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
            "estimated_cost": self.shock_cost(),
        }

    def shock_cost(self) -> float | None:
        """What a shock costs in chlorine: the one under way, else one now."""
        volume = self.shock.get("total_ml") or self.shock_volume(dt_util.utcnow())
        return self._coordinator.cost.of(PRODUCT_CHLORINE, volume)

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
        if link.safety is not None and link.safety not in OWN_SAFETY_WORDS:
            no_power = (self.stop_notice or {}).get("detail") == STOP_NO_POWER
            sentences.append(
                text(
                    hass,
                    "explain_safety_no_power" if no_power else "explain_safety_stop",
                )
            )
        if self.frost_active:
            sentences.append(text(hass, "explain_frost"))
        if self.shock_state != SHOCK_IDLE:
            sentences.append(text(hass, f"explain_shock_{self.shock_state}"))
            cost = self.shock_cost()
            if cost is not None and self.shock.get("cause") != "granular":
                sentences.append(
                    text(
                        hass,
                        "explain_shock_cost",
                        cost=number(hass, cost, 2),
                        currency=self._coordinator.cost.currency,
                    )
                )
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
