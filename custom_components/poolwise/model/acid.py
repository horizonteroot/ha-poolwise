"""Acid demand of the pool water, from the carbonate system.

How much acid takes the water from one pH to another depends on what buffers
it: mostly bicarbonate (the total alkalinity) and, when there is stabiliser,
cyanurate. The model is the usual closed-system titration:

* the total alkalinity (TA) at the starting pH fixes the total inorganic
  carbon ``CT``, once the share of the alkalinity that is cyanurate, hydroxide
  and hydrogen ions is taken out;
* dosing acid does not change ``CT`` (the CO2 it forms is still dissolved
  when the reading is taken), so the alkalinity at the target pH follows from
  the same ``CT``;
* the acid needed is the difference between the two alkalinities, in
  equivalents per litre, times the volume of the pool.

The dissociation constants follow the water temperature (Plummer and
Busenberg, 1982, for carbonic acid; Harned and Owen for water). Activities are
taken as concentrations: at the ionic strength of pool water that moves the
result by a few percent, well inside what the TA test kit can resolve.

``docs/chemistry.md`` has the formulas and the reference values the tests
check them against.
"""

from __future__ import annotations

from dataclasses import dataclass
import itertools
import math

ACID_HYDROCHLORIC = "hydrochloric"
ACID_SULFURIC = "sulfuric"
ACID_BISULFATE = "sodium_bisulfate"
ACID_TYPES = [ACID_HYDROCHLORIC, ACID_SULFURIC, ACID_BISULFATE]

# Molar mass (g/mol) and equivalents of acid per mole.
MOLAR_MASS = {
    ACID_HYDROCHLORIC: 36.461,
    ACID_SULFURIC: 98.079,
    ACID_BISULFATE: 120.06,
}
EQUIVALENTS = {ACID_HYDROCHLORIC: 1.0, ACID_SULFURIC: 2.0, ACID_BISULFATE: 1.0}
# Typical strength (% by weight) of what is sold for pools.
TYPICAL_CONCENTRATION = {
    ACID_HYDROCHLORIC: 33.0,
    ACID_SULFURIC: 38.0,
    ACID_BISULFATE: 93.0,
}
# Density (g/mL) of the solutions at 20 °C by % by weight, to fill in the
# density from the concentration (CRC Handbook, rounded).
_DENSITY_TABLES: dict[str, tuple[tuple[float, float], ...]] = {
    ACID_HYDROCHLORIC: (
        (0.0, 0.998),
        (10.0, 1.047),
        (20.0, 1.098),
        (30.0, 1.149),
        (32.0, 1.159),
        (36.0, 1.179),
        (40.0, 1.198),
    ),
    ACID_SULFURIC: (
        (0.0, 0.998),
        (10.0, 1.066),
        (20.0, 1.139),
        (30.0, 1.219),
        (40.0, 1.303),
        (50.0, 1.395),
        (60.0, 1.498),
        (98.0, 1.836),
    ),
}

CACO3_MG_PER_EQ = 50043.0  # mg of CaCO3 per equivalent of alkalinity
CYA_MG_PER_MOL = 129070.0  # mg of cyanuric acid per mole
PK_CYA = 6.88  # first dissociation of cyanuric acid at 25 °C

DEFAULT_TOTAL_ALKALINITY = 100.0  # ppm as CaCO3, assumed until it is measured
DEFAULT_CYANURIC_ACID = 0.0  # ppm
DEFAULT_TEMPERATURE = 25.0  # °C


def _kelvin(temperature: float) -> float:
    return min(max(temperature, 0.0), 45.0) + 273.15


def pk1(temperature: float = DEFAULT_TEMPERATURE) -> float:
    """First dissociation of carbonic acid (Plummer and Busenberg, 1982)."""
    t = _kelvin(temperature)
    return -(
        -356.3094
        - 0.06091964 * t
        + 21834.37 / t
        + 126.8339 * math.log10(t)
        - 1684915.0 / t**2
    )


def pk2(temperature: float = DEFAULT_TEMPERATURE) -> float:
    """Second dissociation of carbonic acid (Plummer and Busenberg, 1982)."""
    t = _kelvin(temperature)
    return -(
        -107.8871
        - 0.03252849 * t
        + 5151.79 / t
        + 38.92561 * math.log10(t)
        - 563713.9 / t**2
    )


def pkw(temperature: float = DEFAULT_TEMPERATURE) -> float:
    """Ion product of water (Harned and Owen)."""
    t = _kelvin(temperature)
    return 4470.99 / t - 6.0875 + 0.01706 * t


def carbonate_factor(ph: float, temperature: float = DEFAULT_TEMPERATURE) -> float:
    """Equivalents of alkalinity per mole of inorganic carbon at a pH."""
    h = 10.0**-ph
    k1 = 10.0 ** -pk1(temperature)
    k2 = 10.0 ** -pk2(temperature)
    denominator = h * h + k1 * h + k1 * k2
    return (k1 * h + 2.0 * k1 * k2) / denominator


