# Rust port spec: building classifier and building mesher (3 Dec 2026)

Why and target shape: `docs/release/pack_delivery_2026-12-03.md` (Rust module in upstream's `native/earthfast`, reached
through `fast.require`, tables read at run time, no Python twin, no shapely). The Python engine is the **reference**.
Everything below is read from the code at this commit; "(judgment)" marks a proposal. Setup ported first: `complex`
(`BNE_URBIQ_OPEN=on`). `simple` (`BNE_URBIQ_TEX=v1` + `TIER=simple`) is listed
under "Not covered".

## 1. What the two parts are

Classifier = `urbiq/classify.py` + the lookups it calls: `area.py` (zones), `corridor.py` (axis offset, OSM heritage),
`parks.py`, `supermarkets.py`, `neighbourhood.py`, `openheights.py` (with its grid math), `upkeep.py`, and
`design.py` (the picks and `make`), reading `atlas.py` (band table). Types: `model.py` (`Building`, `Design`).
Mesher = `mesh/building.py` (`draw`, `drawn_roof`) on `mesh/geom.py`; sink = `mesh/sinks.py` (`RecordingSink`).
Not in this port, listed in section 7: `frontwall.py`, `signs/`, `landmarks/`, `entry_signs.py`, `lint.py`, `parkfill.py`,
`textures/`, `packs/scl/code/bands/` (texture drawing, build time only, never read at run time).

## 2. Classifier

### Entry points and callers
- `classify.classify(b: Building, landmark: str|None) -> Design|None` (classify.py:150). `None` = outside the area or not ours
  (stock generator draws it). Caller: `adapter/santiago.py:adapt` (l.194-231), once per building in upstream's `plan()`.
- Adapter steps around it (must be part of the Rust entry or the caller): floors = `num_floors or more.floors or
  (None if height else openheights.at(lat,lon))` (l.211); after classify: `d.roof = mesh.drawn_roof(ring, d)` and flat roof
  + `bne_urbiq_scl_roof_tile` -> `("bne_urbiq_scl_roof_flat", (0.52,0.52,0.52))` (l.219-221); `extras["signs"] = sign.at()`.
  `golden.run_one` does the first two, not signs.
- Input `Building` (model.py): `ring` (n,2) f64 metres, ccw, not closed, tile-local east/north; `lat`, `lon` f64 degrees =
  mean of the outer ring's lon/lat vertices (the "footprint centre" keys of the grid lookups); `seed` f64 in [0,1); `cls`
  (lower-case Overture/OSM class), `name`, `floors` int|None, `height` f64|None, `year` int|None, `roof_shape`,
  `facade_rgb` (3 x f64 0..1)|None, `front` int|None. Unused in the open setup: `material`, `use` (no open source sets them; `_matches` still
  reads them, port the keys), `neighbours`, `floors_sure`, `floors_band` (set inside `classify`).
- Output `Design` (model.py:54): archetype, seed, floors, floor_h, ground_h, roof ("flat"|"gabled"|"hipped"), pitch (deg),
  wall/roof_look/trim as `(material, (r,g,b))`, ground_band, upper_band, top_band|None, side_band|None, family,
  upper_bands (tuple), side_bands (tuple|None), front, cornice, parapet, balcony, setback_top, landmark,
  `extras` {tint, continuous, clean (open setup), fascia (supermarket chains), fw_family (v1 only)}. Floats are f64.

### Flow (classify.py, top to bottom)
1. `area.in_area(lat,lon)`; landmark key given -> `design.make("modern_continuous")` with `.landmark` set.
2. `zone_of`: `area.zone_at(open_=True)`: first polygon (file order: `neighbourhoods.yaml` then
   `zones_open.json`) that **intersects** the point; properties {id, type, comuna, era, floors, materials, neighbourhood}.
   Then `zone_rules(type, comuna)`: for want in (type, default_zone): comuna-specific entry first, then the general one.
3. Corridor: `c.locate(lat,lon)` only if the zone rule has `avenue` -> signed offset to the axis polyline (equirectangular
   frame, `R=6371008.8`, local origin = mean of axis lon/lat); `heritage_at(osm=True)` ray casting in that frame.
