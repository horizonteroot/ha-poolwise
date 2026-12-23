"""The pool cleaner seen in the power of the pump, and the leaves the wind brings.

Pure Python. A suction cleaner hangs from the pump all the time: what
happens to it shows in the flow, and so in the watts.

- *A step*: leaves block its mouth or its hose and the power falls a few
  percent within minutes and stays there. A filter loads up over hours:
  the usual power follows that slowly, and only a fall faster than it can
  follow counts.
- *Air*: with the hose out of the water or loose the pump swallows air
  and the power swings up and down.

How fast the filter loads up after windy days, against calm ones, is kept
apart: with leaves about, the hours the filter has left are fewer.
"""

from __future__ import annotations

from collections import deque
from datetime import datetime, timedelta
from itertools import pairwise
from statistics import median
from typing import Any

EVENT_STUCK = "stuck"
EVENT_RECOVERED = "recovered"
EVENT_AIR = "air"
EVENT_AIR_OVER = "air_over"

LEVEL_WINDOW = timedelta(minutes=10)  # the usual power is its median
LEVEL_MIN = timedelta(minutes=3)
LEVEL_SAMPLES = 3
RECOVERED_FOR = timedelta(minutes=2)
AIR_SAMPLES = 6
AIR_TURNS = 3  # changes of direction that make a swing
MIN_HOURS = 3.0  # of filtration, for a pace to be known
FADE_HOURS = 200.0  # from here on the old hours weigh half
MAX_RATIO = 10.0
DAYS_KEPT = 60


class StepDetector:
    """A fall of the power in a few minutes that stays."""

    def __init__(self, drop: float = 5.0, hold_minutes: float = 5.0) -> None:
        """Initialise: ``drop`` in % and how long it has to last."""
        self.drop = drop
        self.hold = timedelta(minutes=hold_minutes)
        self.level: float | None = None  # the usual power, frozen while low
        self.stuck = False
        self.since: datetime | None = None
        self.fall: float | None = None  # % it fell by
        self._samples: deque[tuple[datetime, float]] = deque()
        self._low_since: datetime | None = None
        self._lows: list[float] = []
        self._ok_since: datetime | None = None

    def as_dict(self) -> dict[str, Any]:
        """Serialise."""
        return {
            "level": self.level,
            "stuck": self.stuck,
            "since": self.since.isoformat() if self.since else None,
            "fall": self.fall,
        }

    def load(self, data: dict[str, Any] | None) -> None:
        """Restore."""
        if not data:
            return
        level = data.get("level")
        self.level = float(level) if level else None
        self.stuck = bool(data.get("stuck")) and self.level is not None
        since = data.get("since")
        self.since = datetime.fromisoformat(since) if since else None
        self.fall = data.get("fall")

    def reset(self) -> None:
        """Forget the usual power: the suction or the filter changed."""
        self.level = None
        self.stuck = False
        self.since = self.fall = None
        self.new_run()

    def new_run(self) -> None:
        """The pump stopped: the next run is compared with the last level."""
        self._samples.clear()
        self._low_since = self._ok_since = None
        self._lows = []

    def feed(self, now: datetime, value: float) -> str | None:
        """One steady reading; returns an event when the state changes."""
        if self.level is None:
            self._follow(now, value)
            return None
        if self.stuck:
            if value < self.level * (1.0 - self.drop / 200.0):
                self._ok_since = None
                return None
            self._ok_since = self._ok_since or now
            if now - self._ok_since < RECOVERED_FOR:
                return None
            self.stuck = False
            self.since = self.fall = None
            self.new_run()
            return EVENT_RECOVERED
        if value >= self.level * (1.0 - self.drop / 100.0):
            self._low_since = None
            self._lows = []
            self._follow(now, value)
            return None
        # Low: the level waits to see whether it stays.
        self._low_since = self._low_since or now
        self._lows.append(value)
        if now - self._low_since < self.hold:
            return None
        self.stuck = True
        self.since = self._low_since
        self.fall = round((1.0 - median(self._lows) / self.level) * 100.0, 1)
        self._low_since = self._ok_since = None
        self._lows = []
        return EVENT_STUCK

    def _follow(self, now: datetime, value: float) -> None:
        samples = self._samples
        samples.append((now, value))
        while now - samples[0][0] > LEVEL_WINDOW:
            samples.popleft()
        if len(samples) >= LEVEL_SAMPLES and now - samples[0][0] >= LEVEL_MIN:
            self.level = round(median(v for _, v in samples), 1)


