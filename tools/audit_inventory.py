"""Inventory of every model and texture: out/audit/audit.json + out/audit/thumbs/<id>.jpg (no renders, existing images).

    .venv\\Scripts\\python.exe tools/audit_inventory.py
Builds out/designs_audit.json once (about minutes).
"""
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import shapely
import yaml
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
from urbiq import area, atlas, design  # noqa: E402

A = ROOT / "packs" / "scl"
OUT = ROOT / "out" / "audit"
TH = OUT / "thumbs"
OUT.mkdir(parents=True, exist_ok=True)
TH.mkdir(exist_ok=True)
for old in TH.glob("*.jpg"):
    old.unlink()

COMUNAS = list(yaml.safe_load((A / "area.yaml").read_text(encoding="utf-8"))["comunas"])
_cf = json.loads((ROOT / "data/area/zones/comunas.geojson").read_text(encoding="utf-8"))["features"]
CGEOM = [(f["properties"]["name"], shapely.geometry.shape(f["geometry"])) for f in _cf]
CTREE = shapely.STRtree([g for _, g in CGEOM])
for _, g in CGEOM:
    shapely.prepare(g)


def comuna_of(lon, lat):
    """Per point arrays -> list of comuna names (None outside the area)."""
    out = [None] * len(lon)
    ip, ig = CTREE.query(shapely.points(lon, lat), predicate="intersects")
    for i, j in zip(ip.tolist(), ig.tolist()):
        out[i] = out[i] or CGEOM[j][0]
    return out


def per_comuna(lon, lat):
    return Counter(c for c in comuna_of(np.asarray(lon, float), np.asarray(lat, float)) if c)


IMG = {".png", ".jpg", ".jpeg"}
SKIP = ("/tex/", "/textures", "/objs/", "/scenes/", "/tex_half", "/tex_q", "/textures_q")


def images(*dirs):
    out = []
    for d in dirs:
        for p in sorted((ROOT / d).rglob("*")) if (ROOT / d).exists() else []:
            if p.suffix.lower() in IMG and not any(s in p.as_posix() for s in SKIP):
                out.append(p)
    return out


def thumb(src, id_, crop=None):
    if src is None:
        return None
    try:
        im = Image.open(src)
        im.load()
        if crop:
            im = im.crop(crop)
        if im.mode in ("RGBA", "LA", "P"):
            im = im.convert("RGBA")
            bg = Image.new("RGB", im.size, (128, 128, 128))
            bg.paste(im, mask=im.split()[-1])
            im = bg
        im = im.convert("RGB")
        im.thumbnail((360, 360))
        im.save(TH / f"{id_}.jpg", "JPEG", quality=78)
        return f"thumbs/{id_}.jpg"
    except Exception as e:  # noqa: BLE001
        print("thumb failed", src, e)
        return None


def pick(pool, key, prefs, exact=False):
    """First image of pool whose stem holds key, by the order of the words in prefs."""
    key = key.lower()
    c = [p for p in pool if (re.fullmatch(rf"(.*[_]|){re.escape(key)}([_\d].*|)", p.stem.lower()) if exact
                             else key in p.stem.lower())]
    for w in prefs:
        for p in c:
            if w in p.stem.lower():
                return p
    return c[0] if c else None


def pct(c):
    n = sum(c.values()) or 1
    return {k: max(1, round(100 * v / n)) for k, v in c.items() if v}


recs = []


def add(id_, name, category, source, materials=(), comunas=(), count=None, th=None, notes="", **extra):
    comunas = [c for c in comunas if c != "(outside comunas)"]
    r = dict(id=id_, name=name, category=category, source=source, materials=sorted(set(materials)),
             comunas=list(comunas), count=count, thumb=th, notes=notes)
    r.update(extra)
    recs.append(r)
    return r


BANDS = atlas._bands()
SHEETS = atlas.sheets()
MATS = set(atlas.materials())


