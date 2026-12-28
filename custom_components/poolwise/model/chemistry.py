"""Closed-loop dosing of acid (pH) and chlorine (ORP).

The controller is a pure state machine: it is told what the probes read, what
the peristaltic pumps do and how much they dosed, and it answers with a status
per product and, in automatic mode, with the doses to give. It never talks to
Home Assistant; the pump interlock lives in ``dosing.py`` and has priority
over anything decided here.

The loop: dose, wait for the water to mix, measure again, work out the real
response (pH per mL of acid, mV per mL of chlorine) and size the next dose
from it and from the distance to the setpoint.
"""

from __future__ import annotations

from collections import deque
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
import math
from statistics import median
from typing import Any

ORIGIN_AUTO = "poolwise_auto"  # asked for by the automatic loop
ORIGIN_MANUAL = "poolwise_manual"  # asked for through the dose action
ORIGIN_EXTERNAL = "external"  # started on the controller or by something else
ORIGIN_LOGGED = "manual_log"  # poured by hand and logged
ORIGINS = [ORIGIN_AUTO, ORIGIN_MANUAL, ORIGIN_EXTERNAL, ORIGIN_LOGGED]

PRODUCT_ACID = "acid"
PRODUCT_CHLORINE = "chlorine"
PRODUCTS = (PRODUCT_ACID, PRODUCT_CHLORINE)  # pH first

MODE_OFF = "off"
MODE_SHADOW = "shadow"
MODE_AUTO = "auto"
MODES = [MODE_OFF, MODE_SHADOW, MODE_AUTO]

STATUS_OFF = "off"
STATUS_MANAGEMENT_OFF = "management_off"
STATUS_NOT_CONFIGURED = "not_configured"
STATUS_PUMP_OFF = "pump_off"
STATUS_WAITING_FLOW = "waiting_flow"
# With flow for long enough, but the reading still drifts after the start.
STATUS_READING_SETTLING = "reading_settling"
STATUS_NO_READING = "no_reading"
STATUS_STALE_READING = "stale_reading"
STATUS_OUT_OF_RANGE = "out_of_range"
STATUS_VERIFYING = "verifying"
STATUS_DOSING = "dosing"
STATUS_MIXING = "mixing"
STATUS_BLOCKED = "blocked"
STATUS_IN_RANGE = "in_range"
STATUS_CANNOT_CORRECT = "cannot_correct"
STATUS_PH_FIRST = "ph_first"
STATUS_PH_TOO_HIGH = "ph_too_high"
STATUS_LOW_CONFIDENCE = "low_confidence"
STATUS_BOTTLE_EMPTY = "bottle_empty"
STATUS_WAITING_OTHER = "waiting_other"
STATUS_DAILY_LIMIT = "daily_limit"
STATUS_WOULD_DOSE = "would_dose"
STATUS_DOSE_REQUESTED = "dose_requested"
STATUS_RETRY_WAIT = "retry_wait"
# With the pump in the hands of an energy coordinator.
STATUS_WAITING_HOLD = "waiting_hold"  # asked for the pump not to be stopped
STATUS_HOLD_REJECTED = "hold_rejected"  # the coordinator did not grant it
STATUS_STOP_SOON = "stop_soon"  # the pump stops before the dose would end
STATUS_WAITING_EVENING = "waiting_evening"  # chlorine kept for the evening
STATUS_SCALE_UNCONFIRMED = "scale_unconfirmed"  # the weight did not drop
STATUS_SAFETY_STOP = "safety_stop"
# A large correction waits for a check of the probe against a reference.
STATUS_AWAITING_CHECK = "awaiting_check"
# The water may already have as much free chlorine as is ever dosed to.
STATUS_CHLORINE_CAP = "chlorine_cap"
STATUS_RAIN_PAUSE = "rain_pause"  # it rains hard: the readings are passing ones
STATUS_CLEANING = "cleaning"  # the pool is being vacuumed or the filter washed

STATUSES = [
    STATUS_OFF,
    STATUS_MANAGEMENT_OFF,
    STATUS_NOT_CONFIGURED,
    STATUS_PUMP_OFF,
    STATUS_WAITING_FLOW,
    STATUS_READING_SETTLING,
    STATUS_NO_READING,
    STATUS_STALE_READING,
    STATUS_OUT_OF_RANGE,
    STATUS_VERIFYING,
    STATUS_DOSING,
    STATUS_MIXING,
    STATUS_BLOCKED,
    STATUS_IN_RANGE,
    STATUS_CANNOT_CORRECT,
    STATUS_PH_FIRST,
    STATUS_PH_TOO_HIGH,
    STATUS_LOW_CONFIDENCE,
    STATUS_BOTTLE_EMPTY,
    STATUS_WAITING_OTHER,
    STATUS_DAILY_LIMIT,
    STATUS_WOULD_DOSE,
    STATUS_DOSE_REQUESTED,
    STATUS_RETRY_WAIT,
    STATUS_WAITING_HOLD,
    STATUS_HOLD_REJECTED,
    STATUS_STOP_SOON,
    STATUS_WAITING_EVENING,
    STATUS_SCALE_UNCONFIRMED,
    STATUS_SAFETY_STOP,
    STATUS_AWAITING_CHECK,
    STATUS_CHLORINE_CAP,
    STATUS_RAIN_PAUSE,
    STATUS_CLEANING,
]

# Statuses in which the product is waiting for water to flow to go on.
NEEDS_FLOW_STATUSES = {STATUS_PUMP_OFF, STATUS_WAITING_FLOW}
# Statuses during which a dose that ended may be waiting to be checked.
MIXING_STATUSES = {
    STATUS_MIXING,
    STATUS_PUMP_OFF,
    STATUS_WAITING_FLOW,
    STATUS_READING_SETTLING,
}
# Fewest readings, and share of the window they must span, to tell whether
# a reading still drifts after a pump start.
SETTLE_MIN_SAMPLES = 4
SETTLE_SPAN = 0.8

BLOCK_NO_EFFECT = "no_effect"
BLOCK_REVERSED = "reversed"
BLOCK_NOT_STARTED = "not_started"
BLOCK_REASONS = [BLOCK_NO_EFFECT, BLOCK_REVERSED, BLOCK_NOT_STARTED]

ASSESSMENT_EFFECTIVE = "effective"
ASSESSMENT_NO_EFFECT = "no_effect"
ASSESSMENT_REVERSED = "reversed"
ASSESSMENT_INCONCLUSIVE = "inconclusive"

