"""The pool model of the smart mode.

Four small models learned from one sample a day:

- ``thermal``: how much the water warms or cools in a day, from the air
  temperature, the UV index and the hours of pump;
- ``ph``: how much the pH rises by itself in a day, from the water
  temperature and the hours of pump;
- ``chlorine``: how much ORP the pool loses in a day (the chlorine demand),
  from the water temperature, the UV index, the bathers and the rain;
- ``filtration``: the fewest hours of filtration that kept the chemistry
  stable at each water temperature.

The first three are linear regressions fitted by recursive least squares with
exponential forgetting and Huber clipping of the outliers; the fourth is a
table by temperature that steps down slowly while the water stays stable and
steps up at once when it does not.

Nothing here can cross a safety limit: every prediction is clamped, and the
learned hours stay between the configured minimum and maximum and never fall
below a fixed share of the basic rule.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import asdict, dataclass, field
from datetime import date, datetime, timedelta
import math
from typing import Any

from .filtration import HOURS_STEP, FiltrationSettings, basic_hours, round_hours

MODEL_VERSION = 1

MODE_AUTOMATIC = "automatic"  # hours from the water and the weather
MODE_AUTOMATIC_SHADOW = "automatic_shadow"  # worked out and shown, not used
MODE_BASIC = "basic"  # the water temperature rule alone
MODE_MANUAL = "manual"  # hours forced by the user
FILTRATION_MODES = [MODE_AUTOMATIC, MODE_AUTOMATIC_SHADOW, MODE_BASIC, MODE_MANUAL]
# Names of the modes before 0.8.1, and what each one became.
LEGACY_FILTRATION_MODES = {
    "smart": MODE_AUTOMATIC,
    "smart_shadow": MODE_AUTOMATIC_SHADOW,
}

LEVEL_LEARNING = "learning"
LEVEL_LOW = "low"
LEVEL_MEDIUM = "medium"
LEVEL_HIGH = "high"
LEVELS = [LEVEL_LEARNING, LEVEL_LOW, LEVEL_MEDIUM, LEVEL_HIGH]

MODEL_THERMAL = "thermal"
MODEL_PH = "ph"
MODEL_CHLORINE = "chlorine"
MODEL_FILTRATION = "filtration"
MODELS = [MODEL_THERMAL, MODEL_PH, MODEL_CHLORINE, MODEL_FILTRATION]

# Samples needed for each confidence level.
SAMPLES_LOW = 3
SAMPLES_MEDIUM = 7
SAMPLES_HIGH = 21

# Hard limits of what the model may predict.
MAX_DAILY_TEMPERATURE_CHANGE = 3.0  # °C
PH_DRIFT_LIMITS = (-0.3, 0.8)  # pH per day
CHLORINE_DEMAND_LIMITS = (-50.0, 400.0)  # mV per day
# The learned hours never fall below a share of the basic rule, which the
# user sets between these two.
MIN_SHARE_LIMITS = (0.25, 1.0)

REFERENCE_TEMPERATURE = 25.0
TYPICAL_PUMP_HOURS = 8.0

# Filtration table.
BIN_WIDTH = 2.0  # °C
STABLE_DAYS_TO_STEP_DOWN = 3
STEP_DOWN = HOURS_STEP
STEP_UP = 2 * HOURS_STEP
FLOOR_VALID_DAYS = 60  # a level known to fail is remembered this long
AT_PROPOSAL_TOLERANCE = 0.25  # h around the proposal that count as "at it"
STABLE_SHARE = 0.9  # share of the readings inside the ideal bands


class Regression:
    """Linear regression by recursive least squares with forgetting.

    Outliers are clipped the Huber way: an error beyond three times the usual
    one moves the parameters as if it were three times the usual one.
    """

    def __init__(
        self,
        prior: list[float],
        *,
        forgetting: float = 0.98,
        variance: float = 10.0,
        floor: float = 0.05,
    ) -> None:
        """Initialise from the prior parameters."""
        self.size = len(prior)
        self.prior = list(prior)
        self.forgetting = forgetting
        self.variance = variance
        self.floor = floor  # smallest error scale, in units of the output
        self.reset()

    def reset(self) -> None:
        """Forget everything."""
        self.theta = list(self.prior)
        self.p = [
            [self.variance if i == j else 0.0 for j in range(self.size)]
            for i in range(self.size)
        ]
        self.samples = 0
        self.error = 0.0  # usual absolute error of the prediction

    def predict(self, x: list[float]) -> float:
        """Prediction for the features ``x``."""
        return sum(t * v for t, v in zip(self.theta, x, strict=True))

    def update(self, x: list[float], y: float) -> float:
        """Learn one sample; returns the error of the prediction before it."""
        error = y - self.predict(x)
        used = error
        if self.samples >= SAMPLES_LOW:
            limit = 3.0 * max(self.error, self.floor)
            used = min(max(error, -limit), limit)
        px = [
            sum(self.p[i][j] * x[j] for j in range(self.size)) for i in range(self.size)
        ]
        denominator = self.forgetting + sum(x[i] * px[i] for i in range(self.size))
        gain = [value / denominator for value in px]
        self.theta = [t + g * used for t, g in zip(self.theta, gain, strict=True)]
        xp = [
            sum(x[i] * self.p[i][j] for i in range(self.size)) for j in range(self.size)
        ]
        self.p = [
            [
                (self.p[i][j] - gain[i] * xp[j]) / self.forgetting
                for j in range(self.size)
            ]
            for i in range(self.size)
        ]
        # Forgetting with features that do not change would let P grow for
        # ever: keep it bounded.
        for i in range(self.size):
            if self.p[i][i] > self.variance:
                scale = self.variance / self.p[i][i]
                for j in range(self.size):
                    self.p[i][j] *= math.sqrt(scale)
                    self.p[j][i] *= math.sqrt(scale)
        weight = 1.0 / min(self.samples + 1, 20)
        self.error += weight * (abs(used) - self.error)
        self.samples += 1
        return error

    def level(self, tolerance: float) -> str:
        """Confidence from the number of samples and the usual error."""
        if self.samples < SAMPLES_LOW:
            return LEVEL_LEARNING
        if self.samples < SAMPLES_MEDIUM or self.error > 2 * tolerance:
            return LEVEL_LOW
        if self.samples < SAMPLES_HIGH or self.error > tolerance:
            return LEVEL_MEDIUM
        return LEVEL_HIGH

    def as_dict(self) -> dict[str, Any]:
        """Serialise."""
        return {
            "theta": list(self.theta),
            "p": [list(row) for row in self.p],
            "samples": self.samples,
            "error": self.error,
        }

    def load(self, data: dict[str, Any] | None) -> None:
        """Restore; data of another shape is ignored."""
        if not data:
            return
        theta, p = data.get("theta"), data.get("p")
        if (
            not isinstance(theta, list)
            or len(theta) != self.size
            or not isinstance(p, list)
            or len(p) != self.size
            or any(len(row) != self.size for row in p)
        ):
            return
        values = [*theta, *(v for row in p for v in row)]
        if not all(isinstance(v, (int, float)) and math.isfinite(v) for v in values):
            return
        self.theta = [float(v) for v in theta]
        self.p = [[float(v) for v in row] for row in p]
        self.samples = int(data.get("samples", 0))
        self.error = float(data.get("error", 0.0))


@dataclass
class DaySample:
    """What happened in one filtration day."""

    day: str  # ISO date
    water: float | None = None  # last valid water temperature of the day
    water_before: float | None = None  # the same, of the day before
    air: float | None = None  # mean air temperature
    uv: float | None = None  # mean UV index
    pump_hours: float | None = None
    ph_start: float | None = None  # first and last valid readings of the day
    ph_end: float | None = None
    orp_start: float | None = None
    orp_end: float | None = None
    acid_ml: float = 0.0
    chlorine_ml: float = 0.0
    bather_hours: float = 0.0
    rain_hours: float = 0.0
    in_band: float | None = None  # share of the valid readings in the bands
    trouble: bool = False  # an alarm, a block or a daily limit reached
    ph_trusted: bool = True
    orp_trusted: bool = True
    # Chlorine came from outside the pump (tablets, granules): what the ORP
    # did that day says nothing about the demand of the pool.
    external_chlorine: bool = False
    temperature: float | None = None  # temperature the hours were worked out from
    proposal: float | None = None  # hours asked for that day
    away: bool = False

    @property
    def stable(self) -> bool | None:
        """Whether the chemistry stayed stable (None: it is not known)."""
        if self.in_band is None or not (self.ph_trusted and self.orp_trusted):
            return None
        return self.in_band >= STABLE_SHARE and not self.trouble


@dataclass
class DayAccumulator:
    """Collects the sample of the current filtration day, tick by tick."""

    day: str | None = None
    last_tick: datetime | None = None
    air_sum: float = 0.0
    air_seconds: float = 0.0
    uv_sum: float = 0.0
    uv_seconds: float = 0.0
    bather_seconds: float = 0.0
    rain_seconds: float = 0.0
    ph_start: float | None = None
    ph_end: float | None = None
    orp_start: float | None = None
    orp_end: float | None = None
    band_ok: int = 0
    band_total: int = 0
    acid_ml: float = 0.0
    chlorine_ml: float = 0.0
    trouble: bool = False
    ph_trusted: bool = True
    orp_trusted: bool = True
    external_chlorine: bool = False
    water: float | None = None
    water_before: float | None = None
    temperature: float | None = None
    proposal: float | None = None
    away: bool = False

    max_gap: float = 600.0  # s; a longer gap is Home Assistant stopped

    def start(self, day: str) -> None:
        """Begin a new day, remembering the last water temperature."""
        before = self.water if self.water is not None else self.water_before
        self.__dict__.update(asdict(DayAccumulator()))
        self.day = day
        self.water_before = before

    def add_dose(self, product: str, volume_ml: float) -> None:
        """Product dosed today, whoever asked for it."""
        if product == "acid":
            self.acid_ml += volume_ml
        else:
            self.chlorine_ml += volume_ml

    def tick(
        self,
        now: datetime,
        *,
        water: float | None,
        air: float | None,
        uv: float | None,
        bathers: bool | None,
        rain: bool | None,
        ph: float | None,
        orp: float | None,
        ph_in_band: bool | None,
        orp_in_band: bool | None,
        trouble: bool,
        ph_trusted: bool,
        orp_trusted: bool,
    ) -> None:
        """Add what is known now."""
        elapsed = 0.0
        if self.last_tick is not None:
            gap = (now - self.last_tick).total_seconds()
            if gap < 30:
                # Several evaluations in the same minute: one sample is enough.
                self._instant(water, ph, orp, trouble, ph_trusted, orp_trusted)
                return
            elapsed = gap if gap <= self.max_gap else 0.0
        self.last_tick = now
        if air is not None:
            self.air_sum += air * max(elapsed, 1.0)
            self.air_seconds += max(elapsed, 1.0)
        if uv is not None:
            self.uv_sum += uv * max(elapsed, 1.0)
            self.uv_seconds += max(elapsed, 1.0)
        if bathers:
            self.bather_seconds += elapsed
        if rain:
            self.rain_seconds += elapsed
        self._instant(water, ph, orp, trouble, ph_trusted, orp_trusted)
        for in_band in (ph_in_band, orp_in_band):
            if in_band is not None:
                self.band_total += 1
                self.band_ok += 1 if in_band else 0

    def _instant(
        self,
        water: float | None,
        ph: float | None,
        orp: float | None,
        trouble: bool,
        ph_trusted: bool,
        orp_trusted: bool,
    ) -> None:
        if water is not None:
            self.water = water
        if ph is not None:
            if self.ph_start is None:
                self.ph_start = ph
            self.ph_end = ph
        if orp is not None:
            if self.orp_start is None:
                self.orp_start = orp
            self.orp_end = orp
        self.trouble = self.trouble or trouble
        self.ph_trusted = self.ph_trusted and ph_trusted
        self.orp_trusted = self.orp_trusted and orp_trusted

    def sample(self, pump_hours: float | None) -> DaySample | None:
        """The sample of the day collected so far."""
        if self.day is None:
            return None
        return DaySample(
            day=self.day,
            water=self.water,
            water_before=self.water_before,
            air=self.air_sum / self.air_seconds if self.air_seconds else None,
            uv=self.uv_sum / self.uv_seconds if self.uv_seconds else None,
            pump_hours=pump_hours,
            ph_start=self.ph_start,
            ph_end=self.ph_end,
            orp_start=self.orp_start,
            orp_end=self.orp_end,
            acid_ml=self.acid_ml,
            chlorine_ml=self.chlorine_ml,
            bather_hours=self.bather_seconds / 3600.0,
            rain_hours=self.rain_seconds / 3600.0,
            in_band=self.band_ok / self.band_total if self.band_total >= 30 else None,
            trouble=self.trouble,
            ph_trusted=self.ph_trusted,
            orp_trusted=self.orp_trusted,
            external_chlorine=self.external_chlorine,
            temperature=self.temperature,
            proposal=self.proposal,
            away=self.away,
        )

    def as_dict(self) -> dict[str, Any]:
        """Serialise."""
        data = asdict(self)
        data["last_tick"] = self.last_tick.isoformat() if self.last_tick else None
        del data["max_gap"]
        return data

    @classmethod
    def from_dict(cls, data: dict[str, Any] | None) -> DayAccumulator:
        """Restore."""
        accumulator = cls()
        if not data:
            return accumulator
        known = asdict(accumulator)
        for key, value in data.items():
            if key in known and key not in ("last_tick", "max_gap"):
                setattr(accumulator, key, value)
        last = data.get("last_tick")
        accumulator.last_tick = datetime.fromisoformat(last) if last else None
        return accumulator


@dataclass
class FiltrationBin:
    """Hours learned for one band of water temperature."""

    hours: float  # hours proposed for this temperature
    streak: int = 0  # stable days in a row at the proposed hours
    days: int = 0  # days learned from
    floor: float | None = None  # a level known to fail, plus the margin
    floor_day: str | None = None


@dataclass
class Learned:
    """What the model learned from one day."""

    models: list[str] = field(default_factory=list)


def _clamp(value: float, limits: tuple[float, float]) -> float:
    return min(max(value, limits[0]), limits[1])


def bin_of(temperature: float) -> str:
    """Key of the temperature band of the filtration table."""
    return str(math.floor(temperature / BIN_WIDTH))


class PoolModel:
    """Everything the smart mode knows about one pool."""

    def __init__(self) -> None:
        """Initialise with the priors."""
        # Change of the water in a day: constant, air minus water, UV index,
        # hours of pump over the typical ones.
        self.thermal = Regression([0.0, 0.15, 0.0, 0.0], floor=0.2)
        # Rise of the pH in a day: constant, water over 25 °C (per 10 °C),
        # hours of pump over the typical ones (per 10 h).
        self.ph = Regression([0.05, 0.0, 0.0], floor=0.02)
        # Fall of the ORP in a day: constant, water over 25 °C (per 10 °C),
        # UV index (per 10), hours of bathers, hours of rain.
        self.chlorine = Regression([30.0, 0.0, 0.0, 0.0, 0.0], floor=10.0)
        self.bins: dict[str, FiltrationBin] = {}
        self.days = 0
        self.last_day: str | None = None
        self.pump_hours = TYPICAL_PUMP_HOURS  # usual hours of pump, learned
        self.imported_days = 0

    def reset(self, models: Iterable[str] | None = None) -> None:
        """Forget everything learned, or only some of the models."""
        if models is None:
            self.__init__()
            return
        fresh = PoolModel()
        for model in models:
            if model == MODEL_FILTRATION:
                self.bins = {}
            elif model in (MODEL_THERMAL, MODEL_PH, MODEL_CHLORINE):
                setattr(self, model, getattr(fresh, model))

    # --- persistence -------------------------------------------------------
    def as_dict(self) -> dict[str, Any]:
        """Serialise."""
        return {
            "version": MODEL_VERSION,
            "thermal": self.thermal.as_dict(),
            "ph": self.ph.as_dict(),
            "chlorine": self.chlorine.as_dict(),
            "bins": {key: asdict(value) for key, value in self.bins.items()},
            "days": self.days,
            "last_day": self.last_day,
            "pump_hours": self.pump_hours,
            "imported_days": self.imported_days,
        }

    def load(self, data: dict[str, Any] | None) -> None:
        """Restore; a model of a newer version is not understood and is dropped."""
        if not data or int(data.get("version", 0)) > MODEL_VERSION:
            return
        self.thermal.load(data.get("thermal"))
        self.ph.load(data.get("ph"))
        self.chlorine.load(data.get("chlorine"))
        self.bins = {}
        for key, value in (data.get("bins") or {}).items():
            try:
                self.bins[str(key)] = FiltrationBin(
                    hours=float(value["hours"]),
                    streak=int(value.get("streak", 0)),
                    days=int(value.get("days", 0)),
                    floor=value.get("floor"),
                    floor_day=value.get("floor_day"),
                )
            except KeyError, TypeError, ValueError:
                continue
        self.days = int(data.get("days", 0))
        self.last_day = data.get("last_day")
        self.pump_hours = float(data.get("pump_hours", TYPICAL_PUMP_HOURS))
        self.imported_days = int(data.get("imported_days", 0))

    # --- features ----------------------------------------------------------
    def _pump_feature(self, pump_hours: float | None) -> float:
        hours = self.pump_hours if pump_hours is None else pump_hours
        return hours - TYPICAL_PUMP_HOURS

    def _thermal_x(
        self, water: float, air: float, uv: float | None, pump_hours: float | None
    ) -> list[float]:
        return [1.0, air - water, uv or 0.0, self._pump_feature(pump_hours)]

    def _ph_x(self, water: float | None, pump_hours: float | None) -> list[float]:
        temperature = REFERENCE_TEMPERATURE if water is None else water
        return [
            1.0,
            (temperature - REFERENCE_TEMPERATURE) / 10.0,
            self._pump_feature(pump_hours) / 10.0,
        ]

    def _chlorine_x(
        self,
        water: float | None,
        uv: float | None,
        bather_hours: float,
        rain_hours: float,
    ) -> list[float]:
        temperature = REFERENCE_TEMPERATURE if water is None else water
        return [
            1.0,
            (temperature - REFERENCE_TEMPERATURE) / 10.0,
            (uv or 0.0) / 10.0,
            bather_hours,
            rain_hours,
        ]

    # --- learning ----------------------------------------------------------
    def learn(
        self,
        sample: DaySample,
        *,
        acid_response: float | None,
        chlorine_response: float | None,
        settings: FiltrationSettings,
        filtration: bool = True,
        only: Iterable[str] | None = None,
    ) -> Learned:
        """Learn from one day.

        ``acid_response`` is the pH one mL of acid takes off and
        ``chlorine_response`` the mV one mL of chlorine adds, as learned by
        the dosing loop; without them the days with doses teach nothing
        about the drift. Readings of a probe that is not trusted are dropped.
        """
        learned = Learned()
        if only is not None:
            # Days learned again by some models only: not new days.
            wanted = set(only)
        else:
            wanted = set(MODELS)
            if sample.day == self.last_day:
                return learned
            self.last_day = sample.day
            self.days += 1
            if sample.pump_hours is not None:
                self.pump_hours += 0.1 * (sample.pump_hours - self.pump_hours)

        if (
            MODEL_THERMAL in wanted
            and sample.water is not None
            and sample.water_before is not None
            and sample.air is not None
        ):
            change = sample.water - sample.water_before
            if abs(change) <= 2 * MAX_DAILY_TEMPERATURE_CHANGE:
                self.thermal.update(
                    self._thermal_x(
                        sample.water_before, sample.air, sample.uv, sample.pump_hours
                    ),
                    change,
                )
                learned.models.append(MODEL_THERMAL)

        if (
            MODEL_PH in wanted
            and sample.ph_trusted
            and sample.ph_start is not None
            and sample.ph_end is not None
            and (sample.acid_ml <= 0 or acid_response is not None)
        ):
            drift = sample.ph_end - sample.ph_start
            drift += sample.acid_ml * (acid_response or 0.0)
            if PH_DRIFT_LIMITS[0] * 2 <= drift <= PH_DRIFT_LIMITS[1] * 2:
                self.ph.update(self._ph_x(sample.water, sample.pump_hours), drift)
                learned.models.append(MODEL_PH)

        if (
            MODEL_CHLORINE in wanted
            and sample.orp_trusted
            and not sample.external_chlorine
            and sample.orp_start is not None
            and sample.orp_end is not None
            and (sample.chlorine_ml <= 0 or chlorine_response is not None)
        ):
            demand = sample.orp_start - sample.orp_end
            demand += sample.chlorine_ml * (chlorine_response or 0.0)
            if CHLORINE_DEMAND_LIMITS[0] * 2 <= demand <= CHLORINE_DEMAND_LIMITS[1] * 2:
                self.chlorine.update(
                    self._chlorine_x(
                        sample.water, sample.uv, sample.bather_hours, sample.rain_hours
                    ),
                    demand,
                )
                learned.models.append(MODEL_CHLORINE)

        if (
            filtration
            and MODEL_FILTRATION in wanted
            and self._learn_filtration(sample, settings)
        ):
            learned.models.append(MODEL_FILTRATION)
        return learned

    def _learn_filtration(
        self, sample: DaySample, settings: FiltrationSettings
    ) -> bool:
        stable = sample.stable
        temperature = sample.temperature
        if (
            stable is None
            or temperature is None
            or sample.pump_hours is None
            or sample.away
            or temperature < settings.winter_temperature
        ):
            return False
        basic, _ = basic_hours(temperature, settings)
        key = bin_of(temperature)
        entry = self.bins.get(key)
        if entry is None:
            entry = self.bins[key] = FiltrationBin(hours=basic)
        entry.days += 1
        lowest = self._lowest(temperature, settings)
        if entry.floor_day is not None and (
            date.fromisoformat(sample.day) - date.fromisoformat(entry.floor_day)
        ) > timedelta(days=FLOOR_VALID_DAYS):
            entry.floor = entry.floor_day = None
        filtered = sample.pump_hours
        at_proposal = filtered <= entry.hours + AT_PROPOSAL_TOLERANCE
        if not stable:
            entry.streak = 0
            if at_proposal:
                # These hours were not enough: more, and never this few again.
                failed = round_hours(filtered)
                entry.floor = failed + STEP_DOWN
                entry.floor_day = sample.day
                entry.hours = failed + STEP_UP
        elif at_proposal:
            entry.streak += 1
            if entry.streak >= STABLE_DAYS_TO_STEP_DOWN:
                entry.streak = 0
                entry.hours -= STEP_DOWN
        else:
            # Stable with more hours than proposed: that proves nothing.
            entry.streak = 0
        entry.hours = min(
            max(entry.hours, lowest, entry.floor or 0.0), settings.max_hours
        )
        return True

    @staticmethod
    def _lowest(temperature: float, settings: FiltrationSettings) -> float:
        """Hard lower limit of the learned hours at a temperature."""
        basic, _ = basic_hours(temperature, settings)
        portion = _clamp(settings.smart_min_share, MIN_SHARE_LIMITS)
        share = math.ceil(basic * portion / HOURS_STEP) * HOURS_STEP
        return max(settings.min_hours, share)

    # --- predictions -------------------------------------------------------
    def smart_hours(
        self, temperature: float, settings: FiltrationSettings
    ) -> tuple[float, bool]:
        """Hours for a water temperature and whether they were learned.

        Never below the configured minimum nor half the basic rule, never
        above the configured maximum; the winter rule is not learned.
        """
        basic, _ = basic_hours(temperature, settings)
        if temperature < settings.winter_temperature:
            return basic, False
        entry = self.bins.get(bin_of(temperature))
        if entry is None or entry.days < 1:
            return basic, False
        hours = round_hours(entry.hours)
        hours = max(hours, self._lowest(temperature, settings), entry.floor or 0.0)
        return min(hours, settings.max_hours), True

    def temperature_change(
        self,
        water: float,
        air: float,
        uv: float | None = None,
        pump_hours: float | None = None,
    ) -> float:
        """Expected change of the water temperature in a day."""
        change = self.thermal.predict(self._thermal_x(water, air, uv, pump_hours))
        return _clamp(
            change, (-MAX_DAILY_TEMPERATURE_CHANGE, MAX_DAILY_TEMPERATURE_CHANGE)
        )

    def ph_drift(self, water: float | None, pump_hours: float | None = None) -> float:
        """Expected rise of the pH in a day with no acid."""
        return _clamp(self.ph.predict(self._ph_x(water, pump_hours)), PH_DRIFT_LIMITS)

    def chlorine_demand(
        self,
        water: float | None,
        uv: float | None = None,
        bather_hours: float = 0.0,
        rain_hours: float = 0.0,
    ) -> float:
        """Expected fall of the ORP in a day with no chlorine, in mV."""
        return _clamp(
            self.chlorine.predict(
                self._chlorine_x(water, uv, bather_hours, rain_hours)
            ),
            CHLORINE_DEMAND_LIMITS,
        )

    # --- confidence --------------------------------------------------------
    def levels(self) -> dict[str, str]:
        """Confidence in each model."""
        days = sum(entry.days for entry in self.bins.values())
        if days < SAMPLES_LOW:
            filtration = LEVEL_LEARNING
        elif days < SAMPLES_MEDIUM:
            filtration = LEVEL_LOW
        elif days < SAMPLES_HIGH:
            filtration = LEVEL_MEDIUM
        else:
            filtration = LEVEL_HIGH
        return {
            MODEL_THERMAL: self.thermal.level(0.5),
            MODEL_PH: self.ph.level(0.05),
            MODEL_CHLORINE: self.chlorine.level(25.0),
            MODEL_FILTRATION: filtration,
        }

    def level(self) -> str:
        """Confidence in the model as a whole: that of its weakest part."""
        return min(self.levels().values(), key=LEVELS.index)

    def parameters(self) -> dict[str, Any]:
        """The learned parameters, in plain numbers."""
        thermal, ph, chlorine = self.thermal.theta, self.ph.theta, self.chlorine.theta
        return {
            "thermal_base": round(thermal[0], 3),
            "thermal_air": round(thermal[1], 3),
            "thermal_uv": round(thermal[2], 3),
            "thermal_pump": round(thermal[3], 3),
            "thermal_samples": self.thermal.samples,
            "thermal_error": round(self.thermal.error, 3),
            "ph_drift_base": round(ph[0], 4),
            "ph_drift_temperature": round(ph[1], 4),
            "ph_drift_pump": round(ph[2], 4),
            "ph_samples": self.ph.samples,
            "ph_error": round(self.ph.error, 4),
            "chlorine_demand_base": round(chlorine[0], 2),
            "chlorine_demand_temperature": round(chlorine[1], 2),
            "chlorine_demand_uv": round(chlorine[2], 2),
            "chlorine_demand_bathers": round(chlorine[3], 2),
            "chlorine_demand_rain": round(chlorine[4], 2),
            "chlorine_samples": self.chlorine.samples,
            "chlorine_error": round(self.chlorine.error, 2),
            "days": self.days,
            "imported_days": self.imported_days,
        }

    def table(self) -> dict[str, float]:
        """Learned hours by temperature band (the lower edge of each band)."""
        return {
            f"{int(key) * BIN_WIDTH:g}": round_hours(entry.hours)
            for key, entry in sorted(self.bins.items(), key=lambda item: int(item[0]))
        }
