"""Write the airport landmarks (packs/scl/landmarks/scel_*.yaml) from the live outlines and the OSM boarding bridges.

    .venv\\Scripts\\python.exe tools\\scel_landmarks.py

Reads packs/scl/tests/landmarks/scel_outlines.json (Overture footprints: tools/landmark_outlines.py) and
packs/scl/tests/landmarks/scel_jetbridges.json (OSM aeroway=jet_bridge ways, ODbL). The massing (heights, roof rises, bearings)
is the table below; the boarding bridges' positions are measured: each OSM bridge goes to the building whose outline
its root end touches, in that building's front frame (urbiq.landmarks.frame), so the file reproduces from the data.
Rerun it after changing the table; it only writes the scel_* files.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from shapely.geometry import LineString, Point, Polygon  # noqa: E402

from urbiq import landmarks  # noqa: E402
from urbiq.model import Building  # noqa: E402

OUT = ROOT / "packs" / "scl" / "landmarks"
FIX = json.loads((ROOT / "packs" / "scl" / "tests" / "landmarks" / "scel_outlines.json").read_text(encoding="utf-8"))
JETS = json.loads((ROOT / "packs" / "scl" / "tests" / "landmarks" / "scel_jetbridges.json").read_text(encoding="utf-8"))["bridges"]
SIMPLIFY, MAXV = {"scel_t2": 0.25}, {"scel_t2": 100}      # (the butterfly has 150 corners: its simplified ring must stay within 3 m)
ROOT_REACH_M = 7.0          # a bridge whose root end is this near an outline belongs to that building
COLORS = {"wall": [1.0, 1.0, 1.0], "roof": [0.96, 0.96, 0.97], "conc": [0.78, 0.78, 0.76], "dark": [0.30, 0.34, 0.38]}

NOTE = {
    "scel_t2": "Terminal 2 Internacional (opened 2022, Stantec / Amunategui Barreau): the processor, a butterfly of a "
               "departures hall under a large curved roof, a lower strip and two long links to the piers.",
    "scel_t1": "Terminal 1 Nacional (the older terminal, 2000s): a long glazed block with a round rotunda at each end.",
    "scel_tower": "Torre de Control SCL (DGAC; OSM 60 m, 10 levels, concrete): a tapering shaft, a wide glazed cab, a mast.",
    "scel_pier_a": "Espigon A 'Costa' (2024): a new pier of T2, wavy roof.",
    "scel_pier_b": "Espigon B 'Valle Central' (1994), the old pier of T1: a plain arched roof.",
    "scel_pier_c": "Espigon C 'Isla de Pascua' (2018): a T2 pier, wavy roof.",
    "scel_pier_d": "Espigon D 'Desierto de Atacama' (T2 pier), wavy roof.",
    "scel_pier_e": "Espigon E 'Lagos' (2019): a T2 pier, wavy roof.",
    "scel_pier_f": "Espigon F 'Patagonia' (2024): a T2 pier, wavy roof.",
}
PIER = [{"type": "prism", "z1": 8.5, "mat": "lm_mirror", "color": "wall"},
        {"type": "scel_roof", "z": 8.5, "amp": 5.0, "axis": "s", "lanes": 2, "period": 36.0, "n": 6, "mat": "lm_patina",
         "color": "roof", "glass": "lm_mirror", "glass_color": "wall"}]
OLD_PIER = [{"type": "prism", "z1": 9.0, "mat": "lm_mirror", "color": "wall"},
            {"type": "scel_roof", "z": 9.0, "amp": 3.0, "axis": "d", "lanes": 1, "n": 6, "mat": "lm_patina", "color": "roof",
             "glass": "lm_mirror", "glass_color": "wall"}]
SPEC = {   # key: (bearing the main facade faces, floors for the skyline box, parts)
    "scel_t2": (0, 3, [
        {"type": "prism", "z1": 9.0, "mat": "lm_mirror", "color": "wall"},
        {"type": "scel_roof", "on": "rect", "anchor": "box", "s": 0, "w": "box", "d": 0, "dep": 92, "z": 9.0, "amp": 11.0,
         "axis": "d", "lanes": 1, "n": 10, "mat": "lm_patina", "color": "roof", "glass": "lm_mirror", "glass_color": "wall"},
        {"type": "scel_roof", "on": "rect", "anchor": "box", "s": 0, "w": "box", "d": 92, "dep": 130, "z": 9.0, "amp": 6.0,
         "axis": "s", "lanes": 2, "period": 70.0, "n": 6, "mat": "lm_patina", "color": "roof", "glass": "lm_mirror",
         "glass_color": "wall"}]),
    "scel_t1": (180, 3, [
        {"type": "prism", "z1": 12.0, "mat": "lm_mirror", "color": "wall"},
        {"type": "scel_roof", "z": 12.0, "amp": 3.5, "axis": "d", "lanes": 1, "n": 6, "mat": "lm_patina", "color": "roof",
         "glass": "lm_mirror", "glass_color": "wall"}]),
    "scel_tower": (180, 10, [
        {"type": "prism", "z1": 41.0, "mat": "plaster", "color": "conc", "top_scale": 0.9, "segments": 3},
        {"type": "prism", "z0": 41.0, "z1": 47.0, "inset": -1.0, "mat": "lm_mirror", "color": "dark", "lite": True},
        {"type": "prism", "z0": 47.0, "z1": 48.5, "inset": -1.5, "mat": "plaster", "color": "conc"},
        {"type": "revolve", "at": "centroid", "clamp": False, "segments": 6, "mat": "metal", "color": "conc",
         "profile": [[0.45, 48.5], [0.12, 60.0]]}]),
    "scel_pier_a": (0, 1, PIER), "scel_pier_b": (0, 1, OLD_PIER), "scel_pier_c": (0, 1, PIER),
    "scel_pier_d": (0, 1, PIER), "scel_pier_e": (0, 1, PIER), "scel_pier_f": (0, 1, PIER),
}


def xy(ll, lat0, lon0):
    kx = 111320.0 * math.cos(math.radians(lat0))
    return np.array([((lo - lon0) * kx, (la - lat0) * 111320.0) for la, lo in ll])


def entry(key, parts, bearing, floors):
    k = FIX["keys"][key]
    return {"name": k["name"], "overture_id": k["id"], "area_m2": int(k["area_m2"]), "match": list(k["centre"]),
            "bearing": bearing, "floors": floors, "simplify": SIMPLIFY.get(key, 0.5), "max_verts": MAXV.get(key, 48), "colors": COLORS, "parts": parts}


def write(key, doc):
    head = "\n".join([f"# {NOTE[key]}",
                      "# Footprint: Overture 2026-10-21.0 (ODbL). Massing from the OSM tags and general knowledge; no photo pixels.",
                      "# Boarding bridges: OSM aeroway=jet_bridge (ODbL). Written by tools/scel_landmarks.py.", ""])
    text = yaml.safe_dump(doc, sort_keys=False, allow_unicode=True, default_flow_style=None, width=120)
    (OUT / f"{key}.yaml").write_text(head + text, encoding="utf-8")
    landmarks._every.cache_clear()


def frame_of(key):
    k = FIX["keys"][key]
    lat0, lon0 = k["centre"]
    ring = xy(k["outline"], lat0, lon0)
    d = landmarks.design(key, Building(ring=ring, lat=lat0, lon=lon0, seed=0.37))
    return ring, landmarks.prepared(key, ring, d)[1]


def owners():
    """{bridge index: key of the outline its nearer end is closest to, within ROOT_REACH_M}, in one local frame."""
    lat0, lon0 = FIX["keys"]["scel_t2"]["centre"]
    polys = {k: Polygon(xy(v["outline"], lat0, lon0)) for k, v in FIX["keys"].items()}
    out = {}
    for i, b in enumerate(JETS):
        pts = [Point(*q) for q in xy(b["ends"], lat0, lon0)]
        dist, key = min((min(poly.exterior.distance(p) for p in pts), k) for k, poly in polys.items())
        if dist <= ROOT_REACH_M:
            out[i] = key
    return out


def jets_for(key, mine):
    """[[s0, d0, s1, d1]] in key's front frame (m; s from its left end, d from its front plane): root on the building,
    cab at the aircraft."""
    lat0, lon0 = FIX["keys"][key]["centre"]
    ring, fr = frame_of(key)
    poly = Polygon(ring)
    out = []
    for b in mine:
        a, c = xy(b["ends"], lat0, lon0)
        root, cab = (a, c) if poly.exterior.distance(Point(a)) <= poly.exterior.distance(Point(c)) else (c, a)
        if not 8.0 < math.hypot(*(cab - root)) < 45.0:
            continue

        def sd(q):
            return fr.t[0] * q[0] + fr.t[1] * q[1] - fr.smin, fr.F - (fr.n[0] * q[0] + fr.n[1] * q[1])
        (s0, d0), (s1, d1) = sd(root), sd(cab)
        out.append([round(float(v), 1) for v in (s0, d0, s1, d1)])
    return sorted(out)


def main() -> None:
    own = owners()
    total = 0
    for key, (bearing, floors, parts) in SPEC.items():
        doc = entry(key, [dict(p) for p in parts], bearing, floors)
        write(key, doc)                                  # (first without bridges: their frame needs the bearing)
        items = jets_for(key, [b for i, b in enumerate(JETS) if own.get(i) == key])
        if items:
            doc["parts"].append({"type": "scel_jets", "lite": False, "items": items})
            write(key, doc)
        total += len(items)
        print(key, len(doc["parts"]), "parts,", len(items), "bridges")
    print("bridges placed:", total, "of", len(JETS))


if __name__ == "__main__":
    main()
