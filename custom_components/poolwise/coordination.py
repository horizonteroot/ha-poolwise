"""The session with SolarSplit (docs/coordination-protocol.md), PoolWise's side.

PoolWise is a participant with the ``switched`` profile: it manages the
filtration pump, a relay load of SolarSplit. This module only keeps the
session (hello, heartbeat, bye, the mode states) and carries the data
messages; what PoolWise does with them is in ``pump_link.py``.

Nothing is imported from SolarSplit: the two only exchange events on the
Home Assistant bus. PoolWise talks to SolarSplit and to nobody else: every
message whose sender is not ``solarsplit`` is ignored.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import dataclass
from datetime import datetime, timedelta
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import CALLBACK_TYPE, Event, HomeAssistant, callback
from homeassistant.helpers import entity_registry as er, issue_registry as ir
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.util import dt as dt_util

_LOGGER = logging.getLogger(__name__)

EVENT_COORDINATION = "energy_coordination"
COORDINATOR_DOMAIN = "solarsplit"
PROTOCOL_VERSIONS: tuple[int, ...] = (1,)
PROFILE_SWITCHED = "switched"
HEARTBEAT_INTERVAL = timedelta(seconds=60)
HEARTBEAT_TIMEOUT = timedelta(minutes=5)

MESSAGE_HELLO = "hello"
MESSAGE_HEARTBEAT = "heartbeat"
MESSAGE_BYE = "bye"

# What PoolWise sends.
MESSAGE_LOAD_NEED = "load_need"
MESSAGE_URGENCY = "urgency"
MESSAGE_RUN_REQUEST = "run_request"
MESSAGE_HOLD = "hold"
MESSAGE_SAFETY_STOP = "safety_stop"
# What SolarSplit sends.
MESSAGE_LOAD_STATE = "load_state"
MESSAGE_LOAD_PLAN = "load_plan"
MESSAGE_STOP_NOTICE = "stop_notice"
MESSAGE_REQUEST_RESULT = "request_result"
MESSAGE_SOLAR_STATE = "solar_state"

OWN_MESSAGES: tuple[str, ...] = (
    MESSAGE_LOAD_NEED,
    MESSAGE_URGENCY,
    MESSAGE_RUN_REQUEST,
    MESSAGE_HOLD,
    MESSAGE_SAFETY_STOP,
)
PEER_MESSAGES: tuple[str, ...] = (
    MESSAGE_LOAD_STATE,
    MESSAGE_LOAD_PLAN,
    MESSAGE_STOP_NOTICE,
    MESSAGE_REQUEST_RESULT,
    MESSAGE_SOLAR_STATE,
)
CAPABILITIES: tuple[str, ...] = (*OWN_MESSAGES, *PEER_MESSAGES)
# Answers and notices: acted on when they arrive, not kept as the last value.
EVENT_MESSAGES: tuple[str, ...] = (MESSAGE_STOP_NOTICE, MESSAGE_REQUEST_RESULT)

MIN_SEND_INTERVAL = timedelta(seconds=60)
SEND_TOLERANCE = timedelta(seconds=5)
SEND_EVERY = timedelta(minutes=15)

STATE_INDEPENDENT = "independent"
STATE_PROPOSED = "proposed"
STATE_COOPERATIVE = "cooperative"
STATE_DEGRADED = "degraded"
STATES = [STATE_INDEPENDENT, STATE_PROPOSED, STATE_COOPERATIVE, STATE_DEGRADED]

ISSUE_AVAILABLE = "cooperative_available"
ISSUE_INCOMPATIBLE = "coordination_incompatible"

_PRESENT = (ConfigEntryState.LOADED, ConfigEntryState.SETUP_IN_PROGRESS)


@dataclass
class Peer:
    """A SolarSplit entry, as its last hello described it."""

    entry_id: str
    versions: tuple[int, ...]
    version: int | None  # agreed version; None: none in common
    capabilities: tuple[str, ...]
    cooperative: bool
    entities: tuple[str, ...]
    same_device: bool
    last_seen: datetime
    maintenance: bool = False
    stale: bool = False  # no heartbeat for HEARTBEAT_TIMEOUT, or a bye


class Coordination:
    """PoolWise's session with SolarSplit."""

    def __init__(
        self,
        hass: HomeAssistant,
        *,
        domain: str,
        entry_id: str,
        cooperative: bool,
        entities: Callable[[], Iterable[str]],
        on_message: Callable[[str, dict[str, Any]], None] | None = None,
        on_change: Callable[[], None] | None = None,
    ) -> None:
        """Set up the session; nothing is sent until ``async_start``."""
        self.hass = hass
        self.domain = domain
        self.entry_id = entry_id
        self.cooperative = cooperative
        self._entities = entities
        self._on_message = on_message
        self._on_change = on_change
        self.state = STATE_INDEPENDENT
        self.peer: Peer | None = None
        self.last_heartbeat: datetime | None = None
        self.last_message: dict[str, Any] | None = None
        self._was_cooperative = False
        self._seq = 0
        self._greeted: set[str] = set()
        self._sent: dict[str, tuple[dict[str, Any], datetime]] = {}
        self._received: dict[str, tuple[dict[str, Any], datetime]] = {}
        self._unsubs: list[CALLBACK_TYPE] = []
        self._issues: set[str] = set()

    # --- life cycle --------------------------------------------------------
    @callback
    def async_start(self) -> None:
        """Listen, start the heartbeat and greet SolarSplit if it is loaded."""
        self._unsubs.append(
            self.hass.bus.async_listen(EVENT_COORDINATION, self._handle_event)
        )
        self._unsubs.append(
            async_track_time_interval(self.hass, self._tick, HEARTBEAT_INTERVAL)
        )
        self._greet()
        self._update()

    @callback
    def async_stop(self) -> None:
        """Say bye, stop listening and remove the issues."""
        if self.peer is not None and not self.peer.stale:
            self._send(MESSAGE_BYE, {}, to=self.peer.entry_id)
        for unsub in self._unsubs:
            unsub()
        self._unsubs.clear()
        for issue_id in self._issues:
            ir.async_delete_issue(self.hass, self.domain, issue_id)
        self._issues.clear()

    # --- public view -------------------------------------------------------
    @property
    def is_cooperative(self) -> bool:
        """Whether the session is cooperative now."""
        return self.state == STATE_COOPERATIVE

    def can_send(self, kind: str) -> bool:
        """Whether a data message goes out: cooperative and announced by both."""
        return (
            self.state == STATE_COOPERATIVE
            and self.peer is not None
            and kind in OWN_MESSAGES
            and kind in self.peer.capabilities
        )

    def publish(
        self,
        kind: str,
        payload: dict[str, Any],
        *,
        every: timedelta = SEND_EVERY,
        changed: Callable[[dict[str, Any], dict[str, Any]], bool] | None = None,
    ) -> bool:
        """Send a data message when it changed enough, or ``every`` so often."""
        if not self.can_send(kind):
            return False
        now = dt_util.utcnow()
        if (last := self._sent.get(kind)) is not None:
            previous, at = last
            age = now - at + SEND_TOLERANCE
            moved = (
                previous != payload if changed is None else changed(previous, payload)
            )
            if not ((moved and age >= MIN_SEND_INTERVAL) or age >= every):
                return False
        self._send_data(kind, payload)
        self._sent[kind] = (payload, now)
        return True

    def send(self, kind: str, payload: dict[str, Any]) -> bool:
        """Send a request at once; False when it cannot go out."""
        if not self.can_send(kind):
            return False
        self._send_data(kind, payload)
        return True

    def received(self, kind: str) -> dict[str, Any] | None:
        """Last payload of a type from SolarSplit; None outside cooperative."""
        if self.state != STATE_COOPERATIVE:
            return None
        found = self._received.get(kind)
        return None if found is None else found[0]

    def attributes(self) -> dict[str, Any]:
        """Attributes of the Coordination sensor."""
        peer = self.peer
        return {
            "agreed_version": None if peer is None else peer.version,
            "last_heartbeat": (
                None if self.last_heartbeat is None else self.last_heartbeat.isoformat()
            ),
            "last_message": self.last_message,
            "peer": (
                None
                if peer is None
                else {"domain": COORDINATOR_DOMAIN, "entry_id": peer.entry_id}
            ),
            "peer_cooperative": None if peer is None else peer.cooperative,
            "cooperative_enabled": self.cooperative,
            "data_received": {
                kind: at.isoformat() for kind, (_, at) in sorted(self._received.items())
            },
        }

    def diagnostics(self) -> dict[str, Any]:
        """Data for the downloadable diagnostics."""
        peer = self.peer
        return {
            "state": self.state,
            **self.attributes(),
            "entities": sorted(self._own_entities()),
            "peer_detail": None
            if peer is None
            else {
                "versions": list(peer.versions),
                "capabilities": list(peer.capabilities),
                "entities": list(peer.entities),
                "same_device": peer.same_device,
                "stale": peer.stale,
                "maintenance": peer.maintenance,
            },
            "data_sent": {
                kind: {"time": at.isoformat(), "payload": payload}
                for kind, (payload, at) in sorted(self._sent.items())
            },
        }

    # --- messages ----------------------------------------------------------
    def _send(self, kind: str, payload: dict[str, Any], to: str | None = None) -> None:
        version = self.peer.version if self.peer is not None else None
        self.hass.bus.async_fire(
            EVENT_COORDINATION,
            {
                "protocol": (
                    max(PROTOCOL_VERSIONS) if kind == MESSAGE_HELLO else (version or 1)
                ),
                "type": kind,
                "sender": self.domain,
                "entry_id": self.entry_id,
                "to": to,
                "sent_at": dt_util.utcnow().isoformat(),
                "payload": payload,
            },
        )

    def _send_data(self, kind: str, payload: dict[str, Any]) -> None:
        assert self.peer is not None
        self._send(kind, payload, to=self.peer.entry_id)

    def _hello(self, reply: bool) -> dict[str, Any]:
        return {
            "versions": list(PROTOCOL_VERSIONS),
            "capabilities": list(CAPABILITIES),
            "cooperative": self.cooperative,
            "regulator_entities": sorted(self._own_entities()),
            "profile": PROFILE_SWITCHED,
            "reply": reply,
        }

    def _greet(self) -> None:
        """Greet every loaded SolarSplit entry not greeted since it was loaded."""
        present = {
            entry.entry_id: entry.state
            for entry in self.hass.config_entries.async_entries(COORDINATOR_DOMAIN)
            if entry.state in _PRESENT
        }
        self._greeted &= set(present)
        for entry_id in sorted(set(present) - self._greeted):
            # One that is still being set up may not be listening yet: it is
            # greeted again once it is loaded.
            if present[entry_id] is ConfigEntryState.LOADED:
                self._greeted.add(entry_id)
            self._send(MESSAGE_HELLO, self._hello(reply=False), to=entry_id)

    @callback
    def _handle_event(self, event: Event) -> None:
        data = event.data
        sender, entry_id, kind = (
            data.get("sender"),
            data.get("entry_id"),
            data.get("type"),
        )
        if sender != COORDINATOR_DOMAIN or not isinstance(entry_id, str):
            return  # PoolWise only talks to SolarSplit
        if data.get("to") not in (None, self.entry_id):
            return
        if entry_id not in self._peers():
            return  # not a loaded SolarSplit entry
        payload = data.get("payload") if isinstance(data.get("payload"), dict) else {}
        now = dt_util.utcnow()
        if kind == MESSAGE_HELLO:
            self._on_hello(entry_id, payload, now)
        elif kind == MESSAGE_HEARTBEAT:
            self._on_heartbeat(entry_id, payload, now)
        elif kind == MESSAGE_BYE:
            if self.peer is not None and self.peer.entry_id == entry_id:
                self.peer.stale = True
        elif kind in PEER_MESSAGES:
            peer = self.peer
            if (
                peer is None
                or peer.entry_id != entry_id
                or peer.stale
                or peer.version is None
                or not peer.same_device
            ):
                return
            if kind not in EVENT_MESSAGES:
                self._received[kind] = (payload, now)
        else:
            return  # a message type of a later version
        self.last_message = {"type": kind, "sender": sender, "time": now.isoformat()}
        self._update()
        if (
            kind in PEER_MESSAGES
            and self.state == STATE_COOPERATIVE
            and self._on_message is not None
        ):
            self._on_message(kind, payload)

    def _on_hello(self, entry_id: str, payload: dict[str, Any], now: datetime) -> None:
        versions = tuple(v for v in payload.get("versions", ()) if isinstance(v, int))
        common = set(versions) & set(PROTOCOL_VERSIONS)
        entities = tuple(
            e for e in payload.get("regulator_entities", ()) if isinstance(e, str)
        )
        peer = Peer(
            entry_id=entry_id,
            versions=versions,
            version=max(common) if common else None,
            capabilities=tuple(str(c) for c in payload.get("capabilities", ())),
            cooperative=bool(payload.get("cooperative", False)),
            entities=entities,
            same_device=self._same_device(entities),
            last_seen=now,
        )
        current = self.peer
        if (
            current is not None
            and current.entry_id != entry_id
            and current.same_device
            and not current.stale
            and not peer.same_device
        ):
            # Another SolarSplit entry that does not manage the pump.
            if not payload.get("reply", False):
                self._send(MESSAGE_HELLO, self._hello(reply=True), to=entry_id)
            return
        # A hello opens or renews the session: everything is sent again, and
        # what was received before is dropped until it comes again.
        self.peer = peer
        self._sent.clear()
        self._received.clear()
        self._greeted.add(entry_id)
        if not payload.get("reply", False):
            self._send(MESSAGE_HELLO, self._hello(reply=True), to=entry_id)

    def _on_heartbeat(
        self, entry_id: str, payload: dict[str, Any], now: datetime
    ) -> None:
        peer = self.peer
        if peer is None or peer.entry_id != entry_id or peer.stale:
            # No session with it, or a lost one: a new hello restores it.
            self._send(MESSAGE_HELLO, self._hello(reply=False), to=entry_id)
            return
        peer.last_seen = now
        peer.cooperative = bool(payload.get("cooperative", peer.cooperative))
        peer.maintenance = bool(payload.get("maintenance", False))
        self.last_heartbeat = now

    @callback
    def _tick(self, now: datetime) -> None:
        """Every 60 s: the heartbeat, the peer's silence and new peers."""
        peer = self.peer
        if peer is not None:
            if peer.entry_id not in self._peers():
                peer.stale = True
            elif not peer.stale and peer.version is not None and peer.same_device:
                if dt_util.utcnow() - peer.last_seen >= HEARTBEAT_TIMEOUT:
                    _LOGGER.info(
                        "No heartbeat from SolarSplit for %s", HEARTBEAT_TIMEOUT
                    )
                    peer.stale = True
                else:
                    self._seq += 1
                    self._send(
                        MESSAGE_HEARTBEAT,
                        {
                            "seq": self._seq,
                            "cooperative": self.cooperative,
                            "maintenance": False,
                        },
                        to=peer.entry_id,
                    )
        self._greet()
        self._update()

    # --- state -------------------------------------------------------------
    def _evaluate(self) -> str:
        peer = self.peer
        if peer is None or peer.version is None or not peer.same_device:
            return STATE_INDEPENDENT
        if peer.stale:
            if self._was_cooperative and peer.entry_id in self._peers():
                return STATE_DEGRADED
            return STATE_INDEPENDENT
        if self.cooperative and peer.cooperative:
            return STATE_COOPERATIVE
        return STATE_PROPOSED

    @callback
    def _update(self) -> None:
        state = self._evaluate()
        if state != STATE_COOPERATIVE:
            self._received.clear()
            self._sent.clear()
        elif self.state != STATE_COOPERATIVE:
            self._sent.clear()
        if state == STATE_COOPERATIVE:
            self._was_cooperative = True
        elif state in (STATE_INDEPENDENT, STATE_PROPOSED):
            self._was_cooperative = False
        changed = state != self.state
        if changed:
            _LOGGER.info("Coordination with SolarSplit: %s -> %s", self.state, state)
        self.state = state
        if state == STATE_INDEPENDENT and self.peer is not None and self.peer.stale:
            self.peer = None  # a lost session that is not degraded is over
        self._update_issues()
        if self._on_change is not None:
            self._on_change()

    def _update_issues(self) -> None:
        wanted: set[str] = set()
        peer = self.peer
        if self.state == STATE_PROPOSED and not self.cooperative:
            wanted.add(ISSUE_AVAILABLE)
        if peer is not None and peer.version is None and peer.same_device:
            wanted.add(ISSUE_INCOMPATIBLE)
        current = {f"{key}_{self.entry_id}": key for key in wanted}
        for issue_id in self._issues - set(current):
            ir.async_delete_issue(self.hass, self.domain, issue_id)
        for issue_id, key in current.items():
            ir.async_create_issue(
                self.hass,
                self.domain,
                issue_id,
                is_fixable=False,
                severity=ir.IssueSeverity.WARNING,
                translation_key=key,
            )
        self._issues = set(current)

    # --- helpers -----------------------------------------------------------
    def _peers(self) -> set[str]:
        """IDs of the SolarSplit entries that are loaded or being set up."""
        return {
            entry.entry_id
            for entry in self.hass.config_entries.async_entries(COORDINATOR_DOMAIN)
            if entry.state in _PRESENT
        }

    def _own_entities(self) -> set[str]:
        return {entity for entity in self._entities() if entity}

    def _same_device(self, theirs: Iterable[str]) -> bool:
        """The same entity, or entities of the same device."""
        ours, theirs = self._own_entities(), set(theirs)
        if ours & theirs:
            return True
        registry = er.async_get(self.hass)

        def devices(entities: set[str]) -> set[str]:
            return {
                entry.device_id
                for entity_id in entities
                if (entry := registry.async_get(entity_id)) is not None
                and entry.device_id
            }

        return bool(devices(ours) & devices(theirs))
