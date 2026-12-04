r"""Golden fixtures for the Rust port (docs/rust_port/SPEC.md): the Python reference run on real buildings.

    SCL_DATA=<main>\data\area <main>\.venv\Scripts\python.exe tools/golden.py [--n 300] [--out native/fixtures]

Writes native/fixtures/classify.json (inputs + classifier output, every sampled building) and mesh.json (the Design the
adapter hands the mesher + its triangles, for the buildings that are ours). Open data only: the open setup
(BNE_URBIQ_OPEN=on).
`run_one(inp)` is the reference itself: tests/test_golden.py re-runs it on stored inputs to see the fixtures are current.
"""
import argparse
import json
import math
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402

from urbiq import area, classify, corridor, design, landmarks, mesh, openheights, supermarkets, parks  # noqa: E402
from urbiq.mesh import RecordingSink  # noqa: E402
from urbiq.model import Building  # noqa: E402

XYZ_DP, UV_DP, TINT_DP = 4, 5, 4        # decimals kept in mesh.json
RING_DP = 3                             # decimals of the input ring (the ring the reference really used)
BASE_Z, BOTTOM_Z = 100.0, 98.5          # the ground floor's level and where the walls start (adapter: base_z, gmin - skirt)
TILE_M = 256.0
LODS_EXTRA = 12                         # the first buildings also get the "lite" and "collision" meshes


class LookSink(RecordingSink):
    """RecordingSink whose materials are looks (name + tint), so no per-vertex colour is needed."""

    def _mat(self, mat) -> int:
        key = (mat[0], tuple(round(float(c), TINT_DP) for c in mat[1]))
        i = self._mi.get(key)
        if i is None:
            i = self._mi[key] = len(self.materials)
            self.materials.append(key)
        return i


def _plain(v):
    """JSON-safe copy: tuples to lists, numpy to python, dataclasses to dicts."""
    if hasattr(v, "__dataclass_fields__"):
        return {k: _plain(getattr(v, k)) for k in v.__dataclass_fields__}
    if isinstance(v, dict):
        return {k: _plain(x) for k, x in v.items()}
    if isinstance(v, (list, tuple)):
        return [_plain(x) for x in v]
    if isinstance(v, (np.floating, np.integer, np.bool_)):
        return v.item()
    return v


def lookups(b: Building) -> dict:
    """What classify() reads from tables for this footprint (the Rust side may be given these or compute them)."""
    z, zp = classify.zone_of(b.lat, b.lon)
    c = corridor.load()
    at = c.locate(b.lat, b.lon)
    sm = supermarkets.at(b.lat, b.lon)
    pk = parks.at(b.lat, b.lon, classify.rules()["park"]["max_cover"])
    nb = zp if zp.get("neighbourhood") else None
    return {"in_area": bool(area.in_area(b.lat, b.lon)), "zone_polygon": zp, "zone_rule": z["id"],
            "axis_offset_m": at[1] if at else None, "heritage_osm": c.heritage_at(b.lat, b.lon),
            "supermarket": {k: sm[k] for k in ("chain", "format") if k in sm} if sm else None,
            "park": pk["id"] if pk else None, "open_heights_floors": openheights.at(b.lat, b.lon),
            "neighbourhood": nb["neighbourhood"] if nb else None,
            "year_used": b.year or classify.inferred_year(b.seed, (nb or {}).get("era") or z.get("era")),
            "landmark_match": landmarks.match(b.lat, b.lon)}


def building_of(inp: dict) -> Building:
    return Building(ring=np.asarray(inp["ring"], np.float64), lat=inp["lat"], lon=inp["lon"], seed=inp["seed"],
                    cls=inp["cls"], name=inp["name"], floors=inp["floors"], height=inp["height"], year=inp["year"],
                    roof_shape=inp["roof_shape"], front=inp["front"], use=inp.get("use", ""), material=inp.get("material", ""),
                    facade_rgb=tuple(inp["facade_rgb"]) if inp["facade_rgb"] else None)


