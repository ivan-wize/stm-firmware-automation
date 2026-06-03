"""Command-line entry point: ``python -m fwtest run --device <name> ...``.

Runs a test plan (loaded from JSON and/or generated from the device's contract)
against either a bundled simulator (default) or a real device, then writes
Markdown + JUnit reports and optionally publishes to TestRail.
"""

from __future__ import annotations

import argparse
import sys

from . import report, testrail
from .device import Device, DeviceSpec
from .devices import device_names, get_device
from .protocol import DeviceClient
from .runner import TestRunner, summarize
from .testplan import TestPlan, generate_dynamic_cases, load_plan
from .transport import LoopbackTransport, SerialTransport, Transport


def build_client(args, device: Device) -> DeviceClient:
    transport: Transport
    if args.serial:
        transport = SerialTransport(args.serial, baudrate=args.baud, timeout=args.timeout)
    else:
        transport = LoopbackTransport(device.make_simulator())
    return DeviceClient(transport, device.spec)


def build_plan(args, spec: DeviceSpec) -> TestPlan:
    cases = []
    name = f"{spec.name} regression"
    # Behaviour tests come from the JSON plan; generated schema checks come from
    # --dynamic. With no plan at all, fall back to the generated contract suite.
    if args.plan:
        loaded = load_plan(args.plan)
        cases.extend(loaded.cases)
        name = loaded.name
    if args.dynamic or not args.plan:
        cases.extend(generate_dynamic_cases(spec))
        if not args.plan:
            name = f"{spec.name} contract suite"
    return TestPlan(name=name, cases=cases)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="fwtest", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("devices", help="list the registered device profiles")

    run = sub.add_parser("run", help="run a test plan")
    dev = run.add_argument_group("device")
    dev.add_argument(
        "--device", default="sprout", choices=device_names(), help="device profile to test"
    )
    dev.add_argument("--serial", help="serial port or socket:// URL of a real device")
    dev.add_argument("--baud", type=int, default=115200)
    dev.add_argument("--timeout", type=float, default=2.0)
    plan_group = run.add_argument_group("plan")
    plan_group.add_argument("--plan", help="path to a JSON test plan")
    plan_group.add_argument(
        "--dynamic", action="store_true", help="also generate a schema check per object"
    )
    out = run.add_argument_group("output")
    out.add_argument("--report", help="write a Markdown report to this path")
    out.add_argument("--junit", help="write a JUnit XML report to this path")
    out.add_argument(
        "--testrail", action="store_true", help="publish results to TestRail (env-configured)"
    )

    args = parser.parse_args(argv)

    if args.command == "devices":
        return _list_devices()

    device = get_device(args.device)
    client = build_client(args, device)
    plan = build_plan(args, device.spec)
    results = TestRunner(client).run_plan(plan)

    counts = summarize(results)
    print(
        f"\n{plan.name}: {counts['passed']}/{counts['total']} passed, {counts['failed']} failed\n"
    )
    for result in results:
        mark = "PASS" if result.passed else "FAIL"
        print(f"  [{mark}] {result.name}")
        if not result.passed:
            for check in result.checks:
                if not check.passed:
                    print(
                        f"         ✗ {check.expression}  "
                        f"(observed: {check.observed})  {check.detail}"
                    )
            if result.error:
                print(f"         ! {result.error}")

    if args.report:
        report.write_markdown(results, args.report, plan.name)
        print(f"\nMarkdown report -> {args.report}")
    if args.junit:
        report.write_junit(results, args.junit, suite_name=device.spec.name)
        print(f"JUnit report    -> {args.junit}")

    if args.testrail:
        _publish_testrail(results, plan.name)

    return 0 if counts["failed"] == 0 else 1


def _list_devices() -> int:
    print("Registered devices:\n")
    for name in device_names():
        spec = get_device(name).spec
        objects = len(list(spec.iter_object_paths()))
        domains = ", ".join((*spec.collection_domains, *spec.singleton_domains))
        print(f"  {name:<10} {objects:>2} objects   domains: {domains}")
    return 0


def _publish_testrail(results, plan_name: str) -> None:
    try:
        outcome = testrail.publish(results, f"{plan_name} run")
    except testrail.TestRailError as exc:
        print(f"TestRail: upload failed ({exc})")
        return
    if not outcome.get("published"):
        print(f"TestRail: skipped ({outcome.get('reason')})")
    else:
        print(f"TestRail: pushed {outcome['pushed']} results -> {outcome['run_url']}")


if __name__ == "__main__":
    sys.exit(main())
