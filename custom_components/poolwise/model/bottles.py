"""Product bottles: what is left from the cumulative counter of the doser.

The dosing controller publishes the total volume dosed by each peristaltic
pump. The counter goes back to zero when the controller restarts or is
cleared, so only its increments are used.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from typing import Any

AVERAGE_DAYS = 14
DAILY_HISTORY_DAYS = 400


@dataclass
class Bottle:
    """One product bottle."""

    capacity_ml: float = 20000.0
    consumed_ml: float = 0.0
    total_ml: float = 0.0  # dosed since PoolWise was installed, never reset
    last_counter: float | None = None
    replaced_on: date | None = None
    daily: dict[str, float] = field(default_factory=dict)  # ISO day -> mL
    low_notified: bool = False
    empty_notified: bool = False

    def update(self, counter: float | None, today: date) -> float:
        """Take a new reading of the cumulative counter; return the increment."""
        if counter is None or counter < 0:
            return 0.0
        if self.last_counter is None:
            self.last_counter = counter
            return 0.0
        # When the counter restarted, what it shows now was dosed after it.
        restarted = counter < self.last_counter
        delta = counter if restarted else counter - self.last_counter
        self.last_counter = counter
        if delta <= 0:
            return 0.0
        self.consumed_ml += delta
        self.total_ml += delta
        key = today.isoformat()
        self.daily[key] = self.daily.get(key, 0.0) + delta
        for old in sorted(self.daily)[:-DAILY_HISTORY_DAYS]:
            del self.daily[old]
        return delta

    def replace(self, today: date, consumed_ml: float = 0.0) -> None:
        """A new bottle was fitted."""
        self.consumed_ml = max(consumed_ml, 0.0)
        self.replaced_on = today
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

    def daily_average(self, today: date) -> float | None:
        """Average mL per day over the last days, None without history."""
        if not self.daily:
            return None
        first_known = date.fromisoformat(min(self.daily))
        start = max(today - timedelta(days=AVERAGE_DAYS - 1), first_known)
        days = (today - start).days + 1
        total = sum(
            volume
            for key, volume in self.daily.items()
            if start <= date.fromisoformat(key) <= today
        )
        return total / days if days > 0 else None

    def days_remaining(self, today: date) -> float | None:
        """Days until the bottle is empty at the average rate."""
        average = self.daily_average(today)
        if average is None or average <= 0:
            return None
        return self.remaining_ml / average

    def is_low(self, today: date, low_percent: float, low_days: float) -> bool:
        """Whether the bottle is close to empty."""
        if self.remaining_percent <= low_percent:
            return True
        days = self.days_remaining(today)
        return days is not None and days <= low_days

    def as_dict(self) -> dict[str, Any]:
        """Serialise (the capacity is a setting, not state)."""
        return {
            "consumed_ml": self.consumed_ml,
            "total_ml": self.total_ml,
            "last_counter": self.last_counter,
            "replaced_on": self.replaced_on.isoformat() if self.replaced_on else None,
            "daily": dict(self.daily),
            "low_notified": self.low_notified,
            "empty_notified": self.empty_notified,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any] | None, capacity_ml: float) -> Bottle:
        """Restore."""
        if not data:
            return cls(capacity_ml=capacity_ml)
        replaced = data.get("replaced_on")
        return cls(
            capacity_ml=capacity_ml,
            consumed_ml=float(data.get("consumed_ml", 0.0)),
            total_ml=float(data.get("total_ml", 0.0)),
            last_counter=data.get("last_counter"),
            replaced_on=date.fromisoformat(replaced) if replaced else None,
            daily=dict(data.get("daily", {})),
            low_notified=bool(data.get("low_notified", False)),
            empty_notified=bool(data.get("empty_notified", False)),
        )


def parse_day(value: datetime | date) -> date:
    """Date of a datetime or a date."""
    return value.date() if isinstance(value, datetime) else value
