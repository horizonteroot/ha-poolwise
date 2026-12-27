"""Water balance: the Langelier index, the stabiliser and when it is safe to swim.

Pure Python. Nothing here doses or switches anything: it turns the readings
of the probes and of a test kit into figures and into codes the user can act
on.
"""

from __future__ import annotations

from dataclasses import dataclass
from itertools import pairwise
import math

# Langelier saturation index: the target band and the band of the warning.
LSI_TARGET = 0.3
LSI_WARNING = 0.5
DEFAULT_TDS = 1000.0  # ppm; a typical chlorinated pool

BALANCE_BALANCED = "balanced"
BALANCE_SLIGHTLY_CORROSIVE = "slightly_corrosive"
BALANCE_SLIGHTLY_SCALING = "slightly_scaling"
BALANCE_CORROSIVE = "corrosive"
BALANCE_SCALING = "scaling"
BALANCE_UNKNOWN = "unknown"
BALANCE_STATES = [
    BALANCE_BALANCED,
    BALANCE_SLIGHTLY_CORROSIVE,
    BALANCE_SLIGHTLY_SCALING,
    BALANCE_CORROSIVE,
    BALANCE_SCALING,
    BALANCE_UNKNOWN,
]

# Share of the cyanuric acid that the alkalinity test counts as alkalinity,
# by pH: it is taken out to get the carbonate alkalinity.
_CYA_FACTOR = (
    (6.5, 0.11),
    (7.0, 0.22),
    (7.2, 0.26),
    (7.4, 0.30),
    (7.6, 0.33),
    (7.8, 0.35),
    (8.0, 0.36),
    (8.5, 0.38),
)

CYA_HIGH = 50.0  # ppm; above it chlorine works badly
MIN_FREE_CHLORINE = 1.0  # ppm
FREE_CHLORINE_PER_CYA = 0.075  # minimum free chlorine as a share of the CYA
SWIM_MAX_FREE_CHLORINE = 5.0  # ppm

# Total alkalinity: its increaser, added by hand, and where a test leaves it.
# Sodium bicarbonate: 84 g give one equivalent, as much as 50 g of CaCO3, so
# 168 g in 10 m3 raise the alkalinity by 10 ppm as CaCO3.
ALKALINITY_INCREASER_GRAMS = 168.0  # g per 10 m3 for +10 ppm, a pure product
ALKALINITY_LABEL_STEP = 10.0  # ppm the dose of the label is given for
ALKALINITY_RETEST_HOURS = 24.0  # after a batch, before a test counts again

ALKALINITY_OK = "ok"
ALKALINITY_LOW = "low"
ALKALINITY_HIGH = "high"
ALKALINITY_MEASURE = "measure"  # no test to work from: measure first
ALKALINITY_WAITING = "waiting"  # a batch was added: measure a day later
ALKALINITY_STATES = [
    ALKALINITY_OK,
    ALKALINITY_LOW,
    ALKALINITY_HIGH,
    ALKALINITY_MEASURE,
    ALKALINITY_WAITING,
]
# Why a test is asked for.
ALKALINITY_NO_TEST = "no_test"
ALKALINITY_TEST_OLD = "test_old"
ALKALINITY_AFTER_INCREASER = "after_increaser"

SWIM_PH = "ph_out_of_range"
SWIM_ORP = "orp_out_of_range"
SWIM_NO_READING = "no_reading"
SWIM_RECENT_DOSE = "recent_dose"
SWIM_MIXING = "not_mixed"
SWIM_SHOCK = "shock"
SWIM_FREE_CHLORINE = "free_chlorine_high"
SWIM_SAFETY_STOP = "safety_stop"
SWIM_REASONS = [
    SWIM_PH,
    SWIM_ORP,
    SWIM_NO_READING,
    SWIM_RECENT_DOSE,
    SWIM_MIXING,
    SWIM_SHOCK,
    SWIM_FREE_CHLORINE,
    SWIM_SAFETY_STOP,
]


def cyanurate_factor(ph: float) -> float:
    """Share of the cyanuric acid that shows up as alkalinity at a pH."""
    if ph <= _CYA_FACTOR[0][0]:
        return _CYA_FACTOR[0][1]
    for (low, low_factor), (high, high_factor) in pairwise(_CYA_FACTOR):
        if ph <= high:
            share = (ph - low) / (high - low)
            return low_factor + share * (high_factor - low_factor)
    return _CYA_FACTOR[-1][1]


def carbonate_alkalinity(
    total_alkalinity: float, cyanuric_acid: float, ph: float
) -> float:
    """Alkalinity that buffers the water, without the part of the stabiliser."""
    return max(total_alkalinity - cyanuric_acid * cyanurate_factor(ph), 1.0)


def langelier(
    ph: float,
    temperature: float,
    calcium_hardness: float,
    total_alkalinity: float,
    cyanuric_acid: float = 0.0,
    tds: float = DEFAULT_TDS,
) -> float | None:
    """Langelier saturation index: negative corrodes, positive scales.

    Hardness and alkalinity in ppm as CaCO3, the temperature in °C. None when
    a value makes no sense (nothing to take a logarithm of).
    """
    if calcium_hardness <= 0 or total_alkalinity <= 0 or tds <= 0:
        return None
    alkalinity = carbonate_alkalinity(total_alkalinity, cyanuric_acid, ph)
    a = (math.log10(tds) - 1.0) / 10.0
    b = -13.12 * math.log10(temperature + 273.15) + 34.55
    c = math.log10(calcium_hardness) - 0.4
    d = math.log10(alkalinity)
    saturation_ph = (9.3 + a + b) - (c + d)
    return ph - saturation_ph


