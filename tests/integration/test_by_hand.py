"""What is done by hand and was not written down: a measure task marked as
done with no test logged, and a filter or a basket cleaned without telling."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.exceptions import ServiceValidationError
from homeassistant.util import dt as dt_util
import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_mock_service,
)

from custom_components.poolwise.config_flow import OPTIONS_STEPS
from custom_components.poolwise.const import (
    CONF_FILTER_CLEANED_RISE,
    CONF_NOTIFY_SERVICE,
    CONF_PUMP_POWER_SENSOR,
    CONF_SUCTION_DEFAULT,
    DEFAULT_PARAMETERS,
    DOMAIN,
)

from .conftest import POOL, PUMP, run, set_sources, setup_entry

START = datetime(2026, 12, 20, 9, 0, tzinfo=UTC)
POWER = "sensor.pool_pump_power"
TODO = "todo.poolwise_tasks"
QUESTION = "PoolWise: have you cleaned the filter or the basket?"
UNLOGGED = "PoolWise: no test was logged"


@pytest.fixture
def entry_options(entry_options: dict[str, Any]) -> dict[str, Any]:
    """Both probes, the power of the pump and a cleaner on the suction."""
    return {
        **entry_options,
        **POOL,
        CONF_NOTIFY_SERVICE: "notify.phone",
        CONF_PUMP_POWER_SENSOR: POWER,
        CONF_SUCTION_DEFAULT: "cleaner",
    }


def _open(hass: HomeAssistant) -> dict[str, dict[str, Any]]:
    tasks = hass.states.get("sensor.poolwise_open_tasks").attributes["tasks"]
    return {task["kind"]: task for task in tasks}


def _titled(notifications: list[ServiceCall], title: str) -> list[ServiceCall]:
    return [call for call in notifications if call.data.get("title") == title]


async def _todo(hass: HomeAssistant, service: str, uid: str, **data: Any) -> None:
    await hass.services.async_call(
        "todo", service, {"entity_id": TODO, "item": uid, **data}, blocking=True
    )
    await hass.async_block_till_done()


async def _begin(
    hass: HomeAssistant,
    entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    pump: str = "off",
) -> list[ServiceCall]:
    notifications = async_mock_service(hass, "notify", "phone")
    # The pump is driven by the test: what PoolWise asks of it is not done.
    async_mock_service(hass, "homeassistant", "turn_on")
    async_mock_service(hass, "homeassistant", "turn_off")
    freezer.move_to(START)
    set_sources(hass, pump=pump, ph="7.4", orp="700")
    hass.states.async_set(POWER, "0", {"unit_of_measurement": "W"})
    await setup_entry(hass, entry)
    return notifications


# --- a measure task marked as done ------------------------------------------
async def test_a_measure_task_marked_as_done_with_no_test_says_so(
    hass: HomeAssistant, mock_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    notifications = await _begin(hass, mock_entry, freezer, pump="on")
    await run(hass, freezer, 15, ph=7.4, orp=700)
    # Long without a reference: PoolWise asks to measure with the kit.
    freezer.tick(timedelta(days=15))
    await run(hass, freezer, 15, ph=7.4, orp=700)
    task = _open(hass)["measure_kit"]
    # The task says how to log what the kit reads, by hand too.
    assert "Log by hand" in task["description"]
    assert "Marking the task as done logs nothing" in task["description"]

    with pytest.raises(ServiceValidationError) as error:
        await _todo(hass, "update_item", task["uid"], status="completed")
    assert error.value.translation_key == "task_measure_not_logged"
    assert error.value.translation_placeholders == {"hours": "12"}
    await hass.async_block_till_done()
    # Put off, not done: nothing was logged, and the user is told so once.
    probes = mock_entry.runtime_data.probes
    assert "free_chlorine" not in probes.references
    assert "measure_kit" not in _open(hass)
    told = _titled(notifications, UNLOGGED)
    assert len(told) == 1
    assert told[0].data["message"] == (
        "No test has been logged: the task will come back in 12 h. "
        "Log it with the photo or by hand."
    )

    # Twelve hours later it is asked for again.
    await run(hass, freezer, 60, ph=7.4, orp=700)
    assert "measure_kit" not in _open(hass)
    freezer.tick(timedelta(hours=11, minutes=5))
    await run(hass, freezer, 5, ph=7.4, orp=700)
    task = _open(hass)["measure_kit"]

    # Logged by hand: now it closes for good, and nothing is warned of.
    await hass.services.async_call(
        DOMAIN, "log_water_test", {"free_chlorine": 1.0, "ph": 7.4}, blocking=True
    )
    await run(hass, freezer, 2, ph=7.4, orp=700)
    assert "measure_kit" not in _open(hass)
    assert probes.references["free_chlorine"]["source"] == "kit"
    assert len(_titled(notifications, UNLOGGED)) == 1


# --- the filter cleaned without telling -------------------------------------
async def _pump(
    hass: HomeAssistant,
    freezer: FrozenDateTimeFactory,
    minutes: int,
    first: float,
    last: float | None = None,
) -> None:
    """The pump runs, drawing from ``first`` to ``last`` watts."""
    hass.states.async_set(PUMP, "on")
    last = first if last is None else last
    for minute in range(minutes):
        power = round(first + (last - first) * minute / max(minutes - 1, 1), 1)
        hass.states.async_set(POWER, str(power), {"unit_of_measurement": "W"})
        await run(hass, freezer, 1, ph=7.4, orp=700)


async def _stop(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, hours: float = 20.0
) -> None:
    hass.states.async_set(PUMP, "off")
    hass.states.async_set(POWER, "0", {"unit_of_measurement": "W"})
    await run(hass, freezer, 2, ph=7.4, orp=700)
    freezer.tick(timedelta(hours=hours))
    await run(hass, freezer, 2, ph=7.4, orp=700)


async def _loaded(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    """Three days of a filter that loads up: from 520 W down to 498 W."""
    for first, last in ((520.0, 516.0), (514.0, 506.0), (505.0, 498.0)):
        await _pump(hass, freezer, 90, first, last)
        await _stop(hass, freezer)


async def _risen(
    hass: HomeAssistant, entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> tuple[list[ServiceCall], datetime]:
    """The filter has loaded up and, after a stop, the pump draws 524 W."""
    notifications = await _begin(hass, entry, freezer)
    await _loaded(hass, freezer)
    assert entry.runtime_data.care.filter_question is None
    assert not _titled(notifications, QUESTION)
    freezer.tick(timedelta(minutes=1))
    started = dt_util.utcnow()  # the pump is seen to start at once
    await _pump(hass, freezer, 25, 524.0)
    return notifications, started


async def test_a_clear_rise_after_a_stop_asks_what_was_cleaned(
    hass: HomeAssistant, mock_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    notifications, started = await _risen(hass, mock_entry, freezer)
    care = mock_entry.runtime_data.care
    question = care.filter_question
    assert question is not None
    assert datetime.fromisoformat(question["at"]) == started
    assert question["percent"] == pytest.approx(5.2, abs=0.5)
    assert question["position"] == "cleaner"
    told = _titled(notifications, QUESTION)
    assert len(told) == 1
    assert "5 % more power than when it stopped" in told[0].data["message"]
    assert "filter washed, only the basket, or no" in told[0].data["message"]
    task = _open(hass)["filter_question"]
    assert task["title"] == "Have you cleaned the filter or the basket?"
    assert "poolwise.answer_filter_question" in task["description"]
    state = hass.states.get("sensor.poolwise_filter_state")
    assert state.attributes["cleaning_question"] is True
    # Asked once: the task has its own notice and is not reminded.
    await _pump(hass, freezer, 30, 523.0)
    assert len(_titled(notifications, QUESTION)) == 1
    assert not [n for n in notifications if "task" in n.data["title"].lower()]
    # Nothing has changed yet.
    assert care.filter_cleaned_at is None
    assert care.filter_hours > 4.5


async def test_filter_washed_logs_the_cleaning_at_the_time_detected(
    hass: HomeAssistant, mock_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    _, started = await _risen(hass, mock_entry, freezer)
    care = mock_entry.runtime_data.care
    await _pump(hass, freezer, 35, 523.0)  # answered an hour into the run
    await hass.services.async_call(
        DOMAIN, "answer_filter_question", {"answer": "filter_washed"}, blocking=True
    )
    await hass.async_block_till_done()
    assert care.filter_question is None
    assert care.filter_cleaned_at == started
    assert care.filter_hours == pytest.approx(1.0, abs=0.1)  # of pump since then
    # The clean-filter power is the one of that start, not of an hour later.
    assert care.monitor.baseline == pytest.approx(524.0, abs=1.0)
    assert care.monitor.hours == pytest.approx(1.0, abs=0.1)
    await run(hass, freezer, 1, ph=7.4, orp=700)
    assert "filter_question" not in _open(hass)
    state = hass.states.get("sensor.poolwise_filter_state")
    assert state.state == "ok"
    assert state.attributes["cleaning_question"] is False
    assert state.attributes["hours_since_cleaning"] == pytest.approx(1.0, abs=0.1)
    # There is nothing left to answer.
    with pytest.raises(ServiceValidationError) as error:
        await hass.services.async_call(
            DOMAIN, "answer_filter_question", {"answer": "no"}, blocking=True
        )
    assert error.value.translation_key == "no_filter_question"


async def test_only_the_basket_does_not_restart_the_hours_of_the_filter(
    hass: HomeAssistant, mock_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    _, started = await _risen(hass, mock_entry, freezer)
    care = mock_entry.runtime_data.care
    baseline, hours = care.monitor.baseline, care.filter_hours
    assert care.monitor.trend_per_hour() is not None
    await hass.services.async_call(
        DOMAIN, "answer_filter_question", {"answer": "basket_only"}, blocking=True
    )
    await hass.async_block_till_done()
    assert care.filter_question is None
    assert care.basket_cleaned_at == started
    assert care.filter_cleaned_at is None
    assert care.filter_hours == pytest.approx(hours, abs=0.05)
    assert care.monitor.baseline == baseline
    # The trend starts again from there: the fall of before is not its line.
    assert care.monitor.trend_per_hour() is None
    assert all(
        datetime.fromisoformat(point["at"]) > started for point in care.monitor.points
    )
    await run(hass, freezer, 1, ph=7.4, orp=700)
    assert "filter_question" not in _open(hass)
    state = hass.states.get("sensor.poolwise_filter_state")
    assert state.attributes["basket_cleaned_at"] == started.isoformat()
    assert state.attributes["hours_since_cleaning"] == pytest.approx(hours, abs=0.1)


@pytest.mark.parametrize("answer", ["no", None])
async def test_no_or_no_answer_changes_nothing(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    answer: str | None,
) -> None:
    notifications, _ = await _risen(hass, mock_entry, freezer)
    care = mock_entry.runtime_data.care
    baseline, points = care.monitor.baseline, len(care.monitor.points)
    if answer is None:
        # A day goes by and nobody answers: the question closes by itself.
        await _stop(hass, freezer, hours=23.0)
        assert care.filter_question is not None
        assert "filter_question" in _open(hass)
        freezer.tick(timedelta(hours=1))
        await run(hass, freezer, 2, ph=7.4, orp=700)
    else:
        await hass.services.async_call(
            DOMAIN, "answer_filter_question", {"answer": answer}, blocking=True
        )
        await run(hass, freezer, 2, ph=7.4, orp=700)
    assert care.filter_question is None
    assert "filter_question" not in _open(hass)
    assert care.filter_cleaned_at is None
    assert care.basket_cleaned_at is None
    assert care.monitor.baseline == pytest.approx(baseline, abs=0.5)
    assert len(care.monitor.points) >= points
    assert care.filter_hours > 4.5
    # And it is not asked again for the same rise.
    await _pump(hass, freezer, 40, 523.0)
    await _stop(hass, freezer)
    await _pump(hass, freezer, 40, 522.0)
    assert care.filter_question is None
    assert len(_titled(notifications, QUESTION)) == 1


async def test_the_task_answers_too_done_is_washed_and_removed_is_no(
    hass: HomeAssistant, mock_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    _, started = await _risen(hass, mock_entry, freezer)
    care = mock_entry.runtime_data.care
    await _todo(
        hass, "update_item", _open(hass)["filter_question"]["uid"], status="completed"
    )
    assert care.filter_question is None
    assert care.filter_cleaned_at == started
    assert "filter_question" not in _open(hass)


async def test_removing_the_task_is_a_no(
    hass: HomeAssistant, mock_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    await _risen(hass, mock_entry, freezer)
    care = mock_entry.runtime_data.care
    await hass.services.async_call(
        "todo",
        "remove_item",
        {"entity_id": TODO, "item": _open(hass)["filter_question"]["uid"]},
        blocking=True,
    )
    await run(hass, freezer, 2, ph=7.4, orp=700)
    assert care.filter_question is None
    assert care.filter_cleaned_at is None
    assert "filter_question" not in _open(hass)


async def test_filter_cleaned_by_its_button_answers_the_question(
    hass: HomeAssistant, mock_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    await _risen(hass, mock_entry, freezer)
    care = mock_entry.runtime_data.care
    await hass.services.async_call(DOMAIN, "filter_cleaned", {}, blocking=True)
    await run(hass, freezer, 1, ph=7.4, orp=700)
    assert care.filter_question is None
    assert care.filter_hours == pytest.approx(0.0, abs=0.05)
    assert "filter_question" not in _open(hass)


async def test_a_small_rise_or_a_cleaner_that_was_blocked_does_not_ask(
    hass: HomeAssistant, mock_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    notifications = await _begin(hass, mock_entry, freezer)
    await _loaded(hass, freezer)
    care = mock_entry.runtime_data.care
    # 2 % over the day before: no more than the noise of two days.
    await _pump(hass, freezer, 40, 508.0)
    assert care.filter_question is None
    # The cleaner was blocked when the pump stopped and was freed during
    # the stop: the power is back because of it, and that has its own task.
    stopped = dt_util.utcnow()
    await _stop(hass, freezer)
    mock_entry.runtime_data.suction.troubled_at = stopped
    await _pump(hass, freezer, 40, 535.0)
    assert care.monitor.power_up is not None
    assert care.filter_question is None
    assert not _titled(notifications, QUESTION)
    assert "filter_question" not in _open(hass)


async def test_filter_cleaned_takes_a_time(
    hass: HomeAssistant, mock_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    """Told two days late: the hours since count, the ones before do not."""
    await _begin(hass, mock_entry, freezer)
    await _pump(hass, freezer, 90, 505.0, 498.0)
    await _stop(hass, freezer)
    washed = dt_util.utcnow() - timedelta(hours=1)
    for first in (524.0, 521.0):
        await _pump(hass, freezer, 90, first, first - 2.0)
        await _stop(hass, freezer)
    care = mock_entry.runtime_data.care
    await hass.services.async_call(
        DOMAIN, "filter_cleaned", {"at": washed.isoformat()}, blocking=True
    )
    await hass.async_block_till_done()
    assert care.filter_cleaned_at == washed
    assert care.filter_hours == pytest.approx(3.0, abs=0.15)
    assert care.monitor.baseline == pytest.approx(522.5, abs=1.5)
    assert len(care.monitor.runs) == 2


def test_the_rise_that_asks_is_an_option() -> None:
    assert DEFAULT_PARAMETERS[CONF_FILTER_CLEANED_RISE] == 4.0
    assert any(CONF_FILTER_CLEANED_RISE in fields for fields in OPTIONS_STEPS.values())
