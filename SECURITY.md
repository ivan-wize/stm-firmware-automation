# Security Policy

## Supported Versions

`fwtest` is in early development. Security fixes are provided only for the
latest `0.1.x` release line.

| Version | Supported          |
| ------- | ------------------ |
| 0.1.x   | :white_check_mark: |
| < 0.1   | :x:                |

## Reporting a Vulnerability

Please report security issues **privately** - do not open a public issue for
suspected vulnerabilities.

Preferred channel:

- Open a [GitHub private security advisory](https://github.com/ivan-wize/stm-firmware-test-automation/security/advisories/new)
  for this repository.

Alternatively, email the maintainer:

- ivan.wize@gmail.com

Please include:

- A description of the issue and its potential impact.
- Steps to reproduce, including the affected command (for example
  `python3 -m fwtest run --device sprout --dynamic`), device, or testplan.
- The `fwtest` version and Python version (3.9+ is supported).

## Response Expectations

- **Acknowledgement:** within 5 business days of your report.
- **Initial assessment:** within 10 business days.
- We will keep you informed of progress and coordinate a disclosure timeline
  once a fix or mitigation is available.

## Scope and Threat Model

`fwtest` is a local, device-agnostic serial/JSON contract-testing tool for
embedded firmware. It is meant to be run by a developer against a device or an
in-process simulator. A few points that shape its security surface:

- **No inbound network surface.** The tool does not open listening sockets or
  expose a server. Communication uses a line-oriented JSON wire protocol over a
  serial (or in-process) transport.
- **No secrets are stored in this repository.** There are no credentials,
  tokens, or keys committed to the codebase.
- **Optional TestRail uploader.** The only outbound network feature is the
  optional TestRail report uploader (`fwtest/testrail.py`). It is disabled by
  default and is configured entirely through environment variables - any
  TestRail URL, user, and API key are supplied by you at runtime and are never
  written to the repository.

Because the tool executes user-provided testplans and assertions, treat
testplans, device specs, and any uploader configuration from untrusted sources
with the same caution you would apply to any other code or configuration you
choose to run.

## License

This project is released under the MIT License. Security reports and fixes are
handled under the same terms.
