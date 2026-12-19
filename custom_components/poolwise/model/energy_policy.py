"""Energy policy for the water quality: when the grid may be used.

Pure Python. PoolWise never reads prices: it only says, with the need it
sends to whoever runs the pump, whether the hours the water needs may be
bought now or only in the cheapest hours, and whether the extra hours of a
correction are guaranteed or left to the solar surplus.
"""

from __future__ import annotations

from dataclasses import dataclass

POLICY_AUTOMATIC = "automatic"
POLICY_QUALITY = "quality_first"
POLICY_SAVING = "saving"
POLICIES = [POLICY_AUTOMATIC, POLICY_QUALITY, POLICY_SAVING]

GRID_CHEAPEST = "cheapest"
GRID_ALLOWED = "grid_allowed"

LEVEL_NONE = "none"
LEVEL_SOON = "soon"
LEVEL_CRITICAL = "critical"

KIND_WATER_QUALITY = "water_quality"
KIND_FROST = "frost"


def very_bad(
    ph: float | None,
    orp: float | None,
    ph_limit: float,
    orp_limit: float,
) -> bool:
    """Whether the water is bad enough to pay for the energy."""
    return (ph is not None and ph > ph_limit) or (orp is not None and orp < orp_limit)


@dataclass(frozen=True)
class Decision:
    """What the policy makes of the state of the water."""

    grid: str  # GRID_CHEAPEST or GRID_ALLOWED
    level: str  # urgency level
    guarantee_extra: bool  # the extra hours of a correction are guaranteed


def decide(policy: str, *, needs: bool, bad: bool, summer: bool) -> Decision:
    """Apply a policy.

    ``needs`` is the urgency of PoolWise (the water needs the pump),
    ``bad`` whether the water is very bad and ``summer`` whether the water
    is above the winter threshold.
    """
    level = LEVEL_CRITICAL if needs or bad else LEVEL_NONE
    if policy == POLICY_QUALITY:
        return Decision(GRID_ALLOWED if needs or bad else GRID_CHEAPEST, level, True)
    if policy == POLICY_SAVING:
        return Decision(
            GRID_CHEAPEST, LEVEL_SOON if needs or bad else LEVEL_NONE, False
        )
    grid = GRID_ALLOWED if bad and summer else GRID_CHEAPEST
    return Decision(grid, level, True)
