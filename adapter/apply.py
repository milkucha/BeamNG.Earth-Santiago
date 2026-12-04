"""Install the Santiago module into the BeamNG.Earth clone (upstream/). Safe to run again: it restores the files
it patches first.

    .venv\\Scripts\\python.exe adapter/apply.py [--upstream upstream] [--no-textures]

What it does: copies urbiq/ (the engine), packs/scl/ (the Santiago pack) and the adapter files into upstream/server/, patches the hook sites of server/buildings.py and
the rest, and exports the textures and materials into the mod.
Every edit names the exact upstream text it expects once; a newer upstream that moved it fails loudly here.
"""
import argparse
import hashlib
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MOD_ART = "mod/beamng_earth/levels/beamng_earth/art/shapes/beamngEarth"
LUA = "mod/beamng_earth/lua/ge/extensions/beamngEarth/roads.lua"
PY = "server/buildings.py"
SURF, VEG = "server/surface.py", "server/vegetation.py"
TREES = "mod/beamng_earth/lua/ge/extensions/beamngEarth/trees.lua"
SCL_LUA = "mod/beamng_earth/lua/ge/extensions/beamngEarth/santiagoAssets.lua"

STAMP = '''        if santiago.ON and ok[i0:i1].all():
            slat, slon = float(la_all[i0:i1].mean()), float(lo_all[i0:i1].mean())
            if at.get("_scl_landmark") or santiago.in_corridor(slat, slon):
                at = dict(at, _scl_location=(slat, slon), _scl_part=look is not None or mh > .5,
                          _scl_neighbours=int(sh))
'''
PLAN_CALL = "        spec = plan(ring, at, int(sh) if look is None else 0, clat, clon, look, town, dense, west_town, alpine)\n"
# a Santiago landmark (urbiq.landmarks): its own model on its outline, drawn as one building like upstream's
# landmarks just above it: none of its parts, courtyards or ground pieces; by its centre's tile only
SCL_LM = '''            slm = santiago.landmark_of(frame, cx, cy, e, n)
            if slm is not None:
                if not edge:
                    ring = clean_ring(np.stack([e - x0, n - y0], 1))
                    if ring is not None:
                        rings.append(ring)
                        attrs.append(dict(at, _scl_landmark=slm))
                        looks.append(None)
                        mins.append(0.0)
                        if key is not None:
                            seen.add(key)
                continue
'''
HH = '            hh_ = at.get("height")\n'
PASS_SKIP = 'ROAD_PASSAGE_SKIP_ATTRS = ("ship", "ml", "bridge_part", "bridge_masonry", "pier", "portal")\n'
CLEARABLE = ("    return ((spec.min_h or 0.0) <= 0.5 and spec.cls not in ROAD_CLEAR_SKIP_CLS and not spec.deck and not "
             "spec.portal\n            and not spec.ship)\n")
FR_DRAW = ("        if spec.fr_house:\n            import francehouse_mesh\n"
           "            francehouse_mesh.draw(m, spec, gmin, gmax, mat_idx, lite)\n")
FR_COLL = ("        if spec.fr_house:\n            import francehouse_mesh\n"
           "            francehouse_mesh.draw(m, spec, gmin, gmax, _Looks(spec.seed), collision=True)\n")

# (file, the text expected exactly once, its replacement)
INIT = "    rings, attrs, looks, mins = [], [], [], []\n"
# (the landmarks the map has no footprint for: santiago.standalone)
SCL_SA = '''    for _sr, _sa in santiago.standalone(frame, x0, y0, x1, y1, own, min_size):
        rings.append(_sr)
        attrs.append(_sa)
        looks.append(None)
        mins.append(0.0)
'''

