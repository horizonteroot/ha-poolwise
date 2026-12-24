"""The closed loop of acid and chlorine."""

from __future__ import annotations

from dataclasses import replace
from datetime import UTC, date, datetime, timedelta

import pytest

from custom_components.poolwise.model.chemistry import (
    ACID_DEFAULTS,
    BLOCK_NO_EFFECT,
    BLOCK_NOT_STARTED,
    BLOCK_REVERSED,
    CHLORINE_DEFAULTS,
    CONFIDENCE_LOW,
    LOW_CONFIDENCE_MINIMUM,
    MODE_AUTO,
    MODE_OFF,
    MODE_SHADOW,
    PRODUCT_ACID,
    PRODUCT_CHLORINE,
    ChemistryController,
    Context,
    DoseCommand,
    Evaluation,
    LoopSettings,
    Reading,
    Sizing,
    chlorine_factor,
    hocl_fraction,
)

T0 = datetime(2026, 7, 1, 10, 0, tzinfo=UTC)
DAY = date(2026, 7, 1)
ACID, CHLORINE = PRODUCT_ACID, PRODUCT_CHLORINE


class Pool:
    """A controller with a clock and the readings of a pool."""

    def __init__(self, mode: str = MODE_AUTO, **loop: float | str) -> None:
        self.controller = ChemistryController(loop=LoopSettings(**loop))
        self.now = T0
        self.flow_since: datetime | None = T0 - timedelta(hours=1)
        self.ph = 7.4
        self.orp = 700.0
        self.modes = {ACID: mode, CHLORINE: mode}
        self.extra: dict = {}

    def step(self, minutes: float = 0) -> Evaluation:
        """Let time pass, evaluating every minute as Home Assistant does."""
        events: list[dict] = []
        remaining = float(minutes)
        while True:
            tick = min(remaining, 1.0)
            remaining -= tick
            self.now += timedelta(minutes=tick)
            result = self._evaluate()
            events.extend(result.events)
            if remaining <= 0:
                break
        # Assessments are reported for whoever wants them; the tests of the
        # loop look at the warnings only.
        result.events = [e for e in events if e["kind"] != "assessment"]
        return result

    def _evaluate(self) -> Evaluation:
        ctx = Context(
            pump_running=self.flow_since is not None,
            flow_since=self.flow_since,
            readings={
                ACID: Reading(self.ph, self.now),
                CHLORINE: Reading(self.orp, self.now),
            },
            modes=self.modes,
            day=DAY,
            **self.extra,
        )
        return self.controller.evaluate(self.now, ctx)

    def give(self, command: DoseCommand, minutes: float = 3) -> None:
        """Carry out a dose the way the peristaltic pump would."""
        product = command.product
        before = self.ph if product == ACID else self.orp
        self.controller.start_dose(
            product, self.now, before, own=True, commanded_ml=command.volume_ml
        )
        self.now += timedelta(minutes=minutes)
        self.controller.add_volume(product, self.now, DAY, command.volume_ml)
        self.controller.end_dose(product, self.now)


def test_nothing_to_do_in_range() -> None:
    pool = Pool()
    result = pool.step()
    assert result.statuses == {ACID: "in_range", CHLORINE: "in_range"}
    assert not result.commands


def test_hysteresis() -> None:
    pool = Pool()
    pool.ph = 7.5
    assert pool.step().statuses[ACID] == "in_range"
    pool.ph = 7.51
    result = pool.step()
    assert result.statuses[ACID] == "dose_requested"
    assert result.commands == [DoseCommand(ACID, 150)]


def test_ph_goes_first_then_chlorine_after_the_gap() -> None:
    pool = Pool()
    pool.ph, pool.orp = 7.7, 640.0
    result = pool.step()
    assert result.commands == [DoseCommand(ACID, 150)]
    assert result.statuses[CHLORINE] == "ph_first"
    pool.give(result.commands[0])

    # Never both at once, and 15 minutes between products.
    result = pool.step()
    assert result.statuses == {ACID: "mixing", CHLORINE: "waiting_other"}
    assert not result.commands
    result = pool.step(14)
    assert not result.commands
    result = pool.step(1)
    assert result.commands == [DoseCommand(CHLORINE, 150)]


