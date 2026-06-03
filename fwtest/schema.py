"""Lightweight, typed contract schemas for validating device JSON responses.

A :class:`Schema` declares the exact set of fields an object returned by the
device firmware must contain, along with each field's expected Python type.
:meth:`Schema.validate` checks a response for missing fields, unexpected extra
fields, and type mismatches, reporting *all* problems at once so a single test
run surfaces the complete contract drift.

This module is device-agnostic: schemas are data, defined per device.
"""

from __future__ import annotations

from dataclasses import dataclass


class ContractViolation(Exception):
    """Raised when a device response does not match its declared schema."""


@dataclass(frozen=True)
class Field:
    """A single expected field in a device object.

    Attributes:
        name: the JSON key.
        type: the expected Python type (``int``, ``float``, ``str``, ``bool``).
        nullable: if ``True``, a value of ``None`` is also accepted.
    """

    name: str
    type: type
    nullable: bool = False


@dataclass(frozen=True)
class Schema:
    """An ordered collection of :class:`Field` definitions for one object type."""

    name: str
    fields: tuple

    def field_names(self) -> set:
        return {f.name for f in self.fields}

    def _type_ok(self, field: Field, value: object) -> bool:
        if value is None:
            return field.nullable
        # bool is a subclass of int in Python; keep them distinct.
        if field.type is int:
            return isinstance(value, int) and not isinstance(value, bool)
        if field.type is float:
            # Accept ints where a float is expected (JSON has no float/int split).
            return isinstance(value, (int, float)) and not isinstance(value, bool)
        if field.type is bool:
            return isinstance(value, bool)
        return isinstance(value, field.type)

    def validate(self, obj: dict) -> None:
        """Validate ``obj`` against this schema.

        Raises:
            ContractViolation: if any field is missing, unexpected, or the wrong
                type. The message lists every problem found.
        """
        if not isinstance(obj, dict):
            raise ContractViolation(f"{self.name}: expected an object, got {type(obj).__name__}")

        expected = self.field_names()
        actual = set(obj.keys())

        # Collect every problem before raising, so one run surfaces the complete
        # contract drift instead of failing on the first mismatch.
        problems = []

        missing = sorted(expected - actual)
        if missing:
            problems.append(f"missing fields {missing}")

        extra = sorted(actual - expected)
        if extra:
            problems.append(f"unexpected fields {extra}")

        wrong_type = []
        for field in self.fields:
            if field.name in obj and not self._type_ok(field, obj[field.name]):
                got = type(obj[field.name]).__name__
                wrong_type.append(f"{field.name} (want {field.type.__name__}, got {got})")
        if wrong_type:
            problems.append("wrong types: " + ", ".join(wrong_type))

        if problems:
            raise ContractViolation(f"{self.name}: " + "; ".join(problems))
