"""The pump kept on while a product poured in by hand mixes."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.util import dt as dt_util
import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_mock_service,
)

from custom_components.poolwise.const import (
    CONF_COOPERATIVE,
    CONF_HOLD_MAX,
    CONF_MANUAL_MIX_MINUTES,
    CONF_NOTIFY_SERVICE,
    CONF_POOL_VOLUME,
    DOMAIN,
)
from custom_components.poolwise.mixing_hold import HOLD_ID

from .conftest import MANAGE, PUMP, advance, run, set_sources, setup_entry
from .solarsplit import FakeSolarSplit

START = datetime(2026, 12, 27, 12, 0, tzinfo=UTC)


@pytest.fixture
def extra_options() -> dict[str, Any]:
    """Options a test sets on top of those of the example."""
    return {}


@pytest.fixture
def entry_options(
    entry_options: dict[str, Any], extra_options: dict[str, Any]
) -> dict[str, Any]:
    """The cooperative mode on, in a pool of 43.7 m3."""
    return {
        **entry_options,
        CONF_COOPERATIVE: True,
        CONF_NOTIFY_SERVICE: "notify.phone",
        CONF_POOL_VOLUME: 43.7,
        **extra_options,
    }


def _mix(notifications: list[ServiceCall]) -> list[ServiceCall]:
    return [call for call in notifications if "mixes" in call.data["title"]]


def _holds(peer: FakeSolarSplit) -> list[dict[str, Any]]:
    return [hold for hold in peer.of("hold") if hold["id"] == HOLD_ID]


async def _log(hass: HomeAssistant, product: str, **data: Any) -> None:
    key = "volume" if product in ("acid", "chlorine") else "amount"
    data.setdefault(key, 500)
    await hass.services.async_call(
        DOMAIN, "log_manual_dose", {"product": product, **data}, blocking=True
    )
    await hass.async_block_till_done()


async def _start(
    hass: HomeAssistant,
    entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    *,
    pump: str = "on",
    peer: bool = True,
) -> tuple[FakeSolarSplit | None, list[ServiceCall]]:
    freezer.move_to(START)
    notifications = async_mock_service(hass, "notify", "phone")
    set_sources(hass, pump=pump, ph="7.4")
    other = FakeSolarSplit(hass) if peer else None
    await setup_entry(hass, entry)
    await run(hass, freezer, 5, ph=7.4 if pump == "on" else None)
    return other, notifications


# --- in a cooperative session ---------------------------------------------


@pytest.mark.parametrize(
    "product", ["acid", "chlorine", "granular", "ph_increaser", "alkalinity_increaser"]
)
async def test_what_is_poured_in_holds_the_pump(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    switch_calls: list[ServiceCall],
    product: str,
) -> None:
    """A hold of its own until the mixing time is over, then released."""
    peer, notifications = await _start(hass, mock_entry, freezer)
    assert peer is not None
    logged = dt_util.utcnow()
    await _log(hass, product)
    hold = peer.last("hold")
    assert hold["id"] == "manual_mix"
    assert hold["action"] == "start"
    assert hold["reason"] == "manual_mix"
    assert datetime.fromisoformat(hold["until"]) == logged + timedelta(minutes=60)
    mixing = mock_entry.runtime_data.mixing
    assert mixing.until == logged + timedelta(minutes=60)
    assert mixing.attributes()["held_until"] == hold["until"]
    assert (
        "asked to stay on until"
        in (hass.states.get("sensor.poolwise_explanation").attributes["text"])
    )

    await run(hass, freezer, 59, ph=7.4)
    assert _holds(peer)[-1]["action"] == "start"
    await run(hass, freezer, 2, ph=7.4)
    # Released, and nothing is left pending.
    assert _holds(peer)[-1] == {"id": "manual_mix", "action": "release"}
    assert mixing.until is None
    assert mixing.as_dict() == {}
    assert HOLD_ID not in mock_entry.runtime_data.link.holds
    # Asked once, never switched, and nothing to tell.
    assert len([h for h in _holds(peer) if h["action"] == "start"]) == 1
    assert not peer.of("run_request")
    assert switch_calls == []
    assert _mix(notifications) == []


async def test_tablets_ask_for_nothing(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    """They dissolve in their floater."""
    peer, notifications = await _start(hass, mock_entry, freezer)
    assert peer is not None
    await _log(hass, "tablets", amount=2)
    await run(hass, freezer, 5, ph=7.4)
    assert _holds(peer) == []
    assert mock_entry.runtime_data.mixing.until is None
    assert _mix(notifications) == []


@pytest.mark.parametrize("extra_options", [{CONF_MANUAL_MIX_MINUTES: 0}])
async def test_zero_minutes_turns_it_off(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    peer, notifications = await _start(hass, mock_entry, freezer)
    assert peer is not None
    await _log(hass, "alkalinity_increaser")
    await run(hass, freezer, 5, ph=7.4)
    assert _holds(peer) == []
    assert _mix(notifications) == []


async def test_it_counts_from_when_it_was_added(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    """Logged 40 minutes later: 20 more. Logged after the hour: nothing."""
    peer, notifications = await _start(hass, mock_entry, freezer)
    assert peer is not None
    added = dt_util.utcnow() - timedelta(minutes=90)
    await _log(hass, "alkalinity_increaser", time=added.isoformat())
    await run(hass, freezer, 2, ph=7.4)
    assert _holds(peer) == []
    assert mock_entry.runtime_data.mixing.until is None

    added = dt_util.utcnow() - timedelta(minutes=40)
    await _log(hass, "alkalinity_increaser", time=added.isoformat())
    hold = peer.last("hold")
    assert hold["id"] == "manual_mix"
    assert datetime.fromisoformat(hold["until"]) == added + timedelta(minutes=60)
    assert _mix(notifications) == []


async def test_several_products_share_one_hold(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    """Up to the latest end; an earlier one does not shorten it."""
    peer, _ = await _start(hass, mock_entry, freezer)
    assert peer is not None
    first = dt_util.utcnow()
    await _log(hass, "alkalinity_increaser")
    await run(hass, freezer, 10, ph=7.4)
    second = dt_util.utcnow()
    await _log(hass, "chlorine")
    link = mock_entry.runtime_data.link
    assert [hold_id for hold_id in link.holds if hold_id == HOLD_ID] == [HOLD_ID]
    assert link.holds[HOLD_ID].until == second + timedelta(minutes=60)
    starts = [h for h in _holds(peer) if h["action"] == "start"]
    assert [datetime.fromisoformat(h["until"]) for h in starts] == [
        first + timedelta(minutes=60),
        second + timedelta(minutes=60),
    ]
    # One that was added before the others ends before them: nothing new.
    earlier = dt_util.utcnow() - timedelta(minutes=30)
    await _log(hass, "acid", time=earlier.isoformat())
    assert len([h for h in _holds(peer) if h["action"] == "start"]) == 2
    assert link.holds[HOLD_ID].until == second + timedelta(minutes=60)
    assert mock_entry.runtime_data.mixing.until == second + timedelta(minutes=60)

    await run(hass, freezer, 61, ph=7.4)
    assert [h for h in _holds(peer) if h["action"] == "release"] == [
        {"id": "manual_mix", "action": "release"}
    ]


async def test_it_lives_with_the_other_holds(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    """Asking for one, or releasing it, neither replaces nor cancels another."""
    peer, _ = await _start(hass, mock_entry, freezer)
    assert peer is not None
    link = mock_entry.runtime_data.link
    end = dt_util.utcnow() + timedelta(minutes=50)
    link.request_hold("another", end, "another")
    link.request_hold("cleaning", end, "cleaning")
    await hass.async_block_till_done()

    await _log(hass, "alkalinity_increaser")
    assert set(link.holds) == {"another", "cleaning", "manual_mix"}
    assert all(hold.status == "accepted" for hold in link.holds.values())
    assert link.holds["another"].until == end
    assert link.holds["cleaning"].until == end

    # Another one released: the hold of the mixing stays.
    link.release_hold("cleaning")
    await hass.async_block_till_done()
    assert set(link.holds) == {"another", "manual_mix"}
    released = [h for h in peer.of("hold") if h["action"] == "release"]
    assert released == [{"id": "cleaning", "action": "release"}]

    # The pump stops: only the hold of the mixing is released.
    hass.states.async_set(PUMP, "off")
    await run(hass, freezer, 1)
    assert set(link.holds) == {"another"}
    released = [h["id"] for h in peer.of("hold") if h["action"] == "release"]
    assert released == ["cleaning", "manual_mix"]


async def test_a_stopped_pump_is_never_started(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    switch_calls: list[ServiceCall],
) -> None:
    """Told that the product is not mixing, with Boost offered."""
    peer, notifications = await _start(hass, mock_entry, freezer, pump="off")
    assert peer is not None
    await _log(hass, "alkalinity_increaser")
    await hass.async_block_till_done()
    assert _holds(peer) == []
    assert not peer.of("run_request")
    assert switch_calls == []
    assert mock_entry.runtime_data.mixing.until is None
    said = _mix(notifications)
    assert len(said) == 1
    assert (
        "the alkalinity increaser you added is not being mixed"
        in (said[0].data["message"])
    )
    assert "Boost" in said[0].data["message"]
    assert hass.states.get("binary_sensor.poolwise_boost_active").state == "off"

    # The pump starts later on its own: nothing is asked for then either.
    hass.states.async_set(PUMP, "on")
    await run(hass, freezer, 10, ph=7.4)
    assert _holds(peer) == []
    assert len(_mix(notifications)) == 1


async def test_a_pump_that_stops_cancels_it_for_good(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    """Not asked for again when the pump starts."""
    peer, _ = await _start(hass, mock_entry, freezer)
    assert peer is not None
    await _log(hass, "alkalinity_increaser")
    await run(hass, freezer, 10, ph=7.4)
    hass.states.async_set(PUMP, "off")
    await run(hass, freezer, 2)
    assert _holds(peer)[-1] == {"id": "manual_mix", "action": "release"}
    assert mock_entry.runtime_data.mixing.until is None

    hass.states.async_set(PUMP, "on")
    await run(hass, freezer, 20, ph=7.4)
    assert len([h for h in _holds(peer) if h["action"] == "start"]) == 1
    assert _holds(peer)[-1]["action"] == "release"


async def test_a_trimmed_hold_is_told_once(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    """SolarSplit keeps the pump on for less than the mixing takes."""
    peer, notifications = await _start(hass, mock_entry, freezer)
    assert peer is not None
    peer.trim["hold"] = dt_util.utcnow() + timedelta(minutes=20)
    await _log(hass, "alkalinity_increaser")
    await run(hass, freezer, 30, ph=7.4)
    link = mock_entry.runtime_data.link
    said = _mix(notifications)
    assert len(said) == 1
    assert "keeps the pump on for 20 min" in said[0].data["message"]
    assert "less than the 60 min" in said[0].data["message"]
    assert "Boost" in said[0].data["message"]
    # What was granted is taken as it is: not asked for again.
    assert len([h for h in _holds(peer) if h["action"] == "start"]) == 1
    assert link.holds[HOLD_ID].trimmed is True


@pytest.mark.parametrize("extra_options", [{CONF_HOLD_MAX: 30}])
async def test_never_longer_than_the_longest_hold(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    peer, notifications = await _start(hass, mock_entry, freezer)
    assert peer is not None
    logged = dt_util.utcnow()
    await _log(hass, "alkalinity_increaser")
    hold = peer.last("hold")
    assert datetime.fromisoformat(hold["until"]) == logged + timedelta(minutes=30)
    await run(hass, freezer, 45, ph=7.4)
    # Shorter than the mixing: said once, and not asked for a second time.
    assert len(_mix(notifications)) == 1
    assert len([h for h in _holds(peer) if h["action"] == "start"]) == 1
    await run(hass, freezer, 20, ph=7.4)
    assert mock_entry.runtime_data.mixing.until is None
    assert len(_mix(notifications)) == 1


async def test_a_refused_hold_is_told_once_and_not_retried(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    peer, notifications = await _start(hass, mock_entry, freezer)
    assert peer is not None
    peer.reject["hold"] = "water_heater_priority"
    await _log(hass, "alkalinity_increaser")
    await run(hass, freezer, 30, ph=7.4)
    said = _mix(notifications)
    assert len(said) == 1
    assert "did not keep the pump on" in said[0].data["message"]
    assert "hot water" in said[0].data["message"]
    assert "Boost" in said[0].data["message"]
    assert len(_holds(peer)) == 1
    assert HOLD_ID not in mock_entry.runtime_data.link.holds


async def test_a_safety_stop_comes_first(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    """The hold is released and nothing is asked for while it lasts."""
    peer, _ = await _start(hass, mock_entry, freezer)
    assert peer is not None
    await _log(hass, "alkalinity_increaser")
    coordinator = mock_entry.runtime_data
    coordinator.link.set_safety("no_flow")
    await run(hass, freezer, 2)
    assert peer.last("safety_stop") is not None
    assert _holds(peer)[-1] == {"id": "manual_mix", "action": "release"}
    assert coordinator.mixing.until is None
    assert hass.states.get(PUMP).state == "off"

    # Logged during a safety stop: nothing at all.
    await _log(hass, "chlorine")
    await run(hass, freezer, 5)
    assert len([h for h in _holds(peer) if h["action"] == "start"]) == 1
    assert coordinator.mixing.until is None


async def test_a_restart_half_way_asks_again_with_the_pump_running(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    """The same end; and once it is over nothing is left."""
    peer, notifications = await _start(hass, mock_entry, freezer)
    assert peer is not None
    logged = dt_util.utcnow()
    await _log(hass, "alkalinity_increaser")
    await run(hass, freezer, 20, ph=7.4)

    assert await hass.config_entries.async_unload(mock_entry.entry_id)
    await hass.async_block_till_done()
    asked = len(_holds(peer))
    assert await hass.config_entries.async_setup(mock_entry.entry_id)
    await hass.async_block_till_done()
    await run(hass, freezer, 3, ph=7.4)

    again = _holds(peer)[asked:]
    assert [h["action"] for h in again] == ["start"]
    assert datetime.fromisoformat(again[0]["until"]) == logged + timedelta(minutes=60)
    mixing = mock_entry.runtime_data.mixing
    assert mixing.until == logged + timedelta(minutes=60)

    await run(hass, freezer, 40, ph=7.4)
    assert _holds(peer)[-1] == {"id": "manual_mix", "action": "release"}
    assert mixing.until is None
    assert mixing.as_dict() == {}
    assert _mix(notifications) == []


async def test_a_restart_with_the_pump_stopped_asks_for_nothing(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    """The pump is checked right before the hold is asked for."""
    peer, _ = await _start(hass, mock_entry, freezer)
    assert peer is not None
    await _log(hass, "alkalinity_increaser")
    await run(hass, freezer, 20, ph=7.4)

    assert await hass.config_entries.async_unload(mock_entry.entry_id)
    await hass.async_block_till_done()
    asked = len(_holds(peer))
    hass.states.async_set(PUMP, "off")
    assert await hass.config_entries.async_setup(mock_entry.entry_id)
    await hass.async_block_till_done()
    await run(hass, freezer, 3)
    assert [h for h in _holds(peer)[asked:] if h["action"] == "start"] == []
    assert mock_entry.runtime_data.mixing.until is None

    # Nor when the pump starts again within the hour.
    hass.states.async_set(PUMP, "on")
    await run(hass, freezer, 10, ph=7.4)
    assert [h for h in _holds(peer)[asked:] if h["action"] == "start"] == []


async def test_a_restart_after_the_time_leaves_nothing(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    peer, _ = await _start(hass, mock_entry, freezer)
    assert peer is not None
    await _log(hass, "alkalinity_increaser")
    await run(hass, freezer, 20, ph=7.4)
    assert await hass.config_entries.async_unload(mock_entry.entry_id)
    await hass.async_block_till_done()
    asked = len(_holds(peer))
    freezer.move_to(dt_util.utcnow() + timedelta(hours=2))
    assert await hass.config_entries.async_setup(mock_entry.entry_id)
    await hass.async_block_till_done()
    await run(hass, freezer, 3, ph=7.4)
    assert mock_entry.runtime_data.mixing.until is None
    assert [h for h in _holds(peer)[asked:] if h["action"] == "start"] == []


# --- outside a cooperative session ----------------------------------------


async def test_alone_it_only_tells_once(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    switch_calls: list[ServiceCall],
) -> None:
    """No Boost of its own: the pump and "Manage" are never touched."""
    _, notifications = await _start(hass, mock_entry, freezer, peer=False)
    await _log(hass, "alkalinity_increaser")
    await run(hass, freezer, 10, ph=7.4)
    await _log(hass, "chlorine")
    await run(hass, freezer, 80, ph=7.4)
    said = _mix(notifications)
    assert len(said) == 1
    assert (
        "may stop before the alkalinity increaser has mixed"
        in (said[0].data["message"])
    )
    assert "60 min" in said[0].data["message"]
    assert "Boost" in said[0].data["message"]
    assert switch_calls == []
    assert hass.states.get(MANAGE).state == "on"
    assert hass.states.get(PUMP).state == "on"
    assert hass.states.get("binary_sensor.poolwise_boost_active").state == "off"
    assert mock_entry.runtime_data.mixing.until is None


async def test_alone_with_the_pump_stopped(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    switch_calls: list[ServiceCall],
) -> None:
    _, notifications = await _start(hass, mock_entry, freezer, pump="off", peer=False)
    await _log(hass, "acid")
    await advance(hass, freezer, minutes=5)
    said = _mix(notifications)
    assert len(said) == 1
    assert "the acid you added is not being mixed" in said[0].data["message"]
    assert switch_calls == []
    assert hass.states.get(PUMP).state == "off"


async def test_alone_logged_late_says_nothing(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    _, notifications = await _start(hass, mock_entry, freezer, peer=False)
    added = dt_util.utcnow() - timedelta(hours=2)
    await _log(hass, "alkalinity_increaser", time=added.isoformat())
    await run(hass, freezer, 10, ph=7.4)
    assert _mix(notifications) == []