CONFIDENCE_HIGH = "high"
CONFIDENCE_MEDIUM = "medium"
CONFIDENCE_LOW = "low"

LOW_CONFIDENCE_STOP = "stop"
LOW_CONFIDENCE_MINIMUM = "minimum"

DECISIONS_KEPT = 60
DOSES_KEPT = 400  # doses remembered for the charts
# The response to a dose is the difference between two stable plateaus of
# the reading, not between two single points.
PLATEAU_MINUTES = 5.0  # readings a plateau is the median of
PLATEAU_KEPT_MINUTES = 10.0
PLATEAU_TIMEOUT_MINUTES = 15.0  # longest wait for the reading to settle
PLATEAU_TOLERANCE = 2.0  # spread of a plateau, in times the smallest effect
MAX_EVALUATION_GAP = 600.0  # s; a longer gap is Home Assistant stopped
RESPONSES_KEPT = 12
MIN_RESPONSES = 2  # samples before the learned response sizes the doses
NO_EFFECT_LIMIT = 2  # doses in a row without effect that block the product
NO_EFFECT_LIMIT_SCALE = 1  # the same when a scale says nothing left the bottle
# Doses in a row that moved nothing, with no scale seeing the liquid leave
# the bottle, from which the pump is taken for one that lost its prime.
UNPRIMED_DOSES = 2
FAILED_START_LIMIT = 3  # doses in a row that never started
RETRY_MINUTES = 10.0  # wait after a dose that did not start

# Reference conditions the chlorine response is normalised to.
REFERENCE_PH = 7.4
REFERENCE_TEMPERATURE = 25.0


def hocl_fraction(ph: float, temperature: float = REFERENCE_TEMPERATURE) -> float:
    """Share of the free chlorine that is hypochlorous acid (the active form).

    The ORP follows the active form, so the same dose of chlorine moves the
    ORP less at a high pH. The pKa depends on the temperature (Morris, 1966).
    """
    kelvin = temperature + 273.15
    pka = 3000.0 / kelvin - 10.0686 + 0.0253 * kelvin
    return 1.0 / (1.0 + 10.0 ** (ph - pka))


def chlorine_factor(ph: float | None, temperature: float | None) -> float:
    """How much chlorine acts on the ORP at ``ph``, relative to the reference."""
    if ph is None:
        return 1.0
    reference = hocl_fraction(REFERENCE_PH, REFERENCE_TEMPERATURE)
    actual = hocl_fraction(
        ph, REFERENCE_TEMPERATURE if temperature is None else temperature
    )
    return actual / reference


@dataclass(frozen=True)
class ProductSettings:
    """Parameters of the loop of one product."""

    setpoint: float
    hysteresis: float
    direction: int  # +1: dosing lowers the reading (acid); -1: it raises it
    band_low: float
    band_high: float
    valid_min: float
    valid_max: float
    min_dose: float = 50.0
    max_dose: float = 300.0
    fixed_dose: float = 150.0
    daily_limit: float = 1000.0
    mixing_minutes: float = 45.0
    min_effect: float = 0.02
    # Share of the dose worked out that each correction gives: the rest is
    # left for the next one, once the effect of this one has been measured.
    dose_fraction: float = 1.0

    @property
    def far_band(self) -> float:
        """Edge of the band a dose that is too large would cross."""
        return self.band_low if self.direction > 0 else self.band_high

    def error(self, value: float) -> float:
        """Distance to the setpoint on the side this product can correct."""
        return self.direction * (value - self.setpoint)


ACID_DEFAULTS = ProductSettings(
    setpoint=7.4,
    hysteresis=0.1,
    direction=1,
    band_low=7.2,
    band_high=7.6,
    valid_min=6.0,
    valid_max=9.0,
    min_effect=0.02,
)
CHLORINE_DEFAULTS = ProductSettings(
    setpoint=700.0,
    hysteresis=20.0,
    direction=-1,
    band_low=650.0,
    band_high=750.0,
    valid_min=150.0,
    valid_max=950.0,
    min_effect=3.0,
)


@dataclass(frozen=True)
class LoopSettings:
    """Parameters shared by both products."""

    min_flow_minutes: float = 15.0
    reading_max_age_minutes: float = 10.0
    # After a pump start a probe may jump and take long to come back: the
    # reading only counts once it has stopped drifting. Over the window, the
    # median of its second half must be within the tolerance of the median
    # of the first; 0 minutes: not looked at. After the longest wait the
    # reading is taken as it is.
    settle_minutes: float = 10.0
    settle_max_minutes: float = 90.0
    settle_tolerance: dict[str, float] = field(default_factory=dict)
    product_gap_minutes: float = 15.0
    chlorine_max_ph: float = 7.8
    low_confidence_policy: str = LOW_CONFIDENCE_STOP


@dataclass(frozen=True)
class Sizing:
    """How much product a correction takes, and how sure that is."""

    to_setpoint: float  # mL (or g) that take the reading to the setpoint
    to_band: float | None = None  # the same, to the far edge of the band
    uncertainty: float = 0.0  # relative, one sigma


# Works out the size of a correction: product, reading, pH and temperature.
Sizer = Callable[[str, float, float | None, float | None], Sizing | None]


@dataclass(frozen=True)
class Reading:
    """A probe reading and when it was last reported."""

    value: float | None = None
    at: datetime | None = None


