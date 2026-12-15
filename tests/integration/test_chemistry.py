"""The closed loop on a running Home Assistant."""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime
from typing import Any

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_mock_service,
)

from custom_components.poolwise.const import CONF_NOTIFY_SERVICE

from .conftest import (
    ACID_PUMP,
    PUMP,
    FakeDoser,
    call_dose,
    run,
    set_mode,
    set_sources,
    setup_entry,
)

START = datetime(2026, 7, 1, 8, 0, tzinfo=UTC)


@pytest.fixture
def entry_options(entry_options: dict[str, Any]) -> dict[str, Any]:
    """Warnings through a notify action."""
    return {**entry_options, CONF_NOTIFY_SERVICE: "notify.phone"}


def _state(hass: HomeAssistant, key: str) -> str:
    return hass.states.get(f"sensor.poolwise_{key}").state


async def test_shadow_mode_never_calls_an_action(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
) -> None:
    freezer.move_to(START)
    set_sources(hass, pump="on", ph="7.7", orp="600")
    await setup_entry(hass, mock_entry)
    assert hass.states.get("select.poolwise_acid_mode").state == "shadow"
    assert hass.states.get("select.poolwise_chlorine_mode").state == "shadow"

    await run(hass, freezer, 14, ph=7.7, orp=600)
    assert _state(hass, "acid_status") == "waiting_flow"
    await run(hass, freezer, 240, ph=7.7, orp=600)
    assert doser.calls == []
    assert _state(hass, "acid_status") == "would_dose"
    assert _state(hass, "chlorine_status") == "would_dose"
    assert float(_state(hass, "acid_proposed_dose")) == 150
    assert float(_state(hass, "ph")) == 7.7
    assert float(_state(hass, "orp")) == 600
    # Shadow raises no urgency: that would act through SolarSplit.
    assert hass.states.get("binary_sensor.poolwise_urgency").state == "off"
    assert "would dose 150 mL of acid (shadow mode)" in _state(hass, "explanation")
    hass.config.language = "es"
    await run(hass, freezer, 1, ph=7.7, orp=600)
    text = hass.states.get("sensor.poolwise_explanation").attributes["text"]
    assert "pH 7,7: dosificaría 150 mL de ácido (modo sombra)." in text
    assert "ORP 600: dosificaría 150 mL de cloro (modo sombra)." in text


async def test_automatic_loop_ph_first_then_chlorine(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
) -> None:
    freezer.move_to(START)
    set_sources(hass, pump="on", ph="7.8", orp="620")
    await setup_entry(hass, mock_entry)
    await set_mode(hass, "acid", "auto")
    await set_mode(hass, "chlorine", "auto")
    await run(hass, freezer, 16, ph=7.7, orp=620)

    # pH first, with a bounded duration (150 mL at 50 mL/min).
    assert doser.calls == [("acid_dose", {"my_volume": 150.0, "my_duration": 3})]
    assert _state(hass, "acid_status") == "dosing"
    assert _state(hass, "chlorine_status") == "ph_first"
    await run(hass, freezer, 3, ph=7.7, orp=620)
    await doser.finish("acid", 150)
    assert _state(hass, "acid_status") == "mixing"
    assert float(_state(hass, "acid_dosed_today")) == 150
    assert float(_state(hass, "acid_remaining")) == 19850

    # 15 minutes between products.
    await run(hass, freezer, 14, ph=7.65, orp=620)
    assert len(doser.calls) == 1
    assert _state(hass, "chlorine_status") == "waiting_other"
    await run(hass, freezer, 2, ph=7.65, orp=620)
    assert doser.calls[1] == ("chlorine_dose", {"my_volume": 150.0, "my_duration": 3})
    await run(hass, freezer, 3, ph=7.6, orp=630)
    await doser.finish("chlorine", 150)

    # After the mixing time the effect is measured; the pH is fine now.
    await run(hass, freezer, 45, ph=7.45, orp=690)
    assert _state(hass, "acid_status") == "in_range"
    status = hass.states.get("sensor.poolwise_acid_status")
    assert status.attributes["last_assessment"]["result"] == "effective"
    assert status.attributes["last_assessment"]["change"] == pytest.approx(0.25)
    await run(hass, freezer, 20, ph=7.45, orp=690)
    assert _state(hass, "chlorine_status") == "in_range"
    assert len(doser.calls) == 2


