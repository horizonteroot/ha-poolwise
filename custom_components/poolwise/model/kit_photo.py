"""Reading a two-tube comparator kit from a photo, by colorimetry.

Only numpy; no Home Assistant.

A comparator kit has two tubes of pool water with a reagent in each and,
printed next to each tube, the strips of colour of its scale: free chlorine
(OTO turns it yellow, DPD pink) and pH (phenol red goes from yellow to
magenta). Telling by eye which strip a tube matches is hard; a photo that
shows the tube and its strips in the same light can be measured.

The photo is read where the marks say the tubes and the strips are (their
centres, as fractions of the width and the height). The marks come from the
user or from ``kit_locate``; either way the zones that are read take their
size and their direction from the marks themselves, so the kit may be held
any way round and at any distance:

1. the light is balanced with the white of the kit and its background, when
   there is enough of it around the marks;
2. each zone gives one colour, the median in CIELAB of its pixels without
   the dark ones (printed text, edges) and the burnt ones (reflections). A
   strip is read over a part of its own width; a tube along its own axis,
   which is that of its scale;
3. the tube is compared with every strip (CIEDE2000) and its value is
   interpolated between two strips, along what changes with the value: the
   hue for phenol red, the yellow (b*) for OTO, the red (a*) for DPD;
4. the photo is judged: its exposure, a shadow across the kit, the
   reflections on each zone, strips too small or too blurred to read,
   strips that cannot be told apart and a tube that matches no part of its
   scale. Each tube is judged by itself: a doubt about one of them is not a
   doubt about the other.

The liquid of a tube is often deeper in colour than the ink of the strips.
For phenol red that changes nothing, because the hue is what is read: a
tube is only refused for a hue that is off the scale or for too little
colour to have one. For OTO and DPD it matters: a tube deeper than the last
strip is either above the scale or simply deeper than the print. Unless
the hue of the last strips can tell and says the top of the scale too, the
reading is then open at the top ("1.5 ppm or more") and is doubtful, never
a sure top of the scale and never a range with a cap.

A chlorine tube never gets a value it cannot stand for. With much more
chlorine than its scale has, OTO turns from yellow to amber, to orange and
to brown: a tube whose hue has left the hues of the strips that way is
above the scale ("more than 3.0 ppm"), whatever its depth says and even
when the hues of the last strips cannot tell them apart. So is a tube well
past the last strip along the scale. Neither has a value, and the pH read
with them is doubtful, because phenol red reads false with that much
chlorine. A chlorine tube whose colour is not on its scale at all has no
value either: the strip that looks most like it is never proposed.

Three things are warned of: a chlorine reading at the top of the scale or
above it (phenol red reads false with much chlorine), a chlorine that may
be above its scale, and a chlorine tube whose colour changes from top to
bottom (the reagent is not mixed: shake it).
"""

from __future__ import annotations

from dataclasses import dataclass, replace
import itertools
import math
import re
from typing import Any

import numpy as np

TUBE_FREE_CHLORINE = "free_chlorine"
TUBE_PH = "ph"

METRIC_HUE = "hue"
METRIC_B = "b"
METRIC_A = "a"

PROFILE_OTO = "oto_phenol_red"
PROFILE_DPD = "dpd_phenol_red"

# Above this much free chlorine phenol red starts to read false.
HIGH_CHLORINE = 3.0

# The zones, as shares of the spacing between the strips of a scale: half
# the side of the zone of a strip, and half the length and half the width of
# the zone of a tube, which runs along the tube.
STRIP_ZONE = 0.22
TUBE_LENGTH = 0.6
TUBE_WIDTH = 0.18
# Width of a strip over the spacing of its scale.
STRIP_SHARE = 0.79
# A strip narrower than this many pixels cannot be read: get closer.
MIN_STRIP_PX = 22.0
# An edge wider than this share of a strip: the photo is blurred.
MAX_BLUR = 0.2

DARK_L = 22.0  # darker than this: printed text, an edge
BURNT = 243  # every channel at or above this: a reflection
MIN_KEPT = 0.3  # share of a zone that must be left to read it
CLOSE = 10.0  # CIELAB distance from the median for a pixel to count
MAX_GLARE = 0.3  # share of a zone that may be burnt
MAX_RESIDUAL = 12.0  # CIEDE2000 from the tube to its place on the scale
MIN_STRIP_STEP = 1.5  # CIEDE2000 between neighbouring strips
MAX_GRADIENT = 6.0  # CIEDE2000 between the two ends of a tube
MIN_TONE_CHROMA = 8.0  # a tube with less colour than this has no hue to read
HUE_PAST = 45.0  # degrees past an end of a hue scale: not on the scale at all
MIN_HUE_STEP = 5.0  # degrees between two strips for their hue to tell a value
ORANGE_TURN = 10.0  # degrees of hue from the strips towards red: OTO above its scale
ORANGE_REACH = 75.0  # further round than this it is no orange and no brown
ORANGE_CHROMA = 16.0  # a tube with less colour than this is not told so by its hue
AS_DEEP = 1.1  # of the last step: as deep as the last strip, no deeper
HUE_AGREES = 0.75  # of the last step: the hue says the top of the scale too
OFF_SCALE = 0.35  # how far past the last strip, in steps of the scale
DARK_WHITE = 0.18  # luminance of the white of a photo that is too dark
MAX_BURNT_SHARE = 0.25  # of the kit, in a photo that is overexposed
WHITE_SHARE = 0.08  # of the kit that must be white to balance the light
OFF_LINE = 25.0  # CIELAB distance from the line of the scale to be past its end
READING_DOUBT = 0.15  # of a step of the scale, however good the photo
SHADOW_REACH = 0.9  # the white is looked for this far, in spacings of the scale
SHADOW_WHITE = 0.15  # share of that surround that must be white
SHADOW_RATIO = 0.5  # darkest white over brightest: under this, a shadow
SHADOW_MARKS = 4  # strips with white around them needed to tell

