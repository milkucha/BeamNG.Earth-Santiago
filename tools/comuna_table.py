"""Archetype shares per comuna (counts only): classify every footprint of the area's parquet and tabulate.

    .venv\\Scripts\\python.exe tools/comuna_table.py --parquet data/area/buildings/buildings.parquet [--cache out/x.json]
"""
import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
from urbiq import area  # noqa: E402
from area_equiv import designs  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--parquet", required=True)
    ap.add_argument("--cache", help="json of designs(): reuse if it exists, else write it")
    ap.add_argument("--min-share", type=float, default=0.03)
    a = ap.parse_args()
    cache = Path(a.cache) if a.cache else None
    if cache and cache.exists():
        got = json.loads(cache.read_text(encoding="utf-8"))
    else:
        got = designs(a.parquet)
        if cache:
            cache.parent.mkdir(parents=True, exist_ok=True)
            cache.write_text(json.dumps(got), encoding="utf-8")
    by = defaultdict(Counter)
    for arch, _fam, lat, lon in got.values():
        if arch is None:
            continue
        z = area.zone_at(lat, lon) or {}
        by[z.get("comuna") or "(corridor)"][arch] += 1
    for c in sorted(by):
        n = sum(by[c].values())
        top = ", ".join(f"{k} {v / n:.0%}" for k, v in by[c].most_common() if v / n >= a.min_share)
        print(f"{c} ({n}): {top}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
