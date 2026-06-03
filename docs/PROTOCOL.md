# Protocol & DSL Reference

`fwtest` is a device-agnostic serial/JSON contract-testing framework for embedded
firmware. This document is the precise reference for the two pieces that travel
between the framework and a device:

1. **The wire protocol** - a line-oriented JSON request/response exchange with a
   fixed five-verb vocabulary.
2. **The test DSL** - the assertion expressions and the setup/teardown command
   language used inside test plans.

All examples use the bundled example device, **Sprout** (a fictional desktop
greenhouse controller), whose objects include `sensor.air_temp`,
`actuator.fan.state`, and `fault.over_temp`. Sprout is only an illustration: the
framework treats device state shape as data (see
[State shape vs. wire protocol](#state-shape-vs-wire-protocol)).

---

## 1. Wire protocol

### Framing

The protocol is **line-oriented JSON**: exactly **one request object per line and
one response object per line**, each terminated by a single newline (`\n`).

- A request is a JSON object on one line.
- The device replies with one JSON object on one line.
- Requests and responses are strictly one-to-one: every request produces exactly
  one response line.

The `SerialTransport` implements this by appending `\n` to the request, writing
it, and reading back one line (it errors with a timeout if the line is empty).
The `LoopbackTransport` does the same exchange in-process against a simulator. The
request and response objects must not themselves contain a literal newline.

### Request/response envelope

**Request envelope** - a JSON object with an `op` field and, depending on the
verb, a `target` and/or a `value`:

```json
{"op": "<verb>", "target": "<object-path>", "value": <json-value>}
```

**Response envelope** - a JSON object that always carries a boolean `ok`:

```json
{"ok": true,  "data": { ... }}
```
```json
{"ok": false, "error": "human-readable message"}
```

On success, `ok` is `true` and `data` holds the result (an object snapshot for
`get`, or an empty object `{}` for state-changing verbs). On failure, `ok` is
`false` and `error` carries a message. The client treats a response as malformed
if it is not a JSON object or does not contain an `ok` key, and raises a
`ProtocolError` when `ok` is `false`.

### Literal example exchange

A complete round-trip reading the air-temperature sensor (`→` is host-to-device,
`←` is device-to-host; each line is newline-framed):

```text
→ {"op": "get", "target": "sensor.air_temp"}
← {"ok": true, "data": {"name": "air_temp", "kind": "temperature", "value": 22.0, "unit": "C", "min": -10.0, "max": 60.0, "ok": true, "updated_ms": 0}}
```

Forcing a reading, then reading it back:

```text
→ {"op": "inject", "target": "sensor.air_temp", "value": 41.0}
← {"ok": true, "data": {}}
→ {"op": "get", "target": "sensor.air_temp"}
← {"ok": true, "data": {"name": "air_temp", "kind": "temperature", "value": 41.0, "unit": "C", "min": -10.0, "max": 60.0, "ok": true, "updated_ms": 0}}
```

An error response (unknown object path):

```text
→ {"op": "get", "target": "sensor.does_not_exist"}
← {"ok": false, "error": "unknown target: 'does_not_exist'"}
```

### Verbs

There are exactly five supported verbs.

| Verb           | Fields used                | Meaning                                                                                   | Example request                                                          | Example success response          |
| -------------- | -------------------------- | ----------------------------------------------------------------------------------------- | ------------------------------------------------------------------------ | --------------------------------- |
| `get`          | `target`                   | Read one object (or a whole domain) from the device.                                      | `{"op": "get", "target": "sensor.air_temp"}`                             | `{"ok": true, "data": {...}}`       |
| `set`          | `target`, `value`          | Write a value to a writable field, e.g. an actuator state.                                | `{"op": "set", "target": "actuator.fan.state", "value": "running"}`      | `{"ok": true, "data": {}}`        |
| `inject`       | `target`, `value`          | Test-rig hook: force a sensor reading so behaviour can be exercised without real stimulus. | `{"op": "inject", "target": "sensor.air_temp", "value": 41.0}`           | `{"ok": true, "data": {}}`        |
| `clear`        | `target`                   | Reset a sensor to its nominal default.                                                     | `{"op": "clear", "target": "sensor.air_temp"}`                           | `{"ok": true, "data": {}}`        |
| `clear_faults` | *(none)*                   | Clear all latched fault flags.                                                             | `{"op": "clear_faults"}`                                                 | `{"ok": true, "data": {}}`        |

Notes on the verbs:

- **`get`** accepts either an object path (`sensor.air_temp`) or a bare domain
  name. The `DeviceClient.snapshot()` helper issues one `get` per declared domain
  to assemble a full nested picture of the device.
- **`set` / `inject` / `clear` / `clear_faults`** return `{"ok": true, "data":
  {}}` on success; the framework treats the empty `data` object as confirmation.
- The set of writable fields and injectable sensors is defined by the device, not
  by the framework. For Sprout, `inject` and `clear` apply to `sensor.<name>`
  paths only, and `set` applies to writable actuator/sensor/climate fields.

---

## 2. Test DSL

Test plans are JSON files (e.g. `testplans/sprout.json`) made of cases. Each case
runs as: **setup commands → optional dwell → snapshot → evaluate checks →
teardown commands**. Two small languages are involved: the **assertion DSL** for
`checks`, and the **setup/teardown command** language for `setup`/`teardown`.

### 2.1 Assertion DSL

One check per line/array entry. A `<path>` is a dotted route into the device
snapshot, e.g. `sensor.air_temp.value`, `actuator.fan.state`, or
`fault.over_temp.active`. A `<value>` may be a number, `true`/`false`, `null`, or
a (optionally quoted) string.

| Form                            | Meaning                                                                                              | Example                                       |
| ------------------------------- | --------------------------------------------------------------------------------------------------- | --------------------------------------------- |
| `<path> matches schema`         | Validate the object at `<path>` against its declared schema (all missing/extra/wrong-type fields).  | `sensor.air_temp matches schema`              |
| `<path> exists`                 | The field is present in the snapshot and is not `null`.                                             | `system.firmware exists`                      |
| `<path> == <value>`             | Equality.                                                                                            | `actuator.fan.state == "running"`             |
| `<path> != <value>`             | Inequality.                                                                                          | `climate.state != "fault"`                    |
| `<path> > <value>`              | Greater-than (numeric).                                                                              | `system.free_heap > 0`                        |
| `<path> < <value>`              | Less-than (numeric).                                                                                 | `sensor.air_temp.value < 45`                  |
| `<path> >= <value>`             | Greater-than-or-equal (numeric).                                                                     | `sensor.reservoir_level.value >= 0`           |
| `<path> <= <value>`             | Less-than-or-equal (numeric).                                                                        | `actuator.fan.level <= 100`                   |
| `<path> within <pct>% of <num>` | Numeric tolerance: passes when `\|observed - num\| <= pct% of \|num\|`.                              | `actuator.fan.level within 5% of 100`         |

Notes on the assertion DSL:

- `matches schema` resolves the object's schema through the active `DeviceSpec`,
  so the check is device-agnostic - the framework auto-generates one
  `<path> matches schema` case for every object the device declares.
- String values may be quoted (`"running"`) or bare; `true`/`false` parse to
  booleans and `null`/`none` to `None`. Integers and floats parse to numbers.
- `within ... % of ...` and the ordering comparisons (`>`, `<`, `>=`, `<=`) require a
  numeric observed value; comparing incompatible types fails the check with a
  detail message rather than crashing the run.

### 2.2 Setup / teardown commands

`setup` and `teardown` are arrays of one-line commands run before and after a
case's checks. They map onto the wire verbs, with one extra timing command,
`dwell`. Teardown always runs, even if setup or the checks failed.

| Command                   | Wire verb       | Meaning                                                          | Example                          |
| ------------------------- | --------------- | --------------------------------------------------------------- | -------------------------------- |
| `set <target> <value>`    | `set`           | Write a value to a writable field.                              | `set actuator.fan.state running` |
| `inject <sensor> <value>` | `inject`        | Force a sensor reading (test-rig hook).                         | `inject sensor.air_temp 41`      |
| `clear <sensor>`          | `clear`         | Reset a sensor to its nominal default.                          | `clear sensor.air_temp`          |
| `clear_faults`            | `clear_faults`  | Clear all latched fault flags.                                  | `clear_faults`                   |
| `dwell <seconds>`         | *(none - local)* | Pause locally for `<seconds>` before snapshotting (settling).  | `dwell 0.5`                      |

Notes on commands:

- The `<value>` in `set`/`inject` is parsed with the same literal rules as the
  assertion DSL: `running` becomes the string `"running"`, `41` becomes an
  integer, `0` an integer, `false` a boolean, and so on. Everything after the
  target is taken as the value.
- `dwell` is purely local timing (it sleeps the runner); it produces no wire
  traffic. The other four commands each emit exactly one request line.
- Any other verb in a setup/teardown list is rejected with
  `unknown setup/teardown command`.

### 2.3 Worked example case

A single Sprout test case exercising both languages - over-temperature should
latch a fault and trip the heater:

```json
{
  "name": "fault: over-temperature latches and trips the heater",
  "setup": ["set actuator.heater.state running", "inject sensor.air_temp 52"],
  "checks": [
    "fault.over_temp matches schema",
    "fault.over_temp.active == true",
    "fault.over_temp.code == \"E03\"",
    "actuator.heater.enabled == false",
    "climate.state == \"fault\""
  ],
  "teardown": ["clear sensor.air_temp", "clear_faults"]
}
```

This expands to the following exchange (setup, then the per-domain `get` snapshot
the checks run against, then teardown):

```text
→ {"op": "set", "target": "actuator.heater.state", "value": "running"}
← {"ok": true, "data": {}}
→ {"op": "inject", "target": "sensor.air_temp", "value": 52}
← {"ok": true, "data": {}}
... (DeviceClient.snapshot() issues one `get` per declared domain) ...
→ {"op": "clear", "target": "sensor.air_temp"}
← {"ok": true, "data": {}}
→ {"op": "clear_faults"}
← {"ok": true, "data": {}}
```

---

## State shape vs. wire protocol

It is important to be precise about what `fwtest` is and is not agnostic to.

**Agnostic to device state shape.** Domains, objects, field sets, and schemas are
**data**, declared per device in a `DeviceSpec` (collection domains like `sensor`
/ `actuator` / `fault`, singleton domains like `climate` / `system`, the schema
for each domain, and the object inventory). Sprout's `sensor.air_temp`,
`actuator.fan.state`, and `fault.over_temp` are just one such declaration. To test
a different device you change this data - the framework core (transport, protocol
client, schema validation, assertion DSL, runner, reporting) does not change and
does not know about any specific device.

**Not agnostic to the wire protocol.** The framework assumes **this**
line-oriented JSON protocol: the request envelope (`{"op", "target", "value"}`),
the response envelope (`{"ok": true, "data": ...}` / `{"ok": false, "error": ...}`),
and the five verbs `get` / `set` / `inject` / `clear` / `clear_faults`. The
`DeviceClient` encodes/decodes exactly these shapes, and the assertion DSL assumes
`get` returns object snapshots that schemas can validate.

**Swapping the wire protocol** - for example, a binary framing, a different
envelope, or a different verb set - is therefore **not** a data change. It means
implementing a **custom `Transport`** (the `request(line) -> line` seam, joined by
`SerialTransport` and `LoopbackTransport`) and a **custom `DeviceClient`** that
speaks your protocol while still presenting `get`/`set`/`inject`/`clear`/
`clear_faults` and `snapshot()` to the rest of the framework. As long as that
client yields snapshot dicts in the shape the schemas describe, the DSL, runner,
and reporting continue to work unchanged.

---

## See also

- `fwtest/protocol.py` - `DeviceClient`, the verb methods, and `snapshot()`.
- `fwtest/transport.py` - the `Transport` interface, `LoopbackTransport`, and
  `SerialTransport` (newline framing).
- `fwtest/assertions.py` - the assertion DSL parser and evaluator.
- `fwtest/runner.py` - the setup/teardown command interpreter.
- `fwtest/device.py` / `fwtest/schema.py` - `DeviceSpec`, `Schema`, `Field` (the
  device-state-shape data model).
- `testplans/sprout.json` - real test cases for the bundled example device.
