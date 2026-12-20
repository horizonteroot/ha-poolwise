"""The learned dose ratio: what the doses teach, and how carefully it is used."""

from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime, timedelta
from typing import Any

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import issue_registry as ir
import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_mock_service,
)

from custom_components.poolwise.const import (
    CONF_ACID_DOSE_FACTOR,
    CONF_ACID_MAX_DOSE,
    CONF_ACID_TYPE,
    CONF_CHLORINE_DOSE_FACTOR,
    CONF_DOSE_FRACTION,
    CONF_NOTIFY_SERVICE,
    CONF_PH_BAND_LOW,
    CONF_POOL_VOLUME,
    CONFIG_ENTRY_MINOR_VERSION,
    DEFAULT_PARAMETERS,
    DOMAIN,
    ISSUE_LEARNED_RATIO,
)
from custom_components.poolwise.coordinator import PoolWiseCoordinator
from custom_components.poolwise.model.acid import AcidProduct, dose_for
from custom_components.poolwise.repairs import async_create_fix_flow

from .conftest import SOURCES, FakeDoser, run, set_mode, set_sources, setup_entry

START = datetime(2026, 7, 1, 8, 0, tzinfo=UTC)
VOLUME = 43.0
REDUCER = AcidProduct(acid_type="ph_reducer")


def _sensor(hass: HomeAssistant, key: str):
    return hass.states.get(f"sensor.poolwise_{key}")


def _entry(options: dict[str, Any] | None = None) -> MockConfigEntry:
    return MockConfigEntry(
        domain=DOMAIN,
        title="Pool",
        minor_version=CONFIG_ENTRY_MINOR_VERSION,
        data={"name": "Pool"},
        options={
            **DEFAULT_PARAMETERS,
            **SOURCES,
            CONF_POOL_VOLUME: VOLUME,
            CONF_ACID_TYPE: "ph_reducer",
            CONF_NOTIFY_SERVICE: "notify.phone",
            **(options or {}),
        },
    )


async def _setup(
    hass: HomeAssistant,
    freezer: FrozenDateTimeFactory,
    options: dict[str, Any] | None = None,
    mode: str = "shadow",
) -> tuple[MockConfigEntry, PoolWiseCoordinator]:
    freezer.move_to(START)
    set_sources(hass, pump="on", ph="7.5", water="25.0")
    entry = _entry(options)
    await setup_entry(hass, entry)
    if mode != "shadow":
        await hass.services.async_call(
            "select",
            "select_option",
            {"entity_id": "select.poolwise_dose_learning_mode", "option": mode},
            blocking=True,
        )
    return entry, entry.runtime_data


def _ph_after(effectiveness: float, before: float, volume_ml: float) -> float:
    """Where a dose leaves the pH in a pool that answers with ``effectiveness``."""
    product = replace(REDUCER, factor=effectiveness)
    low, high = 6.0, before
    for _ in range(50):
        middle = (low + high) / 2
        if dose_for(product, VOLUME, before, middle, 100.0, 25.0) > volume_ml:
            low = middle
        else:
            high = middle
    return (low + high) / 2


def _dose_event(
    at: datetime,
    effectiveness: float,
    *,
    before: float = 7.8,
    volume_ml: float = 300.0,
    moved_by_itself: float = 0.0,
    result: str = "effective",
) -> dict[str, Any]:
    """What the check of an acid dose reports, an hour after it started.

    ``moved_by_itself`` is what the pH rose meanwhile for other reasons: the
    probe only sees the sum.
    """
    after = _ph_after(effectiveness, before + moved_by_itself, volume_ml)
    return {
        "result": result,
        "before": before,
        "after": after,
        "change": before - after,
        "volume_ml": volume_ml,
        "temperature": 25.0,
        "started_at": (at - timedelta(hours=1)).isoformat(),
        "at": at.isoformat(),
        "factor": 1.0,
    }


def _chlorine_dosed(
    coordinator: PoolWiseCoordinator, at: datetime, volume_ml: float
) -> None:
    """A chlorine dose that ended at ``at``, as the loop records it."""
    coordinator.dosing.controller.doses.append(
        {
            "product": "chlorine",
            "started_at": (at - timedelta(minutes=3)).isoformat(),
            "ended_at": at.isoformat(),
            "volume_ml": volume_ml,
        }
    )


