"""Notices that survive a start: a queue, new attempts and a last resort."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
import logging
from typing import Any
from unittest.mock import patch

from freezegun.api import FrozenDateTimeFactory
from homeassistant.const import EVENT_HOMEASSISTANT_STARTED
from homeassistant.core import CoreState, HomeAssistant, ServiceCall
from homeassistant.exceptions import HomeAssistantError
import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
    async_mock_service,
)

from custom_components.poolwise.const import (
    CONF_BIG_CORRECTION_SHARE,
    CONF_NOTIFY_SERVICE,
    CONF_POOL_VOLUME,
)
from custom_components.poolwise.notifier import RETRY_DELAYS, Notifier

from .conftest import run, set_sources, setup_entry

START = datetime(2026, 12, 20, 9, 0, tzinfo=UTC)
SUGGESTION = "sensor.poolwise_manual_suggestion"
# Minutes of readings before the suggestion by hand is raised.
OPENS = 15
PERSISTENT = "custom_components.poolwise.notifier.persistent_notification.async_create"


@pytest.fixture
def entry_options(entry_options: dict[str, Any]) -> dict[str, Any]:
    """A notify action that is a script, as loaded late in a start."""
    return {
        **entry_options,
        CONF_NOTIFY_SERVICE: "script.notify_all",
        CONF_POOL_VOLUME: 43.7,
        # The notices of these tests are about a dose by hand from the
        # probes alone, at the very start: no reference is asked for first.
        CONF_BIG_CORRECTION_SHARE: 0.0,
    }


def _by_hand(notifications: list[ServiceCall]) -> list[ServiceCall]:
    return [call for call in notifications if "by hand" in call.data["title"]]


def _notified_at(hass: HomeAssistant) -> str | None:
    return hass.states.get(SUGGESTION).attributes["notified_at"]


def _warnings(caplog: pytest.LogCaptureFixture) -> list[str]:
    return [
        record.getMessage()
        for record in caplog.records
        if record.levelno >= logging.WARNING and "Notify action" in record.getMessage()
    ]


async def _seconds(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, seconds: float
) -> None:
    freezer.tick(timedelta(seconds=seconds))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()


async def _started(hass: HomeAssistant) -> None:
    hass.set_state(CoreState.running)
    hass.bus.async_fire(EVENT_HOMEASSISTANT_STARTED)
    await hass.async_block_till_done()


# --- the suggestion of chlorine by hand --------------------------------------


async def test_a_notice_raised_during_the_start_is_sent_once_started(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """The script is loaded after PoolWise: the notice waits for the start."""
    hass.set_state(CoreState.starting)
    freezer.move_to(START)
    set_sources(hass, pump="on", water="14.0", ph="8.31", orp="289")
    await setup_entry(hass, mock_entry)
    await run(hass, freezer, 30, ph=8.31, orp=289)

    # The suggestion is there, but nothing was sent and nothing is marked.
    assert hass.states.get(SUGGESTION).state == "acid_then_chlorine"
    assert _notified_at(hass) is None
    assert _warnings(caplog) == []

    notifications = async_mock_service(hass, "script", "notify_all")
    await _started(hass)

    assert len(_by_hand(notifications)) == 1
    assert "mL" in _by_hand(notifications)[0].data["message"]
    assert _notified_at(hass) is not None
    assert _warnings(caplog) == []

    # Sent once: neither the queue nor the next evaluations repeat it.
    await run(hass, freezer, 30, ph=8.31, orp=289)
    assert len(_by_hand(notifications)) == 1


async def test_an_action_that_never_exists_ends_as_a_persistent_notification(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """New attempts at 30 s, 2 min and 10 min, then the last resort."""
    freezer.move_to(START)
    set_sources(hass, pump="on", water="14.0", ph="8.31", orp="289")
    with patch(PERSISTENT) as persistent:
        await setup_entry(hass, mock_entry)
        await run(hass, freezer, OPENS, ph=8.31, orp=289)
        assert hass.states.get(SUGGESTION).state == "acid_then_chlorine"
        await run(hass, freezer, 12, ph=8.31, orp=289)
        # 12 minutes later the three new attempts are not over yet.
        by_hand = [c for c in persistent.call_args_list if "by hand" in str(c)]
        assert by_hand == []
        assert _warnings(caplog) == []
        assert _notified_at(hass) is None

        await run(hass, freezer, 1, ph=8.31, orp=289)
        by_hand = [c for c in persistent.call_args_list if "by hand" in str(c)]
        assert len(by_hand) == 1
        assert "mL" in by_hand[0].args[1]

        # Not marked as sent, one line of warning, and no loop of attempts.
        assert _notified_at(hass) is None
        assert len(_warnings(caplog)) == 1
        await run(hass, freezer, 60, ph=8.31, orp=289)
        by_hand = [c for c in persistent.call_args_list if "by hand" in str(c)]
        assert len(by_hand) == 1
        assert _notified_at(hass) is None
        assert len(_warnings(caplog)) == 1


async def test_an_action_that_appears_at_the_second_new_attempt(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """The notice is sent and marked as soon as the action exists."""
    freezer.move_to(START)
    set_sources(hass, pump="on", water="14.0", ph="8.31", orp="289")
    with patch(PERSISTENT) as persistent:
        await setup_entry(hass, mock_entry)
        await run(hass, freezer, OPENS, ph=8.31, orp=289)
        assert hass.states.get(SUGGESTION).state == "acid_then_chlorine"
        await run(hass, freezer, 1, ph=8.31, orp=289)  # past the first one
        assert _notified_at(hass) is None

        notifications = async_mock_service(hass, "script", "notify_all")
        await run(hass, freezer, 1, ph=8.31, orp=289)
        assert notifications == []  # the second one is due at 2 min 30 s
        await run(hass, freezer, 1, ph=8.31, orp=289)

        assert len(_by_hand(notifications)) == 1
        assert _notified_at(hass) is not None
        assert [c for c in persistent.call_args_list if "by hand" in str(c)] == []
        assert _warnings(caplog) == []

        await run(hass, freezer, 30, ph=8.31, orp=289)
        assert len(_by_hand(notifications)) == 1


# --- the notifier every notice goes through -----------------------------------


async def test_the_new_attempts_follow_the_delays(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """An action that fails is tried again after each delay, then given up."""
    calls: list[ServiceCall] = []

    async def _fail(call: ServiceCall) -> None:
        calls.append(call)
        raise HomeAssistantError("the phone is unreachable")

    hass.services.async_register("notify", "phone", _fail)
    notifier = Notifier(hass, "entry", "notify.phone")
    sent: list[str] = []
    with patch(PERSISTENT) as persistent:
        await notifier.async_send(
            "filter",
            "Title",
            "Message",
            on_sent=lambda: sent.append("sent"),
            on_fallback=lambda: sent.append("fallback"),
        )
        assert len(calls) == 1
        for attempt, delay in enumerate(RETRY_DELAYS, start=2):
            await _seconds(hass, freezer, delay - 1)
            assert len(calls) == attempt - 1
            await _seconds(hass, freezer, 1)
            assert len(calls) == attempt
        assert sent == ["fallback"]
        persistent.assert_called_once()
        assert persistent.call_args.kwargs["notification_id"] == "poolwise_entry_filter"


async def test_a_newer_text_replaces_the_one_that_is_waiting(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """One notice per key: the last text is the one that is delivered."""
    notifier = Notifier(hass, "entry", "notify.phone")
    await notifier.async_send("bottle", "Low", "The bottle is low")
    await notifier.async_send("bottle", "Empty", "The bottle is empty")
    notifications = async_mock_service(hass, "notify", "phone")
    await _seconds(hass, freezer, RETRY_DELAYS[0])
    assert [call.data["title"] for call in notifications] == ["Empty"]


async def test_without_a_notify_action_the_persistent_one_is_the_notice(
    hass: HomeAssistant,
) -> None:
    """Nothing to wait for: shown at once and counted as sent."""
    notifier = Notifier(hass, "entry", None)
    sent: list[str] = []
    with patch(PERSISTENT) as persistent:
        await notifier.async_send(
            "filter", "Title", "Message", on_sent=lambda: sent.append("sent")
        )
    persistent.assert_called_once()
    assert sent == ["sent"]


async def test_a_closed_notifier_sends_nothing_more(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Unloading the entry drops what was waiting."""
    notifier = Notifier(hass, "entry", "notify.phone")
    with patch(PERSISTENT) as persistent:
        await notifier.async_send("filter", "Title", "Message")
        notifier.async_close()
        notifications = async_mock_service(hass, "notify", "phone")
        await _seconds(hass, freezer, sum(RETRY_DELAYS))
    assert notifications == []
    persistent.assert_not_called()
