"""Declarative test-plan model and device-agnostic dynamic test generation.

A :class:`TestCase` is a small, serialisable unit: some setup commands, a list
of check expressions, optional teardown, and a dwell time. Plans can be loaded
from JSON files (device-specific behaviour) and/or generated automatically from
a :class:`~fwtest.device.DeviceSpec` (universal contract coverage - a schema
check for every object the device exposes).
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field

from .device import DeviceSpec


@dataclass
class TestCase:
    __test__ = False  # not a pytest test class
    name: str
    checks: list
    description: str = ""
    setup: list = field(default_factory=list)
    teardown: list = field(default_factory=list)
    dwell: float = 0.0

    @classmethod
    def from_dict(cls, data: dict) -> TestCase:
        return cls(
            name=data["name"],
            checks=list(data.get("checks", [])),
            description=data.get("description", ""),
            setup=list(data.get("setup", [])),
            teardown=list(data.get("teardown", [])),
            dwell=float(data.get("dwell", 0.0)),
        )


@dataclass
class TestPlan:
    __test__ = False  # not a pytest test class
    name: str
    cases: list

    def __iter__(self):
        return iter(self.cases)

    def __len__(self):
        return len(self.cases)


def load_plan(path: str) -> TestPlan:
    """Load a test plan from a JSON file."""
    with open(path, encoding="utf-8") as handle:
        data = json.load(handle)
    cases = [TestCase.from_dict(t) for t in data.get("tests", [])]
    return TestPlan(name=data.get("name", "test plan"), cases=cases)


def generate_dynamic_cases(spec: DeviceSpec) -> list:
    """Generate a schema-validation case for every object the device exposes.

    This is fully device-agnostic: it relies only on the inventory and schemas
    declared by ``spec``, so pointing the framework at any device yields complete
    contract coverage with no hand-written tests.
    """
    cases = []
    for path in spec.iter_object_paths():
        cases.append(
            TestCase(
                name=f"{path}: schema",
                description=f"Validate the {path} object against its contract.",
                checks=[f"{path} matches schema"],
            )
        )
    return cases
