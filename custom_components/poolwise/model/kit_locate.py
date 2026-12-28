"""Finding a comparator kit in a photo: where its strips and its tubes are.

Only numpy; no Home Assistant.

The geometry of the kit is known (``kit_geometry``): what is looked for is
the plane transform that lays it on the photo.

1. The photo is reduced to about 800 pixels, its light is balanced with
   whatever white it has and it is turned into CIELAB.
2. The red and magenta strips of the pH scale are the easiest thing to
   tell from a hand, a table or a wall: compact regions of those hues are
   picked out.
3. Every pair of regions is tried as every pair of those strips, both ways
   round and in a mirror: two points give the place, the size and the turn
   of the whole kit.
4. Each candidate is scored with everything else the kit must show there:
   the hue of the other strips, a chlorine scale that deepens strip by
   strip, pale gaps between its strips and colour in the two tubes.
5. The best candidates are refined on the real centre of each strip that
   can be told from its surround: first with an affine transform, then,
   when there are enough of them, with a homography, which follows a kit
   that is tilted.
6. The result is checked once more, strictly, because a score alone does
   not tell a kit from a bottle with a colour chart: the hues in order,
   strips of the right size where they must be, pale gaps, a coloured pH
   tube and a small error of the fit.

The answer says how far it can be trusted. ``high``: the marks are put and
only need a look. ``medium``: the marks are put and some of them are named
as doubtful. ``low``: no mark is put; nothing is made up. It also says
what is wrong when it can tell: no kit, a kit seen in a mirror, strips
covered, a kit cut by the edge of the photo.
"""

from __future__ import annotations

import itertools
import math
from typing import Any

import numpy as np

from .kit_geometry import (
    Geometry,
    apply,
    fit_affine,
    fit_homography,
    fit_similarity,
    similarity,
    turn_of,
)
from .kit_photo import (
    BURNT,
    METRIC_HUE,
    Profile,
    linear_to_lab,
    srgb_to_linear,
    white_balance,
)

CONFIDENCE_HIGH = "high"
CONFIDENCE_MEDIUM = "medium"
CONFIDENCE_LOW = "low"

REASON_NO_KIT = "no_kit"
REASON_MIRRORED = "mirrored"
REASON_COVERED = "covered"
REASON_CUT = "cut"

WORK_SIDE = 800  # px: the photo is searched at about this size
MAX_BLOBS = 40
MIN_BLOB = 12  # px
MAX_RUNS = 60000
# The strips that are looked for first: red and magenta, with some colour.
ANCHOR_HUES = (315.0, 35.0)
ANCHOR_CHROMA = 18.0
# A strip is taken as found within this hue of the one expected.
HUE_TOLERANCE = 22.0
MIN_CHROMA = 8.0
PALE = 12.0
TUBE_CHROMA = 15.0
STRIP_PX = (4.0, 150.0)  # width of a strip at the working size
REFINED = 5  # candidates that are refined
MAX_OUTSIDE = 0.4  # share of the marks that may be off the photo
DETAIL_STRIP = 20.0  # px: a smaller kit is refined on the photo itself
SAME_COLOUR = 13.0  # CIELAB distance inside one strip
# Size of a region over the size of a strip, for it to be that strip.
STRIP_FIT = (0.6, 1.4)
STRIP_TALL = 2.6  # a strip may be taller than it is wide
# The strict check, in widths of a strip.
HIGH_ERROR = 0.2
SURE_STRIP = 24.0  # px: below this width of a strip nothing is taken as sure
MEDIUM_ERROR = 0.35
TUBE_FIT = (0.7, 3.0)  # width of a tube over the width of a strip
TUBE_WEIGHT = 0.5  # a tube only says where its middle is, across it
STIFFNESS = 0.25  # weight of the rigid kit against a strip that was found
MAX_PERSPECTIVE = 0.6  # change of size across the kit a homography may ask


def _reduce(image: np.ndarray) -> tuple[np.ndarray, int]:
    """The photo at the working size: whole blocks of pixels averaged."""
    factor = max(1, int(max(image.shape[0], image.shape[1]) / WORK_SIDE + 0.5))
    if factor == 1:
        return image.astype(np.float64), 1
    height = image.shape[0] // factor * factor
    width = image.shape[1] // factor * factor
    blocks = image[:height, :width].reshape(
        height // factor, factor, width // factor, factor, 3
    )
    return blocks.mean(axis=(1, 3)), factor


