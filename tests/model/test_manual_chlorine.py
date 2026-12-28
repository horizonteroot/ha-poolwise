"""Chlorine by hand: the free chlorine behind an ORP and the amount to add."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
import math

import pytest

from custom_components.poolwise.model.manual_chlorine import (
    CURVE_MIN_SAMPLES,
    DEFAULT_ORP_ZERO,
    ESTIMATE_MAX,
    MIN_RISE,
    SOURCE_KIT,
    SOURCE_ORP_ANCHORED,
    SOURCE_ORP_DEFAULT,
    SOURCE_ORP_LEARNED,
    SOURCE_ORP_VERY_LOW,
    VERDICT_ENOUGH,
    VERDICT_MEASURE,
    VERDICT_SHORT,
    OrpCurve,
    chlorine_need,
    estimate_free_chlorine,
    hocl_fraction,
    measure,
)
from custom_components.poolwise.model.products import ChlorineProduct


def test_hypochlorous_acid_falls_with_the_ph() -> None:
    assert hocl_fraction(7.54) == pytest.approx(0.5)
    assert hocl_fraction(7.0) > 0.75
    assert hocl_fraction(8.3) < 0.16


def test_default_curve_reads_one_ppm_at_the_edge_of_the_usual_range() -> None:
    assert estimate_free_chlorine(650, 7.5) == pytest.approx(1.0, abs=0.05)
    # Cautious below it: a low ORP stands for little chlorine.
    assert estimate_free_chlorine(600, 7.5) < 0.5
    assert estimate_free_chlorine(450, 7.5) < 0.05
    # The same ORP hides more chlorine with a high pH.
    assert estimate_free_chlorine(600, 8.3) > 2 * estimate_free_chlorine(600, 7.5)
    # And an ORP tells nothing above a few ppm.
    assert estimate_free_chlorine(900, 7.5) == ESTIMATE_MAX
    # Without a pH, a usual one is assumed.
    assert estimate_free_chlorine(650, None) == estimate_free_chlorine(650, 7.5)


def test_curve_is_learned_from_the_tests_of_this_pool() -> None:
    curve = OrpCurve()
    assert curve.estimate(620, 7.4).source == SOURCE_ORP_DEFAULT
    # A pool with stabiliser: 2 ppm read as only 620 mV.
    for _ in range(CURVE_MIN_SAMPLES):
        assert curve.add(620, 7.4, 2.0)
    assert curve.learned
    assert curve.zero < DEFAULT_ORP_ZERO
    found = curve.estimate(620, 7.4)
    assert found.source == SOURCE_ORP_LEARNED
    assert found.value == pytest.approx(2.0, abs=0.5)
    # A test with no chlorine at all does not place a logarithmic curve.
    assert not curve.add(300, 7.4, 0.0)

    restored = OrpCurve()
    restored.load(curve.as_dict())
    assert restored.samples == curve.samples
    assert restored.zero == pytest.approx(curve.zero, abs=0.1)
    restored.reset()
    assert not restored.learned
    assert restored.zero == DEFAULT_ORP_ZERO


def test_need_is_the_rise_times_the_volume() -> None:
    need = chlorine_need(43.7, 2.0, 0.0, SOURCE_ORP_VERY_LOW, orp_low=True)
    assert need.rise == 2.0
    assert need.grams == pytest.approx(87.4)
    assert need.estimated
    # Liquid chlorine at 13 % and 1.20 g/mL: 0.156 g of chlorine per mL.
    product = ChlorineProduct(concentration=13.0, density=1.20)
    assert need.grams / product.grams_per_unit() == pytest.approx(560.3, abs=0.1)
    assert measure(need.grams / product.grams_per_unit()) == 560
    # Another strength and density, as configured.
    weaker = ChlorineProduct(concentration=10.0, density=1.16)
    assert measure(need.grams / weaker.grams_per_unit()) == 750


def test_need_from_a_kit_is_exact_and_an_estimate_asks_for_a_little() -> None:
    kit = chlorine_need(40.0, 2.0, 1.2, SOURCE_KIT, orp_low=True)
    assert kit.rise == pytest.approx(0.8)
    assert kit.grams == pytest.approx(32.0)
    assert not kit.estimated
    assert chlorine_need(40.0, 2.0, 2.5, SOURCE_KIT, orp_low=True).rise == 0
    # A guess that says "enough" while the ORP is low is not believed whole.
    guess = chlorine_need(40.0, 2.0, 2.4, SOURCE_ORP_DEFAULT, orp_low=True)
    assert guess.rise == MIN_RISE
    assert chlorine_need(40.0, 2.0, 2.4, SOURCE_ORP_DEFAULT).rise == 0


def test_amounts_are_rounded_to_what_can_be_measured() -> None:
    assert measure(0) == 0
    assert measure(3) == 10
    assert measure(564) == 560
    assert measure(566) == 570


# --- the last test places the curve ------------------------------------------

# The real case: 2.5 ppm by the kit with the probe at 607 mV and a pH of 7.01.
KIT_AT = datetime(2026, 12, 28, 13, 39, tzinfo=UTC)
DOUBT = 0.5  # ppm the kit may be off by
MINIMUM = 1.0  # ppm wanted at least


def _real_curve() -> OrpCurve:
    curve = OrpCurve()
    assert curve.add(607, 7.01, 2.5, KIT_AT, "2026-12-28")
    return curve


def test_one_test_places_the_curve_at_once() -> None:
    """With the table, 607 mV read as 0.3 ppm three hours after a test of
    2.5: 480 mL were asked for again. The test is the curve now."""
    curve = _real_curve()
    assert curve.anchored
    assert estimate_free_chlorine(607, 7.01) == pytest.approx(0.3, abs=0.05)
    found = curve.estimate(607, 7.01, KIT_AT + timedelta(hours=3), DOUBT)
    assert found.source == SOURCE_ORP_ANCHORED
    assert found.value == pytest.approx(2.5, abs=0.05)
    assert (found.low, found.high) == pytest.approx((2.0, 3.0), abs=0.05)
    assert found.anchored_at == KIT_AT
    assert found.verdict(MINIMUM) == VERDICT_ENOUGH


def test_a_lower_orp_reads_less_with_its_range() -> None:
    """Down to 540 mV: about 0.7 ppm, between 0.55 and 0.85: short."""
    found = _real_curve().estimate(540, 7.01, KIT_AT + timedelta(hours=20), DOUBT)
    assert found.value == pytest.approx(0.69, abs=0.03)
    assert found.low == pytest.approx(0.55, abs=0.03)
    assert found.high == pytest.approx(0.83, abs=0.03)
    assert found.verdict(MINIMUM) == VERDICT_SHORT


def test_older_tests_widen_the_range_until_it_says_measure() -> None:
    """Four days after the last test the curve is the median of the tests of
    this pool (zeros 617, 627 and 576 mV), as far apart as they are."""
    curve = OrpCurve()
    for day, zero in ((24, 617.0), (26, 627.0), (28, 576.0)):
        at = datetime(2026, 12, day, 13, 39, tzinfo=UTC)
        orp = zero + 120.0 * math.log10(2.0 * hocl_fraction(7.01))
        assert curve.add(orp, 7.01, 2.0, at, f"2026-12-{day}")
    assert [item["zero"] for item in curve.zeros] == [617.0, 627.0, 576.0]
    # While it is recent the last test alone rules.
    assert curve.zero_now(KIT_AT + timedelta(hours=71)) == 576.0
    later = KIT_AT + timedelta(days=4)
    assert curve.zero_now(later) == 617.0
    found = curve.estimate(607, 7.01, later, DOUBT)
    assert found.low < MINIMUM < found.high
    assert found.verdict(MINIMUM) == VERDICT_MEASURE
    # The same pool with no doubt in its kit: still what the tests differ by.
    plain = curve.estimate(607, 7.01, later)
    assert plain.low < plain.value < plain.high


def test_no_test_leaves_the_table() -> None:
    found = OrpCurve().estimate(607, 7.01, KIT_AT, DOUBT)
    assert found.source == SOURCE_ORP_DEFAULT
    assert found.value == found.low == found.high
    assert found.value == estimate_free_chlorine(607, 7.01)
    assert found.anchored_at is None


def test_two_tests_of_a_day_are_one() -> None:
    curve = _real_curve()
    assert curve.add(612, 7.01, 2.5, KIT_AT + timedelta(seconds=7), "2026-12-28")
    assert curve.days() == 1
    assert curve.zeros[0]["at"] == (KIT_AT + timedelta(seconds=7)).isoformat()
    assert curve.add(612, 7.01, 2.5, KIT_AT + timedelta(days=1), "2026-12-29")
    assert curve.days() == 2


def test_the_anchor_survives_a_restart() -> None:
    curve = _real_curve()
    restored = OrpCurve()
    restored.load(curve.as_dict())
    assert restored.zeros == curve.zeros
    assert restored.reference == curve.reference
    now = KIT_AT + timedelta(hours=3)
    assert restored.estimate(607, 7.01, now, DOUBT) == curve.estimate(
        607, 7.01, now, DOUBT
    )


def test_small_steps_add_up_against_the_first_test() -> None:
    """Each test 40 mV from the one before: all of them agree with the curve
    of the day, and the curve ends up far from where it started."""
    curve = OrpCurve()
    tolerance = 150.0
    for day in range(5):
        at = KIT_AT + timedelta(days=day)
        orp = 600.0 + 40.0 * day
        error = curve.error(orp, 7.3, 2.0, at) if curve.anchored else 0.0
        assert abs(error) < tolerance
        assert curve.add(orp, 7.3, 2.0, at, at.date().isoformat())
        drift = curve.drift(at)
        assert drift == pytest.approx(40.0 * day, abs=0.2)
    assert drift > tolerance
    # A calibration starts again: the next test is the reference.
    curve.recalibrated()
    assert curve.reference is None
    assert not curve.anchored
