"""Exercise SerialTransport with no hardware, via a localhost socket:// server.

pyserial's ``serial_for_url('socket://host:port')`` lets us drive the real
serial transport against a tiny in-process TCP server, so the wire-facing code
path is genuinely tested in CI.
"""

import json
import socket
import threading

import pytest

serial = pytest.importorskip("serial")  # noqa: F841  (only needed to skip cleanly)

from fwtest.transport import SerialTransport  # noqa: E402


def serve_lines(respond):
    """Start a one-connection line server; return its port.

    ``respond(line:str) -> str | None`` produces each reply line (sent with a
    trailing newline). Returning ``None`` closes the connection.
    """
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(("127.0.0.1", 0))
    srv.listen(1)
    port = srv.getsockname()[1]

    def loop():
        with srv:
            conn, _ = srv.accept()
            with conn:
                buf = b""
                while True:
                    chunk = conn.recv(4096)
                    if not chunk:
                        return
                    buf += chunk
                    while b"\n" in buf:
                        line, buf = buf.split(b"\n", 1)
                        reply = respond(line.decode().strip())
                        if reply is None:
                            return
                        conn.sendall((reply + "\n").encode())

    threading.Thread(target=loop, daemon=True).start()
    return port


def test_roundtrip_over_socket():
    port = serve_lines(lambda line: json.dumps({"ok": True, "data": {"echo": json.loads(line)}}))
    transport = SerialTransport(f"socket://127.0.0.1:{port}", timeout=2.0)
    try:
        reply = transport.request(json.dumps({"op": "get", "target": "x"}))
        decoded = json.loads(reply)
        assert decoded["ok"] is True
        assert decoded["data"]["echo"]["target"] == "x"
    finally:
        transport.close()


def test_empty_response_raises_timeout():
    # Server replies with a bare newline => readline() yields "" => TimeoutError.
    port = serve_lines(lambda line: "")
    transport = SerialTransport(f"socket://127.0.0.1:{port}", timeout=1.0)
    try:
        with pytest.raises(TimeoutError):
            transport.request("{}")
    finally:
        transport.close()