EDITS = [
    (PY, INIT, INIT + SCL_SA),
    (PY, "import staging\nimport francehouses\n", "import staging\nimport francehouses\nimport santiago\n"),
    (PY, "SKY_WALL_DAY)\nLOOKS = {", "SKY_WALL_DAY) + santiago.MATERIALS\nLOOKS = {"),
    (PY, '"tank", "street", "slope_dir", "ml", "pp")', '"tank", "street", "slope_dir", "ml", "pp", "scl")'),
    (PY, "    return francehouses.adapt(spec, attrs, lat, lon)\n",
     "    return santiago.adapt(francehouses.adapt(spec, attrs, lat, lon), attrs, lat, lon)\n"),
    (PY, PLAN_CALL, STAMP + PLAN_CALL),
    (PY, HH, SCL_LM + HH),
    # (a landmark is neither split round a mapped road nor dropped as a twin, nor cut back off the carriageways)
    (PY, PASS_SKIP, PASS_SKIP.replace('"portal")', '"portal", "_scl_landmark")')),
    (PY, CLEARABLE, CLEARABLE.replace("not spec.ship)", "not spec.ship\n            and not (spec.scl and spec.scl.landmark))")),
    (PY, FR_DRAW, "        if spec.scl:\n            santiago.draw(m, spec, gmin, gmax, mat_idx, lite)\n"
                  "            continue\n" + FR_DRAW),
    (PY, FR_COLL, "        if spec.scl:\n            santiago.draw(m, spec, gmin, gmax, _Looks(spec.seed), collision=True)\n"
                  "            continue\n" + FR_COLL),
    (LUA, "  '/levels/beamng_earth/art/shapes/beamngEarth/fr_houses/main.materials.json',\n",
     "  '/levels/beamng_earth/art/shapes/beamngEarth/fr_houses/main.materials.json',\n"
     "  '/levels/beamng_earth/art/shapes/beamngEarth/scl/main.materials.json',   -- Santiago buildings (server/santiago.py)\n"),
]


# a Mapocho bridge landmark (packs/scl/code/landmarks/pieces_lx.py) laid onto the road decks through its outline: their rectangle
# and height (santiago.on_bridge); a no-op for every other building
GRING = "        spec.gring = g              # the ground at each corner (door_ground: the door's, not the footprint's highest)\n"
EDITS += [(PY, GRING, GRING + "        if spec.scl and decks:\n            santiago.on_bridge(spec, decks)\n")]


# public space (adapter/space.py, installed as server/sclspace.py): parks and pedestrian streets on the terrain layers,
# the corridor's tree mix, our Forest groups (santiagoAssets.lua, written by write_lua)
FR_LOOP = "for group, asset in pairs(require('beamngEarth/frFenceAssets')) do\n"
# (dev has two tile builders with the same _fit_cliffs line: the one that returns the rows alone is the first; the second
# takes PIVOT. The hook moved from after _sink_rocks to after _fit_cliffs: it only regroups trees, which neither reads.)
FIT = "    it, z = _fit_cliffs(frame, it, e, n, z, elev)\n"
FIT_RET = "    return _tile_rows(it, e, n, z, _vine_tilt(frame, it, e, n, elev), as_json, clat, clon)\n"
PIVOT = "    pivot = round(float(np.median(z)), 2)\n"
MIX = "    import sclspace     # (Santiago's tree mix: adapter/space.py)\n    it = sclspace.trees(it)\n"
EDITS += [
    (SURF, "    idx = paint_plazas(idx, lat, lon, feats_list, us_looks)\n",
     "    import sclspace     # (Santiago's mapped grass and flower beds: adapter/space.py)\n"
     "    idx = sclspace.ground_over(paint_plazas(idx, lat, lon, feats_list, us_looks), lat, lon)\n"),
    (VEG, FIT + FIT_RET, FIT + MIX + FIT_RET),
    (VEG, PIVOT, PIVOT + MIX),
    (VEG, '    import json\n    stem = geo["key"]',
     "    import json\n    import sclspace     # (+ Santiago's tree groups when a row uses one: adapter/space.py)\n"
     # (dev writes vegetation.groups_list(): the local name shadows it in write_tile)
     '    groups_list = lambda: sclspace.veg_groups(rows)\n    stem = geo["key"]'),
    (TREES, FR_LOOP, "local okScl, scl = pcall(require, 'beamngEarth/santiagoAssets')     -- Santiago (adapter/apply.py)\n"
     "for g, v in pairs(okScl and scl.catalog or {}) do M.CATALOG[g] = v end\n"
     "for g, v in pairs(okScl and scl.max_m or {}) do M.GROUP_MAX_M[g] = v; M.ONE_SPELLING[g] = true end\n"
     "for g in pairs(okScl and scl.no_collide or {}) do M.NO_COLLIDE[g] = true end\n" + FR_LOOP),
]
# tier B: the mapped trees the canopy model lacks (in their map cell), the street kit's Forest rows, the paving mesh
BW, ED = "server/blockworker.py", "server/earthd.py"
GEO_CELL = "    items = veg.cell(key)\n    if len(items) == 0:\n        return _no_items(as_json, clat, clon), 0.0\n"
KIT = "import sclspace     # (Santiago's street kit: adapter/space.py)\n"
PAVE = "import sclspace     # (Santiago's paving: adapter/space.py)\n"
BW_ROWS = ("            props.extend(places.tile_rows(frame, box, _s.md, elev, near_roads, country,\n"
           "                                          clearance=clearance[0] if clearance else None))\n")
