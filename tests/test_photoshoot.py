"""tools/photoshoot.py's logic with the game and the server mocked (no process is started)."""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import photoshoot as ps  # noqa: E402


class FakeServer:
    made: list = []

    def __init__(self, setup):
        self.setup, self.stopped, self.up = setup, False, True
        FakeServer.made.append(self)

    def alive(self):
        return self.up

    def stop(self):
        self.stopped = True


@pytest.fixture
def ab(tmp_path, monkeypatch):
    monkeypatch.setattr(ps, "AB_DIR", tmp_path)
    monkeypatch.setattr(ps, "CMD", tmp_path / "cmd.json")
    monkeypatch.setattr(ps, "STATUS", tmp_path / "status.json")
    monkeypatch.setattr(ps, "port_busy", lambda port=ps.PORT: False)
    FakeServer.made = []
    return tmp_path


def game_answers(state, **extra):
    """A game that answers the command in the file at once with `state`."""
    def read():
        cmd = json.loads(ps.CMD.read_text())
        return {"id": cmd["id"], "state": state, **extra}
    return read


def test_plan_order_and_resume():
    assert ps.plan(ps.TIERS, None) == ["stock", "simple", "complex"]
    assert ps.plan(ps.TIERS, "complex") == ["complex"]
    with pytest.raises(ValueError):
        ps.plan(["stock", "nope"], None)
    with pytest.raises(ValueError):
        ps.plan(["stock"], "complex")


def test_shoot_writes_command_and_stops_server(ab, monkeypatch):
    monkeypatch.setattr(ps, "read_status", game_answers("done", shots=14, why="done"))
    st = ps.shoot("simple", 7, "skyline", server_cls=FakeServer, reload=True)
    assert st["shots"] == 14
    assert json.loads(ps.CMD.read_text()) == {"id": 7, "setup": "simple", "only": "skyline", "reload": True}
    assert [s.setup for s in FakeServer.made] == ["simple"] and FakeServer.made[0].stopped


def test_refused_run_stops_server(ab, monkeypatch):
    monkeypatch.setattr(ps, "read_status", game_answers("failed", why="no"))
    with pytest.raises(RuntimeError, match="refused"):
        ps.shoot("stock", 1, None, server_cls=FakeServer)
    assert FakeServer.made[0].stopped


def test_busy_port_never_starts_a_server(ab, monkeypatch):
    monkeypatch.setattr(ps, "port_busy", lambda port=ps.PORT: True)
    with pytest.raises(RuntimeError, match="already running"):
        ps.shoot("stock", 1, None, server_cls=FakeServer)
    assert FakeServer.made == []


def test_wait_for_timeout_and_dead_server():
    t = iter(range(0, 10000, 10))
    with pytest.raises(TimeoutError):
        ps.wait_for(lambda: None, 30, "x", clock=lambda: next(t), sleep=lambda s: None)
    srv = FakeServer("stock")
    srv.up = False
    with pytest.raises(RuntimeError, match="exited"):
        ps.wait_for(lambda: None, 30, "x", server=srv, sleep=lambda s: None)


def test_first_setup_waits_without_limit(ab, monkeypatch):
    seen = []
    monkeypatch.setattr(ps, "wait_for", lambda pred, timeout, *a, **k: seen.append(timeout) or {"state": "done"})
    ps.shoot("stock", 1, None, server_cls=FakeServer, first=True)
    assert seen[0] is None
    seen.clear()
    ps.shoot("simple", 2, None, server_cls=FakeServer)
    assert seen[0] == ps.ACK_S


def test_main_installs_extension_and_stops_on_failure(ab, monkeypatch):
    monkeypatch.setattr(ps, "EXT_DST", ab / "mods" / "abshots.lua")
    calls = []

    def fake_shoot(s, i, p, first=False, reload=False):
        calls.append((s, first, reload))
        if s == "complex":
            raise TimeoutError("t")
        return {}
    monkeypatch.setattr(ps, "shoot", fake_shoot)
    ps.STATUS.write_text("stale")
    assert ps.main(["--no-compare", "--reload-level"]) == 1
    assert calls == [("stock", True, True), ("simple", False, True), ("complex", False, True)]
    assert ps.EXT_DST.read_bytes() == ps.EXT_SRC.read_bytes()
    assert not ps.STATUS.exists()
    assert json.loads(ps.CMD.read_text())["stop"] is True


def test_main_refuses_when_a_server_runs(ab, monkeypatch):
    monkeypatch.setattr(ps, "port_busy", lambda port=ps.PORT: True)
    with pytest.raises(SystemExit):
        ps.main(["--no-compare"])
