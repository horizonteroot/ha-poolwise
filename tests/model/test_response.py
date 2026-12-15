"""The learned dose ratio: weighted samples around a prior."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
import random

import pytest

from custom_components.poolwise.model.response import (
    MODE_ACTIVE,
    MODE_OFF,
    MODE_SHADOW,
    REASON_LEARNED,
    REASON_LOW_CONFIDENCE,
    REASON_NO_SAMPLES,
    REASON_OFF,
    REASON_SHADOW,
    REASON_TOO_FAR,
    SOURCE_DAY,
    SOURCE_DOSE,
    Estimate,
    deviation,
    ratio_in_use,
    sample_weight,
)

START = datetime(2026, 7, 1, 8, 0, tzinfo=UTC)


def _estimate(prior: float | None = 1.0, memory: float = 14.0) -> Estimate:
    return Estimate(prior=prior, prior_sigma=0.3, noise=0.3, memory_days=memory)


def _feed(estimate: Estimate, values: list[float], start: datetime = START) -> datetime:
    """One sample a day; returns the time of the last one."""
    at = start
    for index, value in enumerate(values):
        at = start + timedelta(days=index)
        estimate.add(at, value)
    return at


def test_nothing_learned_is_the_prior() -> None:
    estimate = _estimate()
    assert estimate.posterior(START) == (1.0, 0.3)
    assert estimate.confidence(START) is None
    assert estimate.learned(START) is None
    assert deviation(estimate, START) is None


def test_noisy_samples_converge_on_the_real_ratio() -> None:
    rng = random.Random(7)
    estimate = _estimate()
    now = _feed(estimate, [0.7 * (1 + rng.gauss(0, 0.08)) for _ in range(20)])
    value, sigma = estimate.posterior(now)
    assert value == pytest.approx(0.7, rel=0.06)
    assert sigma < 0.15
    assert estimate.confidence(now) == "high"


def test_the_prior_holds_against_one_sample() -> None:
    estimate = _estimate()
    estimate.add(START, 0.5)
    value, _ = estimate.posterior(START)
    # Half way: one sample is worth as much as the prior, no more.
    assert value == pytest.approx(0.75)
    assert estimate.confidence(START) == "low"


def test_an_outlier_is_clipped() -> None:
    estimate = _estimate()
    now = _feed(estimate, [0.8, 0.82, 0.78, 0.8, 0.81, 0.79, 5.0, 0.8])
    assert estimate.learned(now) == pytest.approx(0.8, abs=0.03)


def test_recent_samples_weigh_more_so_a_slow_change_is_followed() -> None:
    # The alkalinity falls as acid is added: the same dose does more and
    # more. One sample a day, from 0.7 to 1.0 over 40 days.
    values = [0.7 + 0.3 * day / 39 for day in range(40)]
    short, long = _estimate(memory=14.0), _estimate(memory=1000.0)
    now = _feed(short, values)
    _feed(long, values)
    # A weighted mean always trails a ramp a little: by its slope times the
    # memory, here 0.1.
    assert short.learned(now) == pytest.approx(1.0, abs=0.1)
    # Without forgetting the estimate stays behind, near the average.
    assert long.learned(now) == pytest.approx(0.85, abs=0.02)


def test_old_samples_fade_and_so_does_the_confidence() -> None:
    estimate = _estimate()
    now = _feed(estimate, [0.7] * 10)
    assert estimate.confidence(now) == "high"
    later = now + timedelta(days=90)
    assert estimate.effective(later) < 0.1
    value, _ = estimate.posterior(later)
    assert value == pytest.approx(1.0, abs=0.02)  # back to the prior


def test_a_sudden_sustained_jump_is_noticed() -> None:
    estimate = _estimate()
    _feed(estimate, [1.0, 0.95, 1.05, 1.0, 0.98, 1.02])
    assert estimate.shift() is None
    # One odd dose is not a jump.
    estimate.add(START + timedelta(days=7), 0.5)
    assert estimate.shift() is None
    estimate.add(START + timedelta(days=8), 0.52)
    estimate.add(START + timedelta(days=9), 0.48)
    assert estimate.shift() == pytest.approx(-0.5, abs=0.03)


def test_a_new_bottle_lowers_the_confidence_without_forgetting() -> None:
    estimate = _estimate()
    now = _feed(estimate, [0.7] * 10)
    assert estimate.confidence(now) == "high"
    before = estimate.learned(now)
    estimate.soften()
    assert estimate.learned(now) == pytest.approx(before)
    assert len(estimate.samples) == 10
    assert estimate.confidence(now) != "high"


def test_weights_of_the_samples() -> None:
    assert sample_weight(SOURCE_DOSE) == 1.0
    # A daily balance is noisier than a dose; rain and bathers disturb both.
    assert sample_weight(SOURCE_DAY) < sample_weight(SOURCE_DOSE)
    assert sample_weight(SOURCE_DOSE, rain=True) < 0.5
    assert sample_weight(SOURCE_DOSE, rain=True, bathers=True) < sample_weight(
        SOURCE_DOSE, rain=True
    )


class TestRatioInUse:
    def _learned(self, value: float, samples: int = 10) -> tuple[Estimate, datetime]:
        estimate = _estimate()
        return estimate, _feed(estimate, [value] * samples)

    def test_off_and_shadow_keep_the_configured_ratio(self) -> None:
        estimate, now = self._learned(0.8)
        off = ratio_in_use(estimate, now, MODE_OFF, 0.5, True)
        shadow = ratio_in_use(estimate, now, MODE_SHADOW, 0.5, True)
        assert (off.value, off.learned, off.reason) == (1.0, False, REASON_OFF)
        assert (shadow.value, shadow.learned, shadow.reason) == (
            1.0,
            False,
            REASON_SHADOW,
        )

    def test_active_with_a_high_confidence_uses_the_learned_one(self) -> None:
        estimate, now = self._learned(0.8)
        ratio = ratio_in_use(estimate, now, MODE_ACTIVE, 0.5, True)
        assert ratio.learned and ratio.reason == REASON_LEARNED
        # The prior still counts as one sample among the ten.
        assert ratio.value == pytest.approx(0.8, abs=0.03)
        assert ratio.uncertainty < 0.2

    def test_a_low_confidence_does_not_replace_the_configured(self) -> None:
        estimate, now = self._learned(0.8, samples=2)
        ratio = ratio_in_use(estimate, now, MODE_ACTIVE, 0.5, True)
        assert not ratio.learned and ratio.reason == REASON_LOW_CONFIDENCE
        assert ratio.value == 1.0

    def test_nothing_learned(self) -> None:
        ratio = ratio_in_use(_estimate(), START, MODE_ACTIVE, 0.5, True)
        assert (ratio.value, ratio.reason) == (1.0, REASON_NO_SAMPLES)

    def test_too_far_from_the_configured_waits_for_the_user(self) -> None:
        # An effectiveness of 0.5 means twice the product: +100 %, beyond
        # the 50 % allowed.
        estimate, now = self._learned(0.5, samples=20)
        assert deviation(estimate, now, True) == pytest.approx(0.9, abs=0.1)
        ratio = ratio_in_use(estimate, now, MODE_ACTIVE, 0.5, True)
        assert not ratio.learned and ratio.reason == REASON_TOO_FAR
        assert ratio.value == 1.0
        # With a wider limit it is used.
        assert ratio_in_use(estimate, now, MODE_ACTIVE, 1.5, True).learned
