r"""Build every building tile along the corridor's axis through the patched server, without the game.

    .venv\Scripts\python.exe tools/build_corridor.py [--step 700]  ->  out/corridor_build.jsonl

--budget DIR also writes DIR/tiles.jsonl, one row per tile with build_tiles' budget fields, the spot, and the tile's
chainage (m along the axis, null outside the corridor); --extra adds the dense spots (named refs and a few places).
--main points upstream, the map cache and out/ at the main checkout (a worktree has none of them).

One build_tiles.py run (3 x 3 tiles) per point every --step metres of the axis: a failure at one point is
recorded and the rest goes on. A robustness check: every footprint of the corridor goes through plan and mesh.
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from urbiq import corridor  # noqa: E402


# dense places the axis' even steps may miss: (name, lat, lon); a name in the corridor's refs is taken from there
EXTRA = [("Paseo Ahumada", -33.4420, -70.6509), ("Plaza de la Ciudadania", -33.4437, -70.6538),
         ("La Moneda", None, None), ("Los Héroes", None, None), ("Santa Lucía", None, None), ("Baquedano", None, None),
         ("Tobalaba", None, None), ("km 12 Costanera / Providencia", 12000.0, None),
         ("Escuela Militar", None, None)]


def _spots(c, step, extra):
    """[(name, chainage or None, lat, lon)] of the steps along the axis, then of the dense places."""
    def at(s):
        i = int(np.searchsorted(c._s0, min(s, c.length)).clip(0, len(c.xy) - 1))
        return c.lat0 + c.xy[i, 1] / c._ky, c.lon0 + c.xy[i, 0] / c._kx
    spots = [("", float(s), *at(s)) for s in np.arange(0.0, c.length + step, step)]
    refs = json.loads((corridor.ASSETS / "axis.json").read_text(encoding="utf-8"))["refs"]
    for name, la, lo in (EXTRA if extra else []):
        if lo is None:
            s = la if la is not None else refs[name]
            spots.append((name, float(s), *at(s)))
        else:
            spots.append((name, None, la, lo))
    return spots


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--step", type=float, default=700.0)
    ap.add_argument("--extra", action="store_true")
    ap.add_argument("--main", help="the main checkout: upstream, data/bne-cache and out/ are taken from there")
    ap.add_argument("--budget", help="directory for tiles.jsonl (one row per tile)")
    a = ap.parse_args()
    c = corridor.load()
    base = Path(a.main) if a.main else ROOT
    extra_args = ["--upstream", str(base / "upstream"), "--cache", str(base / "data" / "bne-cache")] if a.main else []
    (base / "out").mkdir(exist_ok=True)
    out = base / "out" / "corridor_build.jsonl"
    out.write_text("", encoding="utf-8")
    tiles = Path(a.budget) / "tiles.jsonl" if a.budget else None
    if tiles:
        tiles.parent.mkdir(parents=True, exist_ok=True)
        tiles.write_text("", encoding="utf-8")
    for name, s, lat, lon in _spots(c, a.step, a.extra):
        tmp = base / "out" / "_tiles.json"
        r = subprocess.run([sys.executable, str(ROOT / "tools" / "build_tiles.py"), "--lat", f"{lat:.6f}", "--lon",
                            f"{lon:.6f}", "--radius", "1", "--json", str(tmp), *extra_args, *(["--doors"] if tiles else [])], capture_output=True, text=True)
        rec = {"chainage": None if s is None else round(s), "lat": round(lat, 6), "lon": round(lon, 6),
               "ok": r.returncode == 0}
        if name:
            rec["spot"] = name
        if r.returncode == 0:
            rows = json.loads(tmp.read_text(encoding="utf-8"))
            if tiles:
                with open(tiles, "a", encoding="utf-8") as f:
                    for x in rows:
                        loc = c.locate(x["lat"], x["lon"])
                        x.update(spot=name, spot_chainage=rec["chainage"],
                                 chainage=None if loc is None else round(loc[0]), offset_m=None if loc is None else round(loc[1]))
                        f.write(json.dumps(x) + "\n")
            rec.update(tiles=len(rows), buildings=sum(x["buildings"] for x in rows), scl=sum(x["scl"] for x in rows),
                       max_tris=max(x["tris"] for x in rows), max_mesh_s=max(x["mesh_s"] for x in rows),
                       max_plan_s=max(x["plan_s"] for x in rows))
        else:
            rec["error"] = r.stderr.strip().splitlines()[-12:]
        with open(out, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec) + "\n")
        print(json.dumps(rec), flush=True)


if __name__ == "__main__":
    main()
