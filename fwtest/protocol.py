"""High-level client for the device's JSON protocol.

:class:`DeviceClient` turns the raw request/response lines provided by a
:class:`~fwtest.transport.Transport` into convenient Python calls
(``get``/``set``/``inject``/...) and assembles a full device :meth:`snapshot`
using the domains declared by the device's :class:`~fwtest.device.DeviceSpec`.
"""

from __future__ import annotations

import json

from .device import DeviceSpec
from .transport import Transport


class ProtocolError(Exception):
    """Raised when the device reports an error or returns a malformed response."""


class DeviceClient:
    """Issue protocol operations against a transport and decode the replies."""

    def __init__(self, transport: Transport, spec: DeviceSpec) -> None:
        self.transport = transport
        self.spec = spec

    # -- core round-trip ----------------------------------------------------

    def _exchange(self, command: dict):
        # One request line out, one response line back; decode and validate the
        # {"ok": ..., "data"/"error": ...} envelope before returning the payload.
        raw = self.transport.request(json.dumps(command))
        try:
            response = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise ProtocolError(f"non-JSON response: {raw!r}") from exc
        if not isinstance(response, dict) or "ok" not in response:
            raise ProtocolError(f"malformed response envelope: {response!r}")
        if not response["ok"]:
            raise ProtocolError(response.get("error", "device reported failure"))
        return response.get("data")

    # -- operations ---------------------------------------------------------

    def get(self, target: str) -> dict:
        """Read an object (or a whole domain) from the device."""
        return self._exchange({"op": "get", "target": target})

    def set(self, target: str, value) -> None:
        """Write a value to a writable field, e.g. ``actuator.fan.state``."""
        self._exchange({"op": "set", "target": target, "value": value})

    def inject(self, target: str, value) -> None:
        """Force a sensor reading (test rig hook), e.g. ``sensor.air_temp``."""
        self._exchange({"op": "inject", "target": target, "value": value})

    def clear(self, target: str) -> None:
        """Reset a sensor to its nominal default."""
        self._exchange({"op": "clear", "target": target})

    def clear_faults(self) -> None:
        """Clear all latched fault flags."""
        self._exchange({"op": "clear_faults"})

    # -- composite ----------------------------------------------------------

    def snapshot(self) -> dict:
        """Return a full picture of the device as a nested dict, keyed by domain."""
        snap = {}
        for domain in self.spec.collection_domains:
            snap[domain] = self.get(domain)
        for domain in self.spec.singleton_domains:
            snap[domain] = self.get(domain)
        return snap
