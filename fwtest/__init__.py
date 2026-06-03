"""fwtest - a device-agnostic serial/JSON contract-testing framework for
embedded firmware.

Point it at any device by providing a :class:`DeviceSpec` (the response
contract) and either a real :class:`SerialTransport` or a :class:`Simulator`.
The framework then validates the device's JSON contract, runs declarative and
auto-generated test plans, and emits Markdown / JUnit XML / TestRail reports.

A complete worked example device ships in :mod:`fwtest.devices.sprout`.

Public API::

    from fwtest import DeviceClient, LoopbackTransport, TestRunner, generate_dynamic_cases
    from fwtest.devices import get_device

    device = get_device("sprout")
    client = DeviceClient(LoopbackTransport(device.make_simulator()), device.spec)
    results = TestRunner(client).run_plan(TestPlan("x", generate_dynamic_cases(device.spec)))
"""

from __future__ import annotations

from .device import Device, DeviceSpec, Simulator
from .protocol import DeviceClient, ProtocolError
from .runner import TestResult, TestRunner, summarize
from .schema import ContractViolation, Field, Schema
from .testplan import TestCase, TestPlan, generate_dynamic_cases, load_plan
from .transport import LoopbackTransport, SerialTransport, Transport

__version__ = "0.1.0"
__license__ = "MIT"

__all__ = [
    "Device",
    "DeviceSpec",
    "Simulator",
    "DeviceClient",
    "ProtocolError",
    "Transport",
    "LoopbackTransport",
    "SerialTransport",
    "Schema",
    "Field",
    "ContractViolation",
    "TestCase",
    "TestPlan",
    "load_plan",
    "generate_dynamic_cases",
    "TestRunner",
    "TestResult",
    "summarize",
]
