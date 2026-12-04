"""Triangle counts and build times of the mesher (budgets: upstream's ~0.5 s and 5-13k triangles per 256 m tile)."""
import time

from urbiq.mesh.building import LODS, draw
from urbiq.mesh.sinks import CountingSink


def triangles(ring, design, lod="full", base_z=0.0, bottom_z=-3.0) -> int:
    """Triangles of one building at lod."""
    s = CountingSink()
    draw(s, ring, design, base_z, bottom_z, lod)
    return s.tri_count


def tile(items, lods=LODS) -> dict:
    """items: [(ring, design, base_z, bottom_z)]. Per lod: triangles, triangles per material, seconds to build."""
    out = {}
    for lod in lods:
        s = CountingSink()
        t = time.perf_counter()
        for ring, design, base_z, bottom_z in items:
            draw(s, ring, design, base_z, bottom_z, lod)
        out[lod] = {"triangles": s.tri_count, "by_material": dict(sorted(s.by_material.items())),
                    "seconds": time.perf_counter() - t}
    return out