ISSUE_DARK = "dark"
ISSUE_OVEREXPOSED = "overexposed"
ISSUE_SHADOW = "shadow"
ISSUE_GLARE = "glare"
ISSUE_NO_MATCH = "no_match"
ISSUE_STRIPS = "strips"
ISSUE_ZONE = "zone"
ISSUE_OFF_SCALE = "off_scale"
ISSUE_SMALL = "small"
ISSUE_BLURRED = "blurred"
ISSUE_RANGE = "range"
ISSUE_HIGH_CHLORINE = "high_chlorine"  # of the pH, for the chlorine next to it

WARNING_HIGH_CHLORINE = "high_chlorine"
WARNING_SHAKE = "shake_tube"
WARNING_ABOVE = "above_scale"
WARNING_BELOW = "below_scale"
WARNING_NO_WHITE = "no_white"
WARNING_MAYBE_HIGH = "maybe_high_chlorine"
WARNING_DILUTE = "dilute"

# Said once, without the name of a tube.
_WARNINGS_OF_THE_KIT = (
    WARNING_HIGH_CHLORINE,
    WARNING_SHAKE,
    WARNING_MAYBE_HIGH,
    WARNING_DILUTE,
)

QUALITY_GOOD = "good"
QUALITY_POOR = "poor"


@dataclass(frozen=True)
class Tube:
    """One tube of a kit: what it measures and the scale printed next to it."""

    key: str
    scale: tuple[float, ...]
    metric: str  # what changes with the value along the scale
    floor: float  # the doubt of a reading is never less than this


@dataclass(frozen=True)
class Profile:
    """A kind of kit."""

    key: str
    tubes: tuple[Tube, ...]

    def tube(self, key: str) -> Tube:
        """One of its tubes."""
        return next(tube for tube in self.tubes if tube.key == key)

    def as_dict(self) -> dict[str, Any]:
        """For the card: the tubes with their scales."""
        return {
            "key": self.key,
            "tubes": [
                {"key": tube.key, "scale": list(tube.scale)} for tube in self.tubes
            ],
        }


_PHENOL_RED = Tube(TUBE_PH, (6.8, 7.2, 7.6, 7.8, 8.2), METRIC_HUE, 0.1)

# A new kind of kit is one more entry here: its tubes, the scale printed on
# it and what changes along each scale.
PROFILES: dict[str, Profile] = {
    PROFILE_OTO: Profile(
        PROFILE_OTO,
        (
            Tube(TUBE_FREE_CHLORINE, (0.3, 0.5, 1.0, 1.5, 3.0), METRIC_B, 0.1),
            _PHENOL_RED,
        ),
    ),
    PROFILE_DPD: Profile(
        PROFILE_DPD,
        (
            Tube(TUBE_FREE_CHLORINE, (0.5, 1.0, 1.5, 2.0, 3.0), METRIC_A, 0.1),
            _PHENOL_RED,
        ),
    ),
}


def parse_scale(text: str | None) -> tuple[float, ...] | None:
    """The values of a scale written as text ("0.3, 0.5, 1.0" or "0,3 0,5 1").

    None for an empty text. Raises ValueError unless there are at least two
    values and they go up.
    """
    if text is None or not str(text).strip():
        return None
    found = re.findall(r"\d+(?:[.,]\d+)?", str(text))
    values = tuple(float(item.replace(",", ".")) for item in found)
    if len(values) < 2 or any(b <= a for a, b in itertools.pairwise(values)):
        raise ValueError("a scale needs two or more values that go up")
    return values


def kit_profile(
    key: str | None,
    chlorine_scale: tuple[float, ...] | None = None,
    ph_scale: tuple[float, ...] | None = None,
) -> Profile:
    """A kind of kit, with the scales of the user where they are given."""
    base = PROFILES.get(key or PROFILE_OTO, PROFILES[PROFILE_OTO])
    scales = {TUBE_FREE_CHLORINE: chlorine_scale, TUBE_PH: ph_scale}
    return Profile(
        base.key,
        tuple(
            replace(tube, scale=scales[tube.key]) if scales.get(tube.key) else tube
            for tube in base.tubes
        ),
    )


# --- colour ------------------------------------------------------------------
_RGB_TO_XYZ = np.array(
    [
        [0.4124564, 0.3575761, 0.1804375],
        [0.2126729, 0.7151522, 0.0721750],
        [0.0193339, 0.1191920, 0.9503041],
    ]
)
_WHITE_D65 = np.array([0.95047, 1.0, 1.08883])


