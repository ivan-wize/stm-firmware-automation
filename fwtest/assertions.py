"""A small assertion DSL for expressing checks against a device snapshot.

Supported expressions (one per check)::

    <path> matches schema          # validate object against its contract
    <path> exists                  # field is present and not null
    <path> == <value>              # also != >= <= > <
    <path> within <pct>% of <num>  # |observed - num| <= pct% of |num|

Where ``<path>`` is a dotted route into the snapshot, e.g.
``sensor.air_temp.value`` or ``actuator.fan.state``, and ``<value>`` may be a
number, ``true``/``false``, or a (optionally quoted) string.

``matches schema`` resolves the object's schema through the active
:class:`~fwtest.device.DeviceSpec`, so the DSL is device-agnostic.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from .device import DeviceSpec
from .schema import ContractViolation

# Unique sentinel for "path not found", so a legitimate None value is never
# confused with an absent field.
_MISSING = object()


@dataclass
class CheckResult:
    """Outcome of evaluating a single check expression."""

    expression: str
    passed: bool
    observed: object
    detail: str = ""


_NUM_RE = r"-?(?:\d+\.\d*|\.\d+|\d+)(?:[eE][-+]?\d+)?"

_SCHEMA_RE = re.compile(r"^(?P<path>[\w.]+)\s+matches\s+schema$")
_EXISTS_RE = re.compile(r"^(?P<path>[\w.]+)\s+exists$")
_WITHIN_RE = re.compile(
    r"^(?P<path>[\w.]+)\s+within\s+(?P<pct>" + _NUM_RE + r")%\s+of\s+(?P<target>" + _NUM_RE + r")$"
)
_COMPARE_RE = re.compile(r"^(?P<path>[\w.]+)\s+(?P<op>==|!=|>=|<=|>|<)\s+(?P<value>.+)$")

_OPERATORS = {
    "==": lambda a, b: a == b,
    "!=": lambda a, b: a != b,
    ">": lambda a, b: a > b,
    "<": lambda a, b: a < b,
    ">=": lambda a, b: a >= b,
    "<=": lambda a, b: a <= b,
}


def resolve(snapshot: dict, path: str):
    """Walk a dotted ``path`` into ``snapshot``; return the missing sentinel if absent."""
    node = snapshot
    for part in path.split("."):
        if isinstance(node, dict) and part in node:
            node = node[part]
        else:
            return _MISSING
    return node


def parse_value(token: str):
    """Parse a literal token into a Python value.

    Order matters: quoted strings first, then bool/null keywords, then numbers,
    falling back to a bare string.
    """
    token = token.strip()
    if len(token) >= 2 and token[0] in "\"'" and token[-1] == token[0]:
        return token[1:-1]  # quoted string: strip the quotes
    low = token.lower()
    if low == "true":
        return True
    if low == "false":
        return False
    if low in ("null", "none"):
        return None
    try:
        return int(token)
    except ValueError:
        pass
    try:
        return float(token)
    except ValueError:
        return token


def evaluate(snapshot: dict, expression: str, spec: DeviceSpec | None = None) -> CheckResult:
    """Evaluate one check ``expression`` against ``snapshot``.

    ``spec`` is required only for ``matches schema`` checks.
    """
    expr = expression.strip()

    # Try each grammar form in turn; an unmatched expression fails cleanly below
    # rather than raising, so a typo in a plan is reported, never crashes a run.
    m = _SCHEMA_RE.match(expr)
    if m:
        return _eval_schema(snapshot, expr, m.group("path"), spec)

    m = _EXISTS_RE.match(expr)
    if m:
        value = resolve(snapshot, m.group("path"))
        # "exists" means present AND non-null (a null field is treated as absent).
        present = value is not _MISSING and value is not None
        return CheckResult(expr, present, None if value is _MISSING else value)

    m = _WITHIN_RE.match(expr)
    if m:
        return _eval_within(snapshot, expr, m)

    m = _COMPARE_RE.match(expr)
    if m:
        return _eval_compare(snapshot, expr, m)

    return CheckResult(expr, False, None, detail="could not parse expression")


def _eval_schema(snapshot: dict, expr: str, path: str, spec: DeviceSpec | None) -> CheckResult:
    if spec is None:
        return CheckResult(expr, False, None, detail="no device spec provided for schema check")
    obj = resolve(snapshot, path)
    if obj is _MISSING:
        return CheckResult(expr, False, None, detail=f"object {path!r} not in snapshot")
    try:
        schema = spec.schema_for(path)
    except KeyError as exc:
        return CheckResult(expr, False, obj, detail=str(exc))
    try:
        schema.validate(obj)
    except ContractViolation as exc:
        return CheckResult(expr, False, sorted(obj.keys()), detail=str(exc))
    return CheckResult(expr, True, "schema ok")


def _eval_within(snapshot: dict, expr: str, m) -> CheckResult:
    observed = resolve(snapshot, m.group("path"))
    if observed is _MISSING:
        return CheckResult(expr, False, None, detail="path not found")
    if not isinstance(observed, (int, float)) or isinstance(observed, bool):
        return CheckResult(expr, False, observed, detail="observed value is not numeric")
    pct = float(m.group("pct"))
    target = float(m.group("target"))
    tolerance = abs(target) * (pct / 100.0)
    passed = abs(observed - target) <= tolerance
    return CheckResult(expr, passed, observed, detail=f"target={target} tol=±{tolerance:g}")


def _eval_compare(snapshot: dict, expr: str, m) -> CheckResult:
    observed = resolve(snapshot, m.group("path"))
    if observed is _MISSING:
        return CheckResult(expr, False, None, detail="path not found")
    expected = parse_value(m.group("value"))
    op = _OPERATORS[m.group("op")]
    try:
        passed = bool(op(observed, expected))
    except TypeError:
        return CheckResult(
            expr, False, observed, detail=f"cannot compare {observed!r} with {expected!r}"
        )
    return CheckResult(expr, passed, observed, detail=f"expected {m.group('op')} {expected!r}")
