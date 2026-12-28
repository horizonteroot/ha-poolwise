"""The geometry of a kit: the factory one, the plane transforms and what
is learned from the marks a user has checked."""

from __future__ import annotations

from typing import Any

import numpy as np
import pytest

from custom_components.poolwise.model.kit_geometry import (
    apply,
    factory_geometry,
    fit_homography,
    fit_similarity,
    flat,
    geometry_from_dict,
    learn,
    signature,
    similarity,
    turn_of,
)
from custom_components.poolwise.model.kit_photo import (
    PROFILE_DPD,
    PROFILE_OTO,
    PROFILES,
    kit_profile,
    srgb_to_lab,
)
from tests.kit_images import PRINT, kit_matrix

OTO = PROFILES[PROFILE_OTO]
SIZE = (1200, 900)


def _marks(matrix: np.ndarray, geometry: Any = None) -> dict[str, Any]:
    """The marks of a kit on a photo, in pixels."""
    geometry = geometry or factory_geometry(OTO)
    marks: dict[str, Any] = {}
    for key, strips in geometry.strips.items():
        marks[key] = {
            "tube": apply(matrix, [geometry.tubes[key][0]])[0].tolist(),
            "strips": apply(matrix, strips).tolist(),
        }
    return marks


def _colours() -> dict[str, Any]:
    return {key: [srgb_to_lab(rgb) for rgb in PRINT[key]] for key in PRINT}


def test_factory_geometry_is_the_measured_kit() -> None:
    """Unit: from the 7.8 strip to the 8.2 one; origin at the 6.8 strip."""
    geometry = factory_geometry(OTO)
    assert geometry is not None and geometry.learned is False
    assert [x for x, _ in geometry.strips["ph"]] == [0.0, 0.98, 1.91, 2.89, 3.89]
    assert {y for _, y in geometry.strips["ph"]} == {0.0}
    assert [x for x, _ in geometry.strips["free_chlorine"]] == [
        0.11,
        1.04,
        2.02,
        2.98,
        3.95,
    ]
    assert {y for _, y in geometry.strips["free_chlorine"]} == {5.6}
    assert geometry.tubes["ph"] == ((1.21, 1.81),)
    assert geometry.tubes["free_chlorine"] == ((1.21, 3.77),)
    assert geometry.strip == 0.77
    assert geometry.keys()[:2] == ["free_chlorine:-1", "free_chlorine:0"]
    assert len(geometry.keys()) == len(geometry.points()) == 12


def test_no_factory_geometry_for_another_kit() -> None:
    """A kit of another kind, or with other scales, is marked by hand."""
    assert factory_geometry(PROFILES[PROFILE_DPD]) is None
    changed = kit_profile(PROFILE_OTO, None, (0.5, 1.0, 2.0, 3.0, 5.0))
    assert factory_geometry(changed) is None
    assert signature(changed) != signature(OTO)
    assert signature(kit_profile(PROFILE_OTO, None, None)) == signature(OTO)


def test_stored_geometry_round_trip() -> None:
    """What is stored comes back, and what does not fit the kit does not."""
    geometry = factory_geometry(OTO)
    stored = geometry.as_dict()
    again = geometry_from_dict(OTO, stored)
    assert again is not None and again.learned is True
    assert again.points() == pytest.approx(geometry.points())
    assert again.hues == geometry.hues
    assert geometry_from_dict(OTO, None) is None
    assert geometry_from_dict(OTO, {"strip": 0.7, "tubes": {}}) is None
    short = {
        **stored,
        "tubes": {
            **stored["tubes"],
            "ph": {
                **stored["tubes"]["ph"],
                "strips": stored["tubes"]["ph"]["strips"][:4],
            },
        },
    }
    assert geometry_from_dict(OTO, short) is None
    assert geometry_from_dict(OTO, {**stored, "strip": float("nan")}) is None


@pytest.mark.parametrize("mirror", [False, True])
def test_turn_size_and_mirror(mirror: bool) -> None:
    """A transform says how the kit is turned, how large and which way round."""
    matrix = kit_matrix(SIZE, angle=37.0, scale=0.5, mirror=mirror)
    angle, size, mirrored = turn_of(matrix, (2.0, 2.8))
    assert mirrored is mirror
    assert size == pytest.approx(0.5 * 0.11 * 900)
    expected = 37.0 if not mirror else 37.0 - 180.0
    assert (angle - expected + 180.0) % 360.0 - 180.0 == pytest.approx(0.0, abs=1e-6)


