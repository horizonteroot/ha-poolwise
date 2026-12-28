"""What a probe reads more with the pump running than with it stopped.

A probe in the pipe may read differently with water flowing past it than at
rest: the same water, 7.35 with the pump running and 6.81 an hour after it
stopped. The reading with flow is corrected by the **flow offset**, and
there are two ways to know it:

* from the pump: the reading at rest, once it has stopped moving, is taken
  as the truth, and the offset is the jump between it and the reading with
  flow. That is all there is to go by until the water is tested;
* from water tests: the settled reading with flow less the pH of the kit.
  Once tests of two different days agree, their median is the offset of a
  probe that learns it, ahead of the jump. A pool was seen to read 7.37
  with flow and 6.96 at rest with 7.1 in the kit: the jump was 0.41, the
  offset 0.27, and the reading at rest 0.14 low. So the reading at rest is
  then corrected too, by the difference between the jump and the offset.

``FlowOffset`` follows one probe through the runs and the pauses of the pump:

* it tells the **phase** the reading is in (``running_settling``,
  ``running_settled``, ``resting_settling``, ``resting_settled``) with the
  same test of drift for both: over a window, the median of the second half
  within a tolerance of the median of the first, after a shortest wait;
  after the longest wait the reading is taken as it is;
* it gives the **corrected** value: the reading with flow less the offset,
  the reading at rest as it is (or raised by what water tests say it reads
  low), and during a transition the last corrected value, held and marked
  as an estimate;
* it **learns** the jump from pairs of settled readings on both sides of a
  stop or of a start, with nothing dosed in between: the median of the last
  samples, with their spread;
* it keeps what each **water test** says the offset is, one a day
  (``add_kit``): a test that is not doubtful, taken with the pump running
  or up to half an hour after it stopped, with nothing added to the water
  around it and after the last calibration. A fixed offset is never
  changed by them: what they would give is only shown.

A test never doses anything: the offset moves the corrected reading, and
the loop keeps every condition it has for a dose.

The reading at rest only stands for the water of the pool for a while: what
stays in the pipe wanders by itself over the hours (an ORP of 631 mV an
hour after a stop, 644 after four and 589 the next morning, with 648 as
soon as the water moved again). So the reading at rest is taken when it
first settles, it is followed up to the longest wait and kept from then on,
and a start only teaches after a pause shorter than that.

Nothing here knows about Home Assistant.
"""

from __future__ import annotations

from collections import deque
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime, timedelta
from statistics import median
from typing import Any

MODE_OFF = "off"
MODE_AUTO = "auto"
MODE_MANUAL = "manual"
MODES = [MODE_OFF, MODE_AUTO, MODE_MANUAL]

PHASE_RUNNING_SETTLING = "running_settling"
PHASE_RUNNING_SETTLED = "running_settled"
PHASE_RESTING_SETTLING = "resting_settling"
PHASE_RESTING_SETTLED = "resting_settled"
PHASES = [
    PHASE_RUNNING_SETTLING,
    PHASE_RUNNING_SETTLED,
    PHASE_RESTING_SETTLING,
    PHASE_RESTING_SETTLED,
]

# Why a value is an estimate.
REASON_PUMP_STARTED = "pump_started"
REASON_PUMP_STOPPED = "pump_stopped"
REASON_NO_READING = "no_reading"

# Where the offset in use comes from.
SOURCE_NONE = "none"
SOURCE_LEARNED = "learned"
SOURCE_SEED = "seed"
SOURCE_MANUAL = "manual"
SOURCE_KIT = "kit"  # the median of what water tests say

# Why a learned offset is not applied.
PROBLEM_TOO_LARGE = "too_large"
PROBLEM_TOO_SCATTERED = "too_scattered"

REJECT_BEFORE = "before_calibration"  # read before the probe was as it is
REJECT_RANGE = "out_of_range"  # not a reading of the water of a pool
LOG_PRUNED = "pruned"
LOG_RESEEDED = "reseeded"
SAMPLE_STOP = "stop"
SAMPLE_START = "start"

