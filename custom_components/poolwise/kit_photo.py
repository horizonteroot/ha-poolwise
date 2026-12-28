"""Reading the test kit from a photo.

The user takes a photo of the comparator kit (two tubes, each next to the
strips of its scale) and PoolWise tells the pH and the free chlorine:

* locally, by colorimetry (``model/kit_photo.py``), where the marks say
  the tubes and the strips are. The kit is looked for in the photo
  (``model/kit_locate.py``) and its marks are put for the user to check;
  when it cannot be found the marks of the last photo are proposed, kept
  as fractions of the whole photo, and those are only taken as checked
  once the user says so. What the user corrects refines the geometry of
  the kit (``model/kit_geometry.py``) for the next photo;
* optionally with an AI task entity as well, which is sent the photo and
  asked for the same two values.

Nothing is logged without the user: the result says whether the reading
is a good one (a good photo and, when both methods ran, both agreeing
within the tolerance of the kit) and the card logs it with
``poolwise.log_water_test`` and the source ``photo``. A reading that is
not good can still be logged, with the values the user corrects and after
one more confirmation: it is kept as ``doubtful`` and counts for less when
a probe is judged. Each tube is judged by itself, so a doubt about the
chlorine is not a doubt about the pH. Only with the option to log by
itself, when both methods agree and the marks can be trusted (found with a
high confidence, or checked by the user), is it logged at once.

A photo lives in memory, never in the configuration folder: until it is
logged or discarded, for a quarter of an hour at most, or for as long as
the option says. It touches the disk only as a temporary file while the AI
task reads it.
"""

from __future__ import annotations

import asyncio
from collections.abc import Callable
import contextlib
from dataclasses import dataclass, field
from datetime import datetime, timedelta
import io
import logging
import os
from pathlib import Path
import tempfile
from typing import TYPE_CHECKING, Any
from uuid import uuid4

from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers.event import async_call_later
from homeassistant.util import dt as dt_util
import numpy as np
from PIL import Image, ImageCms, ImageOps, UnidentifiedImageError

from .const import (
    CONF_KIT_CHLORINE_SCALE,
    CONF_KIT_CHLORINE_UNCERTAINTY,
    CONF_KIT_PH_SCALE,
    CONF_KIT_PH_UNCERTAINTY,
    CONF_KIT_PHOTO_AI_TASK,
    CONF_KIT_PHOTO_AUTO_LOG,
    CONF_KIT_PHOTO_KEEP_MINUTES,
    CONF_KIT_PROFILE,
    DOMAIN,
)
from .lifecycle import CHECK_PHOTO
from .messages import language
from .model.kit_geometry import (
    Geometry,
    factory_geometry,
    geometry_from_dict,
    learn,
    signature,
)
from .model.kit_locate import CONFIDENCE_HIGH, CONFIDENCE_LOW, locate
from .model.kit_photo import (
    ISSUE_STRIPS,
    ISSUE_ZONE,
    QUALITY_GOOD,
    TUBE_FREE_CHLORINE,
    TUBE_PH,
    Profile,
    agreement,
    analyze,
    kit_profile,
    parse_scale,
    srgb_to_lab,
)

if TYPE_CHECKING:
    from .coordinator import PoolWiseCoordinator

_LOGGER = logging.getLogger(__name__)

MAX_BYTES = 20 * 1024 * 1024
MAX_SIDE = 1600  # px: more adds nothing to the colour of a zone
PENDING = timedelta(minutes=15)  # a photo waiting to be logged or discarded
JPEG_TYPE = "image/jpeg"

VERDICT_LOCAL = "local"  # only the local method ran, and the photo is good
VERDICT_AGREE = "agree"  # both methods ran and agree
VERDICT_DISAGREE = "disagree"  # both ran and do not agree: another photo
VERDICT_AI_FAILED = "ai_failed"  # the AI task gave nothing: local only
VERDICT_RETAKE = "retake"  # the photo is not good enough

# Where the marks that were read came from.
MARKS_CONFIRMED = "confirmed"  # the user checked them on this photo
MARKS_LOCATED = "located"  # found in the photo with a high confidence
MARKS_GIVEN = "given"  # given by whoever asked, not checked by a user
MARKS_UNSURE = "unsure"  # found with less confidence, or those of the last photo

