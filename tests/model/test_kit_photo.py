"""Reading a comparator kit from a photo: colour, value and quality."""

from __future__ import annotations

import numpy as np
import pytest

from custom_components.poolwise.model.kit_photo import (
    PROFILE_DPD,
    PROFILE_OTO,
    PROFILES,
    agreement,
    analyze,
    ciede2000,
    hue_of,
    kit_profile,
    parse_scale,
    srgb_to_lab,
)
from tests.kit_images import STRIPS, between, kit_image, positions

OTO = PROFILES[PROFILE_OTO]


def test_lab_of_known_colours() -> None:
    """sRGB to CIELAB, against the published values."""
    assert srgb_to_lab((255, 255, 255)) == pytest.approx([100.0, 0.0, 0.0], abs=0.02)
    assert srgb_to_lab((0, 0, 0)) == pytest.approx([0.0, 0.0, 0.0], abs=0.01)
    assert srgb_to_lab((255, 0, 0)) == pytest.approx([53.24, 80.09, 67.20], abs=0.05)
    assert srgb_to_lab((0, 0, 255)) == pytest.approx([32.30, 79.19, -107.86], abs=0.05)
    assert hue_of(srgb_to_lab((255, 255, 0))) == pytest.approx(102.85, abs=0.1)


@pytest.mark.parametrize(
    ("first", "second", "expected"),
    [
        # Pairs of the test data published with the CIEDE2000 formula.
        ((50.0, 2.6772, -79.7751), (50.0, 0.0, -82.7485), 2.0425),
        ((50.0, 3.1571, -77.2803), (50.0, 0.0, -82.7485), 2.8615),
        ((50.0, -1.3802, -84.2814), (50.0, 0.0, -82.7485), 1.0000),
        ((50.0, 0.0, 0.0), (50.0, -1.0, 2.0), 2.3669),
        ((50.0, 2.5, 0.0), (50.0, 0.0, -2.5), 4.3065),
        ((50.0, 2.5, 0.0), (73.0, 25.0, -18.0), 27.1492),
        ((60.2574, -34.0099, 36.2677), (60.4626, -34.1751, 39.4387), 1.2644),
        ((22.7233, 20.0904, -46.6940), (23.0331, 14.9730, -42.5619), 2.0373),
        ((90.8027, -2.0831, 1.4410), (91.1528, -1.6435, 0.0447), 1.4441),
        ((2.0776, 0.0795, -1.1350), (0.9033, -0.0636, -0.5514), 0.9082),
    ],
)
def test_ciede2000(first: tuple, second: tuple, expected: float) -> None:
    """CIEDE2000, against its published test data, both ways round."""
    assert ciede2000(first, second) == pytest.approx(expected, abs=1e-4)
    assert ciede2000(second, first) == pytest.approx(expected, abs=1e-4)


def test_scales_as_text() -> None:
    """A scale is written with points or commas, and must go up."""
    assert parse_scale("0.3, 0.5, 1.0, 1.5, 3.0") == (0.3, 0.5, 1.0, 1.5, 3.0)
    assert parse_scale("6,8 7,2 7,6; 7,8 8,2") == (6.8, 7.2, 7.6, 7.8, 8.2)
    assert parse_scale("  ") is None
    assert parse_scale(None) is None
    for wrong in ("1.0", "1, 0.5", "abc", "1 1"):
        with pytest.raises(ValueError):
            parse_scale(wrong)


def test_profiles() -> None:
    """The default kit, another one, and scales of the user."""
    default = kit_profile(None)
    assert default.key == PROFILE_OTO
    assert default.tube("free_chlorine").scale == (0.3, 0.5, 1.0, 1.5, 3.0)
    assert default.tube("ph").scale == (6.8, 7.2, 7.6, 7.8, 8.2)
    dpd = kit_profile(PROFILE_DPD, chlorine_scale=(0.5, 1.0, 2.0, 5.0))
    assert dpd.tube("free_chlorine").scale == (0.5, 1.0, 2.0, 5.0)
    assert dpd.tube("free_chlorine").metric == "a"
    assert dpd.tube("ph").scale == default.tube("ph").scale
    assert kit_profile("unknown").key == PROFILE_OTO


