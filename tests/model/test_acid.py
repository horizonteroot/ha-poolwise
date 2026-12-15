"""Acid demand of the water and the dose that follows from it."""

from __future__ import annotations

import pytest

from custom_components.poolwise.model.acid import (
    ACID_BISULFATE,
    ACID_HYDROCHLORIC,
    ACID_SULFURIC,
    AcidProduct,
    acid_demand,
    dose_for,
    pk1,
    pk2,
    pkw,
    typical_density,
    volume_from_response,
)

HCL_33 = AcidProduct(ACID_HYDROCHLORIC, 33.0)


def test_constants_of_the_carbonate_system_at_25_degrees() -> None:
    assert pk1(25) == pytest.approx(6.35, abs=0.01)
    assert pk2(25) == pytest.approx(10.33, abs=0.01)
    assert pkw(25) == pytest.approx(14.0, abs=0.01)
    # Colder water: weaker acid, less dissociated water.
    assert pk1(13) > pk1(25)
    assert pkw(13) > pkw(25)


def test_strength_of_the_products() -> None:
    # Hydrochloric acid at 31.45 % is about 10 mol/L.
    muriatic = AcidProduct(ACID_HYDROCHLORIC, 31.45)
    assert muriatic.equivalents_per_unit * 1000 == pytest.approx(10.0, abs=0.1)
    assert typical_density(ACID_HYDROCHLORIC, 33.0) == pytest.approx(1.164, abs=0.002)
    # Sulfuric acid gives two equivalents per mole.
    sulfuric = AcidProduct(ACID_SULFURIC, 38.0)
    assert sulfuric.equivalents_per_unit * 1000 == pytest.approx(9.97, abs=0.15)
    # Dry acid: by weight, with no density.
    dry = AcidProduct(ACID_BISULFATE)
    assert dry.dry and dry.unit == "g"
    assert dry.equivalents_per_unit == pytest.approx(0.93 / 120.06)
    assert typical_density(ACID_BISULFATE, 93.0) is None
    # With nothing entered, what is usually sold.
    assert AcidProduct().strength == 33.0
    assert AcidProduct().unit == "mL"
    # A density by hand wins over the table.
    assert AcidProduct(ACID_HYDROCHLORIC, 33.0, 1.2).equivalents_per_unit > (
        HCL_33.equivalents_per_unit
    )


def test_known_reference_a_quart_of_muriatic_acid() -> None:
    """Widely published: 757 mL of 31.45 % acid in 37.85 m3 take 10 ppm of TA."""
    equivalents = 757.0 * AcidProduct(ACID_HYDROCHLORIC, 31.45).equivalents_per_unit
    ppm = equivalents / 37850.0 * 50043.0
    assert ppm == pytest.approx(10.0, abs=0.2)


def test_demand_between_usual_values() -> None:
    # From 7.8 to 7.2 at TA 100 and 25 °C about a tenth of the alkalinity goes.
    demand = acid_demand(7.8, 7.2, 100.0, 25.0)
    assert demand * 50043.0 == pytest.approx(9.5, abs=0.5)
    # Nothing to add when the pH is already at or below the target.
    assert acid_demand(7.2, 7.4) == 0.0
    assert acid_demand(7.4, 7.4) == 0.0
    # Two steps add up to the whole way.
    whole = acid_demand(8.2, 7.2, 100.0, 25.0)
    assert whole > demand


def test_example_pool_from_8_47_to_7_4() -> None:
    """43 m3 at 13 °C with TA 100: about 0.8 L of hydrochloric acid at 33 %."""
    dose = dose_for(HCL_33, 43.0, 8.47, 7.4, 100.0, 13.0)
    assert 700 <= dose <= 900
    assert dose == pytest.approx(804, abs=5)
    # Between TA 80 and 120 the dose goes from about 0.65 to 0.95 L.
    assert dose_for(HCL_33, 43.0, 8.47, 7.4, 80.0, 13.0) == pytest.approx(644, abs=5)
    assert dose_for(HCL_33, 43.0, 8.47, 7.4, 120.0, 13.0) == pytest.approx(964, abs=5)


def test_more_alkalinity_needs_more_acid() -> None:
    low = dose_for(HCL_33, 43.0, 8.0, 7.4, 60.0)
    high = dose_for(HCL_33, 43.0, 8.0, 7.4, 180.0)
    assert high == pytest.approx(3 * low, rel=0.02)


def test_cyanuric_acid_adds_buffer() -> None:
    plain = dose_for(HCL_33, 43.0, 8.0, 7.2, 100.0, 25.0, 0.0)
    stabilised = dose_for(HCL_33, 43.0, 8.0, 7.2, 100.0, 25.0, 50.0)
    assert stabilised != plain
    assert stabilised == pytest.approx(plain, rel=0.35)


def test_dry_and_liquid_products() -> None:
    liquid = dose_for(HCL_33, 43.0, 8.47, 7.4, 100.0, 13.0)
    dry = dose_for(AcidProduct(ACID_BISULFATE), 43.0, 8.47, 7.4, 100.0, 13.0)
    # The same equivalents of acid, in grams of a weaker product.
    assert dry == pytest.approx(1094, abs=10)
    assert dry * AcidProduct(ACID_BISULFATE).equivalents_per_unit == pytest.approx(
        liquid * HCL_33.equivalents_per_unit
    )
    # A weaker liquid needs more volume.
    assert dose_for(AcidProduct(ACID_HYDROCHLORIC, 15.0), 43.0, 8.0, 7.4) > (
        2 * dose_for(HCL_33, 43.0, 8.0, 7.4)
    )


def test_the_dose_is_proportional_to_the_volume() -> None:
    assert dose_for(HCL_33, 86.0, 8.0, 7.4) == pytest.approx(
        2 * dose_for(HCL_33, 43.0, 8.0, 7.4)
    )
    assert dose_for(HCL_33, 43.0, 7.2, 7.4) == 0.0


def test_volume_from_the_response_is_the_inverse_of_the_dose() -> None:
    dose = dose_for(HCL_33, 43.0, 7.9, 7.6, 110.0, 22.0)
    volume = volume_from_response(HCL_33, dose, 7.9, 7.6, 110.0, 22.0)
    assert volume == pytest.approx(43.0)
    # Less response than expected: more water than thought.
    assert volume_from_response(HCL_33, dose, 7.9, 7.7, 110.0, 22.0) > 43.0
    # No response, or the wrong way: nothing can be said.
    assert volume_from_response(HCL_33, dose, 7.9, 7.9) is None
    assert volume_from_response(HCL_33, dose, 7.9, 8.0) is None
    assert volume_from_response(HCL_33, 0.0, 7.9, 7.6) is None