# A mark the user moved this far, in widths of a strip, is a correction.
CORRECTION = 0.15

AI_DOMAIN = "ai_task"
AI_SERVICE = "generate_data"
AI_TASK_NAME = "PoolWise test kit photo"


@dataclass
class Photo:
    """A photo being read."""

    photo_id: str
    image: np.ndarray
    jpeg: bytes
    expires: datetime
    result: dict[str, Any] | None = None
    # Where the kit was found in it, if it was looked for.
    located: dict[str, Any] | None = None
    # The part of the whole photo this one is, when it is a cut-out of it:
    # left, top, right and bottom, as fractions of the whole.
    frame: tuple[float, float, float, float] | None = None
    unsub: Callable[[], None] | None = field(default=None, repr=False)


def decode(data: bytes) -> tuple[np.ndarray, bytes]:
    """An image file as sRGB pixels, upright, and as a JPEG of that.

    Raises ValueError when the bytes are not an image.
    """
    try:
        with Image.open(io.BytesIO(data)) as raw:
            raw.load()
            image = ImageOps.exif_transpose(raw)
            profile = image.info.get("icc_profile")
            if image.mode != "RGB":
                image = image.convert("RGB")
            if profile:
                # A phone may shoot in a wider gamut than sRGB.
                with contextlib.suppress(ImageCms.PyCMSError, OSError, ValueError):
                    image = ImageCms.profileToProfile(
                        image,
                        ImageCms.ImageCmsProfile(io.BytesIO(profile)),
                        ImageCms.createProfile("sRGB"),
                        outputMode="RGB",
                    )
            image.thumbnail((MAX_SIDE, MAX_SIDE))
            pixels = np.asarray(image, dtype=np.uint8).copy()
            buffer = io.BytesIO()
            image.save(buffer, format="JPEG", quality=92)
    except (UnidentifiedImageError, Image.DecompressionBombError, OSError) as err:
        raise ValueError(str(err)) from err
    if pixels.ndim != 3 or pixels.shape[0] < 16 or pixels.shape[1] < 16:
        raise ValueError("the image is too small")
    return pixels, buffer.getvalue()


def options_profile(options: dict[str, Any]) -> Profile:
    """The kit of the options: its kind, with the scales of the user."""
    scales: list[tuple[float, ...] | None] = []
    for key in (CONF_KIT_CHLORINE_SCALE, CONF_KIT_PH_SCALE):
        try:
            scales.append(parse_scale(options.get(key)))
        except ValueError:
            scales.append(None)
    return kit_profile(options.get(CONF_KIT_PROFILE), scales[0], scales[1])


def clean_positions(profile: Profile, positions: Any) -> dict[str, Any]:
    """The marks of a photo, checked against the kit; ValueError if wrong."""

    def _point(value: Any) -> list[float]:
        x, y = (float(item) for item in value)
        if not (0.0 <= x <= 1.0 and 0.0 <= y <= 1.0):
            raise ValueError("a mark is outside the photo")
        return [round(x, 4), round(y, 4)]

    if not isinstance(positions, dict):
        raise ValueError("no marks")
    cleaned: dict[str, Any] = {}
    try:
        for tube in profile.tubes:
            where = positions[tube.key]
            strips = [_point(strip) for strip in where["strips"]]
            if len(strips) != len(tube.scale):
                raise ValueError("one mark for each strip of the scale")
            cleaned[tube.key] = {"tube": _point(where["tube"]), "strips": strips}
    except (KeyError, TypeError) as err:
        raise ValueError("marks missing") from err
    return cleaned


def clean_frame(frame: Any) -> tuple[float, float, float, float] | None:
    """The part of the whole photo a cut-out is; ValueError if wrong."""
    if frame is None:
        return None
    left, top, right, bottom = (float(value) for value in frame)
    if not (0.0 <= left < right <= 1.0 and 0.0 <= top < bottom <= 1.0):
        raise ValueError("not a part of the photo")
    return (left, top, right, bottom)


