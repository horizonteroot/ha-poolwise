"""Notifications: a notify action if one is configured, else a persistent one."""

from __future__ import annotations

import logging

from homeassistant.components import persistent_notification
from homeassistant.core import HomeAssistant

_LOGGER = logging.getLogger(__name__)


class Notifier:
    """Send the notifications of one config entry."""

    def __init__(self, hass: HomeAssistant, entry_id: str, service: str | None) -> None:
        """Initialise; ``service`` is like ``notify.mobile_app_phone``."""
        self._hass = hass
        self._entry_id = entry_id
        self._service = (service or "").strip() or None

    async def async_send(self, key: str, title: str, message: str) -> None:
        """Send one notification; ``key`` identifies it (one per key is kept)."""
        if self._service and "." in self._service:
            domain, name = self._service.split(".", 1)
            if self._hass.services.has_service(domain, name):
                try:
                    await self._hass.services.async_call(
                        domain, name, {"title": title, "message": message}
                    )
                except Exception:  # a broken notifier must not stop PoolWise
                    _LOGGER.exception("Could not send the notification %s", key)
                else:
                    return
            else:
                _LOGGER.warning("Notify action %s does not exist", self._service)
        persistent_notification.async_create(
            self._hass,
            message,
            title=title,
            notification_id=f"poolwise_{self._entry_id}_{key}",
        )