@dataclass
class Dose:
    """One dose, from the moment the peristaltic pump starts."""

    started_at: datetime
    before: float | None  # reading when it started
    own: bool  # asked for by PoolWise (else by the controller or by hand)
    commanded_ml: float | None = None
    duration_minutes: float | None = None  # bounded duration it was asked with
    seen_running: bool = False  # the controller confirmed the pump started
    ended_at: datetime | None = None
    volume_ml: float = 0.0  # from the counter of the controller
    factor: float = 1.0  # chlorine_factor when it started
    contaminated: bool = False  # the other product was dosed before the check
    origin: str = ORIGIN_EXTERNAL
    mode: str | None = None  # mode of the product when it started
    flow_seconds: float = 0.0  # time with flow since it ended (mixing)
    merged_ml: float = 0.0  # part of volume_ml that belongs to earlier doses
    temperature: float | None = None  # water temperature when it started
    # What a scale under the bottle says: whether the liquid left it.
    left_bottle: bool | None = None

    @property
    def own_volume_ml(self) -> float:
        """Volume of this dose alone, without the ones checked with it."""
        return max(self.volume_ml - self.merged_ml, 0.0)

    def as_dict(self) -> dict[str, Any]:
        """Serialise."""
        return {
            "origin": self.origin,
            "mode": self.mode,
            "flow_seconds": self.flow_seconds,
            "merged_ml": self.merged_ml,
            "temperature": self.temperature,
            "left_bottle": self.left_bottle,
            "started_at": self.started_at.isoformat(),
            "before": self.before,
            "own": self.own,
            "commanded_ml": self.commanded_ml,
            "duration_minutes": self.duration_minutes,
            "seen_running": self.seen_running,
            "ended_at": self.ended_at.isoformat() if self.ended_at else None,
            "volume_ml": self.volume_ml,
            "factor": self.factor,
            "contaminated": self.contaminated,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any] | None) -> Dose | None:
        """Restore."""
        if not data:
            return None
        ended = data.get("ended_at")
        own = bool(data.get("own", False))
        return cls(
            origin=data.get("origin") or (ORIGIN_AUTO if own else ORIGIN_EXTERNAL),
            mode=data.get("mode"),
            # A dose saved by an older version had already mixed by the clock.
            flow_seconds=float(data.get("flow_seconds", 86400.0)),
            merged_ml=float(data.get("merged_ml", 0.0)),
            temperature=data.get("temperature"),
            left_bottle=data.get("left_bottle"),
            started_at=datetime.fromisoformat(data["started_at"]),
            before=data.get("before"),
            own=own,
            commanded_ml=data.get("commanded_ml"),
            duration_minutes=data.get("duration_minutes"),
            seen_running=bool(data.get("seen_running", False)),
            ended_at=datetime.fromisoformat(ended) if ended else None,
            volume_ml=float(data.get("volume_ml") or 0.0),
            factor=float(data.get("factor", 1.0)),
            contaminated=bool(data.get("contaminated", False)),
        )


@dataclass
class ProductState:
    """What the loop remembers of one product."""

    day: date | None = None
    dosed_today: float = 0.0
    active: Dose | None = None  # the peristaltic pump is running
    pending: Dose | None = None  # ended, waiting for the water to mix
    last_end: datetime | None = None
    no_effect_count: int = 0
    no_effect_ml: float = 0.0  # volume counted by those doses
    blocked: str | None = None
    responses: list[float] = field(default_factory=list)  # per mL, normalised
    last_assessment: dict[str, Any] | None = None
    shadow_at: datetime | None = None
    limit_day: date | None = None  # day the daily limit was last reported
    failed_starts: int = 0
    retry_after: datetime | None = None
    last_dose: dict[str, Any] | None = None  # the last one that ended
    # Doses in a row that moved nothing and that no scale saw leave the
    # bottle: when each started and the volume the controller counted.
    dry_count: int = 0
    dry_doses: dict[str, float] = field(default_factory=dict)

    @property
    def response(self) -> float | None:
        """Learned response per mL at the reference conditions."""
        if len(self.responses) < MIN_RESPONSES:
            return None
        return median(self.responses)

    def as_dict(self) -> dict[str, Any]:
        """Serialise."""
        return {
            "day": self.day.isoformat() if self.day else None,
            "dosed_today": self.dosed_today,
            "active": self.active.as_dict() if self.active else None,
            "pending": self.pending.as_dict() if self.pending else None,
            "last_end": self.last_end.isoformat() if self.last_end else None,
            "no_effect_count": self.no_effect_count,
            "no_effect_ml": self.no_effect_ml,
            "blocked": self.blocked,
            "responses": list(self.responses),
            "last_assessment": self.last_assessment,
            "shadow_at": self.shadow_at.isoformat() if self.shadow_at else None,
            "limit_day": self.limit_day.isoformat() if self.limit_day else None,
            "failed_starts": self.failed_starts,
            "retry_after": self.retry_after.isoformat() if self.retry_after else None,
            "last_dose": self.last_dose,
            "dry_count": self.dry_count,
            "dry_doses": dict(self.dry_doses),
        }

    @property
    def possibly_unprimed(self) -> bool:
        """Whether the pump seems to turn without taking any liquid."""
        return self.dry_count >= UNPRIMED_DOSES

    def clear_dry(self) -> None:
        """The pump is seen to dose again (or was primed)."""
        self.dry_count = 0
        self.dry_doses = {}

    @classmethod
    def from_dict(cls, data: dict[str, Any] | None) -> ProductState:
        """Restore."""
        if not data:
            return cls()
        day, last_end, shadow_at = (
            data.get("day"),
            data.get("last_end"),
            data.get("shadow_at"),
        )
        limit_day, retry_after = data.get("limit_day"), data.get("retry_after")
        return cls(
            day=date.fromisoformat(day) if day else None,
            dosed_today=float(data.get("dosed_today", 0.0)),
            active=Dose.from_dict(data.get("active")),
            pending=Dose.from_dict(data.get("pending")),
            last_end=datetime.fromisoformat(last_end) if last_end else None,
            no_effect_count=int(data.get("no_effect_count", 0)),
            no_effect_ml=float(data.get("no_effect_ml", 0.0)),
            blocked=data.get("blocked"),
            responses=[float(r) for r in data.get("responses", [])],
            last_assessment=data.get("last_assessment"),
            shadow_at=datetime.fromisoformat(shadow_at) if shadow_at else None,
            limit_day=date.fromisoformat(limit_day) if limit_day else None,
            failed_starts=int(data.get("failed_starts", 0)),
            retry_after=datetime.fromisoformat(retry_after) if retry_after else None,
            last_dose=data.get("last_dose"),
            dry_count=int(data.get("dry_count", 0)),
            dry_doses={
                str(started): float(volume)
                for started, volume in (data.get("dry_doses") or {}).items()
            },
        )


