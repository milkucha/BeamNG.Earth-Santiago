> Superseded by `playbook/skills/landmarks/SKILL.md`. Kept as history.

# Modeler: how an agent makes a model

For an AI agent asked to "make a model": a landmark (one named building or structure), or a small object (a kit piece,
a tree). Written 2026-12-03 from how the 127 landmark files, the street kit and the trees were really made (git log, the
per-batch scripts and tests) and checked by building the airport with it (`docs/decisions/025`). Names: the engine is `urbiq/`, Santiago's pack `packs/scl/`,
materials `bne_urbiq_scl_*`, switches `BNE_URBIQ_*`. Read `CLAUDE.md`, `docs/AGENT_BRIEF.md` and `docs/decisions/002, 004, 016, 018` first.
Where this file and the code differ, the code wins and this file gets fixed.

## The procedure in 9 steps

### 1. Is a model needed? (ten minutes, before anything is drawn)
- A landmark is one named building the user would recognise; a network or a class of objects is infrastructure and goes
  through a rule or feature, not a model (`018`). If the user's ask is the second kind, say so and stop.
- Find what BeamNG.drive and BeamNG.Earth already draw, in `MAIN/upstream/server` (grep the tag or name) and
  `upstream/docs/ROADMAP.md`, `upstream/docs/ARCHITECTURE.md` (what is planned). Write the answer down: "upstream draws X
  from Y; we add only Z". Do not redo it (`docs/VISION.md`). Example, the airport: upstream grades and paints the runways
  (`airports.py`, OurAirports) and draws any building named "terminal" as a 13 m glass box; it draws no apron, taxiway,
  tower or boarding bridge. We add only what makes the place recognisable.
- Look at what we already have: `packs/scl/landmarks/`, `urbiq/landmarks/pieces*.py`, `packs/scl/sheets/tiles*.yaml`,
  `urbiq/space_kit/`. Reuse before drawing.
- Ask what the user decides: which tier (default complex, `016`), where it stands (the area, `006`/`025`).

### 2. Research, open references only
- Facts first: OSM tags (`height`, `building:levels`, `start_date`, `building:part`), Overture, Wikidata, the architect's or
  operator's own page. Dimensions you cannot source are estimated and marked so in the YAML comment.