def srgb_to_linear(rgb: np.ndarray) -> np.ndarray:
    """sRGB values (0-255) as linear light (0-1)."""
    value = np.asarray(rgb, dtype=np.float64) / 255.0
    return np.where(value <= 0.04045, value / 12.92, ((value + 0.055) / 1.055) ** 2.4)


def linear_to_lab(linear: np.ndarray) -> np.ndarray:
    """Linear sRGB (0-1) as CIELAB with the D65 white."""
    xyz = np.asarray(linear, dtype=np.float64) @ _RGB_TO_XYZ.T / _WHITE_D65
    delta = 6.0 / 29.0
    f = np.where(xyz > delta**3, np.cbrt(xyz), xyz / (3 * delta**2) + 4.0 / 29.0)
    return np.stack(
        [
            116.0 * f[..., 1] - 16.0,
            500.0 * (f[..., 0] - f[..., 1]),
            200.0 * (f[..., 1] - f[..., 2]),
        ],
        axis=-1,
    )


def srgb_to_lab(rgb: Any) -> np.ndarray:
    """sRGB values (0-255) as CIELAB."""
    return linear_to_lab(srgb_to_linear(np.asarray(rgb)))


def hue_of(lab: Any) -> float:
    """Hue angle of a CIELAB colour, in degrees (0-360)."""
    return math.degrees(math.atan2(float(lab[2]), float(lab[1]))) % 360.0


def ciede2000(first: Any, second: Any) -> float:
    """Colour difference CIEDE2000 between two CIELAB colours."""
    l1, a1, b1 = (float(v) for v in first)
    l2, a2, b2 = (float(v) for v in second)
    c_mean = (math.hypot(a1, b1) + math.hypot(a2, b2)) / 2.0
    g = 0.5 * (1.0 - math.sqrt(c_mean**7 / (c_mean**7 + 25.0**7)))
    a1p, a2p = (1.0 + g) * a1, (1.0 + g) * a2
    c1p, c2p = math.hypot(a1p, b1), math.hypot(a2p, b2)
    h1p = math.degrees(math.atan2(b1, a1p)) % 360.0 if c1p else 0.0
    h2p = math.degrees(math.atan2(b2, a2p)) % 360.0 if c2p else 0.0
    dl = l2 - l1
    dc = c2p - c1p
    if c1p * c2p == 0.0:
        dh = 0.0
    else:
        dh = h2p - h1p
        if dh > 180.0:
            dh -= 360.0
        elif dh < -180.0:
            dh += 360.0
    dh_big = 2.0 * math.sqrt(c1p * c2p) * math.sin(math.radians(dh / 2.0))
    l_mean = (l1 + l2) / 2.0
    cp_mean = (c1p + c2p) / 2.0
    if c1p * c2p == 0.0:
        h_mean = h1p + h2p
    elif abs(h1p - h2p) <= 180.0:
        h_mean = (h1p + h2p) / 2.0
    elif h1p + h2p < 360.0:
        h_mean = (h1p + h2p + 360.0) / 2.0
    else:
        h_mean = (h1p + h2p - 360.0) / 2.0
    t = (
        1.0
        - 0.17 * math.cos(math.radians(h_mean - 30.0))
        + 0.24 * math.cos(math.radians(2.0 * h_mean))
        + 0.32 * math.cos(math.radians(3.0 * h_mean + 6.0))
        - 0.20 * math.cos(math.radians(4.0 * h_mean - 63.0))
    )
    s_l = 1.0 + 0.015 * (l_mean - 50.0) ** 2 / math.sqrt(20.0 + (l_mean - 50.0) ** 2)
    s_c = 1.0 + 0.045 * cp_mean
    s_h = 1.0 + 0.015 * cp_mean * t
    theta = 30.0 * math.exp(-(((h_mean - 275.0) / 25.0) ** 2))
    r_c = 2.0 * math.sqrt(cp_mean**7 / (cp_mean**7 + 25.0**7))
    r_t = -math.sin(math.radians(2.0 * theta)) * r_c
    return math.sqrt(
        (dl / s_l) ** 2
        + (dc / s_c) ** 2
        + (dh_big / s_h) ** 2
        + r_t * (dc / s_c) * (dh_big / s_h)
    )


# --- zones -------------------------------------------------------------------
@dataclass
class Zone:
    """The colour of one zone of the photo."""

    lab: np.ndarray | None  # None: nothing left to read
    glare: float  # share of the zone that is burnt
    kept: float  # share of the zone the colour comes from
    gradient: float = 0.0  # CIEDE2000 between its top and its bottom


def _box(
    shape: tuple[int, ...], centre: Any, half_w: float, half_h: float
) -> tuple[int, int, int, int]:
    height, width = shape[0], shape[1]
    x = float(centre[0]) * (width - 1)
    y = float(centre[1]) * (height - 1)
    return (
        max(math.floor(x - half_w), 0),
        min(math.ceil(x + half_w) + 1, width),
        max(math.floor(y - half_h), 0),
        min(math.ceil(y + half_h) + 1, height),
    )