@dataclass
class Context:
    """What the controller is told at each evaluation."""

    pump_running: bool
    flow_since: datetime | None
    readings: dict[str, Reading]  # by product
    modes: dict[str, str]
    master: bool = True
    configured: dict[str, bool] = field(default_factory=dict)
    bottle_empty: dict[str, bool] = field(default_factory=dict)
    confidence: dict[str, str] = field(default_factory=dict)
    verifying: dict[str, bool] = field(default_factory=dict)
    temperature: float | None = None
    day: date | None = None
    # Products whose dose must wait for something outside the loop (a hold
    # refused, a safety stop...), with the status to show meanwhile.
    held: dict[str, str] = field(default_factory=dict)
    # Products that are not dosed at all for something the readings do not
    # tell (no test of the free chlorine for too long), with the status to
    # show; and the most that may be dosed of a product now, in mL (the
    # room left under the cap of free chlorine). Both count in shadow too:
    # the shadow shows what would really be done.
    gates: dict[str, str] = field(default_factory=dict)
    limits: dict[str, float] = field(default_factory=dict)


@dataclass(frozen=True)
class DoseCommand:
    """A dose to give now."""

    product: str
    volume_ml: float


@dataclass
class Evaluation:
    """Result of an evaluation."""

    statuses: dict[str, str] = field(default_factory=dict)
    proposals: dict[str, float | None] = field(default_factory=dict)
    values: dict[str, float | None] = field(default_factory=dict)  # valid readings
    commands: list[DoseCommand] = field(default_factory=list)
    events: list[dict[str, Any]] = field(default_factory=list)


