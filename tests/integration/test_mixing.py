"""What "mixing" means: which dose is waited for, and for how long."""

from __future__ import annotations

from datetime import UTC, datetime

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry

from .conftest import ACID_PUMP, PUMP, FakeDoser, run, set_sources, setup_entry

START = datetime(2026, 12, 17, 11, 0, tzinfo=UTC)
STATUS = "sensor.poolwise_acid_status"
EXPLANATION = "sensor.poolwise_explanation"


async def _external_dose(
    hass: HomeAssistant,
    entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
) -> str:
    """100 mL of acid started from the controller; returns when it ended."""
    freezer.move_to(START)
    set_sources(hass, pump="on", ph="8.5")
    await setup_entry(hass, entry)
    await run(hass, freezer, 20, ph=8.5, orp=700)
    hass.states.async_set(ACID_PUMP, "on")
    await run(hass, freezer, 2, ph=8.5, orp=700)
    await doser.finish("acid", 100)
    return dt_util.as_local(dt_util.utcnow()).strftime("%H:%M")


def _text(hass: HomeAssistant) -> str:
    return hass.states.get(EXPLANATION).attributes["text"]


async def test_mixing_names_the_dose_and_the_minutes_left(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
) -> None:
    ended = await _external_dose(hass, mock_entry, freezer, doser)
    await run(hass, freezer, 5, ph=8.5, orp=700)
    status = hass.states.get(STATUS)
    assert status.state == "mixing"
    dose = status.attributes["mixing_dose"]
    # A dose nobody asked PoolWise for: it has no target, only what it gave.
    assert (dose["volume_ml"], dose["origin"]) == (100, "external")
    assert (
        dt_util.as_local(datetime.fromisoformat(dose["ended_at"])).strftime("%H:%M")
        == ended
    )
    assert status.attributes["mixing_minutes_left"] == 40
    assert status.attributes["mixing_paused"] is False
    assert (
        f"waiting for the {ended} acid dose to mix before measuring again"
        " · ~40 min left" in _text(hass)
    )

    await run(hass, freezer, 10, ph=8.5, orp=700)
    assert hass.states.get(STATUS).attributes["mixing_minutes_left"] == 30


async def test_the_mixing_waits_for_the_pump(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
) -> None:
    ended = await _external_dose(hass, mock_entry, freezer, doser)
    await run(hass, freezer, 5, ph=8.5, orp=700)
    hass.states.async_set(PUMP, "off")
    await hass.async_block_till_done()
    # An hour with the pump stopped: not a minute of mixing goes by.
    await run(hass, freezer, 60, ph=8.5, orp=700)
    status = hass.states.get(STATUS)
    assert status.state == "pump_off"
    assert status.attributes["mixing_dose"]["volume_ml"] == 100
    assert status.attributes["mixing_minutes_left"] == 40
    assert status.attributes["mixing_paused"] is True
    text = _text(hass)
    assert f"the {ended} acid dose still has ~40 min of mixing left" in text
    assert "the mixing goes on when the pump starts" in text

    hass.states.async_set(PUMP, "on")
    await hass.async_block_till_done()
    await run(hass, freezer, 10, ph=8.5, orp=700)
    status = hass.states.get(STATUS)
    assert status.attributes["mixing_paused"] is False
    assert status.attributes["mixing_minutes_left"] == 30


async def test_mixing_in_spanish(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
) -> None:
    hass.config.language = "es"
    ended = await _external_dose(hass, mock_entry, freezer, doser)
    await run(hass, freezer, 5, ph=8.5, orp=700)
    assert (
        f"esperando la mezcla de la dosis de ácido de las {ended} para volver a"
        " medir · faltan ~40 min" in _text(hass)
    )
    hass.states.async_set(PUMP, "off")
    await hass.async_block_till_done()
    await run(hass, freezer, 1, ph=8.5, orp=700)
    assert "la mezcla sigue cuando arranque la depuradora" in _text(hass)


async def test_nothing_is_said_about_mixing_once_the_dose_is_checked(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
) -> None:
    await _external_dose(hass, mock_entry, freezer, doser)
    await run(hass, freezer, 70, ph=8.4, orp=700)
    status = hass.states.get(STATUS)
    assert status.state != "mixing"
    assert status.attributes["mixing_dose"] is None
    assert status.attributes["mixing_minutes_left"] is None
    assert "to mix" not in _text(hass)
