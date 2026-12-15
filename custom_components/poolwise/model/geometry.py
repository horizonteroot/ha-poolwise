"""Geometry of the pool: surface, mean depth and volume.

The volume is the surface times the mean depth, plus what steps or other
extensions add. The mean depth follows from the profile of the floor:

- ``slope``: a continuous slope from the shallow to the deep end;
- ``flat_slope_flat``: a flat shallow part, a slope and a flat deep part, each
  a share of the length;
- ``uniform``: the same depth everywhere.

For a rectangle the result is exact. For an oval or a round pool sloping
along its long axis the continuous slope is exact too (the shape is
symmetric); the two-flats profile is an approximation there.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
import math
from typing import Any

SHAPE_RECTANGULAR = "rectangular"
SHAPE_OVAL = "oval"
SHAPE_ROUND = "round"
SHAPE_L = "l_shaped"
SHAPE_FREEFORM = "freeform"
SHAPES = [SHAPE_RECTANGULAR, SHAPE_OVAL, SHAPE_ROUND, SHAPE_L, SHAPE_FREEFORM]

PROFILE_SLOPE = "slope"
PROFILE_FLAT_SLOPE_FLAT = "flat_slope_flat"
PROFILE_UNIFORM = "uniform"
PROFILES = [PROFILE_SLOPE, PROFILE_FLAT_SLOPE_FLAT, PROFILE_UNIFORM]

SOURCE_CALCULATED = "calculated"
SOURCE_MANUAL = "manual"
SOURCE_LEARNED = "learned"
VOLUME_SOURCES = [SOURCE_CALCULATED, SOURCE_MANUAL, SOURCE_LEARNED]

# Steps take up part of their bay: without a depth of their own, the water
# over them is taken as this share of the shallow depth.
STEPS_DEPTH_SHARE = 0.5


@dataclass(frozen=True)
class PoolGeometry:
    """What the user says about the shape of the pool (metres)."""

    shape: str | None = None
    length: float | None = None
    width: float | None = None
    diameter: float | None = None
    surface: float | None = None  # by hand, for L-shaped and freeform pools
    depth_min: float | None = None
    depth_max: float | None = None
    profile: str = PROFILE_SLOPE
    shallow_percent: float = 0.0  # share of the length that is flat and shallow
    deep_percent: float = 0.0  # share of the length that is flat and deep
    steps_radius: float | None = None  # Roman (omega) steps: a half circle
    steps_surface: float | None = None  # or their surface by hand
    steps_depth: float | None = None  # mean depth of water over the steps
    extra_surface: float | None = None  # other extensions, at the mean depth
    manual_volume: float | None = None
    pump_flow: float | None = None  # m3/h

    # --- surface -----------------------------------------------------------
    @property
    def main_surface(self) -> float | None:
        """Surface of the main basin, None when a measure is missing."""
        if self.shape in (SHAPE_RECTANGULAR, SHAPE_OVAL):
            if not self.length or not self.width:
                return None
            area = self.length * self.width
            return area if self.shape == SHAPE_RECTANGULAR else area * math.pi / 4.0
        if self.shape == SHAPE_ROUND:
            if not self.diameter:
                return None
            return math.pi * self.diameter**2 / 4.0
        if self.shape in (SHAPE_L, SHAPE_FREEFORM):
            return self.surface or None
        return None

    @property
    def steps_area(self) -> float:
        """Surface the steps add."""
        if self.steps_surface:
            return self.steps_surface
        if self.steps_radius:
            return math.pi * self.steps_radius**2 / 2.0
        return 0.0

    @property
    def water_surface(self) -> float | None:
        """Whole surface of the water."""
        main = self.main_surface
        if main is None:
            return None
        return main + self.steps_area + (self.extra_surface or 0.0)

    # --- depth -------------------------------------------------------------
    @property
    def basin_depth(self) -> float | None:
        """Mean depth of the main basin from the profile of its floor."""
        low, high = self.depth_min, self.depth_max
        if not low and not high:
            return None
        low = low or high
        high = high or low
        assert low is not None and high is not None
        if self.profile == PROFILE_UNIFORM:
            return (low + high) / 2.0
        if self.profile == PROFILE_FLAT_SLOPE_FLAT:
            shallow = min(max(self.shallow_percent, 0.0), 100.0) / 100.0
            deep = min(max(self.deep_percent, 0.0), 100.0 - shallow * 100.0) / 100.0
            slope = 1.0 - shallow - deep
            return shallow * low + deep * high + slope * (low + high) / 2.0
        return (low + high) / 2.0

    # --- volume ------------------------------------------------------------
    @property
    def calculated_volume(self) -> float | None:
        """Volume from the measures, None when they are not enough."""
        main = self.main_surface
        depth = self.basin_depth
        if main is None or depth is None:
            return None
        steps_depth = self.steps_depth
        if not steps_depth:
            steps_depth = (self.depth_min or depth) * STEPS_DEPTH_SHARE
        return (
            main * depth
            + self.steps_area * steps_depth
            + (self.extra_surface or 0.0) * depth
        )

    @property
    def configured(self) -> bool:
        """Whether a volume can be told from what was entered."""
        return bool(self.manual_volume) or self.calculated_volume is not None

    def volume(self, learned: float | None = None) -> tuple[float | None, str | None]:
        """Volume in use and where it comes from.

        The volume entered by hand wins over the calculation. A learned
        volume is only used when the user accepted it (``learned``).
        """
        if learned:
            return learned, SOURCE_LEARNED
        if self.manual_volume:
            return self.manual_volume, SOURCE_MANUAL
        calculated = self.calculated_volume
        if calculated is None:
            return None, None
        return calculated, SOURCE_CALCULATED

    def mean_depth(self, learned: float | None = None) -> float | None:
        """Mean depth of the whole pool: volume over surface."""
        volume, _ = self.volume(learned)
        surface = self.water_surface
        if volume is None or not surface:
            return self.basin_depth
        return volume / surface

    def turnover_hours(self, learned: float | None = None) -> float | None:
        """Hours the pump takes to move the whole volume once."""
        volume, _ = self.volume(learned)
        if volume is None or not self.pump_flow:
            return None
        return volume / self.pump_flow

    def signature(self) -> str:
        """Identifies the measures, to notice when the user changes them."""
        return repr(sorted(asdict(self).items()))

    def inputs(self) -> dict[str, Any]:
        """The measures entered, for the attributes of the volume sensor."""
        return {key: value for key, value in asdict(self).items() if value is not None}
