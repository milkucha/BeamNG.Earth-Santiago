r"""Data for the zone editor page (tools/zone_editor.html): what the open setups (simple, complex: BNE_URBIQ_OPEN=on)
read to give a district its archetypes, and what they actually draw.

    .venv\Scripts\python.exe tools/zone_editor.py [--out out/zone_editor/zone_editor_data.json]
        [--parquet <data root>\area\buildings\buildings.parquet]

Reads rules.yaml, zoning.yaml (comuna income), neighbourhoods.yaml, zones_open.json, archetype_traits.yaml,
archetypes/ (and archetypes_v1/) and the texture band code. Open data only. With --parquet (Overture footprints: only id, lat, lon, area, class, name, floors, height and the OSM
start date are read) it also runs the pure classifier on every footprint of
the area and counts the archetype per zone and per rule row ("actual"). Seeds differ from the game's (they hash the
Overture id here, the map feature's seed there), so the counts match the game up to sampling noise.

The page's own logic (weights, export) is in tools/zone_editor.html between LOGIC-BEGIN and LOGIC-END;
tests/test_zone_editor.py runs it with node.
"""
import argparse
import ast
import json
import os
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
ASSETS = ROOT / "packs" / "scl"
BANDS = ROOT / "packs" / "scl" / "code" / "bands"
GRIME_CALLS = {"dirt", "streaks", "flaking", "peeling", "patches", "repaint"}
NO_SOURCE_KEYS = {"use", "material"}        # `when` keys no open source fills: never true in the open setups


def _yaml(name: str):
    return yaml.safe_load((ASSETS / name).read_text(encoding="utf-8"))


def _norm(mix: dict) -> dict:
    s = float(sum(mix.values()))
    return {k: round(v / s, 6) for k, v in mix.items()}


# ---------------------------------------------------------------------------------------------- texture wear

def _band_wear() -> dict:
    """{band function name: (graffiti, grime)} from the band code: does it call graffiti() / a dirt call, directly or
    through a helper of its module (static reading, nothing is drawn)."""
    out = {}
    for path in BANDS.glob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        fns = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}

        def calls(fn, seen):
            got = set()
            for n in ast.walk(fn):
                if isinstance(n, ast.Call):
                    f = n.func
                    name = f.attr if isinstance(f, ast.Attribute) else getattr(f, "id", None)
                    if name:
                        got.add(name)
                        if name in fns and name not in seen:
                            got |= calls(fns[name], seen | {name})
                    for kw in n.keywords:
                        if kw.arg in ("grime", "stain", "grime_bottom", "grime_top") and not (isinstance(kw.value, ast.Constant) and not kw.value.value):
                            got.add("dirt")
            return got

        for name, fn in fns.items():
            if any(isinstance(d, (ast.Name, ast.Call)) and "band" in ast.unparse(d) for d in fn.decorator_list):
                c = calls(fn, {name})
                out[("v1_" if path.stem == "v1_facades" else "") + name] = ("graffiti" in c, bool(c & GRIME_CALLS))
    return out


def _family_wear(f: dict, wear: dict) -> dict:
    """Share of a family's ground bands with graffiti, and of all its bands with grime."""
    gl = f["ground"]
    al = [*gl, *f["upper"], *(f.get("top") or [])]
    w = lambda b, i: wear.get(b, (False, False))[i]
    return {"graffiti": round(sum(w(b, 0) for b in gl) / len(gl), 2), "grime": round(sum(w(b, 1) for b in al) / len(al), 2)}


def _archetype_wear(a: dict, wear: dict) -> dict:
    """Family-weighted mean of _family_wear."""
    fw = [(f["weight"], _family_wear(f, wear)) for f in a["families"]]
    tw = sum(w for w, _ in fw)
    return {k: round(sum(w * x[k] for w, x in fw) / tw, 2) for k in ("graffiti", "grime")}


def archetype_catalogue() -> list[dict]:
    traits, wear = _yaml("archetype_traits.yaml"), _band_wear()
    v1 = {p.stem: yaml.safe_load(p.read_text(encoding="utf-8")) for p in (ASSETS / "archetypes_v1").glob("*.yaml")}
    out = []
    for p in sorted((ASSETS / "archetypes").glob("*.yaml")):
        a = yaml.safe_load(p.read_text(encoding="utf-8"))
        head = []
        for line in p.read_text(encoding="utf-8").splitlines():
            if not line.startswith("#"):
                break
            head.append(line.lstrip("# ").strip())
        t = traits.get(p.stem) or {}
        out.append({"name": p.stem, "label": a["label"], "floors": a["floors"], "era": t.get("era"),
                    "materials": t.get("materials"),
                    "families": [{"name": f["name"], "weight": f["weight"], **_family_wear(f, wear)} for f in a["families"]],
                    "wall": a["wall"].replace("bne_urbiq_scl_", ""), "note": " ".join(head)[:420],
                    "wear": _archetype_wear(a, wear),
                    "wear_v1": _archetype_wear(v1[p.stem], wear) if p.stem in v1 else None})
    return out


