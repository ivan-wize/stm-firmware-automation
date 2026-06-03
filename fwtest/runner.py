"""Execute a test plan against a device and collect results.

Each :class:`~fwtest.testplan.TestCase` runs as: *setup commands -> dwell ->
snapshot -> evaluate checks -> teardown commands*. Setup/teardown use a tiny
command language so plans stay declarative:

    set <target> <value>      e.g. set actuator.fan.state running
    inject <target> <value>   e.g. inject sensor.air_temp 41
    clear <target>            e.g. clear sensor.air_temp
    clear_faults
    dwell <seconds>
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field

from . import assertions
from .protocol import DeviceClient
from .testplan import TestCase, TestPlan


@dataclass
class TestResult:
    __test__ = False  # not a pytest test class
    name: str
    passed: bool
    checks: list = field(default_factory=list)
    error: str = ""
    duration_s: float = 0.0

    @property
    def status(self) -> str:
        return "PASS" if self.passed else "FAIL"


class TestRunner:
    """Run cases against a :class:`~fwtest.protocol.DeviceClient`."""

    __test__ = False  # not a pytest test class

    def __init__(self, client: DeviceClient, sleep=time.sleep) -> None:
        self.client = client
        self.spec = client.spec
        self._sleep = sleep

    def run_plan(self, plan: TestPlan) -> list:
        return [self.run_case(case) for case in plan]

    def run_case(self, case: TestCase) -> TestResult:
        started = time.perf_counter()
        try:
            # Sequence: setup commands -> settle (dwell) -> snapshot -> evaluate.
            self._run_commands(case.setup)
            if case.dwell:
                self._sleep(case.dwell)
            snapshot = self.client.snapshot()
            check_results = [assertions.evaluate(snapshot, expr, self.spec) for expr in case.checks]
            # `bool(check_results)` makes a case that asserts NOTHING fail rather
            # than pass vacuously, so an empty or typo'd plan fails loudly.
            passed = all(c.passed for c in check_results) and bool(check_results)
            result = TestResult(case.name, passed, check_results)
        except Exception as exc:  # surface device/protocol errors as a failed test
            result = TestResult(case.name, False, [], error=f"{type(exc).__name__}: {exc}")
        finally:
            # Teardown always runs; its own failures are noted but never crash the run.
            try:
                self._run_commands(case.teardown)
            except Exception as exc:  # pragma: no cover - defensive
                if not result.error:
                    result.error = f"teardown failed: {exc}"

        result.duration_s = time.perf_counter() - started
        return result

    # -- command interpreter ------------------------------------------------

    def _run_commands(self, commands) -> None:
        for command in commands:
            self._run_command(command)

    def _run_command(self, command: str) -> None:
        tokens = command.split()
        if not tokens:
            return
        verb = tokens[0]

        if verb == "clear_faults":
            self.client.clear_faults()
        elif verb == "dwell":
            self._sleep(float(tokens[1]))
        elif verb == "clear":
            self.client.clear(tokens[1])
        elif verb == "set":
            self.client.set(tokens[1], assertions.parse_value(" ".join(tokens[2:])))
        elif verb == "inject":
            self.client.inject(tokens[1], assertions.parse_value(" ".join(tokens[2:])))
        else:
            raise ValueError(f"unknown setup/teardown command: {command!r}")


def summarize(results) -> dict:
    """Return aggregate counts for a list of :class:`TestResult`."""
    total = len(results)
    passed = sum(1 for r in results if r.passed)
    return {"total": total, "passed": passed, "failed": total - passed}