def test_chlorine_needs_the_ph_below_its_limit() -> None:
    pool = Pool()
    pool.modes[ACID] = MODE_OFF
    pool.ph, pool.orp = 7.8, 600.0
    result = pool.step()
    assert result.statuses[CHLORINE] == "ph_too_high"
    assert not result.commands
    pool.ph = 7.79
    assert pool.step().commands == [DoseCommand(CHLORINE, 150)]


def test_mixing_wait_before_the_next_dose() -> None:
    pool = Pool()
    pool.ph = 7.8
    pool.give(pool.step().commands[0])
    pool.ph = 7.7
    for _ in range(44):
        result = pool.step(1)
        assert result.statuses[ACID] == "mixing"
        assert not result.commands
    result = pool.step(1)
    assert result.commands == [DoseCommand(ACID, 150)]
    assert pool.controller.states[ACID].last_assessment["result"] == "effective"


def test_response_is_learned_and_sizes_the_dose() -> None:
    pool = Pool()
    # The pool answers 0.1 pH per 100 mL.
    pool.ph = 7.9
    result = pool.step()
    for _ in range(2):
        command = result.commands[0]
        assert command.volume_ml == 150  # not learned yet: the fixed dose
        pool.give(command)
        pool.ph -= command.volume_ml * 0.001
        result = pool.step(61)
    assert pool.controller.states[ACID].response == pytest.approx(0.001)
    # 0.25 pH above the setpoint: 250 mL.
    pool.ph = 7.65
    assert pool.controller.dose_for(ACID, 7.65) == 250
    # The limits per dose hold whatever was learned.
    assert pool.controller.dose_for(ACID, 8.9) == 300
    assert pool.controller.dose_for(ACID, 7.41) == 50


def test_hard_limits_hold_with_an_absurd_learned_response() -> None:
    pool = Pool()
    pool.controller.states[ACID].responses = [1e-9, 1e-9, 1e-9]
    pool.controller.states[CHLORINE].responses = [1e-9, 1e-9]
    assert pool.controller.dose_for(ACID, 8.5) == ACID_DEFAULTS.max_dose
    assert pool.controller.dose_for(CHLORINE, 300.0, 7.4) == CHLORINE_DEFAULTS.max_dose
    pool.controller.states[ACID].responses = [50.0, 50.0]
    assert pool.controller.dose_for(ACID, 8.5) == ACID_DEFAULTS.min_dose


def test_daily_limit() -> None:
    pool = Pool()
    pool.controller.settings[ACID] = replace(
        ACID_DEFAULTS, max_dose=300, fixed_dose=300
    )
    pool.ph = 8.4
    total = 0.0
    events = []
    for _ in range(12):
        result = pool.step(61)
        events += result.events
        if not result.commands:
            break
        command = result.commands[0]
        total += command.volume_ml
        pool.give(command)
        pool.ph -= 0.05
    assert total == 1000  # 300 + 300 + 300 + 100
    assert result.statuses[ACID] == "daily_limit"
    assert [event["kind"] for event in events] == ["daily_limit"]
    # Reported once a day; the next day starts from zero.
    assert not pool.step(61).events
    pool.controller.evaluate(
        pool.now,
        Context(
            True,
            pool.flow_since,
            {ACID: Reading(8.0, pool.now)},
            pool.modes,
            day=DAY + timedelta(days=1),
        ),
    )
    assert pool.controller.states[ACID].dosed_today == 0


def test_volume_dosed_by_others_counts_towards_the_limit() -> None:
    pool = Pool()
    pool.ph = 8.0
    pool.controller.add_volume(ACID, pool.now, DAY, 980, before=8.0)
    result = pool.step(61)
    assert result.statuses[ACID] == "daily_limit"
    assert not result.commands


def test_two_doses_without_effect_block_the_product() -> None:
    pool = Pool()
    pool.ph = 7.9
    pool.give(pool.step().commands[0])
    result = pool.step(61)  # pH has not moved
    assert pool.controller.states[ACID].last_assessment["result"] == "no_effect"
    assert pool.controller.states[ACID].blocked is None
    pool.give(result.commands[0])
    result = pool.step(61)
    assert result.statuses[ACID] == "blocked"
    assert not result.commands
    assert pool.controller.states[ACID].blocked == BLOCK_NO_EFFECT
    assert [(e["kind"], e["reason"]) for e in result.events] == [
        ("blocked", "no_effect")
    ]
    # It stays blocked until someone resumes it.
    assert not pool.step(600).commands
    pool.controller.resume(ACID, pool.now)
    assert pool.step().commands


