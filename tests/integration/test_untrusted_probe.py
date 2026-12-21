"""No dose from a probe that is not trusted, and tests entered without flow."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.exceptions import ServiceValidationError
import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_mock_service,
)

from custom_components.poolwise.const import (
    CONF_CHLORINE_CONCENTRATION,
    CONF_CHLORINE_DENSITY,
    CONF_NOTIFY_SERVICE,
    CONF_ORP_KIT_TOLERANCE,
    CONF_PH_PROBE_INSTALLED,
    CONF_POOL_VOLUME,
    DOMAIN,
)

from .conftest import FakeDoser, checked, run, set_mode, set_sources, setup_entry

START = datetime(2026, 12, 20, 9, 0, tzinfo=UTC)
PUMP = "switch.pool_pump"


@pytest.fixture
def entry_options(entry_options: dict[str, Any]) -> dict[str, Any]:
    """The pool of the example: 43.7 m3, liquid chlorine at 13 %."""
    return {
        **entry_options,
        CONF_NOTIFY_SERVICE: "notify.phone",
        CONF_POOL_VOLUME: 43.7,
        CONF_CHLORINE_CONCENTRATION: 13.0,
        CONF_CHLORINE_DENSITY: 1.20,
    }


def _sensor(hass: HomeAssistant, key: str):
    return hass.states.get(f"sensor.poolwise_{key}")


def _binary(hass: HomeAssistant, key: str):
    return hass.states.get(f"binary_sensor.poolwise_{key}")


def _suggestions(hass: HomeAssistant) -> list[dict[str, Any]]:
    return _sensor(hass, "manual_suggestion").attributes["suggestions"]


def _titles(notifications: list[ServiceCall]) -> list[str]:
    return [call.data["title"] for call in notifications]


async def _call(hass: HomeAssistant, service: str, **data: Any) -> None:
    await hass.services.async_call(DOMAIN, service, data, blocking=True)
    await hass.async_block_till_done()


async def _out_of_service(hass: HomeAssistant, *products: str) -> None:
    for product in products:
        await hass.services.async_call(
            "switch",
            "turn_on",
            {"entity_id": f"switch.poolwise_{product}_out_of_service"},
            blocking=True,
        )
    await hass.async_block_till_done()


async def _live(
    hass: HomeAssistant,
    freezer: FrozenDateTimeFactory,
    minutes: int,
    ph: float,
    orp: float,
) -> None:
    """Minutes of readings that move a little, as those of a live probe do."""
    for minute in range(minutes):
        wobble = minute % 3
        await run(hass, freezer, 1, ph=ph + wobble / 50, orp=orp + wobble)


# --- 1. no dose from a probe that is not trusted -----------------------------


async def test_a_decalibrated_ph_probe_never_suggests_acid(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    """The probe reads 8.28 and the kit 7.0: the acid would take it under 6.5."""
    notifications = async_mock_service(hass, "notify", "phone")
    freezer.move_to(START)
    set_sources(hass, pump="on", water="14.0", ph="8.28", orp="700")
    await setup_entry(hass, mock_entry)
    checked(mock_entry)
    await _out_of_service(hass, "acid", "chlorine")
    await run(hass, freezer, 30, ph=8.28, orp=700)

    # While the probe is trusted its reading stands, as before.
    suggestion = _sensor(hass, "manual_suggestion")
    assert suggestion.state == "acid"
    assert suggestion.attributes["amount"] > 0
    assert _sensor(hass, "acid_suggested_dose").attributes["ph_source"] == "probe"
    assert any("lower the pH by hand" in title for title in _titles(notifications))

    await _call(hass, "log_water_test", ph=7.0)
    await run(hass, freezer, 2, ph=8.28, orp=700)

    assert _binary(hass, "ph_probe_decalibrated").state == "on"
    confidence = _sensor(hass, "ph_confidence")
    assert confidence.state == "low"
    assert confidence.attributes["unreliable"] == "decalibrated"
    assert confidence.attributes["reference_comparison"] == "compared"

    # The kit says 7.0: no acid at all, and no amount of it. Below the range
    # (7.2) it is a pH increaser that is suggested, from the kit.
    suggestion = _sensor(hass, "manual_suggestion")
    assert suggestion.state == "ph_up"
    assert [s["kind"] for s in suggestion.attributes["suggestions"]] == ["ph_up"]
    assert suggestion.attributes["amount"] is None
    dose = _sensor(hass, "acid_suggested_dose")
    assert float(dose.state) == 0
    assert dose.attributes["ph_from"] == 7.0
    assert dose.attributes["ph_source"] == "reference"

    # The suggestion that was open is taken back, in so many words.
    withdrawn = [c for c in notifications if "what was suggested" in c.data["title"]]
    assert len(withdrawn) == 1
    assert "pH probe" in withdrawn[0].data["message"]
    assert "Do not add it" in withdrawn[0].data["message"]

    # And it stays so while the probe reads high.
    await _live(hass, freezer, 120, 8.28, 700)
    assert _sensor(hass, "manual_suggestion").state == "ph_up"
    assert len([t for t in _titles(notifications) if "lower the pH" in t]) == 1


async def test_a_kit_above_the_range_gives_the_dose_of_the_kit(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    """The kit stands in for the probe: its pH is the one the acid is for."""
    async_mock_service(hass, "notify", "phone")
    freezer.move_to(START)
    set_sources(hass, pump="on", water="14.0", ph="8.9", orp="700")
    await setup_entry(hass, mock_entry)
    checked(mock_entry)
    await _out_of_service(hass, "acid", "chlorine")
    await run(hass, freezer, 30, ph=8.9, orp=700)
    from_probe = _sensor(hass, "manual_suggestion").attributes["amount"]

    await _call(hass, "log_water_test", ph=7.9)
    await run(hass, freezer, 2, ph=8.9, orp=700)
    suggestion = _sensor(hass, "manual_suggestion")
    assert suggestion.state == "acid"
    assert 0 < suggestion.attributes["amount"] < from_probe
    assert "7.9" in suggestion.attributes["steps"][0]
    dose = _sensor(hass, "acid_suggested_dose")
    assert dose.attributes["ph_from"] == 7.9
    assert dose.attributes["ph_source"] == "reference"


async def test_without_a_recent_kit_the_suggestion_is_to_measure(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    """An open dose suggestion closes when its probe stops being trusted."""
    notifications = async_mock_service(hass, "notify", "phone")
    freezer.move_to(START)
    set_sources(hass, pump="on", water="14.0", ph="8.28", orp="700")
    await setup_entry(hass, mock_entry)
    checked(mock_entry)
    await _out_of_service(hass, "acid", "chlorine")
    await run(hass, freezer, 30, ph=8.28, orp=700)
    assert _sensor(hass, "manual_suggestion").state == "acid"
    assert _sensor(hass, "manual_suggestion").attributes["amount"] > 0

    # The calibration is cleared: the probe is not trusted, and no kit.
    await _call(hass, "log_calibration", probe="ph", kind="clear")
    await run(hass, freezer, 2, ph=8.28, orp=700)

    suggestion = _sensor(hass, "manual_suggestion")
    assert suggestion.state == "measure"
    assert suggestion.attributes["amount"] is None
    assert suggestion.attributes["unit"] is None
    entries = _suggestions(hass)
    assert [entry["kind"] for entry in entries] == ["measure"]
    assert entries[0]["probe"] == "ph"
    assert entries[0]["amount"] is None
    assert entries[0]["unit"] is None
    steps = suggestion.attributes["steps"]
    assert "Measure the pH with the test kit" in steps[0]
    assert "poolwise.log_water_test" in steps[0]
    assert "Recalibrate the pH probe" in steps[1]
    assert not any(" mL" in step for step in steps)

    dose = _sensor(hass, "acid_suggested_dose")
    assert dose.state == "unknown"
    assert dose.attributes["reason"] == "probe_not_trusted"
    assert dose.attributes["probe_unreliable"] is not None
    assert any("what was suggested" in title for title in _titles(notifications))

    # A kit older than a day no longer stands in for the probe.
    await _call(hass, "log_water_test", ph=7.2)
    await run(hass, freezer, 2, ph=8.28, orp=700)
    assert _sensor(hass, "manual_suggestion").state == "none"
    await _live(hass, freezer, 60 * 25, 8.28, 700)
    assert _sensor(hass, "manual_suggestion").state == "measure"


async def test_no_dose_is_given_on_a_probe_that_is_not_trusted(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
) -> None:
    """Neither by itself nor the suggested one, acknowledged or not."""
    async_mock_service(hass, "notify", "phone")
    freezer.move_to(START)
    set_sources(hass, pump="on", ph="7.9", orp="700")
    await setup_entry(hass, mock_entry)
    await run(hass, freezer, 30, ph=7.9, orp=700)
    await _call(hass, "log_water_test", ph=7.3)
    await set_mode(hass, "acid", "auto")
    await hass.services.async_call(
        "button",
        "press",
        {"entity_id": "button.poolwise_ph_acknowledge_probe"},
        blocking=True,
    )
    await run(hass, freezer, 60, ph=7.9, orp=700)
    assert doser.doses() == []
    assert _sensor(hass, "acid_status").state == "low_confidence"

    with pytest.raises(ServiceValidationError) as error:
        await hass.services.async_call(
            DOMAIN, "dose", {"product": "acid", "use_suggested": True}, blocking=True
        )
    assert error.value.translation_key == "dose_probe_not_trusted"
    assert doser.doses() == []


async def test_an_overdue_calibration_stops_the_doses_too(
    hass: HomeAssistant,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
    entry_options: dict[str, Any],
) -> None:
    async_mock_service(hass, "notify", "phone")
    freezer.move_to(START)
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="PoolWise",
        data={"name": "PoolWise"},
        options={**entry_options, CONF_PH_PROBE_INSTALLED: "2025-11-01"},
    )
    set_sources(hass, pump="on", ph="7.9", orp="700")
    await setup_entry(hass, entry)
    await set_mode(hass, "acid", "auto")
    await run(hass, freezer, 60, ph=7.9, orp=700)

    assert _sensor(hass, "ph_confidence").attributes["unreliable"] == (
        "calibration_overdue"
    )
    assert doser.doses() == []
    assert _sensor(hass, "acid_status").state == "low_confidence"
    assert _sensor(hass, "manual_suggestion").state == "measure"
    assert _sensor(hass, "acid_suggested_dose").attributes["probe_unreliable"] == (
        "calibration_overdue"
    )

    # Calibrated: dosed again, from the reading of the probe.
    await _call(hass, "log_calibration", probe="ph", kind="mid")
    await run(hass, freezer, 10, ph=7.9, orp=700)
    assert [name for name, _ in doser.doses()] == ["acid_dose"]


# --- 2. the ORP probe against the free chlorine of the kit --------------------


async def test_the_kit_tells_a_decalibrated_orp_probe(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    """2.5 ppm at pH 7.0 should read over 650 mV: 294 mV is not the water."""
    notifications = async_mock_service(hass, "notify", "phone")
    freezer.move_to(START)
    set_sources(hass, pump="on", water="14.0", ph="8.28", orp="294")
    await setup_entry(hass, mock_entry)
    checked(mock_entry)
    await _out_of_service(hass, "acid", "chlorine")
    await run(hass, freezer, 30, ph=8.28, orp=294)
    assert _binary(hass, "orp_probe_decalibrated").state == "off"
    assert _sensor(hass, "manual_suggestion").state == "acid_then_chlorine"

    await _call(hass, "log_water_test", ph=7.0, free_chlorine=2.5)
    await run(hass, freezer, 2, ph=8.28, orp=294)

    assert _binary(hass, "orp_probe_decalibrated").state == "on"
    assert _binary(hass, "ph_probe_decalibrated").state == "on"
    confidence = _sensor(hass, "orp_confidence")
    assert confidence.state == "low"
    assert confidence.attributes["reference"] == "fail"
    assert confidence.attributes["reference_detail"] == "free_chlorine"
    assert confidence.attributes["unreliable"] == "decalibrated"
    assert confidence.attributes["free_chlorine_comparison"] == "compared"
    # 2.5 ppm at pH 7.0 is 1.94 ppm of hypochlorous acid: about 718 mV.
    assert confidence.attributes["free_chlorine_expected_orp"] == pytest.approx(
        718.5, abs=1
    )
    assert confidence.attributes["reference_value"] == pytest.approx(-424.5, abs=1)

    about_orp = [c for c in notifications if "ORP probe" in c.data["title"]]
    assert len(about_orp) == 1
    assert "reference reading" in about_orp[0].data["message"]
    assert "chlorine" in about_orp[0].data["message"]

    # The kit is in range for the chlorine: neither chlorine nor acid,
    # whatever the probes read; a pH of 7.0 asks for a pH increaser.
    suggestion = _sensor(hass, "manual_suggestion")
    assert suggestion.state == "ph_up"
    assert [s["kind"] for s in suggestion.attributes["suggestions"]] == ["ph_up"]
    dose = _sensor(hass, "chlorine_suggested_dose")
    assert float(dose.state) == 0
    assert dose.attributes["free_chlorine_source"] == "reference"
    assert dose.attributes["needed"] is False
    await _live(hass, freezer, 120, 8.28, 294)
    assert _sensor(hass, "manual_suggestion").state == "ph_up"


async def test_little_chlorine_and_a_low_orp_agree(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    """0.2 ppm and 300 mV: the probe is right, and the pool needs chlorine."""
    async_mock_service(hass, "notify", "phone")
    freezer.move_to(START)
    set_sources(hass, pump="on", water="14.0", ph="7.4", orp="300")
    await setup_entry(hass, mock_entry)
    await _out_of_service(hass, "chlorine")
    await run(hass, freezer, 30, ph=7.4, orp=300)
    await _call(hass, "log_water_test", free_chlorine=0.2)
    await run(hass, freezer, 2, ph=7.4, orp=300)

    assert _binary(hass, "orp_probe_decalibrated").state == "off"
    confidence = _sensor(hass, "orp_confidence")
    assert confidence.state == "high"
    assert confidence.attributes["unreliable"] is None
    assert confidence.attributes["free_chlorine_comparison"] == "compared"

    suggestion = _sensor(hass, "manual_suggestion")
    assert suggestion.state == "liquid"
    # 1.8 ppm in 43.7 m3: 78.7 g of chlorine, 500 mL at 13 % and 1.20 g/mL.
    assert suggestion.attributes["amount"] == 500
    assert "from the test kit" in _suggestions(hass)[0]["text"]


async def test_the_deviation_from_the_kit_is_an_option(
    hass: HomeAssistant,
    freezer: FrozenDateTimeFactory,
    entry_options: dict[str, Any],
) -> None:
    """An ORP too high for the chlorine there is counts as well."""
    async_mock_service(hass, "notify", "phone")
    freezer.move_to(START)
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="PoolWise",
        data={"name": "PoolWise"},
        options={**entry_options, CONF_ORP_KIT_TOLERANCE: 60.0},
    )
    set_sources(hass, pump="on", ph="7.4", orp="760")
    await setup_entry(hass, entry)
    await run(hass, freezer, 30, ph=7.4, orp=760)
    # 1 ppm at pH 7.4 is about 656 mV: 760 is 104 mV above it.
    await _call(hass, "log_water_test", free_chlorine=1.0)
    await run(hass, freezer, 2, ph=7.4, orp=760)
    assert _binary(hass, "orp_probe_decalibrated").state == "on"
    assert _sensor(hass, "orp_confidence").attributes["reference_value"] == (
        pytest.approx(104, abs=2)
    )


# --- 3. a test entered without flow -------------------------------------------


async def test_a_test_without_flow_is_kept_and_compared_later(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    async_mock_service(hass, "notify", "phone")
    freezer.move_to(START)
    set_sources(hass, pump="off", water="14.0", ph="8.28", orp="294")
    await setup_entry(hass, mock_entry)
    await _out_of_service(hass, "acid", "chlorine")

    # Accepted with the pump stopped, and used at once.
    await _call(hass, "log_water_test", ph=7.3, free_chlorine=0.2)
    assert float(hass.states.get("number.poolwise_reference_ph").state) == 7.3
    confidence = _sensor(hass, "ph_confidence")
    assert confidence.state == "high"
    assert confidence.attributes["reference_reading"] == 7.3
    assert confidence.attributes["reference_comparison"] == "pending"
    assert _sensor(hass, "orp_confidence").attributes["free_chlorine_comparison"] == (
        "pending"
    )
    suggestion = _sensor(hass, "manual_suggestion")
    assert suggestion.state == "liquid"
    assert suggestion.attributes["amount"] == 500

    # A newer test replaces it for the suggestions.
    await _call(hass, "log_water_test", free_chlorine=0.6)
    assert _sensor(hass, "manual_suggestion").attributes["amount"] == 390
    await _call(hass, "log_water_test", free_chlorine=2.5)
    assert _sensor(hass, "manual_suggestion").state == "none"

    # The pump starts: compared with the next valid reading.
    hass.states.async_set(PUMP, "on")
    await run(hass, freezer, 30, ph=8.28, orp=294)
    confidence = _sensor(hass, "ph_confidence")
    assert confidence.attributes["reference_comparison"] == "compared"
    assert confidence.attributes["reference"] == "fail"
    assert confidence.attributes["reference_value"] == pytest.approx(0.98)
    assert _binary(hass, "ph_probe_decalibrated").state == "on"
    orp = _sensor(hass, "orp_confidence")
    assert orp.attributes["free_chlorine_comparison"] == "compared"
    assert _binary(hass, "orp_probe_decalibrated").state == "on"
    # Neither probe is used, and the kit is in range.
    assert _sensor(hass, "manual_suggestion").state == "none"


async def test_a_dose_in_between_skips_the_comparison(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    async_mock_service(hass, "notify", "phone")
    freezer.move_to(START)
    set_sources(hass, pump="off", water="14.0", ph="7.9", orp="700")
    await setup_entry(hass, mock_entry)
    await _call(hass, "log_water_test", ph=7.3)
    await run(hass, freezer, 5, ph=7.9, orp=700)
    await _call(hass, "log_manual_dose", product="acid", volume=300)

    hass.states.async_set(PUMP, "on")
    await run(hass, freezer, 30, ph=7.9, orp=700)
    confidence = _sensor(hass, "ph_confidence")
    assert confidence.attributes["reference_comparison"] == "skipped_dose"
    assert confidence.attributes["reference"] == "unknown"
    assert confidence.state == "high"
    assert _binary(hass, "ph_probe_decalibrated").state == "off"


async def test_no_reading_with_flow_in_three_hours_skips_it_too(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    async_mock_service(hass, "notify", "phone")
    freezer.move_to(START)
    set_sources(hass, pump="off", water="14.0", ph="7.9", orp="700")
    await setup_entry(hass, mock_entry)
    await _call(hass, "log_water_test", ph=7.3)
    await run(hass, freezer, 181, ph=7.9, orp=700)
    assert _sensor(hass, "ph_confidence").attributes["reference_comparison"] == (
        "skipped_no_reading"
    )
    hass.states.async_set(PUMP, "on")
    await run(hass, freezer, 30, ph=7.9, orp=700)
    assert _sensor(hass, "ph_confidence").state == "high"
    assert _binary(hass, "ph_probe_decalibrated").state == "off"