def balance_state(index: float | None) -> str:
    """Where a Langelier index falls."""
    if index is None:
        return BALANCE_UNKNOWN
    if index < -LSI_WARNING:
        return BALANCE_CORROSIVE
    if index > LSI_WARNING:
        return BALANCE_SCALING
    if index < -LSI_TARGET:
        return BALANCE_SLIGHTLY_CORROSIVE
    if index > LSI_TARGET:
        return BALANCE_SLIGHTLY_SCALING
    return BALANCE_BALANCED


def min_free_chlorine(cyanuric_acid: float | None) -> float:
    """Free chlorine below which the water is not protected, for its CYA."""
    if cyanuric_acid is None:
        return MIN_FREE_CHLORINE
    return max(MIN_FREE_CHLORINE, FREE_CHLORINE_PER_CYA * cyanuric_acid)


def shock_target(cyanuric_acid: float | None) -> float:
    """Free chlorine of a shock: 10 ppm, more with a lot of stabiliser."""
    return max(10.0, 0.4 * (cyanuric_acid or 0.0))


@dataclass(frozen=True)
class SwimInputs:
    """What says whether the pool can be used now."""

    ph: float | None
    orp: float | None
    ph_range: tuple[float, float]
    orp_range: tuple[float, float]
    minutes_since_dose: float | None  # None: no dose known
    wait_minutes: float
    mixed: bool  # the water has gone round once since the last dose
    shock: bool  # a shock was given and the ORP has not come back yet
    free_chlorine: float | None = None
    safety_stop: bool = False
    has_ph: bool = True
    has_orp: bool = True


def swim_reasons(inputs: SwimInputs) -> list[str]:
    """Why the pool should not be used now; empty when it can."""
    reasons: list[str] = []
    if inputs.safety_stop:
        reasons.append(SWIM_SAFETY_STOP)
    missing = (inputs.has_ph and inputs.ph is None) or (
        inputs.has_orp and inputs.orp is None
    )
    if missing:
        reasons.append(SWIM_NO_READING)
    if inputs.ph is not None and not (
        inputs.ph_range[0] <= inputs.ph <= inputs.ph_range[1]
    ):
        reasons.append(SWIM_PH)
    if inputs.shock:
        reasons.append(SWIM_SHOCK)
    elif inputs.orp is not None and not (
        inputs.orp_range[0] <= inputs.orp <= inputs.orp_range[1]
    ):
        reasons.append(SWIM_ORP)
    if (
        inputs.minutes_since_dose is not None
        and inputs.minutes_since_dose < inputs.wait_minutes
    ):
        reasons.append(SWIM_RECENT_DOSE)
    elif inputs.minutes_since_dose is not None and not inputs.mixed:
        reasons.append(SWIM_MIXING)
    if (
        inputs.free_chlorine is not None
        and inputs.free_chlorine > SWIM_MAX_FREE_CHLORINE
    ):
        reasons.append(SWIM_FREE_CHLORINE)
    return reasons


def turnover_hours(volume: float | None, flow: float | None) -> float | None:
    """Hours the pump needs to move the whole pool once."""
    if not volume or not flow or flow <= 0:
        return None
    return volume / flow


class Hysteresis:
    """On below a threshold, off again once it is passed by a margin."""

    def __init__(self, active: bool = False) -> None:
        """Initialise."""
        self.active = active

    def update(self, value: float | None, threshold: float, margin: float) -> bool:
        """Feed a reading; an unknown one keeps the state."""
        if value is None:
            return self.active
        if value <= threshold:
            self.active = True
        elif value >= threshold + margin:
            self.active = False
        return self.active


def alkalinity_rise(volume_m3: float, grams: float, per_10m3: float | None) -> float:
    """ppm (as CaCO3) that grams of an alkalinity increaser add to a pool.

    ``per_10m3`` is the dose of the label: grams per 10 m3 for +10 ppm.
    """
    label = per_10m3 or ALKALINITY_INCREASER_GRAMS
    if volume_m3 <= 0 or grams <= 0 or label <= 0:
        return 0.0
    return grams / label * ALKALINITY_LABEL_STEP / (volume_m3 / 10.0)


def alkalinity_increaser_amount(
    volume_m3: float,
    alkalinity: float,
    target: float,
    max_step: float,
    per_10m3: float | None,
) -> float:
    """Grams of alkalinity increaser for this pool, one batch at a time.

    Up to the target, and never more than ``max_step`` ppm at once: then the
    water is measured again. Rounded to 10 g; 0 with nothing to raise.
    """
    rise = min(target - alkalinity, max_step)
    label = per_10m3 or ALKALINITY_INCREASER_GRAMS
    if volume_m3 <= 0 or rise <= 0 or label <= 0:
        return 0.0
    grams = label * (volume_m3 / 10.0) * (rise / ALKALINITY_LABEL_STEP)
    return max(round(grams / 10.0) * 10.0, 10.0)
