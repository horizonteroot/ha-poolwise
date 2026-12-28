"""The pH and the free chlorine everything by hand is worked out from: a
recent water test, else the corrected and settled reading of the probe, and
an older test only for a probe that cannot be used."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util
import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_mock_service,
)

from custom_components.poolwise.care import (
    MANUAL_PH_INCREASER,
    WORK_ESTIMATED,
    WORK_KIT,
    WORK_PROBE_CORRECTED,
)
from custom_components.poolwise.const import (
    CONF_KIT_PRIORITY_HOURS,
    CONF_NOTIFY_SERVICE,
    CONF_PH_FLOW_OFFSET_MANUAL,
    CONF_PH_FLOW_OFFSET_MODE,
    CONF_POOL_VOLUME,
    PRODUCT_ACID,
    PRODUCT_CHLORINE,
)
from custom_components.poolwise.model.manual_chlorine import SOURCE_KIT, SOURCE_PROBE
from custom_components.poolwise.model.probes import UNRELIABLE_VALIDATING

from .conftest import PUMP, FakeDoser, run, set_mode, set_sources, setup_entry

START = datetime(2026, 12, 25, 12, 45, tzinfo=UTC)
SUGGESTION = "sensor.poolwise_manual_suggestion"
ACID_DOSE = "sensor.poolwise_acid_suggested_dose"


@pytest.fixture
def extra_options() -> dict[str, Any]:
    return {}


@pytest.fixture
def entry_options(
    entry_options: dict[str, Any], extra_options: dict[str, Any]
) -> dict[str, Any]:
    return {
        **entry_options,
        CONF_NOTIFY_SERVICE: "notify.phone",
        CONF_POOL_VOLUME: 43.7,
        # The probe reads 0.5 too much with the pump running.
        CONF_PH_FLOW_OFFSET_MODE: "manual",
        CONF_PH_FLOW_OFFSET_MANUAL: 0.5,
        **extra_options,
    }


async def _running(
    hass: HomeAssistant,
    entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    ph: float = 7.35,
    orp: float = 700,
) -> Any:
    """The pump runs and the probe has settled: 7.35 is a pH of 6.85."""
    freezer.move_to(START)
    async_mock_service(hass, "notify", "phone")
    set_sources(hass, pump="on", ph=str(ph), orp=str(orp))
    await setup_entry(hass, entry)
    await set_mode(hass, "acid", "auto")
    await set_mode(hass, "chlorine", "auto")
    await run(hass, freezer, 30, ph=ph, orp=orp)
    return entry.runtime_data


def _test(coordinator: Any, kind: str, value: float, **ago: float) -> None:
    """A water test entered some time ago."""
    coordinator.probes.references[kind] = {
        "value": value,
        "at": (dt_util.utcnow() - timedelta(**ago)).isoformat(),
        "source": "kit",
    }


def _suggestion(hass: HomeAssistant) -> dict[str, Any]:
    state = hass.states.get(SUGGESTION)
    assert state.state == "ph_up", state.state
    return state.attributes["suggestions"][0]


async def test_an_old_test_and_a_product_after_it_leave_the_probe(
    hass: HomeAssistant, mock_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    """The real case: a test of 7.1 of 22 hours ago, 800 g of pH increaser
    after it, and the probe at 6.85, corrected and settled."""
    coordinator = await _running(hass, mock_entry, freezer)
    _test(coordinator, "ph", 7.1, hours=22)
    await coordinator.async_log_manual_dose(
        MANUAL_PH_INCREASER, 800, dt_util.utcnow() - timedelta(hours=5)
    )
    await run(hass, freezer, 5, ph=7.35, orp=700)

    known = coordinator.care.ph_known()
    assert known["value"] == pytest.approx(6.85)
    assert known["source"] == SOURCE_PROBE
    assert known["work"] == WORK_PROBE_CORRECTED
    dose = hass.states.get(ACID_DOSE).attributes
    assert dose["ph_from"] == pytest.approx(6.85)
    assert dose["ph_source"] == "probe"
    assert dose["ph_working_source"] == "probe_corrected"
    entry = _suggestion(hass)
    assert entry["unit"] == "g"
    # Below 6.9 and past the wait after the batch: another one, a small one.
    assert entry["amount"] == 660
    assert "Low pH: 6.85 (probe, corrected, just now)" in entry["text"]


async def test_the_old_test_alone_is_no_longer_ahead_of_the_probe(
    hass: HomeAssistant, mock_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    """Nothing added after it, but older than its hours of priority."""
    coordinator = await _running(hass, mock_entry, freezer)
    _test(coordinator, "ph", 7.1, hours=22)
    known = coordinator.care.ph_known()
    assert (known["value"], known["work"]) == (
        pytest.approx(6.85),
        WORK_PROBE_CORRECTED,
    )


async def test_a_recent_test_comes_first(
    hass: HomeAssistant, mock_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    coordinator = await _running(hass, mock_entry, freezer)
    _test(coordinator, "ph", 7.05, hours=1)
    await run(hass, freezer, 2, ph=7.35, orp=700)

    known = coordinator.care.ph_known()
    assert known["value"] == 7.05
    assert known["source"] == SOURCE_KIT
    assert known["work"] == WORK_KIT
    dose = hass.states.get(ACID_DOSE).attributes
    assert dose["ph_from"] == 7.05
    assert dose["ph_working_source"] == "kit"
    assert "Low pH: 7.05 (test kit, 62 min ago)" in _suggestion(hass)["text"]


@pytest.mark.parametrize("product", [MANUAL_PH_INCREASER, PRODUCT_ACID])
async def test_a_product_added_after_a_recent_test_leaves_the_probe(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    product: str,
) -> None:
    coordinator = await _running(hass, mock_entry, freezer)
    _test(coordinator, "ph", 7.1, hours=1)
    await coordinator.async_log_manual_dose(
        product, 300, dt_util.utcnow() - timedelta(minutes=30)
    )
    known = coordinator.care.ph_known()
    assert known["value"] == pytest.approx(6.85)
    assert known["work"] == WORK_PROBE_CORRECTED
    assert coordinator.suggested_acid()["ph_working_source"] == "probe_corrected"


async def test_a_dose_of_the_pump_after_a_test_leaves_the_probe_too(
    hass: HomeAssistant, mock_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    coordinator = await _running(hass, mock_entry, freezer)
    _test(coordinator, "ph", 7.1, hours=1)
    state = coordinator.dosing.controller.states[PRODUCT_ACID]
    state.last_end = dt_util.utcnow() - timedelta(minutes=20)
    assert coordinator.care.ph_known()["work"] == WORK_PROBE_CORRECTED


async def test_chlorine_added_does_not_spoil_a_test_of_the_ph(
    hass: HomeAssistant, mock_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    """Only what changes the parameter that was measured."""
    coordinator = await _running(hass, mock_entry, freezer)
    _test(coordinator, "ph", 7.1, hours=1)
    await coordinator.async_log_manual_dose(
        PRODUCT_CHLORINE, 500, dt_util.utcnow() - timedelta(minutes=30)
    )
    assert coordinator.care.ph_known()["work"] == WORK_KIT


@pytest.mark.parametrize("extra_options", [{CONF_KIT_PRIORITY_HOURS: 0}])
async def test_with_no_priority_the_probe_always_comes_first(
    hass: HomeAssistant, mock_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    coordinator = await _running(hass, mock_entry, freezer)
    _test(coordinator, "ph", 7.1, minutes=10)
    assert coordinator.care.ph_known()["work"] == WORK_PROBE_CORRECTED


async def test_a_probe_of_low_confidence_falls_back_on_the_old_test(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    coordinator = await _running(hass, mock_entry, freezer)
    _test(coordinator, "ph", 7.05, hours=5)
    unreliable = coordinator.probes.unreliable
    monkeypatch.setattr(
        coordinator.probes,
        "unreliable",
        lambda probe: "low_confidence" if probe == "ph" else unreliable(probe),
    )
    await run(hass, freezer, 2, ph=7.35, orp=700)

    known = coordinator.care.ph_known()
    assert known["value"] == 7.05
    assert known["work"] == WORK_KIT
    assert "Low pH: 7.05 (test kit, 5 h ago)" in _suggestion(hass)["text"]

    # Not once something was added after it: then there is no pH at all.
    await coordinator.async_log_manual_dose(
        MANUAL_PH_INCREASER, 300, dt_util.utcnow() - timedelta(hours=4, minutes=30)
    )
    known = coordinator.care.ph_known()
    assert known["value"] is None
    assert known["reason"] == "low_confidence"


async def test_a_probe_with_no_reading_falls_back_on_the_old_test(
    hass: HomeAssistant, mock_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    freezer.move_to(START)
    async_mock_service(hass, "notify", "phone")
    set_sources(hass, pump="off", ph="unavailable", orp="unavailable")
    await setup_entry(hass, mock_entry)
    coordinator = mock_entry.runtime_data
    _test(coordinator, "ph", 7.1, hours=5)
    assert coordinator.care.ph_known()["work"] == WORK_KIT
    # Older than a day it tells nothing.
    _test(coordinator, "ph", 7.1, hours=25)
    assert coordinator.care.ph_known()["value"] is None


async def test_the_last_reading_of_the_probe_or_a_newer_test(
    hass: HomeAssistant, mock_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    """With the pump just stopped the probe only has the reading it held."""
    coordinator = await _running(hass, mock_entry, freezer)
    hass.states.async_set(PUMP, "off")
    await run(hass, freezer, 10, ph=5.8, orp=716)
    known = coordinator.care.ph_known()
    assert known["value"] == pytest.approx(6.85)
    assert known["work"] == WORK_ESTIMATED
    text = coordinator.care.source_text(known, dt_util.utcnow())
    assert text == "probe, last reading, 10 min ago"

    freezer.tick(timedelta(hours=4))
    _test(coordinator, "ph", 7.0, hours=3, minutes=30)
    assert coordinator.care.ph_known()["work"] == WORK_KIT


async def test_a_test_never_starts_a_dose_of_the_pump(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
) -> None:
    """The test says 7.9; the probe, corrected, is at its setpoint."""
    coordinator = await _running(hass, mock_entry, freezer, ph=7.9)
    _test(coordinator, "ph", 7.9, minutes=10)
    await run(hass, freezer, 30, ph=7.9, orp=700)

    assert coordinator.care.ph_known()["value"] == 7.9
    assert coordinator.dosing.values[PRODUCT_ACID] == pytest.approx(7.4)
    assert hass.states.get("sensor.poolwise_acid_status").state == "in_range"
    assert doser.doses() == []
    # The suggestion by hand is worked out from the test all the same.
    assert hass.states.get(ACID_DOSE).attributes["ph_from"] == 7.9
    assert float(hass.states.get(ACID_DOSE).state) > 0


async def test_a_new_probe_being_validated_is_read_but_not_dosed_from(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
) -> None:
    """Its confidence is not low: it tells the pH, and nothing is dosed."""
    freezer.move_to(START)
    async_mock_service(hass, "notify", "phone")
    set_sources(hass, pump="on", ph="8.2", orp="700")
    await setup_entry(hass, mock_entry)
    coordinator = mock_entry.runtime_data
    coordinator.probes.new_probe("ph")
    await set_mode(hass, "acid", "auto")
    await run(hass, freezer, 40, ph=8.2, orp=700)

    assert coordinator.probes.unreliable("ph") == UNRELIABLE_VALIDATING
    known = coordinator.care.ph_known()
    assert known["value"] == pytest.approx(7.7)
    assert known["work"] == WORK_PROBE_CORRECTED
    assert hass.states.get(ACID_DOSE).attributes["ph_from"] == pytest.approx(7.7)
    assert doser.doses() == []
    assert hass.states.get("sensor.poolwise_acid_status").state == "low_confidence"


async def test_the_free_chlorine_follows_the_same_order(
    hass: HomeAssistant, mock_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    coordinator = await _running(hass, mock_entry, freezer)
    care = coordinator.care
    now = dt_util.utcnow()

    # A recent test, with nothing added since.
    _test(coordinator, "free_chlorine", 1.5, hours=1)
    assert care.free_chlorine_now(now)[:2] == (1.5, SOURCE_KIT)

    # Older than its priority: the ORP tells it, as a guess.
    _test(coordinator, "free_chlorine", 1.5, hours=22)
    value, source, _ = care.free_chlorine_now(now)
    assert value is not None
    assert source not in (SOURCE_KIT, SOURCE_PROBE)

    # An ORP probe that cannot be used: the older test stands in for it.
    hass.states.async_set("sensor.orp", "unavailable")
    coordinator.dosing.values[PRODUCT_CHLORINE] = None
    coordinator.dosing.last_valid.pop(PRODUCT_CHLORINE, None)
    assert care.free_chlorine_now(now)[:2] == (1.5, SOURCE_KIT)

    # Not after chlorine was added.
    await coordinator.async_log_manual_dose(
        PRODUCT_CHLORINE, 500, now - timedelta(hours=2)
    )
    assert care.free_chlorine_now(now)[0] is None
