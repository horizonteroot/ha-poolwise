"""Readings after a pump start: a probe that jumps when the water moves and
takes an hour to come back, a probe that is only waiting to be validated,
and a water test that could not check anything."""

from __future__ import annotations

from datetime import UTC, datetime
import math
from typing import Any

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_mock_service,
)

from custom_components.poolwise.const import (
    CONF_NOTIFY_SERVICE,
    CONF_START_SETTLE_MINUTES,
    DOMAIN,
    PRODUCT_ACID,
)

from .conftest import PUMP, FakeDoser, run, set_mode, set_sources, setup_entry

START = datetime(2026, 12, 26, 9, 0, tzinfo=UTC)
PH = "sensor.poolwise_ph"
ORP = "sensor.poolwise_orp"
ACID = "sensor.poolwise_acid_status"
URGENCY = "binary_sensor.poolwise_urgency"


@pytest.fixture
def extra_options() -> dict[str, Any]:
    return {}


@pytest.fixture
def entry_options(
    entry_options: dict[str, Any], extra_options: dict[str, Any]
) -> dict[str, Any]:
    return {**entry_options, CONF_NOTIFY_SERVICE: "notify.phone", **extra_options}


def _text(hass: HomeAssistant) -> str:
    return hass.states.get("sensor.poolwise_explanation").attributes["text"]


def _after_start(minute: int) -> float:
    """The pH the probe reads so many minutes after the pump started.

    As seen on a real installation: 7.17 with the pump stopped (as the test
    kit), 8.02 five seconds after the start, and about an hour to come back
    to 7.40.
    """
    return round(7.40 + 0.62 * math.exp(-minute / 12.0), 3)