def test_opposite_effect_blocks_too() -> None:
    pool = Pool()
    pool.modes[ACID] = MODE_OFF
    pool.orp = 600.0
    pool.give(pool.step().commands[0])
    pool.orp = 590.0
    pool.give(pool.step(61).commands[0])
    pool.orp = 580.0
    result = pool.step(61)
    assert pool.controller.states[CHLORINE].blocked == BLOCK_REVERSED
    assert result.statuses[CHLORINE] == "blocked"


def test_an_effective_dose_resets_the_count() -> None:
    pool = Pool()
    pool.ph = 7.9
    pool.give(pool.step().commands[0])
    pool.give(pool.step(61).commands[0])  # first one: no effect
    pool.ph = 7.7
    pool.give(pool.step(61).commands[0])  # second one: effective
    assert pool.controller.states[ACID].no_effect_count == 0
    pool.step(61)  # third one: no effect, count 1 only
    assert pool.controller.states[ACID].blocked is None


def _external_dose(pool: Pool, volume: float = 100.0) -> list[dict]:
    """A dose started outside PoolWise, and the events of its check."""
    pool.controller.start_dose(ACID, pool.now, pool.ph, own=False, seen_running=True)
    pool.controller.add_volume(ACID, pool.now, DAY, volume)
    pool.controller.end_dose(ACID, pool.now)
    return pool.step(61).events


def test_doses_by_others_without_effect_block_too() -> None:
    # Whoever gives the dose, what fails is the same: the pump turns and
    # the counter counts, but nothing reaches the water.
    pool = Pool(MODE_SHADOW)
    pool.ph = 7.9
    assert not [e for e in _external_dose(pool) if e["kind"] == "blocked"]
    assert pool.controller.states[ACID].blocked is None
    events = _external_dose(pool, 150.0)
    assert pool.controller.states[ACID].blocked == "no_effect"
    assert pool.controller.states[ACID].last_assessment["result"] == "no_effect"
    blocked = next(e for e in events if e["kind"] == "blocked")
    # The warning tells how much was counted for nothing.
    assert blocked["doses"] == 2
    assert blocked["volume_ml"] == 250.0
    assert blocked["left_bottle"] is None


def test_an_effective_dose_in_between_clears_the_count() -> None:
    pool = Pool(MODE_SHADOW)
    pool.ph = 7.9
    _external_dose(pool)
    assert pool.controller.states[ACID].no_effect_count == 1
    # This one works.
    pool.controller.start_dose(ACID, pool.now, pool.ph, own=False, seen_running=True)
    pool.controller.add_volume(ACID, pool.now, DAY, 100)
    pool.controller.end_dose(ACID, pool.now)
    pool.ph = 7.8
    pool.step(61)
    assert pool.controller.states[ACID].last_assessment["result"] == "effective"
    assert pool.controller.states[ACID].no_effect_count == 0
    assert pool.controller.states[ACID].no_effect_ml == 0.0
    _external_dose(pool)
    assert pool.controller.states[ACID].blocked is None


def test_resume_clears_the_block_and_the_count() -> None:
    pool = Pool(MODE_SHADOW)
    pool.ph = 7.9
    _external_dose(pool)
    _external_dose(pool)
    assert pool.controller.states[ACID].blocked == "no_effect"
    pool.controller.resume(ACID, pool.now)
    state = pool.controller.states[ACID]
    assert (state.blocked, state.no_effect_count, state.no_effect_ml) == (None, 0, 0.0)


def _weighed_dose(pool: Pool, left: bool) -> list[dict]:
    """An external dose whose bottle sits on a scale."""
    pool.controller.start_dose(ACID, pool.now, pool.ph, own=False, seen_running=True)
    pool.controller.add_volume(ACID, pool.now, DAY, 100)
    pool.controller.end_dose(ACID, pool.now)
    pool.controller.states[ACID].pending.left_bottle = left
    return pool.step(61).events


def test_a_scale_that_saw_nothing_leave_blocks_at_the_first_dose() -> None:
    pool = Pool(MODE_SHADOW)
    pool.ph = 7.9
    events = _weighed_dose(pool, left=False)
    assert pool.controller.states[ACID].blocked == "no_effect"
    blocked = next(e for e in events if e["kind"] == "blocked")
    assert blocked["left_bottle"] is False and blocked["doses"] == 1


