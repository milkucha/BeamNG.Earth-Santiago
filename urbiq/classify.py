"""Which archetype a building gets: packs/scl/rules.yaml applied to what is known about it."""
import dataclasses
from functools import lru_cache

import numpy as np
import yaml

from urbiq import area, corridor, design, neighbourhood, parks, supermarkets, switches, upkeep
from urbiq.atlas import ASSETS
from urbiq.model import Building, Design


@lru_cache(maxsize=1)
def rules() -> dict:
    r = yaml.safe_load((ASSETS / "rules.yaml").read_text(encoding="utf-8"))
    names = set(design.archetypes())
    for z in r["zones"]:
        for mix in [*z["known"].values(), *(u["pick"] for u in z["unknown"]), *z.get("avenue", {}).values()]:
            if set(mix) - names:
                raise ValueError(f"rules.yaml zone {z['id']}: unknown archetypes {set(mix) - names}")
    for arch, rows in (r.get("families") or {}).items():
        have = {f["name"] for f in design.archetypes()[arch]["families"]} if arch in names else set()
        for row in rows:
            if arch not in names or set(row["pick"]) - have:
                raise ValueError(f"rules.yaml families: {arch}: unknown archetype or family {set(row['pick']) - have}")
    return r


def area_of(ring: np.ndarray) -> float:
    x, y = ring[:, 0], ring[:, 1]
    return abs(float(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))) / 2.0


def zone_rules(zone_type: str, comuna: str | None = None) -> dict:
    """rules.yaml's zone entry for a zone type (urbiq.area's zone `type`); unknown types take `default_zone`. An entry
    with a `comuna:` list (same id, listed before the general one) is that zone type's mix in those comunas."""
    zs = rules()["zones"]
    for want in (zone_type, rules()["default_zone"]):
        for z in zs:
            if z["id"] == want and (comuna in z["comuna"] if "comuna" in z else False):
                return z
        for z in zs:
            if z["id"] == want and "comuna" not in z:
                return z
    raise KeyError(zone_type)


def zone_of(lat: float, lon: float) -> tuple[dict, dict]:
    """(rules.yaml zone entry, the zone polygon's properties {id, type, comuna}) at a point; outside every zone
    polygon: `default_zone` and {}."""
    z = area.zone_at(lat, lon, open_=switches.open_data()) or {}
    return zone_rules(z.get("type") or rules()["default_zone"], z.get("comuna")), z


def _tier(floors: int) -> str:
    for name, (lo, hi) in rules()["tiers"].items():
        if lo <= floors <= hi:
            return name
    return "tower"


def _floors_known(b: Building) -> int | None:
    if b.floors:
        return int(b.floors)
    if b.height:
        return max(1, round(float(b.height) / 3.0))
    return None


def _matches(when: dict, b: Building, floors: int | None, area: float, zone: str | None = None,
             comuna: str | None = None) -> bool:
    if "zone" in when and zone not in when["zone"]:
        return False
    if "not_zone" in when and zone in when["not_zone"]:
        return False
    if "comuna" in when and comuna not in when["comuna"]:
        return False
    if "cls" in when and b.cls not in when["cls"]:
        return False
    if "min_floors" in when and (floors is None or floors < when["min_floors"]):
        return False
    if "max_floors" in when and (floors is None or floors > when["max_floors"]):
        return False
    if "min_area" in when and area < when["min_area"]:
        return False
    if "year" in when and (b.year is None or not when["year"][0] <= b.year < when["year"][1]):
        return False
    if "material" in when and b.material not in when["material"]:
        return False
    if "use" in when and b.use not in when["use"]:
        return False
    if "max_area" in when and area > when["max_area"]:
        return False
    if "name" in when and not any(k in b.name.lower() for k in when["name"]):
        return False
    return True


def archetype_of(b: Building, z: dict, offset: float | None, heritage: str | None,
                 comuna: str | None = None, nb: dict | None = None, trace: dict | None = None) -> str | None:
    """The archetype's name, or None: not ours (the stock generator draws it). z: rules.yaml's zone entry,
    offset: metres from the corridor's axis (None off the corridor: no avenue), comuna: of the zone polygon.
    trace: an optional dict that gets which step decided it: `step` (skip | small | supermarket | park | global |
    heritage | zone | unknown), `global` (the rule's index), `tier`, and `declared` (the zone's mix for this building,
    after the neighbourhood's weights: what the pick would have been had no rule above the zone taken it)."""
    r = rules()
    t = trace if trace is not None else {}
    if b.cls in r["skip_classes"] or any(k in b.name.lower() for k in r["skip_names"]):
        t["step"] = "skip"
        return None
    floors, area = _floors_known(b), area_of(b.ring)
    if area < r["min_area"]:
        t["step"] = "small"
        return None
    sm = supermarkets.at(b.lat, b.lon)             # Liber / Jambo stores (pipeline/supermarkets.py); an express shop
    if sm and sm["format"] in supermarkets.ARCHETYPE:   # keeps the archetype the rules give and only its ground band changes
        t["step"] = "supermarket"
        return supermarkets.ARCHETYPE[sm["format"]]
    pk = r["park"]
    if (not b.cls and not b.name and area <= pk["max_area"] and (floors or 1) <= pk["max_floors"]
            and parks.at(b.lat, b.lon, pk["max_cover"])):
        t["step"] = "park"
        return None
    mix = None
    for i, g in enumerate(r["global"]):
        if _matches(g["when"], b, floors, area, z["id"], comuna):
            mix, t["step"], t["global"] = g["pick"], "global", i
            break

    def zone_mix() -> tuple[dict, str]:
        if floors is None:
            return next(u["pick"] for u in z["unknown"] if area <= u.get("max_area", float("inf"))), "unknown"
        tier = t["tier"] = _tier(floors)
        on_avenue = offset is not None and abs(offset) <= r["avenue_m"]
        return (z.get("avenue", {}).get(tier) if on_avenue else None) or z["known"][tier], "zone"

    if mix is None or trace is not None:                   # (the zone's own mix is only worked out when needed)
        zmix, zstep = zone_mix()
        if nb is not None:
            zmix = neighbourhood.weigh(zmix, nb)
        t["declared"] = zmix
        if mix is None:
            her = r["heritage"]
            if heritage and (floors or 1) <= her["max_floors"] and z["id"] in her.get("zones", (z["id"],)):
                mix, t["step"] = her["pick"], "heritage"
            else:
                mix, t["step"] = zmix, zstep
                nb = None                                  # (already weighed)
    if nb is not None:                                     # (open setup: the neighbourhood's era, materials, floors)
        mix = neighbourhood.weigh(mix, nb)
    return design._weighted(sorted(mix.items()), b.seed, "archetype")