# ------------------------------------------------------------------------------------------------ rules, zones

def _rows(z: dict, tiers: dict) -> list[dict]:
    rows = []
    for t, (lo, hi) in tiers.items():
        rows.append({"key": f"known.{t}", "label": f"{lo}-{hi} floors" if hi < 999 else f"{lo}+ floors",
                     "mix": _norm(z["known"][t])})
    for t in tiers:
        if t in (z.get("avenue") or {}):
            rows.append({"key": f"avenue.{t}", "label": f"{t} on the avenue (within 70 m of the axis)",
                         "mix": _norm(z["avenue"][t])})
    prev = 0
    for i, u in enumerate(z["unknown"]):
        hi = u.get("max_area")
        rows.append({"key": f"unknown.{i}", "max_area": hi, "mix": _norm(u["pick"]),
                     "label": (f"no floors mapped, footprint up to {hi} m2" if not prev else
                               f"no floors mapped, footprint {prev}-{hi} m2") if hi else
                     f"no floors mapped, footprint over {prev} m2"})
        prev = hi or prev
    return rows


def _geom(g, nd=4) -> list:
    """[[ring, ...] per polygon] in lon/lat, simplified to about 4 m."""
    g = g.simplify(0.00004)
    polys = [g] if g.geom_type == "Polygon" else list(g.geoms)
    rr = lambda ring: [[round(x, nd), round(y, nd)] for x, y in ring.coords]
    return [[rr(p.exterior), *[rr(h) for h in p.interiors]] for p in polys if not p.is_empty]


def _zone_family_wear(rules: dict, cat: dict, zone_id: str, comuna: str) -> dict:
    """{archetype: {graffiti, grime}} where rules.yaml `families` fixes the family by zone and comuna alone (the first
    row, every row before it also zone / comuna only); the rest keep the archetype's family weights (no entry)."""
    out = {}
    for arch, rws in (rules.get("families") or {}).items():
        for row in rws:
            when = row.get("when") or {}
            if set(when) - {"zone", "comuna"}:
                break
            if zone_id in when.get("zone", [zone_id]) and comuna in when.get("comuna", [comuna]):
                fams = {f["name"]: f for f in cat[arch]["families"]}
                p = _norm(row["pick"])
                out[arch] = {k: round(sum(w * fams[n][k] for n, w in p.items()), 2) for k in ("graffiti", "grime")}
                break
    return out


def build(parquet: str | None = None) -> dict:
    from shapely.geometry import shape
    from shapely.ops import unary_union
    from urbiq import area, classify

    rules = classify.rules()
    entries = [{"i": i, "id": z["id"], "comuna": z.get("comuna"), "rows": _rows(z, rules["tiers"])}
               for i, z in enumerate(rules["zones"])]

    def entry_of(type_, comuna):
        z = classify.zone_rules(type_, comuna)
        return next(i for i, e in enumerate(rules["zones"]) if e is z)

    zones, hulls = [], defaultdict(list)
    nbs = {a["id"]: a for a in _yaml("neighbourhoods.yaml")["areas"]}
    for p, g in area.neighbourhoods():
        a = nbs[p["id"]]
        zones.append({"id": p["id"], "kind": "nb", "name": a["name"], "comuna": p["comuna"], "type": p["type"],
                      "entry": entry_of(p["type"], p["comuna"]), "era": a.get("era"), "floors": a.get("floors"),
                      "materials": a.get("materials"), "use": a.get("use"), "source": a.get("source"),
                      "geom": _geom(g)})
    for f in json.loads((ASSETS / "zones_open.json").read_text(encoding="utf-8"))["features"]:
        p, g = f["properties"], shape(f["geometry"])
        hulls[p["comuna"]].append(g)
        zones.append({"id": p["id"], "kind": "cell", "name": p["id"], "comuna": p["comuna"], "type": p["type"],
                      "entry": entry_of(p["type"], p["comuna"]), "geom": _geom(g)})
    cat = {a["name"]: a for a in archetype_catalogue()}
    for z in zones:
        z["fam_wear"] = _zone_family_wear(rules, cat, z["type"], z["comuna"])
    income = _yaml("zoning.yaml")["open"]["comunas"]
    comunas = []
    for c, gs in sorted(hulls.items()):
        u = unary_union(gs)
        comunas.append({"name": c, "income": income[c]["income"], "era": income[c]["era"], "geom": _geom(u),
                        "label": [round(u.representative_point().x, 4), round(u.representative_point().y, 4)]})
    cond = lambda w: {k: (v if not isinstance(v, (list, tuple)) else list(v)) for k, v in w.items()}
    glob = [{"when": cond(g["when"]), "pick": _norm(g["pick"]), "open": not (set(g["when"]) & NO_SOURCE_KEYS)}
            for g in rules["global"]]
    default = classify.zone_rules(rules["default_zone"], None)
    data = {
        "meta": {"setups": "simple and complex (BNE_URBIQ_OPEN=on)", "actual": None,
                 "default_entry": next(i for i, e in enumerate(rules["zones"]) if e is default)},
        "tiers": rules["tiers"], "avenue_m": rules["avenue_m"], "archetypes": archetype_catalogue(),
        "entries": entries, "zones": zones, "comunas": comunas, "global": glob,
        "heritage": {"max_floors": rules["heritage"]["max_floors"], "zones": rules["heritage"]["zones"],
                     "pick": _norm(rules["heritage"]["pick"])},
        "skip_classes": rules["skip_classes"], "min_area": rules["min_area"],
        "traits": _yaml("archetype_traits.yaml"), "actual": None}
    if parquet:
        data["actual"], data["meta"]["actual"] = actual_shares(parquet)
    return data


