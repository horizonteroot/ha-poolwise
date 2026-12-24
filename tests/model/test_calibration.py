"""Health of a probe from a calibration, intervals and the pH increaser."""

from __future__ import annotations

import pytest

from custom_components.poolwise.model.calibration import (
    CHECK_MAX_DAYS,
    CHECK_MAX_DAYS_LAB,
    HEALTH_FAIR,
    HEALTH_GOOD,
    HEALTH_UNKNOWN,
    HEALTH_WORN,
    INTERVAL_DRIFT,
    INTERVAL_HEALTH,
    INTERVAL_STABLE,
    INTERVAL_TYPE,
    POINT_FAILED,
    HealthThresholds,
    PointReading,
    assess,
    check_max_days,
    classify,
    combined_tolerance,
    increaser_amount,
    increaser_unit,
    near,
    next_check_interval,
    ph_slope,
    recalibration_interval,
    settled,
    stable,
)

THRESHOLDS = HealthThresholds()


def test_the_worn_probe_of_december() -> None:
    """2.5 years old: 8.08 in pH 7.00, and over 4 minutes to settle in pH 4."""
    points = [
        PointReading(7.0, 8.08, 90.0, after=7.0),
        PointReading(4.0, 4.65, 250.0, after=4.0),
    ]
    found = assess("ph", points, THRESHOLDS)
    assert found.health == HEALTH_WORN
    assert found.offset == pytest.approx(1.08)
    assert found.slope == pytest.approx(78.3, abs=0.1)
    assert found.response_s == 250.0


def test_a_healthy_probe() -> None:
    points = [
        PointReading(7.0, 7.02, 30.0, after=7.0),
        PointReading(4.0, 4.05, 40.0, after=4.0),
    ]
    found = assess("ph", points, THRESHOLDS)
    assert found.health == HEALTH_GOOD
    assert found.slope == pytest.approx(98.3, abs=0.1)
    assert found.offset == pytest.approx(0.02)


def test_the_slope_is_the_lowest_of_both_sides() -> None:
    points = [
        PointReading(7.0, 7.0, 10),
        PointReading(4.0, 4.3, 10),
        PointReading(10.0, 9.4, 10),
    ]
    # (4.3 - 7) / (4 - 7) = 90 % and (9.4 - 7) / (10 - 7) = 80 %.
    assert ph_slope(points) == pytest.approx(80.0)
    assert ph_slope(points[:2]) == pytest.approx(90.0)
    assert ph_slope([PointReading(7.0, 7.0, 10)]) is None


def test_the_slope_is_measured_from_the_midpoint_once_set() -> None:
    """The offset is not a lack of slope: 6.59 in pH 7 before it was set,
    6.99 after, and then 3.99 in pH 4 is a probe that answers in full."""
    points = [
        PointReading(7.0, 6.588, 40.0, after=6.994),
        PointReading(4.0, 3.989, 30.0, after=3.989),
    ]
    found = assess("ph", points, THRESHOLDS)
    assert found.slope == pytest.approx(100.2, abs=0.1)
    assert found.offset == pytest.approx(-0.412)
    assert found.health == HEALTH_GOOD


def test_a_doubtful_point_says_nothing_of_the_probe() -> None:
    mid = PointReading(7.0, 7.02, 30.0, after=7.0)
    low = PointReading(4.0, 4.05, 40.0, after=4.0)
    for doubtful in (
        # Still drifting when it was set anyway.
        PointReading(10.0, 8.52, 100.0, after=10.0, slow=True),
        # The reading afterwards never reached the standard.
        PointReading(10.0, 8.52, 20.0, after=8.55, status=POINT_FAILED),
        # Set by hand with the button of the controller.
        PointReading(10.0, 8.52, 20.0, after=10.0, manual=True),
    ):
        assert not doubtful.solid
        found = assess("ph", [mid, low, doubtful], THRESHOLDS)
        assert found.health == HEALTH_GOOD
        assert found.slope == pytest.approx(98.3, abs=0.1)
        assert found.response_s == 40.0
    # With no point to rely on, nothing is known; and none without a midpoint.
    assert assess("ph", [doubtful], THRESHOLDS).health == HEALTH_UNKNOWN
    failed_mid = PointReading(7.0, 6.6, 30.0, after=6.6, status=POINT_FAILED)
    assert ph_slope([failed_mid, low]) is None


