"""An archetype of packs/scl/archetypes/ applied to one building: every choice is a hash of the building's seed.

A building takes one of its archetype's families (weighted), then one ground band and one top band of it; its
upper floors take the family's upper variants one per floor (floor_variants, applied by the mesher)."""
import hashlib
import struct
from functools import lru_cache
from pathlib import Path

import yaml

from urbiq import atlas, switches
from urbiq.model import RGB, Building, Design

MAX_FLOORS = 75
ARCHETYPES_DIR = atlas.ASSETS / "archetypes"
ARCHETYPES_V1_DIR = atlas.ASSETS / "archetypes_v1"    # the pre-photo archetypes worn with BNE_URBIQ_TEX=v1 (urbiq/switches)
FIELDS = ("label", "floors", "floor_h", "ground_h", "families", "roof", "pitch", "roof_look", "wall", "palette",
          "cornice", "parapet", "balcony", "setback_top", "continuous")
LISTS = ("ground", "upper", "top", "side")          # the band lists of a family
OPTIONAL = ("top", "side")                          # may be null
FAMILY_OVERRIDES = ("palette", "roof", "roof_look", "pitch", "continuous")    # a family may set its own
FAMILY_KEY = "upper"        # the family pick's hash key: layout v1 picked the upper band with it, so an archetype
                            # whose v1 upper list became one family per entry keeps each building's look


def h01(seed: float, *keys: object) -> float:
    """0 <= h < 1, the same on every machine and run."""
    d = hashlib.blake2b(repr((round(float(seed), 12), keys)).encode(), digest_size=8).digest()
    return struct.unpack("<Q", d)[0] / 2.0 ** 64


# ---------------------------------------------------------------------------------------------------- loading

def validate(name: str, a: dict) -> None:
    """Raise ValueError naming the file and the problem when archetype `a` is not a valid layout v2 archetype."""
    where = f"archetypes/{name}.yaml"
    if not isinstance(a, dict):
        raise ValueError(f"{where}: not a mapping")
    old = [k for k in LISTS if k in a]
    if old:
        raise ValueError(f"{where}: {', '.join(old)} at the top level (layout v1): move them into a family under "
                         f"`families:`")
    missing = [k for k in FIELDS if k not in a]
    if missing:
        raise ValueError(f"{where}: missing field(s) {', '.join(missing)}")
    fams = a["families"]
    if not isinstance(fams, list) or not fams:
        raise ValueError(f"{where}: `families` must be a non-empty list")
    names = set()
    for i, f in enumerate(fams):
        fw = f"{where}: family {f.get('name', i) if isinstance(f, dict) else i}"
        if not isinstance(f, dict) or not isinstance(f.get("name"), str) or not f["name"]:
            raise ValueError(f"{where}: family {i} needs a `name`")
        if f["name"] in names:
            raise ValueError(f"{fw}: the name is used twice")
        names.add(f["name"])
        w = f.get("weight")
        if isinstance(w, bool) or not isinstance(w, (int, float)) or not w > 0:
            raise ValueError(f"{fw}: `weight` must be a number > 0, not {w!r}")
        unknown = set(f) - {"name", "weight", *LISTS, *FAMILY_OVERRIDES}
        if unknown:
            raise ValueError(f"{fw}: unknown key(s) {', '.join(sorted(unknown))}")
        for key in LISTS:
            refs = f.get(key)
            if refs is None and key in OPTIONAL:
                continue
            if not isinstance(refs, list) or not refs or not all(isinstance(r, str) for r in refs):
                raise ValueError(f"{fw}: `{key}` must be a non-empty list of band names" +
                                 (" or null" if key in OPTIONAL else ""))
            tiles = [r for r in refs if r.startswith("@")]
            if tiles and len(tiles) != len(refs):
                raise ValueError(f"{fw}: `{key}` mixes a @tile ({tiles[0]}) with bands: use one or the other")
            for r in refs:
                try:
                    atlas.tile(r[1:]) if r.startswith("@") else atlas.band(r)
                except KeyError:
                    kind = "tile material" if r.startswith("@") else "band"
                    raise ValueError(f"{fw}: `{key}` names {r}, which is not a {kind} of packs/scl/sheets/") from None
            if key in ("upper", "side") and not tiles:
                b0 = atlas.band(refs[0])
                for r in refs[1:]:
                    b = atlas.band(r)
                    if (b.bays, b.w_m, b.h_m) != (b0.bays, b0.w_m, b0.h_m):
                        raise ValueError(
                            f"{fw}: `{key}` variants must share bays, w_m and h_m (window columns line up floor to "
                            f"floor): {refs[0]} is {b0.bays} bays x {b0.w_m:g} x {b0.h_m:g} m, {r} is {b.bays} bays "
                            f"x {b.w_m:g} x {b.h_m:g} m")


def load_archetypes(folder: Path = ARCHETYPES_DIR) -> dict:
    """{name: archetype} of every <name>.yaml in folder, sorted by file name, each validated."""
    out = {}
    for path in sorted(Path(folder).glob("*.yaml")):
        a = yaml.safe_load(path.read_text(encoding="utf-8"))
        validate(path.stem, a)
        out[path.stem] = a
    return out


@lru_cache(maxsize=1)
def archetypes() -> dict:
    return load_archetypes()


