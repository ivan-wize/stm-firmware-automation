"""Bundled example device: **Sprout**, a fictional desktop greenhouse controller.

This module is a worked example of everything you need to test a device with
``fwtest``: a :class:`~fwtest.device.DeviceSpec` (the response contract) and a
:class:`~fwtest.device.Simulator` (so the suite runs without hardware). To test
your own device, copy this file and change the schemas, inventory, and simulator
behaviour - the framework core stays the same.

Everything here is original and fictional; the field names and values do not
describe any real product.
"""

from __future__ import annotations

from typing import Any

from ..device import Device, DeviceSpec, Simulator
from ..schema import Field, Schema

# --- object schemas --------------------------------------------------------

SENSOR_SCHEMA = Schema(
    "sensor",
    (
        Field("name", str),
        Field("kind", str),
        Field("value", float),
        Field("unit", str),
        Field("min", float),
        Field("max", float),
        Field("ok", bool),
        Field("updated_ms", int),
    ),
)

ACTUATOR_SCHEMA = Schema(
    "actuator",
    (
        Field("name", str),
        Field("state", str),
        Field("level", int),
        Field("enabled", bool),
        Field("runtime_ms", int),
    ),
)

CLIMATE_SCHEMA = Schema(
    "climate",
    (
        Field("state", str),
        Field("setpoint_c", float),
        Field("humidity_target", int),
        Field("program", str),
        Field("uptime_ms", int),
    ),
)

FAULT_SCHEMA = Schema(
    "fault",
    (
        Field("name", str),
        Field("active", bool),
        Field("count", int),
        Field("code", str),
        Field("since_ms", int),
    ),
)

SYSTEM_SCHEMA = Schema(
    "system",
    (
        Field("firmware", str),
        Field("hw_rev", str),
        Field("uid", str),
        Field("uptime_ms", int),
        Field("free_heap", int),
    ),
)

# --- device inventory ------------------------------------------------------

SENSORS = (
    "air_temp",
    "air_humidity",
    "soil_moisture",
    "light_lux",
    "reservoir_level",
    "co2_ppm",
)
ACTUATORS = ("grow_light", "mister", "fan", "pump", "heater")
FAULTS = ("reservoir_empty", "sensor_timeout", "over_temp", "light_fault")

SPROUT_SPEC = DeviceSpec(
    name="sprout",
    collection_domains=("sensor", "actuator", "fault"),
    singleton_domains=("climate", "system"),
    schemas={
        "sensor": SENSOR_SCHEMA,
        "actuator": ACTUATOR_SCHEMA,
        "fault": FAULT_SCHEMA,
        "climate": CLIMATE_SCHEMA,
        "system": SYSTEM_SCHEMA,
    },
    inventory={"sensor": SENSORS, "actuator": ACTUATORS, "fault": FAULTS},
)

# --- simulator -------------------------------------------------------------

OVER_TEMP_C = 45.0
RESERVOIR_EMPTY_LEVEL = 0.0

# A decoded device object is dynamically typed (str/int/float/bool fields).
DeviceObject = dict[str, Any]

_SENSOR_DEFAULTS = {
    "air_temp": ("temperature", 22.0, "C", -10.0, 60.0),
    "air_humidity": ("humidity", 55.0, "%", 0.0, 100.0),
    "soil_moisture": ("moisture", 40.0, "%", 0.0, 100.0),
    "light_lux": ("illuminance", 800.0, "lux", 0.0, 50000.0),
    "reservoir_level": ("level", 80.0, "%", 0.0, 100.0),
    "co2_ppm": ("co2", 600.0, "ppm", 0.0, 5000.0),
}

_FAULT_CODES = {
    "reservoir_empty": "E01",
    "sensor_timeout": "E02",
    "over_temp": "E03",
    "light_fault": "E04",
}