ED_ROWS = ("                props.extend(places.tile_rows(anchor.frame, box, self.mapdata, elev, near_roads, self.country(anchor),\n"
           "                                              clearance=clearance[0] if clearance else None))\n")
BW_PLAZA = "    if not lift:                    # (detail mode, the road lift over the drawn block: the block draws the squares)\n"
BW_TILE = BW_PLAZA + "        mesh = _with_plazas(mesh, frame, P.box, P.elev, P.origin, getattr(_s, \"surface\", None))\n"
BW_GEO = BW_PLAZA + "        mesh = _with_plazas(mesh, frame, bbox, elev, origin, getattr(_s, \"surface\", None), quad=quad)\n"
ED_PLAZA = '        if self.near_visual != "detail":        # (detail mode: the drawn block paints the squares)\n'
EDITS += [
    (VEG, GEO_CELL, "    import sclspace     # (+ Santiago's mapped trees: adapter/space.py)\n"
     + GEO_CELL.replace("veg.cell(key)", "sclspace.cell(veg, key)")),
    (VEG, "        parts.append(veg.cell(k))\n", "        import sclspace     # (+ Santiago's mapped trees: adapter/space.py)\n"
     "        parts.append(sclspace.cell(veg, k))\n"),
    (BW, BW_ROWS, BW_ROWS + "            " + KIT
     + "            props.extend(sclspace.rows(frame, box, elev, props, md=getattr(_s, \"md\", None)))\n"),
    (ED, ED_ROWS, ED_ROWS + "                " + KIT
     + "                props.extend(sclspace.rows(anchor.frame, box, elev, props, md=self.mapdata))\n"),
    (BW, BW_TILE, "    " + PAVE + "    mesh = sclspace.with_paving(mesh, frame, P.box, P.elev, P.origin, "
     "md=getattr(_s, \"md\", None))\n" + BW_TILE),
    (BW, BW_GEO, "    " + PAVE + "    mesh = sclspace.with_paving(mesh, frame, bbox, elev, origin, quad, "
     "md=getattr(_s, \"md\", None))\n" + BW_GEO),
    (ED, ED_PLAZA, "        " + PAVE + "        mesh = sclspace.with_paving(mesh, anchor.frame, roadsmod.tile_bbox(tx, ty), elev, "
     "(x0, y0, 0.0), md=self.mapdata)\n" + ED_PLAZA),
    (LUA, "  '/levels/beamng_earth/art/shapes/beamngEarth/fr_houses/main.materials.json',\n",
     "  '/levels/beamng_earth/art/shapes/beamngEarth/fr_houses/main.materials.json',\n"
     "  '/levels/beamng_earth/art/shapes/beamngEarth/scl_kit/main.materials.json',   -- Santiago street kit (sclspace.py)\n"),
]

