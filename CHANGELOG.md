# Changelog

All notable changes to **fwtest** will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

_Nothing yet._

## [0.1.0] - 2026-06-02

Initial public release of **fwtest** - a device-agnostic serial/JSON
contract-testing framework for embedded firmware. Requires Python 3.9+ and
ships under the MIT license.

### Added

- **Typed contract / schema validation.** First-class `Schema`/`Field` types
  (`fwtest.schema`) describe the shape and constraints of every device object,
  and responses are validated against them via the `matches schema` assertion.
- **Device-agnostic `DeviceSpec` abstraction.** A single `DeviceSpec`
  (name, collection domains, singleton domains, per-domain schemas, and
  inventory) captures everything fwtest needs to know about a device, so the
  framework, test suite, and CLI stay completely device-independent. Adding a
  new device means dropping a `fwtest/devices/<name>.py` module and registering
  it in `REGISTRY` - no changes to the core.
- **Two bundled, simulator-backed example devices.** `sprout` and `voltcat`
  ship as ready-to-run reference devices, each with its own object schemas,
  inventory, and `Simulator` subclass.
- **Auto-generated per-object schema coverage.** The device-agnostic test suite
  auto-parameterizes over the device `REGISTRY`, so every registered object gets
  contract coverage automatically - no per-device boilerplate.
- **Declarative behaviour test plans + assertion DSL.** Behaviour is described in
  JSON test plans (`testplans/<name>.json`) with setup/teardown commands
  (`set`, `inject`, `clear`, `clear_faults`, `dwell`) and a one-check-per-line
  assertion DSL supporting `matches schema`, `exists`, the comparison operators
  `==` `!=` `>` `<` `>=` `<=`, and `within <pct>% of <num>`.
- **Fault injection.** Test hooks (`inject`, `clear`, `clear_faults`) force
  sensor readings and exercise fault paths deterministically.
- **Markdown + JUnit XML reporters.** Run results are rendered as a
  human-readable Markdown report and as JUnit XML for CI consumption.
- **Optional TestRail uploader.** Results can be pushed to TestRail
  (`fwtest.testrail`) when configured.
- **Command-line interface.** Drive everything through `fwtest`
  (e.g. `python3 -m fwtest run --device sprout --dynamic`).
- **In-process simulator (hardware-free).** A pure standard-library, line-oriented
  JSON wire protocol (newline-framed, one request and one response per line) with
  the verbs `get`, `set`, `inject`, `clear`, and `clear_faults` lets the entire
  suite run with no physical device attached.

[Unreleased]: https://github.com/ivan-wize/stm-firmware-test-automation/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/ivan-wize/stm-firmware-test-automation/releases/tag/v0.1.0
