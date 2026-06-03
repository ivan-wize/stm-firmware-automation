# fwtest

[![CI](https://github.com/ivan-wize/stm-firmware-test-automation/actions/workflows/ci.yml/badge.svg)](https://github.com/ivan-wize/stm-firmware-test-automation/actions/workflows/ci.yml)
[![codecov](https://codecov.io/gh/ivan-wize/stm-firmware-test-automation/branch/main/graph/badge.svg)](https://codecov.io/gh/ivan-wize/stm-firmware-test-automation)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.9%20%7C%203.11%20%7C%203.12-blue.svg)](https://www.python.org/)
[![Checked with mypy](https://img.shields.io/badge/mypy-checked-blue.svg)](https://mypy-lang.org/)
[![Lint: ruff](https://img.shields.io/badge/lint-ruff-261230.svg)](https://docs.astral.sh/ruff/)

A **device-agnostic firmware test-automation framework**. Point it at any device
that speaks a line-oriented JSON protocol over serial, and it validates the
firmware's response **contract**, runs declarative and auto-generated test plans,
catches contract drift, and gates releases through CI - with **JUnit XML /
Markdown / TestRail** reporting.

> **Who is this for?** Firmware and test engineers who need to regression-test a
> JSON-over-serial device and gate it in CI **without a hardware lab** - the
> bundled in-process simulators mean the whole suite runs anywhere.

> This repo *is* the tool. It is original, MIT-licensed work; the example devices
> ("Sprout", "Voltcat") are deliberately fictional.

---

## Contents

- [Quickstart](#quickstart)
- [What it does (and proves)](#what-it-does-and-proves)
- [Architecture](#architecture)
- [Sample output](#sample-output)
- [Bundled example devices](#bundled-example-devices)
- [Test your own device](#test-your-own-device)
- [Protocol & assertion DSL](#protocol--assertion-dsl)
- [Scope: what "device-agnostic" means](#scope-what-device-agnostic-means)
- [CLI](#cli)
- [Optional: TestRail](#optional-testrail)
- [Development](#development)
- [Project layout](#project-layout)
- [Status & roadmap](#status--roadmap)

---

## Quickstart

No install required - run a bundled simulator straight from a clone:

```bash
git clone https://github.com/ivan-wize/stm-firmware-test-automation.git
cd stm-firmware-test-automation
python3 -m fwtest run --device sprout --dynamic
```

Or install it (editable, with dev tooling) and use the console script:

```bash
python3 -m venv venv && source venv/bin/activate
python3 -m pip install --upgrade pip          # editable installs need pip >= 21.3
pip install -e ".[dev]"
fwtest run --device sprout --dynamic
```

Run everything (venv → unit tests → simulator regression → reports) in one shot:

```bash
bash run-tests.sh
```

---

## What it does (and proves)

Firmware that emits JSON drifts silently: a field gets renamed, removed, or
retyped, and downstream tooling quietly breaks. `fwtest` turns the device's JSON
output into an **enforced contract**, so drift fails a test instead of shipping.

- **Typed contract validation** - each object has a schema (field + type);
  responses are checked for missing, extra, and mistyped fields, all reported at
  once.
- **Auto-generated coverage** - given a device's contract, a schema check is
  generated for *every* object automatically. No hand-maintained list.
- **Declarative behaviour tests** - `setup → dwell → checks → teardown`, with a
  small assertion DSL (`actuator.fan.level within 5% of 100`).
- **Fault injection** - drive a device (or simulator) into fault states to test
  safety interlocks deterministically.
- **Catches drift, end to end** - a wrapper that corrupts a firmware response is
  used in CI to prove the tool fails the run and names the drifted field (see the
  [failing sample report](docs/sample-failing-report.md)).
- **Device-agnostic, and it's proven** - the same core drives **two** bundled
  devices with entirely different vocabularies, and the contract suite is
  parameterized over every registered device in CI.
- **CI-ready** - JUnit XML + Markdown, plus an optional env-driven TestRail
  uploader (pure stdlib).

---

## Architecture

The framework core never references a specific device - everything device-specific
is data (a `DeviceSpec`) plus a `Transport`/`Simulator`:

```mermaid
flowchart LR
    subgraph plan["Test plan"]
      J["testplans/*.json<br/>(behaviour)"] --> P[TestPlan]
      G["generate_dynamic_cases<br/>(per DeviceSpec)"] --> P
    end
    P --> R[TestRunner]
    R --> C[DeviceClient]
    C --> T{Transport}
    T -- LoopbackTransport --> S["Simulator<br/>(no hardware)"]
    T -- SerialTransport --> B["real board<br/>(serial / socket://)"]
    R --> V["assertions + Schema<br/>contract validation"]
    R --> O["report.py<br/>Markdown + JUnit XML"]
    R -. optional .-> X["testrail.py"]
```

The seam is [`fwtest/device.py`](fwtest/device.py): a `DeviceSpec` (the contract,
as data) and a `Simulator`/`Transport` (how to talk to it). Swap the device, keep
the core.

---

## Sample output

Running the behaviour plan plus generated contract checks
(`python3 -m fwtest run --device sprout --plan testplans/sprout.json --dynamic`)
prints a per-test summary and writes reports ([full passing report](docs/sample-report.md)):

```
Sprout behaviour suite: 25/25 passed, 0 failed

  [PASS] boot: system identity is reported
  [PASS] fault: over-temperature latches and trips the heater
  [PASS] sensor.air_temp: schema
  ...
```

When the firmware drifts (here it dropped `free_heap` and retyped `uptime_ms`),
the tool fails the run, names the exact drift, and exits non-zero
([full failing report](docs/sample-failing-report.md)):

```
Sprout behaviour suite: 23/25 passed, 2 failed

  [FAIL] system: schema
         ✗ system matches schema  (observed: ['firmware', 'hw_rev', 'uid', 'uptime_ms'])
           system: missing fields ['free_heap']; wrong types: uptime_ms (want int, got str)
```

---

## Bundled example devices

```bash
$ python3 -m fwtest devices
Registered devices:

  sprout     17 objects   domains: sensor, actuator, fault, climate, system
  voltcat    10 objects   domains: channel, meter, protection, info, calibration
```

- **Sprout** - a desktop greenhouse controller (sensors, actuators, faults, a
  climate loop). See [`fwtest/devices/sprout.py`](fwtest/devices/sprout.py).
- **Voltcat** - a benchtop DC power supply with a *different* vocabulary
  (channels, meters, protection trips) and a **nullable** calibration field that
  Sprout doesn't use. It exists to show the core validates a device whose
  contract looks nothing like Sprout's. See
  [`fwtest/devices/voltcat.py`](fwtest/devices/voltcat.py).

The device-agnostic test suite runs against **every** registered device, so
adding one extends CI coverage with zero new test code.

---

## Test your own device

Three steps, no core changes - full walkthrough in
[CONTRIBUTING.md](CONTRIBUTING.md). The whole device definition is one file:

```python
# fwtest/devices/mydevice.py
from fwtest.device import Device, DeviceSpec, Simulator
from fwtest.schema import Field, Schema

SPEC = DeviceSpec(
    name="mydevice",
    collection_domains=("sensor",),
    singleton_domains=("system",),
    schemas={
        "sensor": Schema("sensor", (Field("name", str), Field("value", float), Field("ok", bool))),
        "system": Schema("system", (Field("firmware", str), Field("uptime_ms", int))),
    },
    inventory={"sensor": ("vbus", "temp")},
)

class MySimulator(Simulator):
    ...  # implement handle(command) -> {"ok": True, "data": {...}}

MYDEVICE = Device(spec=SPEC, make_simulator=MySimulator)
```

Register it in [`fwtest/devices/__init__.py`](fwtest/devices/__init__.py), drop a
`testplans/mydevice.json`, and run `python3 -m fwtest run --device mydevice --dynamic`.
For real hardware, skip the simulator and use `--serial /dev/ttyUSB0` (or a
`socket://` URL).

---

## Protocol & assertion DSL

Full reference: [docs/PROTOCOL.md](docs/PROTOCOL.md). In short - line-oriented
JSON, one request and one response per line:

```jsonc
// request                                              // response
{"op":"get","target":"sensor.air_temp"}                 {"ok":true,"data":{...}}
{"op":"set","target":"actuator.fan.state","value":"running"}   {"ok":true,"data":{}}
{"op":"inject","target":"sensor.air_temp","value":41.0} {"ok":true,"data":{}}   // test hook
{"op":"clear_faults"}                                   {"ok":true,"data":{}}
```

**Check expressions** (test-plan `checks`):

| Form | Example |
|------|---------|
| schema validation | `sensor.air_temp matches schema` |
| existence | `system.firmware exists` |
| comparison (`== != > < >= <=`) | `actuator.fan.state == "running"` |
| percentage tolerance | `actuator.fan.level within 5% of 100` |

**Setup / teardown commands:** `set <target> <value>` · `inject <sensor> <value>` ·
`clear <sensor>` · `clear_faults` · `dwell <seconds>`.

---

## Scope: what "device-agnostic" means

The framework is agnostic to a device's **state shape** - its domains, objects,
fields, and types are pure data in a `DeviceSpec`. It assumes one **wire
convention**: the line-oriented JSON `{ok, data}` envelope and the five verbs
above. A device that speaks a fundamentally different protocol is supported by
implementing a custom `Transport`/`DeviceClient`; the spec, schema, runner, and
reporting layers above it are unaffected. The common case is one line of config;
the uncommon case is one class.

---

## CLI

```bash
python3 -m fwtest devices                              # list device profiles
python3 -m fwtest run --device sprout --dynamic        # simulator + generated contract suite
python3 -m fwtest run --device voltcat --plan testplans/voltcat.json --dynamic \
    --report reports/report.md --junit reports/junit.xml
python3 -m fwtest run --device sprout --serial /dev/cu.usbserial-XXXX --dynamic   # real board
```

Exit code is non-zero if any check fails - drop it straight into a CI gate.

---

## Optional: TestRail

Results map to existing TestRail cases by **case title**. Configure via env vars
and pass `--testrail`:

```bash
export TESTRAIL_HOST="https://your-instance.testrail.io"
export TESTRAIL_USER="user@example.com"
export TESTRAIL_API_KEY="<api-key>"
export TESTRAIL_PROJECT_ID="42"
```

If unset, the step is skipped. No credentials live in the repo.

---

## Development

Linted with **ruff**, type-checked with **mypy**, tested with **pytest +
Hypothesis** (coverage-gated at 90%; currently ~93%). CI runs lint (ruff) and
type checks (mypy) on Python 3.12, and the test suite on Python 3.9 / 3.11 / 3.12.
A `.pre-commit-config.yaml` mirrors the CI checks.

```bash
pip install -e ".[dev]"
ruff check fwtest tests examples
ruff format --check fwtest tests examples
mypy fwtest
pytest -q --cov=fwtest --cov-fail-under=90
pre-commit install   # optional: run the same checks on every commit
```

---

## Project layout

```
fwtest/
  schema.py       typed Schema / Field / ContractViolation
  device.py       DeviceSpec + Simulator + Device (the device seam)
  transport.py    Loopback (simulator) and Serial transports
  protocol.py     DeviceClient: get/set/inject/snapshot
  assertions.py   the check-expression DSL
  testplan.py     TestCase/TestPlan + device-agnostic dynamic generation
  runner.py       executes plans, collects results
  report.py       Markdown + JUnit writers
  testrail.py     optional TestRail API client
  testing.py      DriftingSimulator (inject contract drift in tests)
  cli.py          `python -m fwtest run|devices ...`
  devices/        bundled example devices (sprout, voltcat) + registry
testplans/        per-device behaviour plans
examples/         runnable example script
docs/             protocol reference + sample reports
tests/            pytest suite (runs against the simulators)
```

---

## Status & roadmap

**Status:** alpha (0.1.0). Core, two example devices, simulators, reporting, and
CI are in place; see [CHANGELOG.md](CHANGELOG.md).

**Planned:** pluggable wire protocols (lift the verb set into the device),
async/parallel runner, HTML report output, more example devices.
**Non-goals:** tying the framework to any real product, or to a single MCU family.

Contributions welcome - see [CONTRIBUTING.md](CONTRIBUTING.md). Security policy:
[SECURITY.md](SECURITY.md).
