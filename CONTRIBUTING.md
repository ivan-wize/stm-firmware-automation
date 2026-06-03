# Contributing to fwtest

Thanks for taking the time to contribute! `fwtest` is a device-agnostic
serial/JSON contract-testing framework for embedded firmware, and its whole
reason for existing is to make adding a new device easy. This guide walks you
through exactly that, plus the local dev loop (the same one CI enforces) and
what we expect from a pull request.

- **License:** MIT
- **Python:** 3.9+ (CI runs on 3.9, 3.11, and 3.12)
- **Repo:** https://github.com/ivan-wize/stm-firmware-test-automation
  (the repo *is* the `fwtest` tool)

---

## TL;DR

```bash
# zero-install: run the bundled simulator straight from the source tree
python3 -m fwtest run --device sprout --dynamic

# or install in editable mode with the dev extras, then use the console script
python3 -m pip install --upgrade pip && pip install -e ".[dev]"
fwtest run --device sprout --dynamic
```

The framework core (transport, protocol, schema validation, assertions, runner,
reporting) knows nothing about any specific device. Everything device-specific
lives in one file under `fwtest/devices/`. To add a device, you write that file,
register it, and drop in a test plan.

---

## Adding a new device (the core extension point)

There are exactly **three steps**. The worked example to copy is
[`fwtest/devices/sprout.py`](fwtest/devices/sprout.py) - a fictional greenhouse
controller with a full `DeviceSpec` and an in-process `Simulator`.

### 1. Create `fwtest/devices/<name>.py`

This module declares the device's response **contract** and an in-process
**simulator** so the suite can run with no hardware. You need:

- one or more **`Schema`** objects (a `Schema` is a name plus a tuple of
  `Field(name, type)` - `type` is `int`, `float`, `str`, or `bool`);
- a **`DeviceSpec`** describing the device: its `name`, its
  `collection_domains` (domains that hold many named objects, e.g. `"sensor"`),
  its `singleton_domains` (single-object domains, e.g. `"system"`), the
  `schemas` map (`domain -> Schema`), and the `inventory` map
  (`collection_domain -> object names`);
- a **`Simulator`** subclass implementing `handle(command: dict) -> dict`,
  returning `{"ok": True, "data": {...}}` or `{"ok": False, "error": "..."}`;
- a module-level **`Device(spec=..., make_simulator=...)`** export.

A minimal device - a single temperature sensor plus a `system` singleton:

```python
# fwtest/devices/thermo.py
from __future__ import annotations

from ..device import Device, DeviceSpec, Simulator
from ..schema import Field, Schema

SENSOR = Schema("sensor", (
    Field("name", str),
    Field("value", float),
    Field("unit", str),
    Field("ok", bool),
))
SYSTEM = Schema("system", (
    Field("firmware", str),
    Field("uptime_ms", int),
))

THERMO_SPEC = DeviceSpec(
    name="thermo",
    collection_domains=("sensor",),
    singleton_domains=("system",),
    schemas={"sensor": SENSOR, "system": SYSTEM},
    inventory={"sensor": ("probe",)},
)
```

...and a small simulator stub that answers the five supported verbs:

```python
class ThermoSimulator(Simulator):
    def __init__(self) -> None:
        self.probe = {"name": "probe", "value": 21.0, "unit": "C", "ok": True}
        self.system = {"firmware": "thermo 0.1.0", "uptime_ms": 0}

    def handle(self, command: dict) -> dict:
        op = command.get("op")
        try:
            if op == "get":
                target = command["target"]
                obj = self.probe if target.startswith("sensor") else self.system
                return {"ok": True, "data": dict(obj)}
            if op == "set":           # e.g. sensor.probe.unit
                self.probe[command["target"].split(".")[-1]] = command.get("value")
            elif op == "inject":      # test hook: force a reading
                self.probe["value"] = float(command.get("value"))
            elif op == "clear":       # reset the sensor
                self.probe.update(value=21.0, ok=True)
            elif op == "clear_faults":
                self.probe["ok"] = True
            else:
                return {"ok": False, "error": f"unknown op {op!r}"}
            return {"ok": True, "data": {}}
        except (KeyError, ValueError, TypeError) as exc:
            return {"ok": False, "error": str(exc)}

THERMO = Device(spec=THERMO_SPEC, make_simulator=ThermoSimulator)
```

### 2. Register it in `fwtest/devices/__init__.py`

Import your `Device` and add it to the `REGISTRY` dict, keyed by name:

```python
from .thermo import THERMO

REGISTRY: dict = {
    "sprout": SPROUT,
    "thermo": THERMO,   # <- your device
}
```

The CLI's `--device` choices come from this registry, so once it's here you can
drive it immediately:

```bash
python3 -m fwtest run --device thermo --dynamic
```

### 3. Add `testplans/<name>.json` with behaviour tests

