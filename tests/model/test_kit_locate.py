"""Finding the kit in a photo: where every strip and tube is, how sure
that is, and that the reading does not depend on how the photo was taken."""

from __future__ import annotations

from functools import cache
from typing import Any

import numpy as np
import pytest

from custom_components.poolwise.model.kit_geometry import factory_geometry
from custom_components.poolwise.model.kit_locate import (
    CONFIDENCE_HIGH,
    CONFIDENCE_LOW,
    CONFIDENCE_MEDIUM,
    REASON_COVERED,
    REASON_CUT,
    REASON_MIRRORED,
    REASON_NO_KIT,
    SURE_STRIP,
    locate,
)
from custom_components.poolwise.model.kit_photo import (
    MIN_STRIP_PX,
    PROFILE_OTO,
    PROFILES,
    analyze,
)
from tests.kit_images import chart_photo, kit_photo, liquid, mark_errors

OTO = PROFILES[PROFILE_OTO]
GEOMETRY = factory_geometry(OTO)
# Chlorine half way from 1.0 to 1.5 ppm; pH three quarters of the way from
# 6.8 to 7.2, in a tube deeper in colour than the printed strips.
CHLORINE = liquid("free_chlorine", 2, 0.5)
PH = liquid("ph", 0, 0.75, 1.4)
EXPECTED = {"free_chlorine": 1.25, "ph": 7.1}
# The same value within these, or a doubtful reading.
TOLERANCE = {"free_chlorine": 0.25, "ph": 0.05}
MAX_ERROR = 0.3  # of the width of a strip


@cache
def _photo(**variant: Any) -> tuple[np.ndarray, dict[str, Any], float]:
    return kit_photo(CHLORINE, PH, **variant)


def _located(**variant: Any) -> tuple[dict[str, Any], float]:
    """Locate a variant; the result and its worst error in strip widths."""
    image, true, strip = _photo(**variant)
    found = locate(image, OTO, GEOMETRY)
    if found["positions"] is None:
        return found, float("inf")
    errors = mark_errors(found["positions"], true, (image.shape[1], image.shape[0]))
    return found, max(errors.values()) / strip


def _turn(first: float, second: float) -> float:
    return abs((first - second + 180.0) % 360.0 - 180.0)


@pytest.mark.parametrize("scale", [1.0, 0.5, 0.33])
@pytest.mark.parametrize("angle", [0.0, 37.0, 90.0, 180.0, 270.0])
def test_found_at_any_turn_and_size(angle: float, scale: float) -> None:
    """Every mark within 0.3 strips, the angle and the size of the kit."""
    found, error = _located(angle=angle, scale=scale)
    strip = _photo(angle=angle, scale=scale)[2]
    assert found["confidence"] == CONFIDENCE_HIGH
    assert found["reason"] is None and found["mirrored"] is False
    assert found["doubtful"] == []
    assert error <= MAX_ERROR
    assert _turn(found["angle"], angle) < 2.0
    assert found["strip_px"] == pytest.approx(strip, rel=0.04)


@pytest.mark.parametrize("scale", [1.0, 0.5, 0.33])
@pytest.mark.parametrize("angle", [0.0, 37.0, 90.0, 180.0, 270.0])
def test_same_reading_at_any_turn_and_size(angle: float, scale: float) -> None:
    """With the marks that were found: the same values, or a doubt; never
    another value given as good."""
    image = _photo(angle=angle, scale=scale)[0]
    found = locate(image, OTO, GEOMETRY)
    result = analyze(image, OTO, found["positions"])
    for key, expected in EXPECTED.items():
        tube = result["tubes"][key]
        assert tube["quality"] == "good", (key, result["issues"])
        assert tube["value"] == pytest.approx(expected, abs=TOLERANCE[key])
    assert "unmixed_ph" not in result["issues"]
    assert "unmixed_free_chlorine" not in result["issues"]


@pytest.mark.parametrize("scale", [0.24, 0.2, 0.15, 0.11])
@pytest.mark.parametrize("angle", [0.0, 37.0])
def test_a_small_kit_is_never_a_sure_one(angle: float, scale: float) -> None:
    """Below 24 px a strip the place is to be reviewed, and below the
    least size a strip can be read at the reading is doubtful: get closer."""
    image, true, strip = _photo(angle=angle, scale=scale)
    assert strip < SURE_STRIP
    found, error = _located(angle=angle, scale=scale)
    assert found["confidence"] != CONFIDENCE_HIGH
    if found["positions"] is not None:
        assert error <= MAX_ERROR
    result = analyze(image, OTO, found["positions"] or true)
    for key, expected in EXPECTED.items():
        tube = result["tubes"][key]
        if strip < MIN_STRIP_PX:
            assert tube["quality"] == "poor"
            assert "small" in result["issues"]
        elif tube["quality"] == "good":
            assert tube["value"] == pytest.approx(expected, abs=TOLERANCE[key])