# Samples the median needs before it replaces the seed or the manual value.
MIN_SAMPLES = 3
# Fewest readings, and share of the window they must span, to tell a drift.
SETTLE_MIN_SAMPLES = 4
SETTLE_SPAN = 0.8
# Readings closer than this to the one before are not kept.
MIN_SPACING = timedelta(seconds=5)
# A dose this long before the pump stopped may not be mixed in yet.
DOSE_GUARD = timedelta(minutes=30)
# Samples from a water test: the settled reading with flow less the test.
KIT_GRACE = timedelta(minutes=30)  # after a stop, the reading the run ended at
KIT_MIN_DAYS = 2  # tests of different days before they set the offset
KIT_AGREE = 0.15  # how far apart those tests may be
KIT_DAYS = 5  # days of tests the offset is the median of
KIT_KEPT = 10
# A fixed offset and the jump seen at the stops may differ by this much and
# the reading at rest still be on the scale of the corrected one.
REST_AGREE = 0.05
# A gap this long without being fed (a restart): the phase starts again.
RESUME_GAP = timedelta(minutes=15)
DOSES_KEPT = timedelta(days=3)
# Step of the readings when a history is replayed.
REPLAY_STEP = timedelta(seconds=30)
# The rules a sample is taken by; what was learned by older ones is
# learned again.
RULES = 2
LOG_KEPT = 10


@dataclass(frozen=True)
class FlowOffsetSettings:
    """How one probe is corrected and how its offset is learned."""

    mode: str = MODE_AUTO
    manual: float = 0.0
    max_offset: float = 1.0
    max_spread: float = 0.15
    samples: int = 7
    # The test of drift, the same with flow and at rest.
    window_minutes: float = 10.0
    tolerance: float = 0.02
    # Shortest and longest wait for a settled reading, with flow and at rest.
    run_min_minutes: float = 15.0
    run_max_minutes: float = 90.0
    rest_min_minutes: float = 60.0
    rest_max_minutes: float = 240.0
    # What the water of a pool may read: a sample with a reading outside
    # was not taken in it (a standard, the air). None: no limit.
    valid_min: float | None = None
    valid_max: float | None = None


@dataclass(frozen=True)
class Estimate:
    """The corrected value of a probe at one moment."""

    value: float | None  # corrected; None: nothing to go by yet
    raw: float | None
    phase: str | None  # None: the state of the pump is not known
    estimated: bool  # held from before, not measured now
    reason: str | None  # why it is an estimate
    offset: float  # what is taken off a reading with flow


@dataclass
class _Anchor:
    """A reading at the end of a run or of a pause."""

    value: float
    at: datetime
    settled: bool  # it had stopped drifting, not just waited long enough
    since: datetime  # when that run or pause started


def _drift(samples: Iterable[tuple[datetime, float]]) -> float | None:
    """Median of the second half of some readings less the one of the first."""
    points = list(samples)
    if len(points) < 2:
        return None
    middle = points[0][0] + (points[-1][0] - points[0][0]) / 2
    early = [value for at, value in points if at <= middle]
    late = [value for at, value in points if at > middle]
    if not early or not late:
        return None
    return median(late) - median(early)


def _late(samples: Iterable[tuple[datetime, float]]) -> float | None:
    """The value some readings end at: the median of their second half."""
    points = list(samples)
    if not points:
        return None
    middle = points[0][0] + (points[-1][0] - points[0][0]) / 2
    late = [value for at, value in points if at >= middle]
    return median(late)