def mats_in(text):
    t = set(re.findall(r"[A-Za-z0-9_]+", text))
    m = {BANDS[b].material for b in t if b in BANDS} | (t & MATS)
    return m


# ---------------------------------------------------------------- designs (classify every footprint)
cache = ROOT / "out" / "designs_audit.json"   # (outside out/audit: it is 50 MB)
if not cache.exists():
    from area_equiv import designs
    cache.write_text(json.dumps(designs(str(ROOT / "data/area/buildings/buildings.parquet"))), encoding="utf-8")
D = json.loads(cache.read_text(encoding="utf-8"))
ids = list(D)
dl = np.array([[v[3], v[2]] for v in D.values()])
dcom = comuna_of(dl[:, 0], dl[:, 1])
by_arch, by_fam, none_c = defaultdict(Counter), defaultdict(Counter), Counter()
tot_c = Counter()
for v, c in zip(D.values(), dcom):
    c = c or "(outside comunas)"
    tot_c[c] += 1
    if v[0] is None:
        none_c[c] += 1
    else:
        by_arch[v[0]][c] += 1
        by_fam[(v[0], v[1])][c] += 1
cls_tot = Counter()
for c in tot_c:
    cls_tot[c] = tot_c[c] - none_c[c]


def shares(cnt):
    """whole-percent share of the comuna's classified buildings"""
    return {c: max(1, round(100 * n / cls_tot[c])) for c, n in cnt.items() if n and cls_tot[c]}


# ---------------------------------------------------------------- 1 archetypes + families
ARCH = design.archetypes()
SUPER = {"jambo", "liber"}
pool = images("docs/progress/03-textures-script-only", "docs/progress/04-3d-renders-textures-A",
              "docs/progress/18-new-archetypes", "out/new-archetypes", "out/tex_apt", "out/tex_low", "out/tex_old",
              "out/renders", "out/parish-church", "docs/progress/tex-low")
PREF = ["street", "aerial", "elev_", "preview_", "family", "families", "before_after", "s_"]
ALIAS = {"casa_50s": "casa", "poblacion_house": "pob", "strip_commercial": "strip", "torre_residencial": "torre"}
arch_thumb = {}
for a, spec in ARCH.items():
    if a in SUPER:
        continue
    src = pick([p for p in pool if "renders/landmarks" not in p.as_posix()], a, ["elev_", "street_", "preview_", "street", "aerial"], exact=True)
    if src is None and a in ALIAS:
        src = pick(pool, ALIAS[a], ["s_"])
    if src is None and a == "parish_church":
        src = ROOT / "out/parish-church/soft_street0.png"
    arch_thumb[a] = src
    spec_txt = yaml.safe_dump(spec, allow_unicode=True)
    m = mats_in(spec_txt)
    n = sum(by_arch[a].values())
    sh = shares(by_arch[a])
    add(f"arch_{a}", spec.get("label", a), "building type", "custom", m, sorted(sh), n,
        thumb(src, f"arch_{a}"), f"{spec.get('label', '')}; floors {spec.get('floors')}", share=sh)
    for fam in spec.get("families", []):
        fn = fam["name"]
        fc = by_fam.get((a, fn), Counter())
        fs = shares(fc)
        fm = mats_in(yaml.safe_dump(fam)) | {spec.get("wall")}
        add(f"fam_{a}_{fn}", f"{a} / {fn}", "building family", "custom", [x for x in fm if x in MATS], sorted(fs),
            sum(fc.values()), arch_thumb_id := thumb(src, f"fam_{a}_{fn}") if src else None,
            f"family of {a} (weight {fam.get('weight')}); share is of all classified buildings in the comuna", share=fs)
unk = [(a, n) for a, n in ((a, sum(c.values())) for a, c in by_arch.items()) if a not in ARCH]

