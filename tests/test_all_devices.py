"""Device-agnostic tests: these run against EVERY device in the registry.

This is the proof of the framework's central claim. Adding a new device to
``fwtest.devices.REGISTRY`` automatically extends this suite - its contract is
generated and checked with zero new test code.
"""

import os

import pytest
from fwtest import DeviceClient, LoopbackTransport, TestPlan, TestRunner, generate_dynamic_cases
from fwtest.devices import REGISTRY
from fwtest.testplan import load_plan

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@pytest.fixture(params=sorted(REGISTRY), ids=sorted(REGISTRY))
def any_device(request):
    return REGISTRY[request.param]


def _client(device):
    return DeviceClient(LoopbackTransport(device.make_simulator()), device.spec)


def test_generated_contract_suite_passes_for_every_device(any_device):
    spec = any_device.spec
    cases = generate_dynamic_cases(spec)
    results = TestRunner(_client(any_device)).run_plan(TestPlan(spec.name, cases))

    failed = [r.name for r in results if not r.passed]
    assert failed == [], f"{spec.name}: unexpected failures {failed}"
    # exactly one generated case per declared object, and there is at least one
    assert len(results) == len(list(spec.iter_object_paths())) > 0


def test_schema_for_resolves_every_declared_object(any_device):
    spec = any_device.spec
    for path in spec.iter_object_paths():
        schema = spec.schema_for(path)
        assert schema.name == path.split(".")[0]


def test_bundled_behaviour_plan_passes_for_every_device(any_device):
    spec = any_device.spec
    plan_path = os.path.join(REPO_ROOT, "testplans", f"{spec.name}.json")
    if not os.path.exists(plan_path):
        pytest.skip(f"no bundled behaviour plan for {spec.name}")
    results = TestRunner(_client(any_device)).run_plan(load_plan(plan_path))
    assert all(r.passed for r in results), [r.name for r in results if not r.passed]


def test_two_fresh_simulators_produce_identical_snapshots(any_device):
    """Determinism: the 'runs anywhere' guarantee depends on this."""
    a = _client(any_device).snapshot()
    b = _client(any_device).snapshot()
    assert a == b