class SproutSimulator(Simulator):
    """A stateful, deterministic in-process model of the Sprout controller."""

    def __init__(self) -> None:
        self._clock_ms = 0
        self._reset_state()

    def _reset_state(self) -> None:
        self.sensors: dict[str, DeviceObject] = {}
        for name, (kind, value, unit, lo, hi) in _SENSOR_DEFAULTS.items():
            self.sensors[name] = {
                "name": name,
                "kind": kind,
                "value": float(value),
                "unit": unit,
                "min": float(lo),
                "max": float(hi),
                "ok": True,
                "updated_ms": self._clock_ms,
            }

        self.actuators: dict[str, DeviceObject] = {}
        for name in ACTUATORS:
            self.actuators[name] = {
                "name": name,
                "state": "idle",
                "level": 0,
                "enabled": False,
                "runtime_ms": 0,
            }

        self.faults: dict[str, DeviceObject] = {}
        for name in FAULTS:
            self.faults[name] = {
                "name": name,
                "active": False,
                "count": 0,
                "code": _FAULT_CODES[name],
                "since_ms": 0,
            }

        self.climate: DeviceObject = {
            "state": "idle",
            "setpoint_c": 24.0,
            "humidity_target": 60,
            "program": "default",
            "uptime_ms": 0,
        }
        self.system: DeviceObject = {
            "firmware": "sprout-fw 0.4.1",
            "hw_rev": "B2",
            "uid": "SPRT-0000-DEMO",
            "uptime_ms": 0,
            "free_heap": 18432,
        }

    def _tick(self, ms: int = 10) -> None:
        self._clock_ms += ms
        self.climate["uptime_ms"] = self._clock_ms
        self.system["uptime_ms"] = self._clock_ms

    # -- command handling ---------------------------------------------------

    def handle(self, command: dict) -> dict:
        op = command.get("op")
        try:
            if op == "get":
                return _ok(self._get(command["target"]))
            if op == "set":
                self._set(command["target"], command.get("value"))
                self._recompute()
                self._tick()
                return _ok({})
            if op == "inject":
                self._inject(command["target"], command.get("value"))
                self._recompute()
                self._tick()
                return _ok({})
            if op == "clear":
                self._clear(command["target"])
                self._recompute()
                self._tick()
                return _ok({})
            if op == "clear_faults":
                for fault in self.faults.values():
                    fault["active"] = False
                self._tick()
                return _ok({})
            return _err(f"unknown op {op!r}")
        except KeyError as exc:
            return _err(f"unknown target: {exc.args[0]!r}")
        except (ValueError, TypeError) as exc:
            return _err(str(exc))

    def _get(self, target: str):
        parts = target.split(".")
        domain = parts[0]
        if domain == "sensor":
            return dict(self.sensors) if len(parts) == 1 else dict(self.sensors[parts[1]])
        if domain == "actuator":
            return dict(self.actuators) if len(parts) == 1 else dict(self.actuators[parts[1]])
        if domain == "fault":
            return dict(self.faults) if len(parts) == 1 else dict(self.faults[parts[1]])
        if domain == "climate":
            return dict(self.climate)
        if domain == "system":
            return dict(self.system)
        raise KeyError(target)

    def _set(self, target: str, value) -> None:
        parts = target.split(".")
        if len(parts) != 3:
            raise ValueError(f"set target must be 'domain.object.field', got {target!r}")
        domain, obj, attr = parts
        if domain == "actuator":
            act = self.actuators[obj]
            if attr == "state":
                act["state"] = str(value)
                act["enabled"] = str(value) in ("running", "on")
                act["level"] = 100 if act["enabled"] else 0
            elif attr == "level":
                act["level"] = int(value)
                act["enabled"] = int(value) > 0
                act["state"] = "running" if act["enabled"] else "idle"
            elif attr == "enabled":
                act["enabled"] = bool(value)
                act["state"] = "running" if value else "idle"
                act["level"] = 100 if value else 0
            else:
                raise ValueError(f"actuator has no writable field {attr!r}")
        elif domain == "sensor":
            self.sensors[obj][attr] = value
        elif domain == "climate":
            self.climate[obj] = value  # obj is the field here, e.g. climate.setpoint_c
        else:
            raise ValueError(f"cannot set {target!r}")

    def _inject(self, target: str, value) -> None:
        parts = target.split(".")
        if parts[0] != "sensor" or len(parts) != 2:
            raise ValueError(f"inject target must be 'sensor.<name>', got {target!r}")
        sensor = self.sensors[parts[1]]
        sensor["value"] = float(value)
        sensor["ok"] = True
        sensor["updated_ms"] = self._clock_ms

    def _clear(self, target: str) -> None:
        parts = target.split(".")
        if parts[0] != "sensor" or len(parts) != 2:
            raise ValueError(f"clear target must be 'sensor.<name>', got {target!r}")
        _kind, value, _unit, _lo, _hi = _SENSOR_DEFAULTS[parts[1]]
        self.sensors[parts[1]].update(
            {"value": float(value), "ok": True, "updated_ms": self._clock_ms}
        )

    # -- fault + safety model ----------------------------------------------

    def _recompute(self) -> None:
        air_temp = float(self.sensors["air_temp"]["value"])
        reservoir = float(self.sensors["reservoir_level"]["value"])
        light_lux = float(self.sensors["light_lux"]["value"])
        grow_light_on = bool(self.actuators["grow_light"]["enabled"])

        self._raise_fault("over_temp", air_temp >= OVER_TEMP_C)
        self._raise_fault("reservoir_empty", reservoir <= RESERVOIR_EMPTY_LEVEL)
        self._raise_fault("light_fault", grow_light_on and light_lux < 1.0)
        self._raise_fault("sensor_timeout", any(not s["ok"] for s in self.sensors.values()))

        if self.faults["over_temp"]["active"]:
            self._shutdown("heater")
        if self.faults["reservoir_empty"]["active"]:
            self._shutdown("pump")
        if self.faults["light_fault"]["active"]:
            self._shutdown("grow_light")

        any_active = any(f["active"] for f in self.faults.values())
        self.climate["state"] = "fault" if any_active else "growing"

    def _raise_fault(self, name: str, condition: bool) -> None:
        fault = self.faults[name]
        if condition and not fault["active"]:
            fault["active"] = True
            fault["count"] = int(fault["count"]) + 1
            fault["since_ms"] = self._clock_ms
        elif not condition:
            fault["active"] = False

    def _shutdown(self, actuator: str) -> None:
        act = self.actuators[actuator]
        act["state"] = "idle"
        act["enabled"] = False
        act["level"] = 0


def _ok(data) -> dict:
    return {"ok": True, "data": data}


def _err(message: str) -> dict:
    return {"ok": False, "error": message}


SPROUT = Device(spec=SPROUT_SPEC, make_simulator=SproutSimulator)
