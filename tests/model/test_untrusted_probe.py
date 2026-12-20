"""A probe no dose may be worked out from, and the ORP a kit stands for."""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta

import pytest

from custom_components.poolwise.model.manual_chlorine import (
    OrpCurve,
    expected_orp,
    orp_error,
)
from custom_components.poolwise.model.probes import (
    CALIBRATION_CLEAR,
    CALIBRATION_MID,
    ORP_DEFAULTS,
    PH_DEFAULTS,
    UNRELIABLE_DECALIBRATED,
    UNRELIABLE_LOW_CONFIDENCE,
    UNRELIABLE_OVERDUE,
    ProbeHealth,
)

NOW = datetime(2026, 12, 20, 17, 0, tzinfo=UTC)
TODAY = NOW.date()


def test_expected_orp_of_a_free_chlorine() -> None:
    # 1 ppm of hypochlorous acid reads the zero of the curve.
    assert expected_orp(1.0, 5.0) == pytest.approx(684.0, abs=0.5)
    # 2.5 ppm at pH 7.0: 1.94 ppm of hypochlorous acid.
    assert expected_orp(2.5, 7.0) == pytest.approx(718.5, abs=0.5)
    # Less of it is active at a high pH.
    assert expected_orp(2.5, 8.0) < expected_orp(2.5, 7.0)
    assert expected_orp(0.0, 7.0) is None


def test_orp_error_against_a_kit() -> None:
    assert orp_error(294, 2.5, 7.0) == pytest.approx(-424.5, abs=0.5)
    assert orp_error(700, 2.5, 7.0) == pytest.approx(-18.5, abs=0.5)
    # With little chlorine a low ORP is what is expected: nothing to tell.
    assert orp_error(300, 0.2, 7.4) is None
    assert orp_error(100, 0.0, 7.4) is None
    # But a high one is not.
    assert orp_error(780, 0.2, 7.4) == pytest.approx(160, abs=3)


def test_the_learned_curve_is_the_one_compared_with() -> None:
    curve = OrpCurve()
    assert curve.error(600, 7.4, 1.0) == pytest.approx(600 - 655.7, abs=1)
    for _ in range(3):
        curve.add(600, 7.4, 1.0)
    assert curve.learned
    assert abs(curve.error(600, 7.4, 1.0)) < 25


def test_a_probe_is_unreliable_when_decalibrated_low_or_overdue() -> None:
    health = ProbeHealth(PH_DEFAULTS)
    assert health.unreliable(NOW, TODAY) is None

    # Against a kit: 8.28 where the water has 7.3.
    health.add_reference(NOW, 7.3, 8.28)
    assert health.unreliable(NOW, TODAY) == UNRELIABLE_DECALIBRATED
    health.log_calibration(NOW, CALIBRATION_MID, "manual")
    assert health.unreliable(NOW, TODAY) is None

    # A cleared calibration: low confidence.
    health.log_calibration(NOW, CALIBRATION_CLEAR, "manual")
    assert health.unreliable(NOW, TODAY) == UNRELIABLE_LOW_CONFIDENCE
    health.log_calibration(NOW, CALIBRATION_MID, "manual")

    # Overdue: a year and a month after the calibration (12 months).
    later = NOW + timedelta(days=396)
    assert health.confidence(later, later.date()) == "medium"
    assert health.unreliable(later, later.date()) == UNRELIABLE_OVERDUE

    # Never calibrated nor dated: nothing is known against it.
    assert ProbeHealth(PH_DEFAULTS).unreliable(NOW, date(2030, 1, 1)) is None


def test_the_kit_check_of_the_orp_only_fails_far_off() -> None:
    health = ProbeHealth(ORP_DEFAULTS)
    assert health.add_kit_check(NOW, -100.0, 150.0) == "ok"
    assert health.unreliable(NOW, TODAY) is None
    assert health.add_kit_check(NOW, -424.0, 150.0) == "fail"
    assert health.tests["reference"].detail == "free_chlorine"
    assert health.unreliable(NOW, TODAY) == UNRELIABLE_DECALIBRATED
    assert health.deviation(NOW) == -424.0
