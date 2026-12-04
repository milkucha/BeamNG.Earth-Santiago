"""Every check that must pass before a commit that touches the adapter, urbiq or a pack: exits non-zero on any failure.

    .venv\Scripts\python.exe tools/check.py [--upstream <patched BeamNG.Earth clone>]

The project's tests, BeamNG.Earth's own building tests on the patched server (run adapter/apply.py first), and
the stock digests: with BNE_URBIQ=off the patched server's buildings must be bit-identical to stock at La Moneda and
in Maipu; Maipu is outside every comuna of the area (packs/scl/area.yaml), so there they must be stock with the
module on as well.
"""
import argparse
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# (point, BNE_URBIQ values, digest of radius 1 on unpatched v1.10.1-beta.dev.670, from a fresh cache of 3 Dec 2026)
DIGESTS = [
    ("La Moneda", (-33.4429, -70.6506), ("off",), "14ad71eb3ef06d784923a0dd526e576f32d3e2a507bfc6e498acaca6b74abb79"),
    ("Maipu", (-33.5106, -70.7572), ("off", "on"), "08ccfc7aecf6978f03c2405d37708b11a4a009747c4b6e8675643cca292c99d0"),
]
PY = sys.executable


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--upstream", default=str(ROOT / "upstream"))
    ap.add_argument("--cache", default=str(ROOT / "data" / "bne-cache"))
    a = ap.parse_args()
    bad = []
    if subprocess.call([PY, "-m", "pytest", "tests", "packs", "-q"], cwd=ROOT):
        bad.append("project tests")
    if subprocess.call([PY, "-m", "pytest", "tests/test_buildings.py", "tests/test_france_houses.py",
                        "tests/test_determinism.py", "-q"], cwd=Path(a.upstream) / "server"):
        bad.append("upstream tests on the patched server")
    for name, (lat, lon), modes, stock in DIGESTS:
        for m in modes:
            r = subprocess.run([PY, str(ROOT / "tools" / "build_tiles.py"), "--lat", str(lat), "--lon", str(lon),
                                "--radius", "1", "--digest", "--upstream", a.upstream, "--cache", a.cache], cwd=ROOT,
                               env=dict(os.environ, BNE_URBIQ=m), capture_output=True, text=True)
            if f"digest {stock}" not in r.stdout:
                bad.append(f"stock digest at {name} with BNE_URBIQ={m}")
    print("FAILED: " + ", ".join(bad) if bad else "all checks passed")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