async def test_block_after_two_doses_without_effect_and_resume(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
) -> None:
    notifications = async_mock_service(hass, "notify", "phone")
    freezer.move_to(START)
    set_sources(hass, pump="on", ph="7.9")
    await setup_entry(hass, mock_entry)
    await set_mode(hass, "acid", "auto")
    for doses in (1, 2):
        await run(hass, freezer, 16 if doses == 1 else 1, ph=7.9, orp=700)
        assert len(doser.doses()) == doses
        await run(hass, freezer, 3, ph=7.9, orp=700)
        await doser.finish("acid", 150)
        await run(hass, freezer, 60, ph=7.9, orp=700)

    assert _state(hass, "acid_status") == "blocked"
    assert hass.states.get("binary_sensor.poolwise_acid_blocked").state == "on"
    assert len(notifications) == 1
    assert "acid blocked" in notifications[0].data["title"]
    await run(hass, freezer, 180, ph=7.9, orp=700)
    assert len(doser.doses()) == 2
    assert len(notifications) == 1
    # Blocked: no urgency either, circulation would not help.
    assert hass.states.get("binary_sensor.poolwise_urgency").state == "off"

    await hass.services.async_call(
        "button", "press", {"entity_id": "button.poolwise_acid_resume"}, blocking=True
    )
    await run(hass, freezer, 1, ph=7.9, orp=700)
    assert hass.states.get("binary_sensor.poolwise_acid_blocked").state == "off"
    assert len(doser.doses()) == 3


async def test_dose_that_does_not_start_is_retried_later(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
) -> None:
    freezer.move_to(START)
    set_sources(hass, pump="on", ph="7.9")
    await setup_entry(hass, mock_entry)
    await set_mode(hass, "acid", "auto")
    doser.dose_starts = False
    await run(hass, freezer, 16, ph=7.9, orp=700)
    assert len(doser.doses()) == 1
    await run(hass, freezer, 3, ph=7.9, orp=700)
    assert _state(hass, "acid_status") == "retry_wait"
    assert float(_state(hass, "acid_dosed_today")) == 0
    await run(hass, freezer, 5, ph=7.9, orp=700)
    assert len(doser.doses()) == 1
    doser.dose_starts = True
    await run(hass, freezer, 6, ph=7.9, orp=700)
    assert len(doser.doses()) == 2
    assert hass.states.get(ACID_PUMP).state == "on"


async def test_urgency_when_a_correction_waits_for_the_pump(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
) -> None:
    freezer.move_to(START)
    set_sources(hass, pump="on", ph="7.45", orp="640")
    await setup_entry(hass, mock_entry)
    await run(hass, freezer, 20, ph=7.45, orp=640)
    assert _state(hass, "chlorine_status") == "would_dose"
    assert hass.states.get("binary_sensor.poolwise_urgency").state == "off"

    # The pump stops with the ORP low. In automatic, the correction that is
    # waiting needs circulation.
    hass.states.async_set(PUMP, "off")
    await set_mode(hass, "chlorine", "auto")
    await run(hass, freezer, 5, ph=7.45, orp=640)
    urgency = hass.states.get("binary_sensor.poolwise_urgency")
    assert urgency.state == "on"
    assert urgency.attributes["reasons"] == ["chlorine_correction"]
    assert _state(hass, "chlorine_status") == "pump_off"
    assert doser.doses() == []
    assert "ORP 640 (last reading with flow)" in _state(hass, "explanation")


