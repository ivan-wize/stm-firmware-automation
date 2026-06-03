"""Minimal example: drive the bundled Sprout simulator and run its plan.

Run it directly from a fresh clone - no install needed::

    python3 examples/run_against_simulator.py
"""

from __future__ import annotations

import os
import sys

# Make the repo-root package importable when run as a standalone script.
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from fwtest import DeviceClient, LoopbackTransport, TestRunner  # noqa: E402
from fwtest.devices import get_device  # noqa: E402
from fwtest.runner import summarize  # noqa: E402
from fwtest.testplan import TestPlan, generate_dynamic_cases, load_plan  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
PLAN = os.path.join(HERE, "..", "testplans", "sprout.json")


def main() -> None:
    device = get_device("sprout")
    client = DeviceClient(LoopbackTransport(device.make_simulator()), device.spec)

    # Read live device state directly through the protocol client.
    air_temp = client.get("sensor.air_temp")
    print(f"Connected to '{device.spec.name}'. air_temp = {air_temp['value']} {air_temp['unit']}\n")

    # Behavioural plan (from JSON) plus auto-generated contract coverage.
    cases = load_plan(PLAN).cases + generate_dynamic_cases(device.spec)
    results = TestRunner(client).run_plan(TestPlan("sprout full", cases))

    counts = summarize(results)
    for result in results:
        print(f"  [{result.status}] {result.name}")
    print(f"\n{counts['passed']}/{counts['total']} passed")


if __name__ == "__main__":
    main()