def _reframe(
    positions: dict[str, Any],
    frame: tuple[float, float, float, float] | None,
    to_whole: bool,
) -> dict[str, Any] | None:
    """Marks of a cut-out as marks of the whole photo, or the other way
    round; None when a mark of the whole is not in the cut-out."""
    if frame is None:
        return positions
    left, top, right, bottom = frame
    wide, tall = right - left, bottom - top

    def _move(point: list[float]) -> list[float]:
        if to_whole:
            return [round(left + point[0] * wide, 4), round(top + point[1] * tall, 4)]
        moved = [(point[0] - left) / wide, (point[1] - top) / tall]
        if not (0.0 <= moved[0] <= 1.0 and 0.0 <= moved[1] <= 1.0):
            raise ValueError("outside the cut-out")
        return [round(moved[0], 4), round(moved[1], 4)]

    try:
        return {
            key: {
                "tube": _move(where["tube"]),
                "strips": [_move(strip) for strip in where["strips"]],
            }
            for key, where in positions.items()
        }
    except ValueError:
        return None


def _same_marks(first: dict[str, Any], second: dict[str, Any]) -> bool:
    """Whether two sets of marks are the same, as they are sent and kept."""
    try:
        for key, where in first.items():
            pairs = [(where["tube"], second[key]["tube"])]
            pairs += list(zip(where["strips"], second[key]["strips"], strict=True))
            for a, b in pairs:
                if abs(a[0] - b[0]) > 2e-4 or abs(a[1] - b[1]) > 2e-4:
                    return False
    except KeyError, ValueError:
        return False
    return True


def _number(value: Any) -> float | None:
    try:
        return None if value is None else float(value)
    except TypeError, ValueError:
        return None


