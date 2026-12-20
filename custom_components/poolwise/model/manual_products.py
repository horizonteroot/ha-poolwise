"""Chlorine added by hand: tablets in a floater and granules.

Pure Python. One ppm of free chlorine in one cubic metre of water is one
gram of available chlorine, so every amount here follows from the volume of
the pool and the strength of the product.

Stabilised products (trichlor and dichlor) leave cyanuric acid in the water
for good: about 0.6 ppm for each ppm of chlorine from trichlor and 0.9 from
dichlor. Trichlor is also acid, and calcium hypochlorite adds calcium.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
import math
from typing import Any

from .products import (
    CHLORINE_CAL_HYPO,
    CHLORINE_DEFAULTS,
    CHLORINE_DICHLOR,
    CHLORINE_HYPOCHLORITE,
    CHLORINE_TRICHLOR,
)

MANUAL_TABLETS = "tablets"
MANUAL_GRANULAR = "granular"
MANUAL_PRODUCTS = [MANUAL_TABLETS, MANUAL_GRANULAR]

TABLET_TYPES = [CHLORINE_TRICHLOR, CHLORINE_DICHLOR]
GRANULAR_TYPES = [CHLORINE_DICHLOR, CHLORINE_CAL_HYPO]
STABILISED = {CHLORINE_TRICHLOR, CHLORINE_DICHLOR}

# ppm of cyanuric acid left by each ppm of chlorine.
CYA_PER_PPM = {CHLORINE_TRICHLOR: 0.6, CHLORINE_DICHLOR: 0.9}
# pH units a ppm of chlorine from trichlor lowers, at a typical alkalinity.
PH_PER_PPM = {CHLORINE_TRICHLOR: -0.02}
# ppm of calcium hardness added by each ppm of chlorine.
HARDNESS_PER_PPM = {CHLORINE_CAL_HYPO: 0.7}

DEFAULT_TABLET_WEIGHT = 200.0  # g
DEFAULT_TABLET_DAYS = 7.0  # days a tablet lasts in a floater
DEFAULT_CYA_LIMIT = 50.0  # ppm
# Free chlorine a granular dose may leave before the pool is used again.
SWIM_FREE_CHLORINE = 5.0  # ppm
CHLORINE_DECAY_PER_HOUR = 0.25  # ppm lost per hour with sun, a rule of thumb

ADVICE_TABLETS = "tablets"
ADVICE_GRANULAR = "granular"
ADVICE_LIQUID = "liquid"
ADVICE_ACID = "acid"
ADVICE_ACID_THEN_CHLORINE = "acid_then_chlorine"
# Measure with the kit: a probe is not trusted, so no amount is given.
ADVICE_MEASURE = "measure"
ADVICE_DOSE = "dose"  # a suggestion with an amount, of any product


def strength(product_type: str, concentration: float | None) -> float:
    """Available chlorine of a product in %: the given one, else the typical."""
    if concentration:
        return float(concentration)
    return float(CHLORINE_DEFAULTS[product_type]["concentration"])


def grams_for(
    volume_m3: float, rise_ppm: float, product_type: str, concentration: float | None
) -> float:
    """Grams of a dry product that raise the free chlorine by ``rise_ppm``."""
    if volume_m3 <= 0 or rise_ppm <= 0:
        return 0.0
    return volume_m3 * rise_ppm / (strength(product_type, concentration) / 100.0)


def ppm_from(
    volume_m3: float, grams: float, product_type: str, concentration: float | None
) -> float:
    """Free chlorine a weight of a dry product adds to the pool."""
    if volume_m3 <= 0:
        return 0.0
    return grams * strength(product_type, concentration) / 100.0 / volume_m3


def allowed(product_type: str, cyanuric_acid: float | None, limit: float) -> bool:
    """Whether a product should be used with this much stabiliser."""
    if product_type not in STABILISED:
        return True
    return cyanuric_acid is None or cyanuric_acid <= limit


def swim_wait_hours(free_chlorine_after: float) -> float:
    """Hours to wait before the pool is used after a granular dose."""
    if free_chlorine_after <= SWIM_FREE_CHLORINE:
        return 0.5  # the time it takes to dissolve and mix
    return math.ceil(
        (free_chlorine_after - SWIM_FREE_CHLORINE) / CHLORINE_DECAY_PER_HOUR
    )


@dataclass(frozen=True)
class TabletSettings:
    """The tablets the user has."""

    product_type: str = CHLORINE_TRICHLOR
    concentration: float | None = None
    weight: float = DEFAULT_TABLET_WEIGHT  # g each
    days: float = DEFAULT_TABLET_DAYS  # days one lasts in the floater

    def ppm_per_day(self, volume_m3: float, count: float = 1.0) -> float:
        """Free chlorine a number of tablets gives each day while they last."""
        if self.days <= 0:
            return 0.0
        total = ppm_from(
            volume_m3, self.weight * count, self.product_type, self.concentration
        )
        return total / self.days

    def tablets_for(self, volume_m3: float, ppm_per_day: float) -> int:
        """Tablets that cover a daily chlorine demand (at least one)."""
        one = self.ppm_per_day(volume_m3)
        if one <= 0 or ppm_per_day <= 0:
            return 0
        return max(1, math.ceil(ppm_per_day / one - 1e-9))


class Floater:
    """Tablets put in the floater: a slow supply until they dissolve."""

    def __init__(self) -> None:
        """Initialise."""
        self.count = 0.0
        self.added_at: datetime | None = None
        self.ends_at: datetime | None = None
        self.product_type: str | None = None
        self.ppm_per_day = 0.0
        self.accounted_until: datetime | None = None
        self.replenish_notified = False

    def as_dict(self) -> dict[str, Any]:
        """Serialise."""
        return {
            "count": self.count,
            "added_at": self.added_at.isoformat() if self.added_at else None,
            "ends_at": self.ends_at.isoformat() if self.ends_at else None,
            "product_type": self.product_type,
            "ppm_per_day": self.ppm_per_day,
            "accounted_until": (
                self.accounted_until.isoformat() if self.accounted_until else None
            ),
            "replenish_notified": self.replenish_notified,
        }

    def load(self, data: dict[str, Any] | None) -> None:
        """Restore."""
        if not data:
            return
        self.count = float(data.get("count") or 0.0)
        for key in ("added_at", "ends_at", "accounted_until"):
            value = data.get(key)
            setattr(self, key, datetime.fromisoformat(value) if value else None)
        self.product_type = data.get("product_type")
        self.ppm_per_day = float(data.get("ppm_per_day") or 0.0)
        self.replenish_notified = bool(data.get("replenish_notified", False))

    def add(
        self, now: datetime, count: float, settings: TabletSettings, volume_m3: float
    ) -> None:
        """Tablets were put in: whatever was left is taken as replaced."""
        self.count = count
        self.added_at = now
        self.ends_at = now + timedelta(days=settings.days)
        self.product_type = settings.product_type
        self.ppm_per_day = settings.ppm_per_day(volume_m3, count)
        self.accounted_until = now
        self.replenish_notified = False

    def remove(self, now: datetime) -> None:
        """The tablets were taken out."""
        self.account(now)
        self.count = 0.0
        self.ends_at = now
        self.ppm_per_day = 0.0

    def active(self, now: datetime) -> bool:
        """Whether tablets are still dissolving."""
        return self.count > 0 and self.ends_at is not None and now < self.ends_at

    def supply(self, now: datetime) -> float:
        """Free chlorine the floater gives each day now, in ppm."""
        return self.ppm_per_day if self.active(now) else 0.0

    def account(self, now: datetime) -> float:
        """Chlorine supplied since it was last counted, in ppm."""
        if self.accounted_until is None or self.ends_at is None:
            return 0.0
        end = min(now, self.ends_at)
        days = max((end - self.accounted_until).total_seconds() / 86400.0, 0.0)
        self.accounted_until = max(end, self.accounted_until)
        return days * self.ppm_per_day

    def days_left(self, now: datetime) -> float | None:
        """Days until the tablets are gone; None without tablets."""
        if not self.active(now) or self.ends_at is None:
            return None
        return (self.ends_at - now).total_seconds() / 86400.0


def side_effects(product_type: str | None, chlorine_ppm: float) -> dict[str, float]:
    """What a dose of chlorine from a product leaves besides the chlorine."""
    if product_type is None:
        return {"cyanuric_acid": 0.0, "ph": 0.0, "calcium_hardness": 0.0}
    return {
        "cyanuric_acid": CYA_PER_PPM.get(product_type, 0.0) * chlorine_ppm,
        "ph": PH_PER_PPM.get(product_type, 0.0) * chlorine_ppm,
        "calcium_hardness": HARDNESS_PER_PPM.get(product_type, 0.0) * chlorine_ppm,
    }


def granular_choice(
    configured: str, cyanuric_acid: float | None, limit: float
) -> tuple[str, str]:
    """Product to suggest for a dose by hand, and the kind of advice.

    The configured granules unless they are stabilised and the stabiliser is
    already high: then calcium hypochlorite, which leaves none.
    """
    if allowed(configured, cyanuric_acid, limit):
        return configured, ADVICE_GRANULAR
    return CHLORINE_CAL_HYPO, ADVICE_GRANULAR


def tablets_choice(
    settings: TabletSettings, cyanuric_acid: float | None, limit: float
) -> str:
    """Tablets, or liquid chlorine when the stabiliser is already high."""
    if allowed(settings.product_type, cyanuric_acid, limit):
        return ADVICE_TABLETS
    return ADVICE_LIQUID


__all__ = [
    "CHLORINE_HYPOCHLORITE",
    "Floater",
    "TabletSettings",
    "allowed",
    "grams_for",
    "granular_choice",
    "ppm_from",
    "side_effects",
    "strength",
    "swim_wait_hours",
    "tablets_choice",
]
