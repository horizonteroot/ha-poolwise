"""Synthetic photos of a comparator kit, for the tests.

No real photo is kept in the repository: the kit is drawn here, with known
colours, so that the value each tube must read is known too.
"""

from __future__ import annotations

import io
from typing import Any

import numpy as np
from PIL import Image

from custom_components.poolwise.model.kit_geometry import factory_geometry
from custom_components.poolwise.model.kit_photo import (
    PROFILES,
    Profile,
    lab_to_hex,
    srgb_to_lab,
)

WIDTH, HEIGHT = 800, 600
WHITE = (236, 236, 236)

# Colours of the printed strips, the lowest value first.
STRIPS: dict[str, list[tuple[int, int, int]]] = {
    # OTO: a deeper and deeper yellow.
    "free_chlorine": [
        (250, 247, 205),
        (250, 243, 170),
        (248, 236, 125),
        (245, 226, 85),
        (232, 196, 30),
    ],
    # Phenol red: from yellow through orange and red to magenta.
    "ph": [
        (240, 205, 60),
        (240, 150, 55),
        (232, 100, 70),
        (222, 70, 95),
        (200, 50, 140),
    ],
}
# Where things are: the chlorine tube on the left, the pH tube on the right,
# each with its strips in a column beside it.
TUBE_X = {"free_chlorine": 0.30, "ph": 0.62}
STRIP_X = {"free_chlorine": 0.18, "ph": 0.74}
TUBE_Y = 0.5
STRIP_Y = (0.78, 0.64, 0.5, 0.36, 0.22)  # the lowest value at the bottom


def positions(profile: Profile | None = None) -> dict[str, Any]:
    """The marks of the kit drawn by ``kit_image``."""
    profile = profile or PROFILES["oto_phenol_red"]
    return {
        tube.key: {
            "tube": [TUBE_X[tube.key], TUBE_Y],
            "strips": [[STRIP_X[tube.key], y] for y in STRIP_Y],
        }
        for tube in profile.tubes
    }


def between(key: str, low: int, share: float) -> tuple[int, int, int]:
    """A colour between two neighbouring strips of a scale."""
    first = np.array(STRIPS[key][low], dtype=float)
    second = np.array(STRIPS[key][low + 1], dtype=float)
    mixed = first + share * (second - first)
    return tuple(round(float(v)) for v in mixed)  # type: ignore[return-value]


def kit_image(
    chlorine: tuple[int, int, int],
    ph: tuple[int, int, int],
    *,
    cast: tuple[float, float, float] | None = None,
    glare: str | None = None,
    unmixed: bool = False,
    brightness: float = 1.0,
    shadow: float | None = None,
) -> np.ndarray:
    """Draw the kit: a white body, two tubes and their strips.

    ``cast`` multiplies the three channels (a coloured light), ``glare``
    burns most of the tube named, ``unmixed`` leaves the chlorine tube
    almost clear at the top and deep yellow at the bottom,
    ``brightness`` darkens or lightens the whole photo and ``shadow``
    darkens only its lower part by that much, as a hand over the kit does.
    """
    image = np.empty((HEIGHT, WIDTH, 3), dtype=np.float64)
    image[:] = WHITE
    colours = {"free_chlorine": chlorine, "ph": ph}
    for key, colour in colours.items():
        x = round(TUBE_X[key] * (WIDTH - 1))
        y = round(TUBE_Y * (HEIGHT - 1))
        x0, x1, y0, y1 = x - 28, x + 29, y - 110, y + 111
        image[y0:y1, x0:x1] = colour
        if key == "free_chlorine" and unmixed:
            top = np.array((250, 248, 225), dtype=float)
            bottom = np.array((225, 180, 20), dtype=float)
            ramp = np.linspace(0.0, 1.0, y1 - y0)[:, None, None]
            image[y0:y1, x0:x1] = top + ramp * (bottom - top)
        if glare == key:
            image[y0 + 20 : y1 - 20, x0 + 4 : x1 - 4] = 255
        for index, strip_y in enumerate(STRIP_Y):
            sx = round(STRIP_X[key] * (WIDTH - 1))
            sy = round(strip_y * (HEIGHT - 1))
            image[sy - 24 : sy + 25, sx - 34 : sx + 35] = STRIPS[key][index]
            # The value printed on the strip: a few dark pixels.
            image[sy - 3 : sy + 4, sx - 30 : sx - 22] = (20, 20, 20)
    if cast is not None:
        image *= np.array(cast)
    image *= brightness
    if shadow is not None:
        image[round(0.57 * HEIGHT) :] *= shadow
    return np.clip(np.round(image), 0, 255).astype(np.uint8)


