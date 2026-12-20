"""How much chlorine to add by hand, and the free chlorine behind an ORP.

Pure Python. One ppm of free chlorine in one cubic metre of water is one
gram of available chlorine, so the dose is the rise wanted times the volume
of the pool.

The free chlorine comes from a test kit when there is a recent one. Without
it, it is estimated from the ORP and the pH: the probe answers to the
hypochlorous acid, which is the share of the free chlorine that the pH leaves
undissociated, and its reading grows with the logarithm of it. The default
curve is a cautious one (it reads little chlorine in a low ORP); each test of
the free chlorine entered while the probes read moves it to what this pool
does, stabiliser included.
"""

from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Any

HOCL_PKA = 7.54  # hypochlorous acid at 25 °C
DEFAULT_ORP_ZERO = 684.0  # mV read with 1 ppm of hypochlorous acid
ORP_SLOPE = 120.0  # mV for each tenfold of hypochlorous acid
ORP_ZERO_LIMITS = (500.0, 900.0)
ESTIMATE_MAX = 5.0  # ppm; an ORP tells nothing above it
DEFAULT_PH = 7.5  # assumed while the pH is not known
CURVE_MIN_SAMPLES = 3  # tests before the learned curve is used
CURVE_MEMORY = 5.0  # tests the learned curve averages over
CURVE_MIN_FREE_CHLORINE = 0.1  # ppm; a test below it does not place the curve
LOW_FREE_CHLORINE = 0.5  # ppm; below it a low ORP is what is expected
MIN_RISE = 0.5  # ppm suggested at least while the ORP is below its range

SOURCE_KIT = "reference"
SOURCE_PROBE = "probe"
SOURCE_ORP_LEARNED = "orp_learned"
SOURCE_ORP_DEFAULT = "orp_default"
SOURCE_ORP_VERY_LOW = "orp_very_low"
ESTIMATED_SOURCES = (SOURCE_ORP_LEARNED, SOURCE_ORP_DEFAULT, SOURCE_ORP_VERY_LOW)


def hocl_fraction(ph: float) -> float:
    """Share of the free chlorine that is hypochlorous acid at a pH."""
    return 1.0 / (1.0 + 10.0 ** (ph - HOCL_PKA))


def estimate_free_chlorine(
    orp: float, ph: float | None, zero: float = DEFAULT_ORP_ZERO
) -> float:
    """Free chlorine (ppm) an ORP stands for at a pH, between 0 and 5."""
    ph = DEFAULT_PH if ph is None else ph
    hocl = 10.0 ** ((orp - zero) / ORP_SLOPE)
    return min(hocl / hocl_fraction(ph), ESTIMATE_MAX)


def expected_orp(
    free_chlorine: float, ph: float | None, zero: float = DEFAULT_ORP_ZERO
) -> float | None:
    """ORP (mV) a free chlorine stands for at a pH; None with next to none."""
    if free_chlorine < CURVE_MIN_FREE_CHLORINE:
        return None
    ph = DEFAULT_PH if ph is None else ph
    return zero + ORP_SLOPE * math.log10(free_chlorine * hocl_fraction(ph))


def orp_error(
    orp: float, free_chlorine: float, ph: float | None, zero: float = DEFAULT_ORP_ZERO
) -> float | None:
    """How far an ORP reads from what a tested free chlorine stands for, in mV.

    None when the test cannot judge the probe: without chlorine the ORP falls
    much faster than the curve says, so with little of it a low reading is
    what is expected and only a high one can be told apart.
    """
    if free_chlorine < LOW_FREE_CHLORINE:
        expected = expected_orp(LOW_FREE_CHLORINE, ph, zero)
        if expected is None or orp <= expected:
            return None
        return orp - expected
    expected = expected_orp(free_chlorine, ph, zero)
    return None if expected is None else orp - expected


class OrpCurve:
    """The ORP of this pool against its free chlorine, from its own tests."""

    def __init__(self) -> None:
        """Initialise."""
        self.zero = DEFAULT_ORP_ZERO
        self.samples = 0

    @property
    def learned(self) -> bool:
        """Whether enough tests place the curve."""
        return self.samples >= CURVE_MIN_SAMPLES

    def as_dict(self) -> dict[str, Any]:
        """Serialise."""
        return {"zero": round(self.zero, 1), "samples": self.samples}

    def load(self, data: dict[str, Any] | None) -> None:
        """Restore."""
        if not data:
            return
        self.zero = float(data.get("zero") or DEFAULT_ORP_ZERO)
        self.samples = int(data.get("samples") or 0)

    def reset(self) -> None:
        """Forget what was learned."""
        self.zero = DEFAULT_ORP_ZERO
        self.samples = 0

    def add(self, orp: float, ph: float | None, free_chlorine: float) -> bool:
        """A test of the free chlorine taken while the probes read this."""
        if free_chlorine < CURVE_MIN_FREE_CHLORINE:
            return False
        ph = DEFAULT_PH if ph is None else ph
        hocl = free_chlorine * hocl_fraction(ph)
        low, high = ORP_ZERO_LIMITS
        zero = min(max(orp - ORP_SLOPE * math.log10(hocl), low), high)
        self.samples += 1
        self.zero += (zero - self.zero) / min(float(self.samples), CURVE_MEMORY)
        return True

    def error(self, orp: float, ph: float | None, free_chlorine: float) -> float | None:
        """How far an ORP reads from what a test of the free chlorine says."""
        zero = self.zero if self.learned else DEFAULT_ORP_ZERO
        return orp_error(orp, free_chlorine, ph, zero)

    def estimate(self, orp: float, ph: float | None) -> tuple[float, str]:
        """Free chlorine an ORP stands for, and which curve said it."""
        if self.learned:
            return estimate_free_chlorine(orp, ph, self.zero), SOURCE_ORP_LEARNED
        return estimate_free_chlorine(orp, ph), SOURCE_ORP_DEFAULT


@dataclass(frozen=True)
class ChlorineNeed:
    """What the pool is short of."""

    target: float  # ppm
    current: float  # ppm
    source: str
    rise: float  # ppm
    grams: float  # of available chlorine

    @property
    def estimated(self) -> bool:
        """Whether the free chlorine is a guess from the ORP."""
        return self.source in ESTIMATED_SOURCES


def chlorine_need(
    volume_m3: float,
    target: float,
    current: float,
    source: str,
    orp_low: bool = False,
) -> ChlorineNeed:
    """Rise of the free chlorine wanted and the available chlorine it takes.

    With the ORP below its range and the free chlorine only guessed from it,
    at least a small rise is asked for: the guess may be wrong, the ORP is not.
    """
    rise = max(target - current, 0.0)
    if orp_low and source in ESTIMATED_SOURCES:
        rise = max(rise, MIN_RISE)
    return ChlorineNeed(
        target=target,
        current=current,
        source=source,
        rise=rise,
        grams=rise * max(volume_m3, 0.0),
    )


def measure(amount: float, step: float = 10.0) -> float:
    """An amount rounded to what can be measured out (never to nothing)."""
    if amount <= 0:
        return 0.0
    return max(round(amount / step) * step, step)
