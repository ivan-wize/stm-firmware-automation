"""End-to-end proof that the framework actually CATCHES contract drift.

The happy-path tests only ever see a simulator that satisfies its own contract.
Here we deliberately corrupt the firmware's response (drop a field, retype
another) and assert the tool fails the run, names the drifted fields in the
JUnit report, and would exit non-zero - the whole point of the framework.
"""

from fwtest import (
    DeviceClient,
    LoopbackTransport,
    TestPlan,
    TestRunner,
    generate_dynamic_cases,
    report,
    summarize,
)
from fwtest.devices import get_device
from fwtest.testing import DriftingSimulator


def _drifted_client():
    device = get_device("sprout")
    base = device.make_simulator()

    def corrupt(system_obj):
        system_obj.pop("free_heap", None)  # dropped field
        system_obj["uptime_ms"] = "not-an-int"  # retyped field

    sim = DriftingSimulator(base, "system", corrupt)
    return DeviceClient(LoopbackTransport(sim), device.spec)


def _run():
    client = _drifted_client()
    spec = client.spec
    return TestRunner(client).run_plan(TestPlan(spec.name, generate_dynamic_cases(spec)))


def test_drift_fails_the_system_contract_and_would_exit_nonzero():
    results = _run()
    system = next(r for r in results if r.name == "system: schema")
    assert system.passed is False
    # mirrors cli.main's exit-code contract
    exit_code = 0 if summarize(results)["failed"] == 0 else 1
    assert exit_code == 1


def test_junit_report_names_the_drifted_fields(tmp_path):
    junit = tmp_path / "junit.xml"
    report.write_junit(_run(), str(junit))
    text = junit.read_text()
    assert "free_heap" in text
    assert "uptime_ms" in text


def test_markdown_report_records_the_failure(tmp_path):
    md = tmp_path / "report.md"
    report.write_markdown(_run(), str(md), "drift demo")
    text = md.read_text()
    assert "❌" in text
    assert "system: schema" in text


def test_targeted_drift_leaves_other_objects_passing():
    results = _run()
    # only the system object was corrupted; sensors still satisfy their contract
    sensor = next(r for r in results if r.name == "sensor.air_temp: schema")
    assert sensor.passed is True