class KitPhotoManager:
    """Photos of the test kit of one config entry."""

    def __init__(self, hass: HomeAssistant, coordinator: PoolWiseCoordinator) -> None:
        """Initialise."""
        self._hass = hass
        self._coordinator = coordinator
        self._options = coordinator.options
        self.profile = options_profile(self._options)
        self.template: dict[str, Any] | None = None
        # The geometry learned for each kit and its scales.
        self.geometries: dict[str, Any] = {}
        self._photos: dict[str, Photo] = {}
        self._files: dict[str, Path] = {}

    # --- persistence -------------------------------------------------------
    def as_dict(self) -> dict[str, Any]:
        """Serialise: the template and what was learned, never a photo."""
        return {"template": self.template, "geometries": self.geometries}

    def load(self, data: dict[str, Any] | None) -> None:
        """Restore. What an older version kept has no geometries."""
        self.template = (data or {}).get("template") or None
        geometries = (data or {}).get("geometries")
        self.geometries = dict(geometries) if isinstance(geometries, dict) else {}

    # --- the geometry of the kit ------------------------------------------
    def geometry(self) -> Geometry | None:
        """Where things are on the kit: what was learned for this kit and
        these scales, else what is known from the start, else nothing."""
        learned = geometry_from_dict(
            self.profile, self.geometries.get(signature(self.profile))
        )
        return learned or factory_geometry(self.profile)

    def geometry_source(self) -> str | None:
        """ "learned", "factory" or None: where the geometry comes from."""
        geometry = self.geometry()
        if geometry is None:
            return None
        return "learned" if geometry.learned else "factory"

    @callback
    def async_reset_geometry(self) -> None:
        """Forget what was learned about this kit: back to the start."""
        if self.geometries.pop(signature(self.profile), None) is not None:
            self._coordinator.async_schedule_save()

    # --- what the card needs -----------------------------------------------
    @property
    def ai_entity(self) -> str | None:
        """The AI task entity to ask as well, if any."""
        return self._options.get(CONF_KIT_PHOTO_AI_TASK) or None

    def proposed(self) -> dict[str, Any] | None:
        """The marks of the last photo, when they still fit the kit."""
        template = self.template
        if not template or template.get("profile") != self.profile.key:
            return None
        try:
            return clean_positions(self.profile, template.get("positions"))
        except ValueError:
            return None

    def tolerances(self) -> dict[str, float]:
        """How far two readings of the kit may be apart and still agree."""
        return {
            TUBE_PH: float(self._options[CONF_KIT_PH_UNCERTAINTY]),
            TUBE_FREE_CHLORINE: float(self._options[CONF_KIT_CHLORINE_UNCERTAINTY]),
        }

    def proposal(self, photo: Photo) -> tuple[dict[str, Any] | None, str | None]:
        """The marks to put on a photo and where they come from: found in
        it ("located"), or those of the last photo ("template")."""
        located = photo.located
        if located and located["confidence"] != CONFIDENCE_LOW:
            return located["positions"], "located"
        template = self.proposed()
        if template is not None:
            # Kept as marks of the whole photo: this one may be a cut-out.
            template = _reframe(template, photo.frame, to_whole=False)
        return template, "template" if template is not None else None

    def describe(self, photo: Photo) -> dict[str, Any]:
        """A photo taken in, for the card to mark."""
        positions, source = self.proposal(photo)
        located = photo.located
        return {
            "photo_id": photo.photo_id,
            "width": int(photo.image.shape[1]),
            "height": int(photo.image.shape[0]),
            "profile": self.profile.as_dict(),
            "positions": positions,
            "source": source,
            "located": None
            if located is None
            else {
                key: located[key]
                for key in (
                    "confidence",
                    "angle",
                    "strip_px",
                    "mirrored",
                    "doubtful",
                    "reason",
                )
            },
            "geometry": self.geometry_source(),
            "ai": self.ai_entity is not None,
            "tolerances": self.tolerances(),
        }

    # --- photos ------------------------------------------------------------
    async def async_add(
        self, data: bytes, frame: Any = None, replaces: str | None = None
    ) -> Photo:
        """Take a photo in: it waits here to be read, logged or discarded.

        The kit is looked for in it at once. ``frame`` says which part of
        the whole photo this one is, when it is a cut-out around the kit,
        and ``replaces`` names the photo it takes the place of.
        """
        if len(data) > MAX_BYTES:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="kit_photo_too_large"
            )
        try:
            image, jpeg = await self._hass.async_add_executor_job(decode, data)
        except ValueError as err:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="kit_photo_invalid"
            ) from err
        try:
            part = clean_frame(frame)
        except (TypeError, ValueError) as err:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="kit_photo_positions"
            ) from err
        self._purge()
        if replaces is not None:
            self._drop(replaces)
        photo = Photo(uuid4().hex, image, jpeg, dt_util.utcnow() + PENDING)
        photo.frame = part
        self._photos[photo.photo_id] = photo
        self._expire_later(photo)
        await self.async_locate(photo.photo_id)
        return photo

    async def async_locate(self, photo_id: str) -> Photo:
        """Look for the kit in a photo (again)."""
        photo = self.get(photo_id)
        geometry = self.geometry()
        photo.located = (
            None
            if geometry is None
            else await self._hass.async_add_executor_job(
                locate, photo.image, self.profile, geometry
            )
        )
        return photo

    def get(self, photo_id: str) -> Photo:
        """A photo that is still here."""
        self._purge()
        photo = self._photos.get(photo_id)
        if photo is None:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="kit_photo_not_found"
            )
        return photo

    def _expire_later(self, photo: Photo) -> None:
        if photo.unsub is not None:
            photo.unsub()
        delay = max((photo.expires - dt_util.utcnow()).total_seconds(), 0) + 1

        @callback
        def _expired(_now: datetime) -> None:
            photo.unsub = None
            self._purge()

        photo.unsub = async_call_later(self._hass, delay, _expired)

    def _drop(self, photo_id: str) -> None:
        photo = self._photos.pop(photo_id, None)
        if photo is not None and photo.unsub is not None:
            photo.unsub()
            photo.unsub = None

    def _purge(self) -> None:
        now = dt_util.utcnow()
        for photo_id, photo in list(self._photos.items()):
            if now >= photo.expires:
                self._drop(photo_id)

    @callback
    def async_finish(self, photo_id: str | None = None) -> None:
        """A photo was logged or discarded (None: every one that was read).

        It is deleted, unless the options keep it for some minutes.
        """
        keep = float(self._options.get(CONF_KIT_PHOTO_KEEP_MINUTES) or 0)
        for key, photo in list(self._photos.items()):
            if photo_id is None and photo.result is None:
                continue
            if photo_id is not None and key != photo_id:
                continue
            if keep <= 0:
                self._drop(key)
            else:
                photo.expires = dt_util.utcnow() + timedelta(minutes=keep)
                self._expire_later(photo)

    @callback
    def async_shutdown(self) -> None:
        """The entry unloads: nothing is kept."""
        for photo_id in list(self._photos):
            self._drop(photo_id)

    def pending(self) -> int:
        """How many photos are held now."""
        self._purge()
        return len(self._photos)

    def file_of(self, photo_id: str) -> Path | None:
        """The temporary file of a photo the AI task is reading."""
        return self._files.get(photo_id)

    # --- reading -----------------------------------------------------------
    async def async_analyze(
        self, photo_id: str, positions: Any | None = None, confirmed: bool = False
    ) -> dict[str, Any]:
        """Read a photo: locally, and with the AI task when there is one.

        ``positions`` left out: where the kit was found; with less than a
        high confidence, or with only the marks of the last photo to go
        by, the reading is doubtful and is not logged by itself.
        ``confirmed``: a user has checked these marks on this photo.
        """
        photo = self.get(photo_id)
        located = photo.located
        sure = bool(located and located["confidence"] == CONFIDENCE_HIGH)
        if positions is None:
            positions, source = self.proposal(photo)
            if positions is None:
                raise ServiceValidationError(
                    translation_domain=DOMAIN, translation_key="kit_photo_no_template"
                )
            origin = MARKS_LOCATED if source == "located" and sure else MARKS_UNSURE
        else:
            origin = MARKS_CONFIRMED if confirmed else MARKS_GIVEN
        try:
            marks = clean_positions(self.profile, positions)
        except ValueError as err:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="kit_photo_positions"
            ) from err
        if (
            origin == MARKS_GIVEN
            and sure
            and located is not None
            and _same_marks(marks, located["positions"])
        ):
            origin = MARKS_LOCATED
        local = await self._hass.async_add_executor_job(
            analyze, photo.image, self.profile, marks
        )
        if origin != MARKS_UNSURE:
            # Kept as marks of the whole photo, to propose for the next one.
            whole = _reframe(marks, photo.frame, to_whole=True)
            template = {"profile": self.profile.key, "positions": whole}
            if self.template != template:
                self.template = template
                self._coordinator.async_schedule_save()
        if origin == MARKS_CONFIRMED:
            self._learn(photo, marks, local)
        tolerances = self.tolerances()
        result: dict[str, Any] = {
            "photo_id": photo_id,
            "local": local,
            "ai": None,
            "tolerances": tolerances,
            "values": None,
            "marks": origin,
            "can_log": False,
            "doubtful": False,
            "logged": False,
        }
        if local["quality"] != QUALITY_GOOD:
            result["verdict"] = VERDICT_RETAKE
        elif self.ai_entity is None:
            result["verdict"] = VERDICT_LOCAL
        else:
            second = await self._async_ai(photo)
            result["ai"] = second
            if second.get("error") is not None:
                result["verdict"] = VERDICT_AI_FAILED
            elif agreement(local, second, tolerances):
                result["verdict"] = VERDICT_AGREE
            else:
                result["verdict"] = VERDICT_DISAGREE
        result["can_log"] = origin != MARKS_UNSURE and result["verdict"] in (
            VERDICT_LOCAL,
            VERDICT_AGREE,
            VERDICT_AI_FAILED,
        )
        # What was read is always offered, for the user to correct and log:
        # by colour, else what the AI task read. A reading that is not good
        # is logged as doubtful.
        result["doubtful"] = not result["can_log"]
        other = result["ai"] if result["ai"] and not result["ai"].get("error") else {}
        result["values"] = {
            key: reading["value"] if reading["value"] is not None else other.get(key)
            for key, reading in local["tubes"].items()
        }
        # Each tube by itself: one of them may be good when the other is not.
        result["tubes"] = {}
        for key, reading in local["tubes"].items():
            apart = False
            if result["verdict"] == VERDICT_DISAGREE:
                second_value = other.get(key)
                apart = (
                    reading["value"] is None
                    or second_value is None
                    or abs(float(reading["value"]) - float(second_value))
                    > tolerances[key] + 1e-9
                )
            if reading["value"] is None and reading["issues"]:
                # Open at the top, above the scale or not on it: that is
                # not a value, and nothing is proposed for it.
                result["values"][key] = None
            result["tubes"][key] = {
                "doubtful": origin == MARKS_UNSURE
                or reading["quality"] != QUALITY_GOOD
                or apart,
                "range": reading.get("range"),
                "above": reading.get("above"),
            }
        photo.result = result
        if (
            result["verdict"] == VERDICT_AGREE
            and origin in (MARKS_CONFIRMED, MARKS_LOCATED)
            and self._options.get(CONF_KIT_PHOTO_AUTO_LOG)
        ):
            await self._coordinator.async_reference(
                {key: float(value) for key, value in result["values"].items()},
                CHECK_PHOTO,
            )
            result["logged"] = True
            self.async_finish(photo_id)
        return result

    def _learn(
        self, photo: Photo, marks: dict[str, Any], local: dict[str, Any]
    ) -> None:
        """Refine the geometry of the kit with marks a user has checked.

        Only when the reading knows its strips at those marks, when the
        user moved one of them (or nothing was known of this kit) and when
        the marks can be those of a flat kit: a wrong marking must not
        spoil what is known.
        """
        if any(
            issue.startswith((f"{ISSUE_STRIPS}_", f"{ISSUE_ZONE}_"))
            for issue in local["issues"]
        ):
            return
        base = self.geometry()
        height, width = photo.image.shape[0], photo.image.shape[1]
        located = photo.located
        if base is not None and located and located.get("positions"):
            reach = CORRECTION * float(located["strip_px"] or 0.0)
            moved = False
            for key, where in marks.items():
                found = located["positions"][key]
                pairs = [(where["tube"], found["tube"])]
                pairs += list(zip(where["strips"], found["strips"], strict=True))
                for mine, theirs in pairs:
                    if (
                        np.hypot(
                            (mine[0] - theirs[0]) * (width - 1),
                            (mine[1] - theirs[1]) * (height - 1),
                        )
                        > reach
                    ):
                        moved = True
            if not moved:
                return
        pixels = {
            key: {
                "tube": [
                    where["tube"][0] * (width - 1),
                    where["tube"][1] * (height - 1),
                ],
                "strips": [
                    [x * (width - 1), y * (height - 1)] for x, y in where["strips"]
                ],
            }
            for key, where in marks.items()
        }
        colours = {
            key: [
                srgb_to_lab([int(colour[i : i + 2], 16) for i in (1, 3, 5)])
                for colour in reading.get("strips") or []
            ]
            or None
            for key, reading in local["tubes"].items()
        }
        learned = learn(self.profile, base, pixels, colours)
        if learned is None:
            return
        self.geometries[signature(self.profile)] = learned.as_dict()
        self._coordinator.async_schedule_save()

    async def _async_ai(self, photo: Photo) -> dict[str, Any]:
        """Ask the AI task for the two values of the photo."""
        hass = self._hass
        entity_id = self.ai_entity
        path = await hass.async_add_executor_job(_write_temporary, photo.jpeg)
        self._files[photo.photo_id] = path
        try:
            response = await hass.services.async_call(
                AI_DOMAIN,
                AI_SERVICE,
                {
                    "task_name": AI_TASK_NAME,
                    "entity_id": entity_id,
                    "instructions": self._instructions(),
                    "structure": AI_STRUCTURE,
                    "attachments": [
                        {
                            "media_content_id": media_id(
                                self._coordinator.config_entry.entry_id, photo.photo_id
                            ),
                            "media_content_type": JPEG_TYPE,
                        }
                    ],
                },
                blocking=True,
                return_response=True,
            )
        except asyncio.CancelledError:
            raise
        except Exception as err:  # whatever the AI task raises
            _LOGGER.warning("The AI task %s could not read the kit: %s", entity_id, err)
            return {"error": str(err) or type(err).__name__}
        finally:
            self._files.pop(photo.photo_id, None)
            await hass.async_add_executor_job(_remove, path)
        data = (response or {}).get("data")
        if not isinstance(data, dict):
            return {"error": "no data"}
        return {
            TUBE_PH: _number(data.get("ph")),
            TUBE_FREE_CHLORINE: _number(data.get("free_chlorine")),
            "confidence": _number(data.get("confidence")),
            "notes": str(data.get("notes") or "") or None,
            "error": None,
        }

    def _instructions(self) -> str:
        scales = {
            tube.key: ", ".join(f"{value:g}" for value in tube.scale)
            for tube in self.profile.tubes
        }
        reagent = "DPD (pink)" if "dpd" in self.profile.key else "OTO (yellow)"
        answer_in = "Spanish" if language(self._hass) == "es" else "English"
        return (
            "The attached photo shows a pool water comparator test kit with two "
            "tubes of water. Next to each tube are the printed reference colour "
            "strips of its scale, each with its value. One tube measures free "
            f"chlorine with {reagent}; the values of its strips are "
            f"{scales[TUBE_FREE_CHLORINE]} ppm. The other tube measures pH with "
            "phenol red (yellow to magenta); the values of its strips are "
            f"{scales[TUBE_PH]}. For each tube, compare the colour of the liquid "
            "with its own strips in the same photo, find the two strips it lies "
            "between and estimate the value between them. Ignore reflections and "
            "printed text. Give the pH with two decimals at most and the free "
            "chlorine in ppm. Give your confidence from 0 to 1, lower if the "
            "light is uneven, there are reflections or a tube is off its scale. "
            f"Write the notes in {answer_in}, in one short sentence."
        )


