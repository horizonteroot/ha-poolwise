"""The images PoolWise holds as media, for the AI task that looks at them.

An AI task takes its attachments as media source ids. The photo of the test
kit, and the two images of the pool cleaner, are media only while the AI
task is looking at them: nothing can be browsed here, and an id resolves to
the temporary file of that moment.
"""

from __future__ import annotations

from homeassistant.components.media_source import (
    BrowseMediaSource,
    MediaSource,
    MediaSourceItem,
    PlayMedia,
    Unresolvable,
)
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant

from .const import DOMAIN
from .kit_photo import JPEG_TYPE


async def async_get_media_source(hass: HomeAssistant) -> PoolWiseMediaSource:
    """Set up the media source."""
    return PoolWiseMediaSource(hass)


class PoolWiseMediaSource(MediaSource):
    """The photo of the test kit being read."""

    name = "PoolWise"

    def __init__(self, hass: HomeAssistant) -> None:
        """Initialise."""
        super().__init__(DOMAIN)
        self.hass = hass

    async def async_resolve_media(self, item: MediaSourceItem) -> PlayMedia:
        """The temporary file of a photo, while the AI task reads it."""
        entry_id, _, photo_id = item.identifier.partition("/")
        entry = self.hass.config_entries.async_get_entry(entry_id)
        if (
            entry is None
            or entry.domain != DOMAIN
            or entry.state is not ConfigEntryState.LOADED
        ):
            raise Unresolvable("Unknown PoolWise entry")
        coordinator = entry.runtime_data
        path = coordinator.kit_photo.file_of(photo_id) or coordinator.suction.file_of(
            photo_id
        )
        if path is None:
            raise Unresolvable("The photo is not being read")
        return PlayMedia("", JPEG_TYPE, path=path)

    async def async_browse_media(self, item: MediaSourceItem) -> BrowseMediaSource:
        """Nothing to browse."""
        return BrowseMediaSource(
            domain=DOMAIN,
            identifier=None,
            media_class="directory",
            media_content_type="image",
            title=self.name,
            can_play=False,
            can_expand=False,
            children=[],
        )