def _hue_gap(hue: Any, wanted: float) -> Any:
    return np.abs((hue - wanted + 180.0) % 360.0 - 180.0)


def _blobs(mask: np.ndarray) -> list[tuple[np.ndarray, np.ndarray, int]]:
    """Compact connected regions of a mask: centre, half of its long axis
    and size, the largest first. Runs of pixels are joined row by row."""
    padded = np.zeros((mask.shape[0], mask.shape[1] + 2), dtype=np.int8)
    padded[:, 1:-1] = mask
    change = np.diff(padded, axis=1)
    rows, starts = np.nonzero(change == 1)
    ends = np.nonzero(change == -1)[1]
    count = len(rows)
    if not count or count > MAX_RUNS:
        return []
    parent = list(range(count))

    def find(item: int) -> int:
        while parent[item] != item:
            parent[item] = parent[parent[item]]
            item = parent[item]
        return item

    row_list, start_list, end_list = rows.tolist(), starts.tolist(), ends.tolist()
    previous = 0  # first run of the row above that may still touch
    for index in range(count):
        row = row_list[index]
        while previous < index and row_list[previous] < row - 1:
            previous += 1
        other = previous
        while other < index and row_list[other] == row - 1:
            if (
                start_list[other] < end_list[index]
                and end_list[other] > start_list[index]
            ):
                a, b = find(other), find(index)
                if a != b:
                    parent[b] = a
            if end_list[other] >= end_list[index]:
                break
            other += 1
    labels = np.array([find(index) for index in range(count)])
    _, compact = np.unique(labels, return_inverse=True)
    groups = int(compact.max()) + 1
    x0, x1, y = starts.astype(np.float64), ends.astype(np.float64), rows.astype(float)
    n = x1 - x0
    sum_x = (x0 + x1 - 1.0) * n / 2.0
    sum_xx = ((x1 - 1) * x1 * (2 * x1 - 1) - (x0 - 1) * x0 * (2 * x0 - 1)) / 6.0

    def total(values: np.ndarray) -> np.ndarray:
        return np.bincount(compact, weights=values, minlength=groups)

    size = total(n)
    keep = np.nonzero(size >= MIN_BLOB)[0]
    found: list[tuple[np.ndarray, np.ndarray, int]] = []
    mx, my = total(sum_x), total(y * n)
    mxx, myy, mxy = total(sum_xx), total(y * y * n), total(y * sum_x)
    for group in keep:
        s = size[group]
        cx, cy = mx[group] / s, my[group] / s
        cov = np.array(
            [
                [mxx[group] / s - cx * cx, mxy[group] / s - cx * cy],
                [mxy[group] / s - cx * cy, myy[group] / s - cy * cy],
            ]
        )
        values, vectors = np.linalg.eigh(cov)
        if values[0] <= 0.0 or values[1] / values[0] >= 6.0:
            continue
        found.append((np.array([cx, cy]), vectors[:, 1] * math.sqrt(values[1]), int(s)))
    found.sort(key=lambda blob: blob[2], reverse=True)
    return found[:MAX_BLOBS]


def _median(lab: np.ndarray, point: Any, radius: int) -> np.ndarray | None:
    x, y = round(float(point[0])), round(float(point[1]))
    if not (
        radius <= x < lab.shape[1] - radius and radius <= y < lab.shape[0] - radius
    ):
        return None
    window = lab[y - radius : y + radius + 1, x - radius : x + radius + 1]
    return np.median(window.reshape(-1, 3), axis=0)


def _gap_chroma(lab: np.ndarray, point: Any, radius: int) -> float | None:
    """How pale the palest part of a small window is: the gap between two
    strips may be only a pixel or two wide."""
    x, y = round(float(point[0])), round(float(point[1]))
    if not (
        radius <= x < lab.shape[1] - radius and radius <= y < lab.shape[0] - radius
    ):
        return None
    window = lab[y - radius : y + radius + 1, x - radius : x + radius + 1]
    chroma = np.hypot(window[..., 1], window[..., 2]).ravel()
    return float(np.quantile(chroma, 0.2))


