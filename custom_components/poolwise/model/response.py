"""How much product this pool really needs: the learned dose ratio.

The data of a product (its concentration, or the dosing rule of its
manufacturer) only give a starting point. What a pool needs also depends on
its real volume and on its alkalinity, and those three cannot be told apart
from the response to a dose. So one composite figure is learned, the
*effectiveness*: the share of the acid that was dosed, taken at its
configured strength, that the observed pH change accounts for. With an
effectiveness of 0.8 the pool needs 1 / 0.8 = 1.25 times the product the
configuration says. The carbonate model keeps giving the shape, that is, how
the dose changes with the starting pH and the temperature.

Two sources feed it and check each other:

- every dose whose effect could be measured between two stable plateaus;
- the balance of each day: all the acid of the day against the pH change
  from its first to its last valid reading.

Before learning, what moves the pH by itself is taken out: its natural drift
(carbon dioxide leaves the water and the pH rises), learned from the days
without acid, and the alkaline push of the chlorine, a configurable term that
is learned too.

Every estimate here is the same thing: a prior, corrected by weighted
samples that fade with age, with outliers clipped. It has an uncertainty,
a confidence, and it notices a sudden, sustained change.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
import math
from typing import Any

CONFIDENCE_LOW = "low"
CONFIDENCE_MEDIUM = "medium"
CONFIDENCE_HIGH = "high"
RESPONSE_CONFIDENCES = [CONFIDENCE_LOW, CONFIDENCE_MEDIUM, CONFIDENCE_HIGH]

SOURCE_DOSE = "dose"
SOURCE_DAY = "day"

SAMPLES_KEPT = 80
DEFAULT_MEMORY_DAYS = 14.0  # a sample this old weighs 1/e of a new one
WEIGHT_DOSE = 1.0
WEIGHT_DAY = 0.5  # the balance of a day is the noisier of the two
WEIGHT_DISTURBED = 0.4  # rain, bathers: the water changed for other reasons
NEW_BOTTLE_WEIGHT = 0.5  # a new bottle may hold a different product

EFFECTIVE_MEDIUM = 3.0  # weight of samples for each confidence
EFFECTIVE_HIGH = 6.0
SCATTER_MEDIUM = 0.40  # relative scatter of the samples
SCATTER_HIGH = 0.25
CLIP_FACTOR = 3.0  # outliers are clipped at this many scatters

SHIFT_RECENT = 3  # samples in a row that must agree on a change
SHIFT_EARLIER = 5  # samples before them that set what was usual
SHIFT_SHARE = 0.35  # relative change that counts as a jump


def _weighted_median(pairs: list[tuple[float, float]]) -> float:
    """Median of values with weights."""
    ordered = sorted(pairs)
    half = sum(weight for _, weight in ordered) / 2.0
    total = 0.0
    for value, weight in ordered:
        total += weight
        if total >= half:
            return value
    return ordered[-1][0]


@dataclass
class Estimate:
    """A quantity learned from weighted samples around a prior.

    ``prior`` is what the configuration says (None when it says nothing) and
    ``prior_sigma`` how far it is trusted; ``noise`` is the error expected of
    one sample. Both are absolute, in the unit of the quantity.
    """

    prior: float | None = None
    prior_sigma: float = 0.5
    noise: float = 0.3
    memory_days: float = DEFAULT_MEMORY_DAYS
    samples: list[dict[str, Any]] = field(default_factory=list)

    def add(
        self,
        at: datetime,
        value: float,
        weight: float = WEIGHT_DOSE,
        source: str = SOURCE_DOSE,
    ) -> bool:
        """Add a sample; False when it cannot be used."""
        if not math.isfinite(value) or weight <= 0:
            return False
        self.samples.append(
            {
                "at": at.isoformat(),
                "value": round(value, 6),
                "weight": round(weight, 3),
                "source": source,
            }
        )
        del self.samples[:-SAMPLES_KEPT]
        return True

    def soften(self, factor: float = NEW_BOTTLE_WEIGHT) -> None:
        """Trust what was learned less, without forgetting it."""
        for sample in self.samples:
            sample["weight"] = round(sample["weight"] * factor, 3)

    def reset(self) -> None:
        """Forget every sample."""
        self.samples.clear()

    def _weighted(self, now: datetime) -> list[tuple[float, float]]:
        pairs: list[tuple[float, float]] = []
        for sample in self.samples:
            age = (now - datetime.fromisoformat(sample["at"])).total_seconds() / 86400.0
            fade = math.exp(-max(age, 0.0) / self.memory_days)
            weight = sample["weight"] * fade
            if weight > 1e-4:
                pairs.append((float(sample["value"]), weight))
        return pairs

    def _clipped(self, now: datetime) -> tuple[list[tuple[float, float]], float]:
        """The samples with outliers clipped, and their scatter."""
        pairs = self._weighted(now)
        if not pairs:
            return [], 0.0
        middle = _weighted_median(pairs)
        spread = _weighted_median(
            [(abs(value - middle), weight) for value, weight in pairs]
        )
        scatter = 1.4826 * spread  # of a normal distribution, from its MAD
        reach = CLIP_FACTOR * max(scatter, 0.05 * abs(middle), 1e-9)
        clipped = [
            (min(max(value, middle - reach), middle + reach), weight)
            for value, weight in pairs
        ]
        return clipped, scatter

    def effective(self, now: datetime) -> float:
        """How many fresh samples what is known is worth."""
        return sum(weight for _, weight in self._weighted(now))

    def posterior(self, now: datetime) -> tuple[float | None, float | None]:
        """The estimate and its uncertainty (one sigma)."""
        clipped, scatter = self._clipped(now)
        if not clipped:
            if self.prior is None:
                return None, None
            return self.prior, self.prior_sigma
        noise = max(self.noise, scatter, 1e-9)
        precision = sum(weight for _, weight in clipped) / noise**2
        total = sum(value * weight for value, weight in clipped) / noise**2
        if self.prior is not None and self.prior_sigma > 0:
            precision += 1.0 / self.prior_sigma**2
            total += self.prior / self.prior_sigma**2
        return total / precision, math.sqrt(1.0 / precision)

    def learned(self, now: datetime) -> float | None:
        """What the samples say by themselves, without the prior."""
        clipped, _ = self._clipped(now)
        if not clipped:
            return None
        weight = sum(w for _, w in clipped)
        return sum(value * w for value, w in clipped) / weight

    def scatter(self, now: datetime) -> float | None:
        """Relative scatter of the samples around what they say."""
        clipped, scatter = self._clipped(now)
        mean = self.learned(now)
        if len(clipped) < 2 or not mean:
            return None
        return scatter / abs(mean)

    def confidence(self, now: datetime) -> str | None:
        """How far what was learned can be trusted (None: nothing learned)."""
        if not self._weighted(now):
            return None
        effective = self.effective(now)
        scatter = self.scatter(now)
        if scatter is None:
            return CONFIDENCE_LOW
        if effective >= EFFECTIVE_HIGH and scatter <= SCATTER_HIGH:
            return CONFIDENCE_HIGH
        if effective >= EFFECTIVE_MEDIUM and scatter <= SCATTER_MEDIUM:
            return CONFIDENCE_MEDIUM
        return CONFIDENCE_LOW

    def shift(self) -> float | None:
        """A sudden, sustained change: its relative size, None when there is none.

        The last samples must all sit on the same side of what the earlier
        ones said, and far from it.
        """
        if len(self.samples) < SHIFT_RECENT + SHIFT_EARLIER:
            return None
        recent = [float(s["value"]) for s in self.samples[-SHIFT_RECENT:]]
        earlier = sorted(float(s["value"]) for s in self.samples[:-SHIFT_RECENT])
        usual = earlier[len(earlier) // 2]
        if not usual:
            return None
        changes = [(value - usual) / abs(usual) for value in recent]
        if all(change > SHIFT_SHARE for change in changes) or all(
            change < -SHIFT_SHARE for change in changes
        ):
            return sum(changes) / len(changes)
        return None

    def as_dict(self) -> dict[str, Any]:
        """Serialise what was learned (the prior is configuration)."""
        return {"samples": [dict(sample) for sample in self.samples]}

    def load(self, data: dict[str, Any] | None) -> None:
        """Restore."""
        self.samples = [dict(sample) for sample in (data or {}).get("samples", [])]


def sample_weight(
    source: str, *, rain: bool = False, bathers: bool = False, share: float = 1.0
) -> float:
    """Weight of a sample from where it comes and what else went on."""
    weight = WEIGHT_DAY if source == SOURCE_DAY else WEIGHT_DOSE
    if rain:
        weight *= WEIGHT_DISTURBED
    if bathers:
        weight *= WEIGHT_DISTURBED
    return weight * min(max(share, 0.0), 1.0)


@dataclass(frozen=True)
class RatioInUse:
    """The dose ratio the loop and the suggestions work with."""

    value: float | None  # effectiveness (or response per mL) in use
    uncertainty: float  # relative, one sigma
    learned: bool  # whether it is the learned one or the configured one
    reason: str  # why


REASON_LEARNED = "learned"
REASON_OFF = "learning_off"
REASON_SHADOW = "shadow"
REASON_NO_SAMPLES = "no_samples"
REASON_LOW_CONFIDENCE = "low_confidence"
REASON_TOO_FAR = "too_far_from_configured"
REASON_NOT_CONFIGURED = "no_configured_ratio"
RATIO_REASONS = [
    REASON_LEARNED,
    REASON_OFF,
    REASON_SHADOW,
    REASON_NO_SAMPLES,
    REASON_LOW_CONFIDENCE,
    REASON_TOO_FAR,
    REASON_NOT_CONFIGURED,
]

MODE_OFF = "off"
MODE_SHADOW = "shadow"
MODE_ACTIVE = "active"
LEARNING_MODES = [MODE_OFF, MODE_SHADOW, MODE_ACTIVE]


def deviation(estimate: Estimate, now: datetime, inverse: bool = False) -> float | None:
    """Relative distance of what was learned from what is configured.

    ``inverse`` gives it for the reciprocal of the quantity: an
    effectiveness is learned, but what the user reads and limits is the
    product needed, which goes as one over it.
    """
    learned, _ = estimate.posterior(now)
    if learned is None or not estimate.prior or not estimate.samples:
        return None
    if inverse:
        return estimate.prior / learned - 1.0 if learned > 0 else None
    return (learned - estimate.prior) / abs(estimate.prior)


def ratio_in_use(
    estimate: Estimate,
    now: datetime,
    mode: str,
    max_deviation: float,
    inverse: bool = False,
) -> RatioInUse:
    """Choose between the configured ratio and the learned one.

    The learned one is used only when learning acts, with a high confidence,
    and not further from the configured one than the user allows: beyond
    that the user must accept it first (it then becomes the configured one).
    """
    prior = estimate.prior
    prior_uncertainty = estimate.prior_sigma / abs(prior) if prior else 0.0
    configured = RatioInUse(prior, prior_uncertainty, False, REASON_NOT_CONFIGURED)

    def _configured(reason: str) -> RatioInUse:
        return RatioInUse(prior, prior_uncertainty, False, reason)

    if mode == MODE_OFF:
        return _configured(REASON_OFF)
    value, sigma = estimate.posterior(now)
    confidence = estimate.confidence(now)
    if value is None or confidence is None:
        return _configured(REASON_NO_SAMPLES) if prior else configured
    if mode != MODE_ACTIVE:
        return _configured(REASON_SHADOW)
    if confidence != CONFIDENCE_HIGH:
        return _configured(REASON_LOW_CONFIDENCE)
    far = deviation(estimate, now, inverse)
    if far is not None and abs(far) > max_deviation:
        return _configured(REASON_TOO_FAR)
    if value <= 0:
        return _configured(REASON_LOW_CONFIDENCE)
    return RatioInUse(value, (sigma or 0.0) / abs(value), True, REASON_LEARNED)