def test_fits_recover_a_known_transform() -> None:
    """Two points, least squares and a homography give the kit back. The
    frame of a kit has y up and a photo has it down: a kit seen as it is
    takes the flip."""
    geometry = factory_geometry(OTO)
    source = geometry.points()
    plain = kit_matrix(SIZE, angle=110.0, scale=0.7)
    target = apply(plain, source)
    two = similarity((source[1], source[5]), (target[1], target[5]), True)
    assert apply(two, source) == pytest.approx(target, abs=1e-6)
    fitted = fit_similarity(source, target, True)
    assert apply(fitted, source) == pytest.approx(target, abs=1e-6)
    leaning = kit_matrix(SIZE, angle=20.0, tilt=(0.0003, -0.0002))
    target = apply(leaning, source)
    seen = fit_homography(source, target)
    assert apply(seen, source) == pytest.approx(target, abs=1e-4)
    assert fit_homography(source[:3], target[:3]) is None


@pytest.mark.parametrize(
    ("angle", "scale"), [(0.0, 1.0), (37.0, 0.5), (180.0, 0.33), (270.0, 1.0)]
)
def test_first_marks_are_learned_without_turn_or_size(
    angle: float, scale: float
) -> None:
    """With no geometry yet the marks become it, whatever the photo."""
    marks = _marks(kit_matrix(SIZE, angle=angle, scale=scale))
    learned = learn(OTO, None, marks, _colours())
    assert learned is not None and learned.learned is True
    factory = factory_geometry(OTO)
    # Its unit is the mean step of the last scale: 3.89 / 4 of the factory's.
    assert learned.points() * 3.89 / 4 == pytest.approx(factory.points(), abs=1e-6)
    assert learned.strip == pytest.approx(0.79)
    # The colours seen in the photo, not those of another kit.
    assert learned.hues["ph"][2] == pytest.approx(
        float(np.degrees(np.arctan2(*srgb_to_lab(PRINT["ph"][2])[:0:-1])) % 360.0),
        abs=0.1,
    )


def test_marks_that_are_not_a_flat_kit_teach_nothing() -> None:
    """A scale that bends, runs backwards or crosses the other one."""
    marks = _marks(kit_matrix(SIZE, angle=15.0))
    assert flat(OTO, marks)
    bent = _marks(kit_matrix(SIZE, angle=15.0))
    bent["ph"]["strips"][2][1] += 40.0
    assert not flat(OTO, bent)
    assert learn(OTO, None, bent, _colours()) is None
    assert learn(OTO, factory_geometry(OTO), bent, _colours()) is None
    swapped = _marks(kit_matrix(SIZE))
    swapped["ph"]["strips"][1], swapped["ph"]["strips"][2] = (
        swapped["ph"]["strips"][2],
        swapped["ph"]["strips"][1],
    )
    assert learn(OTO, None, swapped, _colours()) is None
    crossed = _marks(kit_matrix(SIZE))
    crossed["free_chlorine"]["strips"] = _marks(kit_matrix(SIZE, angle=30.0))[
        "free_chlorine"
    ]["strips"]
    assert learn(OTO, factory_geometry(OTO), crossed, _colours()) is None


def test_a_correction_moves_the_geometry_part_of_the_way() -> None:
    """A tube marked a little lower is learned by halves, and the
    perspective of the photo is not learned at all."""
    factory = factory_geometry(OTO)
    leaning = kit_matrix(SIZE, angle=25.0, tilt=(0.0002, 0.0001))
    same = learn(OTO, factory, _marks(leaning), _colours())
    assert same is not None
    assert same.points() == pytest.approx(factory.points(), abs=1e-6)
    assert same.strip == factory.strip

    moved = _marks(kit_matrix(SIZE, angle=25.0))
    unit = 0.11 * 900
    turn = np.radians(25.0)
    # 0.3 units along the pH scale of the kit.
    step = 0.3 * unit * np.array([np.cos(turn), np.sin(turn)])
    moved["ph"]["tube"] = (np.array(moved["ph"]["tube"]) + step).tolist()
    learned = learn(OTO, factory, moved, _colours())
    assert learned is not None
    x, y = learned.tubes["ph"][0]
    assert 1.21 + 0.08 < x < 1.21 + 0.22
    assert y == pytest.approx(1.81, abs=0.06)
    again = learn(OTO, learned, moved, _colours())
    assert again.tubes["ph"][0][0] > x
    assert again.as_dict()["tubes"]["ph"]["tube"][0] == pytest.approx(
        again.tubes["ph"][0][0], abs=1e-4
    )