4. Open setup: year = `b.year or inferred_year(seed, nb.era or zone.era)` (`h01(seed,"year")`), `floors_band` from nb.
5. `archetype_of`: skip classes/names; `area < min_area`; supermarket at point (grid, 8 m) -> fixed archetype; park rule
   (`parks.at(max_cover)`); first matching `global` rule; else heritage; else zone `known[tier]` (avenue mix if
   |offset| <= avenue_m) or first `unknown` row by max_area; `neighbourhood.weigh`; `design._weighted(sorted(mix.items()), seed, "archetype")`.
6. `family_of` (rules `families:` first matching row, `_weighted(..., "family")`; supermarket "own"/"chain"), `design.make`
   (floors_of, family pick, roof, tint, bands: section 4), `upkeep.apply` (clean twins by income and hash), express band, fascia.

### Shapely / numpy calls to replace (classifier side)
| where | call | meaning |
|---|---|---|
| area.py `_area` | `union_all`, `prepare`, `bounds`, `contains_xy` | in-area test: bbox then point strictly inside the union of 15 comuna polygons (boundary = outside) |
| area.py `zones` | `Polygon`, `prepare`, `STRtree.query(Point, "intersects")`, min index | first polygon in file order holding the point (boundary counts) |
| area.py `neighbourhoods` | `Polygon(ring)` | hand-drawn rings, lon/lat |
| parks.py | `Polygon(outer, holes)`, `STRtree.query(Point,"within")` | park holding the point (interior only, holes respected); pick min (cover, id) with cover <= max_cover |
| corridor.py | numpy only | polyline projection, ray-cast PIP: port as is |
Port: bbox prefilter + ray-cast point-in-polygon with holes (no geo crate needed). Boundary rules differ (contains vs intersects):
keep them. Real points never sit on a boundary, so the fixtures cannot tell; do not spend time on it.

### Hash and pick functions (bit-identical)
- `design.h01(seed, *keys) = u64_le(blake2b(repr((round(float(seed),12), keys)).encode(), digest_size=8)) / 2**64`
  (design.py:27). Needs: BLAKE2b with 8-byte output (parameter block holds the length; truncating a 64-byte digest is wrong),
  Python `round(x,12)` (correctly rounded decimal: `format!("{:.12}")` then parse), Python `repr` of that float (shortest
  round-trip but Python switches to exponent below 1e-4 and writes `1e-05`; Rust `{:?}` differs: write a small
  formatter) and of the keys tuple: `(0.5, ('bay', 0))`, one key gives `('year',)` (trailing comma), strs in single quotes,
  ints plain. Keys used: "archetype" "family" "upper"(family pick) "floors" "setback" "roof" "roof mat" "roof tint" "wall"
  "ground" "top" "year" "upkeep", floor_variants "floor"/"side floor" with `f` and `"again"`, mesh "bay" `*edge`, "bay ground" `*edge`,
  "rooftop hx|hy|h|x|y"; frontwall "fw share|style|gate|cut|bay|gate kind".
- `_pick` = `items[min(int(h*len), len-1)]`; `_weighted(pairs, seed, key)`: `x = h * sum(w)` then subtract in order.
  **Python 3.12 `sum()` of floats is Neumaier-compensated**: a naive Rust sum can differ in the last bit and flip a pick at a
  boundary (rare; use compensated sum). Pair order = `sorted(mix.items())` (by name), families/roof lists keep YAML order.
- `floor_variants` (design.py:132): no variant 3 times in a row; the "again" re-pick. Used by both parts.
- `floors_of`: `round(h/3.0)` and `round((height-ground_h)/floor_h)` are Python banker's rounding: Rust `round_ties_even`
  (`f64::round` is wrong at .5); `lo + int((hi-lo+1) * h**2)` truncates (`as i64` on non-negative is fine).
- `area_of` (numpy dot) vs `geom.area` (sequential loop): only compared to thresholds; accept ulp differences.

