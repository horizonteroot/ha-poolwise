"""Surface, mean depth and volume of the pool."""

from __future__ import annotations

import math

import pytest

from custom_components.poolwise.model.geometry import (
    PROFILE_FLAT_SLOPE_FLAT,
    PROFILE_UNIFORM,
    SHAPE_FREEFORM,
    SHAPE_L,
    SHAPE_OVAL,
    SHAPE_RECTANGULAR,
    SHAPE_ROUND,
    SOURCE_CALCULATED,
    SOURCE_LEARNED,
    SOURCE_MANUAL,
    PoolGeometry,
)

# 8 x 4 m, Roman steps at the shallow end, 1.05 to 1.6 m on a continuous slope.
EXAMPLE = PoolGeometry(
    shape=SHAPE_RECTANGULAR,
    length=8.0,
    width=4.0,
    depth_min=1.05,
    depth_max=1.6,
    steps_radius=1.25,
    steps_depth=0.6,
)


def test_example_pool_is_about_43_cubic_metres() -> None:
    assert EXAMPLE.main_surface == 32.0
    assert EXAMPLE.steps_area == pytest.approx(math.pi * 1.25**2 / 2)
    assert EXAMPLE.water_surface == pytest.approx(34.45, abs=0.01)
    assert EXAMPLE.basin_depth == pytest.approx(1.325)
    assert EXAMPLE.calculated_volume == pytest.approx(43.0, abs=2.0)
    assert EXAMPLE.volume() == (EXAMPLE.calculated_volume, SOURCE_CALCULATED)
    assert EXAMPLE.mean_depth() == pytest.approx(1.27, abs=0.01)


def test_rectangle_on_a_slope_without_extras() -> None:
    pool = PoolGeometry(
        shape=SHAPE_RECTANGULAR, length=8, width=4, depth_min=1.05, depth_max=1.6
    )
    assert pool.calculated_volume == pytest.approx(32 * 1.325)


def test_oval_and_round() -> None:
    oval = PoolGeometry(
        shape=SHAPE_OVAL, length=8, width=4, depth_min=1.2, depth_max=1.2
    )
    assert oval.main_surface == pytest.approx(math.pi * 8 * 4 / 4)
    assert oval.calculated_volume == pytest.approx(math.pi * 8 * 1.2)
    round_pool = PoolGeometry(shape=SHAPE_ROUND, diameter=4.6, depth_min=1.2)
    assert round_pool.main_surface == pytest.approx(math.pi * 2.3**2)
    assert round_pool.calculated_volume == pytest.approx(math.pi * 2.3**2 * 1.2)
    # A round pool needs its diameter, not a length and a width.
    assert PoolGeometry(shape=SHAPE_ROUND, length=4, width=4).main_surface is None


@pytest.mark.parametrize("shape", [SHAPE_L, SHAPE_FREEFORM])
def test_shapes_with_the_surface_by_hand(shape: str) -> None:
    pool = PoolGeometry(shape=shape, surface=40, depth_min=1.0, depth_max=2.0)
    assert pool.main_surface == 40
    assert pool.calculated_volume == pytest.approx(60.0)
    assert PoolGeometry(shape=shape, length=8, width=4).main_surface is None


def test_floor_profiles() -> None:
    base = {
        "shape": SHAPE_RECTANGULAR,
        "length": 10.0,
        "width": 5.0,
        "depth_min": 1.0,
        "depth_max": 2.0,
    }
    assert PoolGeometry(**base).basin_depth == pytest.approx(1.5)
    assert PoolGeometry(**base, profile=PROFILE_UNIFORM).basin_depth == 1.5
    # 30 % flat at 1 m, 20 % flat at 2 m and a slope over the other half.
    flats = PoolGeometry(
        **base,
        profile=PROFILE_FLAT_SLOPE_FLAT,
        shallow_percent=30,
        deep_percent=20,
    )
    assert flats.basin_depth == pytest.approx(0.3 * 1.0 + 0.2 * 2.0 + 0.5 * 1.5)
    assert flats.calculated_volume == pytest.approx(50 * 1.45)
    # A long deep end holds more water than the plain slope.
    deep = PoolGeometry(**base, profile=PROFILE_FLAT_SLOPE_FLAT, deep_percent=60)
    assert deep.basin_depth > 1.5
    # One depth is enough: the floor is then flat.
    assert PoolGeometry(
        shape=SHAPE_RECTANGULAR, length=6, width=3, depth_max=1.4
    ).calculated_volume == pytest.approx(18 * 1.4)


def test_steps_and_other_extras() -> None:
    plain = PoolGeometry(
        shape=SHAPE_RECTANGULAR, length=8, width=4, depth_min=1.0, depth_max=1.6
    )
    volume = plain.calculated_volume
    assert volume is not None
    by_surface = PoolGeometry(
        shape=SHAPE_RECTANGULAR,
        length=8,
        width=4,
        depth_min=1.0,
        depth_max=1.6,
        steps_surface=3.0,
        steps_depth=0.5,
    )
    assert by_surface.calculated_volume == pytest.approx(volume + 1.5)
    # Without a depth of their own the steps hold half the shallow depth.
    by_radius = PoolGeometry(
        shape=SHAPE_RECTANGULAR,
        length=8,
        width=4,
        depth_min=1.0,
        depth_max=1.6,
        steps_radius=1.0,
    )
    assert by_radius.calculated_volume == pytest.approx(volume + math.pi / 2 * 0.5)
    extra = PoolGeometry(
        shape=SHAPE_RECTANGULAR,
        length=8,
        width=4,
        depth_min=1.0,
        depth_max=1.6,
        extra_surface=2.0,
    )
    assert extra.water_surface == 34.0
    assert extra.calculated_volume == pytest.approx(34 * 1.3)


def test_the_volume_by_hand_wins_over_the_calculation() -> None:
    pool = PoolGeometry(
        shape=SHAPE_RECTANGULAR,
        length=8,
        width=4,
        depth_min=1.05,
        depth_max=1.6,
        manual_volume=45.0,
    )
    assert pool.calculated_volume == pytest.approx(42.4)
    assert pool.volume() == (45.0, SOURCE_MANUAL)
    # A learned volume is only used once the user accepted it.
    assert pool.volume(38.0) == (38.0, SOURCE_LEARNED)
    # The volume alone is a valid configuration.
    alone = PoolGeometry(manual_volume=50.0)
    assert alone.configured
    assert alone.volume() == (50.0, SOURCE_MANUAL)
    assert alone.water_surface is None


def test_nothing_entered_gives_no_volume() -> None:
    empty = PoolGeometry()
    assert not empty.configured
    assert empty.volume() == (None, None)
    assert empty.mean_depth() is None
    assert empty.turnover_hours() is None
    # A shape without a depth is not enough either.
    assert not PoolGeometry(shape=SHAPE_RECTANGULAR, length=8, width=4).configured


def test_turnover_time_from_the_flow_of_the_pump() -> None:
    pool = PoolGeometry(manual_volume=43.0, pump_flow=10.0)
    assert pool.turnover_hours() == pytest.approx(4.3)
    assert PoolGeometry(manual_volume=43.0).turnover_hours() is None


def test_signature_and_inputs() -> None:
    other = PoolGeometry(shape=SHAPE_RECTANGULAR, length=8, width=4, depth_min=1.2)
    assert EXAMPLE.signature() != other.signature()
    assert EXAMPLE.signature() == PoolGeometry(**EXAMPLE.inputs()).signature()
    assert EXAMPLE.inputs()["length"] == 8.0
    assert "diameter" not in EXAMPLE.inputs()
