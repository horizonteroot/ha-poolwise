"""Where the strips and the tubes of a comparator kit are, on the kit itself.

Only numpy; no Home Assistant.

A kit is flat: its strips and its tubes keep their places on it however the
photo is taken. Those places are its geometry, in units of the kit (for the
kit this was measured on, the distance between the last two strips of the
pH scale), with no turn, no size and no perspective. A photo shows that
geometry through a plane transform: a similarity when the kit is held
square to the camera, a homography when it is tilted.

The geometry of a kind of kit is known from the start (``FACTORY``) or
learned from the marks a user has checked on a photo (``learn``). A
learned geometry also keeps the colours its strips had on that photo, so
that nothing is assumed about the reagents of a kit that was never seen.
"""

from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Any

import numpy as np

from .kit_photo import (
    PROFILE_OTO,
    PROFILES,
    TUBE_FREE_CHLORINE,
    TUBE_PH,
    Profile,
)

# A hue is only told from a strip with at least this much colour.
HUE_CHROMA = 15.0
# How far the marks may be from a flat kit, in widths of a strip.
FLAT_TOLERANCE = 0.5
# Marks of one scale must be on a line, within this share of their spacing.
LINE_TOLERANCE = 0.2
# The two scales of a kit run the same way, within this angle.
PARALLEL_TOLERANCE = 12.0
# How much of a correction is taken each time.
LEARNING_RATE = 0.5
# Width of a strip over the spacing of its scale, when nothing else is known.
STRIP_SHARE = 0.79


@dataclass(frozen=True)
class Geometry:
    """The places of the strips and the tubes on a kit."""

    # For each tube, in the order of the profile: the centre of its liquid
    # and of each strip of its scale, the lowest value first.
    tubes: dict[str, tuple[tuple[float, float], ...]]
    strips: dict[str, tuple[tuple[float, float], ...]]
    strip: float  # width of a strip
    # Hue of each strip, None where it has too little colour to tell.
    hues: dict[str, tuple[float | None, ...]]
    learned: bool = False

    def keys(self) -> list[str]:
        """The marks, by their key: "ph:-1" is a tube, "ph:0" its first strip."""
        return [
            f"{tube}:{index}"
            for tube, strips in self.strips.items()
            for index in range(-1, len(strips))
        ]

    def points(self) -> np.ndarray:
        """Every mark as an array, in the order of ``keys``."""
        rows: list[tuple[float, float]] = []
        for tube, strips in self.strips.items():
            rows.append(self.tubes[tube][0])
            rows.extend(strips)
        return np.array(rows, dtype=np.float64)

    def all_hues(self) -> list[float | None]:
        """The hue expected at every mark (None for the tubes)."""
        hues: list[float | None] = []
        for tube in self.strips:
            hues.append(None)
            hues.extend(self.hues[tube])
        return hues

    def as_dict(self) -> dict[str, Any]:
        """Serialise."""
        return {
            "strip": round(self.strip, 4),
            "tubes": {
                key: {
                    "tube": [round(v, 4) for v in self.tubes[key][0]],
                    "strips": [[round(v, 4) for v in point] for point in strips],
                    "hues": [
                        None if hue is None else round(hue, 1) for hue in self.hues[key]
                    ],
                }
                for key, strips in self.strips.items()
            },
        }


def geometry_from_dict(profile: Profile, data: Any) -> Geometry | None:
    """A stored geometry, when it still fits the kit; None otherwise."""
    try:
        tubes: dict[str, tuple[tuple[float, float], ...]] = {}
        strips: dict[str, tuple[tuple[float, float], ...]] = {}
        hues: dict[str, tuple[float | None, ...]] = {}
        for tube in profile.tubes:
            stored = data["tubes"][tube.key]
            marks = tuple((float(x), float(y)) for x, y in stored["strips"])
            if len(marks) != len(tube.scale):
                return None
            x, y = stored["tube"]
            tubes[tube.key] = ((float(x), float(y)),)
            strips[tube.key] = marks
            hues[tube.key] = tuple(
                None if hue is None else float(hue) for hue in stored["hues"]
            )
            if len(hues[tube.key]) != len(marks):
                return None
        strip = float(data["strip"])
    except KeyError, TypeError, ValueError:
        return None
    geometry = Geometry(tubes, strips, strip, hues, learned=True)
    if not np.all(np.isfinite(geometry.points())) or not 0.0 < strip < 100.0:
        return None
    return geometry


