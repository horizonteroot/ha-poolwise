"""The alkalinity increaser: a product of its own, its estimate and its advice."""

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
    CONF_ALKALINITY_INCREASER_DOSE,
    CONF_NOTIFY_SERVICE,
    CONF_PH_INCREASER_TYPE,
    CONF_POOL_VOLUME,
    DEFAULT_PARAMETERS,
    DOMAIN,
    STORAGE_MINOR_VERSION,
    STORAGE_VERSION,
)

from .conftest import checked, run, seen_low, set_sources, setup_entry

START = datetime(2026, 12, 27, 9, 0, tzinfo=UTC)
TODO = "todo.poolwise_tasks"
REFERENCE = "number.poolwise_reference_total_alkalinity"


@pytest.fixture
def entry_options(entry_options: dict[str, Any]) -> dict[str, Any]:
    """A pool of 43.7 m3 and an increaser of 200 g per 10 m3 for +10 ppm."""
    return {
        **entry_options,
        CONF_NOTIFY_SERVICE: "notify.phone",
        CONF_POOL_VOLUME: 43.7,
        CONF_ALKALINITY_INCREASER_DOSE: 200,
    }


def _sensor(hass: HomeAssistant, key: str) -> Any:
    state = hass.states.get(f"sensor.poolwise_{key}")
    assert state is not None, key
    return state


def _tasks(hass: HomeAssistant) -> dict[str, dict[str, Any]]:
    return {
        task["kind"]: task for task in _sensor(hass, "open_tasks").attributes["tasks"]
    }


def _kinds(hass: HomeAssistant) -> list[str]:
    suggestions = _sensor(hass, "manual_suggestion").attributes["suggestions"]
    return [suggestion["kind"] for suggestion in suggestions]


def _entry_of(hass: HomeAssistant, kind: str) -> dict[str, Any]:
    suggestions = _sensor(hass, "manual_suggestion").attributes["suggestions"]
    return next(s for s in suggestions if s["kind"] == kind)


def _about(notifications: list[ServiceCall], word: str) -> list[ServiceCall]:
    return [
        call
        for call in notifications
        if word in call.data["message"] or word in call.data["title"]
    ]


async def _call(hass: HomeAssistant, service: str, **data: Any) -> None:
    await hass.services.async_call(DOMAIN, service, data, blocking=True)
    await hass.async_block_till_done()


async def _start(
    hass: HomeAssistant,
    entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    *,
    ph: float = 7.4,
    pump: str = "on",
) -> list[ServiceCall]:
    """A pool whose pH probe can be trusted, with the pump running."""
    freezer.move_to(START)
    notifications = async_mock_service(hass, "notify", "phone")
    set_sources(hass, pump=pump, ph=str(ph))
    await setup_entry(hass, entry)
    checked(entry)
    # Seen at this pH the day before too: a pH increaser asks for two days.
    seen_low(entry, ph)
    await run(hass, freezer, 20, ph=ph)
    return notifications


# --- 1. a product of its own ----------------------------------------------


