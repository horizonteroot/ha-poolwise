"""Doses without effect: block, warn and do not take them from the bottle."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_mock_service,
)

from custom_components.poolwise.const import (
    CONF_ACID_SCALE,
    CONF_NOTIFY_SERVICE,
    DOMAIN,
    PRODUCT_ACID,
)

from .conftest import ACID_PUMP, FakeDoser, run, set_mode, set_sources, setup_entry

START = datetime(2026, 7, 1, 8, 0, tzinfo=UTC)
SCALE = "sensor.acid_bottle_weight"


@pytest.fixture
def entry_options(entry_options: dict[str, Any]) -> dict[str, Any]:
    return {**entry_options, CONF_NOTIFY_SERVICE: "notify.phone"}


def _sensor(hass: HomeAssistant, key: str):
    return hass.states.get(f"sensor.poolwise_{key}")


def _blocked(hass: HomeAssistant) -> bool:
    return hass.states.get("binary_sensor.poolwise_acid_blocked").state == "on"


async def _external_dose(
    hass: HomeAssistant,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
    volume: float,
    *,
    ph_before: float = 7.9,
    ph_after: float = 7.9,
    weight_after: str | None = None,
) -> None:
    """The controller doses by itself (or someone doses from its own menu)."""
    hass.states.async_set(ACID_PUMP, "on")
    await run(hass, freezer, 3, ph=ph_before, orp=700)
    if weight_after is not None:
        hass.states.async_set(SCALE, weight_after, {"unit_of_measurement": "kg"})
    await doser.finish("acid", volume)
    await run(hass, freezer, 60, ph=ph_after, orp=700)


async def _start(
    hass: HomeAssistant, entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    freezer.move_to(START)
    set_sources(hass, pump="on", ph="7.9")
    await setup_entry(hass, entry)
    await run(hass, freezer, 20, ph=7.9, orp=700)


async def test_two_doses_of_any_origin_without_effect_block_and_warn(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
) -> None:
    notifications = async_mock_service(hass, "notify", "phone")
    await _start(hass, mock_entry, freezer)
    bottle = mock_entry.runtime_data.bottles[PRODUCT_ACID]

    await _external_dose(hass, freezer, doser, 250)
    assert not _blocked(hass)
    assert _sensor(hass, "acid_remaining").attributes["unconfirmed_ml"] == 250
    assert notifications == []
    await _external_dose(hass, freezer, doser, 300)

    assert _blocked(hass)
    assert len(notifications) == 1
    assert "acid blocked" in notifications[0].data["title"]
    message = notifications[0].data["message"]
    # How much was counted for nothing, and where to look.
    assert "550 mL of acid were counted in 2 doses with no effect" in message
    assert "check the suction tube and the priming of the bottle" in message
    assert "Adjust a bottle" in message
    # Counted, but marked: the user decides whether it left the bottle.
    remaining = _sensor(hass, "acid_remaining")
    assert remaining.attributes["unconfirmed_ml"] == 550
    assert [d["volume_ml"] for d in remaining.attributes["unconfirmed_doses"]] == [
        250,
        300,
    ]
    assert bottle.consumed_ml == 550

    # Blocked means the automatic loop does not dose, whatever the pH.
    await set_mode(hass, "acid", "auto")
    await run(hass, freezer, 120, ph=7.9, orp=700)
    assert _sensor(hass, "acid_status").state == "blocked"
    assert doser.doses() == []

    # Give the doses back to the bottle: nothing was really taken from it.
    await hass.services.async_call(
        DOMAIN,
        "adjust_bottle",
        {"product": "acid", "unconfirmed": "refund"},
        blocking=True,
    )
    assert bottle.consumed_ml == 0
    assert _sensor(hass, "acid_remaining").attributes["unconfirmed_ml"] == 0
    # The statistics are not touched.
    assert bottle.total_ml == 550

    await hass.services.async_call(
        "button", "press", {"entity_id": "button.poolwise_acid_resume"}, blocking=True
    )
    await run(hass, freezer, 1, ph=7.9, orp=700)
    assert not _blocked(hass)
    assert len(doser.doses()) == 1


async def test_unconfirmed_doses_can_be_kept_counted(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
) -> None:
    await _start(hass, mock_entry, freezer)
    bottle = mock_entry.runtime_data.bottles[PRODUCT_ACID]
    await _external_dose(hass, freezer, doser, 200)
    assert bottle.unconfirmed_ml == 200
    await hass.services.async_call(
        DOMAIN,
        "adjust_bottle",
        {"product": "acid", "unconfirmed": "keep"},
        blocking=True,
    )
    assert bottle.unconfirmed_ml == 0
    assert bottle.consumed_ml == 200


async def test_an_effective_dose_in_between_does_not_block(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
) -> None:
    notifications = async_mock_service(hass, "notify", "phone")
    await _start(hass, mock_entry, freezer)
    await _external_dose(hass, freezer, doser, 200)
    await _external_dose(hass, freezer, doser, 200, ph_after=7.8)
    assert _sensor(hass, "acid_status").attributes["last_assessment"]["result"] == (
        "effective"
    )
    await _external_dose(hass, freezer, doser, 200, ph_before=7.8, ph_after=7.8)
    assert not _blocked(hass)
    assert notifications == []
    # Only the doses that did nothing stay unconfirmed.
    assert _sensor(hass, "acid_remaining").attributes["unconfirmed_ml"] == 400


async def test_a_new_bottle_clears_the_unconfirmed_doses(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
) -> None:
    await _start(hass, mock_entry, freezer)
    await _external_dose(hass, freezer, doser, 200)
    await _external_dose(hass, freezer, doser, 200)
    assert _blocked(hass)
    await hass.services.async_call(
        "button",
        "press",
        {"entity_id": "button.poolwise_acid_new_bottle"},
        blocking=True,
    )
    await run(hass, freezer, 1, ph=7.9, orp=700)
    assert not _blocked(hass)
    assert _sensor(hass, "acid_remaining").attributes["unconfirmed_ml"] == 0


class TestWithAScale:
    """A scale under the bottle tells whether the liquid left it."""

    @pytest.fixture
    def entry_options(self, entry_options: dict[str, Any]) -> dict[str, Any]:
        return {**entry_options, CONF_ACID_SCALE: SCALE}

    async def test_nothing_left_the_bottle_blocks_at_the_first_dose(
        self,
        hass: HomeAssistant,
        mock_entry: MockConfigEntry,
        freezer: FrozenDateTimeFactory,
        doser: FakeDoser,
    ) -> None:
        notifications = async_mock_service(hass, "notify", "phone")
        hass.states.async_set(SCALE, "21.40", {"unit_of_measurement": "kg"})
        await _start(hass, mock_entry, freezer)
        await _external_dose(hass, freezer, doser, 400, weight_after="21.40")
        assert _blocked(hass)
        assert len(notifications) == 1
        message = notifications[0].data["message"]
        assert "400 mL of acid were counted with no effect" in message
        assert "the scale says nothing left the bottle" in message
        assert "check the suction tube and the priming" in message
        assert _sensor(hass, "acid_remaining").attributes["unconfirmed_ml"] == 400

    async def test_liquid_that_left_the_bottle_is_not_blamed_on_the_suction(
        self,
        hass: HomeAssistant,
        mock_entry: MockConfigEntry,
        freezer: FrozenDateTimeFactory,
        doser: FakeDoser,
    ) -> None:
        notifications = async_mock_service(hass, "notify", "phone")
        hass.states.async_set(SCALE, "21.40", {"unit_of_measurement": "kg"})
        await _start(hass, mock_entry, freezer)
        await _external_dose(hass, freezer, doser, 400, weight_after="20.96")
        # The scale saw it go: one dose is not enough to block.
        assert not _blocked(hass)
        assert _sensor(hass, "acid_remaining").attributes["unconfirmed_ml"] == 0
        await _external_dose(hass, freezer, doser, 400, weight_after="20.52")
        assert _blocked(hass)
        assert len(notifications) == 1
        message = notifications[0].data["message"]
        assert "the suction works" in message
        assert "leak before the injector" in message
        assert "suction tube" not in message
        # It did leave the bottle: nothing to give back.
        assert _sensor(hass, "acid_remaining").attributes["unconfirmed_ml"] == 0