def test_tube_equal_to_a_strip() -> None:
    """A tube of the colour of a strip reads the value of that strip."""
    image = kit_image(STRIPS["free_chlorine"][2], STRIPS["ph"][1])
    result = analyze(image, OTO, positions())
    assert result["quality"] == "good", result
    assert result["issues"] == []
    assert result["white_balance"] == "white"
    chlorine, ph = result["tubes"]["free_chlorine"], result["tubes"]["ph"]
    assert chlorine["value"] == pytest.approx(1.0, abs=0.03)
    assert chlorine["nearest"] == 1.0
    assert ph["value"] == pytest.approx(7.2, abs=0.03)
    assert ph["nearest"] == 7.2
    assert ph["uncertainty"] == pytest.approx(0.1, abs=0.01)


def test_tube_between_two_strips() -> None:
    """Between two strips the value is interpolated, with its doubt.

    The case that started this: a pH halfway between 6.8 and 7.2 and a
    chlorine between 1.5 and 3.0, nearer 3.0.
    """
    image = kit_image(between("free_chlorine", 3, 0.6), between("ph", 0, 0.5))
    result = analyze(image, OTO, positions())
    assert result["quality"] == "good", result
    chlorine, ph = result["tubes"]["free_chlorine"], result["tubes"]["ph"]
    assert ph["value"] == pytest.approx(7.0, abs=0.07)
    assert ph["between"] == [6.8, 7.2]
    assert 0.1 <= ph["uncertainty"] <= 0.15
    assert chlorine["value"] == pytest.approx(2.4, abs=0.2)
    assert chlorine["between"] == [1.5, 3.0]
    assert chlorine["nearest"] == 3.0
    assert 0.2 <= chlorine["uncertainty"] <= 0.4
    assert "high_chlorine" not in result["warnings"]


@pytest.mark.parametrize(
    "cast", [(1.0, 0.86, 0.68), (0.72, 0.88, 1.0), (0.9, 1.0, 0.8)]
)
def test_colour_cast_is_corrected(cast: tuple[float, float, float]) -> None:
    """A coloured light is balanced with the white of the kit."""
    chlorine, ph = between("free_chlorine", 2, 0.5), between("ph", 1, 0.5)
    plain = analyze(kit_image(chlorine, ph), OTO, positions())
    tinted = analyze(kit_image(chlorine, ph, cast=cast), OTO, positions())
    assert tinted["quality"] == "good", tinted
    assert tinted["white_balance"] == "white"
    for key, tolerance in (("ph", 0.05), ("free_chlorine", 0.1)):
        assert tinted["tubes"][key]["value"] == pytest.approx(
            plain["tubes"][key]["value"], abs=tolerance
        )
    assert plain["tubes"]["ph"]["value"] == pytest.approx(7.4, abs=0.07)


def test_reflection_asks_for_another_photo() -> None:
    """A reflection over a tube: the photo is not good enough."""
    image = kit_image(STRIPS["free_chlorine"][2], STRIPS["ph"][2], glare="ph")
    result = analyze(image, OTO, positions())
    assert result["quality"] == "poor"
    assert "glare_ph" in result["issues"]
    assert result["tubes"]["ph"]["value"] is None
    # The other tube is still read.
    assert result["tubes"]["free_chlorine"]["value"] == pytest.approx(1.0, abs=0.03)


def test_exposure() -> None:
    """A photo too dark or burnt is not good enough."""
    colours = (STRIPS["free_chlorine"][2], STRIPS["ph"][2])
    dark = analyze(kit_image(*colours, brightness=0.3), OTO, positions())
    assert dark["quality"] == "poor"
    assert "dark" in dark["issues"]
    burnt = analyze(kit_image(*colours, brightness=1.4), OTO, positions())
    assert burnt["quality"] == "poor"
    assert "overexposed" in burnt["issues"]


def test_a_shadow_across_the_kit_is_told_apart_from_a_dark_photo() -> None:
    """Half of the kit in the shadow of a hand: the strips in it are not
    in the light of the tube. It is neither a dark photo nor a reflection."""
    image = kit_image(STRIPS["free_chlorine"][2], between("ph", 1, 0.5), shadow=0.45)
    result = analyze(image, PROFILES["oto_phenol_red"], positions())
    assert result["quality"] == "poor"
    assert result["issues"][0] == "shadow"
    assert "dark" not in result["issues"]
    # The same kit in an even light, however dim, has no shadow.
    for brightness in (1.0, 0.7):
        even = kit_image(
            STRIPS["free_chlorine"][2], between("ph", 1, 0.5), brightness=brightness
        )
        found = analyze(even, PROFILES["oto_phenol_red"], positions())
        assert "shadow" not in found["issues"], brightness