class AirDetector:
    """The power swinging up and down: the pump is swallowing air."""

    def __init__(self, swing: float = 10.0, window_minutes: float = 5.0) -> None:
        """Initialise: ``swing`` in % from the lowest to the highest."""
        self.swing = swing
        self.window = timedelta(minutes=window_minutes)
        self.air = False
        self.since: datetime | None = None
        self.spread: float | None = None  # % of the last window
        self._samples: deque[tuple[datetime, float]] = deque()

    def as_dict(self) -> dict[str, Any]:
        """Serialise."""
        return {
            "air": self.air,
            "since": self.since.isoformat() if self.since else None,
        }

    def load(self, data: dict[str, Any] | None) -> None:
        """Restore."""
        if not data:
            return
        self.air = bool(data.get("air"))
        since = data.get("since")
        self.since = datetime.fromisoformat(since) if since else None

    def reset(self) -> None:
        """Forget everything."""
        self.air = False
        self.since = self.spread = None
        self._samples.clear()

    def new_run(self) -> None:
        """The pump stopped: the next run starts with an empty window."""
        self._samples.clear()

    def feed(self, now: datetime, value: float) -> str | None:
        """One steady reading; returns an event when the state changes."""
        samples = self._samples
        samples.append((now, value))
        while now - samples[0][0] > self.window:
            samples.popleft()
        if len(samples) < AIR_SAMPLES or now - samples[0][0] < self.window * 0.6:
            return None
        values = [v for _, v in samples]
        middle = median(values)
        if middle <= 0:
            return None
        self.spread = round((max(values) - min(values)) / middle * 100.0, 1)
        if self.air:
            if self.spread >= self.swing / 2.0:
                return None
            self.air = False
            self.since = None
            return EVENT_AIR_OVER
        if self.spread < self.swing or self._turns(values, middle) < AIR_TURNS:
            return None
        self.air = True
        self.since = now
        return EVENT_AIR

    def _turns(self, values: list[float], middle: float) -> int:
        """Changes of direction among the moves that are large enough."""
        least = middle * self.swing / 200.0
        turns, last = 0, 0
        for before, after in pairwise(values):
            move = after - before
            if abs(move) < least:
                continue
            direction = 1 if move > 0 else -1
            if last and direction != last:
                turns += 1
            last = direction
        return turns


class Fouling:
    """How fast the filter loads up, with leaves about and without."""

    def __init__(self) -> None:
        """Initialise."""
        self.windy = {"drop": 0.0, "hours": 0.0}
        self.calm = {"drop": 0.0, "hours": 0.0}
        self.days: list[dict[str, Any]] = []

    def as_dict(self) -> dict[str, Any]:
        """Serialise."""
        return {
            "windy": dict(self.windy),
            "calm": dict(self.calm),
            "days": [dict(day) for day in self.days],
        }

    def load(self, data: dict[str, Any] | None) -> None:
        """Restore."""
        if not data:
            return
        for name in ("windy", "calm"):
            stored = data.get(name) or {}
            getattr(self, name).update(
                drop=float(stored.get("drop") or 0.0),
                hours=float(stored.get("hours") or 0.0),
            )
        self.days = [dict(day) for day in data.get("days") or []][-DAYS_KEPT:]

    def reset(self) -> None:
        """Forget what was learned."""
        self.__init__()

    def add(
        self, day: str, drop: float, hours: float, windy: bool, gust: float | None
    ) -> None:
        """What the filter lost (% of the baseline) over some hours."""
        if hours <= 0:
            return
        bucket = self.windy if windy else self.calm
        if bucket["hours"] >= FADE_HOURS:
            bucket["drop"] /= 2.0
            bucket["hours"] /= 2.0
        bucket["drop"] += drop
        bucket["hours"] += hours
        if not self.days or self.days[-1]["day"] != day:
            self.days.append(
                {"day": day, "windy": False, "gust": None, "drop": 0.0, "hours": 0.0}
            )
            del self.days[:-DAYS_KEPT]
        today = self.days[-1]
        today["windy"] = today["windy"] or windy
        if gust is not None:
            today["gust"] = round(max(gust, today["gust"] or 0.0), 1)
        today["drop"] = round(today["drop"] + drop, 3)
        today["hours"] = round(today["hours"] + hours, 3)

    def pace(self, windy: bool) -> float | None:
        """% of the baseline lost per hour of filtration; None: not known."""
        bucket = self.windy if windy else self.calm
        if bucket["hours"] < MIN_HOURS:
            return None
        return bucket["drop"] / bucket["hours"]

    def ratio(self) -> float | None:
        """How many times faster the filter loads up after wind; never
        under one, and None while either pace is unknown."""
        windy, calm = self.pace(True), self.pace(False)
        if windy is None or calm is None or windy <= 0:
            return None
        if calm <= windy / MAX_RATIO:
            return MAX_RATIO
        return max(windy / calm, 1.0)
