"""Triangle budget and build time on a synthetic 256 m tile; the writers."""
import json
import math
import struct
import time

import numpy as np

from mesh_helpers import QuadSink, make, rect
from urbiq import mesh
from urbiq.design import h01
from urbiq.mesh import stats

# a corridor-like mix: mostly low continuous fabric, some mid-rise, a few towers
MIX = ([("colonial_row", 14), ("rowhouse_1900", 14), ("commercial_low", 14), ("suburban_house", 14),
        ("neoclassic", 8), ("modern_continuous", 10), ("social_block", 6), ("galpon", 4), ("midrise_res", 9),
        ("highrise_res", 3), ("glass_tower", 2), ("brutalist_slab", 2)])


def synthetic_tile(n_target=100):
    """Lots on a 256 m tile: ~n_target footprints (rectangles, L-shapes, skewed quads), deterministic."""
    names = [a for a, k in MIX for _ in range(k)] * 2
    items = []
    i = 0
    for name in names[:n_target]:
        s = (i + 0.5) / n_target
        x, y = (i % 12) * 21.0, (i // 12) * 21.0
        w, d = 8 + 12 * h01(s, "w"), 12 + 10 * h01(s, "d")
        if name in ("glass_tower", "highrise_res", "brutalist_slab"):
            w, d = 22.0, 24.0
        kind = int(h01(s, "kind") * 3)
        if kind == 0:
            ring = rect(w, d, x, y)
        elif kind == 1:
            ring = np.array([[x, y], [x + w, y], [x + w, y + d * .5], [x + w * .5, y + d * .5],
                             [x + w * .5, y + d], [x, y + d]])
        else:
            ring = np.array([[x, y], [x + w, y + 0.8], [x + w - 0.6, y + d], [x - 0.4, y + d - 0.5]])
        base = 520.0 + 3.0 * h01(s, "g")
        items.append((ring, make(name, ring, s, front=0), base, base - 1.2 - 3.0))
        i += 1
    return items


def test_tile_budget():
    rep = stats.tile(synthetic_tile(100))
    print({k: v["triangles"] for k, v in rep.items()})
    assert 3000 <= rep["full"]["triangles"] <= 13000
    assert rep["lite"]["triangles"] <= 0.8 * rep["full"]["triangles"]
    assert rep["collision"]["triangles"] <= 2500
    # (a tile of every archetype at once; a real tile is one district and uses far fewer sheets)
    assert len(rep["full"]["by_material"]) <= 32


def test_tile_time():
    items = synthetic_tile(150)
    best = math.inf
    for _ in range(3):
        s = mesh.RecordingSink()
        t = time.perf_counter()
        for ring, d, b, z in items:
            mesh.draw(s, ring, d, b, z, "full")
        best = min(best, time.perf_counter() - t)
    print(f"150 buildings full lod: {best * 1000:.1f} ms, {s.tri_count} triangles")
    assert best < 0.5


def test_counting_sink_matches_recording():
    for ring, d, b, z in synthetic_tile(30):
        for lod in mesh.LODS:
            r = mesh.RecordingSink()
            mesh.draw(r, ring, d, b, z, lod)
            assert stats.triangles(ring, d, lod, b, z) == r.tri_count


def test_writers(tmp_path):
    s = QuadSink()
    ring = rect(12, 20)
    mesh.draw(s, ring, make("neoclassic", ring), 0.0, -3.0)
    obj = mesh.write_obj(s, tmp_path / "a.obj", texture_dir=tmp_path / "tex")
    text = obj.read_text()
    assert text.count("\nv ") == s.n and text.count("\nf ") == s.tri_count
    mtl = (tmp_path / "a.mtl").read_text()
    assert "map_Kd tex/bne_urbiq_scl_facade_old.color.png" in mtl
    glb = mesh.write_glb(s, tmp_path / "a.glb", texture_dir=tmp_path / "tex").read_bytes()
    magic, ver, length = struct.unpack("<III", glb[:12])
    assert magic == 0x46546C67 and ver == 2 and length == len(glb)
    jl = struct.unpack("<I", glb[12:16])[0]
    doc = json.loads(glb[20:20 + jl])
    assert sum(doc["accessors"][p["indices"]]["count"] for p in doc["meshes"][0]["primitives"]) == 3 * s.tri_count