@lru_cache(maxsize=1)
def archetypes_v1() -> dict:
    """The archetypes as they were before the photo-referenced passes of 2026-11-27 (packs/scl/archetypes_v1/)."""
    return load_archetypes(ARCHETYPES_V1_DIR)


# ---------------------------------------------------------------------------------------------------- picks

def _pick(items: list, seed: float, key: str):
    return items[min(int(h01(seed, key) * len(items)), len(items) - 1)]


def _weighted(pairs: list, seed: float, key: str):
    x = h01(seed, key) * sum(w for _, w in pairs)
    for value, w in pairs:
        x -= w
        if x < 0:
            return value
    return pairs[-1][0]


def family(a: dict, seed: float) -> dict:
    """The family of archetype a that a building of this seed takes (weighted)."""
    return _weighted([(f, float(f["weight"])) for f in a["families"]], seed, FAMILY_KEY)


def floor_variants(seed: float, n: int, floors: int, key: str = "floor", start: int = 1) -> tuple[int, ...]:
    """Which of n variants each floor 0..floors-1 takes: int(h01(seed, key, f) * n), but never the same variant on
    more than 2 consecutive floors (from floor `start` on) when n >= 2: a third is re-picked among the others."""
    out = [0] * max(0, floors)
    if n < 2:
        return tuple(out)
    for f in range(start, floors):
        i = min(int(h01(seed, key, f) * n), n - 1)
        if f - start >= 2 and out[f - 1] == i and out[f - 2] == i:
            others = [j for j in range(n) if j != i]
            i = others[min(int(h01(seed, key, f, "again") * len(others)), len(others) - 1)]
        out[f] = i
    return tuple(out)


def _rgb(v) -> RGB:
    return (float(v[0]), float(v[1]), float(v[2]))


def floors_of(a: dict, b: Building) -> int:
    """The mapped floors, else from the mapped height, else a hashed pick in the archetype's range (biased low)."""
    if b.floors:
        n = int(b.floors)
    elif b.height:
        n = 1 + round((float(b.height) - a["ground_h"]) / a["floor_h"])
    else:
        lo, hi = a["floors"]
        if b.floors_band:                           # (open setup: the neighbourhood's band, cut to the archetype's)
            lo, hi = (max(lo, b.floors_band[0]), min(hi, b.floors_band[1])) if (
                max(lo, b.floors_band[0]) <= min(hi, b.floors_band[1])) else b.floors_band
        n = lo + int((hi - lo + 1) * h01(b.seed, "floors") ** 2)
    return max(1, min(MAX_FLOORS, n))


def make(name: str, b: Building, family_name: str | None = None) -> Design:
    """family_name: the family the classifier chose (rules.yaml `families`); None: the archetype's own weights.
    BNE_URBIQ_TEX=v1 (urbiq.switches): an archetype of archetypes_v1() is drawn as that one (its families, bands and
    palette; its own family weights), keeping the family the current one gives in extras["fw_family"] for the
    front walls, which are not part of the swap."""
    if switches.texture_set() == "v1" and name in archetypes_v1():
        d = _make(name, archetypes_v1()[name], b, None)
        d.extras["fw_family"] = _make(name, archetypes()[name], b, family_name).family
        return d
    return _make(name, archetypes()[name], b, family_name)


def _make(name: str, a: dict, b: Building, family_name: str | None) -> Design:
    s = b.seed
    floors = floors_of(a, b)
    fam = next((f for f in a["families"] if f["name"] == family_name), None) or family(a, s)
    of = lambda k: fam[k] if k in fam else a[k]         # (the family's own palette, roof ... over the archetype's)
    roof = b.roof_shape if b.roof_shape in ("flat", "gabled", "hipped") else _weighted(of("roof"), s, "roof")
    roof_mat, tints = _pick(of("roof_look"), s, "roof mat")
    if roof == "flat" and roof_mat == "bne_urbiq_scl_roof_tile":      # tiles need a slope
        roof_mat, tints = "bne_urbiq_scl_roof_flat", [[0.52, 0.52, 0.52]]
    tint = b.facade_rgb or _rgb(_pick(of("palette"), s, "wall"))
    uppers = tuple(fam["upper"])
    sides = tuple(fam["side"]) if fam.get("side") else None
    glass = uppers[0].startswith("@")
    return Design(
        archetype=name, seed=s, floors=floors, floor_h=float(a["floor_h"]), ground_h=float(a["ground_h"]),
        roof=roof, pitch=float(of("pitch")) if roof != "flat" else 0.0,
        wall=(a["wall"], (0.75, 0.76, 0.78) if glass else tint),
        roof_look=(roof_mat, _rgb(_pick(tints, s, "roof tint"))),
        trim=("bne_urbiq_scl_trim", tuple(min(1.0, c * 1.06) for c in tint)),
        ground_band=_pick(fam["ground"], s, "ground"), upper_band=uppers[0],
        top_band=_pick(fam["top"], s, "top") if fam.get("top") and floors >= 3 else None,
        side_band=sides[0] if sides else None,
        family=fam["name"], upper_bands=uppers, side_bands=sides,
        front=b.front, cornice=float(a["cornice"]), parapet=float(a["parapet"]) if roof == "flat" else 0.0,
        balcony=float(a["balcony"]),
        setback_top=1 if floors >= 6 and h01(s, "setback") < a["setback_top"] else 0,
        extras={"tint": tint, "continuous": bool(of("continuous"))})
