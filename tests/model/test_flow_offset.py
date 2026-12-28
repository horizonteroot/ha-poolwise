"""What a probe reads more with the pump running: phases, corrected value
and learned offset, with the curves of a real installation.

The pH probe of that pool, read every 10 seconds (24 and 25 December):

* pump stopped, 7.17; start at 14:00: 8.02 five seconds later, 7.60 after
  20 minutes, 7.40 after 90;
* stop at 16:09 with 7.33: 5.80 ten seconds later, 6.72 after 20 minutes,
  6.80 after 110, and flat between 6.80 and 6.83 all night;
* start at 10:25 with 6.81: 7.55 ten seconds later, 7.41 after 5 minutes,
  7.35 after 18; stop at 10:43 with 7.35: 5.93 ten seconds later, 6.51
  after 2 minutes; start again at 10:45: 7.59 ten seconds later.

The 7.17 of the first morning and the 6.81 of the night are not the same
water: acid was dosed a quarter of an hour after the start of 14:00, from
the 7.6 the probe read then.

A test kit read 7.0 to 7.1 that day: the reading at rest, not the one with
flow. The ORP rises some 16 mV at a stop (641 to 657) and is back in a
minute or two; it falls some 8 mV at a start.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
import math

import pytest

from custom_components.poolwise.model.flow_offset import (
    MODE_MANUAL,
    MODE_OFF,
    PHASE_RESTING_SETTLED,
    PHASE_RESTING_SETTLING,
    PHASE_RUNNING_SETTLED,
    PHASE_RUNNING_SETTLING,
    PROBLEM_TOO_LARGE,
    PROBLEM_TOO_SCATTERED,
    REASON_PUMP_STARTED,
    REASON_PUMP_STOPPED,
    SOURCE_KIT,
    SOURCE_LEARNED,
    SOURCE_MANUAL,
    SOURCE_SEED,
    FlowOffset,
    FlowOffsetSettings,
)

DAY1 = datetime(2026, 12, 24, 0, 0, tzinfo=UTC)
STEP = timedelta(seconds=10)


def _at(day: int, hour: int, minute: int = 0) -> datetime:
    return DAY1 + timedelta(days=day, hours=hour, minutes=minute)


def _relax(
    minutes: float, first: float, final: float, tau: float, jump: float = 0.0
) -> float:
    """A jump that dies out fast over a slow relaxation to the settled value."""
    slow = (first - final) * math.exp(-minutes / tau)
    return final + slow + jump * math.exp(-minutes / 0.5)


# (time, pump on) of the two days, then the reading of each stretch.
PUMP = [
    (_at(0, 0), False),
    (_at(0, 14, 0), True),
    (_at(0, 16, 9), False),
    (_at(1, 10, 25), True),
    (_at(1, 10, 43), False),
    (_at(1, 10, 45), True),
    (_at(1, 13, 0), False),
    # From here on it is made up, as the day could go on: a pause of two
    # hours and another run.
    (_at(1, 15, 0), True),
    (_at(1, 17, 0), False),
]
END = _at(1, 19, 0)
# The acid dosed on the 24th, from a reading that had not settled.
DOSES = [_at(0, 14, 16)]


def real_ph(now: datetime) -> float:
    """The pH the probe read, from the curves above."""
    if now < PUMP[1][0]:
        return 7.17
    if now < PUMP[2][0]:
        minutes = (now - PUMP[1][0]).total_seconds() / 60.0
        # 8.02 at once, about 7.6 after 20 minutes, 7.40 after 90, 7.33 at
        # the stop: a fast jump over a relaxation of an hour and a half.
        return 7.20 + 0.54 * math.exp(-minutes / 90.5) + 0.28 * math.exp(-minutes / 5.0)
    if now < PUMP[3][0]:
        minutes = (now - PUMP[2][0]).total_seconds() / 60.0
        # 5.80 at once, 6.72 after 20 minutes, 6.80 after 110, then 6.81.
        return 6.81 - 0.09 * math.exp(-minutes / 45.0) - 0.92 * math.exp(-minutes / 4.0)
    if now < PUMP[4][0]:
        minutes = (now - PUMP[3][0]).total_seconds() / 60.0
        # 7.55 at once, 7.41 after 5 minutes, 7.35 after 18.
        return 7.34 + 0.21 * math.exp(-minutes / 5.0)
    if now < PUMP[5][0]:
        minutes = (now - PUMP[4][0]).total_seconds() / 60.0
        # 5.93 at once, 6.51 after 2 minutes.
        return 6.81 - 0.88 * math.exp(-minutes / 1.9)
    running, since = False, PUMP[5][0]
    for at, state in PUMP[5:]:
        if at <= now:
            running, since = state, at
    minutes = (now - since).total_seconds() / 60.0
    if running:
        return 7.34 + 0.25 * math.exp(-minutes / 6.0)
    return 6.82 - 0.09 * math.exp(-minutes / 45.0) - 0.9 * math.exp(-minutes / 4.0)


def real_orp(now: datetime) -> float:
    """The ORP of the same days: a bump at each stop, a dip at each start."""
    running = False
    since = PUMP[0][0]
    for at, state in PUMP:
        if at <= now:
            running, since = state, at
    minutes = (now - since).total_seconds() / 60.0
    if running:
        return 641.0 - 8.0 * math.exp(-minutes / 1.0)
    return 643.0 + 14.0 * math.exp(-minutes / 0.8)


def pump_at(now: datetime) -> bool:
    running = False
    for at, state in PUMP:
        if at <= now:
            running = state
    return running


def walk(model: FlowOffset, curve, start: datetime, end: datetime, doses=()):
    """Feed a model the curve between two times; every estimate it gave."""
    pending = sorted([*DOSES, *doses])
    estimates = []
    now = start
    while now <= end:
        while pending and pending[0] <= now:
            model.dosed(pending.pop(0))
        estimates.append((now, model.observe(now, round(curve(now), 3), pump_at(now))))
        now += STEP
    return estimates


def test_the_curves_are_the_real_ones() -> None:
    assert real_ph(_at(0, 13, 59)) == 7.17
    assert real_ph(_at(0, 14, 0) + timedelta(seconds=5)) == pytest.approx(
        8.02, abs=0.03
    )
    assert real_ph(_at(0, 14, 20)) == pytest.approx(7.60, abs=0.05)
    assert real_ph(_at(0, 15, 30)) == pytest.approx(7.40, abs=0.02)
    assert real_ph(_at(0, 16, 9) - STEP) == pytest.approx(7.33, abs=0.01)
    assert real_ph(_at(0, 16, 9) + timedelta(seconds=10)) == pytest.approx(
        5.80, abs=0.1
    )
    assert real_ph(_at(0, 16, 29)) == pytest.approx(6.72, abs=0.03)
    assert real_ph(_at(0, 17, 59)) == pytest.approx(6.80, abs=0.01)
    assert real_ph(_at(1, 10, 30)) == pytest.approx(7.41, abs=0.02)
    assert real_ph(_at(1, 10, 43) - STEP) == pytest.approx(7.35, abs=0.01)


def test_it_learns_half_a_ph_from_the_real_curves() -> None:
    model = FlowOffset()
    walk(model, real_ph, PUMP[0][0], END)

    offset, spread, count = model.learned()
    kinds = [sample["kind"] for sample in model.samples]
    # The stop of the 24th, the one of 13:00, the start of 15:00 after two
    # hours at rest and the stop of 17:00. The start of 10:25 comes after a
    # night at rest, and the 18 minutes it ran and the 2 minutes at rest
    # that followed teach nothing.
    assert kinds == ["stop", "stop", "start", "stop"]
    assert count == 4
    assert offset == pytest.approx(0.53, abs=0.05)
    assert spread <= 0.05
    status = model.status()
    assert status["source"] == SOURCE_LEARNED
    assert status["problem"] is None
    assert model.offset == offset


def test_the_orp_offset_is_a_few_millivolts() -> None:
    model = FlowOffset(
        FlowOffsetSettings(tolerance=5.0, max_offset=100.0, max_spread=20.0)
    )
    walk(model, real_orp, PUMP[0][0], END)

    offset, spread, count = model.learned()
    assert count == 4
    assert -5.0 <= offset <= 0.0
    assert spread <= 2.0


def test_the_corrected_value_is_stable_across_starts_and_stops() -> None:
    model = FlowOffset(FlowOffsetSettings(mode=MODE_MANUAL, manual=0.52))
    estimates = walk(model, real_ph, _at(0, 12), END)

    values = [e.value for _, e in estimates if e.value is not None]
    raws = [e.raw for _, e in estimates]
    # The probe went from 5.8 to 8.0; what is shown stays near the 6.8 to
    # 7.2 the test kit found.
    assert max(raws) - min(raws) > 2.0
    assert min(values) >= 6.75
    assert max(values) <= 7.25
    # Once the reading with flow is the settled one, the corrected value is
    # the reading at rest of that water.
    late = [e.value for at, e in estimates if _at(0, 15, 40) <= at < _at(0, 16, 9)]
    assert max(late) - min(late) < 0.05
    assert late[-1] == pytest.approx(6.83, abs=0.04)


def test_transitions_hold_the_last_value_as_an_estimate() -> None:
    model = FlowOffset(FlowOffsetSettings(mode=MODE_MANUAL, manual=0.52))
    estimates = dict(walk(model, real_ph, _at(0, 12), _at(1, 12)))

    resting = estimates[_at(0, 13, 59)]
    assert resting.phase == PHASE_RESTING_SETTLED
    assert not resting.estimated
    assert resting.value == resting.raw == 7.17

    # Just started: 8.02 on the probe, the 7.17 of before is held.
    started = estimates[_at(0, 14, 0) + STEP]
    assert started.phase == PHASE_RUNNING_SETTLING
    assert started.estimated
    assert started.reason == REASON_PUMP_STARTED
    assert started.raw > 7.9
    assert started.value == 7.17

    running = estimates[_at(0, 16, 0)]
    assert running.phase == PHASE_RUNNING_SETTLED
    assert not running.estimated
    assert running.value == pytest.approx(running.raw - 0.52)

    # Just stopped: 5.8 on the probe, the last corrected value is held for
    # the hour the reading at rest needs.
    stopped = estimates[_at(0, 16, 9) + STEP]
    assert stopped.phase == PHASE_RESTING_SETTLING
    assert stopped.estimated
    assert stopped.reason == REASON_PUMP_STOPPED
    assert stopped.raw < 6.0
    assert stopped.value == pytest.approx(running.value, abs=0.03)
    assert estimates[_at(0, 17, 0)].phase == PHASE_RESTING_SETTLING
    assert estimates[_at(0, 17, 0)].value == stopped.value

    rested = estimates[_at(0, 17, 20)]
    assert rested.phase == PHASE_RESTING_SETTLED
    assert not rested.estimated
    assert rested.value == rested.raw


def test_the_water_left_in_the_pipe_is_not_followed_all_night() -> None:
    """At rest the real ORP read 631 mV after an hour, 644 after four and
    589 the next morning; 648 as soon as the water moved again."""

    def wandering(now: datetime) -> float:
        if pump_at(now):
            return 628.0 if now < _at(1, 0) else 648.0
        hours = (now - PUMP[2][0]).total_seconds() / 3600.0
        if hours <= 4:
            return 631.0 + 13.0 * max(hours - 1.0, 0.0) / 3.0
        return 644.0 - 55.0 * (hours - 4.0) / 14.0

    model = FlowOffset(FlowOffsetSettings(tolerance=5.0, max_offset=100.0))
    estimates = dict(walk(model, wandering, _at(0, 14), _at(1, 12)))

    # Followed while the pause is young, then kept.
    assert estimates[_at(0, 17, 30)].value == pytest.approx(632.5, abs=1.5)
    assert estimates[_at(0, 20, 9)].value == pytest.approx(644.0, abs=1.0)
    morning = estimates[_at(1, 10, 20)]
    assert morning.phase == PHASE_RESTING_SETTLED
    assert morning.raw == pytest.approx(589.0, abs=1.5)
    assert morning.value == pytest.approx(644.0, abs=1.0)
    # One sample, from the reading an hour after the stop; the start after
    # the night teaches nothing, or it would say +59 mV.
    assert [s["kind"] for s in model.samples] == ["stop"]
    assert model.samples[0]["offset"] == pytest.approx(-3.0, abs=1.0)


def test_a_dose_in_between_discards_the_sample() -> None:
    clean = FlowOffset()
    walk(clean, real_ph, PUMP[0][0], _at(1, 10))
    assert [s["kind"] for s in clean.samples] == ["stop"]

    # Acid went in a quarter of an hour before the pump stopped: the
    # reading at rest is of water the reading with flow never saw mixed.
    dosed = FlowOffset()
    walk(dosed, real_ph, PUMP[0][0], _at(1, 10), doses=[_at(0, 15, 55)])
    assert dosed.samples == []

    # Product added by hand before the reading at rest had settled.
    by_hand = FlowOffset()
    walk(by_hand, real_ph, PUMP[0][0], _at(1, 10), doses=[_at(0, 16, 40)])
    assert by_hand.samples == []

    # A dose between the reading at rest and the settled one with flow.
    whole = FlowOffset()
    walk(whole, real_ph, _at(1, 11), _at(1, 16, 59))
    assert [s["kind"] for s in whole.samples] == ["stop", "start"]
    start = FlowOffset()
    walk(start, real_ph, _at(1, 11), _at(1, 16, 59), doses=[_at(1, 15, 5)])
    assert [s["kind"] for s in start.samples] == ["stop"]

    # Or added by hand during the pause: it reached the pool, not the pipe.
    paused = FlowOffset()
    walk(paused, real_ph, _at(1, 11), _at(1, 16, 59), doses=[_at(1, 14, 30)])
    assert [s["kind"] for s in paused.samples] == ["stop"]


def test_short_runs_and_short_pauses_teach_nothing() -> None:
    model = FlowOffset()
    estimates = dict(walk(model, real_ph, _at(1, 10, 0), _at(1, 12, 59)))

    # 18 minutes with flow that did settle, then 2 minutes at rest: no
    # sample from that pause, on either side of it.
    assert estimates[_at(1, 10, 44)].phase == PHASE_RESTING_SETTLING
    assert model.samples == []


def test_a_reading_that_never_settles_is_used_but_not_learned() -> None:
    settings = FlowOffsetSettings(rest_min_minutes=60, rest_max_minutes=240)
    model = FlowOffset(settings)
    start = _at(0, 6)

    def drifting(now: datetime) -> float:
        # Falls 0.01 a minute for ever at rest; flat with flow.
        if pump_at(now):
            return 7.4
        return 7.0 - 0.01 * (now - start).total_seconds() / 60.0

    estimates = dict(walk(model, drifting, start, _at(0, 13, 59)))
    assert estimates[_at(0, 9, 0)].phase == PHASE_RESTING_SETTLING
    late = estimates[_at(0, 10, 1)]
    assert late.phase == PHASE_RESTING_SETTLED
    assert not late.estimated

    walk(model, drifting, _at(0, 14), _at(0, 16))
    assert model.samples == []


def test_too_large_or_too_scattered_is_not_applied() -> None:
    model = FlowOffset(FlowOffsetSettings(max_offset=1.0, max_spread=0.15))
    for index, offset in enumerate((1.3, 1.25, 1.35)):
        model._add("stop", 7.0 + offset, 7.0, _at(0, index))
    status = model.status()
    assert status["problem"] == PROBLEM_TOO_LARGE
    assert status["offset"] == 0.0
    assert model.problem == PROBLEM_TOO_LARGE

    scattered = FlowOffset(FlowOffsetSettings(max_offset=1.0, max_spread=0.15))
    for index, offset in enumerate((0.1, 0.5, 0.9, 0.2, 0.8)):
        scattered._add("stop", 7.0 + offset, 7.0, _at(0, index))
    status = scattered.status()
    assert status["problem"] == PROBLEM_TOO_SCATTERED
    assert status["offset"] == 0.0

    # One odd sample among good ones does not stop anything.
    fine = FlowOffset()
    for index, offset in enumerate((0.5, 0.52, 0.9, 0.51, 0.49)):
        fine._add("stop", 7.0 + offset, 7.0, _at(0, index))
    assert fine.problem is None
    assert fine.offset == pytest.approx(0.51)


def test_the_seed_or_the_manual_value_until_three_samples() -> None:
    model = FlowOffset(FlowOffsetSettings(manual=0.4))
    assert model.status()["source"] == SOURCE_MANUAL
    assert model.offset == 0.4

    model.seed_from(
        [{"offset": 0.5, "at": _at(0, 1).isoformat(), "kind": "stop"}], _at(0, 2)
    )
    assert model.status()["source"] == SOURCE_SEED
    assert model.offset == 0.5

    model._add("stop", 7.6, 7.0, _at(0, 3))
    assert model.status()["source"] == SOURCE_SEED
    model._add("stop", 7.6, 7.0, _at(0, 4))
    assert model.status()["source"] == SOURCE_LEARNED
    assert model.offset == 0.6

    model.forget()
    assert model.samples == []
    assert model.offset == 0.4


def test_only_the_last_samples_count() -> None:
    model = FlowOffset(FlowOffsetSettings(samples=3))
    for index, offset in enumerate((0.2, 0.2, 0.2, 0.5, 0.52, 0.48)):
        model._add("stop", 7.0 + offset, 7.0, _at(0, index))
    offset, _, count = model.learned()
    assert count == 3
    assert offset == pytest.approx(0.5)


def test_off_and_manual() -> None:
    off = FlowOffset(FlowOffsetSettings(mode=MODE_OFF))
    off._add("stop", 7.5, 7.0, _at(0, 1))
    assert not off.active
    assert off.offset == 0.0

    manual = FlowOffset(FlowOffsetSettings(mode=MODE_MANUAL, manual=-0.3))
    for index in range(4):
        manual._add("stop", 7.5, 7.0, _at(0, index))
    assert manual.offset == -0.3


def test_the_state_survives_a_restart() -> None:
    model = FlowOffset()
    walk(model, real_ph, PUMP[0][0], _at(0, 16, 30))
    saved = model.as_dict()

    again = FlowOffset()
    again.load(saved)
    walk(again, real_ph, _at(0, 16, 31), _at(1, 10))
    # The stop of 16:09 was seen before the restart; its sample comes after.
    assert [s["kind"] for s in again.samples] == ["stop"]
    assert again.samples[0]["offset"] == pytest.approx(0.5, abs=0.08)

    # Not fed for hours: whatever happened meanwhile teaches nothing.
    late = FlowOffset()
    late.load(saved)
    walk(late, real_ph, _at(0, 22), _at(1, 10))
    assert late.samples == []
    assert late.phase() == PHASE_RESTING_SETTLED


def test_a_probe_out_of_the_water_starts_the_phase_again() -> None:
    model = FlowOffset()
    walk(model, real_ph, PUMP[0][0], _at(0, 13))
    assert model.phase() == PHASE_RESTING_SETTLED
    model.disturb(_at(0, 13))
    assert model.phase() == PHASE_RESTING_SETTLING
    walk(model, real_ph, _at(0, 13) + STEP, _at(0, 16))
    assert model.samples == []


def test_the_history_gives_the_same_samples() -> None:
    """Replayed from changes of state only, as the recorder keeps them."""
    readings: list[tuple[datetime, float | None]] = []
    now = PUMP[0][0]
    while now <= END:
        value = round(real_ph(now), 2)
        if not readings or readings[-1][1] != value:
            readings.append((now, value))
        now += STEP
    live = FlowOffset()
    walk(live, real_ph, PUMP[0][0], END)

    model = FlowOffset()
    samples = model.replay(readings, list(PUMP), DOSES, END)
    # Two decimals and a coarser step: the 18 minutes of 10:25 may or may
    # not pass the test of drift, the two stops always do.
    stops = [s for s in samples if s["kind"] == "stop"]
    assert len(stops) == 3
    expected = [s for s in live.samples if s["kind"] == "stop"]
    for found, wanted in zip(stops, expected, strict=True):
        assert found["offset"] == pytest.approx(wanted["offset"], abs=0.02)

    model.seed_from(samples, END)
    assert model.status()["source"] in (SOURCE_SEED, SOURCE_LEARNED)
    assert model.offset == pytest.approx(0.5, abs=0.08)
    assert all(sample["history"] for sample in model.samples)

    # A dose in the history discards its sample there too.
    dosed = FlowOffset().replay(readings, list(PUMP), [*DOSES, _at(0, 15, 50)], END)
    assert len([s for s in dosed if s["kind"] == "stop"]) == 2


# What the history of that pool gave the first time it was read: two samples
# of the probe fitted before this one, and one that ends with the new probe
# in the standard of pH 10 (it was calibrated at 10:51 UTC).
CALIBRATED = datetime(2026, 12, 24, 10, 51, 20, tzinfo=UTC)
FIRST_SEED = [
    ("start", "2026-12-24T02:02:14+00:00", 7.372, 7.014),
    ("stop", "2026-12-24T03:11:47+00:00", 7.372, 6.74),
    ("stop", "2026-12-24T11:25:51+00:00", 7.385, 7.962),
    ("stop", "2026-12-24T16:09:28+00:00", 7.335, 6.769),
]


def _seeded(since: dict[int, str] | None = None) -> FlowOffset:
    model = FlowOffset(FlowOffsetSettings(valid_min=6.0, valid_max=8.5))
    model.samples = [
        {
            "offset": round(running - resting, 4),
            "at": at,
            "kind": kind,
            "running": running,
            "resting": resting,
            "history": True,
            **({"since": since[index]} if since and index in since else {}),
        }
        for index, (kind, at, running, resting) in enumerate(FIRST_SEED)
    ]
    model.seed = model.learned()[0]
    return model


def test_samples_of_before_the_calibration_are_dropped() -> None:
    model = _seeded()
    assert model.learned()[0] == pytest.approx(0.462)
    model.water_since = CALIBRATED
    assert model.prune(CALIBRATED + timedelta(days=1)) == 2
    # The third ended after the calibration, and a sample kept by the rules
    # of before does not say when it began: the history is read again.
    assert [sample["offset"] for sample in model.samples] == [-0.577, 0.566]
    assert model.log[-1]["event"] == "pruned"
    assert model.log[-1]["dropped"] == {"before_calibration": 2}

    # Its run was of the morning, before the probe was calibrated.
    model = _seeded({2: "2026-12-24T09:29:00+00:00", 3: "2026-12-24T13:00:00+00:00"})
    model.water_since = CALIBRATED
    assert model.prune(CALIBRATED + timedelta(days=1)) == 3
    assert [sample["offset"] for sample in model.samples] == [0.566]
    assert model.seed == pytest.approx(0.566)
    assert model.learned() == (pytest.approx(0.566), 0.0, 1)


def test_a_reading_that_is_not_of_the_water_makes_no_sample() -> None:
    model = FlowOffset(FlowOffsetSettings(valid_min=6.0, valid_max=8.5))
    model._add("stop", 7.4, 8.9, _at(0, 1))  # at rest in a standard
    model._add("stop", 7.4, 5.5, _at(0, 2))
    model._add("stop", 8.6, 7.0, _at(0, 3))
    assert model.samples == []
    model._add("stop", 7.4, 6.9, _at(0, 4))
    assert len(model.samples) == 1
    # One kept before the limits were known goes too.
    model.samples.append({**model.samples[0], "resting": 9.6, "offset": -2.2})
    assert model.prune(_at(0, 5)) == 1
    assert model.log[-1]["dropped"] == {"out_of_range": 1}
    # No limits: as before.
    free = FlowOffset()
    free._add("stop", 7.4, 9.6, _at(0, 1))
    assert len(free.samples) == 1


def test_a_calibration_starts_the_learning_again() -> None:
    model = FlowOffset()
    walk(model, real_ph, PUMP[0][0], _at(0, 15, 0), DOSES)
    model._add("stop", 7.4, 6.9, _at(0, 13))
    assert model.samples
    # Calibrated in the middle of the run of 14:00 to 16:09.
    model.calibrated(_at(0, 15, 0))
    assert model.samples == []
    assert model.water_since == _at(0, 15, 0)
    assert model.phase() == PHASE_RUNNING_SETTLING
    walk(model, real_ph, _at(0, 15, 0), END, DOSES)
    # Only what it read since then counts: the run starts again there.
    calibrated = _at(0, 15, 0).isoformat()
    assert model.samples
    assert all(sample["since"] >= calibrated for sample in model.samples)
    assert model.samples[0]["offset"] == pytest.approx(0.55, abs=0.03)

    # A run under way when it is calibrated teaches nothing by itself.
    model = FlowOffset()
    walk(model, real_ph, PUMP[0][0], _at(0, 16, 0), DOSES)
    model.water_since = _at(0, 16, 0)  # known later, as from a history
    walk(model, real_ph, _at(0, 16, 0), _at(1, 9, 0), DOSES)
    assert model.samples == []


def test_the_rules_and_the_log_survive_a_restart() -> None:
    model = _seeded()
    model.water_since = CALIBRATED
    model.prune(CALIBRATED + timedelta(days=1))
    restored = FlowOffset()
    restored.load(model.as_dict())
    assert restored.rules == model.rules
    assert restored.log == model.log
    # What was kept by a version before these rules says so.
    legacy = model.as_dict()
    legacy.pop("rules")
    restored = FlowOffset()
    restored.load(legacy)
    assert restored.rules == 1


# --- the offset checked against water tests ----------------------------------

# 28 December, the same pool: the probe read 7.368 with flow and 6.96 at
# rest, and the kit 7.1. The offset learned from the starts and the stops
# (0.57, 0.46, 0.42, 0.41) was the jump of the probe, not what it reads more
# than the water.
KIT_DAY = datetime(2026, 12, 27, 0, 0, tzinfo=UTC)
JUMPS = (0.57, 0.46, 0.42, 0.41)


def _steady(model: FlowOffset, start: datetime, minutes: int, raw: float, on: bool):
    """A reading that does not move, every 10 seconds; when it ended."""
    now = start
    for step in range(minutes * 6 + 1):
        now = start + step * STEP
        model.observe(now, raw, on)
    return now


def _learned(settings: FlowOffsetSettings | None = None) -> FlowOffset:
    model = FlowOffset(settings)
    for hour, jump in enumerate(JUMPS):
        model._add("stop", 6.96 + jump, 6.96, KIT_DAY - timedelta(hours=10 - hour))
    return model


def _two_kits(model: FlowOffset) -> datetime:
    """Tests of two days with the pump running: 0.21 and 0.27 over the kit."""
    now = _steady(model, KIT_DAY + timedelta(hours=12), 30, 7.31, True)
    assert model.add_kit(now, "2026-12-27", 7.1) == pytest.approx(0.21)
    now = _steady(model, now + STEP, 24 * 60, 7.368, True)
    assert model.add_kit(now, "2026-12-28", 7.098) == pytest.approx(0.27)
    return now


def test_one_day_of_tests_changes_nothing() -> None:
    model = _learned()
    now = _steady(model, KIT_DAY + timedelta(hours=12), 30, 7.31, True)
    assert model.add_kit(now, "2026-12-27", 7.1) == pytest.approx(0.21)
    # Another one the same day replaces it: still one day.
    assert model.add_kit(now + STEP, "2026-12-27", 7.08) == pytest.approx(0.23)
    status = model.status()
    assert status["source"] == SOURCE_LEARNED
    assert status["offset"] == pytest.approx(0.44)
    assert status["kit_offset"] is None
    assert status["kit_days"] == 1
    assert status["rest_trusted"] is True


def test_tests_of_two_days_set_the_offset_and_correct_the_rest() -> None:
    model = _learned()
    now = _two_kits(model)
    status = model.status()
    assert status["source"] == SOURCE_KIT
    assert status["offset"] == pytest.approx(0.24)
    assert status["learned"] == pytest.approx(0.44)
    assert status["rest_shift"] == pytest.approx(0.20)
    assert status["rest_trusted"] is True

    # With flow the kit is what the corrected value says.
    running = model.observe(now + STEP, 7.368, True)
    assert running.value == pytest.approx(7.128)
    # The pump stops: an hour later the probe reads 6.96 at rest. No step
    # of more than 0.05 between the two.
    stopped = now + 2 * STEP
    rest = None
    for step in range(75 * 6):
        rest = model.observe(stopped + step * STEP, 6.96, False)
    assert rest.phase == PHASE_RESTING_SETTLED
    assert rest.raw == 6.96
    # That stop is one more sample of the jump (0.408): the median is 0.42.
    assert rest.value == pytest.approx(7.14)
    assert abs(rest.value - running.value) <= 0.05
    assert model.rest_reference[0] == pytest.approx(7.14)


def test_without_a_learned_offset_the_rest_is_left_and_not_trusted() -> None:
    model = FlowOffset()
    now = _two_kits(model)
    status = model.status()
    assert status["source"] == SOURCE_KIT
    assert status["offset"] == pytest.approx(0.24)
    assert status["rest_shift"] is None
    assert status["rest_trusted"] is False
    rest = None
    for step in range(75 * 6):
        rest = model.observe(now + step * STEP, 6.96, False)
    assert rest.value == 6.96


def test_tests_that_disagree_do_not_set_the_offset() -> None:
    model = _learned()
    now = _steady(model, KIT_DAY + timedelta(hours=12), 30, 7.31, True)
    assert model.add_kit(now, "2026-12-27", 7.1) == pytest.approx(0.21)
    now = _steady(model, now + STEP, 24 * 60, 7.368, True)
    assert model.add_kit(now, "2026-12-28", 6.95) == pytest.approx(0.418)
    assert model.kit_offset() == (None, 1)
    assert model.status()["source"] == SOURCE_LEARNED
    # A third day that agrees with the second: those two.
    now = _steady(model, now + STEP, 24 * 60, 7.368, True)
    assert model.add_kit(now, "2026-12-29", 6.97) == pytest.approx(0.398)
    offset, days = model.kit_offset()
    assert days == 2
    assert offset == pytest.approx(0.408)


def test_a_fixed_offset_is_not_touched_by_the_tests() -> None:
    model = _learned(FlowOffsetSettings(mode=MODE_MANUAL, manual=0.2))
    _two_kits(model)
    status = model.status()
    assert status["source"] == SOURCE_MANUAL
    assert status["offset"] == 0.2
    # What the kit would give is shown, and the rest is known not to be on
    # the scale of the corrected reading: the jump at the stops is 0.44.
    assert status["kit_offset"] == pytest.approx(0.24)
    assert status["rest_shift"] is None
    assert status["rest_trusted"] is False
    agreeing = FlowOffset(FlowOffsetSettings(mode=MODE_MANUAL, manual=0.45))
    for hour, jump in enumerate(JUMPS):
        agreeing._add("stop", 6.96 + jump, 6.96, KIT_DAY - timedelta(hours=9 - hour))
    assert agreeing.status()["rest_trusted"] is True


def test_a_test_shortly_after_a_stop_uses_the_reading_the_run_ended_at() -> None:
    model = FlowOffset()
    now = _steady(model, KIT_DAY + timedelta(hours=12), 30, 7.31, True)
    stopped = now + STEP
    for step in range(29 * 6):
        model.observe(stopped + step * STEP, 6.5, False)
    assert model.add_kit(stopped + timedelta(minutes=29), "2026-12-27", 7.1) == (
        pytest.approx(0.21)
    )
    for step in range(29 * 6, 32 * 6):
        model.observe(stopped + step * STEP, 6.5, False)
    assert model.add_kit(stopped + timedelta(minutes=32), "2026-12-28", 7.1) is None


def test_a_test_takes_no_sample_when_it_should_not() -> None:
    # The reading with flow has not settled yet.
    model = FlowOffset()
    now = _steady(model, KIT_DAY + timedelta(hours=12), 5, 7.31, True)
    assert model.add_kit(now, "2026-12-27", 7.1) is None
    # Something was added to the water around it.
    now = _steady(model, now + STEP, 30, 7.31, True)
    model.dosed(now - timedelta(minutes=10))
    assert model.add_kit(now, "2026-12-27", 7.1) is None
    # The probe was calibrated after that reading.
    model = FlowOffset()
    now = _steady(model, KIT_DAY + timedelta(hours=12), 30, 7.31, True)
    model.water_since = now + timedelta(minutes=1)
    assert model.add_kit(now, "2026-12-27", 7.1) is None
    assert model.kit_samples == []


def test_the_tests_survive_a_restart_and_not_a_calibration() -> None:
    model = _learned()
    now = _two_kits(model)
    restored = FlowOffset()
    restored.load(model.as_dict())
    assert restored.kit_samples == model.kit_samples
    assert restored.status()["offset"] == pytest.approx(0.24)
    model.calibrated(now)
    assert model.kit_samples == []
    assert model.status()["source"] != SOURCE_KIT