# ---------------------------------------------------------------------------------------------------- actual

def _row_of(b, z, offset, heritage, comuna, classify, supermarkets) -> str:
    """The rows.key of the rule that picks b's mix, mirroring classify.archetype_of (checked against it per building)."""
    r = classify.rules()
    if b.cls in r["skip_classes"] or any(k in b.name.lower() for k in r["skip_names"]):
        return "skipped"
    floors, ar = classify._floors_known(b), classify.area_of(b.ring)
    if ar < r["min_area"]:
        return "skipped"
    sm = supermarkets.at(b.lat, b.lon)
    if sm and sm["format"] in supermarkets.ARCHETYPE:
        return "supermarket"
    for i, g in enumerate(r["global"]):
        if classify._matches(g["when"], b, floors, ar, z["id"], comuna):
            return f"global.{i}"
    her = r["heritage"]
    if heritage and (floors or 1) <= her["max_floors"] and z["id"] in her.get("zones", (z["id"],)):
        return "heritage"
    if floors is not None:
        tier = classify._tier(floors)
        if offset is not None and abs(offset) <= r["avenue_m"] and z.get("avenue", {}).get(tier):
            return f"avenue.{tier}"
        return f"known.{tier}"
    return next(f"unknown.{i}" for i, u in enumerate(z["unknown"]) if ar <= u.get("max_area", float("inf")))


def actual_shares(parquet: str) -> tuple[dict, dict]:
    """({zone id: {n, rows: {row key: {n, mix: {archetype: count}}}}}, meta). Open setup."""
    import duckdb
    import numpy as np
    saved = {k: os.environ.get(k) for k in ("BNE_URBIQ_OPEN",)}
    os.environ["BNE_URBIQ_OPEN"] = "on"
    try:
        from urbiq import area, classify, corridor, design, neighbourhood, openheights, supermarkets
        from urbiq.model import Building
        c = corridor.load()
        q = (f"select id, lat, lon, area_m2, class, name, num_floors, height, osm_start_date "
             f"from '{Path(parquet).as_posix()}'")
        out: dict = defaultdict(lambda: defaultdict(lambda: [0, Counter()]))
        bad = n_all = n_out = 0
        for oid, lat, lon, a2, cls, name, nf, h, sd in duckdb.sql(q).fetchall():
            n_all += 1
            if not area.in_area(lat, lon):
                n_out += 1
                continue
            s = float(max(a2, 1.0)) ** 0.5
            m = re.match(r"(\d{4})", sd or "")
            year = int(m[1]) if m and 1500 <= int(m[1]) <= 2100 else None
            b = Building(ring=np.array([[0, 0], [s, 0], [s, s], [0, s]]), lat=lat, lon=lon, seed=design.h01(0.0, oid),
                         cls=(cls or "").lower(), name=name or "", year=year, height=h or None,
                         floors=int(nf or (None if h else openheights.at(lat, lon)) or 0) or None)
            z, zp = classify.zone_of(lat, lon)
            at = c.locate(lat, lon) if z.get("avenue") else None
            off = at[1] if at else None
            her = c.heritage_at(lat, lon)
            nb = zp if zp.get("neighbourhood") else None
            arch = classify.archetype_of(b, z, off, her, zp.get("comuna"), nb=nb)
            row = _row_of(b, z, off, her, zp.get("comuna"), classify, supermarkets)
            if (arch is None) != (row == "skipped"):
                bad += 1
            cell = out[zp.get("id") or "_none"][row]
            cell[0] += 1
            if arch:
                cell[1][arch] += 1
        shares = {zid: {"rows": {rk: {"n": n, "mix": dict(cn)} for rk, (n, cn) in rows.items()}}
                  for zid, rows in out.items()}
        return shares, {"footprints": n_all, "outside_area": n_out, "row_mismatch": bad,
                        "note": "pure classifier on Overture footprints; seeds differ from the game's"}
    finally:
        for k, v in saved.items():
            os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "out" / "zone_editor" / "zone_editor_data.json"))
    ap.add_argument("--parquet")
    a = ap.parse_args()
    data = build(a.parquet)
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"{a.out}: {len(data['zones'])} zones, {len(data['entries'])} rule entries, {len(data['archetypes'])} "
          f"archetypes, actual {'yes' if data['actual'] else 'no'}; {data['meta']['actual']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
