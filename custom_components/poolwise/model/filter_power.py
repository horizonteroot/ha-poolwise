"""A clogged filter seen in the power of the pump.

Pure Python. In a centrifugal pump less flow is less work: a dirty basket or
filter lowers the flow and, with it, the watts. The change is a few percent,
so it is only looked for in steady state, with the power corrected for the
mains voltage, and against a baseline learned after the filter was cleaned.

Where the pump takes its water from (the skimmers, the main drain, the
port of the pool cleaner or a mix) changes the flow, and so the power: there
is one baseline for each position of the suction, and a change of position
is never a dirty filter. The baseline is the power of the first stable
minutes of the first runs after a cleaning: not the mean of whole runs,
which a filter that loads up fast has already pulled down.

How fast the filter loads up is measured against the hours of filtration,
not the days of the calendar: a pool that filters two hours a day and one
that filters ten get dirty at the same pace per hour of water moved.

A sudden fall, or next to no power with the pump switched on, is another
matter: the pump is running dry or is not running at all. That is told at
once.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from datetime import datetime, timedelta
from statistics import fmean, median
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
EVENT_POWER_UP = "power_up"  # clearly more than the run before: cleaned?

SUCTION_SKIMMERS = "skimmers"
SUCTION_MAIN_DRAIN = "main_drain"
SUCTION_CLEANER = "cleaner"
SUCTION_MIXED = "mixed"
SUCTION_POSITIONS = [
    SUCTION_SKIMMERS,
    SUCTION_MAIN_DRAIN,
    SUCTION_CLEANER,
    SUCTION_MIXED,
]
# The positions in which the pool cleaner is sucking.
CLEANER_POSITIONS = (SUCTION_CLEANER, SUCTION_MIXED)

REFERENCE_VOLTAGE = 230.0
VALID_VOLTAGE = (150.0, 280.0)
BASELINE_RUNS = 3  # runs after a cleaning that may set the baseline
BASELINE_WINDOW = timedelta(minutes=10)  # first stable minutes of a run
BASELINE_TOLERANCE = 2.0  # % under the baseline: that run is already dirtier
BASELINE_GAIN = 0.02  # how fast a normal run moves the baseline
SUSTAINED_RUNS = 3  # runs in a row that make a trend
SUSTAINED = timedelta(minutes=60)  # under the threshold within one run
SUSTAINED_FINE = timedelta(minutes=20)  # the same, when watched closely
MIN_RUN = timedelta(minutes=10)  # of steady state, for a run to count
LIVE_WINDOW = timedelta(minutes=10)  # the power "now" is its mean
LIVE_MIN = timedelta(minutes=5)
CHUNK = timedelta(minutes=30)  # one point of the trend
MIN_CHUNK = timedelta(minutes=10)
MAX_GAP = timedelta(minutes=5)  # between readings, for the time to count
TREND_POINTS = 4
TREND_HOURS = 1.5  # of filtration the points have to span
FLAT_TREND = 0.02  # %/h: slower than this the filter is not loading up
NO_FLOW_GRACE = timedelta(seconds=90)  # after the start, the motor spins up
NO_FLOW_SAMPLES = 3  # readings in a row
RUNS_KEPT = 60
POINTS_KEPT = 240


@dataclass(frozen=True)
class FilterSettings:
    """Thresholds of the power monitor."""

    clog_drop: float = 8.0  # % below the baseline
    no_flow_share: float = 40.0  # % of the baseline
    no_flow_watts: float = 50.0
    rise: float = 12.0  # % above the baseline
    # % over the end of the run before, after a stop, that asks whether the
    # filter or the basket were cleaned (0: never asked)
    cleaned_rise: float = 4.0
    settle_minutes: float = 5.0


def _at(item: dict[str, Any]) -> datetime:
    return datetime.fromisoformat(item["at"])


def normalised(power: float, voltage: float | None) -> float:
    """Power brought to the reference voltage: P x (V_ref / V)^2."""
    if voltage is None or not VALID_VOLTAGE[0] <= voltage <= VALID_VOLTAGE[1]:
        return power
    return power * (REFERENCE_VOLTAGE / voltage) ** 2


class FilterMonitor:
    """Follows the power of the pump, by position of the suction."""

    def __init__(
        self,
        settings: FilterSettings | None = None,
        position: str = SUCTION_SKIMMERS,
    ) -> None:
        """Initialise."""
        self.settings = settings or FilterSettings()
        self.position = position
        # position -> {"value": W with a clean filter, "runs": that set it}
        self.baselines: dict[str, dict[str, Any]] = {}
        self.relearn: set[str] = set()  # had a baseline before the cleaning
        self.runs: list[dict[str, Any]] = []  # since the last cleaning
        self.points: list[dict[str, Any]] = []  # of the trend, since then
        self.hours = 0.0  # of pump seen running since the last cleaning
        self.power: float | None = None  # last normalised reading, running
        self.steady = False  # running, past the start of the run
        self.no_flow = False  # latched until acknowledged
        self.high_power = False
        self.sustained_low = False  # under the threshold for long in one run
        # What the filter had lost when the position changed: the baseline
        # of a position first used with a dirty filter is corrected by it.
        self.carry: float | None = None
        self.segments: list[dict[str, float]] = []  # fresh, for who learns
        # A run that started clearly higher than the one before ended.
        self.power_up: dict[str, Any] | None = None
        self._was_off = False  # the pump was seen stopped before this run
        self._after_stop = False  # this run started after a stop
        self._notified: set[str] = set()
        self._run_start: datetime | None = None
        self._fed: datetime | None = None
        self._low = 0
        self._under_since: datetime | None = None
        self._live: deque[tuple[datetime, float]] = deque()
        self._reset_run()

    def _reset_run(self) -> None:
        self._run_start = None
        self._sum = 0.0
        self._count = 0
        self._first: datetime | None = None
        self._last: datetime | None = None
        self._head_sum = 0.0
        self._head_count = 0
        self._head: float | None = None
        self._chunk_sum = 0.0
        self._chunk_count = 0
        self._chunk_start: datetime | None = None
        self._chunk_hours = 0.0
        self._live.clear()
        self._under_since = None
        self.steady = False

    # --- persistence -------------------------------------------------------
    def as_dict(self) -> dict[str, Any]:
        """Serialise."""
        return {
            "position": self.position,
            "baselines": {key: dict(item) for key, item in self.baselines.items()},
            "relearn": sorted(self.relearn),
            "runs": list(self.runs),
            "points": list(self.points),
            "hours": round(self.hours, 4),
            "carry": self.carry,
            "no_flow": self.no_flow,
            "high_power": self.high_power,
            "sustained_low": self.sustained_low,
            "notified": sorted(self._notified),
        }

    def load(self, data: dict[str, Any] | None) -> None:
        """Restore. What an older version kept had one baseline, the mean of
        whole runs with no position: it is learned again."""
        if not data:
            return
        self.no_flow = bool(data.get("no_flow", False))
        self._notified = set(data.get("notified", []))
        if "baselines" not in data:
            self._notified.discard(EVENT_CLOGGED)
            self._notified.discard(EVENT_HIGH_POWER)
            return
        self.position = str(data.get("position") or self.position)
        self.baselines = {
            key: dict(item) for key, item in (data.get("baselines") or {}).items()
        }
        self.relearn = set(data.get("relearn") or [])
        self.runs = [dict(run) for run in data.get("runs", [])][-RUNS_KEPT:]
        self.points = [dict(p) for p in data.get("points", [])][-POINTS_KEPT:]
        self.hours = float(data.get("hours") or 0.0)
        carry = data.get("carry")
        self.carry = None if carry is None else float(carry)
        self.high_power = bool(data.get("high_power", False))
        self.sustained_low = bool(data.get("sustained_low", False))

    # --- actions -----------------------------------------------------------
    def cleaned(self, since: datetime | None = None) -> None:
        """The filter was cleaned: every baseline is learned again, the one
        of the position of now first and the others at their next run. What
        the run under way had measured belongs to the dirty filter.

        ``since``: it was cleaned then, during a stop, and is only told now.
        What was measured after it belongs to the clean filter and is kept:
        the baselines come from the runs since.
        """
        runs: list[dict[str, Any]] = []
        points: list[dict[str, Any]] = []
        offset = 0.0
        if since is not None:
            before = [r for r in self.runs if _at(r) <= since]
            offset = max((float(r["hours"]) for r in before), default=0.0)
            offset = min(offset, self.hours)
            runs = [
                {**r, "hours": round(max(float(r["hours"]) - offset, 0.0), 3)}
                for r in self.runs
                if _at(r) > since
            ]
            points = [
                {**p, "hours": round(max(float(p["hours"]) - offset, 0.0), 3)}
                for p in self.points
                if _at(p) > since
            ]
        self.relearn = {
            key for key, item in self.baselines.items() if item.get("value")
        } | self.relearn
        self.baselines = {}
        self.runs = runs
        self.points = points
        self.segments = []
        self.hours = max(self.hours - offset, 0.0) if since is not None else 0.0
        self.carry = None
        self.high_power = False
        self.sustained_low = False
        self.power_up = None
        self._notified.discard(EVENT_CLOGGED)
        self._notified.discard(EVENT_HIGH_POWER)
        under_way = (
            since is not None
            and self._run_start is not None
            and self._run_start >= since
        )
        if under_way:
            # The run under way started with the clean filter: it goes on.
            self._chunk_hours = max(self._chunk_hours - offset, 0.0)
            self._under_since = None
        else:
            self._reset_run()
        for run in runs:
            if run.get("head") is not None:
                self._learn(float(run["head"]), str(run["position"]))
        if under_way and self._head is not None:
            self._learn(self._head)

    def basket_cleaned(self, since: datetime) -> None:
        """Only the basket was emptied: the filter keeps its hours and its
        baselines, and the trend starts again from there."""
        self.points = [p for p in self.points if _at(p) > since]
        self.segments = []
        self.sustained_low = False
        self.power_up = None
        self._under_since = None
        if not self._runs_clogged():
            self._notified.discard(EVENT_CLOGGED)

    @property
    def drawing(self) -> bool:
        """Whether the pump is on, past its start, and draws what a pump
        that moves water draws."""
        if self._run_start is None or self._fed is None or self.power is None:
            return False
        return (
            self._fed - self._run_start >= NO_FLOW_GRACE
            and self._low == 0
            and not self.no_flow
        )

    def acknowledge(self) -> None:
        """The user has seen the no-flow stop."""
        self.no_flow = False
        self._low = 0
        self._notified.discard(EVENT_NO_FLOW)

    def set_position(self, now: datetime, position: str) -> None:
        """The suction was moved: the run of the old position ends here."""
        if position == self.position:
            return
        loss = self.deviation
        if loss is not None:
            self.carry = min(loss, 0.0)
        self._end_run(now, [])
        self.position = position
        self.sustained_low = False
        self._notified.discard(EVENT_CLOGGED)
        self._notified.discard(EVENT_HIGH_POWER)

    def pause(self, now: datetime) -> None:
        """The power says nothing about the filter for a while (the valve is
        on backwash, the vacuum is on): what was measured so far is kept."""
        self._end_run(now, [])
        self.power = None
        self._fed = None
        self._low = 0

    # --- readings ----------------------------------------------------------
    def feed(
        self,
        now: datetime,
        switched_on: bool,
        power: float | None,
        voltage: float | None = None,
        fine: bool = False,
    ) -> list[str]:
        """One reading. Returns the events to tell the user about, once each.

        ``fine`` watches closer: the filter is expected to load up fast.
        """
        events: list[str] = []
        if not switched_on:
            self._end_run(now, events)
            self.power = None
            self._fed = None
            self._low = 0
            self._was_off = True
            return events
        if self._run_start is None:
            self._reset_run()
            self._run_start = now
            self._after_stop, self._was_off = self._was_off, False
        if self._fed is not None and timedelta(0) < now - self._fed <= MAX_GAP:
            self.hours += (now - self._fed).total_seconds() / 3600.0
        self._fed = now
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
        self.steady = (
            age >= timedelta(minutes=self.settings.settle_minutes) and not self.no_flow
        )
        if self.steady:
            self._steady_reading(now, value, fine, events)
        return events

    def _steady_reading(
        self, now: datetime, value: float, fine: bool, events: list[str]
    ) -> None:
        self._sum += value
        self._count += 1
        self._first = self._first or now
        self._last = now
        if self._head is None:
            self._head_sum += value
            self._head_count += 1
            if now - self._first >= BASELINE_WINDOW:
                self._head = self._head_sum / self._head_count
                self._compare_with_last(self._head, events)
                self._learn(self._head)
        if self._chunk_start is None:
            self._chunk_start, self._chunk_hours = now, self.hours
        self._chunk_sum += value
        self._chunk_count += 1
        if now - self._chunk_start >= CHUNK:
            self._close_chunk(now)
        self._live.append((now, value))
        while self._live and now - self._live[0][0] > LIVE_WINDOW:
            self._live.popleft()
        live = self._live_deviation()
        if live is None:
            return
        if live > -self.settings.clog_drop:
            self._under_since = None
            if self.sustained_low:
                self.sustained_low = False
                if not self._runs_clogged():
                    self._notified.discard(EVENT_CLOGGED)
            return
        self._under_since = self._under_since or now
        if now - self._under_since >= (SUSTAINED_FINE if fine else SUSTAINED):
            self.sustained_low = True
            self._once(EVENT_CLOGGED, events)

    def _once(self, event: str, events: list[str]) -> None:
        if event not in self._notified:
            self._notified.add(event)
            events.append(event)

    def _compare_with_last(self, head: float, events: list[str]) -> None:
        """The first stable minutes of a run that follows a stop, against
        the end of the run before it in the same position: a filter loads
        up, it never clears by itself."""
        limit = self.settings.cleaned_rise
        if limit <= 0 or not self._after_stop or not self.runs:
            return
        last = self.runs[-1]
        tail = float(last.get("tail") or 0.0)
        if last.get("position") != self.position or tail <= 0:
            return
        rise = (head - tail) / tail * 100.0
        if rise <= limit:
            return
        assert self._run_start is not None
        self.power_up = {
            "at": self._run_start.isoformat(),
            "percent": round(rise, 1),
            "before": round(tail, 1),
            "after": round(head, 1),
            "position": self.position,
        }
        events.append(EVENT_POWER_UP)

    def _learn(self, head: float, position: str | None = None) -> None:
        """The first stable minutes of a run, while the baseline is learned."""
        position = position or self.position
        entry = self.baselines.setdefault(
            position, {"value": None, "runs": 0, "heads": []}
        )
        if entry["runs"] >= BASELINE_RUNS:
            return
        self.relearn.discard(position)
        if entry["value"] is None:
            if self.carry:
                # The filter was not clean when this position was first
                # used: what it had lost by then is put back.
                entry["value"] = round(head / (1.0 + self.carry / 100.0), 1)
                entry["runs"] = BASELINE_RUNS
                return
            entry["heads"] = [round(head, 1)]
        elif head >= entry["value"] * (1.0 - BASELINE_TOLERANCE / 100.0):
            entry["heads"].append(round(head, 1))
        # A run that starts lower is the filter loading up, not the clean one.
        entry["runs"] += 1
        entry["value"] = round(fmean(entry["heads"]), 1)

    def _close_chunk(self, now: datetime) -> None:
        start, self._chunk_start = self._chunk_start, None
        count, total = self._chunk_count, self._chunk_sum
        self._chunk_sum, self._chunk_count = 0.0, 0
        if start is None or not count or now - start < MIN_CHUNK:
            return
        point = {
            "at": now.isoformat(),
            "hours": round((self._chunk_hours + self.hours) / 2.0, 3),
            "power": round(total / count, 1),
            "position": self.position,
        }
        previous = next(
            (p for p in reversed(self.points) if p["position"] == self.position), None
        )
        self.points.append(point)
        del self.points[:-POINTS_KEPT]
        span = point["hours"] - previous["hours"] if previous else 0.0
        if previous and self.baseline and 0.0 < span <= 3.0:
            self.segments.append(
                {
                    "drop": (previous["power"] - point["power"])
                    / self.baseline
                    * 100.0,
                    "hours": span,
                }
            )

    def take_segments(self) -> list[dict[str, float]]:
        """What the filter lost between the last points, handed over once."""
        segments, self.segments = self.segments, []
        return segments

    def _end_run(self, now: datetime, events: list[str]) -> None:
        start = self._run_start
        count, first, last = self._count, self._first, self._last
        mean = self._sum / count if count else 0.0
        tail = fmean(v for _, v in self._live) if len(self._live) >= 3 else mean
        head = self._head
        if start is not None and count:
            self._close_chunk(now)
        self._reset_run()
        if start is None or not count or first is None or last is None:
            return
        if last - first < MIN_RUN:
            return
        self.runs.append(
            {
                "at": now.isoformat(),
                "mean": round(mean, 1),
                "head": None if head is None else round(head, 1),
                "tail": round(tail, 1),
                "samples": count,
                "position": self.position,
                "hours": round(self.hours, 3),
            }
        )
        del self.runs[:-RUNS_KEPT]
        entry = self.baselines.get(self.position)
        if not entry or not entry.get("value"):
            return
        deviation = self._deviation(mean)
        assert deviation is not None
        if (
            entry["runs"] >= BASELINE_RUNS
            and abs(deviation) < self.settings.clog_drop / 2.0
        ):
            entry["value"] = round(
                entry["value"] + BASELINE_GAIN * (mean - entry["value"]), 2
            )
        recent = self._recent()
        if len(recent) < SUSTAINED_RUNS:
            return
        if self._runs_clogged():
            self._once(EVENT_CLOGGED, events)
        elif not self.sustained_low:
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

    def _own_runs(self) -> list[dict[str, Any]]:
        return [run for run in self.runs if run.get("position") == self.position]

    def _recent(self) -> list[float]:
        """Deviation of the last runs in the position of now."""
        runs = self._own_runs()[-SUSTAINED_RUNS:]
        return [d for run in runs if (d := self._deviation(run["mean"])) is not None]

    def _runs_clogged(self) -> bool:
        recent = self._recent()
        return len(recent) >= SUSTAINED_RUNS and all(
            d <= -self.settings.clog_drop for d in recent
        )

    def _live_deviation(self) -> float | None:
        if not self._live or self._live[-1][0] - self._live[0][0] < LIVE_MIN:
            return None
        return self._deviation(fmean(v for _, v in self._live))

    # --- state -------------------------------------------------------------
    @property
    def baseline(self) -> float | None:
        """Power with a clean filter in the position of now, once known."""
        value = self.baselines.get(self.position, {}).get("value")
        return float(value) if value else None

    @property
    def baseline_runs(self) -> int:
        """Runs that have set the baseline of the position of now."""
        return int(self.baselines.get(self.position, {}).get("runs", 0))

    @property
    def learning(self) -> bool:
        """Whether the position of now still has no baseline."""
        return self.baseline is None

    @property
    def deviation(self) -> float | None:
        """Deviation from the baseline, in %: of the last minutes while the
        pump runs, of the end of the last run otherwise."""
        if self.baseline is None:
            return None
        live = self._live_deviation()
        if live is not None:
            return live
        runs = self._own_runs()
        return self._deviation(runs[-1]["tail"]) if runs else None

    @property
    def state(self) -> str:
        """State of the filter."""
        if self.no_flow:
            return FILTER_NO_FLOW
        if self.baseline is None:
            return FILTER_LEARNING
        if self._runs_clogged() or self.sustained_low:
            return FILTER_CLOGGED
        recent = self._recent()
        half = -self.settings.clog_drop / 2.0
        deviation = self.deviation
        if (recent and median(recent) <= half) or (
            deviation is not None and deviation <= half
        ):
            return FILTER_DIRTY
        return FILTER_OK

    def _fit(self) -> tuple[float, float] | None:
        """Least squares over the points of the position of now: the slope
        in % of the baseline per hour of filtration, and the deviation the
        line gives for the hours of now."""
        baseline = self.baseline
        points = [p for p in self.points if p["position"] == self.position]
        if not baseline or len(points) < TREND_POINTS:
            return None
        xs = [float(p["hours"]) for p in points]
        ys = [float(p["power"]) for p in points]
        if xs[-1] - xs[0] < TREND_HOURS:
            return None
        mean_x, mean_y = fmean(xs), fmean(ys)
        spread = sum((x - mean_x) ** 2 for x in xs)
        if spread <= 0:
            return None
        slope = (
            sum((x - mean_x) * (y - mean_y) for x, y in zip(xs, ys, strict=True))
            / spread
        )
        level = mean_y + slope * (max(self.hours, xs[-1]) - mean_x)
        return slope / baseline * 100.0, (level - baseline) / baseline * 100.0

    def trend_per_hour(self) -> float | None:
        """Change of the power in % of the baseline per hour of filtration."""
        fit = self._fit()
        return None if fit is None else fit[0]

    def hours_to_saturation(self, factor: float = 1.0) -> float | None:
        """Hours of filtration left until the filter counts as clogged, at
        the pace of now (times ``factor`` when it is expected to quicken).
        None while there is no trend, or the filter is not loading up."""
        if self.baseline is None:
            return None
        if self.state == FILTER_CLOGGED:
            return 0.0
        fit = self._fit()
        if fit is None:
            return None
        slope, level = fit
        if level <= -self.settings.clog_drop:
            return 0.0
        if slope >= -FLAT_TREND:
            return None
        return (level + self.settings.clog_drop) / (-slope * max(factor, 1.0))