def test_the_first_point_of_a_new_probe_may_take_its_time() -> None:
    """A probe out of its storage solution wakes up slowly: 190 s once."""
    points = [
        PointReading(7.0, 6.588, 190.0, after=6.994),
        PointReading(4.0, 3.989, 30.0, after=3.989),
    ]
    assert assess("ph", points, THRESHOLDS).health == HEALTH_WORN
    found = assess("ph", points, THRESHOLDS, new_probe=True)
    assert found.health == HEALTH_GOOD
    assert found.response_s == 30.0
    # A later point that slow does count.
    points[1].response_s = 190.0
    assert assess("ph", points, THRESHOLDS, new_probe=True).health == HEALTH_WORN


def test_readings_with_the_calibration_of_another_probe() -> None:
    """The controller still held the calibration of the probe before:
    neither offset nor slope, the response time alone."""
    points = [
        PointReading(7.0, 6.588, 40.0, after=6.994),
        PointReading(4.0, 5.326, 30.0, after=3.989),
    ]
    found = assess("ph", points, THRESHOLDS, raw=False)
    assert (found.offset, found.slope) == (None, None)
    assert found.health == HEALTH_GOOD
    assert found.response_s == 40.0


def test_the_worse_of_slope_and_response_decides() -> None:
    assert classify(95, 30, THRESHOLDS) == HEALTH_GOOD
    assert classify(85, 30, THRESHOLDS) == HEALTH_FAIR
    assert classify(95, 120, THRESHOLDS) == HEALTH_FAIR
    assert classify(95, 200, THRESHOLDS) == HEALTH_WORN
    assert classify(None, None, THRESHOLDS) == HEALTH_UNKNOWN
    # An ORP probe has no slope: only its response.
    assert classify(None, 30, THRESHOLDS) == HEALTH_GOOD


def test_orp_offset_against_its_standard() -> None:
    found = assess("orp", [PointReading(225.0, 262.0, 45.0)], THRESHOLDS)
    assert found.offset == pytest.approx(37.0)
    assert found.slope is None
    assert found.health == HEALTH_GOOD


def test_a_point_that_never_settled_is_not_held_against_the_probe() -> None:
    found = assess("orp", [PointReading(225.0, 226.0, 20.0, slow=True)], THRESHOLDS)
    assert found.health == HEALTH_UNKNOWN
    # One that settled, but took over three minutes, is.
    found = assess("orp", [PointReading(225.0, 226.0, 200.0)], THRESHOLDS)
    assert found.health == HEALTH_WORN


