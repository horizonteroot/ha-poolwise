"""Notifications: a notify action if one is configured, else a persistent one.

Every notice of PoolWise goes through here. Nothing is sent while Home
Assistant is still starting: the notify action (a script, a phone) may not
be loaded yet, so those notices wait in a queue. A notice whose action does
not exist or fails is tried again a few times before it falls back to a
persistent notification.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
import logging

from homeassistant.components import persistent_notification
from homeassistant.const import EVENT_HOMEASSISTANT_STARTED
from homeassistant.core import (
    CALLBACK_TYPE,
    CoreState,
    Event,
    HomeAssistant,
    callback,
)
from homeassistant.helpers.event import async_call_later

_LOGGER = logging.getLogger(__name__)

# How long to wait before each new attempt once the first one has failed.
RETRY_DELAYS = (30.0, 120.0, 600.0)


@dataclass
class _Notice:
    """A notice that has not been delivered yet."""

    title: str
    message: str
    on_sent: Callable[[], None] | None = None
    on_fallback: Callable[[], None] | None = None
    attempts: int = 0
    cancel: CALLBACK_TYPE | None = None
    sending: bool = False


class Notifier:
    """Send the notifications of one config entry."""

    def __init__(self, hass: HomeAssistant, entry_id: str, service: str | None) -> None:
        """Initialise; ``service`` is like ``notify.mobile_app_phone``."""
        self._hass = hass
        self._entry_id = entry_id
        self._service = (service or "").strip() or None
        self._waiting: dict[str, _Notice] = {}
        self._started: CALLBACK_TYPE | None = None
        self._warned = False
        self._closed = False

    async def async_send(
        self,
        key: str,
        title: str,
        message: str,
        *,
        on_sent: Callable[[], None] | None = None,
        on_fallback: Callable[[], None] | None = None,
    ) -> None:
        """Send one notification; ``key`` identifies it (one per key is kept).

        ``on_sent`` is called once the notice has really been delivered, and
        ``on_fallback`` when the notify action never worked and the notice
        ended as a persistent notification.
        """
        if self._closed:
            return
        waiting = self._waiting.get(key)
        if waiting is not None:
            # A newer text for a notice still on its way: same attempts.
            waiting.title, waiting.message = title, message
            waiting.on_sent, waiting.on_fallback = on_sent, on_fallback
            return
        notice = self._waiting[key] = _Notice(title, message, on_sent, on_fallback)
        if self._hass.state is not CoreState.running:
            if self._started is None:
                self._started = self._hass.bus.async_listen_once(
                    EVENT_HOMEASSISTANT_STARTED, self._async_started
                )
            return
        await self._async_attempt(key, notice)

    async def _async_started(self, _event: Event) -> None:
        """Home Assistant has started: send what was waiting for it."""
        self._started = None
        for key, notice in list(self._waiting.items()):
            if notice.attempts == 0 and not notice.sending:
                await self._async_attempt(key, notice)

    async def _async_attempt(self, key: str, notice: _Notice) -> None:
        if self._closed or self._waiting.get(key) is not notice or notice.sending:
            return
        if self._service is None or "." not in self._service:
            # No notify action: the persistent notification is the notice.
            self._persistent(key, notice)
            self._done(key, notice.on_sent)
            return
        notice.sending = True
        try:
            error = await self._async_call(notice)
        finally:
            notice.sending = False
        if self._closed or self._waiting.get(key) is not notice:
            return
        if error is None:
            self._warned = False
            self._done(key, notice.on_sent)
            return
        if notice.attempts < len(RETRY_DELAYS):
            delay = RETRY_DELAYS[notice.attempts]
            notice.attempts += 1
            _LOGGER.debug(
                "Notification %s not sent (%s): trying again in %d s",
                key,
                error,
                delay,
            )

            @callback
            def _due(_now: datetime) -> None:
                self._retry(key, notice)

            notice.cancel = async_call_later(self._hass, delay, _due)
            return
        if not self._warned:
            self._warned = True
            _LOGGER.warning(
                "Notify action %s is not working (%s): the notifications are "
                "shown in Home Assistant instead",
                self._service,
                error,
            )
        self._persistent(key, notice)
        self._done(key, notice.on_fallback)

    async def _async_call(self, notice: _Notice) -> str | None:
        """Call the notify action; the reason it failed, None if it worked."""
        assert self._service is not None
        domain, name = self._service.split(".", 1)
        if not self._hass.services.has_service(domain, name):
            return "it does not exist"
        try:
            await self._hass.services.async_call(
                domain,
                name,
                {"title": notice.title, "message": notice.message},
                blocking=True,
            )
        except Exception as err:  # a broken notifier must not stop PoolWise
            return str(err) or type(err).__name__
        return None

    @callback
    def _retry(self, key: str, notice: _Notice) -> None:
        notice.cancel = None
        if self._closed or self._waiting.get(key) is not notice:
            return
        self._hass.async_create_task(
            self._async_attempt(key, notice), f"poolwise notification {key}"
        )

    def _persistent(self, key: str, notice: _Notice) -> None:
        persistent_notification.async_create(
            self._hass,
            notice.message,
            title=notice.title,
            notification_id=f"poolwise_{self._entry_id}_{key}",
        )

    def _done(self, key: str, then: Callable[[], None] | None) -> None:
        self._waiting.pop(key, None)
        if then is not None:
            then()

    @callback
    def async_close(self) -> None:
        """Forget what was waiting (the entry is unloaded)."""
        self._closed = True
        if self._started is not None:
            self._started()
            self._started = None
        for notice in self._waiting.values():
            if notice.cancel is not None:
                notice.cancel()
        self._waiting.clear()