def as_jpeg(image: np.ndarray, quality: int = 92) -> bytes:
    """The photo as the bytes of a JPEG file."""
    buffer = io.BytesIO()
    Image.fromarray(image, "RGB").save(buffer, format="JPEG", quality=quality)
    return buffer.getvalue()


# --- a kit as a camera sees it ------------------------------------------------
# The kit of ``factory_geometry``, drawn flat and then laid on a photo
# through a plane transform: turned, far, tilted, in a mirror, cut by the
# edge, with a hand over it. Its strips carry printed text, its tubes have
# a cap and a bubble of air, and their liquid may be deeper in colour than
# the ink of the strips, as real liquids are.
PRINT: dict[str, list[tuple[int, int, int]]] = {
    "free_chlorine": [
        (226, 226, 208),
        (228, 228, 196),
        (228, 226, 165),
        (228, 224, 120),
        (226, 214, 50),
    ],
    "ph": [
        (214, 205, 120),
        (228, 200, 178),
        (214, 122, 118),
        (198, 70, 112),
        (176, 64, 150),
    ],
}
BODY = (234, 236, 238)
TABLE = (206, 209, 212)
SKIN = (196, 150, 122)
INK = (38, 38, 40)
CAPS = {"free_chlorine": (232, 172, 20), "ph": (196, 38, 44)}
STRIP_HEIGHT = 1.0  # across the scale, in units of the kit
_RASTER = 64  # pixels of the flat drawing for each unit of the kit
_X0, _X1, _Y0, _Y1 = -1.1, 5.1, -1.2, 6.8


def _hex_rgb(colour: str) -> tuple[int, int, int]:
    return tuple(int(colour[i : i + 2], 16) for i in (1, 3, 5))  # type: ignore[return-value]


def liquid(
    key: str, low: int, share: float, depth: float = 1.0
) -> tuple[int, int, int]:
    """The colour of a tube whose value is ``share`` of the way from strip
    ``low`` of the printed scale to the next one, ``depth`` times as deep
    in colour as the ink: the same hue, more of it."""
    first = srgb_to_lab(PRINT[key][low])
    second = srgb_to_lab(PRINT[key][low + 1])

    def polar(lab: np.ndarray) -> tuple[float, float, float]:
        return (
            float(lab[0]),
            float(np.hypot(lab[1], lab[2])),
            float(np.degrees(np.arctan2(lab[2], lab[1]))),
        )

    l0, c0, h0 = polar(first)
    l1, c1, h1 = polar(second)
    turn = (h1 - h0 + 180.0) % 360.0 - 180.0
    light = l0 + share * (l1 - l0)
    chroma = (c0 + share * (c1 - c0)) * depth
    hue = np.radians(h0 + share * turn)
    lab = (light, chroma * np.cos(hue), chroma * np.sin(hue))
    return _hex_rgb(lab_to_hex(lab))