# The kit the photos of December 2026 were taken with: OTO and phenol red,
# the tubes lying between the two scales. Unit: from the centre of the 7.8
# strip to the centre of the 8.2 one; x along the pH scale, y from the pH
# scale to the chlorine scale.
_FACTORY_OTO = Geometry(
    tubes={
        TUBE_FREE_CHLORINE: ((1.21, 3.77),),
        TUBE_PH: ((1.21, 1.81),),
    },
    strips={
        TUBE_FREE_CHLORINE: (
            (0.11, 5.60),
            (1.04, 5.60),
            (2.02, 5.60),
            (2.98, 5.60),
            (3.95, 5.60),
        ),
        TUBE_PH: ((0.0, 0.0), (0.98, 0.0), (1.91, 0.0), (2.89, 0.0), (3.89, 0.0)),
    },
    strip=0.77,
    hues={
        # The two palest strips of each scale have too little colour.
        TUBE_FREE_CHLORINE: (None, None, 104.0, 104.0, 101.0),
        TUBE_PH: (100.0, None, 25.0, 4.0, 340.0),
    },
)


def signature(profile: Profile) -> str:
    """What a geometry belongs to: the kind of kit and its scales."""
    scales = ";".join(
        f"{tube.key}=" + ",".join(f"{value:g}" for value in tube.scale)
        for tube in profile.tubes
    )
    return f"{profile.key}|{scales}"


def factory_geometry(profile: Profile) -> Geometry | None:
    """The geometry known for a kit from the start; None when there is none.

    Only the kit it was measured on: a kit of another kind, or one whose
    scales the user has changed, is marked by hand until it is learned.
    """
    if signature(profile) != signature(PROFILES[PROFILE_OTO]):
        return None
    return _FACTORY_OTO


# --- plane transforms ----------------------------------------------------------
def apply(matrix: np.ndarray, points: Any) -> np.ndarray:
    """Points through a 3 by 3 plane transform."""
    pts = np.asarray(points, dtype=np.float64).reshape(-1, 2)
    mapped = np.c_[pts, np.ones(len(pts))] @ matrix.T
    return mapped[:, :2] / mapped[:, 2:3]


def similarity(
    source: tuple[Any, Any], target: tuple[Any, Any], mirrored: bool = False
) -> np.ndarray | None:
    """The transform that takes two points to two others: a turn, a size
    and a shift, and a flip when ``mirrored``."""
    (a0, a1), (b0, b1) = source, target
    z_from = complex(*a1) - complex(*a0)
    z_to = complex(*b1) - complex(*b0)
    if abs(z_from) < 1e-9:
        return None
    if mirrored:
        z_from = z_from.conjugate()
    z = z_to / z_from
    flip = -1.0 if mirrored else 1.0
    matrix = np.array(
        [
            [z.real, -z.imag * flip, 0.0],
            [z.imag, z.real * flip, 0.0],
            [0.0, 0.0, 1.0],
        ]
    )
    shift = np.asarray(b0, dtype=np.float64) - apply(matrix, [a0])[0]
    matrix[0, 2], matrix[1, 2] = shift
    return matrix


def fit_similarity(source: Any, target: Any, flipped: bool) -> np.ndarray | None:
    """The turn, size and shift (after a flip of y when ``flipped``) that
    best take some points to others."""
    src = np.asarray(source, dtype=np.float64)
    dst = np.asarray(target, dtype=np.float64)
    if len(src) < 2:
        return None
    z_src = src[:, 0] + (-1j if flipped else 1j) * src[:, 1]
    z_dst = dst[:, 0] + 1j * dst[:, 1]
    base = np.c_[z_src, np.ones(len(src))]
    if np.linalg.matrix_rank(base) < 2:
        return None
    z, shift = np.linalg.lstsq(base, z_dst, rcond=None)[0]
    flip = -1.0 if flipped else 1.0
    return np.array(
        [
            [z.real, -z.imag * flip, shift.real],
            [z.imag, z.real * flip, shift.imag],
            [0.0, 0.0, 1.0],
        ]
    )