def _colour(
    rgb: np.ndarray, gains: np.ndarray
) -> tuple[np.ndarray | None, float, float]:
    """Median CIELAB of some pixels without text and reflections."""
    pixels = rgb.reshape(-1, 3)
    if not len(pixels):
        return None, 0.0, 0.0
    burnt = pixels.min(axis=1) >= BURNT
    lab = linear_to_lab(np.clip(srgb_to_linear(pixels) * gains, 0.0, 1.0))
    keep = ~burnt & (lab[:, 0] >= DARK_L)
    kept = float(keep.mean())
    glare = float(burnt.mean())
    if kept < MIN_KEPT:
        return None, glare, kept
    # The median says what the zone is; the mean of the pixels close to it
    # says it finely, which a pale strip of a few pixels needs.
    middle = np.median(lab[keep], axis=0)
    close = lab[keep][np.linalg.norm(lab[keep] - middle, axis=1) <= CLOSE]
    if len(close) >= 4:
        middle = close.mean(axis=0)
    return middle, glare, kept


def read_zone(
    image: np.ndarray,
    centre: Any,
    axis: Any,
    half_along: float,
    half_across: float,
    gains: np.ndarray,
    ends: bool = False,
) -> Zone:
    """The colour of the zone around a mark.

    The zone is a rectangle that runs along ``axis`` (a unit vector, in
    pixels): ``half_along`` that way and ``half_across`` the other. With
    ``ends`` its two ends are compared too: a tube that changes along its
    length.
    """
    ax, ay = float(axis[0]), float(axis[1])
    reach_x = abs(ax) * half_along + abs(ay) * half_across
    reach_y = abs(ay) * half_along + abs(ax) * half_across
    x0, x1, y0, y1 = _box(image.shape, centre, reach_x, reach_y)
    if x1 <= x0 or y1 <= y0:
        return Zone(None, 0.0, 0.0)
    cx = float(centre[0]) * (image.shape[1] - 1)
    cy = float(centre[1]) * (image.shape[0] - 1)
    ys, xs = np.mgrid[y0:y1, x0:x1]
    along = (xs - cx) * ax + (ys - cy) * ay
    across = (ys - cy) * ax - (xs - cx) * ay
    inside = (np.abs(along) <= half_along + 0.5) & (np.abs(across) <= half_across + 0.5)
    patch = image[y0:y1, x0:x1]
    lab, glare, kept = _colour(patch[inside], gains)
    zone = Zone(lab, glare, kept)
    if ends and lab is not None:
        first = inside & (along < -half_along / 3.0)
        last = inside & (along > half_along / 3.0)
        if first.sum() >= 4 and last.sum() >= 4:
            start, _, _ = _colour(patch[first], gains)
            finish, _, _ = _colour(patch[last], gains)
            if start is not None and finish is not None:
                zone.gradient = ciede2000(start, finish)
    return zone