# ---------------------------------------------------------------- 2 stock buildings
rules = yaml.safe_load((A / "rules.yaml").read_text(encoding="utf-8"))
nc = {c: n for c, n in none_c.items()}
add("stock_buildings", "BeamNG.Earth stock buildings", "building type", "stock", [], sorted(nc),
    sum(none_c.values()), None,
    f"Footprints left to upstream: min_area < {rules['min_area']} m2; skip_classes {rules['skip_classes']}; "
    f"skip_names {rules['skip_names']}; adapt() also leaves steeple, deck, ship, portal, tank and min_height > 0.5 m "
    "to upstream. Count = footprints classified None (share = % of all footprints in the comuna).",
    share={c: max(1, round(100 * n / tot_c[c])) for c, n in nc.items() if n and tot_c[c]},
    by_comuna=dict(nc))

# ---------------------------------------------------------------- 3 landmarks and malls
lpool = images("out/renders/landmarks", "out/landmarks_a", "out/landmarks_b", "out/landmarks_c", "out/landmarks_d",
               "out/landmarks_a/renders", "out/lm_east", "out/lm_mid", "out/lm_west", "out/malls/renders",
               "docs/progress/05-landmarks", "docs/progress/08-landmarks-east", "docs/progress/08-landmarks-mid",
               "docs/progress/08-lm-west", "docs/progress/15-landmarks-a", "docs/progress/16-landmarks-b",
               "docs/progress/17-landmarks-c", "docs/progress/19-landmarks-d", "docs/progress/20-malls")
MALL_ALIAS = {"alto_las_condes": "alto_las_condes", "apumanque": "apumanque", "arauco_estacion": "arauco_estacion",
              "florida_center": "florida", "mall_del_centro": "centro", "parque_arauco": "parque_arauco",
              "paseo_quilin": "quilin", "plaza_alameda": "alameda", "plaza_egana": "egana",
              "plaza_los_dominicos": "los_dominicos", "plaza_tobalaba": "tobalaba", "plaza_vespucio": "vespucio",
              "portal_la_reina": "la_reina", "costanera_mall": "costanera_mall"}


def lm_thumb(key):
    cand = [p for p in lpool if re.fullmatch(rf"{re.escape(key)}_(street|aerial)\d*", p.stem.lower())]
    al = MALL_ALIAS.get(key)
    if al:
        cand += [p for p in lpool if re.fullmatch(rf"{re.escape(al)}_(street|aerial)", p.stem.lower())]
    cand += [p for p in lpool if re.fullmatch(rf"(compare_)?{re.escape(key)}", p.stem.lower())]
    for w in ("street", "aerial", ""):
        for p in cand:
            if w in p.stem.lower():
                return p
    return None


def centre(doc):
    if doc.get("match"):
        return doc["match"][1], doc["match"][0]
    for k in ("outline", "ring", "rings", "polygon"):
        if doc.get(k):
            pts = np.asarray(doc[k], float).reshape(-1, 2)
            return float(pts[:, 1].mean()), float(pts[:, 0].mean())  # assumes [lat, lon] like match
    return None


lm_missing = []
for f in sorted((A / "landmarks").glob("*.yaml")):
    key = f.stem
    txt = f.read_text(encoding="utf-8")
    doc = yaml.safe_load(txt)
    c = centre(doc)
    com = None
    if c:
        com = comuna_of(np.array([c[0]]), np.array([c[1]]))[0]
    else:
        lm_missing.append(key)
    mall = "mall" in str(doc.get("name", "")).lower() or "ml_" in txt
    note = f"{doc.get('name', key)}"
    if com is None:
        note += "; OUTSIDE the 14 comunas" if c else "; no match point or outline in the file"
    add(f"lm_{key}", doc.get("name", key), "mall" if mall else "landmark", "custom", mats_in(txt),
        [com] if com else [], 1, thumb(lm_thumb(key) or next((t for t in (lm_thumb(key.rsplit("_", i)[0]) for i in (1, 2) if key.count("_") >= i) if t), None),
              f"lm_{key}"), note + ("" if lm_thumb(key) else "; thumbnail may be the parent landmark's view"))

