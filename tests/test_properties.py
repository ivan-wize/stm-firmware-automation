"""Property-based tests (Hypothesis) for the two purest units: the schema
engine and the assertion parser. A contract-validation tool is the ideal place
to assert invariants over generated input rather than hand-picked examples."""

import pytest

pytest.importorskip("hypothesis")
from fwtest.assertions import CheckResult, evaluate, parse_value
from fwtest.schema import ContractViolation, Field, Schema
from hypothesis import given
from hypothesis import strategies as st

SCHEMA = Schema("t", (Field("i", int), Field("f", float), Field("s", str), Field("b", bool)))
KEYS = ("i", "f", "s", "b")


@given(
    st.integers(),
    st.floats(allow_nan=False, allow_infinity=False),
    st.text(),
    st.booleans(),
)
def test_object_built_exactly_from_schema_always_validates(i, f, s, b):
    SCHEMA.validate({"i": i, "f": f, "s": s, "b": b})


@given(st.sampled_from(KEYS))
def test_dropping_any_field_always_fails(field):
    obj = {"i": 1, "f": 1.0, "s": "x", "b": True}
    obj.pop(field)
    with pytest.raises(ContractViolation):
        SCHEMA.validate(obj)


@given(st.text(min_size=1).filter(lambda k: k not in KEYS))
def test_any_extra_field_always_fails(extra):
    obj = {"i": 1, "f": 1.0, "s": "x", "b": True, extra: 0}
    with pytest.raises(ContractViolation):
        SCHEMA.validate(obj)


@given(st.integers())
def test_parse_value_round_trips_ints(x):
    assert parse_value(str(x)) == x


@given(st.booleans())
def test_parse_value_round_trips_bools(b):
    assert parse_value("true" if b else "false") is b


@given(st.text())
def test_evaluate_is_total_and_never_raises(expr):
    # evaluate() must be total: ANY string yields a well-formed CheckResult
    # (with a real bool verdict and a string detail), never an exception.
    result = evaluate({}, expr, None)
    assert isinstance(result, CheckResult)
    assert isinstance(result.passed, bool)
    assert isinstance(result.detail, str)
