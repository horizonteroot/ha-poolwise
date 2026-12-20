"""Chlorine by hand: the free chlorine behind an ORP and the amount to add."""

from __future__ import annotations

import pytest

from custom_components.poolwise.model.manual_chlorine import (
    CURVE_MIN_SAMPLES,
    DEFAULT_ORP_ZERO,
    ESTIMATE_MAX,
    MIN_RISE,
    SOURCE_KIT,
    SOURCE_ORP_DEFAULT,
    SOURCE_ORP_LEARNED,
    SOURCE_ORP_VERY_LOW,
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
    assert curve.estimate(620, 7.4)[1] == SOURCE_ORP_DEFAULT
    # A pool with stabiliser: 2 ppm read as only 620 mV.
    for _ in range(CURVE_MIN_SAMPLES):
        assert curve.add(620, 7.4, 2.0)
    assert curve.learned
    assert curve.zero < DEFAULT_ORP_ZERO
    value, source = curve.estimate(620, 7.4)
    assert source == SOURCE_ORP_LEARNED
    assert value == pytest.approx(2.0, abs=0.5)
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
