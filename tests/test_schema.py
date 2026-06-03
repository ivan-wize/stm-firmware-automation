import pytest
from fwtest.devices.sprout import SENSOR_SCHEMA
from fwtest.schema import ContractViolation, Field, Schema

GOOD_SENSOR = {
    "name": "air_temp",
    "kind": "temperature",
    "value": 22.0,
    "unit": "C",
    "min": -10.0,
    "max": 60.0,
    "ok": True,
    "updated_ms": 0,
}


def test_valid_object_passes():
    SENSOR_SCHEMA.validate(GOOD_SENSOR)  # should not raise


def test_int_accepted_where_float_expected():
    SENSOR_SCHEMA.validate(dict(GOOD_SENSOR, value=22))


def test_missing_field_reported():
    obj = dict(GOOD_SENSOR)
    del obj["unit"]
    with pytest.raises(ContractViolation) as exc:
        SENSOR_SCHEMA.validate(obj)
    assert "missing fields ['unit']" in str(exc.value)


def test_extra_field_reported():
    with pytest.raises(ContractViolation) as exc:
        SENSOR_SCHEMA.validate(dict(GOOD_SENSOR, debug_flag=1))
    assert "unexpected fields ['debug_flag']" in str(exc.value)


def test_wrong_type_reported():
    with pytest.raises(ContractViolation) as exc:
        SENSOR_SCHEMA.validate(dict(GOOD_SENSOR, ok="yes"))
    assert "wrong types" in str(exc.value)
    assert "ok" in str(exc.value)


def test_bool_not_accepted_as_int():
    schema = Schema("t", (Field("n", int),))
    with pytest.raises(ContractViolation):
        schema.validate({"n": True})


def test_nullable_field():
    schema = Schema("t", (Field("n", str, nullable=True),))
    schema.validate({"n": None})  # should not raise