### Pack data read, and as tables
| data (packs/scl/) | today | table form (judgment) |
|---|---|---|
| `rules.yaml` (skip lists, tiers, global rules, heritage, zones with known/unknown/avenue/comuna, families, upkeep, park, default_zone, avenue_m, min_area) | YAML | JSON, same structure; keep arrays in order. `when` keys: zone, not_zone, comuna, cls, min/max_floors, min/max_area, year, material, use, name |
| `archetypes/*.yaml` (21 + README) | YAML | one JSON of `{name: archetype}`; lists of `[material, [tints]]` and `[[roof,w]]` stay arrays. Validation in `design.validate` becomes a table-build-time check |
| `sheets/*.yaml` -> `atlas.band(name)` (material, slot, h_m, w_m, bays), `tile(material).m` | YAML | JSON `{bands:{name:{material,slot,h_m,w_m,bays}}, tiles:{mat:[mu,mv]}}`. Slot = position in the sheet's `bands:` mapping order (v = 1-(slot+1)/8 .. 1-slot/8) |
| `archetype_traits.yaml`, `neighbourhoods.yaml`, `zoning.yaml` (`open: comunas: income` only) | YAML | JSON |
| `area.json`, `zones_open.json` (250 m cells), `heritage_osm.json`, `space/parks.json`, `axis.json` | GeoJSON/JSON | polygons as JSON read by Rust first; a band file later (judgment: raster cells change results at borders, so measure disagreement against the polygons before trusting it) |
| `supermarkets.json`, `open_heights.json` (5 MB, delta-coded) | JSON | as is, both are grid lookups (cell 1/5000 deg, reach 8 m, `known.nearest`: first of equal distance in file order wins, strict `<`) |
| constants in code: `supermarkets.ARCHETYPE/FASCIA/EXPRESS_BAND`, `design.MAX_FLOORS`, `FAMILY_OVERRIDES` | Python | engine constants stay Rust consts; the three supermarket ones are pack data -> table |
Nothing under `packs/scl/code/` is needed to classify or mesh: the only run-time pack *code* is landmark pieces and the kit.
There is no private overlay any more (`docs/decisions/028-no-restricted-sources.md`).

## 3. Mesher

### Entry points and callers
- `mesh.draw(sink, ring, design, base_z, bottom_z, lod)` (building.py:441) and `mesh.drawn_roof(ring, design)` (l.103).
  Callers: `adapter/santiago.py:draw` (l.256, with `sink = _Sink(m, mats)` over upstream's `buildings.Mesh`; `lod` from
  lite/collision flags) and `adapt` (drawn_roof). `ring` (n,2) f64, `base_z` ground-floor level, `bottom_z` = lowest
  ground minus skirt (<= base_z), metres, z up. `lod` "full" | "lite" (no small boxes) | "collision" (a quad per wall + lid).
- Output: calls on a Sink: `quad(a,b,c,d, uva..uvd, look)`, `tri(...)`, `poly(pts3, uvs, look)`; `look = (material, tint rgb)`;
  quads ccw seen from outside, v up. Landmark designs and undrawable rings draw nothing.
- Design fields read: floors, ground_h, floor_h, roof, pitch, wall, roof_look, trim, ground_band, upper_band(s), top_band,
  side_band(s), front, cornice, parapet, balcony, setback_top, seed, landmark; extras: `tint`, `continuous`, `fronts`
  (from upstream `spec.street`), `signs`, `fascia`. `front`/`fronts`/`door` come from upstream's door planning: **inputs**.

### Structure (building.py)
`geom.clean` -> (pitched roof: `oriented_box`/`box_ring`) -> `_facade_mask` (front edge, facade edges within 60 deg) ->
`kinds` (plain/facade/side per edge) -> `body` per edge `wall_edge` (plain, banded quads per floor, tile merge) -> flat `lid` +
`parapet_inside`, or `pitched` (gabled/hipped, eaves, soffits) -> setback penthouse (`_setback_ring`) -> `strip` cornices,
`balconies`, `rooftop_box` (floors >= 6, flat, full lod), signs (`urbiq.signs.sign.draw`, out of this port).

