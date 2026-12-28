"""Notifications: a notify action if one is configured, else a persistent one.

Every notice of PoolWise goes through here. Nothing is sent while Home
Assistant is still starting: the notify action (a script, a phone) may not
be loaded yet, so those notices wait in a queue. A notice whose action does
not exist or fails is tried again a few times before it falls back to a
persistent notification.

Nothing is said twice. Each notice has a stable key, and what was sent under
it is remembered across restarts. A notice is sent again only when what it
says really changed (another matter, or an amount more than a fifth away)
or once its reminder is due. Notices that are not critical also wait until
they have stood for a while (those that ask for it: a suggestion that comes
and goes says nothing), keep quiet for a few minutes after a start, and are
limited to a few an hour: the rest go together in one summary. Critical ones
(a safety stop, an interlock, a reading out of range, an empty bottle, a
dosing pump that failed) skip the wait and the limit, never the memory.
"""

from __future__ import annotations

from collections import deque
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta
import logging
import re
from typing import Any

from homeassistant.components import persistent_notification
from homeassistant.const import EVENT_HOMEASSISTANT_STARTED
from homeassistant.core import (
    CALLBACK_TYPE,
    CoreState,
    Event,
    HomeAssistant,
    callback,
)
from homeassistant.helpers.event import async_call_later, async_track_point_in_utc_time
from homeassistant.util import dt as dt_util

from .messages import text

_LOGGER = logging.getLogger(__name__)

# How long to wait before each new attempt once the first one has failed.
RETRY_DELAYS = (30.0, 120.0, 600.0)
# An amount this far from the one that was sent is another notice.
AMOUNT_CHANGE = 0.2
# A critical notice is raised once for each incident by whoever raises it: the
# same one later is another incident, and it is sent. Only one that flickers
# within this time is a repetition.
CRITICAL_REPEAT = timedelta(minutes=10)
HOUR = timedelta(hours=1)
# What is remembered of each key, and shown for the diagnostics.
SENT_KEPT = 200
SENT_FORGOTTEN = timedelta(days=30)
LOG_SENT = 20
LOG_SUPPRESSED = 40
SUMMARY_KEY = "summary"
# Why a notice was not sent.
SUPPRESSED_REPEATED = "repeated"  # the same as the one sent, not due again
SUPPRESSED_UNSTABLE = "unstable"  # gone before it had stood long enough
SUPPRESSED_LIMIT = "limit"  # over the notices of an hour: in the summary
SUPPRESSED_GRACE = "grace"  # held back just after a start
SUPPRESSED_GONE = "gone"  # no longer true when its turn came
# Keys of the notices that wait for nothing: someone has to act now.
CRITICAL = re.compile(
    r"^(interlock_|pump_no_flow$|ph_alarm$|orp_alarm$|blocked_|prime_"
    r"|manual_no_response_|manual_dose_)"
)
_DIGITS = re.compile(r"\d+(?:[.,]\d+)?")


@dataclass(frozen=True)
class NoticeSettings:
    """When a notice may be sent."""

    reminder: timedelta = timedelta(hours=12)  # of a notice that did not change
    stable: timedelta = timedelta(minutes=10)  # a suggestion before it is said
    per_hour: int = 4  # notices that are not critical; 0: no limit
    grace: timedelta = timedelta(minutes=15)  # quiet after a start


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
    critical: bool = False
    reason: str = ""
    amount: float | None = None
    stable: bool = False
    # Since when it has been asked for without a break.
    since: datetime | None = None
    due: datetime | None = None
    held_for: str | None = None
    # The key this notice takes back: what was sent under it may be said again.
    forgets: str | None = None

    def as_dict(self) -> dict[str, Any]:
        """Serialise a notice that has not reached the user."""
        return {
            "title": self.title,
            "message": self.message,
            "critical": self.critical,
            "reason": self.reason,
            "amount": self.amount,
            "stable": self.stable,
            "since": self.since.isoformat() if self.since else None,
            "forgets": self.forgets,
        }