def white_balance(
    image: np.ndarray, box: tuple[int, int, int, int]
) -> tuple[np.ndarray, float | None, float]:
    """Gains that make the white of the kit neutral.

    Returns the gains of the three channels (linear light), the luminance of
    that white (None when there is not enough of it: no correction) and the
    share of the kit that is burnt.
    """
    x0, x1, y0, y1 = box
    pixels = image[y0:y1, x0:x1].reshape(-1, 3)
    if not len(pixels):
        return np.ones(3), None, 0.0
    step = max(len(pixels) // 200000, 1)
    pixels = pixels[::step]
    burnt = pixels.min(axis=1) >= BURNT
    burnt_share = float(burnt.mean())
    values = pixels.astype(np.float64)
    high = values.max(axis=1)
    low = values.min(axis=1)
    # White: bright and with little colour, even under a coloured light.
    bright_from = 0.5 * np.quantile(high, 0.95)
    pale = ~burnt & (high >= bright_from) & ((high - low) <= 0.35 * high)
    if pale.sum() < WHITE_SHARE * len(pixels):
        return np.ones(3), None, burnt_share
    brightness = values[pale].sum(axis=1)
    bright = values[pale][brightness >= np.quantile(brightness, 0.5)]
    white = np.median(srgb_to_linear(bright), axis=0)
    if white.min() <= 0.0:
        return np.ones(3), None, burnt_share
    luminance = float(white @ _RGB_TO_XYZ[1])
    return luminance / white, luminance, burnt_share


def white_around(image: np.ndarray, centre: Any, reach: float) -> float | None:
    """Luminance of the white of the kit around a mark; None with too
    little of it. It tells how much light falls there."""
    x0, x1, y0, y1 = _box(image.shape, centre, reach, reach)
    values = image[y0:y1, x0:x1].reshape(-1, 3).astype(np.float64)
    if not len(values):
        return None
    high = values.max(axis=1)
    low = values.min(axis=1)
    pale = (low < BURNT) & (high >= 50.0) & ((high - low) <= 0.25 * high)
    if pale.sum() < SHADOW_WHITE * len(values):
        return None
    light = srgb_to_linear(values[pale]) @ _RGB_TO_XYZ[1]
    return float(np.quantile(light, 0.75))


def shadowed(whites: list[float | None]) -> bool:
    """Whether the light is uneven across the strips: a shadow on part of
    the kit changes the colours it falls on and not the others."""
    found = [white for white in whites if white is not None and white > 0.0]
    if len(found) < SHADOW_MARKS:
        return False
    return min(found) / max(found) < SHADOW_RATIO


def blur_of(image: np.ndarray, box: tuple[int, int, int, int]) -> float | None:
    """How many pixels the sharpest edges of a part of the photo take.

    The steepest changes of brightness over the range of brightness there:
    about 2 for a sharp photo, more the more it is blurred. None when there
    is nothing to judge it by.
    """
    x0, x1, y0, y1 = box
    patch = image[y0:y1, x0:x1].astype(np.float64)
    if patch.shape[0] < 8 or patch.shape[1] < 8:
        return None
    light = patch @ np.array([0.2126, 0.7152, 0.0722])
    low, high = np.quantile(light, (0.02, 0.98))
    if high - low < 20.0:
        return None
    steps = np.concatenate(
        [np.abs(np.diff(light, axis=0)).ravel(), np.abs(np.diff(light, axis=1)).ravel()]
    )
    # The sharpest edges, however few of them the photo has.
    count = min(max(20, len(steps) // 2000), len(steps))
    steepest = float(np.partition(steps, -count)[-count])
    if steepest <= 0.0:
        return None
    return float(high - low) / steepest


def lab_to_hex(lab: Any) -> str:
    """A CIELAB colour as the sRGB colour a browser draws ("#rrggbb")."""
    light, a, b = (float(v) for v in lab)
    fy = (light + 16.0) / 116.0
    f = np.array([fy + a / 500.0, fy, fy - b / 200.0])
    delta = 6.0 / 29.0
    xyz = np.where(f > delta, f**3, 3 * delta**2 * (f - 4.0 / 29.0)) * _WHITE_D65
    linear = np.clip(np.linalg.solve(_RGB_TO_XYZ, xyz), 0.0, 1.0)
    srgb = np.where(
        linear <= 0.0031308, linear * 12.92, 1.055 * linear ** (1 / 2.4) - 0.055
    )
    return "#" + "".join(f"{round(float(v) * 255):02x}" for v in srgb)


# --- reading -----------------------------------------------------------------
def _metric(lab: np.ndarray, metric: str) -> float:
    if metric == METRIC_HUE:
        return hue_of(lab)
    return float(lab[1] if metric == METRIC_A else lab[2])


def _unwrap(hues: list[float]) -> list[float]:
    """Hues of a scale as a line: no jump of a whole turn between neighbours."""
    line = [hues[0]]
    for hue in hues[1:]:
        previous = line[-1]
        line.append(previous + ((hue - previous + 180.0) % 360.0 - 180.0))
    return line


def _along(lab: np.ndarray, start: np.ndarray, end: np.ndarray) -> float:
    """Where a colour falls on the line between two strips (0 to 1 between them)."""
    line = end - start
    length = float(line @ line)
    return float((lab - start) @ line) / length if length else 0.0


def _chroma(lab: np.ndarray) -> float:
    return math.hypot(float(lab[1]), float(lab[2]))


def _toned(sample: np.ndarray, point: np.ndarray) -> np.ndarray:
    """A colour with its own hue and the lightness and the depth of another:
    what is left to compare is the hue alone."""
    depth = _chroma(sample)
    if depth <= 0.0:
        return np.array([point[0], 0.0, 0.0])
    scale = _chroma(point) / depth
    return np.array([point[0], sample[1] * scale, sample[2] * scale])


def _hue_cue(sample: np.ndarray, labs: list[np.ndarray]) -> float | None:
    """Where the hue of a tube falls between the last two strips of a scale
    read by its depth (0: the one before the last; 1: the last). None when
    the hue of those strips does not tell them apart."""
    if _chroma(sample) < MIN_TONE_CHROMA:
        return None
    if min(_chroma(labs[-2]), _chroma(labs[-1])) < MIN_TONE_CHROMA:
        return None
    before, last = hue_of(labs[-2]), hue_of(labs[-1])
    span = (last - before + 180.0) % 360.0 - 180.0
    if abs(span) < MIN_HUE_STEP:
        return None
    return ((hue_of(sample) - before + 180.0) % 360.0 - 180.0) / span


def _turned_orange(sample: np.ndarray, labs: list[np.ndarray]) -> bool:
    """Whether a tube of OTO has left the yellow of its scale towards orange.

    With more chlorine than the scale has, OTO goes from yellow to amber,
    to orange and to brown: its hue turns towards red, past the hue of the
    last strip and of every other strip that has one, and no further than
    red itself (a green, a blue or a pink liquid is not OTO at all). That is
    told without the hues of the last two strips having to tell them apart,
    and whatever the depth of the liquid is.
    """
    if _chroma(sample) < ORANGE_CHROMA or _chroma(labs[-1]) < MIN_TONE_CHROMA:
        return False
    last = hue_of(labs[-1])

    def turn(lab: np.ndarray) -> float:
        # Degrees from the last strip towards red.
        return (last - hue_of(lab) + 180.0) % 360.0 - 180.0

    reddest = max(turn(lab) for lab in labs if _chroma(lab) >= MIN_TONE_CHROMA)
    return turn(sample) - reddest > ORANGE_TURN and turn(sample) <= ORANGE_REACH


def _no_value(result: dict[str, Any]) -> None:
    """A reading with nothing to propose: no value and no strip like it."""
    result["value"] = None
    result["uncertainty"] = None
    result.pop("nearest", None)
    result.pop("between", None)


def read_tube(tube: Tube, sample: Zone, strips: list[Zone]) -> dict[str, Any]:
    """The value of a tube from its colour and those of its strips.

    A tube read by its depth (the chlorine) may have no value: ``above``
    is then the last strip of a scale it is above ("more than 3.0"), or
    ``range`` the strip it is at least at, with no upper end ("1.5 or
    more"); a colour that is not on the scale has neither.
    """
    result: dict[str, Any] = {
        "value": None,
        "uncertainty": None,
        "issues": [],
        "warnings": [],
        "glare": round(sample.glare, 3),
    }
    issues: list[str] = result["issues"]
    if sample.glare > MAX_GLARE or any(strip.glare > MAX_GLARE for strip in strips):
        issues.append(ISSUE_GLARE)
    if sample.lab is None or any(strip.lab is None for strip in strips):
        if ISSUE_GLARE not in issues:
            issues.append(ISSUE_ZONE)
        return result
    labs = [strip.lab for strip in strips]
    result["colour"] = lab_to_hex(sample.lab)
    result["strips"] = [lab_to_hex(lab) for lab in labs]
    count = len(labs)
    by_hue = tube.metric == METRIC_HUE
    steps = [ciede2000(labs[i], labs[i + 1]) for i in range(count - 1)]
    metrics = [_metric(lab, tube.metric) for lab in labs]
    value_metric = _metric(sample.lab, tube.metric)
    distances = [ciede2000(sample.lab, lab) for lab in labs]
    nearest = int(np.argmin(distances))
    if by_hue:
        metrics = _unwrap(metrics)
        # The strip closest in hue: the depth of the liquid does not count.
        gaps = [abs((value_metric - m + 180.0) % 360.0 - 180.0) for m in metrics]
        nearest = int(np.argmin(gaps))
        anchor = metrics[nearest]
        value_metric = anchor + ((value_metric - anchor + 180.0) % 360.0 - 180.0)
    changes = [b - a for a, b in itertools.pairwise(metrics)]
    direction = 1.0 if sum(changes) >= 0 else -1.0
    backwards = sum(1 for change in changes if change * direction <= 0)
    if min(steps) < MIN_STRIP_STEP or backwards > 1:
        # Strips that look alike or out of order: the marks are not on them.
        issues.append(ISSUE_STRIPS)
        return result

    best: tuple[float, float, float, int, float] | None = None
    for low in (nearest - 1, nearest):
        if low < 0 or low + 1 >= count:
            continue
        span = metrics[low + 1] - metrics[low]
        share = 0.5 if abs(span) < 1e-6 else (value_metric - metrics[low]) / span
        placed = min(max(share, 0.0), 1.0)
        point = labs[low] + placed * (labs[low + 1] - labs[low])
        residual = ciede2000(sample.lab, point)
        # For a hue the depth and the lightness are left out of the fit,
        # and the two strips the hue falls between are the ones to use.
        fit = ciede2000(_toned(sample.lab, point), point) if by_hue else residual
        outside = max(-share, share - 1.0, 0.0) if by_hue else 0.0
        if best is None or (outside, fit) < best[:2]:
            best = (outside, fit, residual, low, share)
    assert best is not None
    _, fit, residual, low, share = best
    placed = min(max(share, 0.0), 1.0)
    scale = tube.scale
    step = scale[low + 1] - scale[low]
    value = scale[low] + placed * step
    doubt = math.hypot(
        READING_DOUBT * step, 0.5 * step * residual / max(steps[low], 1e-6)
    )
    shown = value_metric % 360.0 if by_hue else value_metric
    result.update(
        {
            "value": round(value, 2),
            "uncertainty": round(min(max(doubt, tube.floor), step), 2),
            "nearest": scale[nearest],
            "between": [scale[low], scale[low + 1]],
            "delta_e": round(distances[nearest], 1),
            "residual": round(residual, 1),
            "metric": round(shown, 1),
        }
    )
    top = nearest == count - 1 and low == count - 2
    bottom = nearest == 0 and low == 0
    if by_hue:
        # Past an end of the scale by its hue. Far past it, or with too
        # little colour to have a hue, the tube is not on the scale at all.
        span = abs(metrics[low + 1] - metrics[low])
        beyond = max(share - 1.0, -share, 0.0) * span
        if _chroma(sample.lab) < MIN_TONE_CHROMA or beyond > HUE_PAST:
            issues.append(ISSUE_NO_MATCH)
        elif top and share > 1.0 + OFF_SCALE:
            result["value"] = scale[-1]
            result["warnings"].append(WARNING_ABOVE)
            issues.append(ISSUE_OFF_SCALE)
        elif bottom and share < -OFF_SCALE:
            result["value"] = scale[0]
            result["warnings"].append(WARNING_BELOW)
            issues.append(ISSUE_OFF_SCALE)
        elif fit > MAX_RESIDUAL:
            issues.append(ISSUE_NO_MATCH)
        return result
    # Past an end of the scale the tube is not on it: deeper than the last
    # strip or paler than the first, along the line the scale itself draws.
    past = _along(sample.lab, labs[low], labs[low + 1])
    on_line = labs[low] + past * (labs[low + 1] - labs[low])
    if float(np.linalg.norm(sample.lab - on_line)) > OFF_LINE:
        past = 0.5  # nowhere near the scale: not past its end, just not on it
    above = tube.metric == METRIC_B and _turned_orange(sample.lab, labs)
    if not above and top and share > AS_DEEP:
        # Deeper than the last strip, in the hue of the scale. A liquid
        # deeper than the ink reads so with less in it: unless the hue can
        # tell, and says the top of the scale too, the value is somewhere
        # from the strip before the last one upwards. The last strip is
        # not a cap: the tube may be above the scale as well.
        hue = _hue_cue(sample.lab, labs)
        if hue is None or hue < HUE_AGREES:
            _no_value(result)
            result["range"] = [scale[-2], None]
            issues.append(ISSUE_RANGE)
            return result
    if above or (top and past > 1.0 + OFF_SCALE):
        # Above the scale: more than its last strip, and no value.
        _no_value(result)
        result["above"] = scale[-1]
        result["warnings"].append(WARNING_ABOVE)
        issues.append(ISSUE_OFF_SCALE)
    elif bottom and past < -OFF_SCALE:
        result["value"] = scale[0]
        result["warnings"].append(WARNING_BELOW)
        issues.append(ISSUE_OFF_SCALE)
    elif residual > MAX_RESIDUAL:
        # Not a colour of the scale: the strip most like it is not a value.
        _no_value(result)
        issues.append(ISSUE_NO_MATCH)
    return result


def _scale_frame(
    where: dict[str, Any], width: int, height: int
) -> tuple[np.ndarray, float]:
    """The direction of a scale on the photo (a unit vector, in pixels) and
    the spacing of its strips, from its marks."""
    strips = np.array(where["strips"], dtype=np.float64) * (width - 1, height - 1)
    line = strips[-1] - strips[0]
    length = float(np.hypot(*line))
    if length < 1e-6:
        return np.array([0.0, 1.0]), 0.0
    gaps = np.hypot(*np.diff(strips, axis=0).T)
    return line / length, float(np.median(gaps))


def analyze(
    image: np.ndarray, profile: Profile, positions: dict[str, Any]
) -> dict[str, Any]:
    """Read a kit from a photo.

    ``image`` is an array of sRGB values (height, width, 3) and
    ``positions`` gives, for each tube of the kit, the centre of the tube
    and of each strip of its scale, the lowest value first::

        {"ph": {"tube": [x, y], "strips": [[x, y], ...]}, "free_chlorine": ...}

    with x and y as fractions of the width and the height. The kit may be
    turned any way and be of any size: the zones follow the marks.

    Returns the reading of each tube (value and uncertainty, or a range),
    whether the photo is good enough (``quality``, with the ``issues`` that
    make it poor) and the ``warnings`` worth telling. Each tube has its own
    ``quality`` too, and ``marks`` says which marks each issue is about.
    """
    height, width = image.shape[0], image.shape[1]
    frames = {
        tube.key: _scale_frame(positions[tube.key], width, height)
        for tube in profile.tubes
    }
    spacings = [spacing for _, spacing in frames.values()]
    strip_px = STRIP_SHARE * min(spacings)
    marks: list[Any] = []
    for tube in profile.tubes:
        marks.append(positions[tube.key]["tube"])
        marks.extend(positions[tube.key]["strips"])
    xs = [float(mark[0]) for mark in marks]
    ys = [float(mark[1]) for mark in marks]
    margin_x = 0.15 * max(max(xs) - min(xs), max(ys) - min(ys)) + max(spacings) / width
    margin_y = margin_x * width / height
    box = (
        max(round((min(xs) - margin_x) * width), 0),
        min(round((max(xs) + margin_x) * width) + 1, width),
        max(round((min(ys) - margin_y) * height), 0),
        min(round((max(ys) + margin_y) * height) + 1, height),
    )
    gains, white, burnt = white_balance(image, box)

    issues: list[str] = []
    warnings: list[str] = []
    where_issue: dict[str, list[str]] = {}
    tubes: dict[str, Any] = {}
    lightness: list[float] = []
    whites: dict[str, list[float | None]] = {}
    for tube in profile.tubes:
        where = positions[tube.key]
        axis, spacing = frames[tube.key]
        half = max(STRIP_ZONE * spacing, 1.0)
        whites[tube.key] = [
            white_around(image, centre, max(SHADOW_REACH * spacing, 3.0))
            for centre in where["strips"]
        ]
        sample = read_zone(
            image,
            where["tube"],
            axis,
            max(TUBE_LENGTH * spacing, 2.0),
            max(TUBE_WIDTH * spacing, 1.0),
            gains,
            ends=True,
        )
        strips = [
            read_zone(image, centre, axis, half, half, gains)
            for centre in where["strips"]
        ]
        reading = read_tube(tube, sample, strips)
        lightness.extend(float(s.lab[0]) for s in strips if s.lab is not None)
        if tube.key == TUBE_FREE_CHLORINE and reading["value"] is not None:
            if sample.gradient > MAX_GRADIENT:
                reading["warnings"].append(WARNING_SHAKE)
            if reading["value"] >= HIGH_CHLORINE - 1e-9:
                reading["warnings"].append(WARNING_HIGH_CHLORINE)
        if tube.key == TUBE_FREE_CHLORINE and reading.get("above") is not None:
            # Above its scale: no more chlorine, and a diluted sample tells
            # how much there is.
            reading["warnings"] += [WARNING_HIGH_CHLORINE, WARNING_DILUTE]
        elif tube.key == TUBE_FREE_CHLORINE and reading.get("range"):
            reading["warnings"].append(WARNING_MAYBE_HIGH)
        tubes[tube.key] = reading
        zones = [sample, *strips]
        for issue in reading["issues"]:
            if issue == ISSUE_GLARE:
                about = [
                    i - 1 for i, zone in enumerate(zones) if zone.glare > MAX_GLARE
                ]
            elif issue == ISSUE_ZONE:
                about = [i - 1 for i, zone in enumerate(zones) if zone.lab is None]
            elif issue == ISSUE_STRIPS:
                about = list(range(len(strips)))
            else:
                about = [-1]
            where_issue[f"{issue}_{tube.key}"] = [
                f"{tube.key}:{index}" for index in about
            ]
        issues.extend(f"{issue}_{tube.key}" for issue in reading["issues"])
        warnings.extend(
            warning if warning in _WARNINGS_OF_THE_KIT else f"{warning}_{tube.key}"
            for warning in reading["warnings"]
        )
    chlorine, ph = tubes.get(TUBE_FREE_CHLORINE), tubes.get(TUBE_PH)
    if chlorine and ph and chlorine.get("above") is not None:
        # Phenol red reads false with that much chlorine: the pH read next
        # to a chlorine above its scale is doubtful, whatever its colour.
        ph["issues"].append(ISSUE_HIGH_CHLORINE)
        issues.append(f"{ISSUE_HIGH_CHLORINE}_{TUBE_PH}")
        where_issue[f"{ISSUE_HIGH_CHLORINE}_{TUBE_PH}"] = [f"{TUBE_PH}:-1"]
    # What is wrong with the photo as a whole, or with the light on one of
    # the scales.
    whole: list[str] = []
    shaded: list[str] = []
    blur = blur_of(image, box)
    every_white = [white for found in whites.values() for white in found]
    if burnt > MAX_BURNT_SHARE:
        whole.append(ISSUE_OVEREXPOSED)
    elif (white is not None and white < DARK_WHITE) or (
        white is None and lightness and max(lightness) < 40.0
    ):
        whole.append(ISSUE_DARK)
    elif shadowed(every_white):
        brightest = max(w for w in every_white if w is not None)
        for key, found in whites.items():
            dim = [
                f"{key}:{index}"
                for index, value in enumerate(found)
                if value is not None and value < SHADOW_RATIO * brightest
            ]
            if dim:
                shaded.append(key)
                where_issue.setdefault(ISSUE_SHADOW, []).extend(dim)
        if len(shaded) == 1:
            where_issue[f"{ISSUE_SHADOW}_{shaded[0]}"] = where_issue.pop(ISSUE_SHADOW)
    if strip_px < MIN_STRIP_PX:
        whole.append(ISSUE_SMALL)
    elif blur is not None and blur > max(MAX_BLUR * strip_px, 5.0):
        whole.append(ISSUE_BLURRED)
    if len(shaded) == 1:
        issues.insert(0, f"{ISSUE_SHADOW}_{shaded[0]}")
    elif shaded:
        whole.insert(0, ISSUE_SHADOW)
    issues[:0] = whole
    for key, reading in tubes.items():
        poor = bool(reading["issues"] or whole or key in shaded)
        reading["quality"] = QUALITY_POOR if poor else QUALITY_GOOD
    if white is None:
        warnings.append(WARNING_NO_WHITE)
    return {
        "profile": profile.key,
        "quality": QUALITY_POOR if issues else QUALITY_GOOD,
        "issues": issues,
        "warnings": warnings,
        "marks": where_issue,
        "white_balance": "white" if white is not None else "none",
        "strip_px": round(strip_px, 1),
        "blur": None if blur is None else round(blur, 1),
        "tubes": tubes,
    }


def agreement(
    local: dict[str, Any], other: dict[str, float | None], tolerances: dict[str, float]
) -> bool:
    """Whether a second reading of the kit agrees with the one of the photo.

    Every tube must have both readings, within the tolerance of the kit.
    """
    for key, reading in local["tubes"].items():
        value, second = reading.get("value"), other.get(key)
        if value is None or second is None:
            return False
        if abs(float(value) - float(second)) > tolerances[key] + 1e-9:
            return False
    return True