def test_a_scale_that_saw_the_liquid_leave_does_not_blame_the_suction() -> None:
    pool = Pool(MODE_SHADOW)
    pool.ph = 7.9
    assert not [e for e in _weighed_dose(pool, left=True) if e["kind"] == "blocked"]
    assert pool.controller.states[ACID].blocked is None
    events = _weighed_dose(pool, left=True)
    blocked = next(e for e in events if e["kind"] == "blocked")
    # Still two doses without effect, but the liquid did leave the bottle.
    assert blocked["left_bottle"] is True


def test_shadow_mode_proposes_without_commands() -> None:
    pool = Pool(MODE_SHADOW)
    pool.ph, pool.orp = 7.7, 640.0
    for _ in range(10):
        result = pool.step(30)
        assert not result.commands
        assert result.statuses == {ACID: "would_dose", CHLORINE: "would_dose"}
        assert result.proposals == {ACID: 150, CHLORINE: 150}
    kinds = [d["kind"] for d in pool.controller.decisions]
    assert set(kinds) == {"shadow"}
    # One per product and per mixing time (45 min), not per step: 300 min.
    assert len(kinds) == 14


def test_shadow_mode_learns_from_the_doses_of_others() -> None:
    pool = Pool(MODE_SHADOW)
    for _ in range(2):
        pool.ph = 7.8
        pool.controller.start_dose(
            ACID, pool.now, pool.ph, own=False, seen_running=True
        )
        pool.controller.add_volume(ACID, pool.now, DAY, 200)
        pool.controller.end_dose(ACID, pool.now)
        pool.ph = 7.6
        pool.step(61)
    assert pool.controller.states[ACID].response == pytest.approx(0.001)


def test_off_and_master_switch() -> None:
    pool = Pool(MODE_OFF)
    pool.ph = 8.0
    assert pool.step().statuses[ACID] == "off"
    pool.modes = {ACID: MODE_AUTO, CHLORINE: MODE_AUTO}
    pool.extra = {"master": False}
    result = pool.step()
    assert result.statuses[ACID] == "management_off"
    assert not result.commands


@pytest.mark.parametrize(
    ("change", "status"),
    [
        ({"flow_since": None}, "pump_off"),
        ({"flow_since": T0 - timedelta(minutes=14)}, "waiting_flow"),
        ({"ph": 5.9}, "out_of_range"),
        ({"ph": 9.1}, "out_of_range"),
    ],
)
def test_readings_are_only_valid_with_flow_and_in_range(
    change: dict, status: str
) -> None:
    pool = Pool()
    pool.ph = 8.0
    for key, value in change.items():
        setattr(pool, key, value)
    result = pool.step()
    assert result.statuses[ACID] == status
    assert result.values[ACID] is None
    assert not [c for c in result.commands if c.product == ACID]


def test_stale_and_missing_readings() -> None:
    controller = ChemistryController()
    modes = {ACID: MODE_AUTO, CHLORINE: MODE_AUTO}
    flow = T0 - timedelta(hours=1)
    readings = {ACID: Reading(8.0, T0 - timedelta(minutes=11)), CHLORINE: Reading()}
    result = controller.evaluate(T0, Context(True, flow, readings, modes, day=DAY))
    assert result.statuses == {ACID: "stale_reading", CHLORINE: "no_reading"}
    assert not result.commands


def test_low_confidence_stops_or_doses_the_minimum() -> None:
    pool = Pool()
    pool.ph = 8.0
    pool.extra = {"confidence": {ACID: CONFIDENCE_LOW}}
    result = pool.step()
    assert result.statuses[ACID] == "low_confidence"
    assert not result.commands
    pool = Pool(low_confidence_policy=LOW_CONFIDENCE_MINIMUM)
    pool.ph = 8.0
    pool.extra = {"confidence": {ACID: CONFIDENCE_LOW}}
    assert pool.step().commands == [DoseCommand(ACID, 50)]


def test_empty_bottle_and_probe_check() -> None:
    pool = Pool()
    pool.ph = 8.0
    pool.extra = {"bottle_empty": {ACID: True}}
    assert pool.step().statuses[ACID] == "bottle_empty"
    pool.extra = {"verifying": {ACID: True}}
    result = pool.step()
    assert result.statuses[ACID] == "verifying"
    assert not result.commands


