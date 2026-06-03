"""Render test results as a Markdown report and a JUnit XML file."""

from __future__ import annotations

import os
from xml.dom import minidom
from xml.etree import ElementTree as ET

from .runner import summarize


def write_markdown(results, path: str, plan_name: str) -> None:
    """Write a human-readable Markdown summary of the run."""
    counts = summarize(results)
    lines = [
        f"# {plan_name} - results",
        "",
        f"**{counts['passed']}/{counts['total']} passed**, {counts['failed']} failed.",
        "",
    ]
    for result in results:
        badge = "✅" if result.passed else "❌"
        lines.append(
            f"## {badge} {result.name}  ({result.status}, {result.duration_s * 1000:.0f} ms)"
        )
        lines.append("")
        if result.error:
            lines.append(f"> error: {result.error}")
            lines.append("")
        if result.checks:
            lines.append("| Check | Observed | Result |")
            lines.append("|-------|----------|--------|")
            for check in result.checks:
                mark = "Pass" if check.passed else "**Fail**"
                detail = f" - {check.detail}" if (check.detail and not check.passed) else ""
                observed = "" if check.observed is None else f"`{check.observed}`"
                lines.append(f"| `{check.expression}`{detail} | {observed} | {mark} |")
            lines.append("")

    _ensure_parent(path)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write("\n".join(lines) + "\n")


def write_junit(results, path: str, suite_name: str = "fwtest") -> None:
    """Write a JUnit XML report consumable by CI systems and TestRail."""
    counts = summarize(results)
    suite = ET.Element(
        "testsuite",
        {
            "name": suite_name,
            "tests": str(counts["total"]),
            "failures": str(counts["failed"]),
            "errors": "0",
            "time": f"{sum(r.duration_s for r in results):.3f}",
        },
    )

    for result in results:
        case = ET.SubElement(
            suite,
            "testcase",
            {"classname": suite_name, "name": result.name, "time": f"{result.duration_s:.3f}"},
        )
        if not result.passed:
            failure = ET.SubElement(
                case,
                "failure",
                {"message": result.error or "one or more checks failed", "type": "AssertionError"},
            )
            failed_checks = [c for c in result.checks if not c.passed]
            body = [
                f"- {c.expression} (observed: {c.observed}) {c.detail}".rstrip()
                for c in failed_checks
            ]
            if result.error:
                body.insert(0, result.error)
            failure.text = "\n".join(body) if body else "test failed"

    xml = minidom.parseString(ET.tostring(suite, encoding="utf-8")).toprettyxml(indent="  ")
    _ensure_parent(path)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(xml)


def _ensure_parent(path: str) -> None:
    parent = os.path.dirname(os.path.abspath(path))
    os.makedirs(parent, exist_ok=True)