# front walls (urbiq/frontwall.py): doors() measures each Santiago building's road gaps for them, and upstream's own
# inferred front fences give way to them
NEAREST = "        K, DK, QK = fast._ef.nearest_segments(np.ascontiguousarray(MID, np.float64), A, D, L2)\n"
OURS = "(spec.scl and not spec.scl.landmark)"
EDITS += [
    (PY, "        if no_door and not storefront:\n            continue\n        ring = drawn_ring(spec)",
     f"        if no_door and not storefront and not {OURS}:\n            continue\n        ring = drawn_ring(spec)"),
    (PY, NEAREST, NEAREST + f"        if {OURS}:\n"
     "            spec.scl.extras[\"road_gap\"] = santiago.frontwall.edge_gaps(MID, E, QK, DK, SHALF[K], SMINOR[K])\n"
     "            if no_door and not storefront:\n                continue\n"),
    # (then the whole tile's walls at once, so that they follow the block: urbiq/frontwall.link_tile)
    (PY, '                     round(_hash01(spec.seed, "dv"), 3)])\n    return rows\n',
     '                     round(_hash01(spec.seed, "dv"), 3)])\n'
     "    santiago.frontwall.link_tile([(s.scl, drawn_ring(s) + np.array([x0, y0])) for s, _, _ in items\n"
     "                                  if s.scl and not s.scl.landmark], S, SHALF, [r for _, r in others], (x0, y0))\n"
     "    return rows\n"),
    (PY, "        if infer_fences and spec.roof != \"flat\" and not narrow and",
     f"        if infer_fences and spec.roof != \"flat\" and not narrow and not {OURS} and"),
]

# lit windows at night (urbiq/textures/night.py): our window sheets join nightlights.lua's glow and its three maps
NIGHTS = "mod/beamng_earth/lua/ge/extensions/beamngEarth/nightlights.lua"
LATE = "M.LATE = { { 23.25, 2 }, { 3, 3 }, { 6.5, 1 } }\n"
sys.path.insert(0, str(ROOT))
from urbiq.textures import night  # noqa: E402

EDITS += [(NIGHTS, LATE, LATE + night.lua_entries())]

# street lights: the lenses in the area (sclspace.dim_lenses renames them scl_lamplens) light with M.SCL_LIGHT.
# Upstream's M.LIGHT (range 36 m, brightness 8) lit Santiago's streets far too bright (the user's first drive,
# 2026-11-28): the same beam at under a third of its brightness, a little shorter
LANTERN = ("M.LANTERN = { range = 20, inner = 65, outer = 150, brightness = 4.0, color = '1 0.68 0.12 1', drop = 0.12, "
           "tilt = 0 }\n")
SCL_LIGHT = ("M.SCL_LIGHT = { range = 30, inner = 50, outer = 130, brightness = 2.5, color = '1 0.66 0.33 1', "
             "drop = 0.12, tilt = 12 }\n")
# dev has its own per-lens profile table (lamplens_white/yellow -> M.LIGHT_*; row field l[7]): ours is one more entry
LENS_PROFILE = "local LENS_PROFILE = { lamplens_white = 'LIGHT_WHITE', lamplens_yellow = 'LIGHT_YELLOW' }\n"
EDITS += [
    (NIGHTS, LANTERN, LANTERN + SCL_LIGHT),
    (NIGHTS, LENS_PROFILE, LENS_PROFILE.replace(" }\n", ", scl_lamplens = 'SCL_LIGHT' }\n")),
]

# level plazas (sclspace.level): the ground's shaping before the roads' grading (blockworker.ground, earthd's, the
# block's: one function they all call)
YARDS = '''    holder: the worker's state or earthd.Server (its surface and DEM)."""
'''
EDITS += [(BW, YARDS, YARDS + "    import sclspace     # (Santiago's level plazas: adapter/space.py)\n"
           "    z = sclspace.level(getattr(holder, \"dem\", None), z, la, lo)\n")]

