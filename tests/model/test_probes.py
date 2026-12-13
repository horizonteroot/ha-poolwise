"""Probe health: life, calibrations, the five tests and the confidence."""

from __future__ import annotations

from dataclasses import replace
from datetime import UTC, date, datetime, timedelta

import pytest

from custom_components.poolwise.model.probes import (
    CALIBRATION_CLEAR,
    CALIBRATION_HIGH,
    CALIBRATION_LOW,
    CALIBRATION_MID,
    CALIBRATION_SINGLE,
    CONFIDENCE_HIGH,
    CONFIDENCE_LOW,
    CONFIDENCE_MEDIUM,
    ORP_DEFAULTS,
    PH_DEFAULTS,
    PROBE_ORP,
    PROBE_PH,
    RESULT_FAIL,
    RESULT_OK,
    RESULT_UNKNOWN,
    RESULT_WARN,
    TEST_CALIBRATION,
    TEST_LIFE,
    TEST_MODEL,
    TEST_REFERENCE,
    TEST_SECONDARY,
    TEST_SIGNAL,
    TEST_VERIFICATION,
    TYPE_ATLAS_INDUSTRIAL,
    TYPE_ATLAS_LAB,
    ProbeHealth,
    ProbeSettings,
    calibration_kind,
)

NOW = datetime(2026, 7, 1, 10, 0, tzinfo=UTC)
TODAY = NOW.date()
MINUTE = timedelta(minutes=1)


def _ph() -> ProbeHealth:
    health = ProbeHealth(PH_DEFAULTS)
    health.new_probe(TODAY)
    return health


def _feed(health: ProbeHealth, start: datetime, values: list[float]) -> datetime:
    now = start
    for value in values:
        now += MINUTE
        health.feed(now, value)
    return now


@pytest.mark.parametrize(
    ("probe", "probe_type", "life", "recalibration"),
    [
        (PROBE_PH, "atlas_consumer", 15, 12),
        (PROBE_PH, TYPE_ATLAS_LAB, 30, 12),
        (PROBE_PH, TYPE_ATLAS_INDUSTRIAL, 48, 12),
        (PROBE_ORP, "atlas_consumer", 15, 3),
        (PROBE_ORP, TYPE_ATLAS_LAB, 24, 12),
        (PROBE_ORP, TYPE_ATLAS_INDUSTRIAL, 48, 12),
    ],
)
def test_typical_life_and_recalibration(
    probe: str, probe_type: str, life: float, recalibration: float
) -> None:
    settings = ProbeSettings(probe=probe, probe_type=probe_type)
    assert settings.life_days == pytest.approx(life * 30.44)
    assert settings.recalibration_days == pytest.approx(recalibration * 30.44)
    custom = replace(settings, life_months=20, recalibration_months=2)
    assert custom.life_days == pytest.approx(20 * 30.44)
    assert custom.recalibration_days == pytest.approx(2 * 30.44)


@pytest.mark.parametrize(
    ("probe", "entity_id", "kind"),
    [
        (PROBE_PH, "button.pool_controller_ph_calibrate_low_4", CALIBRATION_LOW),
        (PROBE_PH, "button.pool_controller_ph_calibrate_mid_7", CALIBRATION_MID),
        (PROBE_PH, "button.pool_controller_ph_calibrate_high_10", CALIBRATION_HIGH),
        (PROBE_PH, "button.pool_controller_ph_clear_calibration", CALIBRATION_CLEAR),
        (PROBE_PH, "button.pool_controller_ph_verify_calibration", None),
        (PROBE_ORP, "button.pool_controller_orp_calibrate", CALIBRATION_SINGLE),
        (PROBE_ORP, "button.pool_controller_orp_clear_calibration", CALIBRATION_CLEAR),
    ],
)
def test_calibration_kind_from_the_button_name(
    probe: str, entity_id: str, kind: str | None
) -> None:
    assert calibration_kind(probe, entity_id) == kind


