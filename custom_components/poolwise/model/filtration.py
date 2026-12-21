"""Filtration hours from the water temperature.

The water probe sits in the pipe, so it only measures the pool while the pump
has been running for a while. ``WaterTemperature`` keeps the last reading
taken with flow; ``DailyTarget`` turns it into the hours of the day and
freezes them; ``RuntimeCounter`` counts the hours actually filtered.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta
import math
from typing import Any

# Why the hours of the day are what they are.
REASON_TEMPERATURE = "temperature"
REASON_WINTER = "winter"
REASON_MINIMUM = "minimum"
REASON_MAXIMUM = "maximum"
REASON_FALLBACK = "fallback"
REASON_AWAY = "away"
REASON_SMART = "smart"
REASON_CHEMISTRY = "chemistry"
REASON_TURNOVER = "turnover"
REASON_RAIN = "rain"
REASON_WEATHER = "weather"  # hours a weather episode adds
REASON_AUTOMATIC = "automatic"
REASON_MANUAL = "manual"

FILTRATION_REASONS = [
    REASON_TEMPERATURE,
    REASON_WINTER,
    REASON_MINIMUM,
    REASON_MAXIMUM,
    REASON_FALLBACK,
    REASON_AWAY,
    REASON_SMART,
    REASON_CHEMISTRY,
    REASON_TURNOVER,
    REASON_RAIN,
    REASON_WEATHER,
    REASON_AUTOMATIC,
    REASON_MANUAL,
]

HOURS_STEP = 0.5

# Hours kept free before the deadline when the chemistry raises the
# guaranteed hours: the pump is not asked to run to the very last minute.
CHEMISTRY_FIT_MARGIN = 0.25


@dataclass(frozen=True)
class FiltrationSettings:
    """Parameters of the basic rule."""

    divisor: float = 2.0
    min_hours: float = 2.0
    max_hours: float = 12.0
    winter_temperature: float = 15.0
    winter_hours: float = 2.0
    solar_extra_hours: float = 2.0
    fallback_hours: float = 6.0
    away_hours: float = 2.0
    recalc_delta: float = 2.0
    chemistry_extra_hours: float = 1.0
    # The most hours a day that the chemistry may add, and whether they are
    # guaranteed (from the grid if need be) or only offered with surplus.
    chemistry_max_extra_hours: float = 2.0
    chemistry_grid: bool = True
    # The smart mode never proposes less than this share of the basic rule.
    smart_min_share: float = 0.5


def round_up_hours(hours: float) -> float:
    """Round up to the step of the hours: a floor is never rounded below."""
    return math.ceil(hours / HOURS_STEP - 1e-9) * HOURS_STEP


def round_hours(hours: float) -> float:
    """Round to the half hour."""
    return round(hours / HOURS_STEP) * HOURS_STEP


def basic_hours(temperature: float, settings: FiltrationSettings) -> tuple[float, str]:
    """Guaranteed hours of the basic rule (temperature / divisor) and why."""
    if temperature < settings.winter_temperature:
        return settings.winter_hours, REASON_WINTER
    hours = round_hours(temperature / settings.divisor)
    if hours <= settings.min_hours:
        return settings.min_hours, REASON_MINIMUM
    if hours >= settings.max_hours:
        return settings.max_hours, REASON_MAXIMUM
    return hours, REASON_TEMPERATURE


@dataclass
class WaterTemperature:
    """Last water temperature measured with the pump running long enough."""

    value: float | None = None
    measured_at: datetime | None = None

    def update(
        self,
        now: datetime,
        reading: float | None,
        running_since: datetime | None,
        min_run: timedelta,
    ) -> bool:
        """Keep ``reading`` if the pump has run for ``min_run``; tell whether it did."""
        if reading is None or running_since is None:
            return False
        if now - running_since < min_run:
            return False
        self.value = reading
        self.measured_at = now
        return True

    def is_stale(self, now: datetime, max_age: timedelta) -> bool:
        """Whether there is no reading, or it is older than ``max_age``."""
        return self.measured_at is None or now - self.measured_at > max_age

    def as_dict(self) -> dict[str, Any]:
        """Serialise."""
        return {
            "value": self.value,
            "measured_at": self.measured_at.isoformat() if self.measured_at else None,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any] | None) -> WaterTemperature:
        """Restore."""
        if not data:
            return cls()
        measured = data.get("measured_at")
        return cls(
            value=data.get("value"),
            measured_at=datetime.fromisoformat(measured) if measured else None,
        )


def filtration_day(now_local: datetime, day_start: time) -> date:
    """Date of the filtration day ``now_local`` belongs to."""
    shifted = now_local - timedelta(
        hours=day_start.hour, minutes=day_start.minute, seconds=day_start.second
    )
    return shifted.date()


def day_start_datetime(day: date, day_start: time, tzinfo: Any) -> datetime:
    """Local date and time at which the filtration day ``day`` starts."""
    return datetime.combine(day, day_start, tzinfo=tzinfo)


def deadline_datetime(
    day: date, day_start: time, deadline: time, tzinfo: Any
) -> datetime:
    """First occurrence of ``deadline`` after the start of the filtration day."""
    start = day_start_datetime(day, day_start, tzinfo)
    candidate = datetime.combine(day, deadline, tzinfo=tzinfo)
    if candidate <= start:
        candidate += timedelta(days=1)
    return candidate


@dataclass
class DailyTarget:
    """Hours of one filtration day, frozen when the day starts."""

    day: date | None = None
    guaranteed: float = 0.0
    maximum: float = 0.0
    reason: str = REASON_FALLBACK
    temperature: float | None = None  # temperature the hours were computed from
    away: bool = False
    smart: bool = False
    chemistry_extra: float = 0.0  # hours added because chemistry needs flow
    # The part of them that is guaranteed: what still fitted before the
    # deadline when they were asked for. The rest only raises the maximum.
    chemistry_fit: float = 0.0
    base: float = 0.0  # hours before the chemistry extra
    base_reason: str = REASON_FALLBACK
    # Hours of one full turnover of the water (times the turnovers wanted a
    # day): the guaranteed hours never go below them. 0: no floor.
    floor: float = 0.0
    rain_extra: float = 0.0  # hours added after a heavy rain
    # The automatic mode worked the base out (weather and quality included).
    automatic: bool = False
    # Hours the automatic mode asked for during the day that no longer fitted
    # before the deadline: they only raise the maximum, and can go down.
    pending: float = 0.0
    manual: bool = False  # the base is the hours forced by the user

    @property
    def chemistry_guaranteed(self) -> float:
        """Hours the chemistry adds to the guaranteed hours."""
        return max(self.guaranteed - self.base, 0.0) if self.chemistry_fit else 0.0

    @property
    def chemistry_to_maximum(self) -> float:
        """Hours the chemistry adds to the maximum hours only."""
        return max(self.chemistry_extra - self.chemistry_guaranteed, 0.0)

    def needs_recalculation(
        self,
        day: date,
        temperature: float | None,
        away: bool,
        smart: bool,
        settings: FiltrationSettings,
    ) -> bool:
        """Whether the frozen hours are no longer valid."""
        if self.day != day:
            return True
        if self.away != away or self.smart != smart:
            return True
        if temperature is None:
            return False  # the reading went stale during the day: keep the hours
        if self.temperature is None:
            return True  # frozen on the fallback and a valid reading arrived
        return abs(temperature - self.temperature) >= settings.recalc_delta

    def freeze(
        self,
        day: date,
        temperature: float | None,
        away: bool,
        settings: FiltrationSettings,
        smart_hours: float | None = None,
        floor: float = 0.0,
        rain_extra: float = 0.0,
        planned: float | None = None,
        extra_reason: str = REASON_RAIN,
    ) -> None:
        """Compute and freeze the hours of ``day``.

        ``planned`` are the hours of the automatic mode, already inside
        their limits: they replace the rule, the turnover floor and the
        rain extra, which the automatic mode has counted itself.

        ``floor`` are the hours the water needs for the turnovers wanted a
        day: the guaranteed hours never go below it, whatever the rule says.
        ``rain_extra`` are hours added on top after a heavy rain or around
        another weather episode; ``extra_reason`` says which.

        ``temperature`` is None when the last valid reading is too old.
        ``smart_hours`` replaces the basic rule when the smart mode acts; the
        caller has already kept it within its safety limits.
        """
        if self.day != day:
            self.chemistry_extra = 0.0
            self.chemistry_fit = 0.0
        self.day = day
        self.away = away
        self.smart = smart_hours is not None
        self.temperature = temperature
        self.manual = False
        self.pending = 0.0
        self.automatic = planned is not None and not away and temperature is not None
        if self.automatic:
            self.floor = floor
            self.rain_extra = 0.0
            self.base = min(max(round_hours(planned), 0.0), 24.0)
            self.base_reason = REASON_AUTOMATIC
            self._apply(settings)
            return
        if away:
            base, reason = settings.away_hours, REASON_AWAY
        elif temperature is None:
            base, reason = settings.fallback_hours, REASON_FALLBACK
        elif smart_hours is not None:
            base = min(
                max(round_hours(smart_hours), settings.min_hours), settings.max_hours
            )
            reason = REASON_SMART
        else:
            base, reason = basic_hours(temperature, settings)
        self.floor = floor
        self.rain_extra = rain_extra
        if floor > base:
            base, reason = min(round_up_hours(floor), 24.0), REASON_TURNOVER
        if rain_extra > 0:
            base, reason = min(base + rain_extra, 24.0), extra_reason
        self.base = base
        self.base_reason = reason
        self._apply(settings)

    def _apply(self, settings: FiltrationSettings) -> None:
        """Derive the published hours from the base and the chemistry extra."""
        guaranteed, reason = self.base, self.base_reason
        extra = min(self.chemistry_extra, settings.chemistry_max_extra_hours)
        fit = min(self.chemistry_fit, extra) if settings.chemistry_grid else 0.0
        if fit > 0:
            ceiling = 24.0 if self.manual else settings.max_hours
            raised = min(self.base + fit, max(ceiling, self.base))
            if raised > guaranteed:
                guaranteed, reason = raised, REASON_CHEMISTRY
        # What is not guaranteed (it did not fit before the deadline, or the
        # extra is only wanted with surplus) raises the maximum instead.
        surplus_extra = max(extra - (guaranteed - self.base), 0.0)
        self.guaranteed = guaranteed
        self.reason = reason
        self.maximum = (
            guaranteed
            if self.away and reason == REASON_AWAY
            else min(
                guaranteed + settings.solar_extra_hours + surplus_extra + self.pending,
                24.0,
            )
        )

    def force(
        self, day: date, hours: float, settings: FiltrationSettings, extras: bool
    ) -> None:
        """Manual mode: ``hours`` replace the guaranteed hours of ``day``.

        The maximum is them plus the solar extra. With ``extras`` the urgent
        chemistry may still add hours on top; without it nothing does.
        """
        if self.day != day or not extras:
            self.chemistry_extra = 0.0
            self.chemistry_fit = 0.0
        self.day = day
        self.manual = True
        self.automatic = False
        self.smart = False
        self.away = False
        self.pending = 0.0
        self.floor = 0.0
        self.rain_extra = 0.0
        self.base = min(max(round_hours(hours), 0.0), 24.0)
        self.base_reason = REASON_MANUAL
        self._apply(settings)

    def replan(
        self,
        wanted: float,
        settings: FiltrationSettings,
        filtered: float,
        hours_left: float | None,
    ) -> bool:
        """The automatic mode wants ``wanted`` hours now, the day under way.

        More hours are guaranteed only as far as they still fit before the
        deadline (see ``_raise_chemistry``); the rest goes to the maximum.
        Hours already guaranteed are never taken back: only the part that
        was waiting in the maximum goes down. Returns whether the guaranteed
        hours were raised.
        """
        if self.day is None or not self.automatic:
            return False
        before, pending = self.base, 0.0
        if wanted > self.base:
            if hours_left is None:
                reachable = wanted
            elif hours_left <= 0:
                reachable = self.base
            else:
                reachable = filtered + max(hours_left - CHEMISTRY_FIT_MARGIN, 0.0)
                reachable = math.floor(reachable / HOURS_STEP + 1e-9) * HOURS_STEP
            self.base = max(self.base, min(wanted, reachable))
            pending = wanted - self.base
        if self.base == before and pending == self.pending:
            return False
        self.pending = pending
        self._apply(settings)
        return self.base > before

    def _raise_chemistry(
        self,
        wanted: float,
        settings: FiltrationSettings,
        filtered: float,
        hours_left: float | None,
    ) -> None:
        """Take ``wanted`` extra hours; guarantee only what still fits.

        ``hours_left`` is the time from now to the deadline (None: no
        deadline to respect). The guaranteed hours can only be raised up to
        what the pump can still reach before it, with a margin: the hours
        already filtered plus the time left. After the deadline nothing more
        is guaranteed. What was guaranteed earlier in the day stays.
        """
        self.chemistry_extra = wanted
        if hours_left is None:
            fit = wanted
        elif hours_left <= 0:
            fit = 0.0
        else:
            reachable = filtered + max(hours_left - CHEMISTRY_FIT_MARGIN, 0.0)
            reachable = math.floor(reachable / HOURS_STEP + 1e-9) * HOURS_STEP
            fit = min(max(reachable - self.base, 0.0), wanted)
        self.chemistry_fit = max(self.chemistry_fit, fit)
        self._apply(settings)

    def request_circulation(
        self,
        filtered: float,
        settings: FiltrationSettings,
        hours_left: float | None = None,
    ) -> bool:
        """Chemistry needs flow and the guaranteed hours are done: add some.

        ``hours_left`` is the time to the deadline: see ``_raise_chemistry``.
        Returns whether the hours were raised.
        """
        if self.day is None or filtered < self.guaranteed:
            return False
        if self.guaranteed >= (24.0 if self.manual else settings.max_hours):
            return False
        done_over_base = max(filtered - self.base, 0.0)
        wanted = (
            math.ceil(done_over_base / HOURS_STEP) * HOURS_STEP
            + settings.chemistry_extra_hours
        )
        wanted = min(wanted, settings.chemistry_max_extra_hours)
        if wanted <= self.chemistry_extra:
            return False
        self._raise_chemistry(wanted, settings, filtered, hours_left)
        return True

    def request_chemistry(
        self,
        extra: float,
        settings: FiltrationSettings,
        filtered: float = 0.0,
        hours_left: float | None = None,
    ) -> bool:
        """A correction does not fit in the hours of the day: add some now.

        Unlike ``request_circulation`` this does not wait for the guaranteed
        hours to be done, so that whoever plans the pump knows in time. The
        extra never goes down during the day and never over its maximum.
        ``filtered`` are the hours done today and ``hours_left`` the time to
        the deadline: see ``_raise_chemistry``.
        Returns whether the hours were raised.
        """
        if self.day is None or extra <= 0:
            return False
        wanted = min(
            math.ceil(extra / HOURS_STEP - 1e-9) * HOURS_STEP,
            settings.chemistry_max_extra_hours,
        )
        if wanted <= self.chemistry_extra:
            return False
        self._raise_chemistry(wanted, settings, filtered, hours_left)
        return True

    def as_dict(self) -> dict[str, Any]:
        """Serialise."""
        return {
            "day": self.day.isoformat() if self.day else None,
            "guaranteed": self.guaranteed,
            "maximum": self.maximum,
            "reason": self.reason,
            "temperature": self.temperature,
            "away": self.away,
            "smart": self.smart,
            "floor": self.floor,
            "rain_extra": self.rain_extra,
            "automatic": self.automatic,
            "pending": self.pending,
            "manual": self.manual,
            "chemistry_extra": self.chemistry_extra,
            "chemistry_fit": self.chemistry_fit,
            "base": self.base,
            "base_reason": self.base_reason,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any] | None) -> DailyTarget:
        """Restore."""
        if not data:
            return cls()
        day = data.get("day")
        guaranteed = float(data.get("guaranteed", 0.0))
        base = float(data.get("base", guaranteed))
        return cls(
            day=date.fromisoformat(day) if day else None,
            guaranteed=guaranteed,
            maximum=float(data.get("maximum", 0.0)),
            reason=data.get("reason", REASON_FALLBACK),
            temperature=data.get("temperature"),
            away=bool(data.get("away", False)),
            smart=bool(data.get("smart", False)),
            chemistry_extra=float(data.get("chemistry_extra", 0.0)),
            # Saved by an older version: what it had guaranteed stays.
            chemistry_fit=float(data.get("chemistry_fit", max(guaranteed - base, 0.0))),
            base=base,
            base_reason=data.get("base_reason", data.get("reason", REASON_FALLBACK)),
            floor=float(data.get("floor", 0.0)),
            rain_extra=float(data.get("rain_extra", 0.0)),
            automatic=bool(data.get("automatic", False)),
            pending=float(data.get("pending", 0.0)),
            manual=bool(data.get("manual", False)),
        )


HISTORY_DAYS = 400


@dataclass
class RuntimeCounter:
    """Hours the pump has run in the current filtration day."""

    day: date | None = None
    seconds: float = 0.0
    last_update: datetime | None = None
    was_running: bool = False
    history: dict[str, float] = field(default_factory=dict)  # ISO day -> hours

    # A gap longer than this between two updates is not counted: Home
    # Assistant was stopped and nobody knows what the pump did.
    max_gap: timedelta = timedelta(minutes=10)

    @property
    def hours(self) -> float:
        """Hours filtered in the current day."""
        return self.seconds / 3600.0

    def update(self, now: datetime, day: date, running: bool) -> None:
        """Add the time since the last update if the pump was running."""
        if self.day is None:
            self.day = day
        if self.last_update is not None and self.was_running:
            elapsed = now - self.last_update
            if timedelta(0) < elapsed <= self.max_gap:
                self.seconds += elapsed.total_seconds()
        if day != self.day:
            self.history[self.day.isoformat()] = round(self.hours, 3)
            for old in sorted(self.history)[:-HISTORY_DAYS]:
                del self.history[old]
            self.day = day
            self.seconds = 0.0
        self.last_update = now
        self.was_running = running

    def as_dict(self) -> dict[str, Any]:
        """Serialise."""
        return {
            "day": self.day.isoformat() if self.day else None,
            "seconds": self.seconds,
            "last_update": self.last_update.isoformat() if self.last_update else None,
            "was_running": self.was_running,
            "history": dict(self.history),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any] | None) -> RuntimeCounter:
        """Restore."""
        if not data:
            return cls()
        day = data.get("day")
        last = data.get("last_update")
        return cls(
            day=date.fromisoformat(day) if day else None,
            seconds=float(data.get("seconds", 0.0)),
            last_update=datetime.fromisoformat(last) if last else None,
            was_running=bool(data.get("was_running", False)),
            history=dict(data.get("history", {})),
        )