def cyanurate_fraction(ph: float) -> float:
    """Share of the cyanuric acid that is cyanurate (and counts as alkalinity)."""
    return 1.0 / (1.0 + 10.0 ** (PK_CYA - ph))


def _water_alkalinity(ph: float, temperature: float) -> float:
    """Alkalinity of the water itself: hydroxide minus hydrogen ions, eq/L."""
    return 10.0 ** (ph - pkw(temperature)) - 10.0**-ph


def acid_demand(
    ph_from: float,
    ph_to: float,
    total_alkalinity: float = DEFAULT_TOTAL_ALKALINITY,
    temperature: float | None = None,
    cyanuric_acid: float = DEFAULT_CYANURIC_ACID,
) -> float:
    """Equivalents of acid per litre that take the water from one pH to another.

    ``total_alkalinity`` is in ppm as CaCO3 and ``cyanuric_acid`` in ppm, both
    as measured at ``ph_from``. The result is zero when ``ph_to`` is not below
    ``ph_from``.
    """
    if ph_to >= ph_from:
        return 0.0
    temperature = DEFAULT_TEMPERATURE if temperature is None else temperature
    alkalinity = max(total_alkalinity, 0.0) / CACO3_MG_PER_EQ
    cyanuric = max(cyanuric_acid, 0.0) / CYA_MG_PER_MOL
    carbonate = (
        alkalinity
        - cyanuric * cyanurate_fraction(ph_from)
        - _water_alkalinity(ph_from, temperature)
    )
    carbon = max(carbonate, 0.0) / carbonate_factor(ph_from, temperature)
    after = (
        carbon * carbonate_factor(ph_to, temperature)
        + cyanuric * cyanurate_fraction(ph_to)
        + _water_alkalinity(ph_to, temperature)
    )
    return max(alkalinity - after, 0.0)


def typical_density(acid_type: str, concentration: float) -> float | None:
    """Density of a liquid acid from its concentration, None for a dry one."""
    table = _DENSITY_TABLES.get(acid_type)
    if table is None:
        return None
    if concentration <= table[0][0]:
        return table[0][1]
    for (c0, d0), (c1, d1) in itertools.pairwise(table):
        if concentration <= c1:
            return d0 + (d1 - d0) * (concentration - c0) / (c1 - c0)
    return table[-1][1]


@dataclass(frozen=True)
class AcidProduct:
    """The pH-minus product: what it is and how strong."""

    acid_type: str = ACID_HYDROCHLORIC
    concentration: float | None = None  # % by weight; None: typical
    density: float | None = None  # g/mL; None: from the concentration

    @property
    def dry(self) -> bool:
        """Whether it is dosed by weight (grams) and not by volume."""
        return self.acid_type == ACID_BISULFATE

    @property
    def unit(self) -> str:
        """Unit the doses of this product are given in."""
        return "g" if self.dry else "mL"

    @property
    def strength(self) -> float:
        """Concentration in % by weight, the typical one when not set."""
        if self.concentration:
            return float(self.concentration)
        return TYPICAL_CONCENTRATION[self.acid_type]

    @property
    def equivalents_per_unit(self) -> float:
        """Equivalents of acid in one mL (liquid) or one gram (dry)."""
        per_gram = (self.strength / 100.0 * EQUIVALENTS[self.acid_type]) / MOLAR_MASS[
            self.acid_type
        ]
        if self.dry:
            return per_gram
        density = self.density or typical_density(self.acid_type, self.strength) or 1.0
        return per_gram * density


def dose_for(
    product: AcidProduct,
    volume_m3: float,
    ph_from: float,
    ph_to: float,
    total_alkalinity: float = DEFAULT_TOTAL_ALKALINITY,
    temperature: float | None = None,
    cyanuric_acid: float = DEFAULT_CYANURIC_ACID,
) -> float:
    """Dose of the product, in mL or grams, that takes the pool to ``ph_to``."""
    demand = acid_demand(ph_from, ph_to, total_alkalinity, temperature, cyanuric_acid)
    return demand * volume_m3 * 1000.0 / product.equivalents_per_unit


def volume_from_response(
    product: AcidProduct,
    dose: float,
    ph_before: float,
    ph_after: float,
    total_alkalinity: float = DEFAULT_TOTAL_ALKALINITY,
    temperature: float | None = None,
    cyanuric_acid: float = DEFAULT_CYANURIC_ACID,
) -> float | None:
    """Volume of water (m3) that explains the pH change a dose produced.

    None when the dose did not lower the pH: nothing can be worked out.
    """
    if dose <= 0 or ph_after >= ph_before:
        return None
    demand = acid_demand(
        ph_before, ph_after, total_alkalinity, temperature, cyanuric_acid
    )
    if demand <= 0:
        return None
    return dose * product.equivalents_per_unit / demand / 1000.0