async def _learn(
    hass: HomeAssistant,
    freezer: FrozenDateTimeFactory,
    coordinator: PoolWiseCoordinator,
    effectiveness: float,
    doses: int = 12,
) -> datetime:
    """One clean acid dose a day."""
    at = START
    for day in range(doses):
        at = START + timedelta(days=day, hours=2)
        coordinator.on_dose_assessed("acid", _dose_event(at, effectiveness))
    freezer.move_to(at + timedelta(minutes=1))
    await run(hass, freezer, 1, ph=7.5, orp=700)
    return at


# --- learning ------------------------------------------------------------------
async def test_the_ratio_converges_with_drift_and_chlorine_in_between(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    _, coordinator = await _setup(hass, freezer)
    learning = coordinator.learning
    real, drift, chlorine_effect = 0.75, 0.12, 0.04
    at = START

    # Days without any dose: the pH rises by itself.
    for day in range(10):
        at = START + timedelta(days=day + 1)
        anchor = {"at": (at - timedelta(days=1)).isoformat(), "ph": 7.5}
        learning._balance(anchor, at, 7.5 + drift)
    assert learning.natural_drift(at) == pytest.approx(drift, abs=0.015)

    # Days with a litre of chlorine and no acid: it pushes the pH further up.
    for day in range(10, 20):
        at = START + timedelta(days=day + 1)
        _chlorine_dosed(coordinator, at - timedelta(hours=6), 1000.0)
        anchor = {"at": (at - timedelta(days=1)).isoformat(), "ph": 7.5}
        learning._balance(anchor, at, 7.5 + drift + chlorine_effect)
    assert learning.chlorine_ph_effect(at) == pytest.approx(chlorine_effect, abs=0.015)

    # Acid doses with chlorine dosed while they mix.
    for day in range(20, 34):
        at = START + timedelta(days=day, hours=3)
        _chlorine_dosed(coordinator, at - timedelta(minutes=30), 400.0)
        moved = drift / 24 + chlorine_effect * 0.4
        coordinator.on_dose_assessed(
            "acid", _dose_event(at, real, moved_by_itself=moved)
        )
    value, sigma = learning.acid.posterior(at)
    assert value == pytest.approx(real, rel=0.06)
    assert sigma < 0.12
    assert learning.acid.confidence(at) == "high"

    freezer.move_to(at + timedelta(minutes=1))
    await run(hass, freezer, 1, ph=7.5, orp=700)
    sensor = _sensor(hass, "acid_response")
    configured = sensor.attributes["configured_ml_per_tenth"]
    # By its label 43 m3 take 1.4 L of the reducer from 7.6 to 7.4: 0.7 L
    # per 0.1 on average, 0.78 L for the 0.1 next to the setpoint, which is
    # the one shown. This pool takes a third more.
    assert configured == pytest.approx(775, abs=10)
    assert sensor.attributes["ml_per_tenth"] == pytest.approx(
        configured / real, rel=0.07
    )
    assert sensor.attributes["deviation_percent"] == pytest.approx(33, abs=8)
    assert sensor.attributes["confidence"] == "high"
    assert sensor.attributes["samples"] == 14
    assert sensor.attributes["natural_drift"] == pytest.approx(drift, abs=0.03)
    assert sensor.attributes["natural_drift_samples"] == 10
    assert sensor.attributes["chlorine_ph_effect_samples"] == 10
    # In shadow nothing learned is used yet.
    assert sensor.attributes["in_use"] == "configured"
    assert sensor.attributes["reason"] == "shadow"
    # pH per 100 mL, for the history and the chart of the ratio.
    assert float(sensor.state) == pytest.approx(
        10 / sensor.attributes["ml_per_tenth"], rel=0.01
    )


async def test_a_day_balance_teaches_the_ratio_too(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    _, coordinator = await _setup(hass, freezer)
    learning = coordinator.learning
    at = START + timedelta(days=1)
    # 900 mL of acid in the day, in doses nobody could check one by one.
    coordinator.dosing.controller.doses.append(
        {
            "product": "acid",
            "started_at": (at - timedelta(hours=8)).isoformat(),
            "ended_at": (at - timedelta(hours=8)).isoformat(),
            "volume_ml": 900.0,
        }
    )
    drift = learning.natural_drift(at)
    after = _ph_after(0.8, 7.8 + drift, 900.0)
    learning._balance({"at": START.isoformat(), "ph": 7.8}, at, after)
    assert len(learning.acid.samples) == 1
    sample = learning.acid.samples[0]
    assert sample["source"] == "day"
    assert sample["value"] == pytest.approx(0.8, rel=0.02)
    assert sample["weight"] == 0.5  # noisier than a single dose


async def test_the_balance_of_a_real_day_gives_the_natural_drift(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    _, coordinator = await _setup(hass, freezer)
    learning = coordinator.learning
    await run(hass, freezer, 30, ph=7.5, orp=700)
    assert learning.anchor is not None and learning.anchor["ph"] == 7.5
    # The same hour of the next day, with nothing dosed in between.
    await run(hass, freezer, 60 * 23, ph=7.58, orp=700)
    assert len(learning.drift.samples) == 1
    assert learning.drift.samples[0]["value"] == pytest.approx(0.08, abs=0.01)
    assert learning.anchor["ph"] == 7.58


async def test_doses_without_effect_teach_nothing(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    _, coordinator = await _setup(hass, freezer)
    at = START + timedelta(hours=2)
    event = _dose_event(at, 0.8, result="no_effect")
    event["after"] = event["before"]
    coordinator.on_dose_assessed("acid", event)
    coordinator.on_dose_assessed("acid", {**event, "result": "reversed"})
    coordinator.on_dose_assessed("acid", {**event, "result": "inconclusive"})
    assert coordinator.learning.acid.samples == []


async def test_rain_and_bathers_weigh_a_dose_down(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    _, coordinator = await _setup(hass, freezer)
    learning = coordinator.learning
    at = START + timedelta(hours=2)
    learning.last_rain = at - timedelta(minutes=20)
    coordinator.on_dose_assessed("acid", _dose_event(at, 0.8))
    assert learning.acid.samples[0]["weight"] == 0.4
    # The rain of yesterday no longer counts; today there are bathers.
    learning.last_bathers = at + timedelta(days=1) - timedelta(minutes=20)
    coordinator.on_dose_assessed("acid", _dose_event(at + timedelta(days=1), 0.8))
    assert learning.acid.samples[1]["weight"] == 0.4
    # Both at once.
    learning.last_rain = learning.last_bathers = at + timedelta(days=2)
    coordinator.on_dose_assessed("acid", _dose_event(at + timedelta(days=2), 0.8))
    assert learning.acid.samples[2]["weight"] == pytest.approx(0.16)


async def test_learning_off_learns_nothing(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    _, coordinator = await _setup(hass, freezer, mode="off")
    coordinator.on_dose_assessed("acid", _dose_event(START + timedelta(hours=2), 0.8))
    assert coordinator.learning.acid.samples == []
    assert _sensor(hass, "acid_response").attributes["reason"] == "learning_off"


async def test_a_falling_alkalinity_is_followed(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    _, coordinator = await _setup(hass, freezer)
    # Acid eats the alkalinity: over six weeks the same dose does 40 % more.
    at = START
    for day in range(42):
        at = START + timedelta(days=day, hours=2)
        coordinator.on_dose_assessed("acid", _dose_event(at, 0.7 + 0.3 * day / 41))
    learned = coordinator.learning.acid.learned(at)
    # Close to what the pool does now, not to the average of the six weeks.
    assert learned == pytest.approx(1.0, abs=0.1)
    assert learned > 0.9


async def test_a_sudden_jump_warns_once_with_its_possible_causes(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    notifications = async_mock_service(hass, "notify", "phone")
    _, coordinator = await _setup(hass, freezer)
    for day in range(6):
        at = START + timedelta(days=day, hours=2)
        coordinator.on_dose_assessed("acid", _dose_event(at, 1.0))
    # One weak dose is not a change...
    for day in (6, 7):
        at = START + timedelta(days=day, hours=2)
        coordinator.on_dose_assessed("acid", _dose_event(at, 0.5))
        await hass.async_block_till_done()
        assert notifications == []
    # ...three in a row are.
    for day in (8, 9):
        at = START + timedelta(days=day, hours=2)
        coordinator.on_dose_assessed("acid", _dose_event(at, 0.5))
    await hass.async_block_till_done()
    assert len(notifications) == 1
    assert "dose ratio changed suddenly" in notifications[0].data["title"]
    message = notifications[0].data["message"]
    assert "% less than the ones before" in message
    assert "A new bottle of another product?" in message
    assert "suction or the priming?" in message
    assert "Has the alkalinity changed?" in message
    freezer.move_to(at + timedelta(minutes=1))
    await run(hass, freezer, 1, ph=7.5, orp=700)
    assert _sensor(hass, "acid_response").attributes["sudden_change"] is True


async def test_a_new_bottle_lowers_the_confidence_but_keeps_what_was_learned(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    _, coordinator = await _setup(hass, freezer)
    at = await _learn(hass, freezer, coordinator, 0.8)
    learning = coordinator.learning
    assert learning.acid.confidence(at) == "high"
    before = learning.acid.learned(at)
    await hass.services.async_call(
        "button",
        "press",
        {"entity_id": "button.poolwise_acid_new_bottle"},
        blocking=True,
    )
    assert len(learning.acid.samples) == 12
    assert learning.acid.learned(at) == pytest.approx(before)
    assert learning.acid.confidence(at) == "medium"


async def test_reset_learning_forgets_the_ratio(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    _, coordinator = await _setup(hass, freezer)
    await _learn(hass, freezer, coordinator, 0.8)
    coordinator.learning.drift.add(START, 0.1)
    await hass.services.async_call(
        "button",
        "press",
        {"entity_id": "button.poolwise_reset_learning"},
        blocking=True,
    )
    learning = coordinator.learning
    assert learning.acid.samples == [] and learning.drift.samples == []
    sensor = _sensor(hass, "acid_response")
    assert sensor.state == "unknown"
    assert sensor.attributes["ml_per_tenth"] is None
    assert sensor.attributes["confidence"] is None


async def test_what_was_learned_survives_a_restart(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    entry, coordinator = await _setup(hass, freezer)
    at = await _learn(hass, freezer, coordinator, 0.8)
    learned = coordinator.learning.acid.learned(at)
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    restored = entry.runtime_data.learning
    assert len(restored.acid.samples) == 12
    assert restored.acid.learned(at) == pytest.approx(learned)


# --- using it ------------------------------------------------------------------
async def test_the_learned_ratio_wins_over_the_label_once_it_is_trusted(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    _, coordinator = await _setup(hass, freezer, mode="active")
    await run(hass, freezer, 20, ph=7.8, orp=700)
    by_label = float(_sensor(hass, "acid_suggested_dose").state)
    assert _sensor(hass, "acid_suggested_dose").attributes["ratio"] == "configured"

    # A couple of doses are not enough to leave the label.
    for day in range(2):
        at = START + timedelta(days=day, hours=2)
        coordinator.on_dose_assessed("acid", _dose_event(at, 0.8))
    await run(hass, freezer, 1, ph=7.8, orp=700)
    assert _sensor(hass, "acid_suggested_dose").attributes["ratio"] == "configured"
    assert _sensor(hass, "acid_response").attributes["reason"] == "low_confidence"

    await _learn(hass, freezer, coordinator, 0.8)
    await run(hass, freezer, 20, ph=7.8, orp=700)
    suggested = _sensor(hass, "acid_suggested_dose")
    assert suggested.attributes["ratio"] == "learned"
    # A little short of 1 / 0.8: the label still counts as one more sample.
    assert float(suggested.state) == pytest.approx(by_label / 0.8, rel=0.07)
    assert float(suggested.state) > 1.15 * by_label
    response = _sensor(hass, "acid_response")
    assert response.attributes["in_use"] == "learned"
    assert response.attributes["reason"] == "learned"


async def test_a_ratio_too_far_from_the_configured_is_not_used_until_accepted(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    entry, coordinator = await _setup(hass, freezer, mode="active")
    await run(hass, freezer, 20, ph=7.8, orp=700)
    by_label = float(_sensor(hass, "acid_suggested_dose").state)
    # The pool needs twice the product the label says: +100 %, beyond ±50 %.
    await _learn(hass, freezer, coordinator, 0.5, doses=20)
    await run(hass, freezer, 20, ph=7.8, orp=700)

    response = _sensor(hass, "acid_response")
    assert response.attributes["confidence"] == "high"
    assert response.attributes["deviation_percent"] > 50
    assert response.attributes["in_use"] == "configured"
    assert response.attributes["reason"] == "too_far_from_configured"
    suggested = _sensor(hass, "acid_suggested_dose")
    assert suggested.attributes["ratio"] == "configured"
    assert float(suggested.state) == by_label

    # The user is told, and decides.
    issue_id = f"{ISSUE_LEARNED_RATIO}_acid_{entry.entry_id}"
    issue = ir.async_get(hass).async_get_issue(DOMAIN, issue_id)
    assert issue is not None and issue.is_fixable
    assert issue.translation_placeholders["limit"] == "50"
    assert issue.translation_placeholders["percent"].startswith("+")
    flow = await async_create_fix_flow(hass, issue_id, issue.data)
    flow.hass = hass
    result = await flow.async_step_init()
    assert result["step_id"] == "choose"
    result = await flow.async_step_choose({"action": "accept"})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()

    # Accepted: it is the configured ratio now, written in the options.
    factor = entry.options[CONF_ACID_DOSE_FACTOR]
    assert factor == pytest.approx(0.5, abs=0.08)
    await run(hass, freezer, 20, ph=7.8, orp=700)
    # (With learning active it goes on from there towards the 0.5.)
    accepted = float(_sensor(hass, "acid_suggested_dose").state)
    assert by_label / factor * 0.98 <= accepted <= by_label / 0.5 * 1.02
    assert ir.async_get(hass).async_get_issue(DOMAIN, issue_id) is None
    response = _sensor(hass, "acid_response")
    assert abs(response.attributes["deviation_percent"]) < 10


async def test_an_ignored_ratio_does_not_ask_again(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    entry, coordinator = await _setup(hass, freezer, mode="active")
    await _learn(hass, freezer, coordinator, 0.5, doses=20)
    issue_id = f"{ISSUE_LEARNED_RATIO}_acid_{entry.entry_id}"
    issue = ir.async_get(hass).async_get_issue(DOMAIN, issue_id)
    flow = await async_create_fix_flow(hass, issue_id, issue.data)
    flow.hass = hass
    await flow.async_step_init()
    await flow.async_step_choose({"action": "ignore"})
    await run(hass, freezer, 2, ph=7.5, orp=700)
    assert ir.async_get(hass).async_get_issue(DOMAIN, issue_id) is None
    assert entry.options[CONF_ACID_DOSE_FACTOR] == 1.0
    assert _sensor(hass, "acid_response").attributes["in_use"] == "configured"


async def test_the_accept_button_asks_twice_and_writes_the_options(
    hass: HomeAssistant,
    freezer: FrozenDateTimeFactory,
    caplog: pytest.LogCaptureFixture,
) -> None:
    entry, coordinator = await _setup(hass, freezer)
    press = {"entity_id": "button.poolwise_acid_accept_ratio"}

    # Nothing learned: nothing to accept.
    with pytest.raises(ServiceValidationError) as error:
        await hass.services.async_call("button", "press", press, blocking=True)
    assert error.value.translation_key == "accept_ratio_nothing"

    await _learn(hass, freezer, coordinator, 0.8)
    # The first press says what it would do and changes nothing.
    with pytest.raises(ServiceValidationError) as error:
        await hass.services.async_call("button", "press", press, blocking=True)
    assert error.value.translation_key == "accept_ratio_confirm"
    # About a fifth more product per correction.
    assert 15 < float(error.value.translation_placeholders["percent"]) < 25
    assert entry.options[CONF_ACID_DOSE_FACTOR] == 1.0

    # A second press much later is a first press again.
    freezer.tick(timedelta(minutes=5))
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call("button", "press", press, blocking=True)
    assert entry.options[CONF_ACID_DOSE_FACTOR] == 1.0

    await hass.services.async_call("button", "press", press, blocking=True)
    await hass.async_block_till_done()
    factor = entry.options[CONF_ACID_DOSE_FACTOR]
    assert factor == pytest.approx(0.8, abs=0.05)
    assert "Learned acid dose ratio accepted" in caplog.text
    # The entry reloaded with it: the product in use carries the factor.
    assert entry.runtime_data.acid_product.factor == factor
    assert entry.runtime_data.learning.acid.prior == factor


# --- the automatic loop ----------------------------------------------------------
async def _first_dose(
    hass: HomeAssistant,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
    options: dict[str, Any],
    ph: float = 7.6,
) -> float:
    freezer.move_to(START)
    set_sources(hass, pump="on", ph=str(ph), water="25.0")
    await setup_entry(hass, _entry(options))
    await set_mode(hass, "acid", "auto")
    await run(hass, freezer, 16, ph=ph, orp=700)
    return float(doser.doses()[-1][1]["my_volume"])


async def test_each_automatic_correction_gives_a_fraction_of_the_dose(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, doser: FakeDoser
) -> None:
    # 8 m3 from 7.6 to 7.4 take 260 mL of the reducer: 60 % of it goes now.
    whole = dose_for(REDUCER, 8.0, 7.6, 7.4, 100.0, 25.0)
    assert whole == pytest.approx(260, abs=1)
    dose = await _first_dose(hass, freezer, doser, {CONF_POOL_VOLUME: 8.0})
    assert dose == round(0.6 * whole)


async def test_the_fraction_is_configurable_and_the_maximum_dose_holds(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, doser: FakeDoser
) -> None:
    options = {CONF_DOSE_FRACTION: 100.0, CONF_ACID_MAX_DOSE: 200.0}
    dose = await _first_dose(hass, freezer, doser, {**options, CONF_POOL_VOLUME: 8.0})
    assert dose == 200  # 260 mL worked out, 200 mL allowed


async def test_an_automatic_dose_stays_clear_of_the_low_band(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, doser: FakeDoser
) -> None:
    # The band ends just below the setpoint and the whole dose is asked for:
    # with a ratio that is only known within 30 %, the dose that would reach
    # the edge of the band is cut by that margin.
    options = {
        CONF_DOSE_FRACTION: 100.0,
        CONF_PH_BAND_LOW: 7.38,
        CONF_POOL_VOLUME: 8.0,
    }
    to_setpoint = dose_for(REDUCER, 8.0, 7.6, 7.4, 100.0, 25.0)
    to_band = dose_for(REDUCER, 8.0, 7.6, 7.38, 100.0, 25.0)
    dose = await _first_dose(hass, freezer, doser, options)
    assert dose == round(to_band / 1.3)
    assert dose < to_setpoint


# --- chlorine --------------------------------------------------------------------
def _chlorine_event(at: datetime, change: float = 12.0) -> dict[str, Any]:
    return {
        "result": "effective",
        "before": 640.0,
        "after": 640.0 + change,
        "change": change,
        "volume_ml": 150.0,
        "temperature": 25.0,
        "started_at": (at - timedelta(hours=1)).isoformat(),
        "at": at.isoformat(),
        "factor": 1.0,
    }


async def test_chlorine_learns_orp_per_ml_without_free_chlorine_readings(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    _, coordinator = await _setup(hass, freezer)
    at = START
    for day in range(8):
        at = START + timedelta(days=day, hours=2)
        coordinator.on_dose_assessed("chlorine", _chlorine_event(at))
    freezer.move_to(at + timedelta(minutes=1))
    await run(hass, freezer, 20, ph=7.4, orp=700)
    sensor = _sensor(hass, "chlorine_response")
    # 12 mV per 150 mL: 8 mV per 100 mL, 125 mL per 10 mV at pH 7.4.
    assert float(sensor.state) == pytest.approx(8.0)
    assert sensor.attributes["ml_per_10mv"] == 125
    assert sensor.attributes["confidence"] == "high"
    assert sensor.attributes["samples"] == 8
    # Nothing tells how many ppm that is: only what the label says.
    assert sensor.attributes["ppm_per_100ml"] is None
    assert sensor.attributes["ppm_samples"] == 0
    assert sensor.attributes["configured_ppm_per_100ml"] == pytest.approx(
        0.363, abs=0.002
    )


async def test_the_same_chlorine_does_less_orp_at_a_high_ph(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    _, coordinator = await _setup(hass, freezer)
    at = START + timedelta(hours=2)
    for _ in range(3):
        coordinator.on_dose_assessed("chlorine", _chlorine_event(at))
    freezer.move_to(at + timedelta(minutes=1))
    await run(hass, freezer, 20, ph=7.8, orp=700)
    sensor = _sensor(hass, "chlorine_response")
    assert sensor.attributes["at_ph"] == 7.8
    assert sensor.attributes["ml_per_10mv"] > 170


async def test_chlorine_learns_ppm_per_ml_from_free_chlorine_readings(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    entry, coordinator = await _setup(hass, freezer, mode="active")
    # By the label 300 mL add 1.09 ppm to 43 m3; here they add 0.87 (80 %).
    for day in range(10):
        freezer.move_to(START + timedelta(days=day, hours=1))
        await hass.services.async_call(
            DOMAIN, "reference_reading", {"free_chlorine": 0.5}, blocking=True
        )
        _chlorine_dosed(coordinator, START + timedelta(days=day, hours=2), 300.0)
        freezer.move_to(START + timedelta(days=day, hours=3))
        await hass.services.async_call(
            DOMAIN, "reference_reading", {"free_chlorine": 1.37}, blocking=True
        )
    await hass.async_block_till_done()
    learning = coordinator.learning
    assert len(learning.chlorine_ppm.samples) == 10
    await run(hass, freezer, 1, ph=7.4, orp=700)
    sensor = _sensor(hass, "chlorine_response")
    assert sensor.attributes["ppm_samples"] == 10
    assert sensor.attributes["ppm_confidence"] == "high"
    assert sensor.attributes["ppm_per_100ml"] == pytest.approx(0.363 * 0.8, rel=0.05)
    assert sensor.attributes["in_use"] == "learned"

    # And the suggested chlorine dose goes by it: a quarter more product.
    await hass.services.async_call(
        DOMAIN, "reference_reading", {"free_chlorine": 0.5}, blocking=True
    )
    await hass.async_block_till_done()
    suggested = _sensor(hass, "chlorine_suggested_dose")
    assert suggested.attributes["ratio"] == "learned"
    assert float(suggested.state) == pytest.approx(413 / 0.8, rel=0.05)

    # It can be accepted like the one of the acid.
    press = {"entity_id": "button.poolwise_chlorine_accept_ratio"}
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call("button", "press", press, blocking=True)
    await hass.services.async_call("button", "press", press, blocking=True)
    await hass.async_block_till_done()
    assert entry.options[CONF_CHLORINE_DOSE_FACTOR] == pytest.approx(0.8, abs=0.04)


async def test_free_chlorine_readings_far_apart_or_with_no_dose_teach_nothing(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    _, coordinator = await _setup(hass, freezer)
    learning = coordinator.learning

    async def _reading(at: datetime, value: float) -> None:
        freezer.move_to(at)
        await hass.services.async_call(
            DOMAIN, "reference_reading", {"free_chlorine": value}, blocking=True
        )

    # No chlorine dosed between the two.
    await _reading(START + timedelta(hours=1), 0.5)
    await _reading(START + timedelta(hours=3), 1.2)
    # A day apart: what the sun burnt in between is not known.
    _chlorine_dosed(coordinator, START + timedelta(hours=5), 300.0)
    await _reading(START + timedelta(hours=30), 1.4)
    assert learning.chlorine_ppm.samples == []
