"""The products in the bottles: typical data, bottle sizes and chlorine doses.

Nothing about a product is fixed: its density, its concentration, the dosing
rule of its manufacturer and the size of its bottle are options the user can
edit. What is here are the typical values a field is filled with when a type
of product is chosen, and the arithmetic that follows from them.

Chlorine products are described by their available chlorine: the share of
their weight that counts as chlorine (Cl2). One ppm of free chlorine in one
cubic metre of water is one gram of available chlorine.

A solution of sodium hypochlorite loses strength as it ages, faster when it
is warm and when it is strong. The correction here is an approximation, to
warn that an old bottle is weaker than its label says, not a measurement.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Any

from .acid import (
    ACID_BISULFATE,
    ACID_COMMERCIAL,
    ACID_HYDROCHLORIC,
    ACID_SULFURIC,
    TYPICAL_CONCENTRATION,
    TYPICAL_RULE,
    TYPICAL_RULE_DENSITY,
    typical_density,
)

CHLORINE_HYPOCHLORITE = "sodium_hypochlorite"
CHLORINE_CAL_HYPO = "calcium_hypochlorite"
CHLORINE_TRICHLOR = "trichlor"
CHLORINE_DICHLOR = "dichlor"
CHLORINE_TYPES = [
    CHLORINE_HYPOCHLORITE,
    CHLORINE_CAL_HYPO,
    CHLORINE_TRICHLOR,
    CHLORINE_DICHLOR,
]
DRY_CHLORINE = {CHLORINE_CAL_HYPO, CHLORINE_TRICHLOR, CHLORINE_DICHLOR}

UNIT_KG = "kg"
UNIT_L = "l"
CAPACITY_UNITS = [UNIT_KG, UNIT_L]
AMOUNT_ML = "ml"
AMOUNT_UNITS = [AMOUNT_ML, UNIT_L, UNIT_KG]

DEFAULT_CAPACITY = 23.0  # the usual carboy, in kg
DEFAULT_FREE_CHLORINE_TARGET = 2.0  # ppm

# Typical values by type of product. ``concentration`` is % by weight (of
# acid, or of available chlorine); ``density`` is g/mL, None for a dry
# product; ``rule`` is a dosing rule (L, pH units, m3) where the strength
# comes from one.
ACID_DEFAULTS: dict[str, dict[str, Any]] = {
    ACID_COMMERCIAL: {
        "concentration": None,
        "density": TYPICAL_RULE_DENSITY,
        "rule": TYPICAL_RULE,
    },
    ACID_HYDROCHLORIC: {
        "concentration": TYPICAL_CONCENTRATION[ACID_HYDROCHLORIC],
        "density": 1.16,
        "rule": None,
    },
    ACID_SULFURIC: {
        "concentration": TYPICAL_CONCENTRATION[ACID_SULFURIC],
        "density": round(
            typical_density(ACID_SULFURIC, TYPICAL_CONCENTRATION[ACID_SULFURIC])
            or 1.29,
            2,
        ),
        "rule": None,
    },
    ACID_BISULFATE: {
        "concentration": TYPICAL_CONCENTRATION[ACID_BISULFATE],
        "density": None,
        "rule": None,
    },
}
CHLORINE_DEFAULTS: dict[str, dict[str, Any]] = {
    CHLORINE_HYPOCHLORITE: {"concentration": 13.0, "density": 1.20},
    CHLORINE_CAL_HYPO: {"concentration": 65.0, "density": None},
    CHLORINE_TRICHLOR: {"concentration": 90.0, "density": None},
    CHLORINE_DICHLOR: {"concentration": 56.0, "density": None},
}

# Ageing of sodium hypochlorite: second order in its concentration. The rate
# is set by the half-life of a solution of a reference strength at a
# reference temperature, and grows by a fixed factor every 10 °C.
AGEING_REFERENCE_CONCENTRATION = 13.0  # % available chlorine
AGEING_HALF_LIFE_DAYS = 180.0  # at the reference temperature
AGEING_REFERENCE_TEMPERATURE = 25.0  # °C
AGEING_FACTOR_PER_10C = 3.5
AGEING_DEFAULT_TEMPERATURE = 20.0  # assumed while no air temperature is known


def bottle_litres(capacity: float, unit: str, density: float | None) -> float:
    """Volume of a bottle in litres, from its size in kg or in L."""
    if unit == UNIT_KG and density:
        return capacity / density
    return capacity


def to_ml(amount: float, unit: str, density: float | None) -> float:
    """An amount in mL, L or kg, as mL (grams for a product with no density)."""
    if unit == UNIT_KG:
        return amount * 1000.0 / density if density else amount * 1000.0
    if unit == UNIT_L:
        return amount * 1000.0
    return amount


def to_kg(volume_ml: float, density: float | None) -> float | None:
    """Weight of a volume of product, None without a density."""
    return volume_ml * density / 1000.0 if density else None


@dataclass(frozen=True)
class ChlorineProduct:
    """The chlorine product: what it is and how strong."""

    chlorine_type: str = CHLORINE_HYPOCHLORITE
    concentration: float | None = None  # % available chlorine by weight
    density: float | None = None  # g/mL
    factor: float = 1.0  # correction accepted from what the pool taught

    @property
    def dry(self) -> bool:
        """Whether it is dosed by weight (grams) and not by volume."""
        return self.chlorine_type in DRY_CHLORINE

    @property
    def unit(self) -> str:
        """Unit the doses of this product are given in."""
        return "g" if self.dry else "mL"

    @property
    def strength(self) -> float:
        """Available chlorine in % by weight, the typical one when not set."""
        if self.concentration:
            return float(self.concentration)
        return CHLORINE_DEFAULTS[self.chlorine_type]["concentration"]

    @property
    def mass_density(self) -> float | None:
        """Density in g/mL, None for a dry product."""
        if self.dry:
            return None
        return self.density or CHLORINE_DEFAULTS[self.chlorine_type]["density"] or 1.0

    def grams_per_unit(self, strength_factor: float = 1.0) -> float:
        """Grams of available chlorine in one mL (liquid) or one gram (dry)."""
        per_gram = self.strength / 100.0 * strength_factor * (self.factor or 1.0)
        density = self.mass_density
        return per_gram if density is None else per_gram * density

    def ppm_per_unit(self, volume_m3: float, strength_factor: float = 1.0) -> float:
        """Free chlorine one mL or gram adds to a pool, in ppm."""
        if volume_m3 <= 0:
            return 0.0
        return self.grams_per_unit(strength_factor) / volume_m3


def chlorine_dose(
    product: ChlorineProduct,
    volume_m3: float,
    free_chlorine: float,
    target: float,
    strength_factor: float = 1.0,
) -> float:
    """Dose (mL or g) that takes the free chlorine of the pool to the target."""
    per_unit = product.ppm_per_unit(volume_m3, strength_factor)
    if target <= free_chlorine or per_unit <= 0:
        return 0.0
    return (target - free_chlorine) / per_unit


def ageing_rate(temperature: float | None) -> float:
    """Decay constant of hypochlorite, per % and day, at a temperature."""
    if temperature is None:
        temperature = AGEING_DEFAULT_TEMPERATURE
    reference = 1.0 / (AGEING_REFERENCE_CONCENTRATION * AGEING_HALF_LIFE_DAYS)
    return reference * AGEING_FACTOR_PER_10C ** (
        (temperature - AGEING_REFERENCE_TEMPERATURE) / 10.0
    )


def aged_concentration(
    concentration: float, days: float, temperature: float | None = None
) -> float:
    """Available chlorine left in a hypochlorite solution after some days.

    Second order: 1/C = 1/C0 + k t. An approximation.
    """
    if concentration <= 0 or days <= 0:
        return max(concentration, 0.0)
    return 1.0 / (1.0 / concentration + ageing_rate(temperature) * days)


def ageing_factor(
    product: ChlorineProduct,
    manufactured: date | None,
    today: date,
    temperature: float | None = None,
) -> float:
    """Share of its labelled strength a bottle still has (1 when unknown)."""
    if manufactured is None or product.chlorine_type != CHLORINE_HYPOCHLORITE:
        return 1.0
    days = (today - manufactured).days
    if days <= 0:
        return 1.0
    return aged_concentration(product.strength, days, temperature) / product.strength
