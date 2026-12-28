"""Notices said once: a stable key, a wait before a suggestion is said, a
reminder, a limit an hour, quiet after a start and a memory across restarts.

The first tests are the case of a real pool after an update (25 December,
19:03): pump stopped since 14:29, the pH probe new and being validated,
settling at rest after the restart (6.945 raw, 6.898 held), 800 g of pH
increaser at 11:05, a test of 7.1 of the day before, chlorine in shadow,
ORP 631 mV. A notice was sent every 25 to 30 seconds for five minutes.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

from freezegun.api import FrozenDateTimeFactory
from homeassistant.const import EVENT_HOMEASSISTANT_STARTED
from homeassistant.core import CoreState, HomeAssistant
from homeassistant.util import dt as dt_util
import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
    async_mock_service,
)

from custom_components.poolwise.care import (
    MANUAL_PH_INCREASER,
    NOTIFY_BY_HAND,
    NOTIFY_WITHDRAWN,
)
from custom_components.poolwise.const import (
    CONF_NOTICE_GRACE_MINUTES,
    CONF_NOTICE_MAX_PER_HOUR,
    CONF_NOTICE_REMINDER_HOURS,
    CONF_NOTIFY_SERVICE,
    CONF_PH_FLOW_OFFSET_MANUAL,
    CONF_PH_FLOW_OFFSET_MODE,
    CONF_PH_SETPOINT,
    CONF_POOL_VOLUME,
    PRODUCT_ACID,
    PRODUCT_CHLORINE,
)
from custom_components.poolwise.notifier import NoticeSettings, Notifier

from .conftest import checked, report, run, seen_low, set_mode, set_sources, setup_entry

RESTART = datetime(2026, 12, 25, 18, 3, tzinfo=UTC)
CHLORINE_TITLE = "PoolWise: add chlorine by hand"
WITHDRAWN_TITLE = "PoolWise: do not add what was suggested"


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
        CONF_PH_FLOW_OFFSET_MODE: "manual",
        CONF_PH_FLOW_OFFSET_MANUAL: 0.5,
        **extra_options,
    }


async def _after_the_update(
    hass: HomeAssistant, entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> tuple[Any, list[Any]]:
    """The state of the real pool right after the restart."""
    freezer.move_to(RESTART)
    calls = async_mock_service(hass, "notify", "phone")
    set_sources(hass, pump="off", ph="6.945", orp="631")
    await setup_entry(hass, entry)
    coordinator = entry.runtime_data
    await set_mode(hass, "acid", "shadow")
    await set_mode(hass, "chlorine", "shadow")
    now = dt_util.utcnow()
    coordinator.probes.new_probe("ph")
    coordinator.probes.references["ph"] = {
        "value": 7.1,
        "at": (now - timedelta(hours=28)).isoformat(),
        "source": "photo",
    }
    coordinator.care.manual_logged[MANUAL_PH_INCREASER] = (
        now - timedelta(hours=8)
    ).isoformat()
    stopped = now - timedelta(hours=4, minutes=34)
    coordinator.dosing.last_valid[PRODUCT_ACID] = (6.898, stopped)
    coordinator.dosing.last_valid[PRODUCT_CHLORINE] = (631.0, stopped)
    return coordinator, calls


async def _every_30_s(
    hass: HomeAssistant,
    freezer: FrozenDateTimeFactory,
    coordinator: Any,
    minutes: int,
) -> list[list[tuple[str, str]]]:
    """Updates every 30 seconds; what was suggested after each one."""
    seen = []
    for _ in range(minutes * 2):
        freezer.tick(timedelta(seconds=30))
        report(hass, ph=6.945, orp=631)
        async_fire_time_changed(hass)
        await hass.async_block_till_done()
        seen.append([(s["kind"], s["reason"]) for s in coordinator.care.suggestions])
    return seen


def _titles(calls: list[Any]) -> list[str]:
    return [call.data["title"] for call in calls]


async def test_the_real_case_no_longer_loops_by_itself(
    hass: HomeAssistant, mock_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    """Even with every notice sent at once: the cause itself is gone.

    The chlorine was worked out with the pH of the probe being validated;
    a probe being validated counted as one no longer trusted, so the
    suggestion was withdrawn at one update and made again at the next.
    """
    coordinator, calls = await _after_the_update(hass, mock_entry, freezer)
    seen = await _every_30_s(hass, freezer, coordinator, 10)

    titles = _titles(calls)
    assert titles.count(CHLORINE_TITLE) == 1
    assert WITHDRAWN_TITLE not in titles
    assert coordinator.care.incident["probes"] == ["ph", "orp"]
    # What was suggested did not move from one update to the next.
    # After the first update, made from the state set up just before it.
    assert all(entry == seen[1] for entry in seen[1:])
    assert ("liquid", "shadow") in seen[1]


@pytest.mark.notice_policy
async def test_the_real_case_with_the_notices_as_they_are_sent(
    hass: HomeAssistant, mock_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    """Ten minutes after the restart nothing is said; then one notice."""
    coordinator, calls = await _after_the_update(hass, mock_entry, freezer)
    seen = await _every_30_s(hass, freezer, coordinator, 10)

    assert CHLORINE_TITLE not in _titles(calls)
    assert WITHDRAWN_TITLE not in _titles(calls)
    # After the first update, made from the state set up just before it.
    assert all(entry == seen[1] for entry in seen[1:])
    attributes = hass.states.get("sensor.poolwise_notices").attributes
    assert {item["key"] for item in attributes["pending"]} >= {NOTIFY_BY_HAND}
    assert any(item["reason"] == "grace" for item in attributes["suppressed"])

    await _every_30_s(hass, freezer, coordinator, 20)
    titles = _titles(calls)
    assert titles.count(CHLORINE_TITLE) == 1
    assert WITHDRAWN_TITLE not in titles
    state = hass.states.get("sensor.poolwise_notices")
    assert state.state != "unknown"
    assert NOTIFY_BY_HAND in [item["key"] for item in state.attributes["sent"]]


@pytest.mark.notice_policy
@pytest.mark.parametrize("extra_options", [{CONF_NOTICE_GRACE_MINUTES: 0}])
async def test_a_withdrawal_only_for_what_was_sent_and_only_once(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    freezer.move_to(RESTART)
    calls = async_mock_service(hass, "notify", "phone")
    set_sources(hass, pump="on", ph="7.9", orp="600")
    await setup_entry(hass, mock_entry)
    await set_mode(hass, "acid", "shadow")
    await set_mode(hass, "chlorine", "shadow")
    coordinator = mock_entry.runtime_data
    checked(mock_entry)
    await run(hass, freezer, 40, ph=7.9, orp=600)
    assert _titles(calls).count(CHLORINE_TITLE) == 1
    assert coordinator.care.incident["notified_at"]
    assert "ph" in coordinator.care.incident["probes"]

    unreliable = coordinator.probes.unreliable
    lost: set[str] = set()
    monkeypatch.setattr(
        coordinator.probes,
        "unreliable",
        lambda probe: "low_confidence" if probe in lost else unreliable(probe),
    )

    # The pH is lost for good, but without it the suggestion is the same
    # (450 mL, 460 before): neither a withdrawal nor the same notice again.
    lost.add("ph")
    await run(hass, freezer, 30, ph=7.9, orp=600)
    assert _titles(calls) == [CHLORINE_TITLE]
    lost.clear()
    await run(hass, freezer, 5, ph=7.9, orp=600)

    # The ORP the chlorine is guessed from, lost for five minutes and back:
    # nothing is said either way.
    lost.add("orp")
    await run(hass, freezer, 5, ph=7.9, orp=600)
    lost.clear()
    await run(hass, freezer, 15, ph=7.9, orp=600)
    assert _titles(calls) == [CHLORINE_TITLE]

    # Lost for good: the suggestion is gone, its withdrawal said once,
    # after the wait.
    lost.add("orp")
    await run(hass, freezer, 9, ph=7.9, orp=600)
    assert WITHDRAWN_TITLE not in _titles(calls)
    await run(hass, freezer, 30, ph=7.9, orp=600)
    assert _titles(calls).count(WITHDRAWN_TITLE) == 1
    assert _titles(calls).count(CHLORINE_TITLE) == 1
    assert coordinator.notifier.sent(NOTIFY_BY_HAND) is None
    assert coordinator.notifier.sent(NOTIFY_WITHDRAWN) is not None


async def test_a_large_correction_does_not_swing_around_its_threshold(
    hass: HomeAssistant, mock_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    freezer.move_to(RESTART)
    set_sources(hass, pump="off")
    await setup_entry(hass, mock_entry)
    care = mock_entry.runtime_data.care
    now = dt_util.utcnow()

    def waits(amount: float) -> bool:
        return care._waits("ph", MANUAL_PH_INCREASER, amount, 100.0, now)

    assert waits(105) is True
    assert waits(95) is True  # within the band: it still waits
    assert waits(85) is False
    assert waits(105) is False  # within the band: still given
    assert waits(111) is True


# --- the notifier itself -----------------------------------------------------
async def _advance(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, **delta: float
) -> None:
    freezer.tick(timedelta(**delta))
    async_fire_time_changed(hass, dt_util.utcnow())
    await hass.async_block_till_done()


def _notifier(hass: HomeAssistant, service: str | None = "notify.phone", **kw: Any):
    settings = NoticeSettings(**{"grace": timedelta(0), **kw})
    return Notifier(hass, "entry", service, settings)


@pytest.fixture
def phone(hass: HomeAssistant) -> list[Any]:
    return async_mock_service(hass, "notify", "phone")


@pytest.mark.notice_policy
async def test_a_suggestion_gone_within_the_wait_is_not_sent(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, phone: list[Any]
) -> None:
    notifier = _notifier(hass)
    await notifier.async_send("manual", "Add", "Add 450 mL", amount=450, stable=True)
    await _advance(hass, freezer, minutes=5)
    assert notifier.async_cancel("manual") is True
    await _advance(hass, freezer, minutes=20)
    assert phone == []
    assert notifier.attributes()["suppressed"][-1]["reason"] == "unstable"

    # One that stands is sent once its wait is over, with its newest text.
    await notifier.async_send("manual", "Add", "Add 450 mL", amount=450, stable=True)
    await _advance(hass, freezer, minutes=5)
    await notifier.async_send("manual", "Add", "Add 460 mL", amount=460, stable=True)
    await _advance(hass, freezer, minutes=4)
    assert phone == []
    await _advance(hass, freezer, minutes=2)
    assert [call.data["message"] for call in phone] == ["Add 460 mL"]


@pytest.mark.notice_policy
async def test_the_same_notice_is_sent_again_only_when_it_changes(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, phone: list[Any]
) -> None:
    notifier = _notifier(hass)
    await notifier.async_send("manual", "Add", "Add 400 mL", reason="r", amount=400)
    await hass.async_block_till_done()
    assert len(phone) == 1

    await _advance(hass, freezer, minutes=30)
    await notifier.async_send("manual", "Add", "Add 420 mL", reason="r", amount=420)
    await hass.async_block_till_done()
    assert len(phone) == 1  # 5 % away
    assert notifier.attributes()["suppressed"][-1]["reason"] == "repeated"

    await notifier.async_send("manual", "Add", "Add 520 mL", reason="r", amount=520)
    await hass.async_block_till_done()
    assert len(phone) == 2  # 30 % away

    await notifier.async_send("manual", "Add", "Add 520 mL", reason="x", amount=520)
    await hass.async_block_till_done()
    assert len(phone) == 3  # another reason

    # Without a reason, its words decide; figures that move do not.
    await notifier.async_send("filter", "Filter", "Clogged: 31 % more power")
    await notifier.async_send("filter", "Filter", "Clogged: 33 % more power")
    await hass.async_block_till_done()
    assert len(phone) == 4


@pytest.mark.notice_policy
async def test_a_notice_that_stands_is_reminded_after_12_hours(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, phone: list[Any]
) -> None:
    notifier = _notifier(hass)
    for hours in (0, 6, 11.9):
        if hours:
            await _advance(hass, freezer, hours=hours - (6 if hours > 6 else 0))
        await notifier.async_send("manual", "Add", "Add 400 mL", amount=400)
        await hass.async_block_till_done()
    assert len(phone) == 1
    await _advance(hass, freezer, hours=6.2)
    await notifier.async_send("manual", "Add", "Add 400 mL", amount=400)
    await hass.async_block_till_done()
    assert len(phone) == 2


@pytest.mark.notice_policy
async def test_four_an_hour_the_rest_in_a_summary_and_critical_always(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, phone: list[Any]
) -> None:
    notifier = _notifier(hass)
    for index in range(6):
        await notifier.async_send(f"notice_{index}", f"Title {index}", "Text")
        await _advance(hass, freezer, minutes=1)
    assert _titles(phone) == ["Title 0", "Title 1", "Title 2", "Title 3"]
    assert notifier.attributes()["summary"] == ["Title 4", "Title 5"]
    limited = [i for i in notifier.attributes()["suppressed"] if i["reason"] == "limit"]
    assert [item["key"] for item in limited] == ["notice_4", "notice_5"]

    # Critical ones skip the limit, and are not counted in it.
    await notifier.async_send("interlock_acid", "Interlock", "Stopped")
    await notifier.async_send("ph_alarm", "pH alarm", "pH 8.6")
    await notifier.async_send("acid_bottle", "Empty", "Empty bottle", critical=True)
    await hass.async_block_till_done()
    assert _titles(phone)[4:] == ["Interlock", "pH alarm", "Empty"]

    # The hour of the first one ends: the two that did not fit, together.
    await _advance(hass, freezer, minutes=55)
    summary = phone[-1].data
    assert summary["title"] == "PoolWise: 2 more notices"
    assert "Title 4" in summary["message"]
    assert "Title 5" in summary["message"]
    assert len(phone) == 8
    # Nor are they said again on their own.
    await notifier.async_send("notice_4", "Title 4", "Text")
    await hass.async_block_till_done()
    assert len(phone) == 8


@pytest.mark.notice_policy
async def test_critical_notices_are_not_repeated_either(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, phone: list[Any]
) -> None:
    notifier = _notifier(hass)
    for _ in range(3):
        await notifier.async_send("pump_no_flow", "Stopped", "No flow")
        await _advance(hass, freezer, seconds=30)
    assert _titles(phone) == ["Stopped"]


@pytest.mark.notice_policy
async def test_after_a_restart_quiet_for_a_while_and_nothing_said_twice(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, phone: list[Any]
) -> None:
    freezer.move_to(RESTART)
    before = _notifier(hass)
    await before.async_send("manual", "Add", "Add 400 mL", reason="r", amount=400)
    await hass.async_block_till_done()
    assert len(phone) == 1
    saved = before.as_dict()
    before.async_close()

    await _advance(hass, freezer, minutes=2)
    after = _notifier(hass, grace=timedelta(minutes=15))
    after.load(saved)
    # What was sent before the restart is not sent again.
    await after.async_send("manual", "Add", "Add 400 mL", reason="r", amount=400)
    # Something new waits for the end of the grace; a critical one does not.
    await after.async_send("filter", "Filter", "Clean the filter")
    await after.async_send("orp_alarm", "ORP alarm", "ORP 420 mV")
    await hass.async_block_till_done()
    assert _titles(phone) == ["Add", "ORP alarm"]
    assert after.attributes()["quiet_until"] is not None
    await _advance(hass, freezer, minutes=14)
    assert _titles(phone) == ["Add", "ORP alarm"]
    await _advance(hass, freezer, minutes=2)
    assert _titles(phone) == ["Add", "ORP alarm", "Filter"]
    reasons = {(i["key"], i["reason"]) for i in after.attributes()["suppressed"]}
    assert reasons == {("manual", "repeated"), ("filter", "grace")}
    after.async_close()


@pytest.mark.notice_policy
async def test_persistent_notifications_are_updated_not_stacked(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    from homeassistant.components import persistent_notification

    created: list[dict[str, Any]] = []

    def _create(_hass, message, title=None, notification_id=None) -> None:
        created.append({"id": notification_id, "title": title, "message": message})

    pytest.MonkeyPatch().setattr(persistent_notification, "async_create", _create)
    notifier = _notifier(hass, service=None)
    await notifier.async_send("manual", "Add", "Add 400 mL", reason="r", amount=400)
    await notifier.async_send("manual", "Add", "Add 600 mL", reason="r", amount=600)
    await notifier.async_send("filter", "Filter", "Clean the filter")
    await hass.async_block_till_done()
    assert [item["id"] for item in created] == [
        "poolwise_entry_manual",
        "poolwise_entry_manual",
        "poolwise_entry_filter",
    ]
    assert created[1]["message"] == "Add 600 mL"


@pytest.mark.notice_policy
@pytest.mark.parametrize("extra_options", [{CONF_NOTICE_GRACE_MINUTES: 0}])
async def test_what_was_sent_survives_a_reload_of_the_integration(
    hass: HomeAssistant, mock_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    freezer.move_to(RESTART)
    calls = async_mock_service(hass, "notify", "phone")
    set_sources(hass, pump="off")
    await setup_entry(hass, mock_entry)
    notifier = mock_entry.runtime_data.notifier
    await notifier.async_send("filter", "Filter", "Clean the filter")
    await hass.async_block_till_done()
    assert _titles(calls) == ["Filter"]

    assert await hass.config_entries.async_reload(mock_entry.entry_id)
    await hass.async_block_till_done()
    reloaded = mock_entry.runtime_data.notifier
    assert reloaded is not notifier
    assert reloaded.sent("filter") is not None
    await reloaded.async_send("filter", "Filter", "Clean the filter")
    await hass.async_block_till_done()
    assert _titles(calls) == ["Filter"]
    await run(hass, freezer, 1)
    state = hass.states.get("sensor.poolwise_notices")
    assert [item["key"] for item in state.attributes["sent"]] == ["filter"]
    assert state.attributes["suppressed"][-1]["reason"] == "repeated"


@pytest.mark.notice_policy
async def test_another_safety_stop_hours_later_is_sent(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, phone: list[Any]
) -> None:
    """The same words, but another incident: a critical notice is never lost."""
    notifier = _notifier(hass)
    await notifier.async_send("pump_no_flow", "Stopped", "No flow: 40 W")
    await _advance(hass, freezer, minutes=5)
    await notifier.async_send("pump_no_flow", "Stopped", "No flow: 41 W")
    await hass.async_block_till_done()
    assert len(phone) == 1
    await _advance(hass, freezer, hours=2)
    await notifier.async_send("pump_no_flow", "Stopped", "No flow: 40 W")
    await hass.async_block_till_done()
    assert len(phone) == 2


@pytest.mark.notice_policy
@pytest.mark.parametrize("extra_options", [{CONF_NOTICE_GRACE_MINUTES: 15}])
async def test_a_notice_held_back_survives_a_restart(
    hass: HomeAssistant, mock_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    """Whoever raised it will not again: it must not be lost."""
    freezer.move_to(RESTART)
    calls = async_mock_service(hass, "notify", "phone")
    set_sources(hass, pump="off")
    await setup_entry(hass, mock_entry)
    notifier = mock_entry.runtime_data.notifier
    await notifier.async_send("cleaning", "Cleaning", "The cleaning is over")
    await hass.async_block_till_done()
    assert await hass.config_entries.async_reload(mock_entry.entry_id)
    await hass.async_block_till_done()
    assert "Cleaning" not in _titles(calls)
    await run(hass, freezer, 17)
    assert _titles(calls).count("Cleaning") == 1


@pytest.mark.notice_policy
@pytest.mark.parametrize(
    ("extra_options", "reminders"),
    [
        ({CONF_NOTICE_GRACE_MINUTES: 0, CONF_NOTICE_REMINDER_HOURS: 2}, 1),
        ({CONF_NOTICE_GRACE_MINUTES: 0, CONF_NOTICE_REMINDER_HOURS: 0}, 0),
    ],
)
async def test_the_reminder_of_a_suggestion_follows_its_option(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    reminders: int,
) -> None:
    freezer.move_to(RESTART)
    calls = async_mock_service(hass, "notify", "phone")
    set_sources(hass, pump="on", ph="7.9", orp="600")
    await setup_entry(hass, mock_entry)
    await set_mode(hass, "acid", "shadow")
    await set_mode(hass, "chlorine", "shadow")
    checked(mock_entry)
    await run(hass, freezer, 40, ph=7.9, orp=600)

    def said() -> int:
        return sum("Add 4" in call.data["message"] for call in calls)

    assert said() == 1
    await run(hass, freezer, 150, ph=7.9, orp=600)
    assert said() == 1 + reminders


@pytest.mark.notice_policy
@pytest.mark.parametrize(
    "extra_options",
    [
        {
            CONF_NOTICE_GRACE_MINUTES: 0,
            CONF_NOTICE_MAX_PER_HOUR: 0,
            # Close to the pH of the test: below the most suggested at once.
            CONF_PH_SETPOINT: 7.2,
        }
    ],
)
async def test_the_ph_increaser_is_said_again_when_it_changes_or_was_answered(
    hass: HomeAssistant, mock_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    freezer.move_to(RESTART)
    calls = async_mock_service(hass, "notify", "phone")
    set_sources(hass, pump="on", ph="7.6", orp="700")
    await setup_entry(hass, mock_entry)
    coordinator = mock_entry.runtime_data
    checked(mock_entry)

    def said() -> int:
        return sum("Low pH" in call.data["message"] for call in calls)

    seen_low(mock_entry, 7.0)
    await run(hass, freezer, 45, ph=7.58, orp=700)  # a pH of 7.08
    assert said() == 1
    await run(hass, freezer, 30, ph=7.57, orp=700)  # hardly another amount
    assert said() == 1
    await run(hass, freezer, 30, ph=7.35, orp=700)  # 6.85: a full batch
    assert said() == 2

    # Added and logged; hours later the pH is still below 6.9, where one
    # settled reading after the wait is enough: said again.
    await coordinator.async_log_manual_dose(MANUAL_PH_INCREASER, 800)
    await run(hass, freezer, 230, ph=7.35, orp=700)
    assert said() == 2
    await run(hass, freezer, 30, ph=7.35, orp=700)
    assert said() == 3


@pytest.mark.notice_policy
async def test_what_is_gone_by_then_is_left_out_of_the_summary(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, phone: list[Any]
) -> None:
    notifier = _notifier(hass)
    for index in range(4):
        await notifier.async_send(f"notice_{index}", f"Title {index}", "Text")
    arrived: list[str] = []
    for key in ("gone", "stands"):
        await notifier.async_send(
            key, key, "Text", on_sent=lambda key=key: arrived.append(key)
        )
    await hass.async_block_till_done()
    assert notifier.attributes()["summary"] == ["gone", "stands"]
    # Neither has reached the user yet.
    assert notifier.sent("gone") is None
    assert notifier.sent("stands") is None
    assert notifier.async_cancel("gone")
    assert notifier.attributes()["summary"] == ["stands"]

    await _advance(hass, freezer, minutes=61)
    assert len(phone) == 5
    assert "stands" in phone[-1].data["message"]
    assert "gone" not in phone[-1].data["message"]
    assert arrived == ["stands"]
    assert notifier.sent("stands") is not None
    # The one left out is new if it comes back.
    await notifier.async_send("gone", "gone", "Text")
    await hass.async_block_till_done()
    assert _titles(phone)[-1] == "gone"


@pytest.mark.notice_policy
async def test_a_withdrawal_in_the_summary_takes_the_suggestion_back(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, phone: list[Any]
) -> None:
    """Also when Home Assistant restarts before the summary goes."""
    before = _notifier(hass)
    await before.async_send(NOTIFY_BY_HAND, "Add", "Add 400 mL", amount=400)
    for index in range(3):
        await before.async_send(f"notice_{index}", f"Title {index}", "Text")
    await before.async_send(
        NOTIFY_WITHDRAWN, "Do not add", "Text", forgets=NOTIFY_BY_HAND
    )
    await hass.async_block_till_done()
    assert before.sent(NOTIFY_BY_HAND) is not None
    saved = before.as_dict()
    before.async_close()

    after = _notifier(hass)
    after.load(saved)
    await _advance(hass, freezer, minutes=61)
    assert "Do not add" in phone[-1].data["message"]
    assert after.sent(NOTIFY_BY_HAND) is None


async def _start_home_assistant(hass: HomeAssistant) -> None:
    hass.set_state(CoreState.running)
    hass.bus.async_fire(EVENT_HOMEASSISTANT_STARTED)
    await hass.async_block_till_done()


@pytest.mark.notice_policy
async def test_the_grace_ends_when_nothing_was_held_during_the_start(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, phone: list[Any]
) -> None:
    """Loaded while Home Assistant starts, with nothing to say until it has
    started: the grace runs from that start and ends, it does not wait for
    a start that already happened."""
    freezer.move_to(RESTART)
    hass.set_state(CoreState.starting)
    notifier = _notifier(hass, grace=timedelta(minutes=15))
    await _start_home_assistant(hass)
    await _advance(hass, freezer, minutes=5)
    await notifier.async_send("filter", "Filter", "Clean the filter")
    await hass.async_block_till_done()
    assert _titles(phone) == []
    assert notifier.attributes()["quiet_until"] is not None
    await _advance(hass, freezer, minutes=11)
    assert _titles(phone) == ["Filter"]
    # A day later nothing is held back for a start any more.
    await _advance(hass, freezer, hours=27)
    await notifier.async_send("basket", "Basket", "Empty the basket")
    await hass.async_block_till_done()
    assert _titles(phone) == ["Filter", "Basket"]
    notifier.async_close()


@pytest.mark.notice_policy
async def test_the_grace_ends_after_a_reload_in_the_middle_of_a_start(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, phone: list[Any]
) -> None:
    """The integration is loaded again while Home Assistant starts: the
    notices held by the second notifier still go out."""
    freezer.move_to(RESTART)
    hass.set_state(CoreState.starting)
    first = _notifier(hass, grace=timedelta(minutes=15))
    await first.async_send("filter", "Filter", "Clean the filter")
    saved = first.as_dict()
    first.async_close()
    second = _notifier(hass, grace=timedelta(minutes=15))
    second.load(saved)
    await _start_home_assistant(hass)
    await _advance(hass, freezer, minutes=1)
    await second.async_send("filter", "Filter", "Clean the filter")
    await hass.async_block_till_done()
    assert _titles(phone) == []
    await _advance(hass, freezer, minutes=15)
    assert _titles(phone) == ["Filter"]
    second.async_close()


# --- a notice that waited is checked before it is sent -----------------------


@pytest.mark.notice_policy
async def test_what_is_no_longer_true_after_the_grace_is_not_sent(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, phone: list[Any]
) -> None:
    """The real case: the probe was trusted again while its notice waited."""
    notifier = _notifier(hass, grace=timedelta(minutes=15))
    low = {"ph_decalibrated": True, "orp_decalibrated": True}
    notifier.still_true = lambda key: low.get(key, True)
    await notifier.async_send("ph_decalibrated", "pH probe", "Still not trusted")
    await notifier.async_send("orp_decalibrated", "ORP probe", "Still not trusted")
    await hass.async_block_till_done()
    assert phone == []

    low["ph_decalibrated"] = False  # confidence high again, minutes later
    await _advance(hass, freezer, minutes=16)
    assert _titles(phone) == ["ORP probe"]
    suppressed = notifier.attributes()["suppressed"][-1]
    assert suppressed["key"] == "ph_decalibrated"
    assert suppressed["reason"] == "gone"
    assert notifier.sent("ph_decalibrated") is None
    # Low again later: it is a new notice.
    low["ph_decalibrated"] = True
    await notifier.async_send("ph_decalibrated", "pH probe", "Still not trusted")
    await hass.async_block_till_done()
    assert _titles(phone) == ["ORP probe", "pH probe"]


@pytest.mark.notice_policy
async def test_what_is_no_longer_true_is_left_out_of_the_summary(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, phone: list[Any]
) -> None:
    notifier = _notifier(hass)
    closed: set[str] = set()
    notifier.still_true = lambda key: key not in closed
    for index in range(4):
        await notifier.async_send(f"notice_{index}", f"Title {index}", "Text")
    await notifier.async_send("task_done", "A task", "Text")
    await notifier.async_send("task_open", "Another task", "Text")
    await hass.async_block_till_done()
    assert notifier.attributes()["summary"] == ["A task", "Another task"]

    closed.add("task_done")
    await _advance(hass, freezer, minutes=61)
    assert len(phone) == 5
    assert "Another task" in phone[-1].data["message"]
    assert "A task" not in phone[-1].data["message"]
    notifier.async_close()


@pytest.mark.notice_policy
async def test_a_notice_sent_at_once_is_not_checked(
    hass: HomeAssistant, phone: list[Any]
) -> None:
    """Whoever sends it has just seen it to be true."""
    notifier = _notifier(hass)
    notifier.still_true = lambda key: False
    await notifier.async_send("ph_confidence_low", "pH probe", "Not trusted")
    await hass.async_block_till_done()
    assert _titles(phone) == ["pH probe"]


async def test_the_integration_answers_for_its_probes_and_tasks(
    hass: HomeAssistant, mock_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    freezer.move_to(RESTART)
    async_mock_service(hass, "notify", "phone")
    set_sources(hass, pump="on", ph="7.4", orp="700")
    await setup_entry(hass, mock_entry)
    await run(hass, freezer, 20, ph=7.4, orp=700)
    coordinator = mock_entry.runtime_data
    stands = coordinator.notifier.still_true
    assert stands is not None
    # Both probes are trusted: a notice saying otherwise is not true.
    assert coordinator.probes.confidence("ph") != "low"
    assert stands("ph_confidence_low") is False
    assert stands("ph_decalibrated") is False
    assert stands("orp_decalibrated") is False
    # A task that is not open, and one that is.
    assert stands("task_nothing_like_it") is False
    for key in coordinator.tasks.items:
        assert stands(f"task_{key}") is (
            coordinator.tasks.items[key]["status"] == "needs_action"
        )
    # What nobody answers for is sent.
    assert stands("manual_by_hand") is True
    assert stands("acid_bottle") is True