def run_one(inp: dict, lods=("full",)) -> dict:
    """The reference on one stored input: {"lookups", "design" (None: not ours), "mesh": {lod: {...}}}."""
    b = building_of(inp)
    out = {"lookups": _plain(lookups(b)), "design": None, "mesh": {}}
    d = classify.classify(b, landmark=inp.get("landmark"))
    if d is None:
        return out
    ring = np.asarray(inp["ring"], np.float64)
    if not d.landmark:                      # the adapter's own steps after classify() (adapter/santiago.py adapt)
        d.roof = mesh.drawn_roof(ring, d)
        if d.roof == "flat" and d.roof_look[0] == "bne_urbiq_scl_roof_tile":
            d.roof_look = ("bne_urbiq_scl_roof_flat", (0.52, 0.52, 0.52))
        if inp.get("fronts"):
            d.extras["fronts"] = tuple(inp["fronts"])
    out["design"] = _plain(d)
    for lod in () if d.landmark else lods:
        s = LookSink()
        mesh.draw(s, ring, d, inp["base_z"], inp["bottom_z"], lod)
        out["mesh"][lod] = {
            "looks": [[n, list(t)] for n, t in s.materials],
            "P": [round(x, XYZ_DP) for x in s.P], "UV": [round(x, UV_DP) for x in s.UV],
            "T": s.T, "M": s.M}
    return out


def _rgb(hexstr):
    h = (hexstr or "").strip().lstrip("#")
    return [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)] if len(h) == 6 and all(c in "0123456789abcdefABCDEF" for c in h) else None


def candidates(parquet: Path, mod: int) -> list[dict]:
    """Building inputs of a hash-picked 1/mod of the open-data footprints (>= 25 m2): open columns only."""
    import duckdb
    import shapely
    con = duckdb.connect()
    con.execute("set memory_limit='1GB'; set threads=2")
    c = corridor.load()
    cur = con.execute(f"""select id, geometry, comuna, lower(coalesce("class", '')), name,
        coalesce(num_floors, osm_levels_num), coalesce(height, osm_height_num), osm_start_date, roof_shape, facade_color, facade_material
        from '{parquet.as_posix()}' where area_m2 >= 25 and comuna is not null and abs(hash(id)) % {mod} = 0 order by id""")
    out = []
    for oid, wkb, com, cls, name, fl, h, osd, roof, fcol, fmat in cur.fetchall():
        g = shapely.from_wkb(bytes(wkb))
        ll = np.asarray(max(getattr(g, "geoms", [g]), key=lambda p: p.area).exterior.coords)[:-1]
        lat, lon = float(ll[:, 1].mean()), float(ll[:, 0].mean())
        xy = c._to_xy(ll[:, 1], ll[:, 0])
        if shapely.Polygon(xy).exterior.is_ccw is False:
            xy = xy[::-1]
        xy = xy - np.floor(xy.mean(0) / TILE_M) * TILE_M        # tile-local like upstream (judgment: its origin differs)
        floors = int(fl) if fl and fl == fl and fl > 0 else None
        height = float(h) if h and h == h and h > 0 else None
        if floors is None and height is None:
            floors = openheights.at(lat, lon)
        year = int(osd[:4]) if osd and osd[:4].isdigit() and 1500 < int(osd[:4]) < 2100 else None
        out.append({"id": oid, "comuna": com, "ring": np.round(xy, RING_DP).tolist(), "lat": lat, "lon": lon,
                    "seed": design.h01(0.0, oid), "cls": cls, "name": name or "", "floors": floors, "height": height,
                    "year": year, "use": classify.sourced(cls, fmat)[0], "material": classify.sourced(cls, fmat)[1],
                    "roof_shape": (roof or "").lower(), "facade_rgb": _rgb(fcol), "front": None,
                    "base_z": BASE_Z, "bottom_z": BOTTOM_Z})
    return out


