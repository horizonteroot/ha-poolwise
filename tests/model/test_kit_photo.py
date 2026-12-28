"""Reading a comparator kit from a photo: colour, value and quality."""

from __future__ import annotations

import numpy as np
import pytest

from custom_components.poolwise.model.kit_photo import (
    MIN_STRIP_PX,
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
from tests.kit_images import (
    STRIPS,
    between,
    kit_image,
    kit_photo,
    liquid,
    positions,
)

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
    # Amber, well past the last strip: above the scale, and no value.
    result = analyze(kit_image((205, 150, 0), STRIPS["ph"][2]), OTO, positions())
    assert result["tubes"]["free_chlorine"]["value"] is None
    assert result["tubes"]["free_chlorine"]["above"] == 3.0
    assert "above_scale_free_chlorine" in result["warnings"]
    assert "high_chlorine" in result["warnings"]
    assert "off_scale_free_chlorine" in result["issues"]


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


# --- the kit as it is photographed: turned, small, deeper than its print -----
CHLORINE = liquid("free_chlorine", 2, 0.5)  # 1.25 ppm
PH = liquid("ph", 0, 0.75, 1.4)  # pH 7.1, deeper in colour than the strips


@pytest.mark.parametrize("angle", [0.0, 37.0, 90.0, 180.0, 270.0])
def test_zones_follow_the_marks(angle: float) -> None:
    """The zone of a tube runs along the tube, however the photo is turned:
    a tube that lies on its side is not read across its glass."""
    image, marks, strip = kit_photo(CHLORINE, PH, angle=angle)
    result = analyze(image, OTO, marks)
    assert result["quality"] == "good", result["issues"]
    assert result["tubes"]["ph"]["value"] == pytest.approx(7.1, abs=0.05)
    assert result["tubes"]["free_chlorine"]["value"] == pytest.approx(1.25, abs=0.1)
    assert result["warnings"] == []
    assert result["strip_px"] == pytest.approx(strip, rel=0.05)


@pytest.mark.parametrize("angle", [0.0, 37.0, 90.0, 200.0])
def test_unmixed_is_measured_along_the_tube(angle: float) -> None:
    """Shake the tube: only when the colour changes along it, at any turn."""
    image, marks, _ = kit_photo(CHLORINE, PH, angle=angle, unmixed="free_chlorine")
    assert "shake_tube" in analyze(image, OTO, marks)["warnings"]
    image, marks, _ = kit_photo(CHLORINE, PH, angle=angle)
    assert "shake_tube" not in analyze(image, OTO, marks)["warnings"]


@pytest.mark.parametrize("scale", [0.2, 0.15])
def test_too_few_pixels_is_never_a_good_reading(scale: float) -> None:
    """A strip of a few pixels: doubtful, get closer. Both tubes."""
    image, marks, strip = kit_photo(CHLORINE, PH, scale=scale)
    assert strip < MIN_STRIP_PX
    result = analyze(image, OTO, marks)
    assert result["quality"] == "poor"
    assert result["issues"] == ["small"]
    assert {tube["quality"] for tube in result["tubes"].values()} == {"poor"}
    # What could be read is still there, to correct and log as doubtful.
    assert result["tubes"]["ph"]["value"] is not None


def test_a_blurred_photo_is_doubtful() -> None:
    """Edges several pixels wide: the strips run into their neighbours."""
    image, marks, _ = kit_photo(CHLORINE, PH, scale=0.5, blur=6)
    result = analyze(image, OTO, marks)
    assert result["quality"] == "poor"
    assert result["issues"] == ["blurred"]
    assert {tube["quality"] for tube in result["tubes"].values()} == {"poor"}
    sharp, marks, _ = kit_photo(CHLORINE, PH, scale=0.5, blur=1)
    assert analyze(sharp, OTO, marks)["quality"] == "good"


def test_one_doubtful_tube_leaves_the_other_good() -> None:
    """A reflection on the pH tube, or a shadow on the chlorine scale: the
    other value is still a good one, and the marks at fault are named."""
    image, marks, _ = kit_photo(CHLORINE, PH, angle=37.0, glare="ph")
    result = analyze(image, OTO, marks)
    assert result["quality"] == "poor"
    assert result["issues"] == ["glare_ph"]
    assert result["marks"] == {"glare_ph": ["ph:-1"]}
    assert result["tubes"]["ph"]["quality"] == "poor"
    assert result["tubes"]["free_chlorine"]["quality"] == "good"
    assert result["tubes"]["free_chlorine"]["value"] == pytest.approx(1.25, abs=0.1)

    image, marks, _ = kit_photo(CHLORINE, PH, angle=37.0, shadow="free_chlorine")
    result = analyze(image, OTO, marks)
    assert result["issues"][0] == "shadow_free_chlorine"
    assert result["marks"]["shadow_free_chlorine"] == [
        f"free_chlorine:{index}" for index in range(5)
    ]
    assert result["tubes"]["free_chlorine"]["quality"] == "poor"
    assert result["tubes"]["ph"]["quality"] == "good"
    assert result["tubes"]["ph"]["value"] == pytest.approx(7.1, abs=0.05)


@pytest.mark.parametrize("depth", [0.6, 1.0, 1.8])
def test_phenol_red_is_read_by_its_hue(depth: float) -> None:
    """A liquid paler or deeper than the print, of the same hue: the same
    pH, not a tube that matches nothing. The doubt is not made smaller."""
    image, marks, _ = kit_photo(CHLORINE, liquid("ph", 2, 0.5, depth))
    tube = analyze(image, OTO, marks)["tubes"]["ph"]
    assert tube["issues"] == []
    assert tube["quality"] == "good"
    assert tube["value"] == pytest.approx(7.7, abs=0.05)
    plain, marks, _ = kit_photo(CHLORINE, liquid("ph", 2, 0.5))
    assert (
        tube["uncertainty"] >= analyze(plain, OTO, marks)["tubes"]["ph"]["uncertainty"]
    )


@pytest.mark.parametrize(
    ("colour", "issue"),
    [
        ((40, 90, 200), "no_match_ph"),  # a hue that is not on the scale
        ((200, 196, 194), "no_match_ph"),  # too dull to tell its hue
        ((90, 170, 90), "off_scale_ph"),  # past the yellow end of the scale
    ],
)
def test_phenol_red_still_rejects_what_is_not_on_the_scale(
    colour: tuple[int, int, int], issue: str
) -> None:
    """A hue off the scale, or a colour too dull for a hue, is not read."""
    image, marks, _ = kit_photo(CHLORINE, colour)
    result = analyze(image, OTO, marks)
    assert issue in result["issues"]
    assert result["marks"][issue] == ["ph:-1"]
    assert result["tubes"]["ph"]["quality"] == "poor"
    assert result["tubes"]["free_chlorine"]["quality"] == "good"


@pytest.mark.parametrize("depth", [1.3, 1.6])
def test_chlorine_deeper_than_its_last_strip_is_open_at_the_top(depth: float) -> None:
    """Depth says 3.0 or more and the hue cannot tell 1.5 from 3.0: no sure
    3.0 and no cap at 3.0 either, "1.5 or more" and an empty value. The pH
    is not doubted for it, but a very high chlorine is warned of."""
    image, marks, _ = kit_photo(liquid("free_chlorine", 3, 1.0, depth), PH)
    result = analyze(image, OTO, marks)
    tube = result["tubes"]["free_chlorine"]
    assert tube["value"] is None
    assert tube["range"] == [1.5, None]
    assert "above" not in tube
    assert tube["issues"] == ["range"]
    assert tube["quality"] == "poor"
    assert result["issues"] == ["range_free_chlorine"]
    assert result["warnings"] == ["maybe_high_chlorine"]
    assert result["tubes"]["ph"]["quality"] == "good"
    assert result["tubes"]["ph"]["value"] == pytest.approx(7.1, abs=0.05)
    # As deep as the strip itself: that strip.
    image, marks, _ = kit_photo(liquid("free_chlorine", 3, 1.0), PH)
    tube = analyze(image, OTO, marks)["tubes"]["free_chlorine"]
    assert tube["value"] == pytest.approx(3.0, abs=0.05)
    assert "range" not in tube
    assert tube["quality"] == "good"


def test_colours_for_the_comparison_by_eye() -> None:
    """The colour of each liquid and of each strip, to show side by side."""
    image, marks, _ = kit_photo(CHLORINE, PH)
    result = analyze(image, OTO, marks)
    for key in ("free_chlorine", "ph"):
        tube = result["tubes"][key]
        assert len(tube["strips"]) == 5
        for colour in [tube["colour"], *tube["strips"]]:
            assert len(colour) == 7 and colour.startswith("#")
            int(colour[1:], 16)
    # The yellow of the chlorine strips deepens: less blue in each one.
    blues = [int(c[5:7], 16) for c in result["tubes"]["free_chlorine"]["strips"]]
    assert blues == sorted(blues, reverse=True)


# OTO with more chlorine than its scale has: amber, orange and brown.
AMBER = (205, 140, 15)
ORANGE = (200, 100, 15)
BROWN = (150, 85, 30)
DARK_BROWN = (120, 70, 30)


@pytest.mark.parametrize("colour", [AMBER, ORANGE, BROWN, DARK_BROWN])
@pytest.mark.parametrize(("angle", "scale"), [(0.0, 1.0), (37.0, 0.5), (180.0, 1.0)])
def test_chlorine_turned_orange_is_above_the_scale(
    colour: tuple[int, int, int], angle: float, scale: float
) -> None:
    """A chlorine tube gone from yellow towards orange: more than the last
    strip, never a value, and a pH that cannot be trusted next to it."""
    image, marks, _ = kit_photo(colour, PH, angle=angle, scale=scale)
    result = analyze(image, OTO, marks)
    chlorine, ph = result["tubes"]["free_chlorine"], result["tubes"]["ph"]
    assert chlorine["value"] is None
    assert chlorine["uncertainty"] is None
    assert chlorine["above"] == 3.0
    assert "range" not in chlorine
    assert "nearest" not in chlorine
    assert chlorine["quality"] == "poor"
    assert chlorine["issues"] == ["off_scale"]
    assert result["warnings"] == [
        "above_scale_free_chlorine",
        "high_chlorine",
        "dilute",
    ]
    # The pH keeps what its colour says, as a doubtful value with its reason.
    assert ph["value"] == pytest.approx(7.1, abs=0.05)
    assert ph["quality"] == "poor"
    assert ph["issues"] == ["high_chlorine"]
    assert result["issues"] == ["off_scale_free_chlorine", "high_chlorine_ph"]
    assert result["marks"]["high_chlorine_ph"] == ["ph:-1"]
    assert result["quality"] == "poor"


@pytest.mark.parametrize("colour", [(60, 170, 90), (70, 110, 200), (150, 150, 150)])
def test_chlorine_that_is_not_on_its_scale_has_no_value(
    colour: tuple[int, int, int],
) -> None:
    """A colour that is none of the scale: not the strip most like it."""
    image, marks, _ = kit_photo(colour, PH)
    result = analyze(image, OTO, marks)
    chlorine = result["tubes"]["free_chlorine"]
    assert chlorine["value"] is None
    assert chlorine["uncertainty"] is None
    assert "nearest" not in chlorine
    assert "above" not in chlorine
    assert chlorine["issues"] == ["no_match"]
    assert result["issues"] == ["no_match_free_chlorine"]
    assert result["warnings"] == []
    assert result["tubes"]["ph"]["quality"] == "good"


@pytest.mark.parametrize(
    ("low", "share"),
    [(low, share) for low in range(4) for share in (0.0, 0.5)] + [(3, 1.0)],
)
@pytest.mark.parametrize("angle", [0.0, 37.0])
def test_chlorine_on_its_scale_is_read_as_before(
    low: int, share: float, angle: float
) -> None:
    """Inside the scale nothing changes: a value, and a good one."""
    image, marks, _ = kit_photo(liquid("free_chlorine", low, share), PH, angle=angle)
    result = analyze(image, OTO, marks)
    chlorine = result["tubes"]["free_chlorine"]
    scale = OTO.tube("free_chlorine").scale
    step = scale[low + 1] - scale[low]
    expected = scale[low] + share * step
    assert chlorine["value"] == pytest.approx(expected, abs=0.12 * step + 0.02)
    assert chlorine["quality"] == "good"
    assert "above" not in chlorine
    assert "range" not in chlorine
    assert result["issues"] == []
    assert [w for w in result["warnings"] if w != "high_chlorine"] == []
    assert result["tubes"]["ph"]["quality"] == "good"
