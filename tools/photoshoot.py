"""In-game A/B photoshoot across the setups, in one command (docs/ab/camera.md "Photoshoot").

    .venv\\Scripts\\python.exe tools/photoshoot.py                       stock, simple, complex; all poses
    .venv\\Scripts\\python.exe tools/photoshoot.py --from complex         resume: complex only
    .venv\\Scripts\\python.exe tools/photoshoot.py --setups stock,complex --poses centro_1,nunoa_1

Run it first (no world server running). It copies tools/ab_shots/abshots.lua into the game's mods folder, starts the
first setup's server and waits, without a time limit, for the game: start it, load the BeamNG.Earth level, paste
CONSOLE in the GE console. From then on it is unattended. For each setup it starts the world server
(tools/play.py --setup), writes a command file the extension polls, waits for its status file to say the run is done,
then stops the server (its whole process tree). The game reconnects to each new server by itself; the extension waits
for the new session and the old tiles' expiry (or, with --reload-level, reloads the level) before shooting. At the end
it runs tools/ab_compare.py.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import socket
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from play import ROOT, SETUPS, USER_DIR  # noqa: E402

TIERS = ["stock", "simple", "complex"]
AB_DIR = USER_DIR / "screenshots" / "ab"
CMD = AB_DIR / "photoshoot_cmd.json"
STATUS = AB_DIR / "photoshoot_status.json"
LOG_DIR = ROOT / "out" / "photoshoot"
EXT_SRC = ROOT / "tools" / "ab_shots" / "abshots.lua"
EXT_DST = USER_DIR / "mods" / "unpacked" / "abshots" / "lua" / "ge" / "extensions" / "abshots.lua"
# one paste: mount the folder (new this session), drop an older loaded copy, load and start (extensions' __index loads it)
CONSOLE = "FS:mount('/mods/unpacked/abshots/') extensions.unload('abshots') extensions.abshots.photoshoot()"
PORT = 47613               # the world server's game port (upstream mod net.lua M.PORT)

ACK_S = 60                  # the extension answers a command within this
WAIT_S = 15 * 60            # server start, the game's reconnect and resync, the 130 s hold
RUN_S = 45 * 60             # 7 poses, one teleport each
STOP_S = 30                 # the port is free again after the server is stopped


def say(msg: str) -> None:
    print(time.strftime("%H:%M:%S"), msg, flush=True)


def port_busy(port: int = PORT) -> bool:
    with socket.socket() as s:
        s.settimeout(1)
        return s.connect_ex(("127.0.0.1", port)) == 0


def read_status() -> dict:
    try:
        return json.loads(STATUS.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def write_cmd(cmd: dict) -> None:
    tmp = CMD.with_suffix(".tmp")
    tmp.write_text(json.dumps(cmd), encoding="utf-8")
    os.replace(tmp, CMD)


def plan(setups: list[str], start: str | None) -> list[str]:
    """The setups to shoot, in order, from `start` on."""
    bad = [s for s in setups if s not in SETUPS]
    if bad:
        raise ValueError(f"unknown setup(s) {bad}; known: {sorted(SETUPS)}")
    if start:
        if start not in setups:
            raise ValueError(f"--from {start} is not among {setups}")
        setups = setups[setups.index(start):]
    return setups


class Server:
    """tools/play.py --setup <name> as a child process tree, stopped with taskkill /T (play.py -> start.py -> earthd)."""

    def __init__(self, setup: str, popen=subprocess.Popen, kill=None):
        LOG_DIR.mkdir(parents=True, exist_ok=True)
        self.log = open(LOG_DIR / f"server_{setup}.log", "wb")
        self.proc = popen([sys.executable, str(ROOT / "tools" / "play.py"), "--setup", setup], cwd=ROOT,
                          stdout=self.log, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
        self._kill = kill or (lambda pid: subprocess.run(["taskkill", "/T", "/F", "/PID", str(pid)],
                                                          capture_output=True))

    def alive(self) -> bool:
        return self.proc.poll() is None

    def stop(self) -> None:
        if self.alive():
            self._kill(self.proc.pid)
        try:
            self.proc.wait(timeout=STOP_S)
        finally:
            self.log.close()


def wait_for(pred, timeout: float | None, what: str, server: Server | None = None, poll: float = 2.0,
             clock=time.monotonic, sleep=time.sleep):
    """Poll pred() until it returns a truthy value (returned); TimeoutError after timeout, RuntimeError if the server
    exits meanwhile."""
    t0 = clock()
    last = t0
    while True:
        v = pred()
        if v:
            return v
        if server is not None and not server.alive():
            raise RuntimeError(f"the world server exited while {what} (log: {LOG_DIR})")
        now = clock()
        if timeout is not None and now - t0 > timeout:
            raise TimeoutError(f"timed out after {timeout:.0f} s {what}")
        if now - last >= 60:
            last = now
            st = read_status()
            say(f"  still {what} ({now - t0:.0f} s; game: {st.get('state', '?')})")
        sleep(poll)


def state_of(cmd_id: int, *states: str):
    def pred():
        st = read_status()
        return st if st.get("id") == cmd_id and st.get("state") in states else None
    return pred


def shoot(setup: str, cmd_id: int, poses: str | None, server_cls=Server, first: bool = False,
          reload: bool = False) -> dict:
    """One setup: start its server, have the game shoot, stop the server. Returns the game's final status.
    first: wait for the game (the user starts it and pastes the console line) without a time limit."""
    if port_busy():
        raise RuntimeError(f"a world server is already running (port {PORT} in use): close it, then run this again")
    write_cmd({"id": cmd_id, "setup": setup, "only": poses, "reload": reload})
    say(f"[{setup}] starting the world server (log: {LOG_DIR / f'server_{setup}.log'})")
    server = server_cls(setup)
    try:
        if first:
            say(f"[{setup}] now start the game, load the BeamNG.Earth level and paste in the GE console:\n    {CONSOLE}")
        wait_for(state_of(cmd_id, "waiting", "running", "done", "failed"), None if first else ACK_S,
                 "waiting for the game's answer" + (" (the console line)" if first else ""), server)
        say(f"[{setup}] the game waits for the new server session and the old tiles to expire")
        st = wait_for(state_of(cmd_id, "running", "done", "failed"), WAIT_S, "waiting for the new server", server)
        if st["state"] == "running":
            say(f"[{setup}] shooting")
            st = wait_for(state_of(cmd_id, "done", "failed"), RUN_S, "shooting", server)
        if st["state"] == "failed":
            raise RuntimeError(f"[{setup}] the game refused the run: {st.get('why')}")
        say(f"[{setup}] {st.get('why')}: {st.get('shots')} shot(s)")
        for s in st.get("incomplete") or []:
            say(f"[{setup}] MAY BE INCOMPLETE (still loading at the cap) {s}")
        return st
    finally:
        say(f"[{setup}] stopping the world server")
        server.stop()
        wait_for(lambda: not port_busy(), STOP_S, "waiting for the server's port to close")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--setups", default=",".join(TIERS), help="comma-separated, in order (default: the four tiers)")
    ap.add_argument("--from", dest="start", help="resume at this setup")
    ap.add_argument("--poses", help="comma-separated pose names (default: all 7)")
    ap.add_argument("--no-compare", action="store_true", help="skip tools/ab_compare.py at the end")
    ap.add_argument("--reload-level", action="store_true",
                    help="after each server switch reload the level instead of waiting 130 s for the old tiles to go")
    a = ap.parse_args(argv)
    try:
        setups = plan([s for s in a.setups.split(",") if s], a.start)
    except ValueError as e:
        ap.error(str(e))
    if port_busy():
        sys.exit(f"a world server is already running (port {PORT} in use): close it, then run this again")
    EXT_DST.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(EXT_SRC, EXT_DST)
    AB_DIR.mkdir(parents=True, exist_ok=True)
    STATUS.unlink(missing_ok=True)
    cmd_id = int(time.time())
    setup = setups[0]
    try:
        for i, setup in enumerate(setups):
            shoot(setup, cmd_id + i, a.poses, first=i == 0, reload=a.reload_level)
    except KeyboardInterrupt:
        say("interrupted")
        write_cmd({"id": cmd_id + len(setups), "stop": True})
        return 130
    except (RuntimeError, TimeoutError) as e:
        say(f"STOPPED: {e}. Resume with --from {setup}")
        write_cmd({"id": cmd_id + len(setups), "stop": True})
        return 1
    say("all setups done")
    if not a.no_compare:
        subprocess.run([sys.executable, str(ROOT / "tools" / "ab_compare.py"), str(AB_DIR)], check=False)
    return 0


if __name__ == "__main__":
    sys.exit(main())