# ---------------------------------------------------------------- supermarkets
sm = json.loads((A / "supermarkets.json").read_text(encoding="utf-8"))["stores"]
spool = images("docs/progress/14-supermarkets", "out/supermarkets/renders")
fm = Counter((s["brand"], s["format"]) for s in sm)
SMT = {("liber", "box"): "liber_front", ("liber", "express"): "express", ("jambo", "big"): "jambo_front"}
for (b, fmt), n in sorted(fm.items()):
    cc = Counter(s["comuna"] for s in sm if (s["brand"], s["format"]) == (b, fmt))
    src = pick(spool, SMT.get((b, fmt), b), ["front", "grid", ""])
    add(f"super_{b}_{fmt}", f"{b.capitalize()} ({fmt})", "supermarket", "custom", mats_in(yaml.safe_dump(ARCH[b])) | {"bne_urbiq_scl_super"},
        sorted(cc), n, thumb(src, f"super_{b}_{fmt}"),
        "invented supermarket types standing in for real chains (Lider, Jumbo, Tottus, ...)", by_comuna=dict(cc))

# ---------------------------------------------------------------- 4 street furniture
kit = yaml.safe_load((A / "space_kit/kit.yaml").read_text(encoding="utf-8"))["groups"]
alias = yaml.safe_load((A / "space/kit_aliases.yaml").read_text(encoding="utf-8"))["groups"]
KP = json.loads((A / "space/kit.json").read_text(encoding="utf-8"))["points"]
kg = defaultdict(list)
for p in KP:
    kg[p[0]].append((p[1], p[2]))
kgc = {g: per_comuna([x for x, _ in v], [y for _, y in v]) for g, v in kg.items()}
order = list(kit)
grid = (2560, 1590)
shape_group = defaultdict(list)
for g, lst in alias.items():
    for s in lst:
        shape_group[s].append(g)