AI_STRUCTURE: dict[str, Any] = {
    "ph": {
        "description": "pH of the water read from the phenol red tube",
        "required": True,
        "selector": {"number": {"min": 0, "max": 14, "step": 0.01, "mode": "box"}},
    },
    "free_chlorine": {
        "description": "Free chlorine in ppm read from the chlorine tube",
        "required": True,
        "selector": {"number": {"min": 0, "max": 50, "step": 0.01, "mode": "box"}},
    },
    "confidence": {
        "description": "Confidence in the reading, from 0 to 1",
        "selector": {"number": {"min": 0, "max": 1, "step": 0.01, "mode": "box"}},
    },
    "notes": {
        "description": "One short sentence on the quality of the photo",
        "selector": {"text": {}},
    },
}


def media_id(entry_id: str, photo_id: str) -> str:
    """Media source id of a photo held by PoolWise."""
    return f"media-source://{DOMAIN}/{entry_id}/{photo_id}"


def _write_temporary(data: bytes) -> Path:
    handle, name = tempfile.mkstemp(prefix="poolwise_kit_", suffix=".jpg")
    with os.fdopen(handle, "wb") as file:
        file.write(data)
    return Path(name)


def _remove(path: Path) -> None:
    path.unlink(missing_ok=True)


def _read_file(path: str) -> bytes:
    with open(path, "rb") as file:
        return file.read(MAX_BYTES + 1)