def sourced(cls: str, facade_material: str | None) -> tuple[str, str]:
    """(use, material) in the rules' words for a footprint, from what the engine is given at run time: the class
    (the building tag of OSM and Overture) and the facade material, through rules.yaml `vocab:`. The same two
    columns the source plug-ins merge (pipeline/sources: `use`, `material`) for the sources BeamNG.Earth reads itself
    (sources.yaml `upstream:`); amenity and shop tags are not in what the server hands over. Open setup only: else
    ("", "") and no `use` or `material` rule can fire."""
    if not switches.open_data():
        return "", ""
    v = rules()["vocab"]

    def word(kind: str, raw: str | None) -> str:
        return next((k for k, vals in v[kind].items() if (raw or "").lower().strip() in vals), "")
    return word("use", cls), word("material", facade_material)


def family_of(name: str, b: Building, zone: str, comuna: str | None = None) -> str | None:
    """The family rules.yaml `families` gives this building (first matching row, a hashed pick of its mix), or
    None: the archetype's own weights. zone: the rules.yaml zone id."""
    sm = supermarkets.at(b.lat, b.lon)
    if sm and name in supermarkets.ARCHETYPE.values():      # Lider / Jumbo stores wear the wordmark, others a blank fascia
        return "own" if sm["chain"] in ("lider", "jumbo") else "chain"
    floors, area = _floors_known(b), area_of(b.ring)
    for row in (rules().get("families") or {}).get(name, ()):
        if _matches(row.get("when") or {}, b, floors, area, zone, comuna):
            return design._weighted(sorted(row["pick"].items()), b.seed, "family")
    return None


def inferred_year(seed: float, era) -> int | None:
    """A year of the zone's or neighbourhood's era range [from, to], a hash of the seed (None: no era)."""
    return era[0] + int((era[1] - era[0] + 1) * design.h01(seed, "year")) if era else None


def classify(b: Building, landmark: str | None = None, trace: dict | None = None) -> Design | None:
    """The building's Design, or None: outside the area (urbiq.area) or not ours. landmark: a key of landmarks.yaml,
    its own model (the archetype then only gives the collision box its size). trace: an optional dict that gets which
    step decided the type (archetype_of's, plus `step` outside | landmark, `zone` the index of the rules.yaml zone
    entry, `zone_id`, `comuna`, `nb` the neighbourhood's id, `fallback` True when no zone polygon held the point)."""
    if not area.in_area(b.lat, b.lon):
        if trace is not None:
            trace["step"] = "outside"
        return None
    if landmark:
        if trace is not None:
            trace["step"] = "landmark"
        d = design.make("modern_continuous", b)
        d.landmark = landmark
        return d
    c = corridor.load()
    z, zp = zone_of(b.lat, b.lon)
    at = c.locate(b.lat, b.lon) if z.get("avenue") else None
    open_ = switches.open_data()
    nb = zp if open_ and zp.get("neighbourhood") else None
    if open_:                                               # (open setup: a year drawn from the era, a floors band)
        b = dataclasses.replace(b, year=b.year or inferred_year(b.seed, (nb or {}).get("era") or z.get("era")),
                                floors_band=neighbourhood.floors_band(nb))
    if trace is not None:
        trace.update(zone=next(i for i, e in enumerate(rules()["zones"]) if e is z), zone_id=z["id"],
                     comuna=zp.get("comuna"), nb=zp.get("id") if nb else None, fallback=not zp)
    name = archetype_of(b, z, at[1] if at else None, c.heritage_at(b.lat, b.lon), zp.get("comuna"), nb=nb, trace=trace)
    if not name:
        return None
    sm = supermarkets.at(b.lat, b.lon)
    if sm and name in supermarkets.ARCHETYPE.values():
        b = dataclasses.replace(b, floors=1, height=None)   # one storey: the band is the whole wall
    d = design.make(name, b, family_of(name, b, z["id"], zp.get("comuna")))
    if open_:                                               # (open setup: kept buildings wear the clean twins)
        d = upkeep.apply(d, zp.get("comuna"), z["id"], rules()["upkeep"])
    if sm and sm["format"] == "express" and d.ground_h >= 2.9:
        d.ground_band = supermarkets.EXPRESS_BAND
    if sm and d.family == "chain" and name in supermarkets.FASCIA:      # another chain's box: its own board on the fascia
        d.extras["fascia"] = {"store": sm["chain"], **supermarkets.FASCIA[name]}
    return d
