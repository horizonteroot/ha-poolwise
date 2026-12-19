"""A clogged filter seen in the power of the pump.

Pure Python. In a centrifugal pump less flow is less work: a dirty basket or
filter lowers the flow and, with it, the watts. The change is a few percent,
so it is only looked for in steady state, on the mean of each run, with the
power corrected for the mains voltage, and against a baseline learned after
the filter was cleaned.

A sudden fall, or next to no power with the pump switched on, is another
matter: the pump is running dry or is not running at all. That is told at
once.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from statistics import median
from typing import Any

FILTER_OK = "ok"
FILTER_DIRTY = "getting_dirty"
FILTER_CLOGGED = "clogged"
FILTER_NO_FLOW = "no_flow"
FILTER_LEARNING = "learning"
FILTER_STATES = [
    FILTER_OK,
    FILTER_DIRTY,
    FILTER_CLOGGED,
    FILTER_NO_FLOW,
    FILTER_LEARNING,
]

EVENT_CLOGGED = "clogged"
EVENT_NO_FLOW = "no_flow"
EVENT_HIGH_POWER = "high_power"

REFERENCE_VOLTAGE = 230.0
VALID_VOLTAGE = (150.0, 280.0)
BASELINE_RUNS = 3  # runs after a cleaning that set the baseline
BASELINE_GAIN = 0.02  # how fast a normal run moves the baseline
SUSTAINED_RUNS = 3  # runs in a row that make a trend
MIN_RUN = timedelta(minutes=10)  # of steady state, for a run to count
NO_FLOW_GRACE = timedelta(seconds=90)  # after the start, the motor spins up
NO_FLOW_SAMPLES = 3  # readings in a row
RUNS_KEPT = 60


@dataclass(frozen=True)
class FilterSettings:
    """Thresholds of the power monitor."""

    clog_drop: float = 8.0  # % below the baseline
    no_flow_share: float = 40.0  # % of the baseline
    no_flow_watts: float = 50.0
    rise: float = 12.0  # % above the baseline
    settle_minutes: float = 5.0


def normalised(power: float, voltage: float | None) -> float:
    """Power brought to the reference voltage: P x (V_ref / V)^2."""
    if voltage is None or not VALID_VOLTAGE[0] <= voltage <= VALID_VOLTAGE[1]:
        return power
    return power * (REFERENCE_VOLTAGE / voltage) ** 2


class FilterMonitor:
    """Follows the power of the pump run by run."""

    def __init__(self, settings: FilterSettings | None = None) -> None:
        """Initialise."""
        self.settings = settings or FilterSettings()
        self.baseline: float | None = None
        self.baseline_runs = 0
        self.runs: list[dict[str, Any]] = []  # since the last cleaning
        self.power: float | None = None  # last normalised reading, running
        self.no_flow = False  # latched until acknowledged
        self.high_power = False
        self._notified: set[str] = set()
        self._run_start: datetime | None = None
        self._sum = 0.0
        self._count = 0
        self._first: datetime | None = None
        self._last: datetime | None = None
        self._low = 0

    # --- persistence -------------------------------------------------------
    def as_dict(self) -> dict[str, Any]:
        """Serialise."""
        return {
            "baseline": self.baseline,
            "baseline_runs": self.baseline_runs,
            "runs": list(self.runs),
            "no_flow": self.no_flow,
            "high_power": self.high_power,
            "notified": sorted(self._notified),
        }

    def load(self, data: dict[str, Any] | None) -> None:
        """Restore."""
        if not data:
            return
        baseline = data.get("baseline")
        self.baseline = float(baseline) if baseline else None
        self.baseline_runs = int(data.get("baseline_runs", 0))
        self.runs = [dict(run) for run in data.get("runs", [])][-RUNS_KEPT:]
        self.no_flow = bool(data.get("no_flow", False))
        self.high_power = bool(data.get("high_power", False))
        self._notified = set(data.get("notified", []))

    # --- actions -----------------------------------------------------------
    def cleaned(self) -> None:
        """The filter was cleaned: the baseline is learned again."""
        self.baseline = None
        self.baseline_runs = 0
        self.runs = []
        self.high_power = False
        self._notified.clear()

    def acknowledge(self) -> None:
        """The user has seen the no-flow stop."""
        self.no_flow = False
        self._low = 0
        self._notified.discard(EVENT_NO_FLOW)

    # --- readings ----------------------------------------------------------
    def feed(
        self,
        now: datetime,
        switched_on: bool,
        power: float | None,
        voltage: float | None = None,
    ) -> list[str]:
        """One reading. Returns the events to tell the user about, once each."""
        events: list[str] = []
        if not switched_on:
            self._end_run(now, events)
            self.power = None
            self._low = 0
            return events
        if self._run_start is None:
            self._run_start = now
            self._sum, self._count = 0.0, 0
            self._first = self._last = None
        if power is None:
            return events
        value = normalised(power, voltage)
        self.power = value
        age = now - self._run_start
        if age >= NO_FLOW_GRACE:
            limit = self.settings.no_flow_watts
            if self.baseline is not None:
                limit = max(limit, self.baseline * self.settings.no_flow_share / 100.0)
            self._low = self._low + 1 if value < limit else 0
            if self._low >= NO_FLOW_SAMPLES and not self.no_flow:
                self.no_flow = True
                self._once(EVENT_NO_FLOW, events)
        if age >= timedelta(minutes=self.settings.settle_minutes) and not self.no_flow:
            self._sum += value
            self._count += 1
            self._first = self._first or now
            self._last = now
        return events

    def _once(self, event: str, events: list[str]) -> None:
        if event not in self._notified:
            self._notified.add(event)
            events.append(event)

    def _end_run(self, now: datetime, events: list[str]) -> None:
        start, self._run_start = self._run_start, None
        if start is None or not self._count or self._first is None:
            return
        assert self._last is not None
        if self._last - self._first < MIN_RUN:
            return
        mean = self._sum / self._count
        self.runs.append(
            {"at": now.isoformat(), "mean": round(mean, 1), "samples": self._count}
        )
        del self.runs[:-RUNS_KEPT]
        if self.baseline_runs < BASELINE_RUNS:
            # The first runs after a cleaning are the clean filter.
            total = (self.baseline or 0.0) * self.baseline_runs + mean
            self.baseline_runs += 1
            self.baseline = total / self.baseline_runs
            return
        deviation = self._deviation(mean)
        assert deviation is not None and self.baseline is not None
        if abs(deviation) < self.settings.clog_drop / 2.0:
            self.baseline += BASELINE_GAIN * (mean - self.baseline)
        recent = self._recent()
        if len(recent) < SUSTAINED_RUNS:
            return
        if all(d <= -self.settings.clog_drop for d in recent):
            self._once(EVENT_CLOGGED, events)
        else:
            self._notified.discard(EVENT_CLOGGED)
        self.high_power = all(d >= self.settings.rise for d in recent)
        if self.high_power:
            self._once(EVENT_HIGH_POWER, events)
        else:
            self._notified.discard(EVENT_HIGH_POWER)

    def _deviation(self, power: float | None) -> float | None:
        if power is None or not self.baseline:
            return None
        return (power - self.baseline) / self.baseline * 100.0

    def _recent(self) -> list[float]:
        """Deviation of the last runs after the ones of the baseline."""
        runs = self.runs[BASELINE_RUNS:][-SUSTAINED_RUNS:]
        return [d for run in runs if (d := self._deviation(run["mean"])) is not None]

    # --- state -------------------------------------------------------------
    @property
    def deviation(self) -> float | None:
        """Deviation of the last run from the baseline, in %."""
        if self.baseline_runs < BASELINE_RUNS or len(self.runs) <= BASELINE_RUNS:
            return None
        return self._deviation(self.runs[-1]["mean"])

    @property
    def state(self) -> str:
        """State of the filter."""
        if self.no_flow:
            return FILTER_NO_FLOW
        if self.baseline is None or self.baseline_runs < BASELINE_RUNS:
            return FILTER_LEARNING
        recent = self._recent()
        if len(recent) >= SUSTAINED_RUNS and all(
            d <= -self.settings.clog_drop for d in recent
        ):
            return FILTER_CLOGGED
        if recent and median(recent) <= -self.settings.clog_drop / 2.0:
            return FILTER_DIRTY
        return FILTER_OK

    def trend_per_day(self) -> float | None:
        """Change of the run mean in % of the baseline per day (least squares)."""
        if not self.baseline or len(self.runs) < 4:
            return None
        first = datetime.fromisoformat(self.runs[0]["at"])
        xs = [
            (datetime.fromisoformat(run["at"]) - first).total_seconds() / 86400.0
            for run in self.runs
        ]
        ys = [float(run["mean"]) for run in self.runs]
        mean_x, mean_y = sum(xs) / len(xs), sum(ys) / len(ys)
        spread = sum((x - mean_x) ** 2 for x in xs)
        if spread <= 0:
            return None
        slope = (
            sum((x - mean_x) * (y - mean_y) for x, y in zip(xs, ys, strict=True))
            / spread
        )
        return slope / self.baseline * 100.0
