"""Build the Rust module (native/urbiq, pyo3, abi3 for Python 3.10+) and put it beside the patched server, as upstream's
tools/build_native.py does for earthfast: <upstream>/server/urbiq_native.pyd (Windows) or urbiq_native.abi3.so.

    .venv\\Scripts\\python.exe tools/build_native.py [--upstream <clone>]

Run it before adapter/apply.py: apply hashes the binary into the tile cache key. It is only used with BNE_URBIQ_RUST=on."""
import argparse
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--upstream", default=str(ROOT / "upstream"))
    a = ap.parse_args()
    cargo = shutil.which("cargo") or str(Path.home() / ".cargo" / "bin" / "cargo")
    crate = ROOT / "native" / "urbiq"
    subprocess.run([cargo, "build", "--release", "--features", "python"], cwd=crate, check=True)
    lib, dst = ("urbiq_native.dll", "urbiq_native.pyd") if sys.platform == "win32" else \
        ("liburbiq_native.dylib" if sys.platform == "darwin" else "liburbiq_native.so", "urbiq_native.abi3.so")
    out = Path(a.upstream) / "server" / dst
    shutil.copyfile(crate / "target" / "release" / lib, out)
    print("built", out)


if __name__ == "__main__":
    main()