### Shapely calls to replace (mesher side)
| where | call | meaning | Rust replacement |
|---|---|---|---|
| geom.py `_repair` (only for self-intersecting rings or > 64 vertices) | `make_valid(Polygon)`, largest part by area, `simplify(tol, preserve_topology=True)` with tol 0.25, 0.5, 1 ... until <= 64 vertices | fix a bad ring | Hardest. 0 of the 300 fixture rings reach it, so the fixtures cannot test it (only `tests/mesh/` degenerate shapes can). Judgment: last, and either implement bowtie split + Douglas-Peucker with a topology check, or draw nothing for such rings and count them |
| building.py `_setback_ring` | `Polygon(p).buffer(-2.5, join_style="mitre", mitre_limit=3.0)`, must stay one Polygon with area >= 16, exterior then `geom.clean` | inset ring of the penthouse | inward mitre offset of a simple ccw ring (+ self-intersection clipping on concave rings); only for flat roofs with `setback_top` and floors >= 2 |
| building.py `rooftop_box` | `Polygon(p).buffer(-0.6, join_style="mitre")`, `room.contains(Polygon(k))` | is the lift box fully inside the roof inset by 0.6 m | same inset + polygon-in-polygon test (box corners inside, no edge crossings) |
Everything else in geom.py is plain float loops (`clean`/`_simplify`/`_simple`, `oriented_box`, `edge_frame`, `miter`,
`offset`, `seg_dist`, `triangulate` ear clip): port line by line, same operation order.

### Numeric pitfalls
- Banker's `round()` in `banded` (`round(L / bay_m)`, `round(L/mu)`, `round((z1-z0)/mv)`): `round_ties_even`.
- `int(h * bays)` truncation, `min(.., bays-1)`; `max(key=...)` ties pick the first; `oriented_box` keeps the first box unless
  smaller by > 1e-9; `floor_variants` as above.
- `math.hypot`, `tan`, `cos`, `atan`: libm ulp differences are possible: this is what the tolerance below is for.
- Dict/list order: `kinds`, `levels`, edge keys `(*ring_key, j)` where `ring_key` is `()` or `("setback",)`.
- `RecordingSink.poly` triangulates with `geom.triangulate` (reversed for a clockwise polygon); upstream's own `Mesh.poly`
  does its own in the game. The fixtures follow `RecordingSink`; the Rust side should emit primitives (quad/tri/poly) or
  triangles by the same ear clip (judgment: emit triangles + looks, convert f64 -> f32 only at the boundary).

## 4. Hash keys and bands in `design._make` (reference for the table work)
Roof: `b.roof_shape` if flat|gabled|hipped else `_weighted(roof list, "roof")`; roof look `_pick(roof_look, "roof mat")` then tint
`_pick(tints, "roof tint")`; wall tint `facade_rgb` or `_pick(palette, "wall")`; ground `_pick(fam.ground, "ground")`; top
`_pick(fam.top, "top")` only if floors >= 3; setback `floors >= 6 and h01(seed,"setback") < setback_top`; trim = tint * 1.06
capped at 1.0 (f64 product, compare with tolerance); glass uppers (names starting `@`) force wall tint (0.75,0.76,0.78).

