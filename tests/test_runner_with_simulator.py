import os

from fwtest.runner import TestRunner, summarize
from fwtest.testplan import TestCase, TestPlan, generate_dynamic_cases, load_plan

SPROUT_PLAN = os.path.join(os.path.dirname(__file__), "..", "testplans", "sprout.json")


def test_dynamic_contract_suite_all_pass(client, spec):
    results = TestRunner(client).run_plan(TestPlan("dynamic", generate_dynamic_cases(spec)))
    failed = [r.name for r in results if not r.passed]
    assert failed == [], f"unexpected failures: {failed}"
    # one generated case per object the device declares
    assert summarize(results)["total"] == len(list(spec.iter_object_paths()))


def test_behaviour_plan_all_pass(client):
    plan = load_plan(SPROUT_PLAN)
    results = TestRunner(client).run_plan(plan)
    assert all(r.passed for r in results), [r.name for r in results if not r.passed]


def test_failing_check_is_reported(client):
    case = TestCase(name="impossible", checks=["system.free_heap < 0"])
    result = TestRunner(client).run_case(case)
    assert result.passed is False
    assert result.checks[0].passed is False


def test_case_with_no_checks_fails_loudly(client):
    # A test plan that asserts nothing must NOT pass vacuously - that would be a
    # silent hole in the core promise (a broken/typo'd plan fails loudly).
    result = TestRunner(client).run_case(TestCase(name="no checks", checks=[]))
    assert result.passed is False


def test_plan_with_empty_checks_fails_the_run(client):
    plan = TestPlan("empty", [TestCase(name="asserts nothing", checks=[])])
    results = TestRunner(client).run_plan(plan)
    assert summarize(results)["failed"] == 1


def test_fault_injection_and_interlock(client):
    case = TestCase(
        name="over_temp trips heater",
        setup=["set actuator.heater.state running", "inject sensor.air_temp 60"],
        checks=[
            "fault.over_temp.active == true",
            "actuator.heater.enabled == false",
        ],
        teardown=["clear sensor.air_temp", "clear_faults"],
    )
    result = TestRunner(client).run_case(case)
    assert result.passed, [c.expression for c in result.checks if not c.passed]

    # Teardown should have cleared the fault: a fresh snapshot is healthy again.
    snapshot = client.snapshot()
    assert snapshot["fault"]["over_temp"]["active"] is False


def test_unknown_command_fails_the_case(client):
    case = TestCase(
        name="bad setup", setup=["frobnicate everything"], checks=["system matches schema"]
    )
    result = TestRunner(client).run_case(case)
    assert result.passed is False
    assert "unknown setup/teardown command" in result.error