class ChemistryController:
    """The loop of both products."""

    def __init__(
        self,
        settings: dict[str, ProductSettings] | None = None,
        loop: LoopSettings | None = None,
    ) -> None:
        """Initialise."""
        self.settings: dict[str, ProductSettings] = settings or {
            PRODUCT_ACID: ACID_DEFAULTS,
            PRODUCT_CHLORINE: CHLORINE_DEFAULTS,
        }
        self.loop = loop or LoopSettings()
        self.states: dict[str, ProductState] = {p: ProductState() for p in PRODUCTS}
        self.decisions: deque[dict[str, Any]] = deque(maxlen=DECISIONS_KEPT)
        # Mixing time learned by the smart mode; None: the configured one.
        self.learned_mixing: dict[str, float | None] = dict.fromkeys(PRODUCTS)
        # Natural drift per hour of each reading, learned by the smart mode,
        # taken out of the response of a dose. None: not known.
        self.drift_per_hour: dict[str, float | None] = dict.fromkeys(PRODUCTS)
        self.doses: deque[dict[str, Any]] = deque(maxlen=DOSES_KEPT)
        # Sizes the corrections from the product and the pool when it can
        # (the learned dose ratio); None, or an answer of None: from the
        # response per mL learned here.
        self.sizer: Sizer | None = None
        # Told of every volume that is counted as dosed, by a pump or by
        # hand: (product, mL).
        self.on_counted: Callable[[str, float], None] | None = None
        # Recent valid readings of each product, to tell its plateaus.
        self._recent: dict[str, deque[tuple[datetime, float]]] = {
            p: deque() for p in PRODUCTS
        }
        # Readings since the pump started, until they stop drifting; the
        # start they belong to, and whether they have settled since.
        self._since_start: dict[str, deque[tuple[datetime, float]]] = {
            p: deque() for p in PRODUCTS
        }
        self._start: dict[str, datetime | None] = dict.fromkeys(PRODUCTS)
        self._settled: dict[str, bool] = dict.fromkeys(PRODUCTS, False)
        # Why the reading of each product does not count now; None: it does.
        self.invalid: dict[str, str | None] = dict.fromkeys(PRODUCTS)
        # While a reading waits to settle: its drift and what is allowed.
        self.settling: dict[str, dict[str, Any] | None] = dict.fromkeys(PRODUCTS)
        self._evaluated_at: datetime | None = None

    # --- persistence -------------------------------------------------------
    def as_dict(self) -> dict[str, Any]:
        """Serialise."""
        return {
            "products": {p: self.states[p].as_dict() for p in PRODUCTS},
            "decisions": list(self.decisions),
            "doses": list(self.doses),
        }

    def load(self, data: dict[str, Any] | None) -> None:
        """Restore."""
        if not data:
            return
        products = data.get("products", {})
        for product in PRODUCTS:
            self.states[product] = ProductState.from_dict(products.get(product))
        self.decisions = deque(data.get("decisions", []), maxlen=DECISIONS_KEPT)
        self.doses = deque(data.get("doses", []), maxlen=DOSES_KEPT)

    # --- helpers -----------------------------------------------------------
    def mixing(self, product: str) -> timedelta:
        """Time to wait after a dose before measuring its effect."""
        learned = self.learned_mixing.get(product)
        minutes = learned if learned else self.settings[product].mixing_minutes
        return timedelta(minutes=minutes)

    def mixing_info(self, product: str) -> dict[str, Any] | None:
        """The dose whose mixing is waited for, and the minutes of flow left.

        None when no dose is waiting to be checked. The minutes only run
        while water flows; at zero the reading is still settling.
        """
        dose = self.states[product].pending
        if dose is None:
            return None
        left = max(self.mixing(product).total_seconds() - dose.flow_seconds, 0.0)
        return {
            "started_at": dose.started_at.isoformat(),
            "ended_at": (dose.ended_at or dose.started_at).isoformat(),
            "volume_ml": round(dose.volume_ml, 1),
            "origin": dose.origin,
            "minutes_left": math.ceil(left / 60.0),
        }

    def plateau(self, product: str, now: datetime) -> tuple[float | None, float | None]:
        """Median and spread of the valid readings of the last minutes."""
        since = now - timedelta(minutes=PLATEAU_MINUTES)
        values = [value for at, value in self._recent[product] if at >= since]
        if not values:
            return None, None
        return median(values), max(values) - min(values)

    def _feed(self, product: str, now: datetime, value: float | None) -> None:
        recent = self._recent[product]
        if value is None:
            # No flow, or a reading that cannot be trusted: the plateau is
            # lost, and so are the jumps of the probe around a pump start.
            recent.clear()
            return
        recent.append((now, value))
        oldest = now - timedelta(minutes=PLATEAU_KEPT_MINUTES)
        while recent and recent[0][0] < oldest:
            recent.popleft()

    def _record(self, product: str, dose: Dose, response: float | None = None) -> None:
        """Keep a dose that ended for the entities and the charts."""
        started = dose.started_at.isoformat()
        entry = {
            "product": product,
            "started_at": started,
            "ended_at": (dose.ended_at or dose.started_at).isoformat(),
            "volume_ml": round(dose.own_volume_ml, 1),
            "target_ml": dose.commanded_ml,
            "origin": dose.origin,
            "mode": dose.mode,
            "response": response,
        }
        for index, known in enumerate(self.doses):
            if known["product"] == product and known["started_at"] == started:
                self.doses[index] = entry
                break
        else:
            self.doses.append(entry)
        self.states[product].last_dose = entry

    def log_decision(
        self, now: datetime, product: str, kind: str, **detail: Any
    ) -> dict[str, Any]:
        """Keep something that was decided outside the loop in its log."""
        return self._log(now, product, kind, **detail)

    def _log(self, now: datetime, product: str, kind: str, **detail: Any) -> dict:
        decision = {"at": now.isoformat(), "product": product, "kind": kind, **detail}
        self.decisions.append(decision)
        return decision

    def _counted(self, product: str, volume_ml: float) -> None:
        if self.on_counted is not None and volume_ml > 0:
            self.on_counted(product, volume_ml)

    def _roll_day(self, day: date | None) -> None:
        if day is None:
            return
        for state in self.states.values():
            if state.day != day:
                state.day = day
                state.dosed_today = 0.0

    def remaining_today(self, product: str) -> float:
        """Volume that can still be dosed today."""
        return max(
            self.settings[product].daily_limit - self.states[product].dosed_today, 0.0
        )

    def response_now(
        self, product: str, ph: float | None, temperature: float | None
    ) -> float | None:
        """Learned response per mL at the current conditions."""
        response = self.states[product].response
        if response is None:
            return None
        if product == PRODUCT_CHLORINE:
            return response * chlorine_factor(ph, temperature)
        return response

    def dose_for(
        self,
        product: str,
        value: float,
        ph: float | None = None,
        temperature: float | None = None,
    ) -> float:
        """Dose that should take ``value`` to the setpoint, within the limits."""
        settings = self.settings[product]
        sizing = self.sizing(product, value, ph, temperature)
        if sizing is None:
            return float(
                round(
                    min(max(settings.fixed_dose, settings.min_dose), settings.max_dose)
                )
            )
        wanted = sizing.to_setpoint * settings.dose_fraction
        volume = min(max(wanted, settings.min_dose), settings.max_dose)
        if sizing.to_band is not None:
            # Never across the band, even if the pool answers more than
            # expected: the less sure the ratio, the further from the edge.
            volume = min(volume, sizing.to_band / (1.0 + max(sizing.uncertainty, 0.0)))
        return float(round(max(volume, 0.0)))

    def sizing(
        self,
        product: str,
        value: float,
        ph: float | None = None,
        temperature: float | None = None,
    ) -> Sizing | None:
        """Product a correction takes; None when nothing tells."""
        if self.sizer is not None:
            sizing = self.sizer(product, value, ph, temperature)
            if sizing is not None:
                return sizing
        settings = self.settings[product]
        response = self.response_now(product, ph, temperature)
        if response is None or response <= 0:
            return None
        return Sizing(to_setpoint=settings.error(value) / response)

    # --- what the peristaltic pumps do --------------------------------------
    def add_volume(
        self,
        product: str,
        now: datetime,
        day: date,
        volume_ml: float,
        before: float | None = None,
    ) -> None:
        """Volume dosed according to the counter of the controller.

        It counts towards today's total and belongs to the dose in progress
        or, as the counter is published late, to the one that just ended. A
        volume that appears with no dose known was dosed by something else:
        it is checked like any other dose, with ``before`` as its starting
        reading.
        """
        self._roll_day(day)
        if volume_ml <= 0:
            return
        state = self.states[product]
        state.dosed_today += volume_ml
        self._counted(product, volume_ml)
        dose = state.active or state.pending
        if dose is None:
            dose = state.pending = Dose(
                started_at=now, before=before, own=False, ended_at=now
            )
            state.last_end = now
            self._contaminate(product)
        dose.volume_ml += volume_ml
        if dose is state.pending:
            self._record(product, dose)

    def log_dose(
        self,
        product: str,
        now: datetime,
        day: date,
        volume: float,
        before: float | None = None,
        at: datetime | None = None,
    ) -> None:
        """A dose poured by hand: it counts, and it is checked like any other."""
        self._roll_day(day)
        state = self.states[product]
        state.dosed_today += volume
        self._counted(product, volume)
        at = at or now
        dose = state.active or state.pending
        logged = Dose(
            started_at=at,
            before=before,
            own=False,
            ended_at=at,
            volume_ml=volume,
            origin=ORIGIN_LOGGED,
        )
        if dose is None:
            state.pending = logged
            state.last_end = at
            self._contaminate(product)
        else:
            # Checked together with the dose already waiting.
            dose.volume_ml += volume
            dose.merged_ml += volume
        self._record(product, logged)
        self._log(now, product, "manual_log", volume=volume, before=before)

    def _contaminate(self, product: str) -> None:
        # A dose of acid spoils the check of a chlorine dose: acid lowers the
        # pH and that alone raises the ORP.
        if product != PRODUCT_ACID:
            return
        other = self.states[PRODUCT_CHLORINE]
        for dose in (other.active, other.pending):
            if dose is not None:
                dose.contaminated = True

    def start_dose(
        self,
        product: str,
        now: datetime,
        before: float | None,
        own: bool,
        commanded_ml: float | None = None,
        duration_minutes: float | None = None,
        ph: float | None = None,
        temperature: float | None = None,
        seen_running: bool = False,
        origin: str | None = None,
        mode: str | None = None,
    ) -> None:
        """A dose was asked for, or the peristaltic pump was seen running."""
        state = self.states[product]
        if state.active is not None:
            # Asked for by PoolWise, and now seen running.
            state.active.seen_running = state.active.seen_running or seen_running
            return
        factor = chlorine_factor(ph, temperature) if product == PRODUCT_CHLORINE else 1
        dose = Dose(
            started_at=now,
            before=before,
            own=own,
            commanded_ml=commanded_ml,
            duration_minutes=duration_minutes,
            seen_running=seen_running,
            factor=factor,
            origin=origin or (ORIGIN_AUTO if own else ORIGIN_EXTERNAL),
            mode=mode,
            temperature=temperature,
        )
        # A dose given before the last one was checked is checked with it.
        previous = state.pending
        if previous is not None:
            dose.before = previous.before
            dose.own = dose.own or previous.own
            dose.volume_ml = previous.volume_ml
            dose.merged_ml = previous.volume_ml
            dose.factor = previous.factor
            dose.contaminated = previous.contaminated
            state.pending = None
        state.active = dose
        self._contaminate(product)

    def end_dose(self, product: str, now: datetime, has_counter: bool = True) -> None:
        """The peristaltic pump stopped.

        Without a counter in the controller the volume asked for is taken as
        dosed.
        """
        state = self.states[product]
        dose = state.active
        if dose is None:
            return
        state.active = None
        if not has_counter and dose.commanded_ml:
            dose.volume_ml += dose.commanded_ml
            state.dosed_today += dose.commanded_ml
            self._counted(product, dose.commanded_ml)
        dose.ended_at = now
        dose.flow_seconds = 0.0
        state.last_end = now
        state.pending = dose
        state.failed_starts = 0
        self._record(product, dose)
        self._log(
            now,
            product,
            "dose",
            commanded_ml=dose.commanded_ml,
            before=dose.before,
            own=dose.own,
        )

    def dose_failed(self, product: str, now: datetime) -> dict[str, Any] | None:
        """A dose PoolWise asked for never started; returns a block event."""
        state = self.states[product]
        dose = state.active
        if dose is None:
            return None
        state.active = None
        if dose.volume_ml > 0:
            # It did dose something: check it as usual.
            dose.ended_at = now
            dose.flow_seconds = 0.0
            state.last_end = now
            state.pending = dose
            self._record(product, dose)
            return None
        state.failed_starts += 1
        state.retry_after = now + timedelta(minutes=RETRY_MINUTES)
        self._log(now, product, "not_started", commanded_ml=dose.commanded_ml)
        if state.failed_starts >= FAILED_START_LIMIT and state.blocked is None:
            state.blocked = BLOCK_NOT_STARTED
            return self._log(now, product, "blocked", reason=state.blocked)
        return None

    def discard_dose(self, product: str, now: datetime) -> float:
        """Forget a dose whose liquid never left the bottle.

        It does not count for the day, is not checked and teaches nothing.
        Returns the volume the counter of the controller had added for it.
        """
        state = self.states[product]
        dose = state.active or state.pending
        if dose is None:
            return 0.0
        counted = dose.own_volume_ml
        state.active = None
        state.pending = None
        state.dosed_today = max(state.dosed_today - counted, 0.0)
        self._log(now, product, "unconfirmed", commanded_ml=dose.commanded_ml)
        return counted

    def resume(self, product: str, now: datetime) -> None:
        """Clear a block (new bottle, primed pump, calibrated probe)."""
        state = self.states[product]
        if state.blocked is not None:
            self._log(now, product, "resume")
        state.blocked = None
        state.no_effect_count = 0
        state.no_effect_ml = 0.0
        state.failed_starts = 0
        state.retry_after = None
        state.clear_dry()

    def reset_learning(self, products: Iterable[str] | None = None) -> None:
        """Forget the learned responses (of some products, or of all)."""
        for product in PRODUCTS if products is None else products:
            state = self.states[product]
            state.responses.clear()
            state.last_assessment = None
            self._recent[product].clear()

    def discard_doses(
        self,
        product: str,
        start: datetime | None,
        end: datetime | None,
        include_manual: bool = False,
    ) -> list[dict[str, Any]]:
        """Mark the doses of a period as never given; returns them.

        The counter of the controller counted them but the product never
        reached the water. They stay in the log, marked, and stop counting:
        a dose still waiting to be checked is not checked, and if one of
        them had taught a response, the responses of the product are
        forgotten (nothing tells which sample came from which dose).

        A dose poured by hand and logged did reach the water: it is kept,
        unless ``include_manual`` asks for those too.
        """
        state = self.states[product]
        discarded: list[dict[str, Any]] = []
        taught = False
        for dose in self.doses:
            if dose["product"] != product or dose.get("discarded"):
                continue
            started = datetime.fromisoformat(dose["started_at"])
            if (start is not None and started < start) or (
                end is not None and started > end
            ):
                continue
            if dose.get("origin") == ORIGIN_LOGGED and not include_manual:
                continue
            dose["discarded"] = True
            taught = taught or dose.get("response") is not None
            discarded.append(dose)
        pending = state.pending
        if pending is not None and any(
            dose["started_at"] == pending.started_at.isoformat() for dose in discarded
        ):
            state.pending = None
        last = state.last_dose
        if last is not None and any(
            dose["started_at"] == last.get("started_at") for dose in discarded
        ):
            state.last_dose = {**last, "discarded": True}
        if taught:
            self.reset_learning([product])
        if discarded:
            state.no_effect_count = 0
            state.no_effect_ml = 0.0
            state.clear_dry()
        return discarded

    def discard_today(self, product: str, volume_ml: float) -> None:
        """Take a volume that was never dosed out of today's total."""
        state = self.states[product]
        state.dosed_today = max(state.dosed_today - volume_ml, 0.0)

    # --- evaluation --------------------------------------------------------
    def _valid_value(
        self, now: datetime, product: str, ctx: Context
    ) -> tuple[float | None, str | None]:
        """Reading of the probe of a product if it can be trusted, else why not."""
        settings = self.settings[product]
        if not ctx.pump_running or ctx.flow_since is None:
            self._start[product] = None
            self._since_start[product].clear()
            self.settling[product] = None
            return None, STATUS_PUMP_OFF
        reading = ctx.readings.get(product) or Reading()
        invalid: str | None = None
        if reading.value is None or reading.at is None:
            invalid = STATUS_NO_READING
        elif now - reading.at > timedelta(minutes=self.loop.reading_max_age_minutes):
            invalid = STATUS_STALE_READING
        elif not settings.valid_min <= reading.value <= settings.valid_max:
            invalid = STATUS_OUT_OF_RANGE
        # Watched from the start of the pump, so that a reading that never
        # moved is valid as soon as the water has flowed long enough.
        self._watch_start(
            now, product, ctx.flow_since, None if invalid else reading.value
        )
        if now - ctx.flow_since < timedelta(minutes=self.loop.min_flow_minutes):
            return None, STATUS_WAITING_FLOW
        if invalid is not None:
            return None, invalid
        if not self._settled_after_start(now, product, ctx.flow_since):
            return None, STATUS_READING_SETTLING
        return reading.value, None

    def _watch_start(
        self, now: datetime, product: str, flow_since: datetime, value: float | None
    ) -> None:
        """Keep the readings since the pump started, until they settle."""
        if self._start[product] != flow_since:
            self._start[product] = flow_since
            self._settled[product] = False
            self._since_start[product].clear()
            self.settling[product] = None
        if self._settled[product] or value is None:
            return
        samples = self._since_start[product]
        if not samples or now > samples[-1][0]:
            samples.append((now, value))
        oldest = now - timedelta(minutes=self.loop.settle_minutes)
        while samples and samples[0][0] < oldest:
            samples.popleft()

    def start_drift(self, product: str, now: datetime) -> float | None:
        """How much the reading moved over the window: the median of its
        second half less the one of the first. None while too little of the
        window has been seen."""
        window = self.loop.settle_minutes * 60.0
        samples = self._since_start[product]
        if len(samples) < SETTLE_MIN_SAMPLES:
            return None
        if (now - samples[0][0]).total_seconds() < SETTLE_SPAN * window:
            return None
        middle = samples[0][0] + (samples[-1][0] - samples[0][0]) / 2
        early = [value for at, value in samples if at <= middle]
        late = [value for at, value in samples if at > middle]
        if not early or not late:
            return None
        return median(late) - median(early)

    def _settled_after_start(
        self, now: datetime, product: str, flow_since: datetime
    ) -> bool:
        """Whether the reading has stopped drifting since the pump started.

        Decided once for each run of the pump: what moves the reading
        afterwards is the water, or a dose.
        """
        if self._settled[product] or self.loop.settle_minutes <= 0:
            return True
        tolerance = self.loop.settle_tolerance.get(product)
        if tolerance is None:
            return True
        waited = (now - flow_since).total_seconds() / 60.0
        drift = self.start_drift(product, now)
        if drift is not None and abs(drift) <= tolerance:
            self._settled[product] = True
        elif waited >= self.loop.settle_max_minutes:
            # It never settled: better a reading that moves than none.
            self._settled[product] = True
        if self._settled[product]:
            self._since_start[product].clear()
            self.settling[product] = None
            return True
        self.settling[product] = {
            "drift": None if drift is None else round(drift, 3),
            "tolerance": tolerance,
            "window_minutes": self.loop.settle_minutes,
            "since": flow_since.isoformat(),
            "until": (
                flow_since + timedelta(minutes=self.loop.settle_max_minutes)
            ).isoformat(),
        }
        return False

    def _try_assess(
        self,
        now: datetime,
        product: str,
        events: list[dict[str, Any]],
        trusted: bool,
    ) -> bool:
        """Check the dose that is mixing, once it has mixed and settled.

        The mixing time only runs while water flows: the probes sit before
        the injectors, so they see a dose only when the water has gone round
        the pool. After it, the reading must hold a stable plateau (or the
        wait for one must run out). Returns whether the dose was checked.
        """
        state = self.states[product]
        dose = state.pending
        if dose is None:
            return True
        mixing = self.mixing(product).total_seconds()
        if dose.flow_seconds < mixing:
            return False
        after, spread = self.plateau(product, now)
        if after is None or spread is None:
            return False
        tolerance = PLATEAU_TOLERANCE * self.settings[product].min_effect
        waited = dose.flow_seconds - mixing
        if spread > tolerance and waited < PLATEAU_TIMEOUT_MINUTES * 60.0:
            return False
        self._assess(now, product, after, events, trusted)
        return True

    @staticmethod
    def _dose_facts(dose: Dose) -> dict[str, Any]:
        """Volume and pump time of the last dose alone, to learn its flow."""
        seconds: float | None = None
        if dose.seen_running and dose.ended_at is not None and not dose.merged_ml:
            seconds = (dose.ended_at - dose.started_at).total_seconds()
        return {
            "dose_ml": round(dose.own_volume_ml, 1),
            "dose_seconds": seconds,
            "started_at": dose.started_at.isoformat(),
        }

    def _assess(
        self,
        now: datetime,
        product: str,
        value: float,
        events: list[dict[str, Any]],
        trusted: bool = True,
    ) -> None:
        """Compare the plateau after the mixing time with the one before."""
        state = self.states[product]
        settings = self.settings[product]
        dose = state.pending
        if dose is None:
            return
        state.pending = None
        volume = dose.volume_ml
        # Nothing is learned from a probe that is not trusted.
        if dose.before is None or volume <= 0 or dose.contaminated or not trusted:
            state.last_assessment = {
                "at": now.isoformat(),
                "result": ASSESSMENT_INCONCLUSIVE,
                "volume_ml": volume,
                "origin": dose.origin,
                **self._dose_facts(dose),
            }
            events.append(
                {"kind": "assessment", "product": product, **state.last_assessment}
            )
            return
        hours = (now - dose.started_at).total_seconds() / 3600.0
        drift = (self.drift_per_hour.get(product) or 0.0) * hours
        # Positive: the reading moved the way the product pushes it.
        change = settings.direction * (dose.before + drift - value)
        if change >= settings.min_effect:
            result = ASSESSMENT_EFFECTIVE
            state.no_effect_count = 0
            state.no_effect_ml = 0.0
            state.clear_dry()
            state.responses.append(change / volume / (dose.factor or 1.0))
            del state.responses[:-RESPONSES_KEPT]
        elif change <= -settings.min_effect:
            result = ASSESSMENT_REVERSED
        else:
            result = ASSESSMENT_NO_EFFECT
        if result == ASSESSMENT_NO_EFFECT and dose.left_bottle is not True:
            # Nothing moved and no scale saw the liquid leave the bottle.
            state.dry_count += 1
            started = dose.started_at.isoformat()
            state.dry_doses[started] = state.dry_doses.get(started, 0.0) + volume
        elif result != ASSESSMENT_EFFECTIVE:
            state.clear_dry()
        state.last_assessment = {
            "at": now.isoformat(),
            "result": result,
            "volume_ml": round(volume, 1),
            "before": dose.before,
            "after": value,
            "change": round(change, 4),
            "own": dose.own,
            "origin": dose.origin,
            "temperature": dose.temperature,
            "left_bottle": dose.left_bottle,
            "factor": dose.factor,
            "dry_count": state.dry_count,
            **self._dose_facts(dose),
        }
        self._log(now, product, "assessment", **state.last_assessment)
        events.append(
            {"kind": "assessment", "product": product, **state.last_assessment}
        )
        if dose.ended_at is not None:
            self._record(product, dose, round(value - dose.before, 4))
        if result == ASSESSMENT_EFFECTIVE:
            return
        # A dose without effect counts whoever gave it (the loop, a manual
        # dose, the controller by itself): what fails is the same, and it
        # is the automatic dosing that must not go on blind.
        state.no_effect_count += 1
        state.no_effect_ml += volume
        limit = NO_EFFECT_LIMIT
        if dose.left_bottle is False and result == ASSESSMENT_NO_EFFECT:
            limit = NO_EFFECT_LIMIT_SCALE  # the scale settles it at once
        if state.no_effect_count >= limit and state.blocked is None:
            state.blocked = (
                BLOCK_REVERSED if result == ASSESSMENT_REVERSED else BLOCK_NO_EFFECT
            )
            events.append(
                self._log(
                    now,
                    product,
                    "blocked",
                    reason=state.blocked,
                    doses=state.no_effect_count,
                    volume_ml=round(state.no_effect_ml, 1),
                    left_bottle=dose.left_bottle,
                )
            )

    def evaluate(self, now: datetime, ctx: Context) -> Evaluation:
        """Work out the status of each product and the doses to give."""
        self._roll_day(ctx.day)
        result = Evaluation()
        elapsed = 0.0
        if self._evaluated_at is not None:
            elapsed = (now - self._evaluated_at).total_seconds()
            if not 0.0 <= elapsed <= MAX_EVALUATION_GAP:
                elapsed = 0.0
        self._evaluated_at = now
        acid_value: float | None = None
        acid_goes_first = False
        for product in PRODUCTS:
            value, invalid = self._valid_value(now, product, ctx)
            self.invalid[product] = invalid
            result.values[product] = value
            self._feed(product, now, value)
            pending = self.states[product].pending
            if pending is not None and ctx.pump_running:
                since_end = (now - (pending.ended_at or now)).total_seconds()
                pending.flow_seconds += max(min(elapsed, since_end), 0.0)
            if (
                pending is not None
                and self.states[product].active is None
                and value is not None
                and not ctx.verifying.get(product)
            ):
                # Doses are checked whatever the mode: the ones poured by
                # hand or started elsewhere teach as much as the automatic.
                trusted = ctx.confidence.get(product) != CONFIDENCE_LOW
                self._try_assess(now, product, result.events, trusted)
            if product == PRODUCT_ACID:
                acid_value = value
            status, proposal = self._evaluate_product(
                now, product, ctx, value, invalid, acid_value, acid_goes_first, result
            )
            result.statuses[product] = status
            result.proposals[product] = proposal
            if product == PRODUCT_ACID and ctx.modes.get(product) == MODE_AUTO:
                acid_goes_first = status in (STATUS_DOSE_REQUESTED, STATUS_DOSING)
        return result

    def _evaluate_product(
        self,
        now: datetime,
        product: str,
        ctx: Context,
        value: float | None,
        invalid: str | None,
        acid_value: float | None,
        acid_goes_first: bool,
        result: Evaluation,
    ) -> tuple[str, float | None]:
        state = self.states[product]
        settings = self.settings[product]
        mode = ctx.modes.get(product, MODE_OFF)
        other = self.states[
            PRODUCT_CHLORINE if product == PRODUCT_ACID else PRODUCT_ACID
        ]

        if mode == MODE_OFF:
            return STATUS_OFF, None
        if not ctx.master:
            return STATUS_MANAGEMENT_OFF, None
        if state.active is not None:
            return STATUS_DOSING, None
        if invalid is not None:
            return invalid, None
        assert value is not None
        if ctx.verifying.get(product):
            return STATUS_VERIFYING, None
        if state.pending is not None:
            return STATUS_MIXING, None
        if state.blocked is not None:
            return STATUS_BLOCKED, None

        error = settings.error(value)
        if error <= settings.hysteresis:
            in_band = settings.band_low <= value <= settings.band_high
            return (
                STATUS_IN_RANGE if in_band or error > 0 else STATUS_CANNOT_CORRECT
            ), None

        # A correction is needed.
        ph = acid_value if product == PRODUCT_CHLORINE else None
        if product == PRODUCT_CHLORINE:
            if acid_value is not None and acid_value >= self.loop.chlorine_max_ph:
                return STATUS_PH_TOO_HIGH, None
            if acid_goes_first:
                return STATUS_PH_FIRST, None
        volume = self.dose_for(product, value, ph, ctx.temperature)
        if ctx.confidence.get(product) == CONFIDENCE_LOW:
            if self.loop.low_confidence_policy != LOW_CONFIDENCE_MINIMUM:
                return STATUS_LOW_CONFIDENCE, None
            volume = settings.min_dose
        if ctx.bottle_empty.get(product):
            return STATUS_BOTTLE_EMPTY, None
        remaining = self.remaining_today(product)
        if remaining < settings.min_dose:
            if state.dosed_today > 0 and state.limit_day != ctx.day:
                state.limit_day = ctx.day
                result.events.append(self._log(now, product, "daily_limit"))
            return STATUS_DAILY_LIMIT, None
        volume = min(volume, float(int(remaining)))
        if (gate := ctx.gates.get(product)) is not None:
            return gate, None
        if (limit := ctx.limits.get(product)) is not None:
            # Cut to what fits under the cap; less than the smallest dose
            # is not given at all.
            volume = min(volume, float(int(max(limit, 0.0))))
            if volume < settings.min_dose:
                return STATUS_CHLORINE_CAP, None
        gap = timedelta(minutes=self.loop.product_gap_minutes)
        if other.active is not None or (
            other.last_end is not None and now - other.last_end < gap
        ):
            return STATUS_WAITING_OTHER, volume

        if state.retry_after is not None and now < state.retry_after:
            return STATUS_RETRY_WAIT, volume

        if mode == MODE_SHADOW:
            if state.shadow_at is None or now - state.shadow_at >= self.mixing(product):
                state.shadow_at = now
                self._log(
                    now, product, "shadow", volume_ml=volume, value=value, error=error
                )
            return STATUS_WOULD_DOSE, volume
        if not ctx.configured.get(product, True):
            return STATUS_NOT_CONFIGURED, volume
        if (held := ctx.held.get(product)) is not None:
            return held, volume
        result.commands.append(DoseCommand(product, volume))
        self._log(now, product, "request", volume_ml=volume, value=value, error=error)
        return STATUS_DOSE_REQUESTED, volume