def test_unmixed_reagent_says_shake() -> None:
    """A chlorine tube that changes from top to bottom: shake it."""
    image = kit_image(STRIPS["free_chlorine"][2], STRIPS["ph"][2], unmixed=True)
    result = analyze(image, OTO, positions())
    assert "shake_tube" in result["warnings"]
    mixed = analyze(
        kit_image(STRIPS["free_chlorine"][2], STRIPS["ph"][2]), OTO, positions()
    )
    assert "shake_tube" not in mixed["warnings"]


def test_high_chlorine_warns_about_the_ph() -> None:
    """At the top of the chlorine scale the pH tube may read false."""
    image = kit_image(STRIPS["free_chlorine"][4], STRIPS["ph"][2])
    result = analyze(image, OTO, positions())
    assert result["tubes"]["free_chlorine"]["value"] == pytest.approx(3.0, abs=0.05)
    assert "high_chlorine" in result["warnings"]
    # Deeper than the last strip: above the scale.
    result = analyze(kit_image((205, 150, 0), STRIPS["ph"][2]), OTO, positions())
    assert "above_scale_free_chlorine" in result["warnings"]
    assert "high_chlorine" in result["warnings"]
    assert "off_scale_free_chlorine" in result["issues"]
    assert result["tubes"]["free_chlorine"]["value"] == 3.0


def test_below_the_scale() -> None:
    """A tube paler than the first strip is below the scale."""
    result = analyze(kit_image((238, 238, 236), STRIPS["ph"][2]), OTO, positions())
    assert "below_scale_free_chlorine" in result["warnings"]
    assert "off_scale_free_chlorine" in result["issues"]
    assert result["tubes"]["free_chlorine"]["value"] == 0.3


def test_marks_off_the_strips() -> None:
    """Marks on the white of the kit: the strips cannot be told apart."""
    where = positions()
    where["ph"]["strips"] = [[0.9, y] for y in (0.8, 0.65, 0.5, 0.35, 0.2)]
    image = kit_image(STRIPS["free_chlorine"][2], STRIPS["ph"][2])
    result = analyze(image, OTO, where)
    assert result["quality"] == "poor"
    assert "strips_ph" in result["issues"]


def test_tube_that_matches_nothing() -> None:
    """A tube of a colour that is not on its scale."""
    image = kit_image(STRIPS["free_chlorine"][2], (40, 90, 200))
    result = analyze(image, OTO, positions())
    assert result["quality"] == "poor"
    assert "no_match_ph" in result["issues"]


def test_no_white_around() -> None:
    """Without white the photo is read as it is, and that is told."""
    image = kit_image(STRIPS["free_chlorine"][2], STRIPS["ph"][1])
    image[(image == 236).all(axis=2)] = (70, 110, 160)  # a blue table
    result = analyze(image, OTO, positions())
    assert result["white_balance"] == "none"
    assert "no_white" in result["warnings"]
    assert result["tubes"]["ph"]["value"] == pytest.approx(7.2, abs=0.03)


def test_noise_and_text_do_not_move_the_reading() -> None:
    """The median of a zone ignores the noise of the sensor."""
    rng = np.random.default_rng(7)
    image = kit_image(between("free_chlorine", 1, 0.5), between("ph", 2, 0.5))
    noisy = np.clip(image + rng.normal(0, 6, image.shape), 0, 255).astype(np.uint8)
    result = analyze(noisy, OTO, positions())
    assert result["quality"] == "good", result
    assert result["tubes"]["ph"]["value"] == pytest.approx(7.7, abs=0.05)
    assert result["tubes"]["free_chlorine"]["value"] == pytest.approx(0.75, abs=0.1)


def test_agreement() -> None:
    """A second reading agrees within the tolerance of the kit, on both tubes."""
    local = {"tubes": {"ph": {"value": 7.0}, "free_chlorine": {"value": 2.4}}}
    tolerances = {"ph": 0.2, "free_chlorine": 0.5}
    assert agreement(local, {"ph": 7.2, "free_chlorine": 2.0}, tolerances)
    assert not agreement(local, {"ph": 7.3, "free_chlorine": 2.4}, tolerances)
    assert not agreement(local, {"ph": 7.0, "free_chlorine": 3.0}, tolerances)
    assert not agreement(local, {"ph": 7.0, "free_chlorine": None}, tolerances)