class FlowOffset:
    """Phase, corrected value and learned offset of one probe."""

    def __init__(self, settings: FlowOffsetSettings | None = None) -> None:
        """Initialise."""
        self.settings = settings or FlowOffsetSettings()
        self.samples: list[dict[str, Any]] = []
        # Offset worked out from the history when the model was set up.
        self.seed: float | None = None
        self.seeded_at: datetime | None = None
        # Tests in a row that disagreed with the corrected value.
        self.kit_misses = 0
        # What water tests say the offset is, one a day: see ``add_kit``.
        self.kit_samples: list[dict[str, Any]] = []
        # The run or the pause under way.
        self._running: bool | None = None
        self._since: datetime | None = None
        self._settled = False
        self._genuine = False  # settled because it stopped drifting
        self._seen: datetime | None = None
        self._window: deque[tuple[datetime, float]] = deque()
        # How the last run and the last pause ended, until they make a sample.
        self._run_end: _Anchor | None = None
        self._rest_end: _Anchor | None = None
        # A sample of a start may still take the reading its run ends at:
        # when the reading at rest it starts from was taken.
        self._open_start: datetime | None = None
        # The reading at rest of this pause that stands for the water.
        self._rest_reference: tuple[float, datetime] | None = None
        self._doses: list[datetime] = []
        self._held: tuple[float, datetime] | None = None
        self.last: Estimate | None = None
        # Since when the probe reads the water as it does now: fitted, or
        # calibrated. Nothing read before it makes a sample.
        self.water_since: datetime | None = None
        self.rules = RULES
        # What was done to the samples as a whole, newest last.
        self.log: list[dict[str, Any]] = []

    # --- persistence -------------------------------------------------------
    def as_dict(self) -> dict[str, Any]:
        """Serialise."""

        def anchor(item: _Anchor | None) -> dict[str, Any] | None:
            if item is None:
                return None
            return {
                "value": item.value,
                "at": item.at.isoformat(),
                "settled": item.settled,
                "since": item.since.isoformat(),
            }

        return {
            "samples": list(self.samples),
            "seed": self.seed,
            "seeded_at": self.seeded_at.isoformat() if self.seeded_at else None,
            "kit_misses": self.kit_misses,
            "kit_samples": list(self.kit_samples),
            "rules": self.rules,
            "log": list(self.log),
            "running": self._running,
            "since": self._since.isoformat() if self._since else None,
            "settled": self._settled,
            "genuine": self._genuine,
            "seen": self._seen.isoformat() if self._seen else None,
            "run_end": anchor(self._run_end),
            "rest_end": anchor(self._rest_end),
            "rest_reference": (
                {
                    "value": self._rest_reference[0],
                    "at": self._rest_reference[1].isoformat(),
                }
                if self._rest_reference
                else None
            ),
            "open_start": self._open_start.isoformat() if self._open_start else None,
            "doses": [at.isoformat() for at in self._doses],
            "held": (
                {"value": self._held[0], "at": self._held[1].isoformat()}
                if self._held
                else None
            ),
        }

    def load(self, data: dict[str, Any] | None) -> None:
        """Restore."""
        if not data:
            return

        def moment(value: str | None) -> datetime | None:
            return datetime.fromisoformat(value) if value else None

        def anchor(item: dict[str, Any] | None) -> _Anchor | None:
            if not item:
                return None
            return _Anchor(
                float(item["value"]),
                datetime.fromisoformat(item["at"]),
                bool(item["settled"]),
                datetime.fromisoformat(item["since"]),
            )

        self.samples = [dict(sample) for sample in data.get("samples", [])]
        seed = data.get("seed")
        self.seed = None if seed is None else float(seed)
        self.seeded_at = moment(data.get("seeded_at"))
        self.kit_misses = int(data.get("kit_misses", 0))
        self.kit_samples = [dict(sample) for sample in data.get("kit_samples", [])]
        self.rules = int(data.get("rules", 1))
        self.log = [dict(entry) for entry in data.get("log", [])]
        self._running = data.get("running")
        self._since = moment(data.get("since"))
        self._settled = bool(data.get("settled"))
        self._genuine = bool(data.get("genuine"))
        self._seen = moment(data.get("seen"))
        self._run_end = anchor(data.get("run_end"))
        self._rest_end = anchor(data.get("rest_end"))
        reference = data.get("rest_reference")
        self._rest_reference = (
            (float(reference["value"]), datetime.fromisoformat(reference["at"]))
            if reference
            else None
        )
        self._open_start = moment(data.get("open_start"))
        self._doses = [datetime.fromisoformat(at) for at in data.get("doses", [])]
        held = data.get("held")
        self._held = (
            (float(held["value"]), datetime.fromisoformat(held["at"])) if held else None
        )

    # --- the offset --------------------------------------------------------
    def learned(self) -> tuple[float | None, float | None, int]:
        """Median of the last samples, how far they lie from it, their count.

        The spread is the median distance to the median: one odd sample does
        not move it, samples that disagree with each other do.
        """
        recent = [float(s["offset"]) for s in self.samples[-self.settings.samples :]]
        if not recent:
            return None, None, 0
        middle = median(recent)
        spread = median(abs(value - middle) for value in recent)
        return middle, spread, len(recent)

    def kit_offset(self) -> tuple[float | None, int]:
        """The offset water tests give, and of how many days.

        The median of the newest tests that agree with each other, one a
        day; None until two days of them do. A test that stands apart from
        the newer ones, and all those before it, are left out.
        """
        chosen: list[float] = []
        for sample in reversed(self.kit_samples[-KIT_DAYS:]):
            values = [*chosen, float(sample["offset"])]
            if max(values) - min(values) > KIT_AGREE:
                break
            chosen = values
        if len(chosen) < KIT_MIN_DAYS:
            return None, len(chosen)
        return median(chosen), len(chosen)

    def running_raw(self, now: datetime) -> tuple[float, datetime] | None:
        """The settled reading with flow a test of now compares with.

        The one of now with the pump running; shortly after a stop, the
        one that run ended at. None: no such reading, or something was
        added to the water around it.
        """
        found: tuple[float, datetime] | None = None
        last = self.last
        if self._running and self._settled:
            if last is not None and last.raw is not None and not last.estimated:
                found = (last.raw, self._seen or now)
        elif self._running is False and self._run_end is not None:
            run = self._run_end
            if run.settled and now - run.at <= KIT_GRACE:
                found = (run.value, run.at)
        if found is None or not self._in_water(found[0]):
            return None
        if self.water_since is not None and found[1] < self.water_since:
            return None
        if self._dosed_between(found[1] - DOSE_GUARD, now):
            return None
        return found

    def add_kit(self, now: datetime, day: str, kit: float) -> float | None:
        """A water test taken now: what it says the offset is, if anything.

        One sample a day, the last one of it. The test is not a doubtful
        one: the caller sees to that.
        """
        found = self.running_raw(now)
        if found is None:
            return None
        offset = round(found[0] - kit, 4)
        self.kit_samples = [s for s in self.kit_samples if s.get("day") != day]
        self.kit_samples.append(
            {
                "at": now.isoformat(),
                "day": day,
                "offset": offset,
                "running": round(found[0], 4),
                "kit": kit,
            }
        )
        self.kit_samples = self.kit_samples[-KIT_KEPT:]
        return offset

    def status(self) -> dict[str, Any]:
        """The offset in use, where it comes from and whether it is trusted.

        ``rest_shift`` is what is added to a reading at rest: only when the
        offset comes from water tests, which say that the reading at rest
        is not the water either. ``rest_trusted`` says whether a reading at
        rest stands for the water like the corrected one with flow does:
        not with an offset from water tests while the reading at rest is
        not corrected, and not with a fixed offset that the jump seen at
        the stops of the pump contradicts.
        """
        settings = self.settings
        offset, spread, count = self.learned()
        kit, kit_days = self.kit_offset()
        result: dict[str, Any] = {
            "mode": settings.mode,
            "offset": 0.0,
            "source": SOURCE_NONE,
            "learned": offset,
            "spread": spread,
            "samples": count,
            "seed": self.seed,
            "learned_at": self.samples[-1]["at"] if self.samples else None,
            "problem": None,
            "kit_offset": kit,
            "kit_days": kit_days,
            "rest_shift": None,
            "rest_trusted": True,
        }
        steady = (
            count >= MIN_SAMPLES
            and offset is not None
            and spread is not None
            and abs(offset) <= settings.max_offset
            and spread <= settings.max_spread
        )
        if settings.mode == MODE_MANUAL:
            result.update(
                offset=settings.manual,
                source=SOURCE_MANUAL,
                rest_trusted=not steady
                or abs(float(offset or 0.0) - settings.manual) <= REST_AGREE,
            )
        elif settings.mode == MODE_AUTO:
            if kit is not None and abs(kit) <= settings.max_offset:
                # Checked against the water itself: it comes before what
                # the starts and stops of the pump say.
                shift = float(offset or 0.0) - kit if steady else None
                result.update(
                    offset=kit,
                    source=SOURCE_KIT,
                    rest_shift=shift,
                    rest_trusted=shift is not None,
                )
            elif count >= MIN_SAMPLES and offset is not None and spread is not None:
                if abs(offset) > settings.max_offset:
                    result["problem"] = PROBLEM_TOO_LARGE
                elif spread > settings.max_spread:
                    result["problem"] = PROBLEM_TOO_SCATTERED
                else:
                    result.update(offset=offset, source=SOURCE_LEARNED)
            elif self.seed is not None:
                if abs(self.seed) > settings.max_offset:
                    result["problem"] = PROBLEM_TOO_LARGE
                else:
                    result.update(offset=self.seed, source=SOURCE_SEED)
            elif settings.manual:
                result.update(offset=settings.manual, source=SOURCE_MANUAL)
        return result

    @property
    def offset(self) -> float:
        """What is taken off a reading with flow now."""
        return float(self.status()["offset"])

    @property
    def active(self) -> bool:
        """Whether readings are corrected at all."""
        return self.settings.mode != MODE_OFF

    @property
    def problem(self) -> str | None:
        """Why the learned offset is not applied; None: it is, or none yet."""
        return self.status()["problem"]

    def forget(self) -> None:
        """Drop what was learned; the phase under way is kept."""
        self.samples = []
        self.kit_samples = []
        self.seed = None
        self.seeded_at = None
        self.kit_misses = 0
        self._open_start = None

    # --- what moves the water ----------------------------------------------
    def dosed(self, at: datetime) -> None:
        """Something that moves this reading was added to the water."""
        self._doses.append(at)
        oldest = at - DOSES_KEPT
        self._doses = [dose for dose in self._doses if dose >= oldest]

    def _dosed_between(self, start: datetime, end: datetime) -> bool:
        return any(start <= at <= end for at in self._doses)

    # --- the phase ---------------------------------------------------------
    def phase(self) -> str | None:
        """The phase the reading is in; None: the pump state is not known."""
        if self._running is None:
            return None
        if self._running:
            return PHASE_RUNNING_SETTLED if self._settled else PHASE_RUNNING_SETTLING
        return PHASE_RESTING_SETTLED if self._settled else PHASE_RESTING_SETTLING

    def _waits(self) -> tuple[float, float]:
        settings = self.settings
        if self._running:
            return settings.run_min_minutes, settings.run_max_minutes
        return settings.rest_min_minutes, settings.rest_max_minutes

    def until(self) -> datetime | None:
        """When a reading that never settles is taken as it is."""
        if self._since is None or self._settled or self._running is None:
            return None
        return self._since + timedelta(minutes=self._waits()[1])

    def _new_phase(self, now: datetime, running: bool | None) -> None:
        self._running = running
        self._since = now if running is not None else None
        self._settled = False
        self._genuine = False
        self._rest_reference = None
        self._window.clear()

    def _transition(self, now: datetime, running: bool | None) -> None:
        """The pump started or stopped: note how the phase before ended."""
        ended = _late(self._window)
        anchor = (
            _Anchor(ended, now, self._settled and self._genuine, self._since)
            if ended is not None and self._since is not None
            else None
        )
        if self._running is True:
            self._run_end = anchor
            if anchor is not None and anchor.settled:
                self._refine_start(anchor)
            self._rest_end = None  # that pause made its sample, or never will
            self._open_start = None
        elif self._running is False:
            self._rest_end = anchor
            self._run_end = None
        if running is None:
            self._run_end = None
            self._rest_end = None
            self._open_start = None
        self._new_phase(now, running)

    def _check_settled(self, now: datetime) -> None:
        """Whether the reading has stopped drifting since the transition."""
        if self._settled or self._since is None or self._running is None:
            return
        settings = self.settings
        shortest, longest = self._waits()
        waited = (now - self._since).total_seconds() / 60.0
        if waited < shortest:
            return
        if settings.window_minutes <= 0:
            self._settled = self._genuine = True
        else:
            drift = self.drift(now)
            if drift is not None and abs(drift) <= settings.tolerance:
                self._settled = self._genuine = True
            elif waited >= longest:
                # It never settled: better a reading that moves than none.
                self._settled = True
        if self._settled and self._genuine:
            self._on_settled(now)

    def drift(self, now: datetime) -> float | None:
        """How much the reading moved over the window; None: too little seen."""
        window = self.settings.window_minutes * 60.0
        if len(self._window) < SETTLE_MIN_SAMPLES:
            return None
        if (now - self._window[0][0]).total_seconds() < SETTLE_SPAN * window:
            return None
        return _drift(self._window)

    def disturb(self, now: datetime) -> None:
        """The probe was taken out of the water: the phase starts again."""
        self._run_end = self._rest_end = None
        self._open_start = None
        if self._seen is not None:
            self._new_phase(now, self._running)

    # --- learning ----------------------------------------------------------
    def _in_water(self, value: float) -> bool:
        """Whether a reading is one the water of a pool may give."""
        settings = self.settings
        if settings.valid_min is not None and value < settings.valid_min:
            return False
        return settings.valid_max is None or value <= settings.valid_max

    def rejects(self, sample: dict[str, Any]) -> str | None:
        """Why a sample is not one of this probe in the water; None: it is."""
        since = self.water_since
        if since is not None:
            start = sample.get("since") or sample["at"]
            if datetime.fromisoformat(start) < since:
                return REJECT_BEFORE
        if not self._in_water(float(sample["running"])) or not self._in_water(
            float(sample["resting"])
        ):
            return REJECT_RANGE
        return None

    def note(self, at: datetime, event: str, **details: Any) -> None:
        """Keep what was done to the samples as a whole."""
        self.log.append({"at": at.isoformat(), "event": event, **details})
        del self.log[:-LOG_KEPT]

    def prune(self, now: datetime) -> int:
        """Drop the samples that are not of this probe in the water."""
        dropped: dict[str, int] = {}
        kept = []
        for sample in self.samples:
            why = self.rejects(sample)
            if why is None:
                kept.append(sample)
            else:
                dropped[why] = dropped.get(why, 0) + 1
        if not dropped:
            return 0
        self.samples = kept
        if self.seed is not None:
            # The seed was the median of what the history gave.
            offset, _, count = self.learned()
            self.seed = offset if count else None
        self.note(now, LOG_PRUNED, dropped=dropped, kept=len(kept))
        return sum(dropped.values())

    def calibrated(self, now: datetime) -> None:
        """The probe was calibrated or changed: it reads anew from now on.

        What it read more with flow before says nothing certain about what
        it does now, and it was out of the water meanwhile.
        """
        self.water_since = now
        self.kit_samples = []
        self.prune(now)
        self.disturb(now)

    def _add(
        self,
        kind: str,
        running: float,
        resting: float,
        at: datetime,
        since: datetime | None = None,
    ) -> None:
        """Keep a sample; ``since`` is when the first of its readings began."""
        sample = {
            "offset": round(running - resting, 4),
            "at": at.isoformat(),
            "kind": kind,
            "running": round(running, 4),
            "resting": round(resting, 4),
            "since": (since or at).isoformat(),
        }
        if self.rejects(sample) is not None:
            return
        self.samples.append(sample)
        # A few more than the median takes, to see what it leaves behind.
        del self.samples[: -max(self.settings.samples * 2, MIN_SAMPLES)]

    def _on_settled(self, now: datetime) -> None:
        """A reading just settled: it may close a sample."""
        value = _late(self._window)
        if value is None or self._since is None:
            return
        shortest = timedelta(minutes=self.settings.rest_min_minutes)
        if self._running:
            rest = self._rest_end
            self._rest_end = None
            if rest is None or not rest.settled:
                return
            if rest.at - rest.since < shortest:
                return
            # After a long pause the water standing in the pipe is no
            # longer the one of the pool, and its reading wanders.
            if rest.at - rest.since > timedelta(minutes=self.settings.rest_max_minutes):
                return
            # Also during the pause: what is added by hand then reaches the
            # pool, not the water standing in the pipe.
            if self._dosed_between(rest.since - DOSE_GUARD, now):
                return
            self._add(SAMPLE_START, value, rest.value, now, rest.since)
            self._open_start = rest.at
            return
        run = self._run_end
        if run is None or not run.settled:
            return
        if self._dosed_between(run.at - DOSE_GUARD, now):
            return
        self._add(SAMPLE_STOP, run.value, value, now, run.since)

    def _refine_start(self, run: _Anchor) -> None:
        """The run is over: its sample takes the reading it ended at.

        A reading may pass the test of drift while it still comes back
        slowly from the jump of the start; with nothing dosed since, the
        one at the end of the run is the better one.
        """
        since, self._open_start = self._open_start, None
        if since is None or not self.samples:
            return
        sample = self.samples[-1]
        if sample.get("kind") != SAMPLE_START:
            return
        if self._dosed_between(since, run.at):
            return
        if not self._in_water(run.value):
            return
        sample["running"] = round(run.value, 4)
        sample["offset"] = round(run.value - float(sample["resting"]), 4)

    # --- one step ----------------------------------------------------------
    def observe(
        self, now: datetime, raw: float | None, running: bool | None
    ) -> Estimate:
        """Take a reading and the state of the pump; give the corrected value.

        ``raw`` is None when the probe gives no usable reading now.
        """
        resumed = (
            self._seen is not None
            and running == self._running
            and now - self._seen <= RESUME_GAP
        )
        if self._seen is None or (self._since is None and running is not None):
            self._new_phase(now, running)
        elif running != self._running:
            if now - self._seen > RESUME_GAP:
                # Not followed while it happened: nothing to learn from it.
                self._run_end = self._rest_end = None
                self._open_start = None
                self._new_phase(now, running)
            else:
                self._transition(now, running)
        elif not resumed:
            # Same state after a long gap: the pump may have cycled meanwhile.
            self._run_end = self._rest_end = None
            self._open_start = None
            self._new_phase(now, running)
        self._seen = now
        if raw is not None and self._running is not None:
            if not self._window or now - self._window[-1][0] >= MIN_SPACING:
                self._window.append((now, raw))
            oldest = now - timedelta(minutes=max(self.settings.window_minutes, 1.0))
            while self._window and self._window[0][0] < oldest:
                self._window.popleft()
            self._check_settled(now)
        self.last = self._estimate(now, raw)
        return self.last

    def _estimate(self, now: datetime, raw: float | None) -> Estimate:
        status = self.status()
        offset = float(status["offset"])
        phase = self.phase()
        if raw is not None and self._settled and self._running:
            value = raw - offset
            self._held = (value, now)
            return Estimate(value, raw, phase, False, None, offset)
        if raw is not None and self._settled and self._running is False:
            # The reading at rest stands for the water of the pool while
            # the pause is young. Later it is the water left in the pipe,
            # which wanders by itself: the last one taken in time is kept.
            longest = timedelta(minutes=self.settings.rest_max_minutes)
            fresh = self._since is not None and now - self._since <= longest
            if fresh or self._rest_reference is None:
                # Water tests may say the reading at rest is off too.
                value = raw + float(status["rest_shift"] or 0.0)
                self._rest_reference = (value, now)
                self._held = (value, now)
            return Estimate(self._rest_reference[0], raw, phase, False, None, offset)
        if self._running is None or self._settled:
            reason = REASON_NO_READING
        elif self._running:
            reason = REASON_PUMP_STARTED
        else:
            reason = REASON_PUMP_STOPPED
        held = self._held[0] if self._held else None
        return Estimate(held, raw, phase, True, reason, offset)

    @property
    def rest_reference(self) -> tuple[float, datetime] | None:
        """The reading at rest of this pause that stands for the water."""
        return self._rest_reference

    @property
    def held(self) -> tuple[float, datetime] | None:
        """The last corrected value that was measured, and when."""
        return self._held

    # --- history -----------------------------------------------------------
    def replay(
        self,
        readings: list[tuple[datetime, float | None]],
        pump: list[tuple[datetime, bool | None]],
        doses: Iterable[datetime],
        end: datetime,
    ) -> list[dict[str, Any]]:
        """Samples a history would have given, by the same rules.

        ``readings`` and ``pump`` are the changes of state of the probe and
        of the pump, oldest first: each value stands until the next one. The
        history is walked in steps, so a reading that did not change for an
        hour still counts as an hour of readings.
        """
        if not readings or not pump:
            return []
        model = FlowOffset(self.settings)
        model.water_since = self.water_since
        for at in sorted(doses):
            model._doses.append(at)
        now = max(readings[0][0], pump[0][0])
        r = p = 0
        while now <= end:
            while r + 1 < len(readings) and readings[r + 1][0] <= now:
                r += 1
            while p + 1 < len(pump) and pump[p + 1][0] <= now:
                p += 1
            model.observe(now, readings[r][1], pump[p][1])
            # Never past a change of the pump: a transition is seen on time.
            step = REPLAY_STEP
            if p + 1 < len(pump) and now < pump[p + 1][0] < now + step:
                step = pump[p + 1][0] - now
            now += step
        return model.samples

    def seed_from(self, samples: list[dict[str, Any]], now: datetime) -> None:
        """Start from the samples of a history."""
        self.samples = [{**sample, "history": True} for sample in samples]
        del self.samples[: -max(self.settings.samples * 2, MIN_SAMPLES)]
        offset, _, count = self.learned()
        self.seed = offset if count else None
        self.seeded_at = now
        self.rules = RULES
