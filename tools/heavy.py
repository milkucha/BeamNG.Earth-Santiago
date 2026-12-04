"""Run one heavy job at a time, and only when enough memory is free.

    python tools/heavy.py -- <command> [args...]

Several agents work on this machine at once. Anything heavy (a full-size texture render, Blender, a corridor
build) goes through this: it waits for a machine-wide lock and until FREE_GB of RAM are free, runs the command,
and returns its exit code. The lock is a folder in the main checkout's data/ (the same for every git worktree).
"""
import ctypes
import os
import subprocess
import sys
import time
from pathlib import Path

MAIN = Path(os.environ.get("SCL_MAIN") or Path(__file__).resolve().parents[1])    # the main checkout (data/, out/, upstream/, .venv/)
LOCK = MAIN / "data" / ".heavy.lock"
FREE_GB = 11.0              # start only with this much free: the job may take ~3 GB and 8 GB must stay free
STALE_S = 45 * 60           # a lock older than this is a crashed job's
POLL_S = 5


class _Mem(ctypes.Structure):
    _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong)] + \
               [(n, ctypes.c_ulonglong) for n in ("ullTotalPhys", "ullAvailPhys", "ullTotalPageFile", "ullAvailPageFile",
                                                  "ullTotalVirtual", "ullAvailVirtual", "ullAvailExtendedVirtual")]


def free_gb() -> float:
    m = _Mem()
    m.dwLength = ctypes.sizeof(_Mem)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    return m.ullAvailPhys / 2 ** 30


def main() -> int:
    if "--" not in sys.argv:
        sys.exit(__doc__)
    cmd = sys.argv[sys.argv.index("--") + 1:]
    if Path(cmd[0]).exists():           # (a relative path with "/" is not found by CreateProcess)
        cmd[0] = str(Path(cmd[0]).resolve())
    LOCK.parent.mkdir(parents=True, exist_ok=True)
    waited = False
    while True:
        try:
            if LOCK.exists() and time.time() - LOCK.stat().st_mtime > STALE_S:
                os.rmdir(LOCK)
            if free_gb() >= FREE_GB:
                os.mkdir(LOCK)          # atomic: one winner
                break
        except (FileExistsError, FileNotFoundError, OSError):
            pass
        if not waited:
            print(f"heavy: waiting for the lock and {FREE_GB:g} GB free (now {free_gb():.1f} GB)", flush=True)
            waited = True
        time.sleep(POLL_S)
    try:
        return subprocess.call(cmd)
    finally:
        try:
            os.rmdir(LOCK)
        except OSError:
            pass


if __name__ == "__main__":
    sys.exit(main())
