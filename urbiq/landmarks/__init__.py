"""Santiago's landmarks: their own models on their real footprints, composed of parametric pieces (pieces.py) from
packs/scl/landmarks.yaml.

    draw(sink, ring, design, base_z, bottom_z, lod="full")   design.landmark's model ("full" | "lite" | "collision")
    height(key) -> float                                      the model's top above base_z
    footprint_hint(key) -> dict                               where its footprint is (match point, Overture id, area)
    match(lat, lon, reach_m=MATCH_M) -> key | None            the landmark whose footprint centre is at (lat, lon)
    design(key, building) -> Design                           a Design carrying the landmark (the adapter's)

Same contract as urbiq.mesh.draw: the ring is the footprint (n, 2) in local metres (any winding, any shape: only the
outer ring), base_z the ground floor's level, bottom_z where the walls start. Deterministic: plain floats in a fixed
order, no hashing of anything but the YAML.
"""
import dataclasses
import math
from functools import lru_cache

import yaml

from urbiq import area, pack, switches, tiers
from urbiq.atlas import ASSETS
from urbiq.landmarks import frame as fr_
from urbiq.landmarks.pieces import DETAIL_LITE, NO_COLLIDE, PIECES, Ctx
from urbiq.mesh.building import LODS
from urbiq.model import Building, Design

pack.extend(__path__, "landmarks")      # (the pack's pieces_<name>.py, loaded below)

MATCH_M = 10.0          # m: a footprint centre this close to a landmark's match point is that landmark
LITE_VERTS = 16         # the lite lod's footprint: at most this many vertices


@lru_cache(maxsize=1)
def _every() -> dict:
    """Every landmark file that may be drawn where it stands: inside the area, a landmark-only patch (the airport) or
    area.yaml's `outside_landmarks` (urbiq.area.landmark_allowed)."""
    docs = {p.stem: yaml.safe_load(p.read_text(encoding="utf-8")) for p in sorted((ASSETS / "landmarks").glob("*.yaml"))}
    return {k: e for k, e in docs.items() if area.landmark_allowed(k, *e["match"])}


def _all() -> dict:
    """Every landmark, or with BNE_URBIQ_TIER=simple only those packs/scl/tiers.yaml lists for that tier."""
    if switches.tier():
        allow = set(tiers.landmarks(switches.tier()))
        return {k: v for k, v in _every().items() if k in allow}
    return _every()


def _load_extra_pieces() -> None:
    """Every packs/scl/code/landmarks/pieces_<name>.py adds its PIECES (type -> (draw, collide, top)) to the registry."""
    import importlib
    import pkgutil
    for m in sorted(pkgutil.iter_modules(__path__), key=lambda m: m.name):
        if m.name.startswith("pieces_"):
            extra = importlib.import_module(f"{__name__}.{m.name}").PIECES
            clash = set(extra) & set(PIECES)
            if clash:
                raise ValueError(f"urbiq/landmarks/{m.name}.py: piece type(s) {sorted(clash)} already exist")
            PIECES.update(extra)


_load_extra_pieces()


def keys() -> tuple[str, ...]:
    return tuple(_all())


def entry(key: str) -> dict:
    return _all()[key]


@lru_cache(maxsize=None)
def height(key: str) -> float:
    """The top of the model (full lod) above base_z, m."""
    return max(PIECES[p["type"]][2](p) for p in entry(key)["parts"])


def footprint_hint(key: str) -> dict:
    e = entry(key)
    lat, lon = e["match"]
    return {"lat": float(lat), "lon": float(lon), "overture_id": e.get("overture_id"), "area_m2": e.get("area_m2"),
            "bearing": e.get("bearing")}


def points() -> list[tuple[str, float, float]]:
    """(key, lat, lon) of every landmark's match point (the mean of its outer ring's vertices, the keys of the other grid lookups)."""
    return [(k, float(e["match"][0]), float(e["match"][1])) for k, e in _all().items()]


def match(lat: float, lon: float, reach_m: float = MATCH_M) -> str | None:
    best, bd = None, reach_m
    kx = 111320.0 * math.cos(math.radians(lat))
    for k, la, lo in points():
        d = math.hypot((lo - lon) * kx, (la - lat) * 111320.0)
        if d < bd:
            best, bd = k, d
    return best


def design(key: str, b: Building) -> Design:
    """The Design of landmark `key` on building b: its model's own; floors and heights only for what reads them
    (the skyline's box, collider boxes)."""
    e = entry(key)
    h = height(key)
    floors = max(1, int(e.get("floors", 1)))
    col = e.get("colors", {}).get("wall", [0.85, 0.83, 0.78])
    tint = (float(col[0]), float(col[1]), float(col[2]))
    fh = h / floors
    return Design(archetype="landmark", seed=float(b.seed), floors=floors, floor_h=fh, ground_h=fh, roof="flat",
                  pitch=0.0, wall=("bne_urbiq_scl_plaster", tint), roof_look=("bne_urbiq_scl_roof_flat", (0.55, 0.55, 0.55)),
                  trim=("bne_urbiq_scl_trim", tint), ground_band="neo_ground", upper_band="neo_upper", front=b.front,
                  landmark=key, extras={"tint": tint, "continuous": False})


def prepared(key: str, ring, design_, lod: str = "full"):
    """(cleaned ring, Frame) of landmark key on ring at lod, or None when the ring is not drawable."""
    e = entry(key)
    lite = lod != "full"
    p = fr_.prepare(ring, float(e.get("simplify", 0.5)) * (2.0 if lite else 1.0),
                    LITE_VERTS if lite else int(e.get("max_verts", 40)))
    if p is None:
        return None
    f = fr_.front_edge(ring, p, design_, e.get("bearing"))
    return p, fr_.Frame(p, f)


def draw(sink, ring, design_, base_z, bottom_z, lod="full") -> None:
    """Draw design_.landmark's model on its footprint ring into sink. An unknown key: the archetype's building."""
    if lod not in LODS:
        raise ValueError(f"lod must be one of {LODS}, not {lod!r}")
    key = design_.landmark
    if key not in _all():
        from urbiq import mesh
        mesh.draw(sink, ring, dataclasses.replace(design_, landmark=None), base_z, bottom_z, lod)
        return
    got = prepared(key, ring, design_, lod)
    if got is None:
        return
    p, frame = got
    e = entry(key)
    ctx = Ctx(sink, lod, base_z, bottom_z, frame, p, e.get("colors", {}))
    for part in e["parts"]:
        kind = part["type"]
        draw_f, coll_f, _ = PIECES[kind]
        if lod == "collision":
            if part.get("collide", kind not in NO_COLLIDE):
                coll_f(ctx, part)
        elif lod == "lite":
            if part.get("lite", kind not in DETAIL_LITE):
                draw_f(ctx, part)
        else:
            draw_f(ctx, part)


__all__ = ["draw", "height", "footprint_hint", "match", "points", "design", "keys", "entry"]