def fit_affine(source: Any, target: Any, weights: Any = None) -> np.ndarray | None:
    """The affine transform that best takes some points to others."""
    src = np.asarray(source, dtype=np.float64)
    dst = np.asarray(target, dtype=np.float64)
    if len(src) < 3:
        return None
    base = np.c_[src, np.ones(len(src))]
    if np.linalg.matrix_rank(base) < 3:
        return None
    if weights is not None:
        weight = np.asarray(weights, dtype=np.float64)[:, None]
        base, dst = base * weight, dst * weight
    fit = np.linalg.lstsq(base, dst, rcond=None)[0]
    return np.array(
        [
            [fit[0, 0], fit[1, 0], fit[2, 0]],
            [fit[0, 1], fit[1, 1], fit[2, 1]],
            [0.0, 0.0, 1.0],
        ]
    )


def _normalising(points: np.ndarray) -> np.ndarray:
    centre = points.mean(axis=0)
    spread = float(np.sqrt(((points - centre) ** 2).sum(axis=1).mean())) or 1.0
    scale = math.sqrt(2.0) / spread
    return np.array(
        [[scale, 0.0, -scale * centre[0]], [0.0, scale, -scale * centre[1]], [0, 0, 1]]
    )


def fit_homography(source: Any, target: Any, weights: Any = None) -> np.ndarray | None:
    """The homography that best takes some points to others (four or more,
    not all on one line)."""
    src = np.asarray(source, dtype=np.float64)
    dst = np.asarray(target, dtype=np.float64)
    if len(src) < 4:
        return None
    t_src, t_dst = _normalising(src), _normalising(dst)
    a, b = apply(t_src, src), apply(t_dst, dst)
    rows: list[list[float]] = []
    weight = np.ones(len(src)) if weights is None else np.asarray(weights, float)
    for (x, y), (u, v), w in zip(a, b, weight, strict=True):
        rows.append([w * c for c in (-x, -y, -1.0, 0.0, 0.0, 0.0, u * x, u * y, u)])
        rows.append([w * c for c in (0.0, 0.0, 0.0, -x, -y, -1.0, v * x, v * y, v)])
    try:
        _, values, vectors = np.linalg.svd(np.array(rows))
    except np.linalg.LinAlgError:
        return None
    if len(values) >= 8 and values[7] < 1e-9 * values[0]:
        return None  # not enough points off a line
    matrix = np.linalg.inv(t_dst) @ vectors[-1].reshape(3, 3) @ t_src
    if abs(matrix[2, 2]) < 1e-12:
        return None
    matrix = matrix / matrix[2, 2]
    # The kit must stay on one side of the camera.
    depth = np.c_[src, np.ones(len(src))] @ matrix[2]
    if depth.min() <= 0.0:
        return None
    return matrix


def turn_of(matrix: np.ndarray, at: Any) -> tuple[float, float, bool]:
    """What a transform does around a point: the angle of the x axis of
    the kit on the photo (degrees, y down), the size of a unit and whether
    the kit is seen in a mirror."""
    centre = np.asarray(at, dtype=np.float64)
    origin, along, across = apply(
        matrix, [centre, centre + np.array([1.0, 0.0]), centre + np.array([0.0, 1.0])]
    )
    x_axis, y_axis = along - origin, across - origin
    angle = math.degrees(math.atan2(x_axis[1], x_axis[0]))
    size = float(math.sqrt(abs(x_axis[0] * y_axis[1] - x_axis[1] * y_axis[0])))
    # The frame of the kit has y up and a photo has y down: a kit seen as
    # it is comes out flipped, and one seen in a mirror does not.
    mirrored = bool((x_axis[0] * y_axis[1] - x_axis[1] * y_axis[0]) > 0.0)
    return angle, size, mirrored


# --- learning ------------------------------------------------------------------
def _marks_array(profile: Profile, marks: dict[str, Any]) -> np.ndarray:
    rows: list[Any] = []
    for tube in profile.tubes:
        rows.append(marks[tube.key]["tube"])
        rows.extend(marks[tube.key]["strips"])
    return np.array(rows, dtype=np.float64)