async def test_manual_dose_respects_the_limits(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
) -> None:
    freezer.move_to(START)
    set_sources(hass, pump="on")
    await setup_entry(hass, mock_entry)
    await run(hass, freezer, 2, ph=7.4, orp=700)

    async def dose(product: str, volume: float) -> asyncio.Task:
        return await call_dose(hass, product=product, volume=volume)

    with pytest.raises(ServiceValidationError) as error:
        await dose("acid", 301)
    assert error.value.translation_key == "dose_above_maximum"

    # It works in shadow mode: it is the user who doses.
    await dose("chlorine", 200)
    assert doser.calls == [("chlorine_dose", {"my_volume": 200.0, "my_duration": 4})]
    with pytest.raises(ServiceValidationError) as error:
        await dose("acid", 100)  # never two products at once
    assert error.value.translation_key == "dose_busy"
    await run(hass, freezer, 4, ph=7.4, orp=700)
    await doser.finish("chlorine", 200)
    with pytest.raises(ServiceValidationError) as error:
        await dose("acid", 100)  # nor within the pause between products
    assert error.value.translation_key == "dose_busy"

    for _ in range(2):
        await run(hass, freezer, 16, ph=7.4, orp=700)
        await dose("chlorine", 300)
        await run(hass, freezer, 6, ph=7.4, orp=700)
        await doser.finish("chlorine", 300)
    await run(hass, freezer, 16, ph=7.4, orp=700)
    with pytest.raises(ServiceValidationError) as error:
        await dose("chlorine", 300)
    assert error.value.translation_key == "dose_daily_limit"
    assert error.value.translation_placeholders == {"remaining": "200"}
    last = await dose("chlorine", 200)
    assert len(doser.doses()) == 4
    await run(hass, freezer, 4, ph=7.4, orp=700)
    await doser.finish("chlorine", 200)
    await last


async def test_alarm_is_debounced_and_sent_once(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
) -> None:
    notifications = async_mock_service(hass, "notify", "phone")
    freezer.move_to(START)
    set_sources(hass, pump="on")
    await setup_entry(hass, mock_entry)
    await run(hass, freezer, 20, ph=7.4, orp=700)

    # A short excursion is not reported.
    await run(hass, freezer, 20, ph=8.3, orp=700)
    await run(hass, freezer, 20, ph=7.5, orp=700)
    assert not notifications
    assert hass.states.get("binary_sensor.poolwise_ph_alarm").state == "off"

    await run(hass, freezer, 29, ph=8.3, orp=700)
    assert not notifications
    await run(hass, freezer, 3, ph=8.3, orp=700)
    assert len(notifications) == 1
    assert notifications[0].data["title"] == "PoolWise: pH high"
    assert "8.3" in notifications[0].data["message"]
    assert hass.states.get("binary_sensor.poolwise_ph_alarm").state == "on"
    await run(hass, freezer, 300, ph=8.3, orp=700)
    assert len(notifications) == 1

    await run(hass, freezer, 2, ph=7.5, orp=540)
    assert hass.states.get("binary_sensor.poolwise_ph_alarm").state == "off"
    await run(hass, freezer, 32, ph=7.5, orp=540)
    assert len(notifications) == 2
    assert notifications[1].data["title"] == "PoolWise: ORP low"


async def test_dosing_state_survives_a_restart(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
) -> None:
    freezer.move_to(START)
    set_sources(hass, pump="on", ph="7.9")
    await setup_entry(hass, mock_entry)
    await set_mode(hass, "acid", "auto")
    await run(hass, freezer, 16, ph=7.9, orp=700)
    await run(hass, freezer, 3, ph=7.9, orp=700)
    await doser.finish("acid", 150)

    assert await hass.config_entries.async_unload(mock_entry.entry_id)
    assert await hass.config_entries.async_setup(mock_entry.entry_id)
    await hass.async_block_till_done()
    assert hass.states.get("select.poolwise_acid_mode").state == "auto"
    assert float(_state(hass, "acid_dosed_today")) == 150
    # The reload restarted the flow timer; then the mixing wait goes on.
    await run(hass, freezer, 16, ph=7.8, orp=700)
    assert _state(hass, "acid_status") == "mixing"
    assert len(doser.doses()) == 1
