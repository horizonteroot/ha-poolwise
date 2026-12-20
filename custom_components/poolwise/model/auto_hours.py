"""Hours a pool needs from its water and from the weather of the day.

Pure arithmetic of the automatic filtration mode:

    hours = base x weather factor + quality adjustment

kept between the configured minimum and maximum, and never under one full
turnover of the water nor under the winter hours.

- The *base* is the water temperature rule, or what the model learned.
- The *weather factor* grows with the sun of the day (its irradiation in
  kWh/m2, or the UV index when there is no irradiance) and with the heat of
  the air. It never goes below 1: a dull day does not take hours away.
- The *quality adjustment* adds hours when the water asks for them (ORP low
  or falling, pH out of its band, bathers, rain, high cyanuric acid) and
  takes a little away after several stable days.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any

from .filtration import HOURS_STEP, round_hours, round_up_hours

BASIS_IRRADIATION = "irradiation"
BASIS_UV = "uv"

LEVEL_LOW = "low"
LEVEL_MEDIUM = "medium"
LEVEL_HIGH = "high"
WEATHER_LEVELS = [LEVEL_LOW, LEVEL_MEDIUM, LEVEL_HIGH]
MEDIUM_FROM = 0.05  # increase of the factor from which the day is "medium"
HIGH_FROM = 0.20

# A day with a warm night counts as hotter than its maximum alone says: the
# mean of a day is usually this far below its maximum.
DAY_MEAN_BELOW_MAX = 4.0

REASON_ORP_LOW = "orp_low"
REASON_ORP_FALLING = "orp_falling"
REASON_PH_OUT = "ph_out_of_range"
REASON_BATHERS = "bathers"
REASON_RAIN = "rain"
REASON_CYA = "cyanuric_acid_high"
REASON_STABLE = "stable"
QUALITY_REASONS = [
    REASON_ORP_LOW,
    REASON_ORP_FALLING,
    REASON_PH_OUT,
    REASON_BATHERS,
    REASON_RAIN,
    REASON_CYA,
    REASON_STABLE,
]

ORP_LOW_HOURS = 1.0
ORP_FALLING_HOURS = 0.5
PH_OUT_HOURS = 0.5
BATHERS_HOURS = 0.5
BATHERS_MANY_HOURS = 1.0
BATHERS_FROM = 0.25  # h of bathing from which the day gets more hours
BATHERS_MANY_FROM = 2.0
CYA_HOURS = 0.5

LIMIT_MINIMUM = "minimum"
LIMIT_MAXIMUM = "maximum"
LIMIT_TURNOVER = "turnover"
LIMIT_WINTER = "winter"
LIMITS = [LIMIT_MINIMUM, LIMIT_MAXIMUM, LIMIT_TURNOVER, LIMIT_WINTER]

# What the model may move the factor of a kind of day by, and how fast.
LEARNED_LIMITS = (-0.10, 0.20)
LEARNED_STEP_UP = 0.05
LEARNED_STEP_DOWN = 0.025
STABLE_DAYS_TO_STEP_DOWN = 3


@dataclass(frozen=True)
class WeatherSettings:
    """Coefficients of the weather factor."""

    uv_low: float = 3.0  # no adjustment up to this UV index
    uv_high: float = 8.0  # the whole increase from this UV index
    irradiation_low: float = 4.0  # kWh/m2 a day
    irradiation_high: float = 7.0
    max_increase: float = 0.30  # what the sun adds at most
    air_threshold: float = 28.0  # degC
    air_increase: float = 0.02  # per degC over the threshold
    air_max_increase: float = 0.10


@dataclass(frozen=True)
class QualitySettings:
    """Limits of the quality adjustment."""

    max_extra: float = 2.0  # h
    max_reduction: float = 1.0  # h
    stable_days: int = 3
    rain_extra: float = 1.0  # h after a heavy rain


@dataclass(frozen=True)
class DayWeather:
    """The weather of a day: what was measured plus what is still expected."""

    irradiation: float | None = None  # kWh/m2 of the whole day
    uv_max: float | None = None
    uv_mean: float | None = None  # of the hours of sun
    air_max: float | None = None
    air_mean: float | None = None

    @property
    def available(self) -> bool:
        """Whether anything is known about the day."""
        return any(
            value is not None for value in (self.irradiation, self.uv_max, self.air_max)
        )


@dataclass(frozen=True)
class WeatherFactor:
    """The factor of a day and where it comes from."""

    factor: float = 1.0
    radiation: float = 0.0  # increase from the sun
    air: float = 0.0  # increase from the heat
    learned: float = 0.0  # what the model moved it by
    basis: str | None = None  # irradiation or uv
    level: str = LEVEL_LOW


@dataclass(frozen=True)
class QualityInputs:
    """What the water says today."""

    orp_low: bool = False
    orp_falling: bool = False
    ph_out: bool = False
    bather_hours: float = 0.0
    rain: bool = False
    cya_high: bool = False
    stable_days: int = 0  # days in a row stable and in range
    in_range: bool = False  # pH and ORP known and in their bands now


@dataclass(frozen=True)
class QualityAdjustment:
    """Hours the quality of the water adds (or takes away) and why."""

    hours: float = 0.0
    reasons: tuple[str, ...] = ()


@dataclass(frozen=True)
class AutomaticHours:
    """The hours of the automatic mode and the limit that shaped them."""

    hours: float
    raw: float  # before the limits and the rounding
    limit: str | None = None


def _ramp(value: float, low: float, high: float) -> float:
    """0 up to ``low``, 1 from ``high``, a straight line between them."""
    if high <= low:
        return 1.0 if value >= high else 0.0
    return min(max((value - low) / (high - low), 0.0), 1.0)


def effective_uv(uv_max: float, uv_mean: float | None) -> float:
    """UV index that stands for a day.

    Under a clear sky the mean of the hours of sun is about half the
    maximum; a day whose mean is much lower had its peak only for a moment
    and counts as less.
    """
    if uv_mean is None:
        return uv_max
    return min(uv_max, (uv_max + 2.0 * uv_mean) / 2.0)


def effective_air(air_max: float, air_mean: float | None) -> float:
    """Air temperature that stands for a day (see ``DAY_MEAN_BELOW_MAX``)."""
    if air_mean is None:
        return air_max
    return (air_max + air_mean + DAY_MEAN_BELOW_MAX) / 2.0


def weather_level(increase: float) -> str:
    """Kind of day by what its weather adds."""
    if increase >= HIGH_FROM:
        return LEVEL_HIGH
    if increase >= MEDIUM_FROM:
        return LEVEL_MEDIUM
    return LEVEL_LOW


def weather_factor(
    weather: DayWeather,
    settings: WeatherSettings,
    learned: dict[str, float] | None = None,
    prefer_uv: bool = False,
) -> WeatherFactor:
    """Factor of a day.

    The irradiation is used when there is one, else the UV index;
    ``prefer_uv`` puts the UV index first (the irradiation is only an
    estimate from the position of the sun). ``learned`` is what the model
    moves the factor of each kind of day by.
    """
    radiation, basis = 0.0, None
    bases = (
        [BASIS_UV, BASIS_IRRADIATION] if prefer_uv else [BASIS_IRRADIATION, BASIS_UV]
    )
    for candidate in bases:
        if candidate == BASIS_IRRADIATION and weather.irradiation is not None:
            share = _ramp(
                weather.irradiation, settings.irradiation_low, settings.irradiation_high
            )
        elif candidate == BASIS_UV and weather.uv_max is not None:
            share = _ramp(
                effective_uv(weather.uv_max, weather.uv_mean),
                settings.uv_low,
                settings.uv_high,
            )
        else:
            continue
        radiation, basis = share * settings.max_increase, candidate
        break
    air = 0.0
    if weather.air_max is not None:
        over = effective_air(weather.air_max, weather.air_mean) - settings.air_threshold
        air = min(max(over, 0.0) * settings.air_increase, settings.air_max_increase)
    level = weather_level(radiation + air)
    moved = (learned or {}).get(level, 0.0) if weather.available else 0.0
    factor = max(1.0 + radiation + air + moved, 1.0)
    return WeatherFactor(
        factor=round(factor, 3),
        radiation=round(radiation, 3),
        air=round(air, 3),
        learned=round(factor - 1.0 - radiation - air, 3),
        basis=basis,
        level=level,
    )


def quality_adjustment(
    inputs: QualityInputs, settings: QualitySettings
) -> QualityAdjustment:
    """Hours the water asks for today, or gives back after stable days."""
    added: list[tuple[str, float]] = []
    if inputs.orp_low:
        added.append((REASON_ORP_LOW, ORP_LOW_HOURS))
    elif inputs.orp_falling:
        added.append((REASON_ORP_FALLING, ORP_FALLING_HOURS))
    if inputs.ph_out:
        added.append((REASON_PH_OUT, PH_OUT_HOURS))
    if inputs.bather_hours >= BATHERS_MANY_FROM:
        added.append((REASON_BATHERS, BATHERS_MANY_HOURS))
    elif inputs.bather_hours >= BATHERS_FROM:
        added.append((REASON_BATHERS, BATHERS_HOURS))
    if inputs.rain and settings.rain_extra > 0:
        added.append((REASON_RAIN, settings.rain_extra))
    if inputs.cya_high:
        added.append((REASON_CYA, CYA_HOURS))
    if added:
        hours = min(sum(hours for _, hours in added), max(settings.max_extra, 0.0))
        return QualityAdjustment(hours, tuple(reason for reason, _ in added))
    if (
        inputs.in_range
        and settings.stable_days > 0
        and settings.max_reduction > 0
        and inputs.stable_days >= settings.stable_days
    ):
        periods = inputs.stable_days // settings.stable_days
        reduction = min(periods * HOURS_STEP, settings.max_reduction)
        return QualityAdjustment(-reduction, (REASON_STABLE,))
    return QualityAdjustment()


def automatic_hours(
    base: float,
    factor: float,
    quality: float,
    *,
    min_hours: float,
    max_hours: float,
    floor: float = 0.0,
    winter_hours: float | None = None,
) -> AutomaticHours:
    """Guaranteed hours of the automatic mode, inside their limits.

    ``floor`` are the hours of the turnovers wanted a day (0: not known).
    ``winter_hours`` is given when the water is under the winter threshold:
    the winter hours are then the lower limit instead of the minimum hours.
    """
    raw = base * factor + quality
    hours, limit = round_hours(raw), None
    if hours > max_hours:
        hours, limit = max_hours, LIMIT_MAXIMUM
    if winter_hours is not None:
        if hours < winter_hours:
            hours, limit = winter_hours, LIMIT_WINTER
    elif hours < min_hours:
        hours, limit = min_hours, LIMIT_MINIMUM
    if floor > hours:
        hours, limit = min(round_up_hours(floor), 24.0), LIMIT_TURNOVER
    return AutomaticHours(hours=min(hours, 24.0), raw=round(raw, 2), limit=limit)


@dataclass
class WeatherLearning:
    """What the model learned about each kind of day.

    A day that was not stable with the hours it was given asks for more on
    days like it; several stable days in a row at those hours allow a
    little less. Days that got more hours than asked for prove nothing.
    """

    deltas: dict[str, float] = field(default_factory=dict)
    streaks: dict[str, int] = field(default_factory=dict)
    days: dict[str, int] = field(default_factory=dict)

    def learn(self, level: str, stable: bool | None, at_proposal: bool) -> bool:
        """Learn from a day that ended; tell whether anything was learned."""
        if stable is None or level not in WEATHER_LEVELS:
            return False
        self.days[level] = self.days.get(level, 0) + 1
        delta = self.deltas.get(level, 0.0)
        if not stable:
            self.streaks[level] = 0
            if at_proposal:
                delta += LEARNED_STEP_UP
        elif at_proposal:
            self.streaks[level] = self.streaks.get(level, 0) + 1
            if self.streaks[level] >= STABLE_DAYS_TO_STEP_DOWN:
                self.streaks[level] = 0
                delta -= LEARNED_STEP_DOWN
        else:
            self.streaks[level] = 0
        self.deltas[level] = round(
            min(max(delta, LEARNED_LIMITS[0]), LEARNED_LIMITS[1]), 3
        )
        return True

    def reset(self) -> None:
        """Forget everything."""
        self.deltas, self.streaks, self.days = {}, {}, {}

    def as_dict(self) -> dict[str, Any]:
        """Serialise."""
        return asdict(self)

    def load(self, data: dict[str, Any] | None) -> None:
        """Restore."""
        if not data:
            return
        for name in ("deltas", "streaks", "days"):
            values = data.get(name) or {}
            kind = float if name == "deltas" else int
            setattr(
                self,
                name,
                {k: kind(v) for k, v in values.items() if k in WEATHER_LEVELS},
            )


# --- manual mode ------------------------------------------------------------
DURATION_UNTIL_CHANGED = "until_changed"
DURATION_TODAY = "today"
DURATION_DAYS = "days"
DURATIONS = [DURATION_UNTIL_CHANGED, DURATION_TODAY, DURATION_DAYS]


def forced_days(duration: str, days: float) -> int | None:
    """Filtration days the forced hours last (None: until they are changed)."""
    if duration == DURATION_TODAY:
        return 1
    if duration == DURATION_DAYS:
        return max(round(days), 1)
    return None
