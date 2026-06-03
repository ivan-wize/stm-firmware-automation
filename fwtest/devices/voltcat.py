"""Bundled example device: **Voltcat**, a fictional benchtop DC power supply.

Voltcat exists to show the framework is genuinely device-agnostic. Its
vocabulary looks nothing like Sprout's: the domains are ``channel`` / ``meter`` /
``protection`` / ``info`` / ``calibration`` (vs Sprout's sensor/actuator/fault/
climate/system), it has a different object count, a **nullable** field that
Sprout doesn't use (``calibration.last_cal_iso`` is ``null`` until the unit is
calibrated), and a mix of int (millivolt set-points) and float (measured)
quantities.

Everything here is original and fictional. See ``contributing`` docs for how to
add your own device the same way.
"""

from __future__ import annotations

from typing import Any

from ..device import Device, DeviceSpec, Simulator
from ..schema import Field, Schema

# --- object schemas --------------------------------------------------------

CHANNEL_SCHEMA = Schema(
    "channel",
    (
        Field("name", str),
        Field("set_mv", int),  # programmed output voltage (millivolts)
        Field("set_ma", int),  # programmed current limit (milliamps)
        Field("out_mv", float),  # measured output voltage
        Field("out_ma", float),  # measured output current
        Field("enabled", bool),
        Field("mode", str),  # "off" | "cv" | "cc"
    ),
)

METER_SCHEMA = Schema(
    "meter",
    (
        Field("name", str),
        Field("value", float),
        Field("unit", str),
        Field("ok", bool),
    ),
)

PROTECTION_SCHEMA = Schema(
    "protection",
    (
        Field("name", str),
        Field("tripped", bool),
        Field("threshold", float),
        Field("trips", int),
        Field("code", str),
    ),
)

INFO_SCHEMA = Schema(
    "info",
    (
        Field("model", str),
        Field("firmware", str),
        Field("serial", str),
        Field("uptime_s", int),
    ),
)

CALIBRATION_SCHEMA = Schema(
    "calibration",
    (
        Field("cal_count", int),
        Field("last_cal_iso", str, nullable=True),  # null until first calibration
        Field("reference_mv", float),
        Field("valid", bool),
    ),
)

# --- device inventory ------------------------------------------------------

CHANNELS = ("out1", "out2")
METERS = ("vbus", "ibus", "temp")
PROTECTIONS = ("ovp", "ocp", "otp")

VOLTCAT_SPEC = DeviceSpec(
    name="voltcat",
    collection_domains=("channel", "meter", "protection"),
    singleton_domains=("info", "calibration"),
    schemas={
        "channel": CHANNEL_SCHEMA,
        "meter": METER_SCHEMA,
        "protection": PROTECTION_SCHEMA,
        "info": INFO_SCHEMA,
        "calibration": CALIBRATION_SCHEMA,
    },
    inventory={"channel": CHANNELS, "meter": METERS, "protection": PROTECTIONS},
)

# --- simulator -------------------------------------------------------------

OVP_MV = 15000.0  # over-voltage trip (mV)
OCP_MA = 3000.0  # over-current trip (mA)
OTP_C = 70.0  # over-temperature trip (°C)

DeviceObject = dict[str, Any]

_METER_DEFAULTS = {
    "vbus": ("V", 0.0),
    "ibus": ("A", 0.0),
    "temp": ("C", 25.0),
}

_PROTECTION = {
    "ovp": ("V01", OVP_MV),
    "ocp": ("C01", OCP_MA),
    "otp": ("T01", OTP_C),
}


