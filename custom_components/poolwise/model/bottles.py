"""Product bottles: what is left from the cumulative counter of the doser.

The dosing controller publishes the total volume dosed by each peristaltic
pump, and only the increments of that counter are used. The counter is not
always monotonic:

- it goes back to zero when the controller restarts or is cleared; what it
  shows afterwards was dosed after the restart and is counted;
- some controllers move it to an arbitrary lower value when a dose starts in
  another mode (seen: 800.0 mL, then 729.65 mL and growing from there). That
  is not a restart: nothing like that volume can have been dosed since the
  last reading, so the new value becomes the base and nothing is counted for
  the jump.

The two are told apart by what the pump can physically have dosed since the
last reading: its highest flow rate times the time elapsed. The same bound
caps every increment when the time the pump has been running is known.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
import math
from statistics import median
from typing import Any

AVERAGE_DAYS = 14
DAILY_HISTORY_DAYS = 400
DEFAULT_MAX_RATE = 105.0  # mL/min, the most an Atlas EZO-PMP delivers
MIN_HISTORY_DAYS = 7  # days of history before "days left" can warn
OUTLIER_FACTOR = 2.0  # a day counts at most this many times the usual one

RESTART_MARGIN = 1.5  # over what the pump can dose in the time elapsed
RESTART_SLACK_ML = 5.0
UNKNOWN_ELAPSED = timedelta(minutes=1)  # assumed when the last reading has no time
MAX_ELAPSED = timedelta(minutes=30)  # a longer gap proves nothing more
PUMP_SLACK = timedelta(minutes=2)  # the pump state and the counter arrive apart
PUMP_MARGIN = 1.2
JUMPS_KEPT = 10
UNCONFIRMED_KEPT = 20

DECISION_RESTART = "restart"
DECISION_REBASE = "rebase"
DECISION_CAPPED = "capped"

REASON_PERCENT = "percent"
REASON_DAYS = "days"

FLOW_SAMPLES_KEPT = 20
FLOW_MIN_SECONDS = 30.0
FLOW_MIN_VOLUME = 5.0
FLOW_SAMPLES_TO_TRUST = 3
FLOW_MARGIN = 1.15


@dataclass
class FlowRate:
    """Real flow rate of a peristaltic pump, learned from its doses."""

    samples: list[float] = field(default_factory=list)  # mL/min

    def add(self, volume_ml: float, seconds: float) -> float | None:
        """Learn from a dose: the volume of the counter over the pump time."""
        if volume_ml < FLOW_MIN_VOLUME or seconds < FLOW_MIN_SECONDS:
            return None
        rate = volume_ml / (seconds / 60.0)
        if not math.isfinite(rate) or rate <= 0:
            return None
        self.samples.append(round(rate, 2))
        del self.samples[:-FLOW_SAMPLES_KEPT]
        return rate

    @property
    def typical(self) -> float | None:
        """Usual flow rate (the median of the doses)."""
        return median(self.samples) if self.samples else None

    @property
    def maximum(self) -> float | None:
        """Highest flow rate seen, with a margin; None until it can be trusted.

        A pump can have more than one regime (a slow "volume over time" and
        a fast "volume" mode): the bound must cover the fastest.
        """
        if len(self.samples) < FLOW_SAMPLES_TO_TRUST:
            return None
        return max(self.samples) * FLOW_MARGIN

    def bound(self, configured: float) -> float:
        """Flow rate to bound the counter with: the learned one if known."""
        return self.maximum or configured

    def as_dict(self) -> dict[str, Any]:
        """Serialise."""
        return {"samples": list(self.samples)}

    @classmethod
    def from_dict(cls, data: dict[str, Any] | None) -> FlowRate:
        """Restore."""
        return cls(samples=[float(v) for v in (data or {}).get("samples", [])])


@dataclass
class Bottle:
    """One product bottle."""

    capacity_ml: float = 20000.0
    consumed_ml: float = 0.0
    total_ml: float = 0.0  # dosed since PoolWise was installed, never reset
    last_counter: float | None = None
    last_counter_at: datetime | None = None
    replaced_on: date | None = None
    daily: dict[str, float] = field(default_factory=dict)  # ISO day -> mL
    # The part of ``daily`` that was dosed by hand or by something else.
    daily_manual: dict[str, float] = field(default_factory=dict)
    tracked_since: date | None = None
    low_notified: bool = False
    empty_notified: bool = False
    jumps: list[dict[str, Any]] = field(default_factory=list)
    # Doses the counter counted but that had no effect on the water: maybe
    # the pump turned without taking any liquid. Kept apart so the user can
    # give them back to the bottle.
    unconfirmed: list[dict[str, Any]] = field(default_factory=list)
    manufactured_on: date | None = None  # of the product, when it is known

    def update(
        self,
        counter: float | None,
        today: date,
        now: datetime | None = None,
        *,
        manual: bool = False,
        max_rate: float = DEFAULT_MAX_RATE,
        pump_seconds: float | None = None,
        learned_rate: float | None = None,
    ) -> float:
        """Take a new reading of the cumulative counter; return what was dosed.

        ``max_rate`` is the highest flow rate of the pump in mL/min and
        ``pump_seconds`` the time it has been running since the last reading
        (None when the controller does not tell). ``manual`` marks a volume
        that was not dosed by the automatic loop. ``learned_rate`` is the
        real flow rate of the pump when it has been learned: what a counter
        that restarted shows is bounded with it, while an ordinary rise is
        only bounded with ``max_rate``, so a faster dosing mode seen for the
        first time is not cut.
        """
        if counter is None or counter < 0:
            return 0.0
        if self.tracked_since is None:
            self.tracked_since = today
        previous, previous_at = self.last_counter, self.last_counter_at
        self.last_counter = counter
        self.last_counter_at = now
        if previous is None:
            return 0.0

        pump_minutes: float | None = None
        if pump_seconds is not None:
            pump_time = timedelta(seconds=max(pump_seconds, 0.0)) + PUMP_SLACK
            pump_minutes = pump_time.total_seconds() / 60.0
        rate = max_rate

        if counter < previous:
            elapsed = UNKNOWN_ELAPSED
            if now is not None and previous_at is not None:
                elapsed = min(max(now - previous_at, timedelta(0)), MAX_ELAPSED)
            limit = (
                max_rate * elapsed.total_seconds() / 60.0 * RESTART_MARGIN
                + RESTART_SLACK_ML
            )
            if counter <= limit:
                # The counter restarted: what it shows was dosed after it.
                delta = counter
                decision = DECISION_RESTART
                rate = min(learned_rate or max_rate, max_rate)
            else:
                # Too much to have been dosed since: only a new base.
                delta = 0.0
                decision = DECISION_REBASE
            self._jump(now, previous, counter, decision, delta)
        else:
            delta = counter - previous

        if pump_minutes is not None:
            pump_limit = rate * pump_minutes * PUMP_MARGIN
            if delta > pump_limit:
                self._jump(now, previous, counter, DECISION_CAPPED, pump_limit)
                delta = pump_limit
        if delta <= 0:
            return 0.0
        self.add(delta, today, manual=manual)
        return delta

    def _jump(
        self,
        now: datetime | None,
        previous: float,
        counter: float,
        decision: str,
        counted: float,
    ) -> None:
        self.jumps.append(
            {
                "at": now.isoformat() if now else None,
                "previous": round(previous, 2),
                "new": round(counter, 2),
                "decision": decision,
                "counted": round(counted, 2),
            }
        )
        del self.jumps[:-JUMPS_KEPT]

    def add(self, volume_ml: float, today: date, *, manual: bool = False) -> None:
        """Count a volume taken from the bottle."""
        if volume_ml <= 0:
            return
        if self.tracked_since is None:
            self.tracked_since = today
        self.consumed_ml += volume_ml
        self.total_ml += volume_ml
        key = today.isoformat()
        self.daily[key] = self.daily.get(key, 0.0) + volume_ml
        if manual:
            self.daily_manual[key] = self.daily_manual.get(key, 0.0) + volume_ml
        for history in (self.daily, self.daily_manual):
            for old in sorted(history)[:-DAILY_HISTORY_DAYS]:
                del history[old]

    def discard(self, day: date, volume_ml: float) -> float:
        """Take a volume that was never dosed out of the daily history.

        Only the statistics change (usual consumption, days left): what the
        bottle holds is settled apart, with "Adjust a bottle". Returns what
        was taken out.
        """
        key = day.isoformat()
        known = self.daily.get(key, 0.0)
        taken = min(max(volume_ml, 0.0), known)
        if taken <= 0:
            return 0.0
        self.daily[key] = known - taken
        manual = self.daily_manual.get(key, 0.0)
        if manual > 0:
            # What is left cannot hold more manual volume than it has.
            self.daily_manual[key] = min(manual, self.daily[key])
        return taken

    def add_unconfirmed(self, at: datetime, volume_ml: float) -> None:
        """A dose was counted but did nothing to the water."""
        if volume_ml <= 0:
            return
        self.unconfirmed.append(
            {"at": at.isoformat(), "volume_ml": round(volume_ml, 1)}
        )
        del self.unconfirmed[:-UNCONFIRMED_KEPT]

    @property
    def unconfirmed_ml(self) -> float:
        """Volume counted by doses that had no effect."""
        return sum(float(dose["volume_ml"]) for dose in self.unconfirmed)

    def settle_unconfirmed(self, refund: bool) -> float:
        """Give the unconfirmed doses back to the bottle, or keep them counted.

        Either way they stop being unconfirmed. Returns what was given back.
        """
        volume = self.unconfirmed_ml
        self.unconfirmed = []
        if not refund or volume <= 0:
            return 0.0
        self.consumed_ml = max(self.consumed_ml - volume, 0.0)
        self.low_notified = False
        self.empty_notified = False
        return volume

    def replace(
        self,
        today: date,
        consumed_ml: float = 0.0,
        manufactured_on: date | None = None,
    ) -> None:
        """A new bottle was fitted."""
        self.consumed_ml = max(consumed_ml, 0.0)
        self.replaced_on = today
        self.manufactured_on = manufactured_on
        self.unconfirmed = []
        self.low_notified = False
        self.empty_notified = False

    def adjust(
        self, *, consumed_ml: float | None = None, remaining_ml: float | None = None
    ) -> None:
        """Correct what the bottle holds; statistics and learning stay."""
        if remaining_ml is not None:
            consumed_ml = self.capacity_ml - remaining_ml
        if consumed_ml is None:
            return
        self.consumed_ml = min(max(consumed_ml, 0.0), self.capacity_ml)
        self.low_notified = False
        self.empty_notified = False

    @property
    def remaining_ml(self) -> float:
        """Volume left."""
        return max(self.capacity_ml - self.consumed_ml, 0.0)

    @property
    def remaining_percent(self) -> float:
        """Share of the bottle left."""
        if self.capacity_ml <= 0:
            return 0.0
        return 100.0 * self.remaining_ml / self.capacity_ml

    @property
    def empty(self) -> bool:
        """Whether nothing is left."""
        return self.remaining_ml <= 0

    def _first_day(self) -> date | None:
        days = [date.fromisoformat(key) for key in self.daily]
        if self.tracked_since is not None:
            days.append(self.tracked_since)
        return min(days) if days else None

    def history_days(self, today: date) -> int:
        """Days of consumption history, today included."""
        first = self._first_day()
        return 0 if first is None else max((today - first).days + 1, 0)

    def automatic(self, day: date) -> float:
        """Volume dosed by the automatic loop on a day."""
        key = day.isoformat()
        return max(self.daily.get(key, 0.0) - self.daily_manual.get(key, 0.0), 0.0)

    def daily_average(self, today: date) -> float | None:
        """Usual mL per day over the last days, None without history.

        Only what the automatic loop dosed counts: manual and shock doses
        say nothing about how long the bottle will last. A day far above the
        usual one is clipped, so one unusual day does not move the figure.
        """
        first = self._first_day()
        if first is None or not self.daily:
            return None
        start = max(today - timedelta(days=AVERAGE_DAYS - 1), first)
        days = (today - start).days + 1
        if days <= 0:
            return None
        volumes = [
            self.automatic(start + timedelta(days=offset)) for offset in range(days)
        ]
        dosed = [volume for volume in volumes if volume > 0]
        if dosed:
            ceiling = OUTLIER_FACTOR * median(dosed)
            volumes = [min(volume, ceiling) for volume in volumes]
        return sum(volumes) / days

    def days_remaining(self, today: date) -> float | None:
        """Days until the bottle is empty at the usual rate."""
        average = self.daily_average(today)
        if average is None or average <= 0:
            return None
        return self.remaining_ml / average

    def low_reason(
        self,
        today: date,
        low_percent: float,
        low_days: float,
        min_history_days: float = MIN_HISTORY_DAYS,
    ) -> dict[str, Any] | None:
        """Why the bottle is close to empty, None when it is not.

        The days left only count with enough history behind them.
        """
        if self.remaining_percent <= low_percent:
            return {
                "reason": REASON_PERCENT,
                "threshold": low_percent,
                "value": round(self.remaining_percent, 1),
            }
        if self.history_days(today) < min_history_days:
            return None
        days = self.days_remaining(today)
        if days is not None and days <= low_days:
            return {
                "reason": REASON_DAYS,
                "threshold": low_days,
                "value": round(days, 1),
            }
        return None

    def is_low(
        self,
        today: date,
        low_percent: float,
        low_days: float,
        min_history_days: float = MIN_HISTORY_DAYS,
    ) -> bool:
        """Whether the bottle is close to empty."""
        return (
            self.low_reason(today, low_percent, low_days, min_history_days) is not None
        )

    def as_dict(self) -> dict[str, Any]:
        """Serialise (the capacity is a setting, not state)."""
        return {
            "consumed_ml": self.consumed_ml,
            "total_ml": self.total_ml,
            "last_counter": self.last_counter,
            "last_counter_at": (
                self.last_counter_at.isoformat() if self.last_counter_at else None
            ),
            "replaced_on": self.replaced_on.isoformat() if self.replaced_on else None,
            "daily": dict(self.daily),
            "daily_manual": dict(self.daily_manual),
            "tracked_since": (
                self.tracked_since.isoformat() if self.tracked_since else None
            ),
            "low_notified": self.low_notified,
            "empty_notified": self.empty_notified,
            "jumps": list(self.jumps),
            "unconfirmed": list(self.unconfirmed),
            "manufactured_on": (
                self.manufactured_on.isoformat() if self.manufactured_on else None
            ),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any] | None, capacity_ml: float) -> Bottle:
        """Restore."""
        if not data:
            return cls(capacity_ml=capacity_ml)
        replaced = data.get("replaced_on")
        counter_at = data.get("last_counter_at")
        tracked = data.get("tracked_since")
        manufactured = data.get("manufactured_on")
        return cls(
            capacity_ml=capacity_ml,
            consumed_ml=float(data.get("consumed_ml", 0.0)),
            total_ml=float(data.get("total_ml", 0.0)),
            last_counter=data.get("last_counter"),
            last_counter_at=datetime.fromisoformat(counter_at) if counter_at else None,
            replaced_on=date.fromisoformat(replaced) if replaced else None,
            daily=dict(data.get("daily", {})),
            daily_manual=dict(data.get("daily_manual", {})),
            tracked_since=date.fromisoformat(tracked) if tracked else None,
            low_notified=bool(data.get("low_notified", False)),
            empty_notified=bool(data.get("empty_notified", False)),
            jumps=list(data.get("jumps", [])),
            unconfirmed=list(data.get("unconfirmed", [])),
            manufactured_on=date.fromisoformat(manufactured) if manufactured else None,
        )


def parse_day(value: datetime | date) -> date:
    """Date of a datetime or a date."""
    return value.date() if isinstance(value, datetime) else value
