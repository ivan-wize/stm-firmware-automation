"""Unit tests for the DriftingSimulator test helper itself."""

from fwtest.devices import get_device
from fwtest.testing import DriftingSimulator


def _base():
    return get_device("sprout").make_simulator()


def test_singleton_object_is_corrupted():
    sim = DriftingSimulator(_base(), "system", lambda o: o.pop("free_heap"))
    data = sim.handle({"op": "get", "target": "system"})["data"]
    assert "free_heap" not in data


def test_collection_object_corrupted_when_whole_domain_is_fetched():
    sim = DriftingSimulator(_base(), "sensor.air_temp", lambda o: o.pop("unit"))
    data = sim.handle({"op": "get", "target": "sensor"})["data"]
    assert "unit" not in data["air_temp"]  # the targeted object drifted
    assert "unit" in data["air_humidity"]  # siblings are untouched


def test_collection_object_corrupted_when_fetched_directly():
    sim = DriftingSimulator(_base(), "sensor.air_temp", lambda o: o.pop("unit"))
    data = sim.handle({"op": "get", "target": "sensor.air_temp"})["data"]
    assert "unit" not in data


def test_non_get_commands_pass_through_untouched():
    sim = DriftingSimulator(_base(), "system", lambda o: o.clear())
    response = sim.handle({"op": "set", "target": "actuator.fan.state", "value": "running"})
    assert response["ok"] is True  # corruption only applies to get responses


def test_error_responses_pass_through_untouched():
    sim = DriftingSimulator(_base(), "system", lambda o: o.clear())
    response = sim.handle({"op": "bogus"})
    assert response["ok"] is False
