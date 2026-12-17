"""Doses counted that never reached the water: resets, discards, detection."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.util import dt as dt_util
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.poolwise.const import DOMAIN, PRODUCT_ACID, PRODUCT_CHLORINE

from .conftest import CHLORINE_PUMP, FakeDoser, run, set_sources, setup_entry

START = datetime(2026, 7, 1, 8, 0, tzinfo=UTC)
STATUS = "sensor.poolwise_chlorine_status"
DOSED = "sensor.poolwise_chlorine_dosed_today"


async def _start(
    hass: HomeAssistant, entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    """Pump running, pH fine, ORP low; chlorine in shadow, as installed."""
    freezer.move_to(START)
    set_sources(hass, pump="on", ph="7.4", orp="600")
    await setup_entry(hass, entry)
    await run(hass, freezer, 20, ph=7.4, orp=600)


async def _dose(
    hass: HomeAssistant,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
    volume: float,
    *,
    orp_after: float = 600,
) -> None:
    """The controller turns the chlorine pump by itself for a while."""
    hass.states.async_set(CHLORINE_PUMP, "on")
    await run(hass, freezer, 3, ph=7.4, orp=600)
    await doser.finish("chlorine", volume)
    await run(hass, freezer, 60, ph=7.4, orp=orp_after)


def _learn_something(entry: MockConfigEntry) -> None:
    """Pretend every model has learned from a few days."""
    coordinator = entry.runtime_data
    model = coordinator.smart.model
    for regression, constant in (
        (model.thermal, 0.3),
        (model.ph, 0.048),
        (model.chlorine, 24.17),
    ):
        regression.theta[0] = constant
        regression.samples = 2
    states = coordinator.dosing.controller.states
    states[PRODUCT_ACID].responses = [0.001, 0.0011]
    states[PRODUCT_CHLORINE].responses = [0.05, 0.06]


async def test_reset_of_the_chlorine_alone_keeps_the_rest(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
) -> None:
    await _start(hass, mock_entry, freezer)
    _learn_something(mock_entry)
    coordinator = mock_entry.runtime_data
    model = coordinator.smart.model

    await hass.services.async_call(
        DOMAIN,
        "reset_learning",
        {"models": ["chlorine", "chlorine_response"]},
        blocking=True,
    )
    # The chlorine demand is back on its prior, with nothing learned.
    assert (model.chlorine.theta[0], model.chlorine.samples) == (30.0, 0)
    states = coordinator.dosing.controller.states
    assert states[PRODUCT_CHLORINE].responses == []
    # The water temperature, the pH drift and the acid stay as they were.
    assert (model.thermal.theta[0], model.thermal.samples) == (0.3, 2)
    assert (model.ph.theta[0], model.ph.samples) == (0.048, 2)
    assert states[PRODUCT_ACID].responses == [0.001, 0.0011]


async def test_reset_with_no_models_forgets_everything(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
) -> None:
    await _start(hass, mock_entry, freezer)
    _learn_something(mock_entry)
    await hass.services.async_call(DOMAIN, "reset_learning", {}, blocking=True)
    coordinator = mock_entry.runtime_data
    model = coordinator.smart.model
    assert model.thermal.samples == model.ph.samples == model.chlorine.samples == 0
    states = coordinator.dosing.controller.states
    assert states[PRODUCT_ACID].responses == states[PRODUCT_CHLORINE].responses == []


async def test_an_unknown_model_is_refused(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    await _start(hass, mock_entry, freezer)
    with pytest.raises(Exception, match="models"):
        await hass.services.async_call(
            DOMAIN, "reset_learning", {"models": ["everything"]}, blocking=True
        )


async def test_discarding_doses_takes_them_out_of_the_statistics(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
) -> None:
    await _start(hass, mock_entry, freezer)
    coordinator = mock_entry.runtime_data
    bottle = coordinator.bottles[PRODUCT_CHLORINE]
    today = dt_util.now().date()
    # One dose that did raise the ORP, so the days count for the average.
    await _dose(hass, freezer, doser, 300, orp_after=640)
    await _dose(hass, freezer, doser, 250, orp_after=640)
    _learn_something(mock_entry)
    assert float(hass.states.get(DOSED).state) == 550
    assert bottle.daily[today.isoformat()] == 550
    assert coordinator.smart.accumulator.chlorine_ml == 550

    result = await hass.services.async_call(
        DOMAIN,
        "discard_doses",
        {"product": "chlorine"},
        blocking=True,
        return_response=True,
    )
    assert result["doses"] == 2
    assert result["volume_ml"] == 550
    assert result["days"] == [today.isoformat()]
    assert result["model_relearned"] == "chlorine"
    await hass.async_block_till_done()
    # Out of PoolWise's own statistics...
    assert float(hass.states.get(DOSED).state) == 0
    assert bottle.daily[today.isoformat()] == 0
    assert bottle.daily_average(today) == 0
    assert coordinator.smart.accumulator.chlorine_ml == 0
    assert coordinator.smart.discarded[PRODUCT_CHLORINE] == {today.isoformat(): 550}
    # ... and of what was learned: the demand model starts again, the
    # response the doses had taught is forgotten, the rest stays.
    model = coordinator.smart.model
    assert (model.chlorine.theta[0], model.chlorine.samples) == (30.0, 0)
    assert (model.ph.theta[0], model.thermal.theta[0]) == (0.048, 0.3)
    states = coordinator.dosing.controller.states
    assert states[PRODUCT_CHLORINE].responses == []
    assert states[PRODUCT_ACID].responses == [0.001, 0.0011]
    # The bottle is not touched: "Adjust a bottle" settles that.
    assert bottle.consumed_ml == 550
    # The doses stay in the log, marked.
    doses = [
        d for d in coordinator.dosing.controller.doses if d["product"] == "chlorine"
    ]
    assert [d.get("discarded") for d in doses] == [True, True]
    last = hass.states.get("sensor.poolwise_chlorine_dose").attributes["last_dose"]
    assert last["discarded"] is True
    # Nothing is discarded twice.
    again = await hass.services.async_call(
        DOMAIN,
        "discard_doses",
        {"product": "chlorine"},
        blocking=True,
        return_response=True,
    )
    assert (again["doses"], again["volume_ml"]) == (0, 0)


async def test_only_the_doses_of_the_period_are_discarded(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
) -> None:
    await _start(hass, mock_entry, freezer)
    coordinator = mock_entry.runtime_data
    await _dose(hass, freezer, doser, 300, orp_after=640)
    between = dt_util.utcnow()
    await _dose(hass, freezer, doser, 250, orp_after=640)

    result = await hass.services.async_call(
        DOMAIN,
        "discard_doses",
        {"product": "chlorine", "start": between.isoformat()},
        blocking=True,
        return_response=True,
    )
    assert (result["doses"], result["volume_ml"]) == (1, 250)
    await hass.async_block_till_done()
    assert float(hass.states.get(DOSED).state) == 300
    doses = [
        d for d in coordinator.dosing.controller.doses if d["product"] == "chlorine"
    ]
    assert [d.get("discarded", False) for d in doses] == [False, True]
    # The acid is another product: nothing of it is touched.
    assert float(hass.states.get("sensor.poolwise_acid_dosed_today").state) == 0

    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            DOMAIN,
            "discard_doses",
            {
                "product": "chlorine",
                "start": between.isoformat(),
                "end": (between - timedelta(hours=1)).isoformat(),
            },
            blocking=True,
        )


async def test_doses_that_move_nothing_are_taken_for_an_unprimed_pump(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
) -> None:
    await _start(hass, mock_entry, freezer)
    coordinator = mock_entry.runtime_data
    bottle = coordinator.bottles[PRODUCT_CHLORINE]
    today = dt_util.now().date().isoformat()

    await _dose(hass, freezer, doser, 300)
    status = hass.states.get(STATUS)
    assert status.attributes["possibly_unprimed"] is False
    assert bottle.daily[today] == 300

    await _dose(hass, freezer, doser, 250)
    status = hass.states.get(STATUS)
    assert status.attributes["possibly_unprimed"] is True
    assert status.attributes["doses_without_effect"] == 2
    # Both doses are unconfirmed in the bottle, and out of the usual
    # consumption and of what the pool model learns from the day...
    assert bottle.unconfirmed_ml == 550
    assert bottle.daily[today] == 0
    assert coordinator.smart.accumulator.chlorine_ml == 0
    # ... but still counted: the bottle, and the daily limit, which is a
    # safety, are not PoolWise's to forgive.
    assert bottle.consumed_ml == 550
    assert float(hass.states.get(DOSED).state) == 550
    warning = hass.states.get("sensor.poolwise_chlorine_dose").attributes["warning"]
    assert warning["kind"] == "possibly_unprimed"
    assert (warning["doses"], warning["volume_ml"]) == (2, 550)

    # A third one is taken out too, on its own.
    await _dose(hass, freezer, doser, 200)
    assert bottle.unconfirmed_ml == 750
    assert bottle.daily[today] == 0
    assert hass.states.get(STATUS).attributes["possibly_unprimed"] is True


async def test_a_dose_that_works_is_not_taken_for_an_unprimed_pump(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
) -> None:
    await _start(hass, mock_entry, freezer)
    coordinator = mock_entry.runtime_data
    bottle = coordinator.bottles[PRODUCT_CHLORINE]
    today = dt_util.now().date().isoformat()
    await _dose(hass, freezer, doser, 300)
    await _dose(hass, freezer, doser, 250, orp_after=640)
    assert hass.states.get(STATUS).attributes["possibly_unprimed"] is False
    assert bottle.daily[today] == 550
    assert coordinator.dosing.controller.states[PRODUCT_CHLORINE].dry_count == 0