def pick(cands: list[dict], n: int) -> list[dict]:
    """n inputs spread over archetypes (round robin, each archetype's turns alternating comunas); the rest of the
    pool is only used for classifier-None cases (a tenth) and landmark footprints (a few)."""
    by_arch: dict = {}
    nones, lms = [], []
    for inp in cands:
        b = building_of(inp)
        d = classify.classify(b)
        if landmarks.match(b.lat, b.lon):
            lms.append(inp)
        elif d is None:
            nones.append(inp)
        else:
            by_arch.setdefault(d.archetype, {}).setdefault(inp["comuna"], []).append(inp)
    queues = []
    for arch in sorted(by_arch):
        com = by_arch[arch]
        q, i = [], 0
        while any(com.values()):
            k = sorted(com)[i % len(com)]
            if com[k]:
                q.append(com[k].pop(0))
            i += 1
            if i > 10 ** 6:
                break
        queues.append(q)
    ours, i = [], 0
    n_ours = n - n // 10 - 4
    while len(ours) < n_ours and any(queues):
        q = queues[i % len(queues)]
        if q:
            ours.append(q.pop(0))
        i += 1
    # none-cases and landmarks: every k-th, so the comunas vary
    k = max(1, len(nones) // (n // 10))
    picked = ours + nones[::k][: n // 10]
    for j, inp in enumerate(lms[:4]):
        inp["landmark"] = landmarks.match(inp["lat"], inp["lon"])
        picked.append(inp)
    for j, inp in enumerate(ours):          # exercise the front/fronts paths too (upstream's doors() gives them)
        n_edges = len(inp["ring"])
        if j % 3 == 1:
            inp["front"] = int(design.h01(inp["seed"], "golden front") * n_edges) % n_edges
        if j % 7 == 2 and n_edges > 3:
            inp["fronts"] = sorted({int(design.h01(inp["seed"], "golden fronts", t) * n_edges) % n_edges for t in range(2)})
    return picked


def build(inps: list[dict]) -> tuple[dict, dict]:
    meta = {"setup": "complex: BNE_URBIQ_OPEN=on", "xyz_decimals": XYZ_DP, "uv_decimals": UV_DP,
            "tint_decimals": TINT_DP, "ring_decimals": RING_DP, "frame": "metres east/north, tile-local (256 m), ccw",
            "seed": "design.h01(0.0, id)"}
    cls_rows, mesh_rows = [], []
    for j, inp in enumerate(inps):
        r = run_one(inp, ("full", "lite", "collision") if j < LODS_EXTRA else ("full",))
        cls_rows.append({"input": inp, "lookups": r["lookups"], "design": r["design"]})
        if r["mesh"]:
            mesh_rows.append({"id": inp["id"], "meshes": r["mesh"]})
    return ({"meta": meta, "buildings": cls_rows}, {"meta": meta, "buildings": mesh_rows})


def setup_env():
    """The complex setup's switches (a test sets them with monkeypatch instead)."""
    os.environ["BNE_URBIQ_OPEN"] = "on"
    os.environ.pop("BNE_URBIQ_TEX", None)
    os.environ.pop("BNE_URBIQ_TIER", None)


def main():
    setup_env()
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=300)
    ap.add_argument("--mod", type=int, default=60, help="candidate pool: 1/mod of the footprints")
    ap.add_argument("--out", default=str(ROOT / "native" / "fixtures"))
    a = ap.parse_args()
    parquet = Path(os.environ["SCL_DATA"]) / "buildings" / "buildings.parquet"
    inps = pick(candidates(parquet, a.mod), a.n)
    c, m = build(inps)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    for name, doc in (("classify.json", c), ("mesh.json", m)):
        (out / name).write_text(json.dumps(doc, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        print(name, (out / name).stat().st_size // 1024, "KiB")
    ours = [r for r in c["buildings"] if r["design"] and not r["design"]["landmark"]]
    print(len(c["buildings"]), "buildings,", len(ours), "drawn,", len({r["design"]["archetype"] for r in ours}), "archetypes,",
          len({r["input"]["comuna"] for r in c["buildings"]}), "comunas")


if __name__ == "__main__":
    main()