def _flat_kit(
    chlorine: tuple[int, int, int],
    ph: tuple[int, int, int],
    glare: str | None,
    unmixed: str | None = None,
    shadow: str | None = None,
) -> tuple[np.ndarray, np.ndarray]:
    """The kit drawn flat: its colours and where it is opaque."""
    geometry = factory_geometry(PROFILES["oto_phenol_red"])
    assert geometry is not None
    width = round((_X1 - _X0) * _RASTER)
    height = round((_Y1 - _Y0) * _RASTER)
    image = np.zeros((height, width, 3), dtype=np.float64)
    alpha = np.zeros((height, width), dtype=np.float64)

    def box(x0: float, x1: float, y0: float, y1: float) -> tuple[slice, slice]:
        # y of the kit goes up, rows go down.
        return (
            slice(round((_Y1 - y1) * _RASTER), round((_Y1 - y0) * _RASTER)),
            slice(round((x0 - _X0) * _RASTER), round((x1 - _X0) * _RASTER)),
        )

    body = box(-0.8, 4.8, -0.95, 6.55)
    image[body] = BODY
    alpha[body] = 1.0
    half = geometry.strip / 2.0
    for key, strips in geometry.strips.items():
        for index, (x, y) in enumerate(strips):
            image[
                box(x - half, x + half, y - STRIP_HEIGHT / 2, y + STRIP_HEIGHT / 2)
            ] = PRINT[key][index]
            # Its value, printed over it: a few strokes of ink.
            for stroke in range(3):
                left = x - 0.22 + 0.16 * stroke
                image[
                    box(left, left + 0.04, y - 0.3, y + 0.05 + 0.1 * (stroke % 2))
                ] = INK
        # A caption under the scale.
        for mark in range(6):
            left = 0.6 + 0.25 * mark
            side = -0.75 if key == "ph" else 0.68
            y = strips[0][1] + side
            image[box(left, left + 0.12, y, y + 0.08)] = INK
    for key, colour in (("free_chlorine", chlorine), ("ph", ph)):
        x, y = geometry.tubes[key][0]
        del x
        image[box(-0.75, 4.3, y - 0.66, y + 0.66)] = (150, 152, 156)  # the glass
        liquid_box = box(-0.7, 4.3, y - 0.6, y + 0.6)
        image[liquid_box] = colour
        if unmixed == key:
            # The reagent has not been shaken: almost clear at the bottom
            # of the tube and deep towards the cap.
            clear = 0.15 * np.array(colour) + 0.85 * np.array(BODY)
            deep = np.array(colour) * 0.9
            columns = image[liquid_box].shape[1]
            along = np.linspace(-0.7, 4.3, columns)
            ramp = np.clip((along - 0.2) / 2.0, 0.0, 1.0)[None, :, None]
            image[liquid_box] = clear + ramp * (deep - clear)
        # The bubble of air next to the cap, and the cap.
        mixed = 0.25 * np.array(colour) + 0.75 * np.array(BODY)
        image[box(3.4, 4.3, y - 0.6, y + 0.6)] = mixed
        image[box(4.3, 4.78, y - 0.7, y + 0.7)] = CAPS[key]
        if glare == key:
            image[box(-0.5, 3.2, y - 0.5, y + 0.5)] = 255
        else:
            image[box(-0.6, 3.3, y + 0.42, y + 0.5)] = 250  # a thin reflection
    if shadow is not None:
        # The shadow of a hand over one scale and the body around it.
        y = geometry.strips[shadow][0][1]
        image[box(-0.8, 4.8, y - 0.95, y + 0.95)] *= 0.45
    return image, alpha


