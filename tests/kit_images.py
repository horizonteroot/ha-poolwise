"""Synthetic photos of a comparator kit, for the tests.

No real photo is kept in the repository: the kit is drawn here, with known
colours, so that the value each tube must read is known too.
"""

from __future__ import annotations

import io
from typing import Any

import numpy as np
from PIL import Image

from custom_components.poolwise.model.kit_photo import PROFILES, Profile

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
