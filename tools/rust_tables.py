"""The pack's YAML as JSON for the Rust port (docs/rust_port/SPEC.md "Pack data read, and as tables").

    .venv\\Scripts\\python.exe tools/rust_tables.py [--out native/tables]

Writes rules.json, archetypes.json (validated), neighbourhoods.json, traits.json, income.json and atlas.json (bands and
tiles of the sheets). Open data only. The pack's own JSON files (area.json,
zones_open.json, heritage_osm.json, axis.json, supermarkets.json, open_heights.json, space/parks.json) are read as they are.
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import yaml  # noqa: E402

from urbiq import atlas, design  # noqa: E402

A = atlas.ASSETS


def _yaml(name: str):
    return yaml.safe_load((A / name).read_text(encoding="utf-8"))


def tables() -> dict:
    bands = atlas.bands_of(atlas.sheets())
    return {
        "rules.json": _yaml("rules.yaml"),
        "archetypes.json": design.load_archetypes(),
        "neighbourhoods.json": _yaml("neighbourhoods.yaml")["areas"],
        "traits.json": _yaml("archetype_traits.yaml"),
        "income.json": {k: float(v["income"]) for k, v in _yaml("zoning.yaml")["open"]["comunas"].items()},
        "atlas.json": {"bands": {n: {"material": b.material, "slot": b.slot, "h_m": b.h_m, "w_m": b.w_m, "bays": b.bays}
                                 for n, b in bands.items()},
                       "tiles": {m: list(atlas.tile(m).m) for m, s in atlas.sheets().items() if s.get("kind") == "tile"}},
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "native" / "tables"))
    out = Path(ap.parse_args().out)
    out.mkdir(parents=True, exist_ok=True)
    for name, doc in tables().items():
        (out / name).write_text(json.dumps(doc, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        print(name, (out / name).stat().st_size // 1024, "KiB")


if __name__ == "__main__":
    main()
