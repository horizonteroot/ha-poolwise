"""A large dose by hand from a probe alone waits for a reference."""

from __future__ import annotations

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

from custom_components.poolwise.const import (
    CONF_BIG_CORRECTION_SHARE,
    CONF_CHLORINE_CONCENTRATION,
    CONF_CHLORINE_DAILY_LIMIT,
    CONF_CHLORINE_DENSITY,
    CONF_NOTIFY_SERVICE,
    CONF_POOL_VOLUME,
    DOMAIN,
)

from .conftest import checked, run, set_mode, set_sources, setup_entry

START = datetime(2026, 12, 21, 9, 0, tzinfo=UTC)
TODO = "todo.poolwise_tasks"


@pytest.fixture
def extra_options() -> dict[str, Any]:
    """Options a test sets on top of those of the example."""
    return {}


@pytest.fixture
def entry_options(
    entry_options: dict[str, Any], extra_options: dict[str, Any]
) -> dict[str, Any]:
    """43.7 m3 and liquid chlorine at 13 %: 2 ppm are 560 mL, a large dose."""
    return {
        **entry_options,
        CONF_NOTIFY_SERVICE: "notify.phone",
        CONF_POOL_VOLUME: 43.7,
        CONF_CHLORINE_CONCENTRATION: 13.0,
        CONF_CHLORINE_DENSITY: 1.20,
        **extra_options,
    }


def _sensor(hass: HomeAssistant, key: str):
    return hass.states.get(f"sensor.poolwise_{key}")


def _suggestions(hass: HomeAssistant) -> list[dict[str, Any]]:
    return _sensor(hass, "manual_suggestion").attributes["suggestions"]


def _open(hass: HomeAssistant) -> dict[str, dict[str, Any]]:
    tasks = _sensor(hass, "open_tasks").attributes["tasks"]
    return {task["kind"]: task for task in tasks}


async def _call(hass: HomeAssistant, service: str, **data: Any) -> None:
    await hass.services.async_call(DOMAIN, service, data, blocking=True)
    await hass.async_block_till_done()


async def _done(hass: HomeAssistant, uid: str) -> None:
    await hass.services.async_call(
        "todo",
        "update_item",
        {"entity_id": TODO, "item": uid, "status": "completed"},
        blocking=True,
    )
    await hass.async_block_till_done()


