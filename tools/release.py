"""Build the player release zip: the engine, the Santiago pack, the adapter, the installer and the notices.

    .venv\\Scripts\\python.exe tools/release.py [--out out/release/BeamNG.Earth-Santiago-0.1.zip]

Only files tracked by git are packed (so nothing from data/, out/, upstream/ can enter), and a
file with a restricted name fails the build. Both shipping tiers (simple, complex) are in the one zip: the tier is a
server switch (docs/decisions/016-release-tiers.md). Textures are not in it: the player draws them with
`python -m urbiq.textures` (README "Install"), or takes them from the second zip, --textures: the WebP sources adapter/apply.py
encoded from the PNGs (no PNGs), with its record (export_hashes.json), so the player's apply.py finds
every source current and encodes none. install.bat runs tools/install.ps1, the one-click install (README "Quick install").
Light: no textures, no game, no upstream.
tests/test_release.py checks the list against what adapter/apply.py and tools/play.py read.
"""
import argparse
import hashlib
import json
import subprocess
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOP = ("urbiq/", "packs/scl/", "adapter/", "docs/city_tool/", "native/tables/", "licenses/")
FILES = {"tools/play.py", "tools/far_landmarks_patch.py", "play.bat", "install.bat", "tools/install.ps1", "config.yaml", "pyproject.toml", "README.md", "NOTICE.md",
         "docs/TEST_DRIVE.md", "docs/README.md", "LICENSE"}
SKIP = ("packs/scl/tests/", "tests/")                          # (the pack's tests are not run by players)
SCL_SOURCES = "upstream/mod/texture_sources/levels/beamng_earth/art/shapes/beamngEarth/scl"   # (urbiq/textures/export.py)
RESTRICTED = ("known.json", "zones.json", "heritage.json")     # the names the private files had: none may ship


def files() -> list[str]:
    tracked = subprocess.check_output(["git", "ls-files"], cwd=ROOT, text=True).splitlines()
    out = [f for f in tracked if (f in FILES or f.startswith(TOP)) and not f.startswith(SKIP)]
    bad = [f for f in out if Path(f).name in RESTRICTED or "/sii/" in f or "/local/" in f]
    if bad:
        raise SystemExit(f"release: restricted files in the list: {bad}")
    missing = FILES - set(out)
    if missing:
        raise SystemExit(f"release: not tracked: {sorted(missing)}")
    return out


def build(out: Path) -> list[str]:
    names = files()
    out.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for f in names:
            z.write(ROOT / f, f"BeamNG.Earth-Santiago/{f}")
    return names


def build_textures(out: Path, root: Path = ROOT) -> list[str]:
    """The ready-textures zip from root's last texture export: for each WebP source export_hashes.json records, the
    WebP and the PNG it was encoded from (the export hashes the PNG, so it must be there), and the record itself."""
    record = json.loads((root / SCL_SOURCES / "export_hashes.json").read_text(encoding="utf-8"))["files"]
    names = [f"{SCL_SOURCES}/export_hashes.json"]
    for rel, key in sorted(record.items()):
        png = f"out/textures/{Path(rel).stem}.png"
        if hashlib.sha256((root / png).read_bytes()).hexdigest() != key.split(":")[0]:
            raise SystemExit(f"release: {png} is not what {rel} was encoded from: run adapter/apply.py first")
        names += [f"upstream/mod/texture_sources/{rel}"]
    out.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_STORED) as z:         # (PNG and WebP are compressed already)
        for f in names:
            z.write(root / f, f"BeamNG.Earth-Santiago/{f}")
    return names


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path)
    ap.add_argument("--textures", action="store_true", help="build the ready-textures zip (run adapter/apply.py first)")
    a = ap.parse_args()
    out = a.out or ROOT / "out" / "release" / f"BeamNG.Earth-Santiago-0.1{'-textures' if a.textures else ''}.zip"
    n = (build_textures if a.textures else build)(out)
    print(f"{out}: {len(n)} files, {out.stat().st_size / 1e6:.1f} MB")