def _hues(profile: Profile, colours: dict[str, Any]) -> dict[str, tuple]:
    hues: dict[str, tuple[float | None, ...]] = {}
    for tube in profile.tubes:
        found: list[float | None] = []
        for lab in colours.get(tube.key) or [None] * len(tube.scale):
            if lab is None or math.hypot(float(lab[1]), float(lab[2])) < HUE_CHROMA:
                found.append(None)
            else:
                found.append(
                    math.degrees(math.atan2(float(lab[2]), float(lab[1]))) % 360.0
                )
        hues[tube.key] = tuple(found)
    return hues


def flat(profile: Profile, marks: dict[str, Any]) -> bool:
    """Whether some marks may be those of a flat kit: each scale on a line,
    evenly enough, and the scales running the same way."""
    angles: list[float] = []
    for tube in profile.tubes:
        strips = np.array(marks[tube.key]["strips"], dtype=np.float64)
        line = strips[-1] - strips[0]
        length = float(np.hypot(*line))
        if length < 1e-6:
            return False
        unit = line / length
        spacing = length / (len(strips) - 1)
        offsets = (strips - strips[0]) @ np.array([-unit[1], unit[0]])
        if np.abs(offsets).max() > LINE_TOLERANCE * spacing:
            return False
        along = (strips - strips[0]) @ unit
        if np.any(np.diff(along) <= 0.0):
            return False
        angles.append(math.degrees(math.atan2(unit[1], unit[0])))
    for angle in angles[1:]:
        if abs((angle - angles[0] + 180.0) % 360.0 - 180.0) > PARALLEL_TOLERANCE:
            return False
    return True


def _from_array(
    profile: Profile, points: np.ndarray, strip: float, hues: dict[str, tuple]
) -> Geometry:
    tubes: dict[str, tuple[tuple[float, float], ...]] = {}
    strips: dict[str, tuple[tuple[float, float], ...]] = {}
    row = 0
    for tube in profile.tubes:
        tubes[tube.key] = ((float(points[row, 0]), float(points[row, 1])),)
        count = len(tube.scale)
        strips[tube.key] = tuple(
            (float(x), float(y)) for x, y in points[row + 1 : row + 1 + count]
        )
        row += 1 + count
    return Geometry(tubes, strips, strip, hues, learned=True)


def learn(
    profile: Profile,
    base: Geometry | None,
    marks: dict[str, Any],
    colours: dict[str, Any],
) -> Geometry | None:
    """The geometry of a kit after the user has checked its marks on a photo.

    ``marks`` are in pixels and ``colours`` are the CIELAB colours read at
    the strips. With no geometry yet, the marks themselves become it, with
    their turn and their size taken away. With one, the marks are seen
    through the homography that fits them best, which takes the perspective
    away too, and the geometry moves part of the way to them. None when the
    marks cannot be those of a flat kit: nothing is learned from them.
    """
    if not flat(profile, marks):
        return None
    points = _marks_array(profile, marks)
    hues = _hues(profile, colours)
    if base is None:
        reference = profile.tubes[-1].key
        row = 0
        for tube in profile.tubes:
            if tube.key == reference:
                break
            row += 1 + len(tube.scale)
        count = len(profile.tube(reference).scale)
        first, last = points[row + 1], points[row + count]
        unit = float(np.hypot(*(last - first))) / (count - 1)
        matrix = similarity((first, last), ((0.0, 0.0), ((count - 1.0), 0.0)))
        if matrix is None or unit <= 0.0:
            return None
        # The frame of a kit has y up; the photo had it down.
        placed = apply(matrix, points) * (1.0, -1.0)
        return _from_array(profile, placed, STRIP_SHARE, hues)
    source = base.points()
    matrix = fit_homography(source, points)
    if matrix is None:
        return None
    _, size, _ = turn_of(matrix, source.mean(axis=0))
    error = np.hypot(*(apply(matrix, source) - points).T).max()
    if size <= 0.0 or error > FLAT_TOLERANCE * base.strip * size:
        return None
    try:
        seen = apply(np.linalg.inv(matrix), points)
    except np.linalg.LinAlgError:
        return None
    moved = source + LEARNING_RATE * (seen - source)
    merged = {
        key: tuple(
            new if new is not None else old
            for new, old in zip(hues[key], base.hues[key], strict=True)
        )
        for key in base.hues
    }
    return _from_array(profile, moved, base.strip, merged)
