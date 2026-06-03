"""Transport layer: how a single JSON request line reaches the device.

Two interchangeable transports implement the same tiny interface, so the rest of
the framework is agnostic to whether it is driving real hardware or an
in-process simulator:

* :class:`LoopbackTransport` - talks directly to any :class:`~fwtest.device.Simulator`.
* :class:`SerialTransport`   - talks to a real board over a serial port (or a
  ``socket://host:port`` URL) using ``pyserial``.
"""

from __future__ import annotations

import json

from .device import Simulator


class Transport:
    """Interface: send one request line, return one response line."""

    def request(self, line: str) -> str:  # pragma: no cover - interface
        raise NotImplementedError

    def close(self) -> None:  # pragma: no cover - optional
        pass


class LoopbackTransport(Transport):
    """Drive a simulator in-process. No hardware, no serial port, no I/O."""

    def __init__(self, simulator: Simulator) -> None:
        self.simulator = simulator

    def request(self, line: str) -> str:
        command = json.loads(line)
        response = self.simulator.handle(command)
        return json.dumps(response)


class SerialTransport(Transport):
    """Drive a real device over a serial port or ``socket://`` URL.

    ``pyserial`` is imported lazily so the package (and the simulator-based
    tests) work without it installed.
    """

    def __init__(self, url: str, baudrate: int = 115200, timeout: float = 2.0) -> None:
        try:
            import serial
        except ImportError as exc:  # pragma: no cover - depends on environment
            raise RuntimeError(
                "pyserial is required for SerialTransport; install with `pip install pyserial`"
            ) from exc

        self.ser = serial.serial_for_url(url, baudrate=baudrate, timeout=timeout)

    def request(self, line: str) -> str:
        self.ser.reset_input_buffer()
        self.ser.write((line + "\n").encode("utf-8"))
        raw = self.ser.readline().decode("utf-8").strip()
        if not raw:
            raise TimeoutError("no response from device (timed out)")
        return raw

    def close(self) -> None:  # pragma: no cover - hardware only
        self.ser.close()
