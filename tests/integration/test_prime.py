"""Priming a peristaltic pump with its outlet in a container: the interlock
lets that pump run with the filtration pump stopped, within a volume and a
time, and nothing of it counts as a dose. And discards that keep the doses
poured by hand."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.util import dt as dt_util
import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_mock_service,
)

from custom_components.poolwise.const import (
    CONF_NOTIFY_SERVICE,
    DOMAIN,
    PRODUCT_ACID,
    PRODUCT_CHLORINE,
)

from .conftest import (
    ACID_PUMP,
    CHLORINE_PUMP,
    FakeDoser,
    advance,
    run,
    set_sources,
    setup_entry,
)

START = datetime(2026, 12, 24, 12, 0, tzinfo=UTC)
DOSE = "sensor.poolwise_chlorine_dose"
DOSED = "sensor.poolwise_chlorine_dosed_today"


@pytest.fixture
def entry_options(entry_options: dict[str, Any]) -> dict[str, Any]:
    return {**entry_options, CONF_NOTIFY_SERVICE: "notify.phone"}


async def _start(
    hass: HomeAssistant,
    entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    pump: str = "off",
) -> list[Any]:
    freezer.move_to(START)
    notifications = async_mock_service(hass, "notify", "phone")
    set_sources(hass, pump=pump, ph="7.4", orp="700")
    await setup_entry(hass, entry)
    await run(hass, freezer, 5, ph=7.4, orp=700)
    return notifications


async def _call(hass: HomeAssistant, service: str, **data: Any) -> Any:
    result = await hass.services.async_call(
        DOMAIN,
        service,
        data,
        blocking=True,
        return_response=service in ("prime", "discard_doses"),
    )
    await hass.async_block_till_done()
    return result


def _explanation(hass: HomeAssistant) -> str:
    return hass.states.get("sensor.poolwise_explanation").attributes["text"]


async def test_priming_with_the_pump_stopped(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
) -> None:
    """New tubes on the chlorine pump, its outlet in a cup, the filtration
    pump stopped: the run is allowed, counts for nothing, and the interlock
    is back when it ends."""
    await _start(hass, mock_entry, freezer)
    coordinator = mock_entry.runtime_data
    dosing = coordinator.dosing
    bottle = coordinator.bottles[PRODUCT_CHLORINE]
    today = dt_util.now().date().isoformat()

    # Not without saying where the outlet is.
    with pytest.raises(ServiceValidationError) as error:
        await _call(hass, "prime", product="chlorine")
    assert error.value.translation_key == "prime_confirm"
    assert doser.doses() == []

    result = await _call(hass, "prime", product="chlorine", confirm=True)
    assert result["volume"] == 50
    assert len(doser.doses()) == 1
    assert doser.doses()[0][0] == "chlorine_dose"
    await run(hass, freezer, 1, ph=7.4, orp=700)
    # The pump turns with no flow, and nothing stops it.
    assert hass.states.get(CHLORINE_PUMP).state == "on"
    assert "chlorine_stop" not in doser.names()
    assert dosing.interlock_trips == 0
    assert hass.states.get("binary_sensor.poolwise_interlock_alarm").state == "off"
    dose = hass.states.get(DOSE)
    assert dose.state == "priming"
    assert dose.attributes["priming"]["target_ml"] == 50
    assert "Priming the chlorine pump: 50 mL, outlet in a container." in _explanation(
        hass
    )
    # Only for that product: the acid pump is stopped as always.
    hass.states.async_set(ACID_PUMP, "on")
    await hass.async_block_till_done()
    assert "acid_stop" in doser.names()
    assert dosing.interlock_trips == 1
    # And one pump at a time.
    with pytest.raises(ServiceValidationError) as error:
        await _call(hass, "prime", product="acid", confirm=True)
    assert error.value.translation_key == "dose_busy"

    await doser.finish("chlorine", 50)
    await run(hass, freezer, 2, ph=7.4, orp=700)

    # Over: nothing of it is a dose.
    dose = hass.states.get(DOSE)
    assert dose.state == "idle"
    assert dose.attributes["priming"] is None
    assert dose.attributes["last_prime"]["reason"] == "done"
    assert dose.attributes["last_prime"]["volume_ml"] == 50
    assert dose.attributes["last_dose"] is None
    assert float(hass.states.get(DOSED).state) == 0
    assert bottle.consumed_ml == 0
    assert bottle.daily.get(today, 0) == 0
    assert coordinator.smart.accumulator.chlorine_ml == 0
    states = dosing.controller.states[PRODUCT_CHLORINE]
    assert states.pending is None and states.active is None
    assert [d for d in dosing.controller.doses if d["product"] == "chlorine"] == []
    assert "Priming" not in _explanation(hass)
    assert "chlorine_stop" not in doser.names()

    # The interlock covers the pump again.
    hass.states.async_set(CHLORINE_PUMP, "on")
    await hass.async_block_till_done()
    assert "chlorine_stop" in doser.names()
    assert dosing.interlock_trips == 2


async def test_priming_is_cut_at_its_longest_time(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
) -> None:
    notifications = await _start(hass, mock_entry, freezer)
    dosing = mock_entry.runtime_data.dosing

    await _call(hass, "prime", product="chlorine", volume=200, confirm=True)
    await advance(hass, freezer, minutes=2)
    assert hass.states.get(DOSE).state == "priming"
    assert "chlorine_stop" not in doser.names()

    # Three minutes and the pump still turns: stopped, and said.
    await advance(hass, freezer, minutes=1, seconds=5)
    assert "chlorine_stop" in doser.names()
    assert hass.states.get(CHLORINE_PUMP).state == "off"
    dose = hass.states.get(DOSE)
    assert dose.state == "idle"
    assert dose.attributes["last_prime"]["reason"] == "timeout"
    assert dosing.priming is None
    assert dosing.interlock_trips == 0
    assert any(n.data["title"] == "PoolWise: priming stopped" for n in notifications)
    # What the counter adds a moment later is still the priming.
    await doser.finish("chlorine", 120)
    await run(hass, freezer, 2, ph=7.4, orp=700)
    assert float(hass.states.get(DOSED).state) == 0
    assert mock_entry.runtime_data.bottles[PRODUCT_CHLORINE].consumed_ml == 0
    assert hass.states.get(DOSE).attributes["last_prime"]["volume_ml"] == 120


async def test_priming_can_be_stopped(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
) -> None:
    await _start(hass, mock_entry, freezer)
    with pytest.raises(ServiceValidationError) as error:
        await _call(hass, "cancel_prime")
    assert error.value.translation_key == "prime_not_running"

    await _call(hass, "prime", product="acid", confirm=True)
    await run(hass, freezer, 1, ph=7.4, orp=700)
    assert hass.states.get(ACID_PUMP).state == "on"
    await _call(hass, "cancel_prime")
    await hass.async_block_till_done()

    assert "acid_stop" in doser.names()
    assert hass.states.get(ACID_PUMP).state == "off"
    dosing = mock_entry.runtime_data.dosing
    assert dosing.priming is None
    assert dosing.last_prime["reason"] == "cancelled"
    assert dosing.interlock_trips == 0


async def test_priming_with_the_pump_running_is_not_a_dose_either(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
) -> None:
    await _start(hass, mock_entry, freezer, pump="on")
    coordinator = mock_entry.runtime_data
    await _call(hass, "prime", product="chlorine", volume=80, confirm=True)
    await run(hass, freezer, 1, ph=7.4, orp=700)
    await doser.finish("chlorine", 80)
    await run(hass, freezer, 30, ph=7.4, orp=700)

    assert float(hass.states.get(DOSED).state) == 0
    assert coordinator.bottles[PRODUCT_CHLORINE].consumed_ml == 0
    assert coordinator.dosing.controller.states[PRODUCT_CHLORINE].last_dose is None

    # What was thrown away comes off the bottle, and off nothing else.
    await _call(hass, "adjust_bottle", product="chlorine", wasted=30)
    bottle = coordinator.bottles[PRODUCT_CHLORINE]
    assert bottle.consumed_ml == 30
    assert sum(bottle.daily.values()) == 0
    assert float(hass.states.get(DOSED).state) == 0


async def test_discarding_doses_keeps_the_ones_poured_by_hand(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
) -> None:
    """The pump counted 300 mL that never left the tubes; 30 mL were poured
    by hand and logged. Discarding the first must not take the second."""
    await _start(hass, mock_entry, freezer, pump="on")
    coordinator = mock_entry.runtime_data
    hass.states.async_set(CHLORINE_PUMP, "on")
    await run(hass, freezer, 3, ph=7.4, orp=700)
    await doser.finish("chlorine", 300)
    await run(hass, freezer, 90, ph=7.4, orp=700)
    await _call(hass, "log_manual_dose", product="chlorine", volume=30)
    await run(hass, freezer, 2, ph=7.4, orp=700)
    assert float(hass.states.get(DOSED).state) == 330

    result = await _call(hass, "discard_doses", product="chlorine")

    assert (result["doses"], result["volume_ml"]) == (1, 300)
    assert result["manual_doses_kept"] == 1
    assert float(hass.states.get(DOSED).state) == 30
    doses = [
        d for d in coordinator.dosing.controller.doses if d["product"] == "chlorine"
    ]
    assert [(d["origin"], d.get("discarded")) for d in doses] == [
        ("external", True),
        ("manual_log", None),
    ]
    assert coordinator.dosing.controller.states[PRODUCT_ACID].last_dose is None

    # Asked for, the manual ones go too.
    result = await _call(hass, "discard_doses", product="chlorine", include_manual=True)
    assert (result["doses"], result["volume_ml"]) == (1, 30)
    assert result["manual_doses_kept"] == 0
    assert float(hass.states.get(DOSED).state) == 0