class VoltcatSimulator(Simulator):
    """A stateful, deterministic in-process model of the Voltcat supply."""

    def __init__(self) -> None:
        self._clock_s = 0
        self._reset_state()

    def _reset_state(self) -> None:
        self.channels: dict[str, DeviceObject] = {}
        for name in CHANNELS:
            self.channels[name] = {
                "name": name,
                "set_mv": 5000,
                "set_ma": 1000,
                "out_mv": 0.0,
                "out_ma": 0.0,
                "enabled": False,
                "mode": "off",
            }

        self.meters: dict[str, DeviceObject] = {}
        for name, (unit, value) in _METER_DEFAULTS.items():
            self.meters[name] = {"name": name, "value": float(value), "unit": unit, "ok": True}

        self.protections: dict[str, DeviceObject] = {}
        for name, (code, threshold) in _PROTECTION.items():
            self.protections[name] = {
                "name": name,
                "tripped": False,
                "threshold": float(threshold),
                "trips": 0,
                "code": code,
            }

        self.info: DeviceObject = {
            "model": "Voltcat VC-200",
            "firmware": "vc-fw 1.2.0",
            "serial": "VC200-DEMO-0001",
            "uptime_s": 0,
        }
        self.calibration: DeviceObject = {
            "cal_count": 0,
            "last_cal_iso": None,  # never calibrated -> exercises a nullable field
            "reference_mv": 5000.0,
            "valid": False,
        }

    def _tick(self, seconds: int = 1) -> None:
        self._clock_s += seconds
        self.info["uptime_s"] = self._clock_s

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
                for prot in self.protections.values():
                    prot["tripped"] = False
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
        if domain == "channel":
            return dict(self.channels) if len(parts) == 1 else dict(self.channels[parts[1]])
        if domain == "meter":
            return dict(self.meters) if len(parts) == 1 else dict(self.meters[parts[1]])
        if domain == "protection":
            return dict(self.protections) if len(parts) == 1 else dict(self.protections[parts[1]])
        if domain == "info":
            return dict(self.info)
        if domain == "calibration":
            return dict(self.calibration)
        raise KeyError(target)

    def _set(self, target: str, value) -> None:
        parts = target.split(".")
        if len(parts) != 3:
            raise ValueError(f"set target must be 'domain.object.field', got {target!r}")
        domain, obj, attr = parts
        if domain == "channel":
            chan = self.channels[obj]
            if attr == "enabled":
                chan["enabled"] = bool(value)
            elif attr in ("set_mv", "set_ma"):
                chan[attr] = int(value)
            else:
                raise ValueError(f"channel has no writable field {attr!r}")
            self._drive_channel(obj)
        elif domain == "meter":
            self.meters[obj][attr] = value
        elif domain == "calibration":
            self.calibration[obj] = value  # obj is the field, e.g. calibration.valid
        else:
            raise ValueError(f"cannot set {target!r}")

    def _inject(self, target: str, value) -> None:
        parts = target.split(".")
        if parts[0] != "meter" or len(parts) != 2:
            raise ValueError(f"inject target must be 'meter.<name>', got {target!r}")
        meter = self.meters[parts[1]]
        meter["value"] = float(value)
        meter["ok"] = True

    def _clear(self, target: str) -> None:
        parts = target.split(".")
        if parts[0] != "meter" or len(parts) != 2:
            raise ValueError(f"clear target must be 'meter.<name>', got {target!r}")
        _unit, value = _METER_DEFAULTS[parts[1]]
        self.meters[parts[1]].update({"value": float(value), "ok": True})

    # -- electrical + protection model -------------------------------------

    def _drive_channel(self, name: str) -> None:
        """A simple model: an enabled channel sources its programmed voltage and
        is modelled as delivering up to its programmed current limit."""
        chan = self.channels[name]
        if chan["enabled"]:
            chan["out_mv"] = float(chan["set_mv"])
            chan["out_ma"] = float(chan["set_ma"])
            chan["mode"] = "cv"
        else:
            chan["out_mv"] = 0.0
            chan["out_ma"] = 0.0
            chan["mode"] = "off"

    def _recompute(self) -> None:
        temp_c = float(self.meters["temp"]["value"])
        max_out_mv = max(float(c["out_mv"]) for c in self.channels.values())
        max_out_ma = max(float(c["out_ma"]) for c in self.channels.values())

        self._trip("otp", temp_c >= OTP_C)
        self._trip("ovp", max_out_mv >= OVP_MV)
        self._trip("ocp", max_out_ma >= OCP_MA)

        # Any protection trip shuts every channel down (safety interlock).
        if any(p["tripped"] for p in self.protections.values()):
            for name in self.channels:
                self.channels[name]["enabled"] = False
                self._drive_channel(name)

    def _trip(self, name: str, condition: bool) -> None:
        prot = self.protections[name]
        if condition and not prot["tripped"]:
            prot["tripped"] = True
            prot["trips"] = int(prot["trips"]) + 1
        elif not condition:
            prot["tripped"] = False


def _ok(data) -> dict:
    return {"ok": True, "data": data}


def _err(message: str) -> dict:
    return {"ok": False, "error": message}


VOLTCAT = Device(spec=VOLTCAT_SPEC, make_simulator=VoltcatSimulator)