def test_low_ph_cannot_be_corrected_with_acid() -> None:
    pool = Pool()
    pool.ph, pool.orp = 7.0, 780.0
    result = pool.step()
    assert result.statuses == {ACID: "cannot_correct", CHLORINE: "cannot_correct"}
    assert not result.commands


def test_acid_dose_spoils_the_check_of_a_chlorine_dose() -> None:
    pool = Pool()
    pool.orp = 600.0
    pool.give(pool.step().commands[0])
    pool.now += timedelta(minutes=20)
    pool.ph = 7.7
    pool.give(pool.step().commands[0])  # acid, during the chlorine mixing
    pool.orp, pool.ph = 680.0, 7.4
    pool.step(61)
    chlorine = pool.controller.states[CHLORINE]
    assert chlorine.last_assessment["result"] == "inconclusive"
    assert not chlorine.responses


def test_dose_that_never_starts() -> None:
    pool = Pool()
    pool.ph = 8.0
    events = []
    for _ in range(3):
        command = pool.step(11).commands[0]
        pool.controller.start_dose(ACID, pool.now, 8.0, True, command.volume_ml)
        assert pool.step(1).statuses[ACID] == "dosing"
        events.append(pool.controller.dose_failed(ACID, pool.now))
        assert pool.step(1).statuses[ACID] in ("retry_wait", "blocked")
    assert events[:2] == [None, None]
    assert events[2]["reason"] == BLOCK_NOT_STARTED
    assert pool.controller.states[ACID].dosed_today == 0


def test_state_survives_a_restart() -> None:
    pool = Pool()
    pool.ph = 7.9
    pool.give(pool.step().commands[0])
    restored = ChemistryController()
    restored.load(pool.controller.as_dict())
    assert restored.states == pool.controller.states
    assert list(restored.decisions) == list(pool.controller.decisions)


def test_chlorine_acts_less_at_a_high_ph() -> None:
    assert hocl_fraction(7.5, 25) == pytest.approx(0.5, abs=0.03)
    assert chlorine_factor(7.4, 25) == pytest.approx(1.0)
    assert chlorine_factor(7.8, 25) < 0.7
    assert chlorine_factor(7.0, 25) > 1.3
    assert chlorine_factor(None, None) == 1.0
    # The same learned response asks for a larger dose at a higher pH.
    pool = Pool()
    pool.controller.states[CHLORINE].responses = [0.4, 0.4]
    assert pool.controller.dose_for(CHLORINE, 650, 7.4, 25) == 125
    assert pool.controller.dose_for(CHLORINE, 650, 7.7, 25) > 160


# --- the size of a correction from the dose ratio (0.7.1) -------------------
def _sized(pool: Pool, sizing: Sizing | None, **settings: float) -> float:
    """Dose the loop gives when something else sizes the corrections."""
    controller = pool.controller
    controller.settings[ACID] = replace(controller.settings[ACID], **settings)
    controller.sizer = lambda product, *_: sizing if product == ACID else None
    return controller.dose_for(ACID, 7.8)


def test_each_correction_gives_a_fraction_of_the_dose_worked_out() -> None:
    sizing = Sizing(to_setpoint=250.0, to_band=400.0)
    assert _sized(Pool(), sizing) == 250
    assert _sized(Pool(), sizing, dose_fraction=0.6) == 150


def test_the_fraction_respects_the_dose_limits() -> None:
    assert _sized(Pool(), Sizing(2000.0, 3000.0), dose_fraction=0.6) == 300
    assert _sized(Pool(), Sizing(40.0, 300.0), dose_fraction=0.6) == 50


def test_a_dose_never_reaches_the_far_edge_of_the_band() -> None:
    # 200 mL would reach the setpoint and 220 the low edge of the band, but
    # the ratio is only known within 50 %: the pool may answer half as much
    # again, so no more than 220 / 1.5 is given.
    unsure = Sizing(to_setpoint=200.0, to_band=220.0, uncertainty=0.5)
    assert _sized(Pool(), unsure) == 147
    # Sure of the ratio, the whole dose goes.
    assert _sized(Pool(), Sizing(200.0, 220.0, 0.05)) == 200
    # Even the minimum dose gives way to the band.
    assert _sized(Pool(), Sizing(30.0, 40.0, 1.0)) == 20