def kit_matrix(
    size: tuple[int, int],
    *,
    angle: float = 0.0,
    scale: float = 1.0,
    tilt: tuple[float, float] = (0.0, 0.0),
    mirror: bool = False,
    shift: tuple[float, float] = (0.0, 0.0),
) -> np.ndarray:
    """The transform from the units of the kit to the pixels of a photo.

    ``scale`` 1 fills most of the photo; ``angle`` turns the kit (degrees);
    ``tilt`` is the perspective; ``shift`` moves the kit, in shares of the
    photo.
    """
    width, height = size
    unit = scale * 0.11 * min(width, height)
    turn = np.radians(angle)
    c, s = np.cos(turn) * unit, np.sin(turn) * unit
    flip = -1.0 if mirror else 1.0
    place = np.array(
        [
            [1.0, 0.0, width * (0.5 + shift[0])],
            [0.0, 1.0, height * (0.5 + shift[1])],
            [0.0, 0.0, 1.0],
        ]
    )
    lean = np.array([[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [tilt[0], tilt[1], 1.0]])
    spin = np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]])
    # y of the kit goes up; the middle of the kit goes to the middle.
    frame = np.array([[flip, 0.0, -flip * 2.0], [0.0, -1.0, 2.8], [0.0, 0.0, 1.0]])
    return place @ lean @ spin @ frame


def _through(matrix: np.ndarray, points: np.ndarray) -> np.ndarray:
    mapped = np.c_[points, np.ones(len(points))] @ matrix.T
    return mapped[:, :2] / mapped[:, 2:3]


def kit_photo(
    chlorine: tuple[int, int, int],
    ph: tuple[int, int, int],
    *,
    size: tuple[int, int] = (1200, 900),
    angle: float = 0.0,
    scale: float = 1.0,
    tilt: tuple[float, float] = (0.0, 0.0),
    mirror: bool = False,
    shift: tuple[float, float] = (0.0, 0.0),
    cast: tuple[float, float, float] | None = None,
    hand: bool = True,
    things: bool = True,
    cover: tuple[str, ...] = (),
    glare: str | None = None,
    unmixed: str | None = None,
    shadow: str | None = None,
    blur: int = 0,
    noise: float = 0.0,
) -> tuple[np.ndarray, dict[str, Any], float]:
    """A photo of the kit, the true place of every mark and the width of a
    strip in pixels.

    ``hand`` puts fingers at the edge of the kit, ``things`` puts coloured
    things on the table (red, yellow and magenta, as the strips are),
    ``cover`` hides the marks named under a finger ("ph:0"), ``glare``
    burns the tube named, ``unmixed`` leaves its reagent unshaken,
    ``shadow`` darkens the scale of the tube named, ``blur``
    smooths the photo over that many pixels and ``noise`` adds grain.
    """
    geometry = factory_geometry(PROFILES["oto_phenol_red"])
    assert geometry is not None
    width, height = size
    matrix = kit_matrix(
        size, angle=angle, scale=scale, tilt=tilt, mirror=mirror, shift=shift
    )
    flat, opaque = _flat_kit(chlorine, ph, glare, unmixed, shadow)
    # Each pixel of the photo, twice as fine, seen on the flat kit.
    fine = 2
    ys, xs = np.mgrid[0 : height * fine, 0 : width * fine]
    pixels = np.stack(
        [(xs.ravel() + 0.5) / fine - 0.5, (ys.ravel() + 0.5) / fine - 0.5], 1
    )
    on_kit = _through(np.linalg.inv(matrix), pixels)
    column = np.rint((on_kit[:, 0] - _X0) * _RASTER - 0.5).astype(np.int64)
    row = np.rint((_Y1 - on_kit[:, 1]) * _RASTER - 0.5).astype(np.int64)
    inside = (
        (column >= 0) & (column < flat.shape[1]) & (row >= 0) & (row < flat.shape[0])
    )
    column, row = (
        np.clip(column, 0, flat.shape[1] - 1),
        np.clip(row, 0, flat.shape[0] - 1),
    )
    shown = inside & (opaque[row, column] > 0)

    photo = np.empty((height * fine * width * fine, 3), dtype=np.float64)
    photo[:] = TABLE
    px, py = pixels[:, 0], pixels[:, 1]
    # The table is not even: lighter on one side.
    photo *= (0.94 + 0.1 * px / width)[:, None]
    if things:
        for (cx, cy, radius), colour in (
            ((0.08, 0.12, 0.05), (190, 40, 50)),
            ((0.93, 0.9, 0.06), (225, 200, 40)),
            ((0.9, 0.1, 0.04), (170, 60, 150)),
            ((0.06, 0.88, 0.05), (60, 110, 190)),
        ):
            near = np.hypot(px - cx * width, py - cy * height) < radius * min(
                width, height
            )
            photo[near] = colour
    photo[shown] = flat[row[shown], column[shown]]

    def finger(at: np.ndarray, reach: float) -> None:
        near = np.hypot(on_kit[:, 0] - at[0], on_kit[:, 1] - at[1]) < reach
        photo[near] = SKIN

    if hand:
        finger(np.array([-1.3, 0.2]), 0.75)
        finger(np.array([5.3, -0.6]), 0.75)
        finger(np.array([2.0, -1.9]), 1.0)
    points = dict(zip(geometry.keys(), geometry.points(), strict=True))
    for key in cover:
        finger(points[key], 0.62)

    image = photo.reshape(height, fine, width, fine, 3).mean(axis=(1, 3))
    if blur:
        size_k = 2 * blur + 1
        for axis in (0, 1):
            total = np.cumsum(
                np.concatenate([np.zeros_like(image.take([0], axis)), image], axis),
                axis,
            )
            padded = np.concatenate(
                [
                    np.repeat(total.take([0], axis), blur, axis),
                    total,
                    np.repeat(total.take([-1], axis), blur, axis),
                ],
                axis,
            )
            upper = padded.take(range(size_k, padded.shape[axis]), axis)
            lower = padded.take(range(0, padded.shape[axis] - size_k), axis)
            image = (upper - lower) / size_k
    if cast is not None:
        image = image * np.array(cast)
    if noise:
        image = image + np.random.default_rng(11).normal(0.0, noise, image.shape)
    image = np.clip(np.round(image), 0, 255).astype(np.uint8)

    placed = _through(matrix, geometry.points())
    true: dict[str, Any] = {}
    index = 0
    for key, strips in geometry.strips.items():
        marks = placed[index : index + 1 + len(strips)] / (width - 1, height - 1)
        true[key] = {
            "tube": [float(v) for v in marks[0]],
            "strips": [[float(v) for v in mark] for mark in marks[1:]],
        }
        index += 1 + len(strips)
    last = placed[-1] - placed[-2]
    strip_px = float(np.hypot(*last)) * geometry.strip
    return image, true, strip_px


