"""Optional TestRail integration - publish run results via the TestRail API.

This is a small, dependency-free client (stdlib ``urllib`` only). It is entirely
opt-in and configured through environment variables; if they are not set the
caller simply skips publishing. No credentials are ever hard-coded.

Environment variables::

    TESTRAIL_HOST        e.g. https://your-instance.testrail.io
    TESTRAIL_USER        login email
    TESTRAIL_API_KEY     API key (preferred), or TESTRAIL_PASSWORD
    TESTRAIL_PROJECT_ID  numeric project id
    TESTRAIL_SUITE_ID    numeric suite id (optional)

Test results are matched to existing TestRail cases by **case title**, so a
result named ``"sensor.air_temp: schema"`` updates the case with that exact
title. Unmatched results are reported and skipped.
"""

from __future__ import annotations

import base64
import json
import os
import urllib.error
import urllib.request
from dataclasses import dataclass

STATUS_PASSED = 1
STATUS_FAILED = 5


class TestRailError(RuntimeError):
    """Raised when a TestRail API call fails."""

    __test__ = False  # not a pytest test class


@dataclass
class TestRailConfig:
    __test__ = False  # not a pytest test class
    host: str
    user: str
    secret: str
    project_id: int
    suite_id: int | None = None

    @classmethod
    def from_env(cls) -> TestRailConfig | None:
        """Build a config from the environment, or ``None`` if not configured."""
        host = os.environ.get("TESTRAIL_HOST")
        user = os.environ.get("TESTRAIL_USER")
        secret = os.environ.get("TESTRAIL_API_KEY") or os.environ.get("TESTRAIL_PASSWORD")
        project = os.environ.get("TESTRAIL_PROJECT_ID")
        if not (host and user and secret and project):
            return None
        suite = os.environ.get("TESTRAIL_SUITE_ID")
        return cls(
            host=host.rstrip("/"),
            user=user,
            secret=secret,
            project_id=int(project),
            suite_id=int(suite) if suite else None,
        )


class TestRailClient:
    """A minimal TestRail API v2 client."""

    __test__ = False  # not a pytest test class

    def __init__(self, config: TestRailConfig) -> None:
        self.config = config
        token = base64.b64encode(f"{config.user}:{config.secret}".encode()).decode()
        self._auth = f"Basic {token}"

    def _request(self, method: str, endpoint: str, payload: dict | None = None):
        url = f"{self.config.host}/index.php?/api/v2/{endpoint}"
        data = json.dumps(payload).encode("utf-8") if payload is not None else None
        request = urllib.request.Request(url, data=data, method=method)
        request.add_header("Authorization", self._auth)
        request.add_header("Content-Type", "application/json")
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                body = response.read().decode("utf-8")
        except urllib.error.HTTPError as exc:  # pragma: no cover - network
            raise TestRailError(f"{exc.code} {exc.reason} for {endpoint}") from exc
        except urllib.error.URLError as exc:  # pragma: no cover - network
            raise TestRailError(f"could not reach TestRail: {exc.reason}") from exc
        return json.loads(body) if body else {}

    def case_title_to_id(self) -> dict:
        """Return a mapping of existing case titles to their numeric ids."""
        endpoint = f"get_cases/{self.config.project_id}"
        if self.config.suite_id:
            endpoint += f"&suite_id={self.config.suite_id}"
        result = self._request("GET", endpoint)
        # TestRail returns a bare list on older versions and a paginated
        # {"cases": [...]} object on newer ones; accept both.
        cases = result["cases"] if isinstance(result, dict) and "cases" in result else result
        return {case["title"]: case["id"] for case in cases}

    def add_run(self, name: str, case_ids) -> dict:
        payload = {"name": name, "include_all": False, "case_ids": list(case_ids)}
        if self.config.suite_id:
            payload["suite_id"] = self.config.suite_id
        return self._request("POST", f"add_run/{self.config.project_id}", payload)

    def add_result_for_case(self, run_id: int, case_id: int, passed: bool, comment: str):
        payload = {"status_id": STATUS_PASSED if passed else STATUS_FAILED, "comment": comment}
        return self._request("POST", f"add_result_for_case/{run_id}/{case_id}", payload)


def publish(results, run_name: str, config: TestRailConfig | None = None) -> dict:
    """Publish ``results`` to TestRail. Returns a summary dict.

    Raises:
        TestRailError: on any API failure.
    """
    config = config or TestRailConfig.from_env()
    if config is None:
        return {"published": False, "reason": "TestRail not configured"}

    client = TestRailClient(config)
    title_to_id = client.case_title_to_id()

    matched = [(r, title_to_id[r.name]) for r in results if r.name in title_to_id]
    skipped = [r.name for r in results if r.name not in title_to_id]
    if not matched:
        return {
            "published": False,
            "reason": "no results matched TestRail cases",
            "skipped": skipped,
        }

    run = client.add_run(run_name, [cid for _, cid in matched])
    run_id = run["id"]
    for result, case_id in matched:
        comment = result.error or f"{result.status} ({result.duration_s * 1000:.0f} ms)"
        client.add_result_for_case(run_id, case_id, result.passed, comment)

    return {
        "published": True,
        "run_id": run_id,
        "run_url": f"{config.host}/index.php?/runs/view/{run_id}",
        "pushed": len(matched),
        "skipped": skipped,
    }
