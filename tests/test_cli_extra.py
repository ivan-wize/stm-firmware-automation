"""Cover the user-facing CLI/entry-point branches, including the --serial path
(driven end-to-end over a localhost socket bridged to a simulator)."""

import json
import runpy
import socket
import sys
import threading

import pytest
from fwtest import testrail
from fwtest.cli import main
from fwtest.devices import get_device


def _simulator_bridge_port():
    """A one-connection TCP server that forwards each JSON line to a simulator."""
    sim = get_device("sprout").make_simulator()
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
                        reply = json.dumps(sim.handle(json.loads(line.decode())))
                        conn.sendall((reply + "\n").encode())

    threading.Thread(target=loop, daemon=True).start()
    return port


def test_serial_path_runs_end_to_end_over_socket():
    pytest.importorskip("serial")
    port = _simulator_bridge_port()
    rc = main(["run", "--device", "sprout", "--serial", f"socket://127.0.0.1:{port}", "--dynamic"])
    assert rc == 0


def test_devices_subcommand_lists_every_device(capsys):
    rc = main(["devices"])
    assert rc == 0
    out = capsys.readouterr().out
    assert "sprout" in out
    assert "voltcat" in out


def test_python_m_entrypoint_exits_zero(monkeypatch):
    monkeypatch.setattr(sys, "argv", ["fwtest", "run", "--device", "sprout"])
    with pytest.raises(SystemExit) as exc:
        runpy.run_module("fwtest", run_name="__main__")
    assert exc.value.code == 0


def test_failing_checks_are_printed(tmp_path, capsys):
    plan = tmp_path / "f.json"
    plan_data = {"name": "f", "tests": [{"name": "x", "checks": ["system.free_heap < 0"]}]}
    plan.write_text(json.dumps(plan_data))
    rc = main(["run", "--plan", str(plan)])
    assert rc == 1
    assert "✗" in capsys.readouterr().out


def test_testrail_success_branch(monkeypatch, capsys):
    outcome = {"published": True, "pushed": 3, "run_url": "http://x/99"}
    monkeypatch.setattr(testrail, "publish", lambda results, name: outcome)
    main(["run", "--device", "sprout", "--testrail"])
    assert "pushed 3" in capsys.readouterr().out


def test_testrail_skip_branch(monkeypatch, capsys):
    outcome = {"published": False, "reason": "TestRail not configured"}
    monkeypatch.setattr(testrail, "publish", lambda results, name: outcome)
    main(["run", "--device", "sprout", "--testrail"])
    assert "skipped" in capsys.readouterr().out


def test_testrail_error_branch(monkeypatch, capsys):
    def boom(results, name):
        raise testrail.TestRailError("nope")

    monkeypatch.setattr(testrail, "publish", boom)
    main(["run", "--device", "sprout", "--testrail"])
    assert "upload failed" in capsys.readouterr().out