class _Kit:
    """What the kit must show at each of its marks, as indexes."""

    def __init__(self, profile: Profile, geometry: Geometry) -> None:
        self.geometry = geometry
        self.points = geometry.points()
        self.keys = geometry.keys()
        self.hues = geometry.all_hues()
        self.tubes: list[int] = []
        self.hue_tube: int | None = None
        self.scales: dict[str, list[int]] = {}
        self.deepening: list[list[int]] = []
        self.gaps: list[tuple[int, int]] = []
        row = 0
        for tube in profile.tubes:
            strips = list(range(row + 1, row + 1 + len(tube.scale)))
            self.tubes.append(row)
            self.scales[tube.key] = strips
            if tube.metric == METRIC_HUE:
                self.hue_tube = row
            else:
                self.deepening.append(strips)
                self.gaps.extend(itertools.pairwise(strips))
            row += 1 + len(tube.scale)
        self.told = [i for i, hue in enumerate(self.hues) if hue is not None]
        self.anchors = [
            i
            for i in self.told
            if _in_anchor_hues(self.hues[i])  # type: ignore[arg-type]
        ]
        self.strip = geometry.strip


def _in_anchor_hues(hue: float) -> bool:
    low, high = ANCHOR_HUES
    return hue >= low or hue <= high


def _score(lab: np.ndarray, kit: _Kit, points: np.ndarray, strip: float) -> float:
    """How well a candidate shows what the kit must show."""
    radius = max(1, int(strip * 0.18))
    colours = [_median(lab, point, radius) for point in points]
    outside = sum(1 for colour in colours if colour is None)
    if outside > MAX_OUTSIDE * len(colours):
        return -9.0
    # A mark outside the photo (a kit cut by its edge) shows nothing.
    grey = np.zeros(3)
    colours = [grey if colour is None else colour for colour in colours]
    chroma = [math.hypot(c[1], c[2]) for c in colours]
    hue = [math.degrees(math.atan2(c[2], c[1])) % 360.0 for c in colours]
    total = -0.7 * outside
    for index in kit.told:
        wanted = kit.hues[index]
        good = (
            chroma[index] > MIN_CHROMA and _hue_gap(hue[index], wanted) < HUE_TOLERANCE
        )
        total += 1.0 if good else -0.7
    for first, second in kit.gaps:
        gap = _gap_chroma(
            lab, (points[first] + points[second]) / 2.0, max(1, radius // 2)
        )
        if gap is not None:
            total += 0.4 if gap < PALE else -0.4
    for strips in kit.deepening:
        depth = [chroma[index] for index in strips]
        total += 0.4 * sum(b > a for a, b in itertools.pairwise(depth))
    total += sum(0.7 if chroma[i] > TUBE_CHROMA else -0.7 for i in kit.tubes)
    return total


def _coarse(lab: np.ndarray, kit: _Kit, points: np.ndarray) -> np.ndarray:
    """A quick score of many candidates at once, from single pixels of a
    smoothed photo: only to choose which ones to look at closely."""
    height, width = lab.shape[0], lab.shape[1]
    x = np.rint(points[..., 0]).astype(np.int64)
    y = np.rint(points[..., 1]).astype(np.int64)
    inside = (x >= 1) & (x < width - 1) & (y >= 1) & (y < height - 1)
    colours = lab[np.clip(y, 0, height - 1), np.clip(x, 0, width - 1)]
    # A mark outside the photo shows nothing.
    chroma = np.where(inside, np.hypot(colours[..., 1], colours[..., 2]), 0.0)
    hue = np.degrees(np.arctan2(colours[..., 2], colours[..., 1])) % 360.0
    total = np.zeros(len(points))
    for index in kit.told:
        good = (chroma[:, index] > MIN_CHROMA) & (
            _hue_gap(hue[:, index], kit.hues[index]) < HUE_TOLERANCE
        )
        total += np.where(good, 1.0, -0.7)
    for strips in kit.deepening:
        depth = chroma[:, strips]
        total += 0.4 * (np.diff(depth, axis=1) > 0).sum(axis=1)
    for index in kit.tubes:
        total += np.where(chroma[:, index] > TUBE_CHROMA, 0.7, -0.7)
    outside = (~inside).sum(axis=1)
    return np.where(
        outside > MAX_OUTSIDE * points.shape[1], -9.0, total - 0.7 * outside
    )


def _candidates(
    lab: np.ndarray, smooth: np.ndarray, kit: _Kit, blobs: list
) -> list[tuple[float, np.ndarray, bool]]:
    """The candidates worth refining: score, transform and whether mirrored."""
    pairs: list[tuple[np.ndarray, np.ndarray]] = []
    for i, first in enumerate(blobs):
        for j, second in enumerate(blobs):
            if i != j:
                pairs.append((first[0], second[0]))
    for centre, half, _ in blobs:  # two strips that run into one region
        pairs.append((centre - half, centre + half))
        pairs.append((centre + half, centre - half))
    if not pairs or len(kit.anchors) < 2:
        return []
    starts = np.array([a for a, _ in pairs])
    finishes = np.array([b for _, b in pairs])
    z_pair = (finishes[:, 0] - starts[:, 0]) + 1j * (finishes[:, 1] - starts[:, 1])
    z_start = starts[:, 0] + 1j * starts[:, 1]
    marks = kit.points[:, 0] + 1j * kit.points[:, 1]
    found: list[tuple[float, np.ndarray, bool]] = []
    for mirrored in (False, True):
        # The frame of the kit has y up: on a photo it is seen flipped,
        # unless the photo is a mirror image.
        seen = marks if mirrored else marks.conjugate()
        for a_index, i in enumerate(kit.anchors):
            for j in kit.anchors[a_index + 1 :]:
                z = z_pair / (seen[j] - seen[i])
                size = kit.strip * np.abs(z)
                usable = np.nonzero((size >= STRIP_PX[0]) & (size <= STRIP_PX[1]))[0]
                if not len(usable):
                    continue
                placed = (
                    z[usable, None] * (seen - seen[i])[None, :] + z_start[usable, None]
                )
                points = np.stack([placed.real, placed.imag], axis=-1)
                scores = _coarse(smooth, kit, points)
                for order in np.argsort(scores)[::-1][:REFINED]:
                    if scores[order] <= 0.0:
                        break
                    pair = usable[order]
                    matrix = similarity(
                        (kit.points[i], kit.points[j]),
                        (starts[pair], finishes[pair]),
                        not mirrored,
                    )
                    if matrix is not None:
                        found.append((float(scores[order]), matrix, mirrored))
    found.sort(key=lambda item: item[0], reverse=True)
    best: list[tuple[float, np.ndarray, bool]] = []
    for _, matrix, mirrored in found[: REFINED * 4]:
        points = apply(matrix, kit.points)
        _, size, _ = turn_of(matrix, kit.points.mean(axis=0))
        exact = _score(lab, kit, points, kit.strip * size)
        best.append((exact, matrix, mirrored))
    best.sort(key=lambda item: item[0], reverse=True)
    return best[:REFINED]


def _strip_centre(
    lab: np.ndarray,
    point: np.ndarray,
    strip: float,
    along: np.ndarray,
    others: list[np.ndarray],
) -> tuple[np.ndarray, float, float] | None:
    """The real centre of the strip around a point, with its width and its
    height over the width expected; None when no region of one colour is
    found there. ``along`` is the direction of the scale and ``others``
    the colours that are not this strip: its neighbours and the gaps."""
    reach = int(strip * 0.9) + 1
    colour = _median(lab, point, max(1, int(strip * 0.15)))
    x, y = round(float(point[0])), round(float(point[1]))
    if colour is None or x < reach or y < reach:
        return None
    if x + reach >= lab.shape[1] or y + reach >= lab.shape[0]:
        return None
    window = lab[y - reach : y + reach + 1, x - reach : x + reach + 1]
    distance = np.linalg.norm(window - colour, axis=2)
    same = distance < SAME_COLOUR
    for other in others:
        # Closer to this strip than to what is next to it.
        if np.linalg.norm(other - colour) > 3.0:
            same &= distance < np.linalg.norm(window - other, axis=2)
    ys, xs = np.nonzero(same)
    if len(ys) < 6:
        return None
    u = (xs - reach) * along[0] + (ys - reach) * along[1]
    v = (ys - reach) * along[0] - (xs - reach) * along[1]
    u0, u1 = np.quantile(u, (0.03, 0.97))
    v0, v1 = np.quantile(v, (0.03, 0.97))
    mid_u, mid_v = (u0 + u1) / 2.0, (v0 + v1) / 2.0
    centre = np.array(
        [
            x + mid_u * along[0] - mid_v * along[1],
            y + mid_u * along[1] + mid_v * along[0],
        ]
    )
    return centre, (u1 - u0 + 1.0) / strip, (v1 - v0 + 1.0) / strip


def _tube_centre(
    lab: np.ndarray, point: np.ndarray, strip: float, along: np.ndarray
) -> np.ndarray | None:
    """A point of a tube moved to the middle of the tube, across it: the
    band of one colour the point is in. None when there is no such band."""
    across = np.array([-along[1], along[0]])
    reach = int(1.6 * strip) + 1
    steps = np.arange(-reach, reach + 1)
    xs = np.rint(point[0] + steps * across[0]).astype(np.int64)
    ys = np.rint(point[1] + steps * across[1]).astype(np.int64)
    inside = (xs >= 0) & (xs < lab.shape[1]) & (ys >= 0) & (ys < lab.shape[0])
    if not inside.all():
        return None
    line = lab[ys, xs]
    colour = np.median(line[reach - 1 : reach + 2], axis=0)
    if math.hypot(colour[1], colour[2]) < MIN_CHROMA:
        return None  # a clear tube is not told from the kit around it
    same = np.linalg.norm(line - colour, axis=1) < SAME_COLOUR
    if not same[reach]:
        return None
    first = last = reach
    while first > 0 and same[first - 1]:
        first -= 1
    while last < len(same) - 1 and same[last + 1]:
        last += 1
    if first == 0 or last == len(same) - 1:
        return None  # no edge found: not a band
    if not TUBE_FIT[0] * strip <= last - first + 1 <= TUBE_FIT[1] * strip:
        return None
    return point + ((first + last) / 2.0 - reach) * across


def _refine(
    lab: np.ndarray, kit: _Kit, matrix: np.ndarray
) -> tuple[np.ndarray, list[int], float]:
    """A transform pulled onto the strips that can be told from their
    surround. Returns it with the strips found and the error of the fit,
    in widths of a strip."""
    found: list[int] = []
    error = 9.0
    neighbours: dict[int, list[int]] = {}
    for strips in kit.scales.values():
        for place, index in enumerate(strips):
            neighbours[index] = [
                strips[other]
                for other in (place - 1, place + 1)
                if 0 <= other < len(strips)
            ]
    for step in range(5):
        points = apply(matrix, kit.points)
        angle, size, _ = turn_of(matrix, kit.points.mean(axis=0))
        along = np.array([math.cos(math.radians(angle)), math.sin(math.radians(angle))])
        strip = kit.strip * size
        radius = max(1, int(strip * 0.15))
        source: list[np.ndarray] = []
        target: list[np.ndarray] = []
        indexes: list[int] = []
        for index in kit.told:
            others: list[np.ndarray] = []
            for other in neighbours[index]:
                colour = _median(lab, points[other], radius)
                gap = _median(lab, (points[index] + points[other]) / 2.0, 1)
                others.extend(c for c in (colour, gap) if c is not None)
            centre = _strip_centre(lab, points[index], strip, along, others)
            if centre is None:
                continue
            if not STRIP_FIT[0] <= centre[1] <= STRIP_FIT[1]:
                continue
            if not STRIP_FIT[0] <= centre[2] <= STRIP_TALL:
                continue
            if np.hypot(*(centre[0] - points[index])) > 0.8 * strip:
                continue
            source.append(kit.points[index])
            target.append(centre[0])
            indexes.append(index)
        if len(source) < 4:
            break
        strips_found = len(source)
        for index in kit.tubes:
            middle = _tube_centre(lab, points[index], strip, along)
            if middle is not None:
                source.append(kit.points[index])
                target.append(middle)
        # The strips found pull the fit; the rest of the kit holds it
        # stiff, as a turn and a size of the whole, so that a few strips on
        # one side cannot bend the other.
        _, _, mirrored = turn_of(matrix, kit.points.mean(axis=0))
        stiff = fit_similarity(source, target, not mirrored)
        if stiff is None:
            break
        every = [*source, *kit.points]
        placed = [*target, *apply(stiff, kit.points)]
        weights = (
            [1.0] * strips_found
            + [TUBE_WEIGHT] * (len(source) - strips_found)
            + [STIFFNESS] * len(kit.points)
        )
        fitted = None
        if step >= 2 and strips_found >= 6:
            fitted = fit_homography(every, placed, weights)
            if fitted is not None:
                # A kit is never seen so tilted that one end is much
                # larger than the other.
                sizes = [turn_of(fitted, corner)[1] for corner in kit.points]
                if min(sizes) <= 0.0 or max(sizes) / min(sizes) > 1.0 + MAX_PERSPECTIVE:
                    fitted = None
        if fitted is None:
            fitted = fit_affine(every, placed, weights)
        if fitted is None:
            break
        matrix = fitted
        found = indexes
        gaps = np.hypot(
            *(apply(matrix, source[:strips_found]) - np.array(target[:strips_found])).T
        )
        error = float(gaps.max()) / strip
    return matrix, found, error


def _steadiest(
    lab: np.ndarray, centre: np.ndarray, offsets: np.ndarray, radius: int
) -> np.ndarray:
    """The most even place around a point, close to it: away from printed
    text, reflections, bubbles and edges."""
    best, best_cost = centre, None
    base_chroma = None
    for offset in offsets:
        point = centre + offset
        x, y = round(float(point[0])), round(float(point[1]))
        if not (
            radius <= x < lab.shape[1] - radius and radius <= y < lab.shape[0] - radius
        ):
            continue
        window = lab[y - radius : y + radius + 1, x - radius : x + radius + 1]
        pixels = window.reshape(-1, 3)
        spread = float(np.sqrt(pixels.var(axis=0).sum()))
        colour = np.median(pixels, axis=0)
        chroma = math.hypot(colour[1], colour[2])
        if base_chroma is None:
            base_chroma = chroma
        # Paler than the centre: the air of a tube, a reflection, the gap.
        cost = spread + max(base_chroma - chroma, 0.0) + 0.5 * float(np.hypot(*offset))
        # Only for a place that is clearly more even than the centre.
        if best_cost is None or cost < 0.75 * best_cost:
            best, best_cost = point, cost
    return best


def _exact_points(
    lab: np.ndarray, kit: _Kit, matrix: np.ndarray, points: np.ndarray, strip: float
) -> np.ndarray:
    """Each mark moved to the best place to read near it."""
    if strip < SURE_STRIP:
        return points  # too few pixels to choose between
    angle, _, _ = turn_of(matrix, kit.points.mean(axis=0))
    along = np.array([math.cos(math.radians(angle)), math.sin(math.radians(angle))])
    across = np.array([-along[1], along[0]])
    moved = points.copy()
    radius = max(1, int(strip * 0.2))
    shifts = (-0.1, 0.0, 0.1)
    grid = np.array(
        [(0.0, 0.0)]
        + [
            tuple(strip * (a * along + b * across))
            for a in shifts
            for b in shifts
            if a or b
        ]
    )
    line = np.array(
        [(0.0, 0.0)] + [tuple(strip * a * along) for a in (-0.3, 0.3, -0.6, 0.6)]
    )
    for index in range(len(points)):
        offsets = line if index in kit.tubes else grid
        moved[index] = _steadiest(lab, points[index], offsets, radius)
    return moved


def _check(
    lab: np.ndarray,
    kit: _Kit,
    points: np.ndarray,
    strip: float,
    found: list[int],
    error: float,
) -> tuple[str, list[int]]:
    """The strict check of a refined candidate: how far it can be trusted
    and which marks are doubtful."""
    radius = max(1, int(strip * 0.18))
    colours = [_median(lab, point, radius) for point in points]
    if any(colour is None for colour in colours):
        return CONFIDENCE_LOW, []
    chroma = [math.hypot(c[1], c[2]) for c in colours]  # type: ignore[index]
    hue = [math.degrees(math.atan2(c[2], c[1])) % 360.0 for c in colours]  # type: ignore[index]
    wrong = [
        index
        for index in kit.told
        if chroma[index] <= MIN_CHROMA
        or _hue_gap(hue[index], kit.hues[index]) >= HUE_TOLERANCE
    ]
    doubtful = sorted(set(wrong) | (set(kit.told) - set(found)))
    pale = 0
    for first, second in kit.gaps:
        gap = _gap_chroma(
            lab, (points[first] + points[second]) / 2.0, max(1, radius // 2)
        )
        if gap is not None and gap < PALE:
            pale += 1
    deepening = all(
        chroma[strips[-1]] > chroma[strips[-2]] > chroma[strips[0]] - 2.0
        for strips in kit.deepening
    )
    # One step past the deep end of a scale that deepens there is no deeper
    # strip: if there is one, the marks are a strip short of their place.
    for strips in kit.deepening:
        end, inner = strips[-1], strips[-2]
        wanted = kit.hues[end]
        past = _median(lab, 2.0 * points[end] - points[inner], radius)
        if past is None or wanted is None:
            continue
        depth = math.hypot(past[1], past[2])
        tone = math.degrees(math.atan2(past[2], past[1])) % 360.0
        if depth > chroma[end] and _hue_gap(tone, wanted) < HUE_TOLERANCE:
            return CONFIDENCE_LOW, doubtful
    hue_tube = kit.hue_tube is None or chroma[kit.hue_tube] > PALE
    anchors_found = sum(1 for index in kit.anchors if index in found)
    off_anchor = [i for i in found if i not in kit.anchors]
    # What every kit must show, whatever else is wrong.
    if (
        len(wrong) > max(1, len(kit.told) // 3)
        or anchors_found < 2
        or not off_anchor
        or len(found) < 4
        or error > MEDIUM_ERROR
        or not hue_tube
        or pale < len(kit.gaps) - 2
    ):
        return CONFIDENCE_LOW, doubtful
    if (
        not doubtful
        and error <= HIGH_ERROR
        and deepening
        and pale >= len(kit.gaps) - 1
        and all(chroma[index] > MIN_CHROMA for index in kit.tubes)
    ):
        return CONFIDENCE_HIGH, doubtful
    return CONFIDENCE_MEDIUM, doubtful


def locate(image: np.ndarray, profile: Profile, geometry: Geometry) -> dict[str, Any]:
    """Find the kit in a photo.

    Returns ``confidence`` (``high``, ``medium`` or ``low``), the
    ``positions`` of the marks as fractions of the photo (None with a low
    confidence), the ``angle`` of the pH scale on the photo (degrees, from
    its lowest strip to its highest, y down), the width of a strip in
    pixels (``strip_px``), the marks that should be looked at
    (``doubtful``) and, when something is wrong and it can be told, the
    ``reason``.
    """
    nothing: dict[str, Any] = {
        "confidence": CONFIDENCE_LOW,
        "positions": None,
        "angle": None,
        "strip_px": None,
        "mirrored": False,
        "doubtful": [],
        "reason": REASON_NO_KIT,
    }
    small, factor = _reduce(image)
    height, width = small.shape[0], small.shape[1]
    if height < 16 or width < 16:
        return nothing
    gains, _, _ = white_balance(
        np.clip(small, 0, 255).astype(np.uint8), (0, width, 0, height)
    )
    lab = linear_to_lab(np.clip(srgb_to_linear(small) * gains, 0.0, 1.0))
    kit = _Kit(profile, geometry)
    chroma = np.hypot(lab[..., 1], lab[..., 2])
    hue = np.degrees(np.arctan2(lab[..., 2], lab[..., 1])) % 360.0
    mask = (
        (chroma > ANCHOR_CHROMA)
        & ((hue > ANCHOR_HUES[0]) | (hue < ANCHOR_HUES[1]))
        & (lab[..., 0] > 20.0)
        & (small.min(axis=2) < BURNT)
    )
    blobs = _blobs(mask)
    if not blobs:
        return nothing
    # A light smoothing, for the quick score from single pixels.
    smooth = lab.copy()
    smooth[1:-1, 1:-1] = (
        lab[1:-1, 1:-1] * 2.0
        + lab[:-2, 1:-1]
        + lab[2:, 1:-1]
        + lab[1:-1, :-2]
        + lab[1:-1, 2:]
    ) / 6.0

    order = {CONFIDENCE_HIGH: 2, CONFIDENCE_MEDIUM: 1, CONFIDENCE_LOW: 0}
    best: tuple[tuple[int, float], dict[str, Any]] | None = None
    for score, start, mirrored in _candidates(lab, smooth, kit, blobs):
        # A small kit is refined on the pixels of the photo itself, around
        # where it was found; a large one at the working size.
        detail, start, zoom, shift = _detail(image, gains, lab, factor, kit, start)
        height, width = detail.shape[0], detail.shape[1]
        matrix, found, error = _refine(detail, kit, start)
        points = apply(matrix, kit.points)
        angle, size, _ = turn_of(matrix, kit.points.mean(axis=0))
        strip = kit.strip * size
        full = points * zoom + shift
        margin = 0.5 * strip * zoom
        cut = bool(
            (full[:, 0] < margin).any()
            or (full[:, 1] < margin).any()
            or (full[:, 0] > image.shape[1] - 1 - margin).any()
            or (full[:, 1] > image.shape[0] - 1 - margin).any()
        )
        if cut:
            confidence, doubtful = CONFIDENCE_LOW, []
        else:
            confidence, doubtful = _check(detail, kit, points, strip, found, error)
        reason = None
        enough = score >= 0.4 * len(kit.told)
        if confidence == CONFIDENCE_LOW:
            # Enough of a kit to say what is wrong with it.
            reason = (
                REASON_CUT
                if cut and enough
                else REASON_COVERED
                if len(found) >= 4 and score >= 0.6 * len(kit.told)
                else REASON_NO_KIT
            )
        elif mirrored:
            confidence, reason = CONFIDENCE_MEDIUM, REASON_MIRRORED
        elif confidence == CONFIDENCE_MEDIUM and doubtful:
            reason = REASON_COVERED
        if confidence == CONFIDENCE_HIGH and strip * zoom < SURE_STRIP:
            # Too few pixels to be sure of every mark: they are looked at.
            confidence = CONFIDENCE_MEDIUM
        # A candidate that failed is ranked by what it showed at first: it
        # is only kept to say what is wrong.
        rank = (
            order[confidence],
            score
            if confidence == CONFIDENCE_LOW
            else _score(detail, kit, points, strip) - error,
        )
        if best is not None and rank <= best[0]:
            continue
        answer: dict[str, Any] = {
            "confidence": confidence,
            "positions": None,
            "angle": round(angle, 1),
            "strip_px": round(strip * zoom, 1),
            "mirrored": mirrored,
            "doubtful": [kit.keys[index] for index in doubtful],
            "reason": reason,
            "error": round(error, 2),
        }
        if confidence != CONFIDENCE_LOW:
            exact = _exact_points(detail, kit, matrix, points, strip)
            answer["positions"] = _positions(profile, exact * zoom + shift, image.shape)
        else:
            answer["angle"] = answer["strip_px"] = None
        best = (rank, answer)
    return nothing if best is None else best[1]


def _detail(
    image: np.ndarray,
    gains: np.ndarray,
    lab: np.ndarray,
    factor: int,
    kit: _Kit,
    matrix: np.ndarray,
) -> tuple[np.ndarray, np.ndarray, float, np.ndarray]:
    """The picture a candidate is refined on, the candidate laid on it and
    how its pixels map to those of the photo (a size and a shift)."""
    centre = (factor - 1) / 2.0
    _, size, _ = turn_of(matrix, kit.points.mean(axis=0))
    if factor == 1 or kit.strip * size >= DETAIL_STRIP:
        return lab, matrix, float(factor), np.array([centre, centre])
    points = apply(matrix, kit.points) * factor + centre
    reach = 3.0 * kit.strip * size * factor
    x0 = max(int(points[:, 0].min() - reach), 0)
    y0 = max(int(points[:, 1].min() - reach), 0)
    x1 = min(int(points[:, 0].max() + reach) + 1, image.shape[1])
    y1 = min(int(points[:, 1].max() + reach) + 1, image.shape[0])
    if x1 - x0 < 16 or y1 - y0 < 16:
        return lab, matrix, float(factor), np.array([centre, centre])
    crop = image[y0:y1, x0:x1]
    fine = linear_to_lab(np.clip(srgb_to_linear(crop) * gains, 0.0, 1.0))
    onto = np.array(
        [[factor, 0.0, centre - x0], [0.0, factor, centre - y0], [0.0, 0.0, 1.0]]
    )
    return fine, onto @ matrix, 1.0, np.array([float(x0), float(y0)])


def _positions(
    profile: Profile, points: np.ndarray, shape: tuple[int, ...]
) -> dict[str, Any]:
    width, height = shape[1], shape[0]

    def fraction(point: np.ndarray) -> list[float]:
        return [
            round(min(max(float(point[0]) / (width - 1), 0.0), 1.0), 4),
            round(min(max(float(point[1]) / (height - 1), 0.0), 1.0), 4),
        ]

    positions: dict[str, Any] = {}
    row = 0
    for tube in profile.tubes:
        count = len(tube.scale)
        positions[tube.key] = {
            "tube": fraction(points[row]),
            "strips": [fraction(point) for point in points[row + 1 : row + 1 + count]],
        }
        row += 1 + count
    return positions