@pytest.mark.parametrize(
    "variant",
    [
        {"tilt": (0.0002, 0.0001), "angle": 15.0},
        {"tilt": (-0.0002, 0.00015), "angle": 200.0, "scale": 0.6},
        {"cast": (1.0, 0.86, 0.68)},
        {"cast": (0.72, 0.88, 1.0), "angle": 90.0},
        {"noise": 6.0},
        {"hand": False, "things": False, "angle": 300.0},
        {"shift": (0.12, -0.08), "scale": 0.6, "angle": 50.0},
    ],
    ids=["tilt", "tilt-back", "warm", "cool", "noise", "bare", "off-centre"],
)
def test_found_in_legible_photos(variant: dict[str, Any]) -> None:
    """Perspective, a colour cast, grain, a hand and coloured things."""
    found, error = _located(**variant)
    assert found["confidence"] in (CONFIDENCE_HIGH, CONFIDENCE_MEDIUM)
    assert found["mirrored"] is False
    assert error <= MAX_ERROR
    image = _photo(**variant)[0]
    result = analyze(image, OTO, found["positions"])
    for key, expected in EXPECTED.items():
        tube = result["tubes"][key]
        if tube["quality"] == "good":
            assert tube["value"] == pytest.approx(expected, abs=TOLERANCE[key])


def test_strong_perspective_is_not_taken_as_sure() -> None:
    """A kit seen very much from the side: nothing is made up."""
    found, error = _located(tilt=(0.0004, 0.0002), angle=100.0)
    assert found["confidence"] != CONFIDENCE_HIGH
    assert found["positions"] is None or error <= MAX_ERROR


def test_no_kit_puts_no_marks() -> None:
    """A bottle of strips with its colour chart, and an empty table."""
    for image in (
        chart_photo(),
        kit_photo(CHLORINE, PH, scale=0.0001)[0],
        np.full((600, 800, 3), 255, dtype=np.uint8),
        np.zeros((600, 800, 3), dtype=np.uint8),
    ):
        found = locate(image, OTO, GEOMETRY)
        assert found["confidence"] == CONFIDENCE_LOW
        assert found["positions"] is None
        assert found["reason"] == REASON_NO_KIT


def test_mirrored_photo_says_so() -> None:
    """A selfie camera: the marks are right, and are to be reviewed."""
    found, error = _located(mirror=True, angle=20.0)
    assert found["confidence"] == CONFIDENCE_MEDIUM
    assert found["mirrored"] is True
    assert found["reason"] == REASON_MIRRORED
    assert error <= MAX_ERROR


def test_a_covered_strip_is_pointed_at() -> None:
    """A finger over a strip: its mark is the doubtful one."""
    found, error = _located(cover=("ph:0",))
    assert found["confidence"] == CONFIDENCE_MEDIUM
    assert found["reason"] == REASON_COVERED
    assert found["doubtful"] == ["ph:0"]
    assert error <= MAX_ERROR
    # Too much of the kit under a hand: nothing is made up.
    found, _ = _located(cover=("ph:2", "ph:3", "free_chlorine:4"))
    assert found["confidence"] == CONFIDENCE_LOW
    assert found["positions"] is None


@pytest.mark.parametrize(
    "variant", [{"shift": (0.33, 0.0)}, {"shift": (0.0, -0.3), "angle": 90.0}]
)
def test_a_kit_cut_by_the_edge(variant: dict[str, Any]) -> None:
    """Part of the kit is out of the photo: said, and no marks."""
    found, _ = _located(**variant)
    assert found["confidence"] == CONFIDENCE_LOW
    assert found["positions"] is None
    assert found["reason"] == REASON_CUT


def test_a_large_photo_is_searched_small_and_refined() -> None:
    """A phone photo: reduced to look for the kit, the marks as fractions."""
    image, true, strip = kit_photo(CHLORINE, PH, size=(2400, 1800), angle=37.0)
    found = locate(image, OTO, GEOMETRY)
    assert found["confidence"] == CONFIDENCE_HIGH
    errors = mark_errors(found["positions"], true, (2400, 1800))
    assert max(errors.values()) / strip <= MAX_ERROR
    assert found["strip_px"] == pytest.approx(strip, rel=0.04)
    for tube in found["positions"].values():
        for x, y in [tube["tube"], *tube["strips"]]:
            assert 0.0 <= x <= 1.0 and 0.0 <= y <= 1.0