# parks, the median and the pedestrian streets (sclspace.ground_under) under the roads' paint: painted after it (in
# paint_lots) they covered the unpaved roads and the paths' paint, which the asphalt test could not tell from the ground
GOLF = "idx = surfacemod.paint_golf(idx, keep[\"lat\"], keep[\"lon\"], lots)   # (golf over it: courses win)\n"
UNDER = ("idx = sclspace.ground_under(surfacemod.paint_golf(idx, keep[\"lat\"], keep[\"lon\"], lots), keep[\"lat\"], "
         "keep[\"lon\"])   # (golf, then Santiago's parks: adapter/space.py)\n")
EDITS += [(BW, " " * 12 + GOLF, " " * 12 + "import sclspace\n" + " " * 12 + UNDER),
          (ED, " " * 16 + GOLF, " " * 16 + "import sclspace\n" + " " * 16 + UNDER)]

# road bridges (adapter/bridges.py, installed as server/sclbridges.py): in the area a Mapocho railing in place of the
# jersey parapets on ordinary decks (the deck itself stays upstream's)
BW_DECK = ("    P.dmesh = roadmeshmod.deck(chunks, (x0, y0, 0.0), _piers, ctx, _beams, ground=cover,\n"
           "                               parapets=parapets, low_parapet_decks=low_parapet_decks, pads=pads)\n")
ED_DECK = ("        dmesh = roadmeshmod.deck(chunks, (x0, y0, 0.0), _piers, ctx, _beams,\n"
           "                                 ground=cover, parapets=parapets,\n"
           "                                 low_parapet_decks=low_parapet_decks, pads=pads)\n")
BRIDGES = "import sclbridges     # (Santiago's bridge railings: adapter/bridges.py)\n"
EDITS += [
    (BW, BW_DECK, "    " + BRIDGES + "    _scl_keep, _scl_rails = sclbridges.split(frame, parapets, chunks, getattr(_s, \"md\", None))\n"
     + BW_DECK.replace("parapets=parapets", "parapets=_scl_keep")
     + "    P.dmesh = sclbridges.dress(P.dmesh, _scl_rails, (x0, y0, 0.0))\n"),
    (ED, ED_DECK, "        " + BRIDGES + "        _scl_keep, _scl_rails = sclbridges.split(anchor.frame, parapets, chunks, self.mapdata)\n"
     + ED_DECK.replace("parapets=parapets", "parapets=_scl_keep")
     + "        dmesh = sclbridges.dress(dmesh, _scl_rails, (x0, y0, 0.0))\n"),
]

# Santiago Metro's viaducts and elevated stations (adapter/metro.py, installed as server/sclmetro.py): merged into the
# road tile's railway mesh, which the game draws and collides with
METRO = "import sclmetro     # (Santiago Metro's viaducts: adapter/metro.py)\n"
BW_RAIL = '    if rail_props:\n        props = (props or []) + rail_props\n    mark("railways")\n'
ED_RAIL = "        if rail_props:\n            props = (props or []) + rail_props\n        bld = None\n"
EDITS += [
    (BW, BW_RAIL, BW_RAIL + "    " + METRO + "    P.rmesh = sclmetro.with_metro(P.rmesh, frame, tx, ty, rground, md=_s.md)\n"),
    (ED, ED_RAIL, ED_RAIL + "        " + METRO + "        rmesh = sclmetro.with_metro(rmesh, anchor.frame, tx, ty, railways.point_ground("
     "anchor.frame, elev, (aid, anchor.lat, anchor.lon)), md=self.mapdata)\n"),
]

# far away (packs, skyline, horizon) a landmark keeps its own lite model instead of a box: tools/far_landmarks_patch.py
sys.path.insert(0, str(ROOT / "tools"))
from far_landmarks_patch import EDITS_FAR  # noqa: E402

EDITS += EDITS_FAR


