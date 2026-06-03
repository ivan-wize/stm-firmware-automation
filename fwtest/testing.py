"""Test helpers for exercising the framework against imperfect firmware.

:class:`DriftingSimulator` wraps any :class:`~fwtest.device.Simulator` and
corrupts one object's ``get`` response - dropping, renaming, or retyping a
field - to simulate **firmware contract drift**. It lets you prove, end to end,
that the framework actually catches drift (the whole point of the tool) rather
than only ever seeing a self-consistent happy path.
"""

from __future__ import annotations

from typing import Callable

from .device import Simulator


class DriftingSimulator(Simulator):
    """Wrap a simulator and mutate one object's response to inject drift.

    Args:
        base: the underlying simulator to delegate to.
        object_path: which object to corrupt, e.g. ``"system"`` (a singleton)
            or ``"sensor.air_temp"`` (an object in a collection domain).
        corrupt: a callable that mutates the object's dict **in place**, e.g.
            ``lambda o: o.pop("free_heap")`` or ``lambda o: o.update(uptime_ms="oops")``.
    """

    def __init__(self, base: Simulator, object_path: str, corrupt: Callable[[dict], None]) -> None:
        self.base = base
        self.domain, _, self.obj = object_path.partition(".")
        self.corrupt = corrupt

    def handle(self, command: dict) -> dict:
        response = self.base.handle(command)
        if command.get("op") != "get" or not response.get("ok"):
            return response
        target = command.get("target", "")
        data = response.get("data")
        if not isinstance(data, dict):
            return response

        if self.obj:  # an object inside a collection domain
            if target == self.domain and self.obj in data:
                self.corrupt(data[self.obj])
            elif target == f"{self.domain}.{self.obj}":
                self.corrupt(data)
        elif target == self.domain:  # a singleton domain
            self.corrupt(data)
        return response