async def _stopped(
    hass: HomeAssistant, entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    freezer.move_to(START)
    set_sources(hass, pump="off", ph="7.17", orp="700")
    await setup_entry(hass, entry)
    await set_mode(hass, "acid", "auto")
    await run(hass, freezer, 5, ph=7.17, orp=700)


async def test_a_reading_that_jumps_at_the_start_waits_until_it_settles(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
) -> None:
    await _stopped(hass, mock_entry, freezer)
    coordinator = mock_entry.runtime_data

    hass.states.async_set(PUMP, "on")
    await hass.async_block_till_done()
    for minute in range(1, 15):
        await run(hass, freezer, 1, ph=_after_start(minute), orp=700)
    assert hass.states.get(ACID).state == "waiting_flow"
    # A quarter of an hour of flow, the time a reading used to need: the
    # probe reads 7.58, coming down from 8.02. It is not the pH of the water.
    for minute in (15, 16):
        await run(hass, freezer, 1, ph=_after_start(minute), orp=700)
    reading = hass.states.get(PH)
    assert reading.attributes["valid_now"] is False
    assert reading.attributes["waiting_reason"] == "reading_settling"
    settling = reading.attributes["settling"]
    assert settling["drift"] < -0.02
    assert (settling["tolerance"], settling["window_minutes"]) == (0.02, 10)
    assert hass.states.get(ACID).state == "reading_settling"
    assert "pH: the reading still drifts after the pump start" in _text(hass)
    # The ORP never moved: it counts as soon as the water has flowed enough.
    assert hass.states.get(ORP).attributes["valid_now"] is True
    assert hass.states.get(ORP).attributes["waiting_reason"] is None

    # Nothing is asked for a pH of 7.6 that is not there: no dose, no
    # urgency, no extra hours.
    waited = 16
    while hass.states.get(PH).attributes["valid_now"] is False:
        waited += 1
        await run(hass, freezer, 1, ph=_after_start(waited), orp=700)
        assert waited < 90
        if hass.states.get(PH).attributes["valid_now"] is False:
            assert coordinator.dosing.values[PRODUCT_ACID] is None
            assert PRODUCT_ACID not in coordinator.dosing.last_valid
            assert hass.states.get(URGENCY).state == "off"
            assert coordinator.target.chemistry_extra == 0
            assert coordinator.corrections == {}
    assert doser.doses() == []

    # Settled: the reading counts, and it is the one of the water.
    assert 30 <= waited <= 50
    reading = hass.states.get(PH)
    assert float(reading.state) == pytest.approx(7.42, abs=0.03)
    assert reading.attributes["waiting_reason"] is None
    assert reading.attributes["settling"] is None
    assert hass.states.get(ACID).state == "in_range"
    assert hass.states.get(URGENCY).state == "off"
    # And it stays valid whatever the water does afterwards in this run.
    await run(hass, freezer, 3, ph=7.55, orp=700)
    assert hass.states.get(PH).attributes["valid_now"] is True

    # The next start is judged again.
    hass.states.async_set(PUMP, "off")
    await run(hass, freezer, 30, ph=7.17, orp=700)
    hass.states.async_set(PUMP, "on")
    await hass.async_block_till_done()
    for minute in range(1, 18):
        await run(hass, freezer, 1, ph=_after_start(minute), orp=700)
    assert hass.states.get(PH).attributes["waiting_reason"] == "reading_settling"


async def test_a_reading_that_never_moved_is_valid_after_the_minutes_of_flow(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
) -> None:
    await _stopped(hass, mock_entry, freezer)
    hass.states.async_set(PUMP, "on")
    await run(hass, freezer, 14, ph=7.41, orp=700)
    assert hass.states.get(PH).attributes["waiting_reason"] == "waiting_flow"
    await run(hass, freezer, 2, ph=7.41, orp=700)
    assert hass.states.get(PH).attributes["valid_now"] is True


async def test_a_reading_that_never_settles_is_used_after_the_longest_wait(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
) -> None:
    await _stopped(hass, mock_entry, freezer)
    hass.states.async_set(PUMP, "on")
    await hass.async_block_till_done()
    for minute in range(1, 89):
        await run(hass, freezer, 1, ph=round(7.0 + 0.008 * minute, 3), orp=700)
    assert hass.states.get(PH).attributes["waiting_reason"] == "reading_settling"
    for minute in range(89, 93):
        await run(hass, freezer, 1, ph=round(7.0 + 0.008 * minute, 3), orp=700)
    assert hass.states.get(PH).attributes["valid_now"] is True


@pytest.mark.parametrize("extra_options", [{CONF_START_SETTLE_MINUTES: 0}])
async def test_the_wait_can_be_switched_off(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
) -> None:
    await _stopped(hass, mock_entry, freezer)
    hass.states.async_set(PUMP, "on")
    await hass.async_block_till_done()
    for minute in range(1, 17):
        await run(hass, freezer, 1, ph=_after_start(minute), orp=700)
    assert hass.states.get(PH).attributes["valid_now"] is True


async def test_a_probe_waiting_to_be_validated_is_not_called_unreliable(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
) -> None:
    freezer.move_to(START)
    set_sources(hass, pump="on", ph="7.4", orp="620")
    await setup_entry(hass, mock_entry)
    await set_mode(hass, "chlorine", "auto")
    await hass.services.async_call(
        DOMAIN, "new_probe", {"probe": "orp", "probe_type": "atlas_lab"}, blocking=True
    )
    await hass.services.async_call(
        DOMAIN, "log_calibration", {"probe": "orp"}, blocking=True
    )
    await run(hass, freezer, 20, ph=7.4, orp=620)

    assert hass.states.get("sensor.poolwise_orp_health").attributes["validating"]
    assert hass.states.get("sensor.poolwise_chlorine_status").state == "low_confidence"
    explanation = _text(hass)
    assert (
        "ORP 620: the probe is new and still has to be validated with the test "
        "kit; chlorine is not dosed until then." in explanation
    )
    assert "ORP 620: the probe is not trusted" not in explanation
    assert doser.doses() == []


async def test_free_chlorine_alone_says_that_it_checked_nothing(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
) -> None:
    """Both probes are new: with no pH to rely on, the free chlorine of the
    kit cannot be compared with the ORP. It used to be dropped in silence."""
    notifications = async_mock_service(hass, "notify", "phone")
    freezer.move_to(START)
    set_sources(hass, pump="on", ph="7.4", orp="690")
    await setup_entry(hass, mock_entry)
    for probe in ("ph", "orp"):
        await hass.services.async_call(
            DOMAIN, "new_probe", {"probe": probe}, blocking=True
        )
        await hass.services.async_call(
            DOMAIN, "log_calibration", {"probe": probe}, blocking=True
        )
    await run(hass, freezer, 20, ph=7.4, orp=690)

    result = await hass.services.async_call(
        DOMAIN,
        "log_water_test",
        {"free_chlorine": 1.2},
        blocking=True,
        return_response=True,
    )
    await hass.async_block_till_done()

    assert result["comparisons"] == {"free_chlorine": "skipped_no_ph"}
    assert result["notes"] == [
        "The free chlorine is only compared with the ORP probe if you also log "
        "the pH: this test does not count to validate it."
    ]
    confidence = hass.states.get("sensor.poolwise_orp_confidence")
    assert confidence.attributes["free_chlorine_comparison"] == "skipped_no_ph"
    told = [
        call
        for call in notifications
        if call.data.get("title") == "PoolWise: the test did not check the ORP probe"
    ]
    assert len(told) == 1
    assert "1.2 ppm" in told[0].data["message"]
    assert "Log the pH of the same test as well" in told[0].data["message"]

    # With the pH of the same test, it does count, and nothing is said.
    count = len(notifications)
    await run(hass, freezer, 2, ph=7.4, orp=690)
    result = await hass.services.async_call(
        DOMAIN,
        "log_water_test",
        {"free_chlorine": 1.2, "ph": 7.4},
        blocking=True,
        return_response=True,
    )
    await hass.async_block_till_done()
    assert result["comparisons"] == {"free_chlorine": "compared", "ph": "compared"}
    assert result["notes"] == []
    assert not [
        call
        for call in notifications[count:]
        if "did not check" in str(call.data.get("title"))
    ]
    # Called with no answer asked for, as an automation does: still fine.
    await hass.services.async_call(
        DOMAIN, "log_water_test", {"free_chlorine": 1.1, "ph": 7.4}, blocking=True
    )


async def test_a_test_with_the_pump_stopped_says_what_it_waits_for(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
) -> None:
    notifications = async_mock_service(hass, "notify", "phone")
    freezer.move_to(START)
    set_sources(hass, pump="off", ph="7.4", orp="700")
    await setup_entry(hass, mock_entry)
    await run(hass, freezer, 5, ph=7.4, orp=700)

    result = await hass.services.async_call(
        DOMAIN, "log_water_test", {"ph": 7.4}, blocking=True, return_response=True
    )
    assert result["comparisons"] == {"ph": "pending"}
    assert result["notes"] == [
        "The pH probe has no valid reading now: the test will be compared with "
        "the next one, with the pump running."
    ]
    # The pump never runs in the hours that follow: said once.
    await run(hass, freezer, 190, ph=7.4, orp=700)
    told = [
        call
        for call in notifications
        if call.data.get("title") == "PoolWise: the test did not check the pH probe"
    ]
    assert len(told) == 1
    assert "gave no valid reading" in told[0].data["message"]
