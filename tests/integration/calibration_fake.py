"""A controller of the probes for the tests of the calibration assistant.

It stands for the pH/ORP circuit behind the sensors: what the probe reads in
the solution it is in, the calibration the controller holds, and the reports
of the sensor (a reading only counts as new when the sensor reports again).
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any
from unittest.mock import patch

from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util

ASSISTANT = "custom_components.poolwise.calibration.CalibrationAssistant"
MID = 7.0


def _forever(values: tuple[float, ...]) -> Iterator[float]:
    yield from values
    while True:
        yield values[-1]


def point_of(entity_id: str) -> float | None:
    """The standard a calibration button sets; None for the clear button."""
    name = entity_id.lower()
    if "clear" in name:
        return None
    for marker, point in (("_4", 4.0), ("_7", 7.0), ("_10", 10.0)):
        if marker in name:
            return point
    return 225.0


class FakeController:
    """What the probe reads, as the controller reports it."""

    def __init__(self, hass: HomeAssistant) -> None:
        """Initialise."""
        self.hass = hass
        self.pressed: list[str] = []
        self.offset = 0.0  # the midpoint calibration held
        self.sides: dict[float, float] = {}  # the correction of each side
        self.solution = MID
        self._raw: Iterator[float] = _forever((MID,))
        self.last_raw = MID
        self.report = 0
        self.report_every = 1  # looks at the sensor for each of its reports
        self.silent = False  # the sensor stopped reporting
        self.delay = 0  # reports a calibration takes to show
        self.dead: set[str] = set()  # buttons whose calibration does not take
        self._looks = 0
        self._value: float | None = None
        self._waiting: list[tuple[int, float | None]] = []

    def put(self, solution: float, *raw: float) -> None:
        """The probe goes into a solution; ``raw`` is what it reads there,
        before any calibration, the last value for ever."""
        self.solution = solution
        self._raw = _forever(raw or (solution,))

    def _calibrated(self, raw: float) -> float:
        return raw + self.offset + self.sides.get(self.solution, 0.0)

    def sample(self) -> tuple[float | None, Any]:
        """One look at the sensor: its value and the report it comes from."""
        self._looks += 1
        if self._value is None or (
            not self.silent and self._looks % self.report_every == 0
        ):
            self.report += 1
            while self._waiting and self._waiting[0][0] <= self.report:
                self._apply(self._waiting.pop(0)[1])
            self.last_raw = next(self._raw)
            self._value = round(self._calibrated(self.last_raw), 3)
        return self._value, self.report

    def _apply(self, point: float | None) -> None:
        if point is None:
            self.offset, self.sides = 0.0, {}
        elif point in (MID, 225.0):
            # As an EZO pH circuit does: the midpoint clears the other points.
            self.offset, self.sides = point - self.last_raw, {}
        else:
            self.sides[point] = point - (self.last_raw + self.offset)

    def calibrate(self, entity_id: str) -> None:
        """A calibration button of the controller was pressed."""
        self.pressed.append(entity_id)
        if entity_id in self.dead:
            return
        point = point_of(entity_id)
        if self.delay:
            self._waiting.append((self.report + self.delay + 1, point))
        else:
            self._apply(point)

    async def press(self, entity_id: str) -> None:
        """Pressed by the assistant."""
        self.calibrate(entity_id)

    def press_by_hand(self, entity_id: str) -> None:
        """Pressed by the user: the button entity holds when."""
        self.calibrate(entity_id)
        self.hass.states.async_set(entity_id, dt_util.utcnow().isoformat())


@contextmanager
def fake_controller(hass: HomeAssistant) -> Iterator[FakeController]:
    """The assistant reads and calibrates through a fake controller, and its
    waits take no time."""
    controller = FakeController(hass)
    with (
        patch("custom_components.poolwise.calibration.SLEEP_SCALE", 0),
        patch(f"{ASSISTANT}._sample", controller.sample),
        patch(f"{ASSISTANT}._async_press", controller.press),
    ):
        yield controller
