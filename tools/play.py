"""Install the patched BeamNG.Earth into the game and start its world server.

    .venv\\Scripts\\python.exe tools/play.py            install if needed, then start the server (setup complex)
    .venv\\Scripts\\python.exe tools/play.py --install  install only (mod into the game, server environment)
    .venv\\Scripts\\python.exe tools/play.py --restore  put back the mod copy that was in the game before
    .venv\\Scripts\\python.exe tools/play.py --setup complex   start the server in an A/B setup (SETUPS; no install)

The first install keeps a copy of the game's current BeamNG.Earth mod in data/backup/. The server runs from
upstream/ with its own map cache (data/bne-cache), so the stock launcher's cache is not touched. Usage reports
to the BeamNG.Earth project are off: this is a modified build.

A/B setups (docs/TEST_DRIVE.md "A/B setups"): one install holds all of them; --setup only sets the server's environment
(urbiq/switches.py). Upstream keys its built tiles on every BNE_* variable (server/revisit.py code_key, switches_key), so
each setup keeps its own tiles in the one cache and switching needs no clearing.
"""
import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UP = ROOT / "upstream"
USER_DIR = Path(os.environ["LOCALAPPDATA"]) / "BeamNG" / "BeamNG.drive" / "current"
MOD = USER_DIR / "mods" / "unpacked" / "beamng_earth"
BACKUP = ROOT / "data" / "backup" / "beamng_earth_mod_before"
VENV_PY = UP / ".venv" / "Scripts" / "python.exe"
EXTRA_PACKAGES = ["pyyaml", "shapely"]         # what urbiq needs beyond the server's own requirements


def run(cmd, **kw) -> None:
    print(">", " ".join(str(c) for c in cmd), flush=True)
    subprocess.run([str(c) for c in cmd], check=True, **kw)


def install() -> None:
    if not USER_DIR.is_dir():
        sys.exit(f"BeamNG.drive user folder not found: {USER_DIR}")
    if MOD.is_dir() and not BACKUP.exists():
        BACKUP.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(MOD, BACKUP)
        print(f"kept the game's current mod in {BACKUP}")
    run([sys.executable, ROOT / "adapter" / "apply.py"])
    run([sys.executable, UP / "install.py", "--user-dir", USER_DIR, "--yes"], cwd=UP)
    run(["uv", "pip", "install", "-q", "--python", VENV_PY, *EXTRA_PACKAGES])
    run([VENV_PY, "-c", "import sys; sys.path.insert(0, 'server'); import santiago; print('santiago module ok,', "
                        "len(santiago.MATERIALS), 'materials')"], cwd=UP)
    missing = missing_textures(MOD / "levels" / "beamng_earth" / "art" / "shapes" / "beamngEarth" / "scl")
    if missing:
        sys.exit(f"install incomplete: {len(missing)} textures our materials name are not in the mod "
                 f"(first: {missing[0]}); the game would show 'no texture'")
    print("textures ok")


def missing_textures(scl: Path) -> list[str]:
    """The DDS files main.materials.json names that are not in the installed mod."""
    import json
    mats = json.loads((scl / "main.materials.json").read_text(encoding="utf-8"))
    refs = {v for m in mats.values() for st in m.get("Stages", []) for v in st.values()
            if isinstance(v, str) and v.endswith(".dds")}
    root = scl.parents[5]           # (the mod root: <mod>/levels/beamng_earth/art/shapes/beamngEarth/scl)
    return sorted(r for r in refs if not (root / r.lstrip("/")).is_file())


def restore() -> None:
    if not BACKUP.is_dir():
        sys.exit("no backup to restore")
    shutil.rmtree(MOD, ignore_errors=True)
    shutil.copytree(BACKUP, MOD)
    print(f"restored {MOD}")


# setup -> the switches it sets (None: removed, the default); the rest of the environment is passed on as it is.
# The names are the release tiers (renamed 2026-12-02); the `lab-` ones are the earlier A/B setups under their own names,
# kept so older screenshots stay reproducible (the old `simple` is `lab-simple`).
OFF = {"BNE_URBIQ": None, "BNE_URBIQ_TEX": None, "BNE_URBIQ_KIT": None, "BNE_URBIQ_OPEN": None,
       "BNE_URBIQ_TIER": None}
SETUPS = {
    "stock": {**OFF, "BNE_URBIQ": "off"},                                  # BeamNG.Earth's own buildings
    # the simple tier as it would ship: open zones + Open Buildings, pre-photo facades, stock public-space models, no
    # Metro, only the landmarks of packs/scl/tiers.yaml
    "simple": {**OFF, "BNE_URBIQ_OPEN": "on", "BNE_URBIQ_TEX": "v1", "BNE_URBIQ_KIT": "generic",
               "BNE_URBIQ_TIER": "simple"},
    # the complex tier: photo facades, Santiago models, all landmarks, Metro, open zones + Open Buildings
    "complex": {**OFF, "BNE_URBIQ_OPEN": "on"},
    "lab-v1tex": {**OFF, "BNE_URBIQ_TEX": "v1"},
    "lab-simple": {**OFF, "BNE_URBIQ_TEX": "v1"},
    "lab-basic": {**OFF, "BNE_URBIQ_TEX": "v1", "BNE_URBIQ_KIT": "generic"},
}


def setup_env(base, setup: str | None) -> dict:
    """The server's environment: base with the setup's switches set or removed (setup None: base's own)."""
    env = dict(base)
    for k, v in (SETUPS[setup] if setup else {}).items():
        if v is None:
            env.pop(k, None)
        else:
            env[k] = v
    env["BNE_TELEMETRY"] = "off"
    env["BNE_URBIQ"] = env.get("BNE_URBIQ", "on")
    return env


def default_setup(environ) -> str | None:
    """A bare run is the full Santiago (complex), unless the player set BNE_URBIQ* switches by hand (TEST_DRIVE.md)."""
    return None if any(k.startswith("BNE_URBIQ") for k in environ) else "complex"


def start(setup: str | None = None) -> None:
    env = setup_env(os.environ, setup)
    print("setup:", setup or "(from the environment)",
          {k: env.get(k, "unset") for k in OFF}, flush=True)
    cache = ROOT / "data" / "bne-cache"
    cache.mkdir(parents=True, exist_ok=True)
    cmd = [VENV_PY, UP / "start.py", "--user-dir", USER_DIR, "--", "--cache-dir", cache,
           "--cache-cap", os.environ.get("BNE_CACHE_GB", "8")]      # GB; upstream's default of 20 filled the disk
    print(">", " ".join(str(c) for c in cmd), flush=True)
    sys.exit(subprocess.call([str(c) for c in cmd], cwd=UP, env=env))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--install", action="store_true")
    ap.add_argument("--restore", action="store_true")
    ap.add_argument("--setup", choices=sorted(SETUPS), help="start the server in this A/B setup (never installs)")
    a = ap.parse_args()
    if a.setup:
        if a.install or a.restore:
            ap.error("--setup only starts the server: install first with --install")
        return start(a.setup)
    if a.restore:
        return restore()
    if a.install or not VENV_PY.is_file() or not (MOD / "levels" / "beamng_earth" / "art" / "shapes" / "beamngEarth"
                                                  / "scl" / "main.materials.json").is_file():
        install()
    if not a.install:
        start(default_setup(os.environ))


if __name__ == "__main__":
    main()