def test_age_life_and_calibration_dates() -> None:
    health = ProbeHealth(PH_DEFAULTS)
    assert health.age_days(TODAY) is None
    assert health.results(NOW, TODAY)[TEST_LIFE].status == RESULT_UNKNOWN
    assert health.confidence(NOW, TODAY) == CONFIDENCE_HIGH

    health.new_probe(date(2026, 1, 1))
    assert health.age_days(TODAY) == 181
    assert health.life_remaining(TODAY) == pytest.approx(100 * (1 - 181 / 456.6))
    assert health.calibration_due_days(TODAY) == pytest.approx(365.28 - 181)

    # A calibration restarts the count; the life goes on.
    health.log_calibration(NOW - timedelta(days=10), CALIBRATION_MID, "button")
    assert health.calibration_due_days(TODAY) == pytest.approx(365.28 - 10)
    assert health.age_days(TODAY) == 181


def test_overdue_calibration_and_expired_life_lower_the_confidence() -> None:
    health = ProbeHealth(PH_DEFAULTS)
    health.new_probe(TODAY - timedelta(days=400))
    results = health.results(NOW, TODAY)
    assert results[TEST_CALIBRATION].status == RESULT_WARN
    assert results[TEST_CALIBRATION].detail == "overdue"
    assert health.confidence(NOW, TODAY) == CONFIDENCE_MEDIUM

    health.new_probe(TODAY - timedelta(days=500))
    results = health.results(NOW, TODAY)
    assert results[TEST_LIFE].detail == "expired"
    # Two warnings together: not trusted.
    assert health.confidence(NOW, TODAY) == CONFIDENCE_LOW


def test_cleared_calibration_is_a_failure_until_calibrated_again() -> None:
    health = _ph()
    health.log_calibration(NOW, CALIBRATION_CLEAR, "button")
    assert health.results(NOW, TODAY)[TEST_CALIBRATION].detail == "cleared"
    assert health.confidence(NOW, TODAY) == CONFIDENCE_LOW
    health.log_calibration(NOW + MINUTE, CALIBRATION_MID, "button")
    assert health.confidence(NOW + MINUTE, TODAY) == CONFIDENCE_HIGH


@pytest.mark.parametrize(
    ("reading", "status", "confidence"),
    [
        (7.45, RESULT_OK, CONFIDENCE_HIGH),
        (7.55, RESULT_WARN, CONFIDENCE_MEDIUM),
        (7.75, RESULT_FAIL, CONFIDENCE_LOW),
        (7.05, RESULT_FAIL, CONFIDENCE_LOW),
    ],
)
def test_reference_reading(reading: float, status: str, confidence: str) -> None:
    health = _ph()
    assert health.add_reference(NOW, 7.4, reading) == status
    assert health.confidence(NOW, TODAY) == confidence
    assert health.deviation(NOW) == pytest.approx(reading - 7.4)


def test_reference_expires_and_a_calibration_clears_it() -> None:
    health = _ph()
    health.add_reference(NOW, 7.4, 7.8)
    later = NOW + timedelta(days=31)
    assert health.confidence(later, later.date()) == CONFIDENCE_HIGH
    assert health.deviation(later) is None

    health.add_reference(NOW, 7.4, 7.8)
    health.log_calibration(NOW + MINUTE, CALIBRATION_MID, "manual")
    assert health.tests[TEST_REFERENCE].status == RESULT_UNKNOWN
    assert health.confidence(NOW + MINUTE, TODAY) == CONFIDENCE_HIGH


def test_standard_solution_check() -> None:
    health = ProbeHealth(ORP_DEFAULTS)
    health.new_probe(TODAY)
    assert health.add_verification(NOW, 225, 230) == RESULT_OK
    assert health.add_verification(NOW, 225, 255) == RESULT_WARN
    assert health.add_verification(NOW, 225, 290) == RESULT_FAIL
    assert health.tests[TEST_VERIFICATION].value == pytest.approx(65)
    assert health.confidence(NOW, TODAY) == CONFIDENCE_LOW