## 5. Proposed Rust layout and boundary (judgment)
Crate `native/urbiq/` (package `urbiq_native`; orchestrator's choice, the engine not the pack) in this repo while developing
(module in `earthfast` upstream later, tables from `server/data/`). `src/geom.rs` and the crate skeleton come from the geometry
agent (port of `urbiq/mesh/geom.py` and the shapely buffers); the mesher builds on it.
```
hash.rs      h01, py_repr_f64, key enum, compensated sum            (agent A, first, small: B needs it for bay offsets)
pick.rs      pick, weighted, floor_variants                          (A)
tables.rs    serde structs + loader (rules, archetypes, atlas, area/zones/parks/heritage/axis/supermarkets/open heights) (A; atlas part: B)
model.rs     Building, Design, Look (exact field list of model.py)   (A writes in hour 1, then frozen; B reads)
classify/    area.rs (PIP), corridor.rs, rules.rs, design.rs, upkeep.rs, neighbourhood.rs (A)
mesh/        geom.rs, building.rs, roof.rs, sink.rs (RecordingSink equivalent) (B)
lib.rs / py.rs  pyo3 or the upstream's C-ABI style: see upstream earthfast; two entries below
```
Boundary to Python (one call per tile, not per building, judgment): `classify_batch(buildings) -> designs` where a building is the
`input` of the fixtures; `draw_batch(designs+rings+base_z+bottom_z+lod) -> per building {looks, P, UV, T, M}` as flat arrays. The
adapter keeps: upstream's `Building` fields from attrs, door/front planning, `Mesh` emission, material tokens, the signs and
front-wall steps until they are ported. Tables are loaded once with a content hash that goes into the cache key
(`code_key` hashes only `.py` and binaries, not data).

## 6. Order of work, two agents in parallel
- **Agent A (classifier)**: hash.rs + py_repr first (test: `h01` values for the stored seeds: derive from `classify.json` picks),
  model.rs, pick.rs, tables.rs, then area/zone lookup, rules, design.make, upkeep. Test against `native/fixtures/classify.json`
  (`lookups` first, then `design`). Owns `hash.rs pick.rs model.rs classify/*` and the non-atlas table loaders.
- **Agent B (mesher)**: geom.rs, atlas tables (`bands`, `tiles`), building.rs walls and roofs, then setback / cornice / balcony /
  rooftop, `_repair` last. Test against `native/fixtures/mesh.json`, whose `design` is in `classify.json` (`design`, plus `input.ring`,
  `base_z`, `bottom_z`): no dependence on A. B needs `h01` from hash.rs: until it lands B develops `plain`/`geom` parts and a
  local test double; B must not edit hash.rs/model.rs (ask A or the orchestrator for changes).
- Merge point: `classify -> draw` end to end on all fixtures; then the Python adapter switch and `tools/check.py` digests.
- Then front walls (`frontwall.py`, needs road data from upstream's `doors()`) and signs, separately.

## 7. Not covered (decisions for the orchestrator)
- `frontwall.py` (`edge_gaps`, `link_tile`, `draw`): needs `road_gap` from upstream's tile; pure numpy/math (no shapely); phase 3.
- `urbiq/signs/` (stroke font, shop names atlas), `landmarks/`, `entry_signs.py` (shapely `nearest_points`).
- `simple` tier: `BNE_URBIQ_TEX=v1` swaps in `archetypes_v1/` and `extras["fw_family"]`; `tiers.py` hides landmarks. Tables for it are the
  same shape; add a second fixture run if the simple tier is ported. Not generated now.
- Mapped `year` is rare in the open data (0 of the 300 fixtures have one): the `year:` rule paths are exercised only through the
  hash-inferred years. `material`/`use` rules cannot fire: no open source sets them.

## 8. Fixtures (`native/fixtures/`, made by `tools/golden.py`, checked by `tests/test_golden.py`)
- `classify.json`: `{meta, buildings:[{input, lookups, design}]}`; `input` = what Rust receives (id, comuna, ring, lat, lon, seed,
  cls, name, floors (open-heights already applied), height, year, roof_shape, facade_rgb, front, optional fronts, base_z,
  bottom_z, optional landmark). `lookups` = what the classifier reads from tables (zone polygon props, zone rule id,
  axis offset, OSM heritage, supermarket, park, open-heights floors, year used, landmark match). `design` = after the adapter's
  drawn_roof and roof-tile steps; `null`: not ours.
- `mesh.json`: `{meta, buildings:[{id, meshes:{full|lite|collision:{looks:[[material,[r,g,b]]], P, UV, T, M}}}]}`; `P` flat xyz,
  `UV` flat uv, `T` triangle vertex indices, `M` look index per triangle, looks in first-use order (tint rounded to 4 decimals).
  `lite`/`collision` only for the first 12 buildings.
- Frame: tile-local metres (256 m tiles from the corridor frame; upstream's real origin differs, which does not matter to the
  maths), `base_z=100`, `bottom_z=98.5`. Seeds are `h01(0.0, id)`. Setup: complex (open data only).
- Precision: ring 3 decimals (the stored ring is the reference's input), P 4 decimals, UV 5, tint 4. Python reprs of the rest are exact.
- **Exact**: archetype, family, bands, roof, ints, bools, strings, `T`, `M`, `looks` names and order, `len(P)`, `len(UV)`, lookups.
  **Tolerance**: design floats `|d| <= 1e-9` (trim tint is a product); lookups `axis_offset_m` 1e-6; mesh `P` `<= 1.5e-4`, `UV <= 1.5e-5`,
  tint `<= 1.5e-4` (a flipped last decimal is allowed, nothing more). A different `T`/`M` or vertex count means a different
  branch was taken (rounding, threshold, tie): that is a bug, not noise.
- serde_json: enable `float_roundtrip`, or seeds and rings parse a ulp off.