# comuna entry signs off the carriageways and the area's rivers muddy brown (adapter/space.py town_rows / river_msg)
LUAD = "mod/beamng_earth/lua/ge/extensions/beamngEarth/"
TE, SEA, GUARD = "server/townentry.py", LUAD + "sea.lua", LUAD + "waterguard.lua"
TE_RET = "    return [r for r in rows if x0 <= r[1] < x1 and y0 <= r[2] < y1]\n"
RIVER_SPEEDS = "-- ripple layer speeds (tiles per second)"
RIVER_SET = "  for _, f in ipairs(RIVER_LOOK) do o:setField(f[1], f[2], f[3]) end" + "\n"
RIVER_BROWN = """-- the Mapocho and the area's other rivers (server msg field 5, adapter/space.py): silty, grey-brown, opaque
local RIVER_BROWN = {
  { 'baseColor', 0, '98 84 66 255' }, { 'underwaterColor', 0, '88 74 58 255' }, { 'clarity', 0, '0.02' },
  { 'waterFogDensity', 0, '2.5' }, { 'depthGradientMax', 0, '1' }, { 'fresnelPower', 0, '1' },
}
"""
EDITS += [
    (TE, TE_RET, "    import sclspace     # (Santiago: signs off the carriageways, adapter/space.py)\n"
                 "    rows = sclspace.town_rows(rows, roads, frame)\n" + TE_RET),
    (ED, "[r.to_msg() for r in rivers]", "[__import__('sclspace').river_msg(r, frame) for r in rivers]"),
    (SEA, RIVER_SPEEDS, RIVER_BROWN + RIVER_SPEEDS),
    (SEA, RIVER_SET, RIVER_SET + "  if r.brown then for _, f in ipairs(RIVER_BROWN) do o:setField(f[1], f[2], f[3]) end end\n"),
    (SEA, "nodes = r[4] }", "nodes = r[4], brown = r[5] == 1 }"),
    (SEA, "a.kind ~= b.kind or", "a.kind ~= b.kind or a.brown ~= b.brown or"),
    (GUARD, "flow = r.flow, nodes = { p, q } }", "flow = r.flow, brown = r.brown, nodes = { p, q } }"),
]


def tree_hash(folder: Path) -> str:
    h = hashlib.sha256()
    for p in sorted(folder.rglob("*")):
        if p.is_file() and "__pycache__" not in p.parts and p.suffix not in (".md", ".pyc"):   # (docs: never read at run time)
            h.update(p.relative_to(folder).as_posix().encode())
            h.update(p.read_bytes())
    return h.hexdigest()[:16]


