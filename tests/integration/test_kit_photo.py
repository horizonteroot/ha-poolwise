"""The test kit read from a photo: the card flow, the action, the AI task,
what is logged and what is kept."""

from __future__ import annotations

import base64
from datetime import UTC, datetime, timedelta
import math
from pathlib import Path
from typing import Any
from unittest.mock import patch

from freezegun.api import FrozenDateTimeFactory
from homeassistant.components.media_source import MediaSourceItem
from homeassistant.core import HomeAssistant, ServiceCall, SupportsResponse
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
import pytest
from pytest_homeassistant_custom_component.common import (
    CLIENT_ID,
    MockConfigEntry,
    async_fire_time_changed,
    async_mock_service,
)
from pytest_homeassistant_custom_component.typing import WebSocketGenerator

from custom_components.poolwise.const import (
    CONF_KIT_CHLORINE_SCALE,
    CONF_KIT_PH_SCALE,
    CONF_KIT_PHOTO_AI_TASK,
    CONF_KIT_PHOTO_AUTO_LOG,
    CONF_KIT_PHOTO_KEEP_MINUTES,
    CONF_KIT_PROFILE,
    CONF_NOTIFY_SERVICE,
    DOMAIN,
)
from custom_components.poolwise.media_source import PoolWiseMediaSource
from tests.kit_images import STRIPS, as_jpeg, between, kit_image, positions

from .conftest import POOL, run, set_sources, setup_entry

START = datetime(2026, 12, 21, 10, 0, tzinfo=UTC)
AI_ENTITY = "ai_task.reader"
# A kit that reads pH 7.4 and 1.0 ppm of free chlorine.
PHOTO = as_jpeg(kit_image(STRIPS["free_chlorine"][2], between("ph", 1, 0.5)))
REFLECTION = as_jpeg(
    kit_image(STRIPS["free_chlorine"][2], between("ph", 1, 0.5), glare="ph")
)


@pytest.fixture
def entry_options(entry_options: dict[str, Any]) -> dict[str, Any]:
    """A pool with both probes and a way to notify."""
    return {**entry_options, **POOL, CONF_NOTIFY_SERVICE: "notify.phone"}


@pytest.fixture
def with_ai(entry_options: dict[str, Any]) -> dict[str, Any]:
    """The same pool with an AI task to read the photo as well."""
    entry_options[CONF_KIT_PHOTO_AI_TASK] = AI_ENTITY
    return entry_options


@pytest.fixture
def connect(
    hass: HomeAssistant, hass_ws_client: WebSocketGenerator, hass_admin_user: Any
) -> Any:
    """Open a websocket connection at the time of the test.

    Its token is made when it connects, at the frozen time. A connection
    does not outlive a jump of the clock: connect again after one.
    """

    async def _connect() -> Any:
        refresh = await hass.auth.async_create_refresh_token(hass_admin_user, CLIENT_ID)
        return await hass_ws_client(hass, hass.auth.async_create_access_token(refresh))

    return _connect