class Notifier:
    """Send the notifications of one config entry."""

    # Off in the tests of everything else: they look at the notices
    # themselves, not at when they may be sent.
    policy = True

    def __init__(
        self,
        hass: HomeAssistant,
        entry_id: str,
        service: str | None,
        settings: NoticeSettings | None = None,
        on_change: Callable[[], None] | None = None,
    ) -> None:
        """Initialise; ``service`` is like ``notify.mobile_app_phone``."""
        self._hass = hass
        self._entry_id = entry_id
        self._service = (service or "").strip() or None
        self.settings = settings or NoticeSettings()
        self._on_change = on_change
        self._waiting: dict[str, _Notice] = {}
        # Asked before a notice that waited is sent: whether what the notice
        # of a key says is still so. None, or True: it is sent.
        self.still_true: Callable[[str], bool] | None = None
        self._started: CALLBACK_TYPE | None = None
        self._warned = False
        self._closed = False
        # Held back: not stable yet, or within the grace of a start.
        self._pending: dict[str, _Notice] = {}
        # What was last sent under each key.
        self._sent: dict[str, dict[str, Any]] = {}
        # When the notices of the last hour that count for its limit went.
        self._hour: list[datetime] = []
        # Those over the limit, for the summary.
        self._overflow: list[dict[str, Any]] = []
        # Those of a summary on its way, and who wants to know it arrived.
        self._summarised: list[dict[str, Any]] = []
        self._told: dict[str, Callable[[], None]] = {}
        self._summary: CALLBACK_TYPE | None = None
        self.log_sent: deque[dict[str, Any]] = deque(maxlen=LOG_SENT)
        self.log_suppressed: deque[dict[str, Any]] = deque(maxlen=LOG_SUPPRESSED)
        # The grace runs from the start of Home Assistant, or from now when
        # only the integration was loaded again. The start is listened for
        # from the first moment: a notifier that only began to listen with
        # its first notice missed a start that had already happened, and
        # its grace never began, so it never ended either.
        self._quiet_from: datetime | None = None
        if hass.state is CoreState.running:
            self._quiet_from = dt_util.utcnow()
        else:
            self._started = hass.bus.async_listen_once(
                EVENT_HOMEASSISTANT_STARTED, self._async_started
            )

    # --- persistence -------------------------------------------------------
    def as_dict(self) -> dict[str, Any]:
        """Serialise what must not be said again after a restart."""
        return {
            "sent": {key: dict(item) for key, item in self._sent.items()},
            "hour": [at.isoformat() for at in self._hour],
            "overflow": [dict(item) for item in (*self._summarised, *self._overflow)],
            # Held back or on their way: whoever raised them will not again.
            "pending": {
                key: notice.as_dict()
                for key, notice in (*self._pending.items(), *self._waiting.items())
                if key != SUMMARY_KEY
            },
            "log_sent": list(self.log_sent),
            "log_suppressed": list(self.log_suppressed),
        }

    def load(self, data: dict[str, Any] | None) -> None:
        """Restore."""
        if not data:
            return
        self._sent = {key: dict(item) for key, item in data.get("sent", {}).items()}
        self._hour = [datetime.fromisoformat(at) for at in data.get("hour", [])]
        self._overflow = [dict(item) for item in data.get("overflow", [])]
        self.log_sent.extend(data.get("log_sent", []))
        self.log_suppressed.extend(data.get("log_suppressed", []))
        now = dt_util.utcnow()
        if self._overflow:
            self._schedule_summary(now)
        for key, item in data.get("pending", {}).items():
            since = item.get("since")
            notice = _Notice(
                item["title"],
                item["message"],
                critical=bool(item.get("critical")),
                reason=item.get("reason", ""),
                amount=item.get("amount"),
                stable=bool(item.get("stable")),
                since=datetime.fromisoformat(since) if since else now,
                forgets=item.get("forgets"),
            )
            if notice.critical:
                self._hass.async_create_task(
                    self._async_deliver(key, notice), f"poolwise notification {key}"
                )
            else:
                self._pending[key] = notice
                self._hold(key, notice, now)

    def attributes(self) -> dict[str, Any]:
        """What was sent and what was not, and why: for the diagnostics."""
        settings = self.settings
        now = dt_util.utcnow()
        quiet = self._quiet_until()
        return {
            "sent": list(self.log_sent),
            "suppressed": list(self.log_suppressed),
            "pending": [
                {
                    "key": key,
                    "title": notice.title,
                    "since": notice.since.isoformat() if notice.since else None,
                    "due": notice.due.isoformat() if notice.due else None,
                    "reason": notice.held_for,
                }
                for key, notice in self._pending.items()
            ],
            "summary": [item["title"] for item in self._overflow],
            "sent_last_hour": len([at for at in self._hour if now - at < HOUR]),
            "per_hour": settings.per_hour,
            "reminder_hours": settings.reminder.total_seconds() / 3600.0,
            "stable_minutes": settings.stable.total_seconds() / 60.0,
            "grace_minutes": settings.grace.total_seconds() / 60.0,
            "quiet_until": quiet.isoformat() if quiet and quiet > now else None,
        }

    @property
    def last_sent(self) -> datetime | None:
        """When the last notice went."""
        if not self.log_sent:
            return None
        return datetime.fromisoformat(self.log_sent[-1]["at"])

    # --- what may be sent --------------------------------------------------
    @staticmethod
    def _matter(title: str, message: str) -> str:
        """What a notice is about: its words, whatever its figures."""
        return _DIGITS.sub("#", f"{title}\n{message}")

    def _same(self, key: str, notice: _Notice) -> bool:
        """Whether a notice says what was already sent under its key."""
        last = self._sent.get(key)
        if last is None:
            return False
        return self._alike(
            last.get("reason"), last.get("amount"), notice.reason, notice.amount
        )

    @staticmethod
    def _alike(
        said: str | None, before: float | None, reason: str, amount: float | None
    ) -> bool:
        """The same reason, and an amount within a fifth."""
        if said != reason:
            return False
        if before is None and amount is None:
            return True
        if before is None or amount is None:
            return False
        if before == amount:
            return True
        return abs(amount - before) <= AMOUNT_CHANGE * abs(before)

    def _repeated(self, key: str, notice: _Notice, now: datetime) -> bool:
        """The same as the one sent, and its reminder is not due yet."""
        if not self._same(key, notice):
            return False
        sent = datetime.fromisoformat(self._sent[key]["at"])
        if notice.critical:
            return now - sent < CRITICAL_REPEAT
        reminder = self.settings.reminder
        # No reminder: what was said is never said again.
        return reminder <= timedelta(0) or now - sent < reminder

    def wants(self, key: str, reason: str, amount: float | None) -> bool:
        """Whether a notice that stands has something to say now.

        It changed since it was sent, or its reminder is due; and it is not
        already held back, or on its way, saying the same.
        """
        for notices in (self._waiting, self._pending):
            if (held := notices.get(key)) is not None:
                return not self._alike(held.reason, held.amount, reason, amount)
        notice = _Notice("", "", reason=reason, amount=amount)
        return not self._repeated(key, notice, dt_util.utcnow())

    def _suppressed(self, key: str, title: str, why: str, now: datetime) -> None:
        last = self.log_suppressed[-1] if self.log_suppressed else None
        if last and last["key"] == key and last["reason"] == why:
            # The same again: counted, not listed a hundred times.
            last["count"] = int(last.get("count", 1)) + 1
            last["at"] = now.isoformat()
            return
        self.log_suppressed.append(
            {"key": key, "at": now.isoformat(), "title": title, "reason": why}
        )

    def _quiet_until(self) -> datetime | None:
        """Until when only critical notices go; None: not started yet."""
        if self._quiet_from is None:
            if self._hass.state is not CoreState.running:
                return None
            # Running, and the start was never heard of: the grace runs
            # from now rather than not at all.
            self._quiet_from = dt_util.utcnow()
        return self._quiet_from + self.settings.grace

    def _changed(self) -> None:
        if self._on_change is not None and not self._closed:
            self._on_change()

    def forget(self, key: str) -> None:
        """What was sent under a key no longer stands: it may be said again."""
        self._sent.pop(key, None)

    def sent(self, key: str) -> dict[str, Any] | None:
        """What was last sent under a key, if anything.

        One that waits for the summary has not reached the user yet.
        """
        for item in self._overflow:
            if item["key"] == key:
                before: dict[str, Any] | None = item.get("before")
                return before
        return self._sent.get(key)

    def _stands(self, key: str) -> bool:
        """Whether what a notice that waited says is still so."""
        if self.still_true is None:
            return True
        try:
            return bool(self.still_true(key))
        except Exception:
            _LOGGER.exception("Could not check whether notice %s still stands", key)
            return True

    @callback
    def async_cancel(self, key: str, why: str = SUPPRESSED_UNSTABLE) -> bool:
        """What a notice held back was about is gone: it is not sent.

        True when there was one. A notice already sent, or on its way, is
        not taken back.
        """
        now = dt_util.utcnow()
        gone = False
        for item in [item for item in self._overflow if item["key"] == key]:
            # It waited for the summary: as if it had never been said.
            self._overflow.remove(item)
            self._told.pop(key, None)
            self._sent.pop(key, None)
            if item.get("before"):
                self._sent[key] = item["before"]
            self._suppressed(key, item["title"], why, now)
            gone = True
        notice = self._pending.pop(key, None)
        if notice is None:
            return gone
        if notice.cancel is not None:
            notice.cancel()
        self._suppressed(key, notice.title, why, now)
        return True

    async def async_send(
        self,
        key: str,
        title: str,
        message: str,
        *,
        on_sent: Callable[[], None] | None = None,
        on_fallback: Callable[[], None] | None = None,
        critical: bool = False,
        reason: str | None = None,
        amount: float | None = None,
        stable: bool = False,
        forgets: str | None = None,
    ) -> None:
        """Send one notification; ``key`` identifies it (one per key is kept).

        ``on_sent`` is called once the notice has really been delivered, and
        ``on_fallback`` when the notify action never worked and the notice
        ended as a persistent notification.

        ``reason`` says what the notice is about when its words do not (they
        carry figures that move); ``amount`` is the amount it asks for. With
        the same reason and an amount within a fifth it is the same notice.
        ``stable`` is for what may be gone in a moment: it is sent once it
        has stood for a while, unless ``async_cancel`` is called first.
        ``forgets`` is the key of the notice this one takes back.
        """
        if self._closed:
            return
        critical = critical or bool(CRITICAL.match(key))
        notice = _Notice(
            title,
            message,
            on_sent,
            on_fallback,
            critical=critical,
            reason=reason if reason is not None else self._matter(title, message),
            amount=amount,
            stable=stable,
            forgets=forgets,
        )
        waiting = self._waiting.get(key)
        if waiting is not None:
            # A newer text for a notice still on its way: same attempts.
            waiting.title, waiting.message = title, message
            waiting.on_sent, waiting.on_fallback = on_sent, on_fallback
            waiting.reason, waiting.amount = notice.reason, notice.amount
            waiting.forgets = notice.forgets
            return
        if not self.policy:
            await self._async_deliver(key, notice)
            return
        now = dt_util.utcnow()
        if self._repeated(key, notice, now):
            self._suppressed(key, title, SUPPRESSED_REPEATED, now)
            held = self._pending.pop(key, None)
            if held is not None and held.cancel is not None:
                held.cancel()  # back to what was already said
            return
        if critical:
            await self._async_deliver(key, notice)
            return
        held = self._pending.get(key)
        if held is not None:
            # Still held back: the newer text, the same wait.
            if held.cancel is not None:
                held.cancel()
            notice.since = held.since
            notice.held_for = held.held_for
        else:
            notice.since = now
        self._pending[key] = notice
        self._hold(key, notice, now)

    def _hold(self, key: str, notice: _Notice, now: datetime) -> None:
        """Send a notice that is not critical when it may be sent."""
        notice.cancel = None
        due = now
        why: str | None = None
        if notice.stable and notice.since is not None:
            stable = notice.since + self.settings.stable
            if stable > due:
                due, why = stable, SUPPRESSED_UNSTABLE
        quiet = self._quiet_until()
        if quiet is None:
            # Home Assistant is still starting: the grace has not begun.
            if notice.held_for != SUPPRESSED_GRACE:
                self._suppressed(key, notice.title, SUPPRESSED_GRACE, now)
            notice.held_for, notice.due = SUPPRESSED_GRACE, None
            if self._started is None:
                self._started = self._hass.bus.async_listen_once(
                    EVENT_HOMEASSISTANT_STARTED, self._async_started
                )
            return
        if quiet > due:
            due, why = quiet, SUPPRESSED_GRACE
            if notice.held_for != SUPPRESSED_GRACE:
                self._suppressed(key, notice.title, SUPPRESSED_GRACE, now)
        notice.held_for, notice.due = why, due
        if due <= now:
            self._release(key, notice, now)
            return

        @callback
        def _due(moment: datetime) -> None:
            if self._closed or self._pending.get(key) is not notice:
                return
            self._hold(key, notice, moment)

        notice.cancel = async_track_point_in_utc_time(self._hass, _due, due)

    def _release(self, key: str, notice: _Notice, now: datetime) -> None:
        """A notice has waited long enough: send it, or keep it for the summary.

        Not when it waited and what it says is no longer so: a probe that
        is trusted again, a task that was closed meanwhile.
        """
        self._pending.pop(key, None)
        if notice.since is not None and now > notice.since and not self._stands(key):
            self._suppressed(key, notice.title, SUPPRESSED_GONE, now)
            self._changed()
            return
        self._hour = [at for at in self._hour if now - at < HOUR]
        limit = self.settings.per_hour
        if limit > 0 and len(self._hour) >= limit:
            self._suppressed(key, notice.title, SUPPRESSED_LIMIT, now)
            before = self.sent(key)
            self._overflow = [item for item in self._overflow if item["key"] != key]
            self._overflow.append(
                {
                    "key": key,
                    "at": now.isoformat(),
                    "title": notice.title,
                    "message": notice.message,
                    "forgets": notice.forgets,
                    "before": before,
                }
            )
            self._told.pop(key, None)
            if notice.on_sent is not None:
                self._told[key] = notice.on_sent
            # It will be said, in the summary: not asked for again meanwhile.
            self._remember(key, notice, now)
            self._schedule_summary(now)
            self._changed()
            return
        self._hour.append(now)
        self._hass.async_create_task(
            self._async_deliver(key, notice), f"poolwise notification {key}"
        )

    def _schedule_summary(self, now: datetime) -> None:
        if self._summary is not None or self._closed:
            return
        recent = [at for at in self._hour if now - at < HOUR]
        due = (min(recent) + HOUR) if recent else now

        @callback
        def _due(moment: datetime) -> None:
            self._summary = None
            self._send_summary(moment)

        self._summary = async_track_point_in_utc_time(self._hass, _due, due)

    def _send_summary(self, now: datetime) -> None:
        """The hour is over: what did not fit in it goes as one notice."""
        if self._closed:
            return
        for key in [item["key"] for item in self._overflow]:
            if not self._stands(key):
                self.async_cancel(key, SUPPRESSED_GONE)
        if not self._overflow:
            self._changed()
            return
        items = self._summarised = [*self._summarised, *self._overflow]
        self._overflow = []
        hass = self._hass
        body = "\n\n".join(f"{item['title']}\n{item['message']}" for item in items)
        notice = _Notice(
            text(hass, "notice_summary_title", count=len(items)),
            text(hass, "notice_summary", notices=body),
            on_sent=self._summary_sent,
            reason=now.isoformat(),
        )
        self._hour = [at for at in self._hour if now - at < HOUR]
        self._hour.append(now)
        hass.async_create_task(
            self._async_deliver(SUMMARY_KEY, notice), "poolwise notification summary"
        )

    def _summary_sent(self) -> None:
        """The summary was delivered, and with it each notice in it."""
        for item in self._summarised:
            if (told := self._told.pop(item["key"], None)) is not None:
                told()

    def _remember(self, key: str, notice: _Notice, now: datetime) -> None:
        self._sent.pop(key, None)
        self._sent[key] = {
            "at": now.isoformat(),
            "title": notice.title,
            "reason": notice.reason,
            "amount": notice.amount,
        }
        oldest = now - SENT_FORGOTTEN
        self._sent = {
            other: item
            for other, item in self._sent.items()
            if datetime.fromisoformat(item["at"]) >= oldest
        }
        while len(self._sent) > SENT_KEPT:
            del self._sent[next(iter(self._sent))]

    async def _async_deliver(self, key: str, notice: _Notice) -> None:
        """Hand a notice to the notify action, once Home Assistant runs."""
        waiting = self._waiting.get(key)
        if waiting is not None:
            waiting.title, waiting.message = notice.title, notice.message
            waiting.on_sent, waiting.on_fallback = notice.on_sent, notice.on_fallback
            waiting.reason, waiting.amount = notice.reason, notice.amount
            waiting.forgets = notice.forgets
            return
        self._waiting[key] = notice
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
        now = dt_util.utcnow()
        self._quiet_from = now
        for key, notice in list(self._pending.items()):
            if notice.cancel is None:
                self._hold(key, notice, now)
        for key, notice in list(self._waiting.items()):
            if notice.attempts == 0 and not notice.sending:
                await self._async_attempt(key, notice)

    async def _async_attempt(self, key: str, notice: _Notice) -> None:
        if self._closed or self._waiting.get(key) is not notice or notice.sending:
            return
        if self._service is None or "." not in self._service:
            # No notify action: the persistent notification is the notice.
            self._persistent(key, notice)
            self._done(key, notice, notice.on_sent)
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
            self._done(key, notice, notice.on_sent)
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
        self._done(key, notice, notice.on_fallback)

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

    def _done(self, key: str, notice: _Notice, then: Callable[[], None] | None) -> None:
        """A notice reached the user, by the action or as a persistent one."""
        self._waiting.pop(key, None)
        now = dt_util.utcnow()
        self._remember(key, notice, now)
        if notice.forgets is not None:
            self.forget(notice.forgets)
        self.log_sent.append(
            {
                "key": key,
                "at": now.isoformat(),
                "title": notice.title,
                "critical": notice.critical,
            }
        )
        if then is not None:
            then()
        if key == SUMMARY_KEY:
            for item in self._summarised:
                if item.get("forgets"):
                    self.forget(item["forgets"])
            self._summarised = []
        self._changed()

    @callback
    def async_close(self) -> None:
        """Forget what was waiting (the entry is unloaded)."""
        self._closed = True
        if self._started is not None:
            self._started()
            self._started = None
        for notice in (*self._waiting.values(), *self._pending.values()):
            if notice.cancel is not None:
                notice.cancel()
        self._waiting.clear()
        self._pending.clear()
        if self._summary is not None:
            self._summary()
            self._summary = None
