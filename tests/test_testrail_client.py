"""Exercise the TestRail API client with urllib mocked - no network."""

import json
import urllib.error
from unittest import mock

import pytest
from fwtest.runner import TestResult
from fwtest.testrail import TestRailClient, TestRailConfig, TestRailError, publish

_CASES = {"cases": [{"id": 7, "title": "a"}]}


def _config():
    return TestRailConfig(
        host="https://example.testrail.io", user="u@e.com", secret="k", project_id=1
    )


def _resp(payload):
    """A context-manager mock whose .read() returns JSON bytes."""
    cm = mock.MagicMock()
    cm.__enter__.return_value.read.return_value = json.dumps(payload).encode()
    return cm


def test_case_title_to_id_parses_wrapped_shape():
    client = TestRailClient(_config())
    with mock.patch("urllib.request.urlopen", return_value=_resp(_CASES)):
        assert client.case_title_to_id() == {"a": 7}


def test_case_title_to_id_parses_bare_list_shape():
    client = TestRailClient(_config())
    with mock.patch("urllib.request.urlopen", return_value=_resp([{"id": 3, "title": "b"}])):
        assert client.case_title_to_id() == {"b": 3}


def test_publish_happy_path_pushes_matched_results():
    results = [TestResult("a", True, [], duration_s=0.01)]
    replies = iter(
        [
            {"cases": [{"id": 7, "title": "a"}]},  # get_cases
            {"id": 99},  # add_run
            {},  # add_result_for_case
        ]
    )
    with mock.patch("urllib.request.urlopen", side_effect=lambda *a, **k: _resp(next(replies))):
        out = publish(results, "run", _config())
    assert out["published"] is True
    assert out["pushed"] == 1
    assert out["run_id"] == 99
    assert "runs/view/99" in out["run_url"]


def test_publish_skips_when_no_case_titles_match():
    results = [TestResult("unmatched", True, [])]
    with mock.patch("urllib.request.urlopen", return_value=_resp(_CASES)):
        out = publish(results, "run", _config())
    assert out["published"] is False
    assert "no results matched" in out["reason"]


def test_http_error_becomes_testrailerror():
    client = TestRailClient(_config())
    err = urllib.error.HTTPError("http://x", 403, "Forbidden", {}, None)  # type: ignore[arg-type]
    with mock.patch("urllib.request.urlopen", side_effect=err), pytest.raises(TestRailError):
        client.case_title_to_id()