def chart_photo(size: tuple[int, int] = (1200, 900)) -> np.ndarray:
    """A photo with no kit in it: a bottle of test strips with its colour
    chart, rows of small squares of the colours a kit has too."""
    width, height = size
    image = np.empty((height, width, 3), dtype=np.float64)
    image[:] = TABLE
    image[150:760, 380:820] = (245, 245, 240)  # the label of the bottle
    rows = [
        PRINT["ph"],
        PRINT["free_chlorine"],
        PRINT["ph"][::-1],
        [(120, 160, 90)] * 5,
    ]
    for r, colours in enumerate(rows):
        for c, colour in enumerate(colours + colours[:2]):
            x0, y0 = 410 + 56 * c, 200 + 120 * r
            image[y0 : y0 + 44, x0 : x0 + 44] = colour
    image[40:120, 60:200] = SKIN
    return np.clip(image, 0, 255).astype(np.uint8)


def mark_errors(
    found: dict[str, Any], true: dict[str, Any], size: tuple[int, int]
) -> dict[str, float]:
    """How far each mark is from where it should be, in pixels."""
    width, height = size
    errors: dict[str, float] = {}
    for key, where in true.items():
        pairs = [(-1, where["tube"], found[key]["tube"])]
        pairs += [
            (index, mark, found[key]["strips"][index])
            for index, mark in enumerate(where["strips"])
        ]
        for index, mark, got in pairs:
            errors[f"{key}:{index}"] = float(
                np.hypot(
                    (mark[0] - got[0]) * (width - 1), (mark[1] - got[1]) * (height - 1)
                )
            )
    return errors