Drop a JSON test plan alongside the others (see
[`testplans/sprout.json`](testplans/sprout.json)). Each test is a `setup` →
`checks` → `teardown` sequence. You don't need to write a schema check per
object: the device-agnostic test suite **auto-parameterizes over `REGISTRY`**,
so contract coverage for every object you declared is generated automatically.
Behaviour tests are where you describe what your firmware should *do*.

```json
{
  "name": "Thermo behaviour suite",
  "tests": [
    {
      "name": "sensor: probe reads back an injected value",
      "setup": ["inject sensor.probe 42.0"],
      "checks": [
        "sensor.probe matches schema",
        "sensor.probe.value == 42.0",
        "sensor.probe.unit == \"C\""
      ],
      "teardown": ["clear sensor.probe"]
    }
  ]
}
```

That's the whole extension point. The core never changes.

---

## The wire protocol

Devices (and simulators) speak line-oriented JSON: one request and one response
per line, newline-framed. Supported verbs: `get`, `set`, `inject`, `clear`,
`clear_faults`.

```jsonc
// requests
{"op": "get",    "target": "sensor.air_temp"}
{"op": "set",    "target": "actuator.fan.state", "value": "running"}
{"op": "inject", "target": "sensor.air_temp",    "value": 41.0}   // test hook: force a reading
{"op": "clear",  "target": "sensor.air_temp"}                     // reset a sensor
{"op": "clear_faults"}

// responses
{"ok": true,  "data": {...}}
{"ok": false, "error": "..."}
```

## The assertion DSL

Test-plan `checks` use one expression per line:

```
<path> matches schema
<path> exists
<path> ==|!=|>|<|>=|<= <value>
<path> within <pct>% of <num>
```

## Setup / teardown commands

`setup` and `teardown` steps use one command per line:

```
set <target> <value>
inject <sensor> <value>
clear <sensor>
clear_faults
dwell <seconds>
```

---

## Running a single device

```bash
# straight from the source tree, no install needed
python3 -m fwtest run --device <name> --dynamic

# run a specific behaviour plan and also auto-generate schema checks
python3 -m fwtest run --device <name> --plan testplans/<name>.json --dynamic

# write reports (handy for inspecting CI output locally)
python3 -m fwtest run --device <name> --dynamic \
  --report reports/report.md --junit reports/junit.xml
```

`--dynamic` adds an auto-generated schema check for every object in the device's
contract. With no `--plan`, you get the contract suite alone; with `--plan`, you
get your behaviour tests plus (when `--dynamic` is passed) the generated checks.

---

## Local dev loop (exactly what CI enforces)

CI runs lint + type checks on Python 3.12 and the test suite on 3.9 / 3.11 /
3.12. Run the same three commands locally before you push:

```bash
ruff check fwtest tests examples
ruff format --check fwtest tests examples
mypy fwtest
pytest -q --cov=fwtest --cov-fail-under=90
```

All must be green. Coverage is gated at **90%** (configured in
`pyproject.toml`), so new code needs tests to keep the suite above the line.

To set up the environment:

```bash
python3 -m pip install --upgrade pip
pip install -e ".[dev]"     # ruff, mypy, pytest, pytest-cov, and friends
```

---

## Project layout

The package lives at the repo root (flat layout - not under `src/`):

```
fwtest/                  the framework package
  schema.py              typed contract schemas (Schema / Field)
  device.py              Device / DeviceSpec / Simulator abstractions
  transport.py           serial + in-process loopback transports
  protocol.py            line-oriented JSON request/response client
  assertions.py          the assertion DSL
  testplan.py            plan loading + dynamic case generation
  runner.py              executes plans, collects results
  report.py              Markdown + JUnit XML output
  testrail.py            optional TestRail uploader (stdlib only)
  cli.py                 `fwtest run ...` entry point
  __main__.py            enables `python3 -m fwtest`
  testing.py             DriftingSimulator (inject contract drift in tests)
  devices/
    __init__.py          the REGISTRY (extension point)
    sprout.py            bundled worked-example device + simulator
    voltcat.py           a second device with a different vocabulary
tests/                   pytest suite (auto-parameterized over REGISTRY)
testplans/               JSON behaviour plans, one per device
examples/                runnable usage examples
pyproject.toml
README.md
```

---

## Pull request expectations

- **CI must be green:** `ruff check fwtest tests examples`,
  `ruff format --check fwtest tests examples`, `mypy fwtest`, and
  `pytest -q --cov=fwtest --cov-fail-under=90` all pass locally before you open
  the PR.
- **Add tests.** New behaviour needs coverage; the 90% gate is enforced. New
  devices get a `testplans/<name>.json`, and the auto-parameterized suite will
  cover their contract for free.
- **Keep the core device-agnostic.** Device-specific logic belongs in
  `fwtest/devices/<name>.py`, never in the framework core.
- **Match the existing style.** Type hints, docstrings, and `from __future__ import annotations`
  at the top of modules, consistent with the rest of the package.
- **Keep PRs focused** and describe what changed and why. Mention any new
  device, schema field, or DSL behaviour.

By contributing, you agree that your contributions are licensed under the
project's MIT License.

Happy testing!