def test_settled_needs_a_flat_window_of_fresh_readings() -> None:
    flat = [(float(t), 7.0, t // 10) for t in range(0, 61, 5)]
    assert settled(flat, 60, 0.01, 3)
    # Not a whole window yet.
    assert not settled(flat[:-1], 60, 0.01, 3)
    # Creeping 0.02 every 10 s, as a probe that is not there yet.
    creeping = [(float(t), 8.4 + 0.002 * t, t // 10) for t in range(0, 61, 5)]
    assert not settled(creeping, 60, 0.01, 3)
    assert not settled(creeping, 60, 0.02, 3)
    # Only what is inside the window counts.
    late = [(float(t), 9.0 if t < 30 else 10.0, t // 10) for t in range(0, 91, 5)]
    assert settled(late, 60, 0.01, 3)
    # A sensor that has not reported again looks stable, and says nothing.
    silent = [(float(t), 7.0, 0) for t in range(0, 61, 5)]
    assert not settled(silent, 60, 0.01, 3)
    assert settled(silent, 60, 0.01, 0)
    assert not settled([], 60, 0.01, 0)


def test_near_the_standard() -> None:
    assert near(10.009, 10.0, 0.1)
    assert not near(8.55, 10.0, 0.1)
    assert near(224.6, 225.0, 10)
    assert not near(None, 225.0, 10)


def test_stable() -> None:
    assert stable([7.01, 7.02, 7.01], 0.02)
    assert not stable([7.01, 7.05], 0.02)
    assert not stable([7.0], 0.02)


def test_the_interval_follows_the_drift() -> None:
    base = 365.0
    # No checks: the usual one.
    assert recalibration_interval(base, HEALTH_GOOD, [], 0.2) == (base, INTERVAL_TYPE)
    # 0.1 pH in 30 days: 0.8 * 0.2 / (0.1 / 30) = 48 days.
    days, reason = recalibration_interval(base, HEALTH_GOOD, [(30, 0.1)], 0.2)
    assert reason == INTERVAL_DRIFT
    assert days == pytest.approx(48.0)
    # Never sooner than two weeks.
    days, _ = recalibration_interval(base, HEALTH_GOOD, [(4, 0.2)], 0.2)
    assert days == 14.0
    # A check too soon after the calibration says nothing of the drift.
    assert recalibration_interval(base, HEALTH_GOOD, [(1, 0.15)], 0.2)[1] == (
        INTERVAL_TYPE
    )


def test_a_steady_probe_goes_longer_and_a_worn_one_shorter() -> None:
    base = 365.0
    checks = [(40, 0.03), (120, 0.05)]
    assert recalibration_interval(base, HEALTH_GOOD, checks, 0.2) == (
        pytest.approx(547.5),
        INTERVAL_STABLE,
    )
    assert recalibration_interval(base, HEALTH_WORN, [], 0.2) == (
        pytest.approx(182.5),
        INTERVAL_HEALTH,
    )
    assert recalibration_interval(base, HEALTH_FAIR, checks, 0.2) == (
        pytest.approx(273.75),
        INTERVAL_HEALTH,
    )


def test_checks_double_while_the_probe_agrees() -> None:
    assert next_check_interval(14, True, 14, 60) == 28
    assert next_check_interval(28, True, 14, 60) == 56
    assert next_check_interval(56, True, 14, 60) == 60
    assert next_check_interval(60, False, 14, 60) == 14
    assert check_max_days("atlas_lab") == CHECK_MAX_DAYS_LAB == 60
    assert check_max_days("atlas_consumer") == CHECK_MAX_DAYS == 30


def test_the_doubt_of_the_kit_widens_the_tolerance() -> None:
    assert combined_tolerance(0.2, 0.2) == pytest.approx(0.283, abs=0.001)
    assert combined_tolerance(0.2, 0.0) == 0.2


def test_ph_increaser_for_this_pool() -> None:
    # pH 7.0 to 7.4 in 43.7 m3: 0.3 at a time with 200 g/10 m3 for +0.2.
    assert increaser_amount(43.7, 7.0, 7.4, "sodium_carbonate", None) == 1310.0
    # The dose of the label, when given.
    assert increaser_amount(43.7, 7.1, 7.2, "sodium_carbonate", 150) == 330.0
    # Already there: nothing.
    assert increaser_amount(43.7, 7.4, 7.4, "sodium_carbonate", None) == 0.0
    # Bicarbonate moves the pH much less.
    assert increaser_amount(10, 7.0, 7.2, "sodium_bicarbonate", None) == 500.0


def test_liquid_ph_increaser_in_millilitres() -> None:
    # 350 mL per 10 m3 for +0.2 (3.5 L per 100 m3): 0.3 at a time, to 50 mL.
    assert increaser_amount(43.7, 7.0, 7.4, "liquid_alkaline", None) == 2300.0
    assert increaser_amount(43.7, 7.0, 7.4, "liquid_alkaline", 350) == 2300.0
    # +0.2 is about a litre and a half in this pool.
    assert increaser_amount(43.7, 7.2, 7.4, "liquid_alkaline", None) == 1550.0
    # Never less than a step of 50 mL, and nothing when already there.
    assert increaser_amount(5, 7.38, 7.4, "liquid_alkaline", None) == 50.0
    assert increaser_amount(43.7, 7.4, 7.4, "liquid_alkaline", None) == 0.0
    assert increaser_unit("liquid_alkaline") == "mL"
    assert increaser_unit("sodium_carbonate") == "g"
