"""Volume of the pool learned from how the pH answers to the acid.

Every acid dose with a measurable response gives one estimate: the volume of
water that explains the pH change, with the known alkalinity. The estimates
are noisy (the alkalinity is rarely exact, the water is never perfectly
mixed), so the learned volume is their median and its confidence comes from
how many there are and how much they scatter.

It is information: it never replaces the configured volume by itself.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from statistics import median
from typing import Any

CONFIDENCE_LOW = "low"
CONFIDENCE_MEDIUM = "medium"
CONFIDENCE_HIGH = "high"
VOLUME_CONFIDENCES = [CONFIDENCE_LOW, CONFIDENCE_MEDIUM, CONFIDENCE_HIGH]

SAMPLES_KEPT = 30
SAMPLES_MEDIUM = 4
SAMPLES_HIGH = 8
SPREAD_MEDIUM = 0.35  # relative scatter (MAD over the median)
SPREAD_HIGH = 0.20
PLAUSIBLE = (1.0, 5000.0)  # m3; anything else is a bad sample
DEVIATION_TO_WARN = 0.25  # share of the configured volume


@dataclass
class LearnedVolume:
    """The estimates of the volume and what follows from them."""

    samples: list[float] = field(default_factory=list)
    accepted: float | None = None  # learned volume the user chose to use
    ignored: float | None = None  # learned volume the user chose to ignore

    def add(self, volume: float | None) -> bool:
        """Add one estimate; False when it is not usable."""
        if volume is None or not PLAUSIBLE[0] <= volume <= PLAUSIBLE[1]:
            return False
        self.samples.append(float(volume))
        del self.samples[:-SAMPLES_KEPT]
        return True

    def reset(self) -> None:
        """Forget everything learned (an accepted volume goes too)."""
        self.samples.clear()
        self.accepted = None
        self.ignored = None

    @property
    def value(self) -> float | None:
        """The learned volume: the median of the estimates."""
        return median(self.samples) if self.samples else None

    @property
    def spread(self) -> float | None:
        """Relative scatter of the estimates around the median."""
        value = self.value
        if value is None or len(self.samples) < 2:
            return None
        return median(abs(sample - value) for sample in self.samples) / value

    @property
    def confidence(self) -> str | None:
        """How far the learned volume can be trusted."""
        if not self.samples:
            return None
        spread = self.spread
        count = len(self.samples)
        if spread is None:
            return CONFIDENCE_LOW
        if count >= SAMPLES_HIGH and spread <= SPREAD_HIGH:
            return CONFIDENCE_HIGH
        if count >= SAMPLES_MEDIUM and spread <= SPREAD_MEDIUM:
            return CONFIDENCE_MEDIUM
        return CONFIDENCE_LOW

    def deviation(self, configured: float | None) -> float | None:
        """Relative difference between the learned and a configured volume."""
        value = self.value
        if value is None or not configured:
            return None
        return (value - configured) / configured

    def disagrees(self, configured: float | None) -> bool:
        """Whether the user should be asked which volume is right."""
        deviation = self.deviation(configured)
        if deviation is None or self.confidence != CONFIDENCE_HIGH:
            return False
        if abs(deviation) <= DEVIATION_TO_WARN:
            return False
        value = self.value
        assert value is not None
        # Once ignored, it is asked again only if it has moved a good deal.
        return not (self.ignored and abs(value - self.ignored) / self.ignored <= 0.10)

    def as_dict(self) -> dict[str, Any]:
        """Serialise."""
        return {
            "samples": list(self.samples),
            "accepted": self.accepted,
            "ignored": self.ignored,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any] | None) -> LearnedVolume:
        """Restore."""
        if not data:
            return cls()
        return cls(
            samples=[float(value) for value in data.get("samples", [])],
            accepted=data.get("accepted"),
            ignored=data.get("ignored"),
        )