async def test_logged_now_and_afterwards(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    """Grams, with the time it was added and the ppm it is worth."""
    await _start(hass, mock_entry, freezer)
    care = mock_entry.runtime_data.care
    await _call(hass, "log_manual_dose", product="alkalinity_increaser", amount=1300)
    # 1300 g at 200 g per 10 m3 for +10 ppm in 43.7 m3: 14.9 ppm.
    assert care.last_manual == {
        "product": "alkalinity_increaser",
        "amount": 1300.0,
        "unit": "g",
        "at": dt_util.utcnow().isoformat(),
        "ppm": 14.9,
    }
    earlier = dt_util.utcnow() - timedelta(hours=3)
    await _call(
        hass,
        "log_manual_dose",
        product="alkalinity_increaser",
        amount=500,
        time=earlier.isoformat(),
    )
    assert care.last_manual["at"] == earlier.isoformat()
    assert care.last_manual["amount"] == 500.0
    assert care.last_manual["ppm"] == 5.7
    assert [entry["grams"] for entry in care.alkalinity_added] == [500.0, 1300.0]
    # The last batch is still the one of now: an older one does not move it.
    assert care.logged_at("alkalinity_increaser") == dt_util.utcnow()


async def test_a_time_in_the_future_is_refused(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    await _start(hass, mock_entry, freezer)
    later = dt_util.utcnow() + timedelta(hours=1)
    with pytest.raises(Exception, match="future"):
        await _call(
            hass,
            "log_manual_dose",
            product="alkalinity_increaser",
            amount=500,
            time=later.isoformat(),
        )
    assert mock_entry.runtime_data.care.alkalinity_added == []


async def test_it_costs_by_the_kilogram(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    await _start(hass, mock_entry, freezer)
    await hass.services.async_call(
        "number",
        "set_value",
        {"entity_id": "number.poolwise_alkalinity_increaser_price", "value": 10},
        blocking=True,
    )
    await hass.async_block_till_done()
    package = hass.states.get("number.poolwise_alkalinity_increaser_package")
    assert float(package.state) == 5.0
    assert package.attributes["unit_of_measurement"] == "kg"
    price = hass.states.get("number.poolwise_alkalinity_increaser_price")
    assert price.attributes["unit_price"] == 2.0
    assert price.attributes["unit"] == "kg"
    await _call(hass, "log_manual_dose", product="alkalinity_increaser", amount=1300)
    today = _sensor(hass, "cost_today")
    assert today.attributes["amounts"]["alkalinity_increaser"] == 1300.0
    assert today.attributes["products"]["alkalinity_increaser"] == pytest.approx(2.6)


async def test_it_lives_next_to_the_ph_increaser(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    """Two products: neither is counted as the other."""
    await _start(hass, mock_entry, freezer)
    coordinator = mock_entry.runtime_data
    assert coordinator.options[CONF_PH_INCREASER_TYPE] == "sodium_carbonate"
    await _call(hass, "log_manual_dose", product="ph_increaser", amount=400)
    await _call(hass, "log_manual_dose", product="alkalinity_increaser", amount=1300)
    amounts = _sensor(hass, "cost_today").attributes["amounts"]
    assert amounts["ph_increaser"] == 400.0
    assert amounts["alkalinity_increaser"] == 1300.0
    care = coordinator.care
    assert care.logged_at("ph_increaser") is not None
    assert care.logged_at("alkalinity_increaser") is not None
    assert [entry["grams"] for entry in care.alkalinity_added] == [1300.0]
    assert care.last_manual["product"] == "alkalinity_increaser"
    assert coordinator.options[CONF_PH_INCREASER_TYPE] == "sodium_carbonate"


async def test_the_data_of_the_version_before_loads(
    hass: HomeAssistant,
    hass_storage: dict[str, Any],
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    """Saved without anything of the alkalinity increaser."""
    freezer.move_to(START)
    logged = (START - timedelta(days=2)).isoformat()
    hass_storage[f"{DOMAIN}.{mock_entry.entry_id}"] = {
        "version": STORAGE_VERSION,
        "minor_version": STORAGE_MINOR_VERSION,
        "key": f"{DOMAIN}.{mock_entry.entry_id}",
        "data": {
            "care": {
                "cya_added": 3.5,
                "manual_logged": {"ph_increaser": logged},
                "last_manual": {
                    "product": "ph_increaser",
                    "amount": 790.0,
                    "unit": "g",
                    "at": logged,
                },
            },
            "probes": {
                "references": {
                    "total_alkalinity": {
                        "value": 70.0,
                        "at": (START - timedelta(days=1)).isoformat(),
                        "source": "kit",
                    }
                }
            },
        },
    }
    set_sources(hass, pump="on", ph="7.4")
    await setup_entry(hass, mock_entry)
    await run(hass, freezer, 5, ph=7.4)
    coordinator = mock_entry.runtime_data
    care = coordinator.care
    assert care.alkalinity_added == []
    assert care.cya_added == 3.5
    assert care.last_manual["amount"] == 790.0
    assert coordinator.mixing.until is None
    alkalinity = _sensor(hass, "total_alkalinity")
    assert float(alkalinity.state) == 70.0
    assert alkalinity.attributes["source"] == "measured"
    prices = (
        "number.poolwise_alkalinity_increaser_price",
        "number.poolwise_alkalinity_increaser_package",
    )
    assert all(hass.states.get(entity_id) is not None for entity_id in prices)


# --- 2. the estimate ------------------------------------------------------


async def test_the_estimate_adds_what_came_after_the_test(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    """70 ppm and 1300 g: about 85, and said to be an estimate."""
    await _start(hass, mock_entry, freezer)
    await _call(hass, "log_water_test", total_alkalinity=70)
    tested = dt_util.utcnow().isoformat()
    alkalinity = _sensor(hass, "total_alkalinity")
    assert float(alkalinity.state) == 70.0
    assert alkalinity.attributes["source"] == "measured"
    assert alkalinity.attributes["estimated"] is False

    await run(hass, freezer, 5, ph=7.4)
    await _call(hass, "log_manual_dose", product="alkalinity_increaser", amount=1300)
    alkalinity = _sensor(hass, "total_alkalinity")
    assert float(alkalinity.state) == pytest.approx(84.9)
    assert round(float(alkalinity.state)) == 85
    assert alkalinity.attributes["source"] == "estimated"
    assert alkalinity.attributes["estimated"] is True
    assert alkalinity.attributes["measured"] == 70.0
    assert alkalinity.attributes["measured_at"] == tested
    assert alkalinity.attributes["added_ppm"] == 14.9
    assert alkalinity.attributes["added_grams"] == 1300.0
    # What was measured is never overwritten by the estimate.
    reference = hass.states.get(REFERENCE)
    assert float(reference.state) == 70.0
    assert reference.attributes["measured_at"] == tested
    references = mock_entry.runtime_data.probes.references
    assert references["total_alkalinity"]["value"] == 70.0

    # The Langelier index and the suggested acid work with it, and say so.
    balance = _sensor(hass, "langelier_index").attributes
    assert balance["total_alkalinity"] == 84.9
    assert balance["total_alkalinity_estimated"] is True
    assert balance["total_alkalinity_measured"] == 70.0
    acid = _sensor(hass, "acid_suggested_dose").attributes
    assert acid["total_alkalinity"] == 84.9
    assert acid["total_alkalinity_estimated"] is True
    assert acid["total_alkalinity_measured"] == 70.0
    assert acid["total_alkalinity_assumed"] is False


async def test_logged_with_a_time_before_the_test_it_is_not_added(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    await _start(hass, mock_entry, freezer)
    await _call(hass, "log_water_test", total_alkalinity=70)
    await run(hass, freezer, 5, ph=7.4)
    before = dt_util.utcnow() - timedelta(hours=2)
    await _call(
        hass,
        "log_manual_dose",
        product="alkalinity_increaser",
        amount=1300,
        time=before.isoformat(),
    )
    alkalinity = _sensor(hass, "total_alkalinity")
    assert float(alkalinity.state) == 70.0
    assert alkalinity.attributes["source"] == "measured"
    assert alkalinity.attributes["added_ppm"] == 0.0
    assert (
        _sensor(hass, "acid_suggested_dose").attributes["total_alkalinity_estimated"]
        is False
    )


async def test_a_new_test_starts_the_estimate_again(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    await _start(hass, mock_entry, freezer)
    await _call(hass, "log_water_test", total_alkalinity=70)
    await run(hass, freezer, 5, ph=7.4)
    await _call(hass, "log_manual_dose", product="alkalinity_increaser", amount=1300)
    assert _sensor(hass, "total_alkalinity").attributes["source"] == "estimated"
    await run(hass, freezer, 5, ph=7.4)
    await hass.services.async_call(
        "number", "set_value", {"entity_id": REFERENCE, "value": 88}, blocking=True
    )
    await hass.async_block_till_done()
    alkalinity = _sensor(hass, "total_alkalinity")
    assert float(alkalinity.state) == 88.0
    assert alkalinity.attributes["source"] == "measured"
    assert alkalinity.attributes["added_ppm"] == 0.0
    assert mock_entry.runtime_data.care.alkalinity_added == []


async def test_nothing_is_learned_from_an_estimated_alkalinity(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    """Neither the volume nor the response of the acid."""
    await _start(hass, mock_entry, freezer)
    coordinator = mock_entry.runtime_data
    await _call(hass, "log_water_test", total_alkalinity=70)
    await run(hass, freezer, 5, ph=7.4)

    def event() -> dict[str, Any]:
        now = dt_util.utcnow()
        return {
            "result": "effective",
            "before": 7.7,
            "after": 7.6,
            "change": 0.1,
            "volume_ml": 200.0,
            "temperature": 24.0,
            "at": now.isoformat(),
            "started_at": (now - timedelta(minutes=50)).isoformat(),
        }

    learning = coordinator.learning
    await _call(hass, "log_manual_dose", product="alkalinity_increaser", amount=1300)
    volumes = len(coordinator.learned_volume.samples)
    ratios = len(learning.acid.samples)
    coordinator.on_dose_assessed("acid", event())
    assert len(coordinator.learned_volume.samples) == volumes
    assert len(learning.acid.samples) == ratios
    # The dose PoolWise gives by itself still works with what was measured.
    assert learning._water()[0] == 70.0

    # A measured alkalinity after the increaser: it learns again.
    await run(hass, freezer, 5, ph=7.4)
    await _call(hass, "log_water_test", total_alkalinity=85)
    coordinator.on_dose_assessed("acid", event())
    assert len(coordinator.learned_volume.samples) == volumes + 1
    assert len(learning.acid.samples) == ratios + 1


# --- 3. what it does to the pH --------------------------------------------


async def test_no_ph_increaser_right_after_it(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    doser: Any,
) -> None:
    """pH 7.0: the carbonate is not suggested until the wait is over."""
    await _start(hass, mock_entry, freezer, ph=7.0)
    await _call(hass, "log_water_test", total_alkalinity=90)
    await run(hass, freezer, 5, ph=7.0)
    assert "ph_up" in _kinds(hass)
    care = mock_entry.runtime_data.care
    before = dt_util.utcnow()

    await run(hass, freezer, 1, ph=7.0)
    await _call(hass, "log_manual_dose", product="alkalinity_increaser", amount=1300)
    await run(hass, freezer, 5, ph=7.0)
    assert "ph_up" not in _kinds(hass)
    assert "raise_ph" not in _tasks(hass)
    # The water is no longer the one a pH test of before measured.
    assert care.added_since("ph", before) is True
    assert care.added_since("orp", before) is False
    # Nothing is dosed because of it.
    assert doser.calls == []

    # Not the same day, whatever the probe reads: it raises the pH too, and
    # only what is measured a day later counts.
    await run(hass, freezer, 4 * 60 + 10, ph=7.0)
    assert "ph_up" not in _kinds(hass)
    freezer.move_to(dt_util.utcnow() + timedelta(hours=15))
    await run(hass, freezer, 20, ph=7.0)
    assert "ph_up" not in _kinds(hass)
    # A day after the batch a test of the pH says it is still low.
    freezer.move_to(dt_util.utcnow() + timedelta(hours=5))
    await run(hass, freezer, 20, ph=7.0)
    await _call(hass, "log_water_test", ph=7.0)
    await run(hass, freezer, 5, ph=7.0)
    assert "ph_up" in _kinds(hass)
    assert doser.calls == []


async def test_the_offset_samples_of_the_ph_are_dropped(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    """As after a pH increaser: the pH moved for another reason."""
    await _start(hass, mock_entry, freezer)
    offsets = mock_entry.runtime_data.flow_offset
    await _call(hass, "log_manual_dose", product="alkalinity_increaser", amount=1300)
    logged = dt_util.utcnow()
    await run(hass, freezer, 2, ph=7.4)
    assert offsets._dose_marks["ph"] == logged
    assert offsets._dose_marks.get("orp") != logged


# --- 4. the suggestion ----------------------------------------------------


async def test_low_alkalinity_suggests_one_batch(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    """70 ppm: 15 ppm at a time, 1310 g at 200 g per 10 m3."""
    notifications = await _start(hass, mock_entry, freezer)
    await _call(hass, "log_water_test", total_alkalinity=70)
    await run(hass, freezer, 5, ph=7.4)
    suggestion = _sensor(hass, "manual_suggestion")
    assert suggestion.state == "alkalinity_up"
    entry = _entry_of(hass, "alkalinity_up")
    assert entry["product"] == "alkalinity_increaser"
    assert entry["amount"] == 1310.0
    assert entry["unit"] == "g"
    assert entry["rise_ppm"] == pytest.approx(15.0, abs=0.1)
    assert "Low total alkalinity: 70 ppm" in entry["text"]
    assert "Add 1310 g of alkalinity increaser" in entry["text"]
    steps = entry["steps"]
    assert steps[0] == "Dissolve the 1310 g in a bucket of pool water."
    assert "in front of the return jets, never into the skimmer" in steps[1]
    assert "With the pump running" in steps[1]
    assert "Do not mix it with the acid or the chlorine" in steps[2]
    assert "30 minutes" in steps[2]
    assert "another point" in steps[2]
    assert "measure the alkalinity again after 24 hours" in steps[3]
    assert _sensor(hass, "total_alkalinity").attributes["suggested_grams"] == 1310.0

    task = _tasks(hass)["raise_alkalinity"]
    assert task["title"] == "Raise the alkalinity: 1310 g of increaser"
    assert task["amount"] == 1310.0
    assert task["unit"] == "g"
    assert "never into the skimmer" in task["description"]

    # One notice, however long it stands.
    await run(hass, freezer, 90, ph=7.4)
    assert len(_about(notifications, "alkalinity")) == 1
    assert "1310 g" in _about(notifications, "alkalinity")[0].data["message"]


async def test_the_task_marked_as_done_logs_the_batch(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    """And once it is logged the suggestion is gone."""
    await _start(hass, mock_entry, freezer)
    await _call(hass, "log_water_test", total_alkalinity=70)
    await run(hass, freezer, 5, ph=7.4)
    task = _tasks(hass)["raise_alkalinity"]
    await hass.services.async_call(
        "todo",
        "update_item",
        {"entity_id": TODO, "item": task["uid"], "status": "completed"},
        blocking=True,
    )
    await hass.async_block_till_done()
    care = mock_entry.runtime_data.care
    assert care.last_manual["product"] == "alkalinity_increaser"
    assert care.last_manual["amount"] == 1310.0
    await run(hass, freezer, 5, ph=7.4)
    assert _sensor(hass, "manual_suggestion").state == "none"
    assert "raise_alkalinity" not in _tasks(hass)
    alkalinity = _sensor(hass, "total_alkalinity")
    assert alkalinity.attributes["state"] == "waiting"
    assert alkalinity.attributes["source"] == "estimated"


async def test_without_a_test_it_asks_to_measure(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    """A task for everybody, never an amount, and no notice for it."""
    notifications = await _start(hass, mock_entry, freezer)
    await run(hass, freezer, 90, ph=7.4)
    task = _tasks(hass)["measure_alkalinity"]
    assert task["title"] == "Measure the total alkalinity"
    assert task["amount"] is None
    assert "there is no test" in task["description"]
    assert _sensor(hass, "manual_suggestion").state == "none"
    assert _kinds(hass) == []
    alkalinity = _sensor(hass, "total_alkalinity")
    assert alkalinity.state == "unknown"
    assert alkalinity.attributes["state"] == "measure"
    assert alkalinity.attributes["reason"] == "no_test"
    assert alkalinity.attributes["suggested_grams"] is None
    assert _about(notifications, "alkalinity") == []


async def test_an_old_test_asks_to_measure_and_tells_who_logged_one(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    """30 days by default. One notice, and only for who has logged before."""
    notifications = await _start(hass, mock_entry, freezer)
    references = mock_entry.runtime_data.probes.references
    references["total_alkalinity"] = {
        "value": 70.0,
        "at": (dt_util.utcnow() - timedelta(days=31)).isoformat(),
        "source": "kit",
    }
    # The rest of the water was tested this week: only the alkalinity is old.
    references["calcium_hardness"] = {
        "value": 250.0,
        "at": (dt_util.utcnow() - timedelta(days=3)).isoformat(),
        "source": "kit",
    }
    await run(hass, freezer, 90, ph=7.4)
    assert _kinds(hass) == ["measure_alkalinity"]
    entry = _entry_of(hass, "measure_alkalinity")
    assert entry["amount"] is None
    assert "the last test is 31 days old" in entry["text"]
    assert "raise_alkalinity" not in _tasks(hass)
    assert "measure_alkalinity" in _tasks(hass)
    assert _sensor(hass, "total_alkalinity").attributes["reason"] == "test_old"
    assert len(_about(notifications, "alkalinity")) == 1

    # A test of 29 days still counts.
    references["total_alkalinity"]["at"] = (
        dt_util.utcnow() - timedelta(days=29)
    ).isoformat()
    await run(hass, freezer, 5, ph=7.4)
    assert _kinds(hass) == ["alkalinity_up"]


async def test_after_a_batch_only_a_test_a_day_later_counts(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    """The estimate is not enough, and neither is a test made too soon."""
    await _start(hass, mock_entry, freezer)
    await _call(hass, "log_water_test", total_alkalinity=60)
    await run(hass, freezer, 5, ph=7.4)
    assert _entry_of(hass, "alkalinity_up")["amount"] == 1310.0
    await _call(hass, "log_manual_dose", product="alkalinity_increaser", amount=1310)
    await run(hass, freezer, 5, ph=7.4)
    # Estimated at 75, still below the minimum: nothing is suggested.
    alkalinity = _sensor(hass, "total_alkalinity")
    assert float(alkalinity.state) == pytest.approx(75.0, abs=0.1)
    assert alkalinity.attributes["state"] == "waiting"
    assert alkalinity.attributes["retest_at"] is not None
    assert _kinds(hass) == []
    assert "measure_alkalinity" not in _tasks(hass)

    # A test two hours later is too soon to suggest from.
    await run(hass, freezer, 120, ph=7.4)
    await _call(hass, "log_water_test", total_alkalinity=72)
    await run(hass, freezer, 5, ph=7.4)
    alkalinity = _sensor(hass, "total_alkalinity")
    assert float(alkalinity.state) == 72.0
    assert alkalinity.attributes["source"] == "measured"
    assert alkalinity.attributes["state"] == "waiting"
    assert _kinds(hass) == []

    # A day after the batch a test is asked for.
    freezer.move_to(dt_util.utcnow() + timedelta(hours=22))
    await run(hass, freezer, 5, ph=7.4)
    alkalinity = _sensor(hass, "total_alkalinity")
    assert alkalinity.attributes["state"] == "measure"
    assert alkalinity.attributes["reason"] == "after_increaser"
    assert _kinds(hass) == ["measure_alkalinity"]
    assert "measure_alkalinity" in _tasks(hass)

    # And with it, the next batch.
    await _call(hass, "log_water_test", total_alkalinity=74)
    await run(hass, freezer, 5, ph=7.4)
    assert _kinds(hass) == ["alkalinity_up"]
    assert _entry_of(hass, "alkalinity_up")["amount"] == 1310.0
    assert "measure_alkalinity" not in _tasks(hass)


async def test_one_thing_at_a_time(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    """Both low: the alkalinity first, the pH increaser after the new test."""
    notifications = await _start(hass, mock_entry, freezer, ph=7.0)
    assert "ph_up" in _kinds(hass)
    await _call(hass, "log_water_test", total_alkalinity=70)
    await run(hass, freezer, 90, ph=7.0)
    assert _kinds(hass) == ["alkalinity_up"]
    assert "raise_ph" not in _tasks(hass)
    assert len(_about(notifications, "alkalinity increaser")) == 1

    await _call(hass, "log_manual_dose", product="alkalinity_increaser", amount=1310)
    # Past the wait after adding by hand, the pH still waits for the test.
    await run(hass, freezer, 5 * 60, ph=7.0)
    assert _kinds(hass) == []
    # The test of the day after: in range, and the pH increaser may come,
    # from a pH measured a day after the batch too.
    freezer.move_to(dt_util.utcnow() + timedelta(hours=20))
    await run(hass, freezer, 5, ph=7.0)
    checked(mock_entry)
    assert "ph_up" not in _kinds(hass)
    await _call(hass, "log_water_test", total_alkalinity=86)
    await run(hass, freezer, 5, ph=7.0)
    assert "ph_up" not in _kinds(hass)
    await _call(hass, "log_water_test", ph=7.0)
    await run(hass, freezer, 5, ph=7.0)
    assert _kinds(hass) == ["ph_up"]


async def test_a_very_low_ph_goes_first(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    """Below 6.8, from a probe that can be trusted."""
    await _start(hass, mock_entry, freezer, ph=6.7)
    await _call(hass, "log_water_test", total_alkalinity=70)
    await run(hass, freezer, 5, ph=6.7)
    assert _kinds(hass) == ["ph_up"]
    assert "raise_alkalinity" not in _tasks(hass)
    alkalinity = _sensor(hass, "total_alkalinity").attributes
    assert alkalinity["state"] == "low"
    assert alkalinity["held_by"] == "ph_first"
    assert alkalinity["suggested_grams"] is None

    # Back at 6.9 it is the turn of the alkalinity.
    await run(hass, freezer, 30, ph=6.9)
    assert _kinds(hass) == ["alkalinity_up"]
    assert _sensor(hass, "total_alkalinity").attributes["held_by"] is None


async def test_a_very_low_ph_from_the_kit_goes_first(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    await _start(hass, mock_entry, freezer, ph=6.75)
    await _call(hass, "log_water_test", total_alkalinity=70, ph=6.7)
    await run(hass, freezer, 5, ph=6.75)
    assert _kinds(hass) == ["ph_up"]
    assert _entry_of(hass, "ph_up")["ph"] == 6.7


async def test_a_decalibrated_probe_asks_to_measure(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    """Its 6.5 is no pH to put the pH first for, nor to rule it out."""
    await _start(hass, mock_entry, freezer, ph=6.5)
    coordinator = mock_entry.runtime_data
    await _call(hass, "log_water_test", total_alkalinity=70)
    # The kit said 7.3 a day and a half ago: the probe lost its calibration,
    # and that test is too old to stand in for it.
    await _call(hass, "log_water_test", ph=7.3)
    await run(hass, freezer, 2, ph=6.5)
    assert hass.states.get("binary_sensor.poolwise_ph_probe_decalibrated").state == "on"
    coordinator.probes.references["ph"]["at"] = (
        dt_util.utcnow() - timedelta(hours=36)
    ).isoformat()
    await run(hass, freezer, 5, ph=6.5)
    kinds = _kinds(hass)
    assert "alkalinity_up" not in kinds
    assert "ph_up" not in kinds
    assert kinds == ["measure"]
    assert _entry_of(hass, "measure")["probe"] == "ph"
    assert _entry_of(hass, "measure")["amount"] is None
    alkalinity = _sensor(hass, "total_alkalinity").attributes
    assert alkalinity["held_by"] == "ph_unknown"
    assert "raise_alkalinity" not in _tasks(hass)

    # A pH of the kit settles it: 7.1, the alkalinity goes first.
    await _call(hass, "log_water_test", ph=7.1)
    await run(hass, freezer, 5, ph=6.5)
    assert "alkalinity_up" in _kinds(hass)
    assert "ph_up" not in _kinds(hass)


async def test_above_the_maximum_it_only_says_so(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    """No acid is suggested to lower the alkalinity."""
    notifications = await _start(hass, mock_entry, freezer)
    await _call(hass, "log_water_test", total_alkalinity=140)
    await run(hass, freezer, 90, ph=7.4)
    assert _sensor(hass, "manual_suggestion").state == "none"
    assert _kinds(hass) == []
    assert _sensor(hass, "total_alkalinity").attributes["state"] == "high"
    tasks = _tasks(hass)
    assert "add_acid" not in tasks
    assert "raise_alkalinity" not in tasks
    assert _about(notifications, "alkalinity") == []


async def test_with_the_pump_stopped_it_says_to_wait(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    """Never as if it could be poured in now."""
    notifications = await _start(hass, mock_entry, freezer, pump="off")
    await _call(hass, "log_water_test", total_alkalinity=70)
    await run(hass, freezer, 30)
    entry = _entry_of(hass, "alkalinity_up")
    assert entry["pump_running"] is False
    assert "not yet: the pump is stopped" in entry["text"]
    assert "Wait until it is running" in entry["text"]
    assert not entry["text"].startswith("Add")
    assert "Add 1310 g" not in entry["text"]
    assert entry["steps"][0].startswith("The pump is stopped: wait until it is running")
    assert len(entry["steps"]) == 5
    said = _about(notifications, "alkalinity")
    assert len(said) == 1
    assert "the pump is stopped" in said[0].data["message"]
    assert "Add 1310 g" not in said[0].data["message"]
    assert "The pump is stopped" in _tasks(hass)["raise_alkalinity"]["description"]

    # With the pump running it is the usual one, and it is not said again.
    hass.states.async_set("switch.pool_pump", "on")
    await run(hass, freezer, 30, ph=7.4)
    entry = _entry_of(hass, "alkalinity_up")
    assert entry["pump_running"] is True
    assert "Add 1310 g of alkalinity increaser" in entry["text"]
    assert len(entry["steps"]) == 4
    assert len(_about(notifications, "alkalinity")) == 1


async def test_the_water_test_reminder_is_the_only_notice_when_all_is_old(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    """It already asks for the alkalinity: the task stays, no second notice."""
    notifications = await _start(hass, mock_entry, freezer)
    references = mock_entry.runtime_data.probes.references
    references["total_alkalinity"] = {
        "value": 70.0,
        "at": (dt_util.utcnow() - timedelta(days=31)).isoformat(),
        "source": "kit",
    }
    await run(hass, freezer, 90, ph=7.4)
    assert _kinds(hass) == []
    assert "measure_alkalinity" in _tasks(hass)
    said = _about(notifications, "alkalinity")
    assert len(said) == 1
    assert said[0].data["title"] == "PoolWise: time for a water test"


# --- the options ----------------------------------------------------------


async def test_the_options_are_in_the_interface(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    """With their defaults, and a range that must be in order."""
    freezer.move_to(START)
    set_sources(hass, pump="off")
    await setup_entry(hass, mock_entry)
    flow = await hass.config_entries.options.async_init(mock_entry.entry_id)
    flow = await hass.config_entries.options.async_configure(
        flow["flow_id"], {"next_step_id": "manual_products"}
    )
    suggested = {
        str(key): (key.description or {}).get("suggested_value")
        for key in flow["data_schema"].schema
    }
    assert suggested[CONF_ALKALINITY_INCREASER_DOSE] == 200
    assert suggested["alkalinity_min"] == 80.0
    assert suggested["alkalinity_target"] == 100.0
    assert suggested["alkalinity_max"] == 120.0
    assert suggested["alkalinity_max_step"] == 15.0
    assert suggested["alkalinity_test_days"] == 30.0
    assert suggested["alkalinity_ph_first"] == 6.8
    assert suggested["manual_mix_minutes"] == 60.0
    assert DEFAULT_PARAMETERS[CONF_ALKALINITY_INCREASER_DOSE] == 168.0

    answers = {key: value for key, value in suggested.items() if value is not None}
    again = await hass.config_entries.options.async_configure(
        flow["flow_id"], {**answers, "alkalinity_min": 110}
    )
    assert again["errors"] == {"alkalinity_target": "min_above_max"}
    done = await hass.config_entries.options.async_configure(
        again["flow_id"], {**answers, "alkalinity_min": 90, "manual_mix_minutes": 0}
    )
    assert done["type"] == "create_entry"
    assert mock_entry.options["alkalinity_min"] == 90
    assert mock_entry.options["manual_mix_minutes"] == 0

    flow = await hass.config_entries.options.async_init(mock_entry.entry_id)
    flow = await hass.config_entries.options.async_configure(
        flow["flow_id"], {"next_step_id": "cost"}
    )
    fields = {str(key) for key in flow["data_schema"].schema}
    assert "alkalinity_increaser_price_sensor" in fields