def test_secondary_probe_needs_a_sustained_difference() -> None:
    health = _ph()
    now = NOW
    # Agreement.
    health.feed_secondary(now, 7.4, 7.3)
    assert health.tests[TEST_SECONDARY].status == RESULT_OK
    # A difference above the threshold, but only for a while: nothing yet.
    for _ in range(100):
        now += MINUTE
        health.feed_secondary(now, 7.4, 7.0)
    assert health.tests[TEST_SECONDARY].status == RESULT_OK
    # Agreement in between starts the count again.
    now += MINUTE
    health.feed_secondary(now, 7.4, 7.35)
    for _ in range(100):
        now += MINUTE
        health.feed_secondary(now, 7.4, 7.0)
    assert health.tests[TEST_SECONDARY].status == RESULT_OK
    for _ in range(25):
        now += MINUTE
        health.feed_secondary(now, 7.4, 7.0)
    assert health.tests[TEST_SECONDARY].status == RESULT_WARN
    assert health.tests[TEST_SECONDARY].value == pytest.approx(0.4)
    assert health.confidence(now, TODAY) == CONFIDENCE_MEDIUM
    assert health.deviation(now) == pytest.approx(0.4)


def test_secondary_probe_large_drift_fails() -> None:
    health = _ph()
    now = NOW
    for _ in range(125):
        now += MINUTE
        health.feed_secondary(now, 8.1, 7.4)
    assert health.tests[TEST_SECONDARY].status == RESULT_FAIL
    assert health.confidence(now, TODAY) == CONFIDENCE_LOW
    # Missing data changes nothing.
    health.feed_secondary(now + MINUTE, None, 7.4)
    health.feed_secondary(now + MINUTE, 8.1, None)
    assert health.tests[TEST_SECONDARY].status == RESULT_FAIL


def test_flat_reading_fails_the_signal() -> None:
    health = ProbeHealth(replace(PH_DEFAULTS, flat_hours=2))
    health.new_probe(TODAY)
    now = _feed(health, NOW, [7.4] * 119)
    assert health.tests[TEST_SIGNAL].status != RESULT_FAIL
    now = _feed(health, now, [7.4] * 3)
    assert health.tests[TEST_SIGNAL].status == RESULT_FAIL
    assert health.tests[TEST_SIGNAL].detail == "flat"
    assert health.confidence(now, TODAY) == CONFIDENCE_LOW
    # The reading moves again: the signal is alive.
    now = _feed(health, now, [7.4 + 0.01 * (i % 3) for i in range(25)])
    assert health.tests[TEST_SIGNAL].status == RESULT_OK


def test_time_with_the_pump_stopped_is_not_flat_time() -> None:
    health = ProbeHealth(replace(PH_DEFAULTS, flat_hours=2))
    health.new_probe(TODAY)
    now = _feed(health, NOW, [7.4] * 30)
    # Twelve hours with no valid reading, then the same value again.
    now = _feed(health, now + timedelta(hours=12), [7.4] * 30)
    assert health.tests[TEST_SIGNAL].status != RESULT_FAIL


def test_noisy_signal_is_a_warning() -> None:
    health = _ph()
    now = _feed(health, NOW, [7.0, 7.8] * 10)
    assert health.tests[TEST_SIGNAL].status == RESULT_WARN
    assert health.tests[TEST_SIGNAL].detail == "noisy"
    now = _feed(health, now, [7.4 + 0.01 * (i % 2) for i in range(20)])
    assert health.tests[TEST_SIGNAL].status == RESULT_OK


def _settle(health: ProbeHealth, now: datetime, minutes: int) -> datetime:
    """A dose that takes this many minutes to settle."""
    health.settle.start(now)
    start = 7.6
    for minute in range(minutes):
        now += MINUTE
        health.feed(now, start - 0.2 * (minute + 1) / minutes)
    for step in range(12):
        now += MINUTE
        health.feed(now, 7.4 + 0.01 * (step % 2))
    return now


