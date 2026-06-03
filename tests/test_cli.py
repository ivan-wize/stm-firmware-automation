import json

from fwtest.cli import main


def test_cli_dynamic_run_passes(tmp_path):
    report_md = tmp_path / "report.md"
    junit = tmp_path / "junit.xml"
    rc = main(
        [
            "run",
            "--device",
            "sprout",
            "--dynamic",
            "--report",
            str(report_md),
            "--junit",
            str(junit),
        ]
    )
    assert rc == 0
    assert report_md.exists()
    assert junit.exists()


def test_cli_runs_bundled_plan(tmp_path):
    plan = tmp_path / "p.json"
    plan_data = {"name": "x", "tests": [{"name": "boot", "checks": ["system matches schema"]}]}
    plan.write_text(json.dumps(plan_data))
    assert main(["run", "--plan", str(plan)]) == 0


def test_cli_returns_nonzero_on_failure(tmp_path):
    plan = tmp_path / "fail.json"
    plan_data = {
        "name": "fail demo",
        "tests": [{"name": "impossible", "checks": ["system.free_heap < 0"]}],
    }
    plan.write_text(json.dumps(plan_data))
    assert main(["run", "--plan", str(plan)]) == 1
