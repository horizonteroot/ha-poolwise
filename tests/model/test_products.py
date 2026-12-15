"""Products by their data: bottle sizes, chlorine doses and ageing."""

from __future__ import annotations

from datetime import date, timedelta

import pytest

from custom_components.poolwise.model.acid import (
    ACID_COMMERCIAL,
    ACID_HYDROCHLORIC,
    AcidProduct,
    dose_for,
    rule_equivalents,
)
from custom_components.poolwise.model.products import (
    ACID_DEFAULTS,
    CHLORINE_CAL_HYPO,
    CHLORINE_DEFAULTS,
    CHLORINE_HYPOCHLORITE,
    ChlorineProduct,
    aged_concentration,
    ageing_factor,
    bottle_litres,
    chlorine_dose,
    to_kg,
    to_ml,
)


class TestBottleSizes:
    def test_kilograms_become_litres_with_the_density(self) -> None:
        # The three usual 23 kg carboys.
        assert bottle_litres(23, "kg", 1.20) == pytest.approx(19.17, abs=0.01)
        assert bottle_litres(23, "kg", 1.10) == pytest.approx(20.91, abs=0.01)
        assert bottle_litres(23, "kg", 1.16) == pytest.approx(19.83, abs=0.01)

    def test_litres_stay_as_they_are(self) -> None:
        assert bottle_litres(20, "l", 1.20) == 20

    def test_amounts_in_any_unit(self) -> None:
        assert to_ml(500, "ml", 1.2) == 500
        assert to_ml(2.5, "l", 1.2) == 2500
        assert to_ml(12, "kg", 1.2) == pytest.approx(10000)
        # And back.
        assert to_kg(10000, 1.2) == pytest.approx(12)

    def test_a_dry_product_is_counted_in_grams(self) -> None:
        assert bottle_litres(5, "kg", None) == 5
        assert to_ml(5, "kg", None) == 5000
        assert to_kg(5000, None) is None


class TestCommercialReducer:
    """A liquid pH reducer described by the dosing rule on its label."""

    PRODUCT = AcidProduct(acid_type=ACID_COMMERCIAL)

    def test_equivalent_acidity_of_the_typical_rule(self) -> None:
        # 3.25 L lower the pH by 0.2 in 100 m3: at the reference conditions
        # (to pH 7.4, alkalinity 100 ppm, 25 °C) that is 1.91 meq/mL, less
        # than a fifth of hydrochloric acid at 33 %.
        assert rule_equivalents(3.25, 0.2, 100.0) * 1000 == pytest.approx(
            1.91, abs=0.01
        )
        assert self.PRODUCT.equivalents_per_unit * 1000 == pytest.approx(1.91, abs=0.01)
        hydrochloric = AcidProduct(acid_type=ACID_HYDROCHLORIC)
        ratio = hydrochloric.equivalents_per_unit / self.PRODUCT.equivalents_per_unit
        assert ratio == pytest.approx(5.5, abs=0.1)

    def test_the_rule_is_reproduced_at_its_own_conditions(self) -> None:
        # 3.25 L per 100 m3 are 1.40 L in 43 m3 for 0.2 pH: 0.7 L per 0.1.
        dose = dose_for(self.PRODUCT, 43.0, 7.6, 7.4, 100.0, 25.0)
        assert dose == pytest.approx(3250 * 0.43, rel=0.001)
        assert dose / 2 == pytest.approx(700, abs=5)

    def test_the_model_adjusts_it_to_the_starting_ph(self) -> None:
        # The same 0.1 costs less acid from a high pH, where the water
        # buffers less, and more near the target.
        high = dose_for(self.PRODUCT, 43.0, 8.4, 8.3, 100.0, 25.0)
        low = dose_for(self.PRODUCT, 43.0, 7.5, 7.4, 100.0, 25.0)
        assert high < 700 < low * 1.1
        assert high < low

    def test_a_real_correction(self) -> None:
        # 43 m3 from 8.47 to 7.4 with alkalinity 100, cold water.
        dose = dose_for(self.PRODUCT, 43.0, 8.47, 7.4, 100.0, 13.0)
        assert dose == pytest.approx(4435, abs=30)
        # The 1.3 L that were counted could never have done it.
        assert dose > 3 * 1300

    def test_another_rule_gives_another_strength(self) -> None:
        strong = AcidProduct(
            acid_type=ACID_COMMERCIAL, rule_volume=1.0, rule_ph=0.2, rule_water=100.0
        )
        assert strong.equivalents_per_unit == pytest.approx(
            3.25 * self.PRODUCT.equivalents_per_unit
        )

    def test_the_accepted_factor_scales_the_strength(self) -> None:
        learned = AcidProduct(acid_type=ACID_COMMERCIAL, factor=0.8)
        assert dose_for(learned, 43.0, 7.6, 7.4) == pytest.approx(
            dose_for(self.PRODUCT, 43.0, 7.6, 7.4) / 0.8
        )

    def test_typical_values_by_type(self) -> None:
        assert ACID_DEFAULTS[ACID_COMMERCIAL]["density"] == 1.10
        assert ACID_DEFAULTS[ACID_COMMERCIAL]["rule"] == (3.25, 0.2, 100.0)
        assert ACID_DEFAULTS[ACID_HYDROCHLORIC]["concentration"] == 33.0
        assert ACID_DEFAULTS[ACID_HYDROCHLORIC]["density"] == 1.16
        assert CHLORINE_DEFAULTS[CHLORINE_HYPOCHLORITE] == {
            "concentration": 13.0,
            "density": 1.20,
        }


