"""Device abstraction - the seam that makes the framework device-agnostic.

To test a new device you provide two things:

* a :class:`DeviceSpec` - what objects the device exposes and the schema each
  one must satisfy (pure data), and
* a way to talk to it - either a real :class:`~fwtest.transport.SerialTransport`,
  or a :class:`Simulator` so the suite can run without hardware.

A :class:`Device` bundles a spec with a simulator factory so the CLI/registry
can launch it by name. None of the framework's core (transport, protocol,
schema validation, assertions, runner, reporting) knows anything about a
specific device - it all operates through these abstractions.

Scope (what "device-agnostic" means here)
------------------------------------------
The framework is agnostic to a device's **state shape**: its domains, objects,
fields, and types are pure data in a :class:`DeviceSpec`, so any device's
contract can be expressed and validated without touching the core.

It does assume one **wire convention**: a line-oriented JSON request/response
protocol with an ``{"ok": ..., "data"/"error": ...}`` envelope and the verbs
``get``/``set``/``inject``/``clear``/``clear_faults`` (see ``docs/PROTOCOL.md``).
A device that speaks a fundamentally different protocol (e.g. register/address
based, or a different envelope) is supported by implementing a custom
:class:`~fwtest.transport.Transport` and/or
:class:`~fwtest.protocol.DeviceClient` - the spec/schema/runner/reporting layers
above it are unaffected. Naming this boundary explicitly is deliberate: the
common case is one line of config, and the uncommon case is one class.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Iterator
from dataclasses import dataclass
from typing import Callable

from .schema import Schema


class Simulator(ABC):
    """In-process model of a device's firmware.

    Implementations translate one parsed JSON command dict into a response dict
    of the form ``{"ok": bool, "data": ...}`` / ``{"ok": false, "error": ...}``.
    """

    @abstractmethod
    def handle(self, command: dict) -> dict:
        """Process one command and return a response envelope."""


@dataclass(frozen=True)
class DeviceSpec:
    """Declarative description of a device's response contract.

    Attributes:
        name: a short identifier for the device.
        collection_domains: domains that hold many objects keyed by name
            (e.g. ``"sensor"``, ``"actuator"``).
        singleton_domains: domains that are a single object (e.g. ``"system"``).
        schemas: maps each domain to the :class:`~fwtest.schema.Schema` its
            objects must satisfy.
        inventory: maps each collection domain to the names of its objects.
    """

    name: str
    collection_domains: tuple
    singleton_domains: tuple
    schemas: dict
    inventory: dict

    def schema_for(self, target: str) -> Schema:
        """Return the schema for an object path, e.g. ``"sensor.air_temp"``.

        Raises:
            KeyError: if ``target`` does not name a known object.
        """
        parts = target.split(".")
        domain = parts[0]
        if domain in self.singleton_domains and len(parts) == 1:
            return self.schemas[domain]
        if domain in self.collection_domains and len(parts) == 2:
            return self.schemas[domain]
        raise KeyError(f"no schema for object path {target!r}")

    def iter_object_paths(self) -> Iterator:
        """Yield the path of every object the device exposes."""
        for domain in self.collection_domains:
            for name in self.inventory[domain]:
                yield f"{domain}.{name}"
        for domain in self.singleton_domains:
            yield domain


@dataclass(frozen=True)
class Device:
    """A spec paired with a factory for its in-process simulator."""

    spec: DeviceSpec
    make_simulator: Callable[[], Simulator]