- Photos and drawings (Commons, Mapillary CC BY-SA, the user's own): **look only**. Keep them in
  `MAIN/data/landmark_refs/<nn_key>/` with an `index.json` (id, author, licence); no pixel enters a texture, a test or git
  (`004`). If you cannot view images (no download permission), say so: write "massing from text and map data" in the
  report instead of implying a visual check. `tools/commons_refs.py <folder> --search "<name>"` lists Commons file
  titles, `tools/commons_refs.py <folder> "<title>" ...` saves 1100 px thumbnails and `sources.json` (author, licence,
  page) into that folder, one request every 4 s: a burst of ten gets HTTP 429 and loses the index.
  Check which building a photo really shows before using it: two files named "Portal Bulnes" showed the Fernández
  Concha's east wing behind the Valdivia statue.
- Open sources disagree about storeys and heights (OSM said 16.8 m for a block the photos show at 21-22 m): take the
  range, pick the value the photos support, and write both numbers and "estimate" in the YAML header and the report.
- Output of this step: 5-10 lines in the YAML header comment (what it is, height, colours, the three things that make it
  recognisable, what is a guess).

### 3. Footprint and place
- The game draws a landmark on the live map footprint (Overture, release pinned in `upstream`), matched by the mean of
  the ring's vertices (`match`) inside `MATCH_M`, or by the ring containing it (`adapter/santiago.py landmark_of`).
  Get the real outline, never trace one from a picture:
  `tools/landmark_outlines.py --bbox W S E N --name <text>` lists footprints; add `--out packs/scl/tests/landmarks/<batch>_outlines.json
  --key <key>=<overture id> ...` to write the fixture the tests and renders read (it also keeps the neighbours for the
  wrong-key check). It reads Overture over HTTPS and writes only that file. (`tools/landmark_live.py` needs MAIN's
  BeamNG.Earth cache and writes into it: use it only for places already cached.)
- A group of buildings (a plaza's four sides): one call with `--bbox` over the whole group, one `--key` per landmark,
  `--near 170`; the fixture then holds every neighbour (kiosks included). A footprint that stands in front of a corner
  (the Edwards' canted corner) gets a `bearing` whose edge is a long one: the frame's `facing_edge` prefers long edges and
  `w_walls` treats an edge within 45 degrees of the front as front, the rest as sides.
- No footprint (a mast, a summit, a bridge deck): `standalone: true` plus an `outline` of [lat, lon] in the YAML.
- Where it stands decides whether it draws: inside the area, inside a landmark-only patch (`area.yaml` `landmark_only:`,
  made with `tools/landmark_area.py --id <id> --relation <osm id>`; needs the user's yes, `025`), or it does not draw
  (`urbiq.area.landmark_allowed`). Never move `in_area` for one model.
  Check first whether the place lies inside a comuna of the area: the airport did, once Pudahuel joined (`027`), and its
  patch was dropped. A whole comuna is added with `docs/city_tool/ADD_PLACE.md`, not for one model.
- Tier: complex is automatic; to put it in simple the user adds the keys to `packs/scl/tiers.yaml` (`019`).

### 4. Build it
Two routes; the first is almost always right.
- **A. A landmark on its footprint (parametric, no Blender).** `packs/scl/landmarks/<key>.yaml`: `name`, `overture_id`,
  `area_m2`, `match`, `bearing` (the way the main facade faces; its ring edge is the front), `floors`, `colors`, `parts`
  (README there; piece types: `urbiq/landmarks/pieces.py` docstring). Parts are in the front frame: `s` along the facade, `d`
  into the building, `z` above the ground floor. Reuse the pieces (`body`, `prism`, `box`, `extrude`, `revolve`, `columns`,
  the `w_`, `c_`, `d_`, `lx_` families); a shape none of them can draw is a new piece type in
  `packs/scl/code/landmarks/pieces_<batch>.py` (`PIECES = {type: (draw, collide, top)}`, loaded automatically; example
  `pieces_scel.py`). Heights: what the sources say; the model's top is `landmarks.height(key)` and a test checks it.
  Repeated measured things (the 65 boarding bridges) are computed by a small script from the open data
  (`tools/scel_landmarks.py`), not typed by hand, so they reproduce.
- **B. An object placed by rows (a bench, a tree, a lamp).** `packs/scl/code/space_kit/pieces.py` (script-built meshes with a near and a
  far LOD and a collision cap), written as DAE by `tools/build_space_kit.py`; trees from a generator whose licence you read
  first (`packs/scl/code/space_kit/trees.py`, EZ-Tree MIT). Placement by `adapter/space.py` and `packs/scl/space/`. Blender is for
  looking at it (`tools/render/space_kit.py`), not for authoring: the shapes are scripts so they are deterministic.
- **A texture band's pitfalls.** Band names are global: grep `packs/scl/sheets` first (`sa_front` was taken; the loader
  fails with "drawn twice"). A pack band module imports the shared helpers as `urbiq.textures.bands.<module>` (the
  Correo's `_arch_win`, `_rect_win`, `_column`, `_entab` in `lm_civic.py`: reuse them). Draw `P.surround` before
  `P.window` (it paints a filled box). `tests/textures/test_textures.py::test_bays_are_equal_width` needs the relief
  to repeat every bay (every `period` bays for `@band(period=2)`): draw a balustrade per bay, not across the band.
  A `box` part with `roof: hip` raises the drawn top above `landmarks.height()` (the height test fails): leave the roof
  flat or lower z1.
- **A kit piece for one mapped item.** `packs/scl/space/kit_aliases.yaml` `items: {<osm id>: <kit group>}` (read by
  `adapter/space.py _resolve`) overrides the hashed pick of its group: the Plaza de Armas statues need it (the hash put
  a horse under two cardinals). Test it with the `space` fixture of `tests/test_space_integration.py`
  (`from test_space_integration import space`, as `test_plaza.py` does).
- **Texture: reuse, then draw.** Look in `packs/scl/sheets/tiles*.yaml` (glass, aluminium, white standing-seam roof,
  concrete, brick, copper...). Only if nothing fits: a tile in a new `packs/scl/sheets/tiles_<batch>.yaml` with its drawing
  in `packs/scl/code/bands/<batch>_tiles.py`, or a band sheet (8 bands, `sheets/README.md`). Drawn by script, near-white where
  the landmark's tint colours it, deterministic, no text unless the brief is signs. Iterate with
  `python -m urbiq.textures --out <dir> --only <material> --scale 0.25`.
- Every random choice is a hash of the building's seed (`003`): no `random`, no clocks.

### 5. Stay in the budget
- 5-13k triangles and about 0.5 s per 256 m tile (`002`); detail comes from textures, one quad per wall floor.
  A landmark is drawn whole by the tile that holds its centre, so a 400 m pier is one tile's cost: keep one landmark under
  about 1,500 triangles (a tower or a stadium may take more, with the reason in the test), and the lite lod (distance)
  under about 300. Small details (jet bridges, columns, clocks) are left out of the lite lod (`lite: false`).
- Count with the test of step 6 and `tools/budget_report.py` on a tile that holds it. State the numbers in the report.

### 6. Tests (new file `packs/scl/tests/landmarks/test_<batch>.py`; helpers in `packs/scl/tests/landmarks/lm_kit.py`)
A model without these is not finished:
1. **It changes the output.** The adapter's own hook gives the live outline its key (`lm_kit.hook_key`), and with the config
   that enables it removed, it does not (`014`). Config keys you add need the same proof (or a `DOC_ONLY` entry).
2. **Stock outside.** Outside the area and the patches the hook matches nothing, and the existing digests hold
   (`tools/check.py`: La Moneda off, Maipú off and on). A model must never move `in_area`.
3. **Wrong-key check.** No neighbouring outline in the fixture takes the key.
4. **Deterministic.** Drawing twice gives identical arrays; draws at `full`, `lite`, `collision` without error on the live
   ring; `packs/scl/tests/landmarks/test_landmarks.py` runs every key on awkward synthetic rings by itself (collision closed and as
   tall as `height()`).
5. **Budget** per lod, **height** within the sourced range, **materials** exist.
6. **Tier.** Not in simple unless listed.
Run `python -m pytest -q` (the engine's `tests/` and the pack's `packs/scl/tests/`: all of it). Templates:
`test_scel.py` (a patch outside the area) and `test_plaza.py` (twelve landmarks inside it: hook per key, not matched
when moved outside, none in the simple tier, budget and height per key, bands exist and belong to the plaza sheets).
A neighbour in the fixture may be another landmark of ours: assert it does not take one of THIS batch's keys, not that
it takes none.

### 7. Render for review
- `python tools/render/landmark_scene.py --task <batch> --fixture packs/scl/tests/landmarks/<batch>_outlines.json --group <name>=<key>[,<key>]
  --preview` writes the scene and a Blender-free picture (light: use it while the machine is busy and for winding and massing).
- The scene tool reads textures from `--textures` (default `MAIN/out/textures`, which was EMPTY on 3 Dec) and now passes
  it to `render.py` as `--tex` (before, `render.py` looked in the worktree's own `out/textures`, found nothing and drew
  flat grey). Make a per-task folder with only what the batch uses: list the materials with
  `lm_kit.drawn(key, ring, "full").materials`, then
  `python -m urbiq.textures --out MAIN/out/<task>/tex --scale 0.5 --no-previews --only <material> ...` (1 min for
  15 materials) and pass `--textures MAIN/out/<task>/tex`. The scene tool also takes `--cam name=lat,lon,h,lat,lon,h[,lens]`
  (a camera on the real map: an eye in the plaza, a target on the front) and `--views <prefix,...>` to render only those;
  neighbours under 80 m2 (kiosks, benches) are left out of the scene so they do not block the view.
- With enough RAM, and only through the lock: `python tools/heavy.py -- <python> tools/render/landmark_scene.py ... --render
  --contact NN-name` adds Blender street and aerial views with the real textures (`MAIN/out/textures`) and the contact sheet.
  The game open means no room: run only `--preview` then. (3 Dec: `tools/heavy.py` waits for 11 GB free; the user said
  not to wait, and a 12-landmark render with 8 cameras took about a minute, so it was run directly, one at a time,
  after checking that `MAIN/data/.heavy.lock` did not exist.)
- Copy what is worth showing to `docs/progress/NN-name/` (next free number), add a line to `docs/progress/README.md`
  (what, when, tool, "renders only, not seen in the game"). Look at your own pictures and say what is wrong.

### 8. Hand over
Commit in small steps in the worktree. After touching `urbiq/` someone must run `adapter/apply.py` (tile cache key `SCL_HASH`)
and, for a new texture, the export; the install happens only when the user asks, with the game closed. Do not do either
unless the brief says so.

### 9. Report (what the user reads)
What upstream already drew and what you added; triangles per lod; the tests; what you checked by looking (paths) and what
only the game can show (scale, collision feel, night look, far lod); what is a guess; what the user decides.

## Ad hoc steps this procedure replaces
- A new `tools/render/<batch>_scene.py` per batch (11 near copies, each with its own groups, cameras and contact sheet):
  use `tools/render/landmark_scene.py`.
- Each batch's test file re-wrote the same ring conversion, the same `drawn()` and its own copy of the adapter's matching:
  `packs/scl/tests/landmarks/lm_kit.py` loads the real adapter hook. (Older batches keep their copies.)
- Outlines taken with `tools/landmark_live.py`, which needs MAIN's BeamNG.Earth cache and can download into it: use
  `tools/landmark_outlines.py` for new places.
- A per-task copy of the textures (`MAIN/out/<task>/tex`) for the renders: the scene tool reads `MAIN/out/textures`.
- "Area" for a landmark was never tested; four landmarks outside the 14 comunas were drawn by accident. Now
  `urbiq.area.landmark_allowed` decides, and a patch is a decision file (`025`).
- Hand-typed positions of repeated parts: derive them from the open data with a script that keeps the reference.

## Where things are
| What | Where |
|---|---|
| Landmark files, fields | `packs/scl/landmarks/`, `README.md` there |
| Piece types | `urbiq/landmarks/pieces.py` (docstring), `packs/scl/code/landmarks/pieces_*.py` |
| Tiles and band sheets | `packs/scl/sheets/`, `packs/scl/code/bands/` |
| Kit and trees | `urbiq/space_kit/`, `packs/scl/space/`, `tools/build_space_kit.py` |
| Outlines, patches | `tools/landmark_outlines.py`, `tools/landmark_area.py`, `urbiq/area.py` |
| Scenes and contact sheets | `tools/render/landmark_scene.py` (the older per-batch ones stay as history) |
| Test helpers | `packs/scl/tests/landmarks/lm_kit.py`; the airport's `test_scel.py` is the template |