class TestChlorineDose:
    HYPOCHLORITE = ChlorineProduct()

    def test_one_ppm_in_43_m3_with_hypochlorite_at_13(self) -> None:
        # 43 g of available chlorine; a mL holds 1.20 x 0.13 = 0.156 g.
        dose = chlorine_dose(self.HYPOCHLORITE, 43.0, 0.5, 1.5)
        assert dose == pytest.approx(43 / 0.156, rel=0.001)
        assert dose == pytest.approx(276, abs=1)

    def test_nothing_when_the_target_is_met(self) -> None:
        assert chlorine_dose(self.HYPOCHLORITE, 43.0, 1.8, 1.5) == 0.0

    def test_a_dry_product_is_dosed_in_grams(self) -> None:
        product = ChlorineProduct(chlorine_type=CHLORINE_CAL_HYPO)
        assert product.unit == "g"
        assert chlorine_dose(product, 43.0, 0.5, 1.5) == pytest.approx(43 / 0.65)

    def test_the_configured_values_win_over_the_typical(self) -> None:
        weak = ChlorineProduct(concentration=10.0, density=1.16)
        assert chlorine_dose(weak, 43.0, 0.5, 1.5) == pytest.approx(43 / 0.116)


class TestAgeing:
    def test_hypochlorite_loses_strength_with_age(self) -> None:
        # Half of a 13 % solution is gone in 180 days at 25 °C.
        assert aged_concentration(13.0, 180, 25.0) == pytest.approx(6.5)
        assert aged_concentration(13.0, 0, 25.0) == 13.0

    def test_faster_when_warm_and_when_strong(self) -> None:
        assert aged_concentration(13.0, 90, 35.0) < aged_concentration(13.0, 90, 15.0)
        strong = aged_concentration(15.0, 90, 25.0) / 15.0
        weak = aged_concentration(5.0, 90, 25.0) / 5.0
        assert strong < weak

    def test_the_dose_grows_with_the_age_of_the_bottle(self) -> None:
        product = ChlorineProduct()
        today = date(2026, 7, 1)
        factor = ageing_factor(product, today - timedelta(days=90), today, 25.0)
        assert 0.6 < factor < 0.7
        fresh = chlorine_dose(product, 43.0, 0.5, 1.5)
        aged = chlorine_dose(product, 43.0, 0.5, 1.5, factor)
        assert aged == pytest.approx(fresh / factor)

    def test_only_with_a_date_and_only_for_hypochlorite(self) -> None:
        today = date(2026, 7, 1)
        assert ageing_factor(ChlorineProduct(), None, today) == 1.0
        dry = ChlorineProduct(chlorine_type=CHLORINE_CAL_HYPO)
        assert ageing_factor(dry, today - timedelta(days=400), today) == 1.0