async def _low_orp(
    hass: HomeAssistant, mock_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    """The ORP reads low with the pH in range and the chlorine in shadow."""
    freezer.move_to(START)
    async_mock_service(hass, "notify", "phone")
    set_sources(hass, pump="on", water="14.0", ph="7.3", orp="397")
    await setup_entry(hass, mock_entry)


# --- chlorine ---------------------------------------------------------------


async def test_a_large_dose_from_the_orp_alone_asks_to_measure(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    """A trusted probe that reads low and no reference: the kit, no amount."""
    await _low_orp(hass, mock_entry, freezer)
    await run(hass, freezer, 30, ph=7.3, orp=397)

    assert _sensor(hass, "orp_confidence").state == "high"
    suggestion = _sensor(hass, "manual_suggestion")
    assert suggestion.state == "measure"
    assert suggestion.attributes["amount"] is None
    entries = _suggestions(hass)
    assert [entry["kind"] for entry in entries] == ["measure"]
    entry = entries[0]
    assert entry["probe"] == "orp"
    assert entry["reason"] == "big_correction"
    assert entry["amount"] is None and entry["unit"] is None
    assert "Measure the free chlorine with the test kit" in entry["text"]
    assert "asks for a large dose by hand" in entry["text"]
    assert "mL" not in " ".join(suggestion.attributes["steps"])

    # The task is the one of the check, and it says why; none to add chlorine.
    tasks = _open(hass)
    assert "add_chlorine" not in tasks
    task = tasks["measure_kit"]
    assert task["reason"] == "big_correction"
    assert task.get("amount") is None
    assert "asks for a large correction" in task["description"]
    assert "no amount is given until then" in task["description"]


async def test_a_recent_kit_that_agrees_gives_the_amount(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    """The kit reads little chlorine too: the amount, from the kit."""
    await _low_orp(hass, mock_entry, freezer)
    await run(hass, freezer, 30, ph=7.3, orp=397)
    assert _sensor(hass, "manual_suggestion").state == "measure"

    await _call(hass, "log_water_test", free_chlorine=0.3)
    await run(hass, freezer, 5, ph=7.3, orp=397)
    suggestion = _sensor(hass, "manual_suggestion")
    assert suggestion.state == "liquid"
    liquid = _suggestions(hass)[0]
    assert liquid["kind"] == "liquid"
    assert liquid["unit"] == "mL"
    assert liquid["amount"] > 400  # 1.7 ppm in 43.7 m3
    assert suggestion.attributes["amount"] == liquid["amount"]
    assert _open(hass)["add_chlorine"]["amount"] == liquid["amount"]


async def test_a_probe_checked_within_the_day_gives_the_amount(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    """A check that agreed stands for a day; after it the kit is asked again."""
    await _low_orp(hass, mock_entry, freezer)
    checked(mock_entry, "orp")
    await run(hass, freezer, 30, ph=7.3, orp=397)
    suggestion = _sensor(hass, "manual_suggestion")
    assert suggestion.state == "liquid"
    assert suggestion.attributes["amount"] == 560
    assert _open(hass)["add_chlorine"]["amount"] == 560

    freezer.tick(24 * 3600)
    await run(hass, freezer, 30, ph=7.3, orp=397)
    assert _sensor(hass, "manual_suggestion").state == "measure"
    tasks = _open(hass)
    assert "add_chlorine" not in tasks
    assert tasks["measure_kit"]["reason"] == "big_correction"


@pytest.mark.parametrize(
    "extra_options",
    [{CONF_CHLORINE_DAILY_LIMIT: 1500.0}, {CONF_BIG_CORRECTION_SHARE: 0.0}],
)
async def test_a_small_dose_needs_no_reference(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    """Under the share of the daily limit (or with the check off): the amount."""
    await _low_orp(hass, mock_entry, freezer)
    await run(hass, freezer, 30, ph=7.3, orp=397)
    suggestion = _sensor(hass, "manual_suggestion")
    assert suggestion.state == "liquid"
    assert suggestion.attributes["amount"] == 560
    tasks = _open(hass)
    assert tasks["add_chlorine"]["amount"] == 560
    assert "measure_kit" not in tasks


# --- acid and pH increaser --------------------------------------------------


async def test_a_large_acid_dose_from_the_ph_alone_asks_to_check(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    """The acid pump failed and the pH probe reads very high: checked first."""
    freezer.move_to(START)
    async_mock_service(hass, "notify", "phone")
    set_sources(hass, pump="on", water="14.0", ph="8.4", orp="720")
    await setup_entry(hass, mock_entry)
    await set_mode(hass, "acid", "auto")
    mock_entry.runtime_data.dosing.controller.states["acid"].blocked = "no_effect"
    await run(hass, freezer, 30, ph=8.4, orp=720)

    suggestion = _sensor(hass, "manual_suggestion")
    assert suggestion.state == "measure"
    entry = _suggestions(hass)[0]
    assert (entry["kind"], entry["probe"]) == ("measure", "ph")
    assert entry["reason"] == "big_correction"
    assert entry["amount"] is None
    tasks = _open(hass)
    assert "add_acid" not in tasks
    assert tasks["check_standard"]["reason"] == "big_correction"

    # The kit agrees: the amount, from the kit.
    await _call(hass, "log_water_test", ph=8.4)
    await run(hass, freezer, 5, ph=8.4, orp=720)
    suggestion = _sensor(hass, "manual_suggestion")
    assert suggestion.state == "acid"
    assert suggestion.attributes["amount"] > 0
    assert "add_acid" in _open(hass)


async def test_a_large_dose_of_ph_increaser_asks_to_check(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    """A pH read far below its range by the probe alone: checked first."""
    freezer.move_to(START)
    async_mock_service(hass, "notify", "phone")
    set_sources(hass, pump="on", ph="6.8")
    await setup_entry(hass, mock_entry)
    await run(hass, freezer, 20, ph=6.8)

    suggestion = _sensor(hass, "manual_suggestion")
    assert suggestion.state == "measure"
    entry = _suggestions(hass)[0]
    assert (entry["kind"], entry["probe"]) == ("measure", "ph")
    assert entry["reason"] == "big_correction"
    assert entry["amount"] is None
    tasks = _open(hass)
    assert "raise_ph" not in tasks
    assert tasks["check_standard"]["reason"] == "big_correction"

    await _call(hass, "log_water_test", ph=6.8)
    await run(hass, freezer, 5, ph=6.8)
    assert _sensor(hass, "manual_suggestion").state == "ph_up"
    assert _open(hass)["raise_ph"]["amount"] > 0


# --- done on a dose that no longer stands ------------------------------------


async def test_done_logs_nothing_once_the_dose_is_withdrawn(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    """The reference ran out between the task and the Done: nothing logged."""
    await _low_orp(hass, mock_entry, freezer)
    checked(mock_entry, "orp")
    await run(hass, freezer, 30, ph=7.3, orp=397)
    task = _open(hass)["add_chlorine"]
    assert task["amount"] == 560

    data = mock_entry.runtime_data
    data.probes.lifecycle["orp"].checks.clear()
    with pytest.raises(ServiceValidationError) as raised:
        await _done(hass, task["uid"])
    assert raised.value.translation_key == "task_dose_withdrawn"
    await hass.async_block_till_done()
    assert data.care.manual_logged == {}
    assert data.dosing.controller.states["chlorine"].dosed_today == 0
    assert "add_chlorine" not in _open(hass)
    assert _sensor(hass, "manual_suggestion").state == "measure"


async def test_done_on_an_amount_that_changed_asks_again(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    """The task showed another amount: nothing logged until it is confirmed."""
    await _low_orp(hass, mock_entry, freezer)
    checked(mock_entry, "orp")
    await run(hass, freezer, 30, ph=7.3, orp=397)
    data = mock_entry.runtime_data
    item = data.tasks.items["add_chlorine"]
    item["amount"] = 300  # what an old screen still showed

    with pytest.raises(ServiceValidationError) as raised:
        await _done(hass, item["uid"])
    assert raised.value.translation_key == "task_dose_changed"
    assert "560" in raised.value.translation_placeholders["task"]
    await hass.async_block_till_done()
    assert data.care.manual_logged == {}
    task = _open(hass)["add_chlorine"]
    assert task["amount"] == 560

    # Done again, on the amount that stands: that one is logged.
    await _done(hass, task["uid"])
    assert "chlorine" in data.care.manual_logged
    assert "add_chlorine" not in _open(hass)
