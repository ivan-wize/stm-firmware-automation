"""Tests for the TestRail config/skip logic - no network involved."""

from fwtest import testrail
from fwtest.testrail import TestRailConfig

ENV_VARS = [
    "TESTRAIL_HOST",
    "TESTRAIL_USER",
    "TESTRAIL_API_KEY",
    "TESTRAIL_PASSWORD",
    "TESTRAIL_PROJECT_ID",
    "TESTRAIL_SUITE_ID",
]


def _clear_env(monkeypatch):
    for var in ENV_VARS:
        monkeypatch.delenv(var, raising=False)


def test_from_env_returns_none_when_unconfigured(monkeypatch):
    _clear_env(monkeypatch)
    assert TestRailConfig.from_env() is None


def test_from_env_parses_configuration(monkeypatch):
    _clear_env(monkeypatch)
    monkeypatch.setenv("TESTRAIL_HOST", "https://example.testrail.io/")
    monkeypatch.setenv("TESTRAIL_USER", "user@example.com")
    monkeypatch.setenv("TESTRAIL_API_KEY", "secret-key")
    monkeypatch.setenv("TESTRAIL_PROJECT_ID", "42")
    monkeypatch.setenv("TESTRAIL_SUITE_ID", "7")

    config = TestRailConfig.from_env()
    assert config is not None
    assert config.host == "https://example.testrail.io"  # trailing slash stripped
    assert config.project_id == 42
    assert config.suite_id == 7


def test_publish_skips_cleanly_when_unconfigured(monkeypatch):
    _clear_env(monkeypatch)
    outcome = testrail.publish([], "run name")
    assert outcome == {"published": False, "reason": "TestRail not configured"}