async def async_fetch_image(
    hass: HomeAssistant, entity_id: str | None, media: str | None
) -> bytes:
    """The bytes of a photo from an image or camera entity, or from media.

    ``media`` is a media source id that resolves to a local file, or a path
    Home Assistant is allowed to read.
    """
    if entity_id is not None:
        domain = entity_id.split(".", 1)[0]
        try:
            if domain == "camera":
                from homeassistant.components import camera

                return (await camera.async_get_image(hass, entity_id)).content
            from homeassistant.components import image

            return (await image.async_get_image(hass, entity_id)).content
        except (HomeAssistantError, KeyError) as err:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="kit_photo_source",
                translation_placeholders={"source": entity_id},
            ) from err
    assert media is not None
    path: str | None = media
    if media.startswith("media-source://"):
        from homeassistant.components import media_source

        try:
            resolved = await media_source.async_resolve_media(hass, media, None)
        except (HomeAssistantError, KeyError) as err:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="kit_photo_source",
                translation_placeholders={"source": media},
            ) from err
        path = str(resolved.path) if resolved.path is not None else None
    elif not hass.config.is_allowed_path(media):
        raise ServiceValidationError(
            translation_domain=DOMAIN,
            translation_key="kit_photo_path_not_allowed",
            translation_placeholders={"source": media},
        )
    if path is None:
        raise ServiceValidationError(
            translation_domain=DOMAIN,
            translation_key="kit_photo_source",
            translation_placeholders={"source": media},
        )
    try:
        return await hass.async_add_executor_job(_read_file, path)
    except OSError as err:
        raise ServiceValidationError(
            translation_domain=DOMAIN,
            translation_key="kit_photo_source",
            translation_placeholders={"source": media},
        ) from err
