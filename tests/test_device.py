import pytest
from fwtest.devices.sprout import SENSOR_SCHEMA, SPROUT_SPEC
from fwtest.testplan import generate_dynamic_cases


def test_schema_for_resolves_object_paths():
    assert SPROUT_SPEC.schema_for("sensor.air_temp") is SENSOR_SCHEMA
    assert SPROUT_SPEC.schema_for("climate").name == "climate"


def test_schema_for_rejects_non_objects():
    with pytest.raises(KeyError):
        SPROUT_SPEC.schema_for("sensor")  # a domain, not an object
    with pytest.raises(KeyError):
        SPROUT_SPEC.schema_for("nope")


def test_iter_object_paths_covers_every_object():
    paths = list(SPROUT_SPEC.iter_object_paths())
    # 6 sensors + 5 actuators + 4 faults + climate + system
    assert len(paths) == 17
    assert "sensor.air_temp" in paths
    assert "climate" in paths and "system" in paths


def test_dynamic_cases_one_per_object():
    cases = generate_dynamic_cases(SPROUT_SPEC)
    assert len(cases) == 17
    assert all(len(c.checks) == 1 and c.checks[0].endswith("matches schema") for c in cases)
