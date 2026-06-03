import pytest
from fwtest.assertions import evaluate, parse_value, resolve
from fwtest.devices.sprout import SPROUT_SPEC

SNAPSHOT = {
    "sensor": {"air_temp": {"name": "air_temp", "value": 22.0, "unit": "C", "ok": True}},
    "actuator": {"fan": {"name": "fan", "state": "idle", "enabled": False, "level": 0}},
    "climate": {"state": "idle", "setpoint_c": 24.0},
}


@pytest.mark.parametrize(
    "token,expected",
    [
        ("42", 42),
        ("4.2", 4.2),
        ("true", True),
        ("false", False),
        ("null", None),
        ('"running"', "running"),
        ("idle", "idle"),
    ],
)
def test_parse_value(token, expected):
    assert parse_value(token) == expected


def test_missing_path_resolution_contract():
    # A present path resolves to its value.
    assert resolve(SNAPSHOT, "sensor.air_temp.value") == 22.0
    # Missing paths report cleanly via the documented 'exists' contract...
    assert evaluate(SNAPSHOT, "sensor.air_temp.value exists", SPROUT_SPEC).passed is True
    assert evaluate(SNAPSHOT, "sensor.nope.value exists", SPROUT_SPEC).passed is False
    # ...and every missing path resolves to the same sentinel object (identity).
    assert resolve(SNAPSHOT, "a.b") is resolve(SNAPSHOT, "c.d.e")


@pytest.mark.parametrize(
    "expr,passed",
    [
        ("sensor.air_temp.value == 22.0", True),
        ("sensor.air_temp.value == 23", False),
        ("sensor.air_temp.value > 20", True),
        ("sensor.air_temp.value <= 22", True),
        ('actuator.fan.state == "idle"', True),
        ("actuator.fan.enabled == false", True),
        ("sensor.air_temp.value within 10% of 24", True),
        ("sensor.air_temp.value within 1% of 30", False),
        ("sensor.air_temp.value exists", True),
        ("sensor.air_temp.missing exists", False),
    ],
)
def test_evaluate(expr, passed):
    assert evaluate(SNAPSHOT, expr, SPROUT_SPEC).passed is passed


def test_exists_treats_null_as_not_present():
    # 'exists' is documented as "present and not null" - pin that contract.
    snap = {"a": {"present": 1, "nullish": None}}
    assert evaluate(snap, "a.present exists", SPROUT_SPEC).passed is True
    assert evaluate(snap, "a.nullish exists", SPROUT_SPEC).passed is False


def test_schema_check_needs_a_spec():
    # Without a spec, a schema check fails gracefully rather than crashing.
    result = evaluate(SNAPSHOT, "sensor.air_temp matches schema", None)
    assert result.passed is False
    assert "spec" in result.detail


def test_unparseable_expression_fails_cleanly():
    result = evaluate(SNAPSHOT, "this is not valid", SPROUT_SPEC)
    assert result.passed is False
    assert "parse" in result.detail
