"""Probe health on a running Home Assistant."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any
from unittest.mock import patch

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.exceptions import ServiceValidationError
import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_mock_service,
)

from custom_components.poolwise.const import (
    CONF_FLAT_HOURS,
    CONF_LOW_CONFIDENCE_POLICY,
    CONF_NOTIFY_SERVICE,
    CONF_ORP_CALIBRATION_BUTTONS,
    CONF_PH_CALIBRATION_BUTTONS,
    CONF_PH_PROBE_INSTALLED,
    CONF_SECONDARY_PH_SENSOR,
    DOMAIN,
)

from .conftest import PH, FakeDoser, run, set_mode, set_sources, setup_entry

START = datetime(2026, 7, 1, 8, 0, tzinfo=UTC)
PH_MID = "button.pool_controller_ph_calibrate_mid_7"
PH_CLEAR = "button.pool_controller_ph_clear_calibration"
ORP_CALIBRATE = "button.pool_controller_orp_calibrate"
SECONDARY_PH = "sensor.spa_ph"


@pytest.fixture
def entry_options(entry_options: dict[str, Any]) -> dict[str, Any]:
    """Calibration buttons, a secondary probe and warnings."""
    return {
        **entry_options,
        CONF_NOTIFY_SERVICE: "notify.phone",
        CONF_PH_CALIBRATION_BUTTONS: [PH_MID, PH_CLEAR],
        CONF_ORP_CALIBRATION_BUTTONS: [ORP_CALIBRATE],
        CONF_SECONDARY_PH_SENSOR: SECONDARY_PH,
        CONF_PH_PROBE_INSTALLED: "2026-01-01",
    }


def _sensor(hass: HomeAssistant, key: str):
    return hass.states.get(f"sensor.poolwise_{key}")


def _press(hass: HomeAssistant, entity_id: str, at: datetime | None = None) -> None:
    pressed = at or datetime.now(UTC)
    hass.states.async_set(entity_id, pressed.isoformat())


async def test_probe_entities(
    hass: HomeAssistant, mock_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    freezer.move_to(START)
    set_sources(hass)
    await setup_entry(hass, mock_entry)

    assert _sensor(hass, "ph_confidence").state == "high"
    assert _sensor(hass, "ph_probe_age").state == "181"
    assert _sensor(hass, "ph_probe_age").attributes["installed_on"] == "2026-01-01"
    assert float(_sensor(hass, "ph_probe_life").state) == pytest.approx(60.4, abs=0.1)
    assert float(_sensor(hass, "ph_calibration_due").state) == pytest.approx(184, abs=1)
    # No installation date for the ORP probe: nothing is known about its age.
    assert _sensor(hass, "orp_probe_age").state == "unknown"
    assert _sensor(hass, "orp_confidence").state == "high"

    await hass.services.async_call(
        "button", "press", {"entity_id": "button.poolwise_orp_new_probe"}, blocking=True
    )
    await hass.async_block_till_done()
    assert _sensor(hass, "orp_probe_age").state == "0"
    # ORP of a consumer probe: recalibration every 3 months.
    assert float(_sensor(hass, "orp_calibration_due").state) == pytest.approx(91, abs=1)


async def test_calibration_is_detected_from_the_controller_buttons(
    hass: HomeAssistant, mock_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    freezer.move_to(START)
    set_sources(hass)
    hass.states.async_set(PH_MID, "2026-03-01T10:00:00+00:00")
    hass.states.async_set(PH_CLEAR, "unknown")
    hass.states.async_set(ORP_CALIBRATE, "unknown")
    await setup_entry(hass, mock_entry)
    attributes = _sensor(hass, "ph_confidence").attributes
    # The press that was already there is not a new calibration.
    assert attributes["last_calibration"] is None

    freezer.tick(timedelta(minutes=5))
    _press(hass, PH_MID)
    await hass.async_block_till_done()
    attributes = _sensor(hass, "ph_confidence").attributes
    assert attributes["last_calibration_kind"] == "mid"
    assert attributes["last_calibration"] == "2026-07-01T08:05:00+00:00"
    assert float(_sensor(hass, "ph_calibration_due").state) == pytest.approx(365, abs=1)

    # Unavailable and back with the same press: nothing new.
    hass.states.async_set(PH_MID, "unavailable")
    await hass.async_block_till_done()
    freezer.tick(timedelta(hours=1))
    hass.states.async_set(PH_MID, "2026-07-01T08:05:00+00:00")
    await hass.async_block_till_done()
    coordinator = mock_entry.runtime_data
    assert len(coordinator.probes.health["ph"].calibrations) == 1

    # Clearing the calibration leaves the probe untrusted until calibrated.
    _press(hass, PH_CLEAR)
    await hass.async_block_till_done()
    assert _sensor(hass, "ph_confidence").state == "low"
    assert _sensor(hass, "ph_confidence").attributes["calibration"] == "fail"
    _press(hass, PH_MID)
    await hass.async_block_till_done()
    assert _sensor(hass, "ph_confidence").state == "high"

    # The ORP button is a single-point calibration.
    _press(hass, ORP_CALIBRATE)
    await hass.async_block_till_done()
    assert _sensor(hass, "orp_confidence").attributes["last_calibration_kind"] == (
        "single"
    )


async def test_manual_reference_lowers_the_confidence_and_stops_the_dosing(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
) -> None:
    freezer.move_to(START)
    notifications = async_mock_service(hass, "notify", "phone")
    set_sources(hass, pump="off", ph="7.7", orp="700")
    await setup_entry(hass, mock_entry)

    with pytest.raises(ServiceValidationError) as error:
        await hass.services.async_call(DOMAIN, "reference_reading", {}, blocking=True)
    assert error.value.translation_key == "reference_empty"

    hass.states.async_set("switch.pool_pump", "on")
    await run(hass, freezer, 30, ph=7.7, orp=700)

    # A small deviation: the probe is fine.
    await hass.services.async_call(
        DOMAIN, "reference_reading", {"ph": 7.65, "free_chlorine": 1.2}, blocking=True
    )
    await hass.async_block_till_done()
    assert _sensor(hass, "ph_confidence").state == "high"
    assert float(_sensor(hass, "ph_deviation").state) == pytest.approx(0.05)
    assert float(hass.states.get("number.poolwise_reference_free_chlorine").state) == (
        1.2
    )

    # The photometer says 7.3 and the probe 7.7: decalibrated.
    await hass.services.async_call(
        "number",
        "set_value",
        {"entity_id": "number.poolwise_reference_ph", "value": 7.3},
        blocking=True,
    )
    await hass.async_block_till_done()
    confidence = _sensor(hass, "ph_confidence")
    assert confidence.state == "low"
    assert confidence.attributes["reference"] == "fail"
    assert confidence.attributes["reference_value"] == pytest.approx(0.4)
    assert float(_sensor(hass, "ph_deviation").state) == pytest.approx(0.4)
    assert len(notifications) == 1
    assert "pH probe" in notifications[0].data["message"]
    assert "reference reading" in notifications[0].data["message"]

    # In automatic the acid is not dosed on a reading that is not trusted.
    await set_mode(hass, "acid", "auto")
    await run(hass, freezer, 60, ph=7.7, orp=700)
    assert doser.doses() == []
    assert _sensor(hass, "acid_status").state == "low_confidence"
    assert "pH probe is not trusted" in _sensor(hass, "explanation").attributes["text"]

    # Calibrated: the confidence is back and the loop doses again.
    await hass.services.async_call(
        DOMAIN, "log_calibration", {"probe": "ph", "kind": "mid"}, blocking=True
    )
    await hass.async_block_till_done()
    assert _sensor(hass, "ph_confidence").state == "high"
    await run(hass, freezer, 5, ph=7.7, orp=700)
    assert [name for name, _ in doser.doses()] == ["acid_dose"]
    # A calibration logged by hand is confirmed with a check: a task.
    assert [n.data["title"] for n in notifications[1:]] == ["PoolWise: a task for you"]
    assert "just calibrated" in notifications[1].data["message"]


async def test_nothing_is_dosed_on_low_confidence_whatever_was_saved(
    hass: HomeAssistant,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
    entry_options: dict[str, Any],
) -> None:
    freezer.move_to(START)
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="PoolWise",
        data={"name": "PoolWise"},
        options={**entry_options, CONF_LOW_CONFIDENCE_POLICY: "minimum"},
    )
    async_mock_service(hass, "notify", "phone")
    set_sources(hass, pump="on", ph="7.9", orp="700")
    await setup_entry(hass, entry)
    await run(hass, freezer, 30, ph=7.9, orp=700)
    await hass.services.async_call(
        DOMAIN, "reference_reading", {"ph": 7.5}, blocking=True
    )
    await set_mode(hass, "acid", "auto")
    await run(hass, freezer, 5, ph=7.9, orp=700)
    # The old "minimum doses only" choice no longer doses on such a probe.
    assert doser.doses() == []
    assert _sensor(hass, "acid_status").state == "low_confidence"


async def test_drift_against_the_secondary_probe(
    hass: HomeAssistant, mock_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    freezer.move_to(START)
    notifications = async_mock_service(hass, "notify", "phone")
    set_sources(hass, pump="on", ph="7.4", orp="700")
    hass.states.async_set(SECONDARY_PH, "7.35")
    await setup_entry(hass, mock_entry)
    await run(hass, freezer, 40, ph=7.4, orp=700)
    assert _sensor(hass, "ph_confidence").attributes["secondary"] == "ok"

    # The main probe drifts 0.4 above the secondary one.
    hass.states.async_set(SECONDARY_PH, "7.0")
    await run(hass, freezer, 100, ph=7.4, orp=700)
    assert _sensor(hass, "ph_confidence").state == "high"
    await run(hass, freezer, 25, ph=7.41, orp=700)
    confidence = _sensor(hass, "ph_confidence")
    assert confidence.state == "medium"
    assert confidence.attributes["secondary"] == "warn"
    assert float(_sensor(hass, "ph_deviation").state) == pytest.approx(0.4, abs=0.02)
    assert notifications == []
    assert (
        "pH probe is under watch" in (_sensor(hass, "explanation").attributes["text"])
    )

    # More than twice the threshold: not trusted.
    hass.states.async_set(SECONDARY_PH, "6.6")
    await run(hass, freezer, 250, ph=7.4, orp=700)
    assert _sensor(hass, "ph_confidence").state == "low"
    assert _sensor(hass, "ph_confidence").attributes["secondary"] == "fail"
    assert len(notifications) == 1
    assert "secondary probe" in notifications[0].data["message"]


async def test_flat_reading(
    hass: HomeAssistant,
    freezer: FrozenDateTimeFactory,
    entry_options: dict[str, Any],
) -> None:
    freezer.move_to(START)
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="PoolWise",
        data={"name": "PoolWise"},
        options={**entry_options, CONF_FLAT_HOURS: 2},
    )
    notifications = async_mock_service(hass, "notify", "phone")
    set_sources(hass, pump="on", ph="7.4", orp="700")
    hass.states.async_set(SECONDARY_PH, "7.4")
    await setup_entry(hass, entry)
    # The ORP moves a little, as a live probe does; the pH does not move at all.
    for minute in range(150):
        await run(hass, freezer, 1, ph=7.4, orp=700 + minute % 3)
    assert _sensor(hass, "orp_confidence").state == "high"
    confidence = _sensor(hass, "ph_confidence")
    assert confidence.state == "low"
    assert confidence.attributes["signal"] == "fail"
    assert confidence.attributes["signal_detail"] == "flat"
    assert len(notifications) == 1
    assert "signal" in notifications[0].data["message"]


async def test_calibration_and_life_warnings(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    # Installed on 2026-01-01: recalibration due around 2027-01-01, life ends
    # around 2027-04-02.
    freezer.move_to(datetime(2026, 12, 10, 8, 0, tzinfo=UTC))
    notifications = async_mock_service(hass, "notify", "phone")
    set_sources(hass)
    await setup_entry(hass, mock_entry)
    assert notifications == []

    freezer.move_to(datetime(2026, 12, 20, 8, 0, tzinfo=UTC))
    await run(hass, freezer, 2)
    assert len(notifications) == 1
    assert "due for calibration in" in notifications[0].data["message"]
    await run(hass, freezer, 5)
    assert len(notifications) == 1

    await hass.services.async_call(
        DOMAIN, "log_calibration", {"probe": "ph"}, blocking=True
    )
    freezer.move_to(datetime(2027, 3, 25, 8, 0, tzinfo=UTC))
    await run(hass, freezer, 2)
    # Tasks aside (confirm the calibration, the routine checks), one notice
    # of the end of the life.
    tasks = ("PoolWise: a task for you", "PoolWise: task still open")
    warnings = [n for n in notifications if n.data["title"] not in tasks]
    assert len(warnings) == 2
    assert "end of its typical life" in warnings[1].data["message"]

    await hass.services.async_call(DOMAIN, "new_probe", {"probe": "ph"}, blocking=True)
    await hass.async_block_till_done()
    assert _sensor(hass, "ph_probe_age").state == "0"
    assert float(_sensor(hass, "ph_probe_life").state) == 100


async def test_guided_check_in_a_standard_solution(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    doser: FakeDoser,
) -> None:
    async_mock_service(hass, "notify", "phone")
    set_sources(hass, pump="on", ph="7.7", orp="700")
    await setup_entry(hass, mock_entry)

    result = await hass.config_entries.options.async_init(mock_entry.entry_id)
    assert result["type"] is FlowResultType.MENU
    assert "verify_probe" in result["menu_options"]
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"next_step_id": "verify_probe"}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "verify_probe"

    # The probe is now in the pH 7.00 solution and reads 7.31.
    hass.states.async_set(PH, "7.31")
    with (
        patch("custom_components.poolwise.probe_health.VERIFY_INTERVAL", 0.01),
        patch("custom_components.poolwise.probe_health.VERIFY_STABLE_SAMPLES", 3),
    ):
        result = await hass.config_entries.options.async_configure(
            result["flow_id"], {"probe": "ph"}
        )
        assert result["type"] is FlowResultType.SHOW_PROGRESS
        assert result["progress_action"] == "verify_wait"
        coordinator = mock_entry.runtime_data
        assert coordinator.probes.verifying("ph")
        await hass.async_block_till_done(wait_background_tasks=True)
        result = await hass.config_entries.options.async_configure(result["flow_id"])
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "verify_result"
    placeholders = result["description_placeholders"]
    assert placeholders["standard"] == "7"
    assert placeholders["reading"] == "7.31"
    assert placeholders["error"] == "+0.31"
    assert placeholders["status"] == "fail"
    result = await hass.config_entries.options.async_configure(result["flow_id"], {})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()

    confidence = _sensor(hass, "ph_confidence")
    assert confidence.state == "low"
    assert confidence.attributes["verification"] == "fail"
    assert confidence.attributes["verification_value"] == pytest.approx(0.31)
    # The options are untouched and the result survived (no reload happened).
    assert mock_entry.runtime_data is coordinator
    # Dosing stays paused while the probe goes back into the pipe.
    assert coordinator.probes.verifying("ph")


async def test_guided_check_that_never_settles(
    hass: HomeAssistant, mock_entry: MockConfigEntry
) -> None:
    set_sources(hass, pump="on", ph="unavailable", orp="700")
    await setup_entry(hass, mock_entry)
    result = await hass.config_entries.options.async_init(mock_entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"next_step_id": "verify_probe"}
    )
    with (
        patch("custom_components.poolwise.probe_health.VERIFY_INTERVAL", 0.01),
        patch("custom_components.poolwise.probe_health.VERIFY_TIMEOUT", 0.05),
    ):
        result = await hass.config_entries.options.async_configure(
            result["flow_id"], {"probe": "ph", "standard": 4.0}
        )
        await hass.async_block_till_done(wait_background_tasks=True)
        result = await hass.config_entries.options.async_configure(result["flow_id"])
    assert result["step_id"] == "verify_unstable"
    result = await hass.config_entries.options.async_configure(result["flow_id"], {})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert _sensor(hass, "ph_confidence").attributes["verification"] == "unknown"