for i, s in enumerate(k for k in order if not k.startswith("scl_tree")):
    gs = sorted(set(shape_group.get(s, [s] if s in kg else [])))
    cc = Counter()
    for g in gs:
        share = 1 / max(1, len(alias.get(g, [s])))
        for c, n in kgc.get(g, {}).items():
            cc[c] += n * share
    n = round(sum(len(kg[g]) / max(1, len(alias.get(g, [s]))) for g in gs)) if gs else None
    note = f"height {kit[s]['height_m']} m; " + (
        f"placed from kit points of group {', '.join(gs)} (a hash picks among the group's shapes, so count is the even split)"
        if gs else "no kit points: placed by other code (railings along park edges, bollards by spacing) or not placed")
    if s in ("scl_bench_park", "scl_bench_stone"):
        note += "; replaces upstream's stock benches where mapped (REPLACE)"
    if s == "scl_lamp_farol":
        note += "; stand-in for mapped streetlights, upstream's lamp lenses are dimmed (SCL_LENS)"
    cx, cy = (i % 5) * 512, (i // 5) * 530
    add(f"kit_{s}", s.replace("scl_", "").replace("_", " "), "street furniture", "custom", ["bne_urbiq_scl_metal"],
        sorted(c for c, v in cc.items() if round(v)), n,
        thumb(ROOT / "docs/progress/09-space-kit/kit_renders.png", f"kit_{s}", (cx, cy + 14, cx + 512, cy + 530)), note)
add("kit_stock_props", "Upstream stock props (bin, polelamp, hydrant, other streetlights)", "street furniture", "stock", [], [],
    None, None, "adapter/space.py STOCK_H: bin, polelamp, hydrant, streetlight stay upstream's; kit.json maps only "
    "bench, streetlight, monuments, fountains, statues. Benches/streetlights aliased to ours always (no fallback seen in code).")

# ---------------------------------------------------------------- 5 trees
tr = yaml.safe_load((A / "space/trees.yaml").read_text(encoding="utf-8"))
TP = json.loads((A / "space/trees.json").read_text(encoding="utf-8"))["points"]
TC = json.loads((A / "space/trees_class.json").read_text(encoding="utf-8"))["classes"]
CLS = {"plane": "scl_plane", "palm": "palm", "pine": "pine_west", "cypress": "scl_cypress",
       "eucalyptus": "eucalyptus", "other_broadleaf": "deciduous"}
tg = defaultdict(list)
for p, c in zip(TP, TC):
    t = (p[3] or "").split(" ")[0]
    tg[tr["taxa"].get(t) or CLS.get(c, "deciduous")].append((p[0], p[1]))
tcc = {g: per_comuna([x for x, _ in v], [y for _, y in v]) for g, v in tg.items()}
tpool = images("docs/progress/11-trees", "out/trees", "out/trees2")
CUSTOM = {"scl_plane": "street_plane", "scl_jacaranda": "street_jacaranda"}
for g in ["scl_plane", "scl_jacaranda", "scl_cypress", "deciduous", "palm", "pine_west", "eucalyptus", "poplar"]:
    mixes = {z: m[g] for z, m in tr["mix"].items() if g in m}
    cus = g in CUSTOM
    src = pick(tpool, CUSTOM[g], ["v2", ""]) if cus else None
    vs = [v[1] for v in tr["groups"].get(g, [])]
    add(f"tree_{g}", g, "tree", "custom" if cus else "stock", ["bark_plane", "leaf_plane"] if g == "scl_plane" else
        ["bark_jacaranda", "leaf_jacaranda", "bloom_jacaranda"] if cus else [],
        sorted(tcc.get(g, {})), len(tg.get(g, [])), thumb(src, f"tree_{g}"),
        f"zone mix shares {mixes}" + (f"; variants {vs} m" if vs else "; BeamNG stock model (other level)")
        + "; count = mapped trees of the group in all 14 comunas, but the mix applies in the corridor only",
        mix=mixes)

# ---------------------------------------------------------------- 6 ground and paving
pav = json.loads((A / "space/paving.json").read_text(encoding="utf-8"))["areas"]
gp = images("out/paving", "docs/progress/09-public-space")
pc = defaultdict(list)


def _gj(name):
    return [shapely.geometry.shape(f["geometry"]).representative_point() for f in
            json.loads((A / "space" / name).read_text(encoding="utf-8"))["features"]]


for mat, name in (("adoquin", "plazas.geojson"), ("paseo", "pedestrian_streets.geojson"), ("maicillo", "paths.geojson")):
    pc[mat] = [(q.x, q.y) for q in _gj(name)]
for mat in sorted(m for m in MATS if "paving" in m):
    nm = mat.split("_")[-1]
    pts = pc.get(nm, [])
    cc = per_comuna([q[0] for q in pts], [q[1] for q in pts]) if pts else Counter()
    add(f"ground_{nm}", f"Paving {nm}", "paving / ground", "custom", [mat], sorted(cc), len(pts) or None,
        thumb(pick(gp, f"tiled_{nm}", [""]), f"ground_{nm}"),
        "paving mesh 4 cm over the ground (adapter/space.py); count = plazas (adoquin), pedestrian streets (paseo), "
        "park paths (maicillo); tactil: tile only, no area data")
lw = json.loads((A / "space/lawns.geojson").read_text(encoding="utf-8"))["features"]
lc = per_comuna([shapely.geometry.shape(f["geometry"]).centroid.x for f in lw], [shapely.geometry.shape(f["geometry"]).centroid.y for f in lw])
add("ground_lawn", "Lawn paint (parks, gardens, Alameda median)", "paving / ground", "stock", [], sorted(lc), len(lw),
    thumb(pick(images("docs/progress/09-public-space"), "lawn", [""]), "ground_lawn"),
    "paints upstream's stock LAWN terrain layer; not a texture of ours")
for k, nm, srcn in (("fw", "Front walls", "front"), ("rejas", "Rejas (iron fences)", "rejas")):
    fp = images("docs/progress/13-frontwalls")
    src = pick(fp, "rejas" if k == "rejas" else "nunoa_front", [""])
    add(f"ground_{k}", nm, "paving / ground", "custom", ["bne_urbiq_scl_rejas"] if k == "rejas" else ["bne_urbiq_scl_low_d", "bne_urbiq_scl_rejas"],
        [], None, thumb(src, f"ground_{k}"),
        "walls/rejas before low houses (urbiq/frontwall.py, frontwalls.yaml); count per comuna not recorded in data, "
        "shares depend on archetype and zone (west, providencia, las_condes)")

# ---------------------------------------------------------------- 7 textures, 8 signs
use = defaultdict(set)
for r in recs:
    for m in r["materials"]:
        use[m].add(r["id"])
tex = ROOT / "out/textures"
for m in atlas.materials():
    sh = SHEETS[m]
    night = [p.name for p in sorted(tex.glob(f"{m}*.emissive.png"))]
    cat = "texture sheet" if sh.get("kind") == "bands" else "texture tile"
    users = sorted(use.get(m, []))
    add(f"tex_{m}", m, cat, "custom", [m], [], None, thumb(tex / f"{m}.color.png", f"tex_{m}"),
        f"{'bands: ' + str(len(sh['bands'])) if cat == 'texture sheet' else 'tile ' + str(sh.get('m')) + ' m'}; "
        f"night maps: {len(night)} ({'yes' if night else 'no'}); opacity: {'yes' if m in ('bne_urbiq_scl_signs', 'bne_urbiq_scl_rejas') else 'no'}; "
        f"used by {len(users)} items",
        night_maps=bool(night), opacity=m in ("bne_urbiq_scl_signs", "bne_urbiq_scl_rejas"), used_by=users)
kitm = A / "space_kit"
for f in sorted(kitm.glob("*.color.png")):
    add(f"tex_{f.name[:-10]}", f.name[:-10], "texture tile", "custom", [], [], None, thumb(f, f"tex_{f.name[:-10]}"),
        "tree bark / leaf / bloom texture of the custom tree models (packs/scl/space_kit)")
sg = json.loads((A / "signs/signs.json").read_text(encoding="utf-8"))["signs"]
sc = per_comuna([s["lon"] for s in sg], [s["lat"] for s in sg])
add("sign_shop", "Shop-name signs (stroke font)", "sign", "custom", ["bne_urbiq_scl_signs"], sorted(sc), len(sg),
    thumb(ROOT / "out/signs/atlas.png", "sign_shop"), "board + one quad per letter from the glyph atlas bne_urbiq_scl_signs; chains in neutral boards", by_comuna=dict(sc))
bp = ROOT / "docs/progress/14-supermarkets/bands.png"
for b in ("liber", "jambo"):
    add(f"sign_{b}_board", f"{b.capitalize()} fascia board", "sign", "custom", ["bne_urbiq_scl_super"], [], None,
        thumb(bp, f"sign_{b}_board"), f"wordmark band {b}_front of bne_urbiq_scl_super (invented brand; other chains use *_front_plain + shop sign)")

# fill used_by on materials listed by later records, and attach back-links
use = defaultdict(set)
for r in recs:
    if not r["id"].startswith("tex_"):
        for m in r["materials"]:
            use[m].add(r["id"])
for r in recs:
    if r["id"].startswith("tex_") and "used_by" in r:
        r["used_by"] = sorted(use.get(r["materials"][0], []))

(OUT / "audit.json").write_text(json.dumps(recs, ensure_ascii=False, indent=1), encoding="utf-8")
cats = Counter(r["category"] for r in recs)
print(len(recs), dict(cats))
print("custom/stock", Counter(r["source"] for r in recs))
print("no thumb:", [r["id"] for r in recs if not r["thumb"]])
print("unknown archetypes in designs:", unk, "| landmarks without point:", lm_missing)
print("outside comunas (footprints):", tot_c.get("(outside comunas)"))
print("size MB", round(sum(p.stat().st_size for p in TH.glob("*")) / 1e6, 2))
