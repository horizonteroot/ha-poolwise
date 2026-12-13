"""Debounced warnings: sent once when a condition has held for a while."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any


class Alerts:
    """Remember since when each condition holds and whether it was notified."""

    def __init__(self) -> None:
        """Initialise."""
        self._since: dict[str, datetime] = {}
        self._notified: set[str] = set()

    def update(
        self, key: str, active: bool | None, now: datetime, delay: timedelta
    ) -> bool:
        """Tell the state of a condition; True when it must be notified now.

        ``active`` None means "not known now" (for example no valid reading):
        the condition keeps its state, but it is not notified.
        """
        if active is None:
            return False
        if not active:
            self._since.pop(key, None)
            self._notified.discard(key)
            return False
        since = self._since.setdefault(key, now)
        if key in self._notified or now - since < delay:
            return False
        self._notified.add(key)
        return True

    def is_on(self, key: str) -> bool:
        """Whether a condition has held long enough to be notified."""
        return key in self._notified

    def as_dict(self) -> dict[str, Any]:
        """Serialise."""
        return {
            "since": {key: at.isoformat() for key, at in self._since.items()},
            "notified": sorted(self._notified),
        }

    def load(self, data: dict[str, Any] | None) -> None:
        """Restore."""
        if not data:
            return
        self._since = {
            key: datetime.fromisoformat(at) for key, at in data.get("since", {}).items()
        }
        self._notified = set(data.get("notified", []))
