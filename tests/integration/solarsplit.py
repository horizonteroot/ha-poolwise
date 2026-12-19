"""A SolarSplit entry that only exists on the coordination bus.

It speaks the coordination protocol the way the checklist of
docs/coordination-protocol.md describes the coordinator: it greets, says
whether it manages the pump, and answers every request at once. Nothing of
SolarSplit is imported: the tests only know the protocol.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry

from .conftest import PUMP

EVENT = "energy_coordination"
# What SolarSplit announces for a switched load (and "urgency", of every
# participant).
CAPABILITIES = [
    "urgency",
    "solar_state",
    "load_need",
    "run_request",
    "hold",
    "safety_stop",
    "request_result",
    "load_state",
    "load_plan",
    "stop_notice",
]


class FakeSolarSplit:
    """The coordinator side of the protocol, with a pump it switches."""

    def __init__(
        self,
        hass: HomeAssistant,
        *,
        cooperative: bool = True,
        entities: tuple[str, ...] = (PUMP,),
        versions: tuple[int, ...] = (1,),
        managed: bool = True,
        unmanaged_reason: str | None = None,
    ) -> None:
        self.hass = hass
        self.cooperative = cooperative
        self.entities = entities
        self.versions = versions
        self.managed = managed
        self.unmanaged_reason = unmanaged_reason
        self.messages: list[tuple[str, dict[str, Any]]] = []
        self.envelopes: list[dict[str, Any]] = []
        # Request type -> reason it is rejected with.
        self.reject: dict[str, str] = {}
        # Request type -> the longest time it is accepted until.
        self.trim: dict[str, datetime] = {}
        self.silent = False
        self.peer: str | None = None
        self.entry = MockConfigEntry(domain="solarsplit", title="SolarSplit")
        self.entry.add_to_hass(hass)
        self.entry.mock_state(hass, ConfigEntryState.LOADED)
        self._unsub = hass.bus.async_listen(EVENT, self._on_event)

    # --- sending -----------------------------------------------------------
    def send(self, kind: str, payload: dict[str, Any], to: str | None = None) -> None:
        """Send a message to PoolWise."""
        self.hass.bus.async_fire(
            EVENT,
            {
                "protocol": 1,
                "type": kind,
                "sender": "solarsplit",
                "entry_id": self.entry.entry_id,
                "to": to if to is not None else self.peer,
                "sent_at": dt_util.utcnow().isoformat(),
                "payload": payload,
            },
        )

    def hello(self, reply: bool = False) -> None:
        """Greet, and say what happens to the pump."""
        self.send(
            "hello",
            {
                "versions": list(self.versions),
                "capabilities": CAPABILITIES,
                "cooperative": self.cooperative,
                "regulator_entities": list(self.entities),
                "reply": reply,
            },
        )
        self.load_state()

    def load_state(self) -> None:
        """Say whether the pump is a managed load."""
        pump = self.hass.states.get(PUMP)
        self.send(
            "load_state",
            {
                "managed": self.managed,
                "reason": None if self.managed else self.unmanaged_reason,
                "on": pump is not None and pump.state == "on",
                "cause": None,
            },
        )

    def heartbeat(self) -> None:
        """Send a heartbeat."""
        self.send("heartbeat", {"cooperative": self.cooperative})

    def result(
        self,
        request: str,
        request_id: str | None,
        status: str,
        reason: str | None = None,
        until: datetime | None = None,
        trimmed: bool = False,
    ) -> None:
        """Answer a request, or end one that was accepted."""
        self.send(
            "request_result",
            {
                "request": request,
                "id": request_id,
                "status": status,
                "reason": reason,
                "until": until.isoformat() if until else None,
                "trimmed": trimmed,
            },
        )

    def unload(self) -> None:
        """The SolarSplit entry goes away."""
        self.send("bye", {})
        self.entry.mock_state(self.hass, ConfigEntryState.NOT_LOADED)

    # --- receiving ---------------------------------------------------------
    def of(self, kind: str) -> list[dict[str, Any]]:
        """Payloads received of a message type."""
        return [payload for name, payload in self.messages if name == kind]

    def last(self, kind: str) -> dict[str, Any] | None:
        """The last payload received of a message type."""
        found = self.of(kind)
        return found[-1] if found else None

    def _pump(self, state: str) -> None:
        self.hass.states.async_set(PUMP, state)

    @callback
    def _on_event(self, event: Event) -> None:
        data = event.data
        if data.get("sender") != "poolwise":
            return
        if data.get("to") not in (None, self.entry.entry_id):
            return
        kind, payload = data["type"], dict(data.get("payload") or {})
        self.envelopes.append(dict(data))
        self.messages.append((kind, payload))
        self.peer = data["entry_id"]
        if self.silent:
            return
        if kind == "hello":
            if not payload.get("reply"):
                self.hello(reply=True)
            else:
                self.load_state()
        elif kind == "heartbeat":
            # Both sides beat once a minute: this one beats in step.
            self.heartbeat()
        elif kind == "run_request":
            self._on_run(payload)
        elif kind == "hold":
            self._on_hold(payload)
        elif kind == "safety_stop":
            self._on_safety(payload)

    def _on_run(self, payload: dict[str, Any]) -> None:
        request_id = payload.get("id")
        if payload.get("action") == "cancel":
            self._pump("off")
            self.result("run_request", request_id, "ended", "cancelled")
            return
        if "run_request" in self.reject:
            self.result(
                "run_request", request_id, "rejected", self.reject["run_request"]
            )
            return
        until = dt_util.utcnow() + timedelta(seconds=payload["duration_s"])
        trimmed = False
        if "run_request" in self.trim and self.trim["run_request"] < until:
            until, trimmed = self.trim["run_request"], True
        self._pump("on")
        self.result("run_request", request_id, "accepted", None, until, trimmed)

    def _on_hold(self, payload: dict[str, Any]) -> None:
        request_id = payload.get("id")
        if payload.get("action") == "release":
            self.result("hold", request_id, "ended", "released")
            return
        if "hold" in self.reject:
            self.result("hold", request_id, "rejected", self.reject["hold"])
            return
        until = dt_util.parse_datetime(payload["until"])
        trimmed = False
        if "hold" in self.trim and until is not None and self.trim["hold"] < until:
            until, trimmed = self.trim["hold"], True
        self.result("hold", request_id, "accepted", None, until, trimmed)

    def _on_safety(self, payload: dict[str, Any]) -> None:
        if payload.get("action") == "release":
            self.result("safety_stop", None, "ended", "released")
            return
        if "safety_stop" in self.reject:
            self.result("safety_stop", None, "rejected", self.reject["safety_stop"])
            return
        self._pump("off")
        self.result("safety_stop", None, "accepted")
