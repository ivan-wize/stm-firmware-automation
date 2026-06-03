import xml.dom.minidom as minidom

from fwtest import report
from fwtest.assertions import CheckResult
from fwtest.runner import TestResult

RESULTS = [
    TestResult(
        name="passing case",
        passed=True,
        checks=[CheckResult("system.firmware exists", True, "sprout-fw 0.4.1")],
        duration_s=0.001,
    ),
    TestResult(
        name="failing case",
        passed=False,
        checks=[CheckResult("system.free_heap < 0", False, 18432, detail="expected < 0")],
        duration_s=0.002,
    ),
]


def test_markdown_report(tmp_path):
    path = tmp_path / "report.md"
    report.write_markdown(RESULTS, str(path), "demo plan")
    text = path.read_text()
    assert "# demo plan - results" in text
    assert "1/2 passed" in text
    # the pass/fail badge must be tied to the correct row (not just present)
    assert "## ✅ passing case" in text
    assert "## ❌ failing case" in text
    assert "expected < 0" in text  # failure detail surfaced


def test_junit_report_is_wellformed(tmp_path):
    path = tmp_path / "junit.xml"
    report.write_junit(RESULTS, str(path))
    doc = minidom.parse(str(path))

    suite = doc.getElementsByTagName("testsuite")[0]
    assert suite.getAttribute("tests") == "2"
    assert suite.getAttribute("failures") == "1"

    failures = doc.getElementsByTagName("failure")
    assert len(failures) == 1
    assert "system.free_heap < 0" in failures[0].firstChild.data


def test_writers_create_missing_directories(tmp_path):
    nested = tmp_path / "a" / "b" / "out.xml"
    report.write_junit(RESULTS, str(nested))
    assert nested.exists()