def reset_files(up: Path, files: list[str]) -> None:
    """Put the files we patch back as upstream has them, so a rerun finds its anchors. A git checkout does it; a source
    zip (the player's one-click install) has no .git, so the first run keeps pristine copies in data/upstream-pristine,
    tied to the pinned tag (config.yaml: a fresh upstream folder of the same tag is the same files)."""
    if (up / ".git").exists():
        subprocess.run(["git", "-C", str(up), "checkout", "--", *files], check=True)
        return
    import yaml
    tag = yaml.safe_load((ROOT / "config.yaml").read_text(encoding="utf-8"))["upstream"]["tag"]
    keep = ROOT / "data" / "upstream-pristine"
    stamp = keep / "TAG"
    if stamp.is_file() and stamp.read_text(encoding="utf-8") == tag:
        for rel in files:
            shutil.copyfile(keep / rel, up / rel)
        return
    shutil.rmtree(keep, ignore_errors=True)
    for rel in files:
        (keep / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(up / rel, keep / rel)
    stamp.write_text(tag, encoding="utf-8")


def patch(up: Path) -> None:
    files = sorted({f for f, _, _ in EDITS})
    reset_files(up, files)
    for rel in files:
        path = up / rel
        raw = path.read_bytes().decode("utf-8")
        crlf = "\r\n" in raw                    # (a Windows checkout: match on LF, write back as it was)
        text = raw.replace("\r\n", "\n")
        for f, old, new in EDITS:
            if f != rel:
                continue
            if text.count(old) != 1:
                sys.exit(f"apply: {rel}: expected once, found {text.count(old)} times:\n{old}")
            text = text.replace(old, new)
        path.write_bytes((text.replace("\n", "\r\n") if crlf else text).encode("utf-8"))


def copy_code(up: Path) -> str:
    """The engine to server/urbiq/, the pack to server/packs/scl/ (its tests and façade drawing code are build time:
    left out).
    Returns the hash of both trees: SCL_HASH, a part of upstream's tile cache key."""
    server = up / "server"
    shutil.rmtree(server / "scl", ignore_errors=True)                  # (the install before the split)
    engine, pack = server / "urbiq", server / "packs" / "scl"
    for dest in (engine, pack):
        shutil.rmtree(dest, ignore_errors=True)
    shutil.copytree(ROOT / "urbiq", engine, ignore=shutil.ignore_patterns("__pycache__", "textures"))
    shutil.copytree(ROOT / "packs" / "scl", pack, ignore=shutil.ignore_patterns("__pycache__", "tests", "bands", "local"))
    digest = hashlib.sha256((tree_hash(engine) + tree_hash(pack)).encode()).hexdigest()[:16]
    tables = server / "urbiq_tables"                                   # (the Rust module's tables: native/tables)
    shutil.rmtree(tables, ignore_errors=True)
    shutil.copytree(ROOT / "native" / "tables", tables)
    h = hashlib.sha256(tree_hash(tables).encode())                      # (RUST_HASH: the tables and the built binary,
    for b in sorted(server.glob("urbiq_native.*")):                     # which upstream's code_key does not hash)
        h.update(b.read_bytes())
    src = (ROOT / "adapter" / "santiago.py").read_text(encoding="utf-8")
    for name, value in (("SCL_HASH", digest), ("RUST_HASH", h.hexdigest()[:16])):
        if src.count(f'{name} = "dev"') != 1:
            sys.exit(f"apply: adapter/santiago.py: {name} line not found")
        src = src.replace(f'{name} = "dev"', f'{name} = "{value}"')
    (up / "server" / "santiago.py").write_text(src, encoding="utf-8", newline="\n")
    shutil.copyfile(ROOT / "adapter" / "space.py", up / "server" / "sclspace.py")
    shutil.copyfile(ROOT / "adapter" / "bridges.py", up / "server" / "sclbridges.py")
    shutil.copyfile(ROOT / "adapter" / "metro.py", up / "server" / "sclmetro.py")
    write_lua(up)
    kit, dest = ROOT / "packs/scl/space_kit", up / MOD_ART / "scl_kit"     # (the street kit's shapes, materials)
    shutil.rmtree(dest, ignore_errors=True)
    if kit.is_dir():
        shutil.copytree(kit, dest, ignore=shutil.ignore_patterns("kit.yaml", "*.py", "__pycache__"))
    dest.mkdir(parents=True, exist_ok=True)
    if not (dest / "main.materials.json").exists():    # (roads.lua loads it whether there is a kit or not)
        (dest / "main.materials.json").write_text("{}\n", encoding="utf-8")
    return digest


def write_lua(up: Path) -> None:
    """santiagoAssets.lua: our Forest groups for trees.lua (the tree groups of packs/scl/space/trees.yaml, the street
    kit of packs/scl/space_kit/kit.yaml when it exists)."""
    import yaml
    catalog, max_m, solid = {}, {}, {}
    for g, shapes in yaml.safe_load((ROOT / "packs/scl/space/trees.yaml").read_text(encoding="utf-8"))["groups"].items():
        catalog[g] = [(p, float(h)) for p, h in shapes]
    kit = ROOT / "packs/scl/space_kit/kit.yaml"
    for g, k in ((yaml.safe_load(kit.read_text(encoding="utf-8")) or {}).get("groups", {}) if kit.exists() else {}).items():
        catalog[g] = [(f"/{MOD_ART}/scl_kit/{Path(k['dae']).stem}".replace("mod/beamng_earth/", ""), float(k["height_m"]))]
        max_m[g] = float(k.get("max_m", 400))
        solid[g] = bool(k.get("collide", True))
    # upstream's lamp lens inside the area (sclspace.dim_lenses): its shape, its distance (trees.lua's lamplens)
    catalog["scl_lamplens"] = [("/levels/beamng_earth/art/shapes/beamngEarth/bne_lamp_lens", 1.0)]
    max_m["scl_lamplens"], solid["scl_lamplens"] = 800.0, False
    lines =["-- Generated by adapter/apply.py (packs/scl/space/trees.yaml, packs/scl/space_kit/kit.yaml)", "return {",
             "  catalog = {"]
    lines += [f"    {g} = {{ " + ", ".join(f"{{ '{p}', {h:g} }}" for p, h in v) + " }," for g, v in sorted(catalog.items())]
    lines += ["  },", "  max_m = { " + "".join(f"{g} = {m:g}, " for g, m in sorted(max_m.items())) + "},",
              "  no_collide = { " + "".join(f"{g} = true, " for g, c in sorted(solid.items()) if not c) + "},", "}", ""]
    (up / SCL_LUA).write_text("\n".join(lines), encoding="utf-8", newline="\n")


def export_key(textures: Path) -> str:
    """What the export depends on: the PNGs (name, size, mtime), the sheets and the exporter itself."""
    h = hashlib.sha256()
    for p in sorted(textures.glob("*.png")):
        st = p.stat()
        h.update(f"{p.name}:{st.st_size}:{st.st_mtime_ns};".encode())
    h.update(tree_hash(ROOT / "packs" / "scl" / "sheets").encode())
    h.update((ROOT / "urbiq" / "textures" / "export.py").read_bytes())
    return h.hexdigest()[:16]


def _sources_listed(dest: Path) -> bool:
    """Our entries are still in upstream's textures.json (a `git checkout` of upstream resets that file, and without
    them install.py encodes none of our DDS: every building shows "no texture")."""
    sys.path.insert(0, str(ROOT))
    from urbiq.textures import export
    mod, rel = export._split(dest)
    manifest = mod.parent / "texture_sources" / "textures.json"
    return manifest.is_file() and f"{rel}/" in manifest.read_text(encoding="utf-8")


def export_textures(dest: Path, textures: Path) -> None:
    """Skip the texture export when nothing it reads has changed since the last one; otherwise it encodes only the
    PNGs whose content changed (urbiq/textures/export.py: every PNG, ~30 min, on a first export)."""
    # kept in out/ so nothing extra ships in the mod
    stamp, key = ROOT / "out" / "export.stamp", export_key(textures) + str(dest)
    if (dest / "main.materials.json").is_file() and stamp.is_file() and stamp.read_text().strip() == key \
            and _sources_listed(dest):
        print(f"textures unchanged ({key}), export skipped")
        return
    sys.path.insert(0, str(ROOT))
    from urbiq.textures import export
    export.export(dest, textures=textures, log=print)     # (encodes only the PNGs changed since the last export)
    stamp.parent.mkdir(parents=True, exist_ok=True)        # (a fresh player install has no out/ yet)
    stamp.write_text(key + "\n")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--upstream", default=str(ROOT / "upstream"))
    ap.add_argument("--no-textures", action="store_true")
    ap.add_argument("--dds", action="store_true", help="also encode our DDS into the mod folder now (install.py does it otherwise)")
    a = ap.parse_args()
    up = Path(a.upstream).resolve()
    patch(up)
    digest = copy_code(up)
    if not a.no_textures:
        export_textures(up / MOD_ART / "scl", ROOT / "out" / "textures")
        if a.dds:
            from urbiq.textures import export
            print(f"{len(export.build_dds(up / 'mod' / 'beamng_earth', up))} DDS written (BC7/BC5/BC4, full mips)")
    print(f"applied to {up} (urbiq {digest})")


if __name__ == "__main__":
    main()