async def _start(
    hass: HomeAssistant, entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    freezer.move_to(START)
    async_mock_service(hass, "notify", "phone")
    set_sources(hass, pump="on", ph="7.4", orp="700")
    await setup_entry(hass, entry)
    await run(hass, freezer, 15, ph=7.4, orp=700)


async def _upload(client: Any, data: bytes = PHOTO) -> dict[str, Any]:
    await client.send_json_auto_id(
        {
            "type": "poolwise/kit_photo/upload",
            "image": base64.b64encode(data).decode(),
        }
    )
    return await client.receive_json()


async def _analyze(client: Any, photo_id: str, **extra: Any) -> dict[str, Any]:
    await client.send_json_auto_id(
        {"type": "poolwise/kit_photo/analyze", "photo_id": photo_id, **extra}
    )
    return await client.receive_json()


def _open(hass: HomeAssistant) -> dict[str, dict[str, Any]]:
    tasks = hass.states.get("sensor.poolwise_open_tasks").attributes["tasks"]
    return {task["kind"]: task for task in tasks}


class FakeAI:
    """An AI task entity: answers what it is told, and looks at the photo."""

    def __init__(self, hass: HomeAssistant, answer: dict[str, Any] | None) -> None:
        self.hass = hass
        self.answer = answer
        self.calls: list[dict[str, Any]] = []
        self.files: list[Path] = []
        self.sizes: list[int] = []
        hass.services.async_register(
            "ai_task",
            "generate_data",
            self._handle,
            supports_response=SupportsResponse.ONLY,
        )

    async def _handle(self, call: ServiceCall) -> dict[str, Any]:
        self.calls.append(dict(call.data))
        # The attachment resolves to a local file while the task runs.
        media_id = call.data["attachments"][0]["media_content_id"]
        prefix = f"media-source://{DOMAIN}/"
        assert media_id.startswith(prefix)
        item = MediaSourceItem(self.hass, DOMAIN, media_id.removeprefix(prefix), None)
        media = await PoolWiseMediaSource(self.hass).async_resolve_media(item)
        assert media.mime_type == "image/jpeg"
        self.files.append(media.path)
        self.sizes.append(len(media.path.read_bytes()))
        if self.answer is None:
            raise HomeAssistantError("The model is not available")
        return {"conversation_id": "1", "data": self.answer}


async def test_card_flow_logs_from_the_photo(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    connect: Any,
) -> None:
    """Upload, mark, read, log: the check is kept as a photo and the task closes."""
    await _start(hass, mock_entry, freezer)
    # Long without a reference: PoolWise asks to measure with the kit.
    freezer.tick(timedelta(days=15))
    await run(hass, freezer, 15, ph=7.4, orp=700)
    assert "measure_kit" in _open(hass)
    client = await connect()
    manager = mock_entry.runtime_data.kit_photo

    answer = await _upload(client)
    assert answer["success"], answer
    photo = answer["result"]
    assert (photo["width"], photo["height"]) == (800, 600)
    assert photo["positions"] is None  # the first time: nothing to propose
    assert photo["ai"] is False
    assert photo["profile"]["key"] == "oto_phenol_red"
    assert photo["profile"]["tubes"] == [
        {"key": "free_chlorine", "scale": [0.3, 0.5, 1.0, 1.5, 3.0]},
        {"key": "ph", "scale": [6.8, 7.2, 7.6, 7.8, 8.2]},
    ]
    assert photo["tolerances"] == {"ph": 0.2, "free_chlorine": 0.5}

    answer = await _analyze(client, photo["photo_id"], positions=positions())
    assert answer["success"], answer
    result = answer["result"]
    assert result["verdict"] == "local"
    assert result["can_log"] is True
    assert result["logged"] is False
    assert result["ai"] is None
    assert result["local"]["quality"] == "good"
    assert result["values"]["ph"] == pytest.approx(7.4, abs=0.07)
    assert result["values"]["free_chlorine"] == pytest.approx(1.0, abs=0.1)
    assert result["local"]["tubes"]["ph"]["uncertainty"] >= 0.1

    # Nothing is logged by reading a photo.
    probes = mock_entry.runtime_data.probes
    assert "ph" not in probes.references
    assert manager.pending() == 1
    # The marks are kept as a template and proposed for the next photo.
    assert manager.template["positions"] == positions()
    second = (await _upload(client))["result"]
    assert second["positions"] == positions()
    answer = await _analyze(client, second["photo_id"])  # the proposed marks
    assert answer["result"]["verdict"] == "local"
    await client.send_json_auto_id(
        {"type": "poolwise/kit_photo/discard", "photo_id": second["photo_id"]}
    )
    assert (await client.receive_json())["success"]

    # The user confirms: the card logs it as a photo.
    await hass.services.async_call(
        DOMAIN,
        "log_water_test",
        {**result["values"], "source": "photo"},
        blocking=True,
    )
    await run(hass, freezer, 2, ph=7.4, orp=700)
    for probe in ("ph", "orp"):
        check = probes.lifecycle[probe].checks[-1]
        assert check["source"] == "photo", probe
        assert check["agreed"] is True
    assert probes.lifecycle["ph"].checks[-1]["value"] == result["values"]["ph"]
    assert probes.references["ph"]["source"] == "photo"
    health = hass.states.get("sensor.poolwise_orp_health")
    assert health.attributes["last_checks"][-1]["source"] == "photo"
    assert "measure_kit" not in _open(hass)
    # And the photo is gone.
    assert manager.pending() == 0
    client = await connect()
    answer = await _analyze(client, photo["photo_id"])
    assert answer["error"]["code"] == "kit_photo_not_found"


async def test_read_by_eye_is_still_the_kit(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    """Without a source the reading comes from the kit, as before."""
    await _start(hass, mock_entry, freezer)
    await hass.services.async_call(DOMAIN, "log_water_test", {"ph": 7.4}, blocking=True)
    probes = mock_entry.runtime_data.probes
    assert probes.lifecycle["ph"].checks[-1]["source"] == "kit"
    with pytest.raises(Exception, match="source"):
        await hass.services.async_call(
            DOMAIN, "log_water_test", {"ph": 7.4, "source": "guess"}, blocking=True
        )


async def test_poor_photo_asks_for_another(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    with_ai: dict[str, Any],
    freezer: FrozenDateTimeFactory,
    connect: Any,
) -> None:
    """A reflection: it says what failed, and the AI task is not even asked."""
    await _start(hass, mock_entry, freezer)
    client = await connect()
    ai = FakeAI(hass, {"ph": 7.4, "free_chlorine": 1.0})
    photo = (await _upload(client, REFLECTION))["result"]
    result = (await _analyze(client, photo["photo_id"], positions=positions()))[
        "result"
    ]
    assert result["verdict"] == "retake"
    assert result["can_log"] is False
    assert "glare_ph" in result["local"]["issues"]
    assert ai.calls == []
    # What could be read is still offered, to correct and log as doubtful.
    assert result["doubtful"] is True
    assert set(result["values"]) == {"free_chlorine", "ph"}
    assert result["values"]["free_chlorine"] == pytest.approx(1.0, abs=0.1)


async def test_a_doubtful_photo_is_logged_with_its_mark_and_counts_for_less(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    connect: Any,
) -> None:
    """Log is there for a poor photo too: the values are the user's, the
    reading is kept as doubtful and a probe is judged with twice the doubt."""
    await _start(hass, mock_entry, freezer)
    client = await connect()
    manager = mock_entry.runtime_data.kit_photo
    photo = (await _upload(client, REFLECTION))["result"]
    result = (await _analyze(client, photo["photo_id"], positions=positions()))[
        "result"
    ]
    assert (result["can_log"], result["doubtful"]) == (False, True)
    probes = mock_entry.runtime_data.probes
    assert "ph" not in probes.references  # nothing is logged by itself
    assert manager.pending() == 1

    # A pH between what a good reading and a doubtful one still agree with.
    probe = probes.health["ph"].settings.reference_tolerance
    usual, wider = math.hypot(probe, 0.2), math.hypot(probe, 0.4)
    ph = round(7.4 + (usual + wider) / 2, 2)
    values = {"ph": ph, "free_chlorine": 1.0, "source": "photo"}
    await hass.services.async_call(
        DOMAIN, "log_water_test", {**values, "doubtful": True}, blocking=True
    )
    await run(hass, freezer, 2, ph=7.4, orp=700)
    assert probes.references["ph"]["value"] == ph
    assert probes.references["ph"]["doubtful"] is True
    assert probes.references["free_chlorine"]["doubtful"] is True
    check = probes.lifecycle["ph"].checks[-1]
    assert (check["source"], check["agreed"]) == ("photo", True)
    assert manager.pending() == 0  # the photo is done with

    # The same values from a good photo: the probe would be off.
    await hass.services.async_call(DOMAIN, "log_water_test", values, blocking=True)
    await run(hass, freezer, 2, ph=7.4, orp=700)
    assert "doubtful" not in probes.references["ph"]
    assert probes.lifecycle["ph"].checks[-1]["agreed"] is False

    # Read by eye there is no photo to doubt.
    await hass.services.async_call(
        DOMAIN, "log_water_test", {"ph": 7.4, "doubtful": True}, blocking=True
    )
    assert "doubtful" not in probes.references["ph"]


async def test_ai_agrees(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    with_ai: dict[str, Any],
    freezer: FrozenDateTimeFactory,
    connect: Any,
) -> None:
    """Both methods within the tolerance of the kit: it can be logged."""
    await _start(hass, mock_entry, freezer)
    client = await connect()
    ai = FakeAI(
        hass,
        {"ph": 7.3, "free_chlorine": 1.2, "confidence": 0.8, "notes": "Even light."},
    )
    photo = (await _upload(client))["result"]
    assert photo["ai"] is True
    result = (await _analyze(client, photo["photo_id"], positions=positions()))[
        "result"
    ]
    assert result["verdict"] == "agree"
    assert result["can_log"] is True
    assert result["logged"] is False  # never without the user
    assert result["ai"] == {
        "ph": 7.3,
        "free_chlorine": 1.2,
        "confidence": 0.8,
        "notes": "Even light.",
        "error": None,
    }
    # The values to log are the measured ones.
    assert result["values"]["ph"] == pytest.approx(7.4, abs=0.07)
    assert "ph" not in mock_entry.runtime_data.probes.references

    (call,) = ai.calls
    assert call["entity_id"] == AI_ENTITY
    assert set(call["structure"]) == {"ph", "free_chlorine", "confidence", "notes"}
    assert call["structure"]["ph"]["required"] is True
    assert "6.8, 7.2, 7.6, 7.8, 8.2" in call["instructions"]
    assert "0.3, 0.5, 1, 1.5, 3" in call["instructions"]
    assert call["attachments"][0]["media_content_type"] == "image/jpeg"
    # The photo was a file only while the task ran.
    assert ai.sizes[0] > 1000
    assert not ai.files[0].exists()


async def test_ai_disagrees(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    with_ai: dict[str, Any],
    freezer: FrozenDateTimeFactory,
    connect: Any,
) -> None:
    """The two readings apart: another photo, or a doubtful reading."""
    await _start(hass, mock_entry, freezer)
    client = await connect()
    FakeAI(hass, {"ph": 7.8, "free_chlorine": 1.0})
    photo = (await _upload(client))["result"]
    result = (await _analyze(client, photo["photo_id"], positions=positions()))[
        "result"
    ]
    assert result["verdict"] == "disagree"
    assert result["can_log"] is False
    # Not a reading to trust: logged only as doubtful, from what the colour says.
    assert result["doubtful"] is True
    assert result["values"]["ph"] == pytest.approx(7.4, abs=0.07)
    assert result["ai"]["ph"] == 7.8
    assert result["local"]["quality"] == "good"


async def test_ai_that_fails_leaves_the_local_reading(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    with_ai: dict[str, Any],
    freezer: FrozenDateTimeFactory,
    connect: Any,
) -> None:
    """The AI task is optional: without its answer the local reading stands."""
    await _start(hass, mock_entry, freezer)
    client = await connect()
    ai = FakeAI(hass, None)
    photo = (await _upload(client))["result"]
    result = (await _analyze(client, photo["photo_id"], positions=positions()))[
        "result"
    ]
    assert result["verdict"] == "ai_failed"
    assert result["can_log"] is True
    assert "not available" in result["ai"]["error"]
    assert not ai.files[0].exists()


async def test_log_by_itself_only_when_both_agree(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    with_ai: dict[str, Any],
    freezer: FrozenDateTimeFactory,
    connect: Any,
) -> None:
    """With the option on, an agreement is logged; anything else is not."""
    with_ai[CONF_KIT_PHOTO_AUTO_LOG] = True
    await _start(hass, mock_entry, freezer)
    client = await connect()
    ai = FakeAI(hass, {"ph": 7.9, "free_chlorine": 1.0})
    probes = mock_entry.runtime_data.probes

    photo = (await _upload(client))["result"]
    result = (await _analyze(client, photo["photo_id"], positions=positions()))[
        "result"
    ]
    assert result["verdict"] == "disagree"
    assert result["logged"] is False
    assert "ph" not in probes.references

    ai.answer = {"ph": 7.45, "free_chlorine": 0.9}
    photo = (await _upload(client))["result"]
    result = (await _analyze(client, photo["photo_id"]))["result"]
    assert result["verdict"] == "agree"
    assert result["logged"] is True
    assert probes.references["ph"]["source"] == "photo"
    assert probes.references["ph"]["value"] == result["values"]["ph"]
    assert probes.references["free_chlorine"]["source"] == "photo"
    assert probes.lifecycle["ph"].checks[-1]["source"] == "photo"


async def test_log_by_itself_needs_the_ai(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    entry_options: dict[str, Any],
    freezer: FrozenDateTimeFactory,
    connect: Any,
) -> None:
    """One method alone never logs by itself."""
    entry_options[CONF_KIT_PHOTO_AUTO_LOG] = True
    await _start(hass, mock_entry, freezer)
    client = await connect()
    photo = (await _upload(client))["result"]
    result = (await _analyze(client, photo["photo_id"], positions=positions()))[
        "result"
    ]
    assert result["verdict"] == "local"
    assert result["logged"] is False
    assert "ph" not in mock_entry.runtime_data.probes.references


async def test_action_from_a_file_and_an_entity(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    tmp_path: Path,
) -> None:
    """The action, for automations: a media file or an image entity."""
    await _start(hass, mock_entry, freezer)
    manager = mock_entry.runtime_data.kit_photo
    file = tmp_path / "kit.jpg"
    file.write_bytes(PHOTO)

    async def _call(**data: Any) -> dict[str, Any]:
        return await hass.services.async_call(
            DOMAIN, "analyze_kit_photo", data, blocking=True, return_response=True
        )

    with pytest.raises(ServiceValidationError) as error:
        await _call()
    assert error.value.translation_key == "kit_photo_no_image"
    # A path Home Assistant may not read.
    with pytest.raises(ServiceValidationError) as error:
        await _call(media=str(file))
    assert error.value.translation_key == "kit_photo_path_not_allowed"
    hass.config.allowlist_external_dirs = {str(tmp_path)}
    # No marks yet: they come from the card, or with the call.
    with pytest.raises(ServiceValidationError) as error:
        await _call(media=str(file))
    assert error.value.translation_key == "kit_photo_no_template"
    assert manager.pending() == 0

    result = await _call(media=str(file), positions=positions())
    assert result["verdict"] == "local"
    assert result["values"]["ph"] == pytest.approx(7.4, abs=0.07)
    assert result["logged"] is False
    assert "ph" not in mock_entry.runtime_data.probes.references
    assert manager.pending() == 0  # nobody is left to confirm it

    # From now on the marks are known.
    class _Image:
        content = PHOTO
        content_type = "image/jpeg"

    async def _get_image(_hass: HomeAssistant, entity_id: str) -> _Image:
        assert entity_id == "image.pool_kit"
        return _Image()

    with patch("homeassistant.components.image.async_get_image", _get_image):
        result = await _call(entity_id="image.pool_kit")
    assert result["verdict"] == "local"
    assert result["values"]["free_chlorine"] == pytest.approx(1.0, abs=0.1)

    with pytest.raises(ServiceValidationError) as error:
        await _call(media=str(tmp_path / "missing.jpg"))
    assert error.value.translation_key == "kit_photo_source"
    not_an_image = tmp_path / "notes.jpg"
    not_an_image.write_bytes(b"not an image at all")
    with pytest.raises(ServiceValidationError) as error:
        await _call(media=str(not_an_image))
    assert error.value.translation_key == "kit_photo_invalid"
    with pytest.raises(ServiceValidationError) as error:
        await _call(media=str(file), positions={"ph": {"tube": [0.5, 0.5]}})
    assert error.value.translation_key == "kit_photo_positions"


async def test_photos_are_not_kept(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    connect: Any,
) -> None:
    """A photo nobody confirms goes away, and none reaches the storage."""
    await _start(hass, mock_entry, freezer)
    client = await connect()
    coordinator = mock_entry.runtime_data
    manager = coordinator.kit_photo
    photo = (await _upload(client))["result"]
    await _analyze(client, photo["photo_id"], positions=positions())
    assert manager.pending() == 1
    saved = coordinator._data_to_save()["kit_photo"]
    assert saved == {
        "template": {"profile": "oto_phenol_red", "positions": positions()}
    }

    freezer.tick(timedelta(minutes=16))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert manager._photos == {}

    client = await connect()
    answer = await _upload(client, b"this is not a photo")
    assert answer["error"]["code"] == "kit_photo_invalid"
    await client.send_json_auto_id(
        {"type": "poolwise/kit_photo/upload", "image": "%%%"}
    )
    assert (await client.receive_json())["error"]["code"] == "kit_photo_invalid"
    assert manager.pending() == 0

    # Unloading the entry drops what is held.
    await _upload(client)
    assert manager.pending() == 1
    assert await hass.config_entries.async_unload(mock_entry.entry_id)
    assert manager._photos == {}


async def test_keep_the_photo_for_some_minutes(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    entry_options: dict[str, Any],
    freezer: FrozenDateTimeFactory,
    connect: Any,
) -> None:
    """With the option, a photo stays that long after it is logged."""
    entry_options[CONF_KIT_PHOTO_KEEP_MINUTES] = 30.0
    await _start(hass, mock_entry, freezer)
    client = await connect()
    manager = mock_entry.runtime_data.kit_photo
    photo = (await _upload(client))["result"]
    result = (await _analyze(client, photo["photo_id"], positions=positions()))[
        "result"
    ]
    await hass.services.async_call(
        DOMAIN, "log_water_test", {**result["values"], "source": "photo"}, blocking=True
    )
    assert manager.pending() == 1
    freezer.tick(timedelta(minutes=20))
    assert manager.pending() == 1
    freezer.tick(timedelta(minutes=11))
    assert manager.pending() == 0


async def test_options_of_the_kit(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    connect: Any,
) -> None:
    """The kind of kit and its scales are set from the options."""
    await _start(hass, mock_entry, freezer)
    client = await connect()
    flow = await hass.config_entries.options.async_init(mock_entry.entry_id)
    assert "kit_photo" in flow["menu_options"]
    flow = await hass.config_entries.options.async_configure(
        flow["flow_id"], {"next_step_id": "kit_photo"}
    )
    assert flow["type"] is FlowResultType.FORM
    wrong = await hass.config_entries.options.async_configure(
        flow["flow_id"],
        {CONF_KIT_PROFILE: "oto_phenol_red", CONF_KIT_CHLORINE_SCALE: "3 2 1"},
    )
    assert wrong["errors"] == {CONF_KIT_CHLORINE_SCALE: "kit_scale"}
    done = await hass.config_entries.options.async_configure(
        flow["flow_id"],
        {
            CONF_KIT_PROFILE: "dpd_phenol_red",
            CONF_KIT_CHLORINE_SCALE: "0,5 1 2 3 5",
            CONF_KIT_PH_SCALE: "6.8 7.2 7.6 7.8 8.2",
            CONF_KIT_PHOTO_AUTO_LOG: False,
            CONF_KIT_PHOTO_KEEP_MINUTES: 0,
        },
    )
    assert done["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert mock_entry.options[CONF_KIT_PHOTO_AI_TASK] is None

    photo = (await _upload(client))["result"]
    assert photo["profile"] == {
        "key": "dpd_phenol_red",
        "tubes": [
            {"key": "free_chlorine", "scale": [0.5, 1.0, 2.0, 3.0, 5.0]},
            {"key": "ph", "scale": [6.8, 7.2, 7.6, 7.8, 8.2]},
        ],
    }
    # The same picture read against the scale of the user.
    result = (await _analyze(client, photo["photo_id"], positions=positions()))[
        "result"
    ]
    assert result["local"]["profile"] == "dpd_phenol_red"
    assert result["local"]["tubes"]["ph"]["value"] == pytest.approx(7.4, abs=0.07)