def test_without_a_sizing_the_loop_falls_back_on_its_own_response() -> None:
    pool = Pool()
    pool.controller.sizer = lambda *_: None
    assert pool.controller.dose_for(ACID, 7.8) == 150  # the fixed dose
    pool.controller.states[ACID].responses = [0.002, 0.002]
    assert pool.controller.dose_for(ACID, 7.8) == 200


# --- a reading that still drifts after a pump start ---------------------------
SETTLE = {"settle_tolerance": {ACID: 0.02, CHLORINE: 5.0}}


def _start(pool: Pool) -> None:
    """The pump starts now."""
    pool.flow_since = pool.now


def test_a_reading_that_drifts_after_the_start_is_not_valid_yet() -> None:
    pool = Pool(**SETTLE)
    _start(pool)
    status = ""
    # 8.0 at the start, coming down 0.01 a minute: not the pH of the water.
    for minute in range(1, 31):
        pool.ph = 8.0 - 0.01 * minute
        result = pool.step(1)
        status = result.statuses[ACID]
        assert result.values[ACID] is None
        assert not result.commands
        assert status == ("waiting_flow" if minute < 15 else "reading_settling")
    assert pool.controller.invalid[ACID] == "reading_settling"
    assert pool.controller.settling[ACID]["drift"] == pytest.approx(-0.05, abs=0.011)
    assert pool.controller.start_drift(ACID, pool.now) == pytest.approx(
        -0.05, abs=0.011
    )
    # The ORP did not move: valid as soon as the water had flowed enough.
    assert result.values[CHLORINE] == 700.0
    assert pool.controller.settling[CHLORINE] is None
    # It stops: valid once the window shows it.
    pool.ph = 7.7
    waited = 0
    while pool.step(1).values[ACID] is None:
        waited += 1
        assert waited < 15
    assert 4 <= waited <= 10
    assert pool.controller.settling[ACID] is None
    # Decided once for a run: what moves afterwards is the water.
    pool.ph = 7.9
    assert pool.step(1).values[ACID] == 7.9


def test_noise_is_not_drift() -> None:
    pool = Pool(**SETTLE)
    _start(pool)
    for minute in range(1, 17):
        pool.ph = 7.40 + (0.015 if minute % 2 else -0.015)
        result = pool.step(1)
    assert result.values[ACID] is not None


def test_the_drift_needs_most_of_the_window() -> None:
    pool = Pool(min_flow_minutes=2.0, **SETTLE)
    _start(pool)
    for _ in range(5):
        result = pool.step(1)
    # Flat for five minutes of a window of ten: too little to tell.
    assert result.statuses[ACID] == "reading_settling"
    assert pool.controller.start_drift(ACID, pool.now) is None
    assert pool.controller.settling[ACID]["drift"] is None
    for _ in range(4):
        result = pool.step(1)
    assert result.values[ACID] == 7.4


def test_a_stopped_pump_starts_the_wait_again() -> None:
    pool = Pool(**SETTLE)
    _start(pool)
    assert pool.step(16).values[ACID] == 7.4
    pool.flow_since = None
    assert pool.step(5).statuses[ACID] == "pump_off"
    _start(pool)
    for minute in range(1, 21):
        pool.ph = 8.0 - 0.01 * minute
        result = pool.step(1)
    assert result.statuses[ACID] == "reading_settling"


def test_the_longest_wait_and_no_wait_at_all() -> None:
    pool = Pool(settle_max_minutes=40.0, **SETTLE)
    _start(pool)
    for minute in range(1, 40):
        pool.ph = 7.0 + 0.01 * minute
        assert pool.step(1).values[ACID] is None
    pool.ph = 7.40
    assert pool.step(1).values[ACID] == 7.40

    pool = Pool(settle_minutes=0.0, **SETTLE)
    _start(pool)
    for minute in range(1, 16):
        pool.ph = 8.0 - 0.01 * minute
        result = pool.step(1)
    assert result.values[ACID] == 7.85
    # And a loop given no tolerances asks for nothing more than flow.
    pool = Pool()
    _start(pool)
    for minute in range(1, 16):
        pool.ph = 8.0 - 0.01 * minute
        result = pool.step(1)
    assert result.values[ACID] == 7.85
