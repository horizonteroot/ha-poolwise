"""Volume of the pool learned from the response to the acid."""

from __future__ import annotations

import random

import pytest

from custom_components.poolwise.model.acid import (
    AcidProduct,
    dose_for,
    volume_from_response,
)
from custom_components.poolwise.model.volume import (
    CONFIDENCE_HIGH,
    CONFIDENCE_LOW,
    CONFIDENCE_MEDIUM,
    SAMPLES_KEPT,
    LearnedVolume,
)

ACID = AcidProduct()


def _simulated_dose(real: float, noise: float, rng: random.Random) -> float | None:
    """A 150 mL dose in a pool of ``real`` m3, read by a noisy probe."""
    before = 7.7
    after = before
    # The pH the dose really leaves, found by bisection on the model.
    low, high = 6.5, before
    for _ in range(40):
        after = (low + high) / 2
        if dose_for(ACID, real, before, after, 100.0, 24.0) > 150.0:
            low = after
        else:
            high = after
    return volume_from_response(
        ACID, 150.0, before, after + rng.gauss(0.0, noise), 100.0, 24.0
    )


def test_converges_on_the_real_volume_with_simulated_doses() -> None:
    rng = random.Random(7)
    learned = LearnedVolume()
    assert learned.value is None
    assert learned.confidence is None
    for count in range(1, 21):
        learned.add(_simulated_dose(43.0, 0.004, rng))
        if count == 1:
            assert learned.confidence == CONFIDENCE_LOW
    assert learned.value == pytest.approx(43.0, rel=0.10)
    assert learned.confidence == CONFIDENCE_HIGH
    assert len(learned.samples) == 20


def test_confidence_from_the_count_and_the_scatter() -> None:
    few = LearnedVolume(samples=[42.0, 43.0, 44.0])
    assert few.confidence == CONFIDENCE_LOW
    some = LearnedVolume(samples=[41.0, 42.0, 43.0, 44.0, 45.0])
    assert some.confidence == CONFIDENCE_MEDIUM
    many = LearnedVolume(samples=[41.0, 42.0, 43.0, 44.0, 45.0, 42.5, 43.5, 43.0])
    assert many.confidence == CONFIDENCE_HIGH
    # Many samples that do not agree stay low.
    scattered = LearnedVolume(samples=[10.0, 25.0, 43.0, 70.0, 95.0, 15.0, 120.0, 60.0])
    assert scattered.confidence == CONFIDENCE_LOW
    # One wild estimate does not move the median.
    many.add(400.0)
    assert many.value == pytest.approx(43.0, abs=0.5)


def test_no_response_and_inverse_response_are_discarded() -> None:
    learned = LearnedVolume()
    assert not learned.add(volume_from_response(ACID, 150.0, 7.7, 7.7))
    assert not learned.add(volume_from_response(ACID, 150.0, 7.7, 7.8))
    assert not learned.add(None)
    # Estimates no pool can have are dropped as well.
    assert not learned.add(0.2)
    assert not learned.add(90000.0)
    assert learned.samples == []
    assert learned.value is None


def test_only_the_last_samples_are_kept() -> None:
    learned = LearnedVolume()
    for index in range(SAMPLES_KEPT + 10):
        learned.add(40.0 + index * 0.01)
    assert len(learned.samples) == SAMPLES_KEPT


def test_disagreement_needs_high_confidence_and_a_quarter_of_difference() -> None:
    learned = LearnedVolume(samples=[58.0, 60.0, 61.0, 59.0, 60.0, 62.0, 60.5, 59.5])
    assert learned.confidence == CONFIDENCE_HIGH
    assert learned.deviation(43.0) == pytest.approx(0.39, abs=0.01)
    assert learned.disagrees(43.0)
    assert not learned.disagrees(55.0)  # within 25 %
    assert not learned.disagrees(None)
    assert not LearnedVolume(samples=[60.0, 61.0]).disagrees(43.0)  # low confidence
    # Once ignored it is not asked again while it stays where it was.
    learned.ignored = 60.0
    assert not learned.disagrees(43.0)
    learned.samples = [value * 1.3 for value in learned.samples]
    assert learned.disagrees(43.0)


def test_reset_and_persistence() -> None:
    learned = LearnedVolume(samples=[42.0, 44.0], accepted=43.0, ignored=50.0)
    restored = LearnedVolume.from_dict(learned.as_dict())
    assert restored == learned
    assert LearnedVolume.from_dict(None) == LearnedVolume()
    learned.reset()
    assert learned == LearnedVolume()