def test_settling_time_is_learned_and_a_slow_probe_is_a_warning() -> None:
    health = _ph()
    now = NOW
    for _ in range(6):
        now = _settle(health, now, 20)
    assert len(health.settling) == 6
    assert health.settling[0] == pytest.approx(20, abs=2)
    assert health.learned_mixing_minutes() == pytest.approx(35, abs=3)
    assert health.tests[TEST_SIGNAL].status == RESULT_OK
    # The probe ages: it now needs three times as long.
    for _ in range(3):
        now = _settle(health, now, 60)
    assert health.tests[TEST_SIGNAL].status == RESULT_WARN
    assert health.tests[TEST_SIGNAL].detail == "slow"


def test_ph_falling_with_no_acid_dosed_is_incoherent() -> None:
    health = _ph()
    values = [7.6 - 0.4 * i / 420 + 0.01 * (i % 2) for i in range(420)]
    now = _feed(health, NOW, values)
    assert health.tests[TEST_MODEL].status == RESULT_WARN
    assert health.tests[TEST_MODEL].detail == "impossible_trend"
    assert health.confidence(now, TODAY) == CONFIDENCE_MEDIUM


def test_ph_falling_after_a_dose_is_expected() -> None:
    health = _ph()
    now = NOW
    for _ in range(4):
        health.product_dosed()
        values = [7.6 - 0.1 * i / 100 + 0.01 * (i % 2) for i in range(100)]
        now = _feed(health, now, values)
    assert health.tests[TEST_MODEL].status == RESULT_UNKNOWN


def test_ph_rising_by_itself_is_natural() -> None:
    health = _ph()
    values = [7.2 + 0.5 * i / 600 for i in range(600)]
    _feed(health, NOW, values)
    assert health.tests[TEST_MODEL].status == RESULT_UNKNOWN


def test_doses_without_answer_are_a_warning_until_one_works() -> None:
    health = _ph()
    health.dose_assessed(NOW, "effective")
    assert health.tests[TEST_MODEL].status == RESULT_UNKNOWN
    health.dose_assessed(NOW, "no_effect")
    assert health.tests[TEST_MODEL].status == RESULT_WARN
    health.dose_assessed(NOW + MINUTE, "effective")
    assert health.tests[TEST_MODEL].status == RESULT_OK


def test_two_warnings_make_the_confidence_low() -> None:
    health = _ph()
    health.add_reference(NOW, 7.4, 7.55)
    assert health.confidence(NOW, TODAY) == CONFIDENCE_MEDIUM
    health.dose_assessed(NOW, "reversed")
    assert health.confidence(NOW, TODAY) == CONFIDENCE_LOW


def test_new_probe_forgets_everything() -> None:
    health = _ph()
    health.add_reference(NOW, 7.4, 7.9)
    health.log_calibration(NOW, CALIBRATION_CLEAR, "button")
    health.new_probe(TODAY)
    assert health.calibrations == []
    assert health.confidence(NOW, TODAY) == CONFIDENCE_HIGH
    assert health.age_days(TODAY) == 0


def test_state_survives_a_restart() -> None:
    health = _ph()
    health.log_calibration(NOW, CALIBRATION_MID, "button")
    health.add_reference(NOW + MINUTE, 7.4, 7.7)
    health.settling = [20.0, 22.0, 19.0]
    restored = ProbeHealth(PH_DEFAULTS)
    restored.load(health.as_dict())
    assert restored.installed_on == TODAY
    assert restored.last_calibration["kind"] == CALIBRATION_MID
    assert restored.tests[TEST_REFERENCE].status == RESULT_FAIL
    assert restored.tests[TEST_REFERENCE].value == pytest.approx(0.3)
    assert restored.settling == [20.0, 22.0, 19.0]
    assert restored.confidence(NOW + MINUTE, TODAY) == CONFIDENCE_LOW
