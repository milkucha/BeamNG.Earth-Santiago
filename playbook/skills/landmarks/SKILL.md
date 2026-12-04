---
name: landmarks
description: Make a model of a named landmark on its real footprint, a landmark-only patch (an airport, a stadium), or a small object (a kit piece, a tree) for a city pack. Use when asked to "make a model", model a building or structure, or add a landmark.
---

# Landmarks and small models

One named building or structure the user would recognise, drawn by YAML parts on its live map footprint; or a small
object placed by rows. Santiago's 144 landmark files, the street kit, the trees and the airport are the worked examples.
Where this file and the code differ, the code wins and this file gets fixed. Read `AGENTS.md` and
decisions 002, 004, 016, 018 (`docs/decisions/`) first. Full text of the long steps: `references/`.

## Inputs
What to model (a name or a place), the city pack (`packs/<id>/`), the tier and area the user chose. Names in Santiago: engine
`urbiq/`, pack `packs/scl/`, materials `bne_urbiq_scl_*`, switches `BNE_URBIQ_*`.

## Steps (the procedure)

### 1. Is a model needed? (ten minutes, before anything is drawn)
- A landmark is one named building the user would recognise. A network or a class of objects is infrastructure and goes
  through a rule or feature, not a model (`018`). If the ask is the second kind, say so and stop.
- Find what the game and BeamNG.Earth already draw: grep `upstream/server`, read `upstream/docs/ROADMAP.md` and
  `ARCHITECTURE.md` (what is planned). Write it down: "upstream draws X from Y; we add only Z" (`docs/VISION.md`).
  Airport example: upstream grades and paints runways (`airports.py`, OurAirports) and draws any building named
  "terminal" as a 13 m glass box; no apron, taxiway, tower or boarding bridge. Add only what makes the place recognisable.
- Look at what exists: `packs/scl/landmarks/`, `urbiq/landmarks/pieces.py`, `packs/scl/code/landmarks/`, `packs/scl/sheets/tiles*.yaml`, `urbiq/space_kit/`.
  Reuse before drawing.
- Ask what the user decides: the tier (default complex, `016`), where it stands (the area, `006`/`025`).

### 2. Research, open references only
- Facts first: OSM tags (`height`, `building:levels`, `start_date`, `building:part`), Overture, Wikidata, the architect's or
  operator's page. Dimensions you cannot source are estimated and marked so in the YAML comment.
- Photos and drawings (Commons, Mapillary CC BY-SA, the user's own) are **look only**. Keep them in
  `data/landmark_refs/<nn_key>/` with an index (id, author, licence); no pixel enters a texture, a test or git (`004`).
  If you cannot view images, write "massing from text and map data" in the report; never imply a visual check.
- `tools/commons_refs.py <folder> --search "<name>"` lists Commons titles; `tools/commons_refs.py <folder> "<title>" ...` saves
  1100 px thumbnails and `sources.json` (author, licence, page), one request every 4 s (a burst of ten gets HTTP 429 and
  loses the index). Check which building a photo really shows (two files named "Portal Bulnes" showed another wing).
- Sources disagree about storeys and heights (OSM 16.8 m for a block the photos show at 21-22 m): take the range, pick the
  value the photos support, write both numbers and "estimate" in the YAML header and the report.
- Output: 5-10 lines in the YAML header comment (what it is, height, colours, the three things that make it recognisable,
  what is a guess).

### 3. Footprint and place
- The game draws a landmark on the live map footprint (Overture, release pinned in `upstream`), matched by the mean of the
  ring's vertices (`match`) inside `MATCH_M`, or by the ring containing it (`adapter/santiago.py landmark_of`). Get the real
  outline, never trace one from a picture:
  `.venv\Scripts\python.exe tools\landmark_outlines.py --bbox W S E N --name <text>` lists footprints; add
  `--out packs/scl/tests/landmarks/<batch>_outlines.json --key <key>=<overture id> ... --near 170` to write the fixture the tests
  and renders read (it keeps the neighbours for the wrong-key check). It reads Overture over HTTPS and writes only that file.
  (`tools/landmark_live.py` needs MAIN's BeamNG.Earth cache and writes into it: only for places already cached.)
- A group (a plaza's four sides): one call with `--bbox` over the group, one `--key` per landmark, `--near 170`. A footprint in
  front of a corner gets a `bearing` whose edge is a long one (`facing_edge` prefers long edges; `w_walls` treats an edge
  within 45 degrees of the front as front).
- No footprint (a mast, a summit, a bridge deck): `standalone: true` plus an `outline` of [lat, lon] in the YAML.
- Where it stands decides whether it draws: inside the area, inside a landmark-only patch (`area.yaml` `landmark_only:`, made
  with `tools\landmark_area.py --id <id> --relation <osm id>`; needs the user's yes, `025`), or it does not draw
  (`urbiq.area.landmark_allowed`). Never move `in_area` for one model. Check first whether the place lies inside a comuna of
  the area (the airport did once Pudahuel joined, `027`, and its patch was dropped). A whole comuna is added with the
  `add-place` skill, not for one model.
- Tier: complex is automatic; to put it in simple the user adds the keys to `packs/scl/tiers.yaml` (`019`).

### 4. Build it
Two routes; the first is almost always right. Details and pitfalls: `references/build-notes.md`.
- **A. A landmark on its footprint (parametric, no Blender).** `packs/scl/landmarks/<key>.yaml`: `name`, `overture_id`, `area_m2`,
  `match`, `bearing`, `floors`, `colors`, `parts` (README there; piece types in the docstring of `urbiq/landmarks/pieces.py`).
  Parts are in the front frame: `s` along the facade, `d` into the building, `z` above the ground floor. Reuse the pieces
  (`body`, `prism`, `box`, `extrude`, `revolve`, `columns`, the `w_`, `c_`, `d_`, `lx_` families). A shape none can draw is a new
  piece type in `packs/scl/code/landmarks/pieces_<batch>.py` (`PIECES = {type: (draw, collide, top)}`, loaded automatically;
  example `pieces_scel.py`). Heights: what the sources say; the model's top is `landmarks.height(key)` and a test checks it.
  Repeated measured things (the 65 boarding bridges) are computed by a small script from open data
  (`tools/scel_landmarks.py`), not typed by hand, so they reproduce.
- **B. An object placed by rows (a bench, a tree, a lamp).** `packs/scl/code/space_kit/pieces.py` (script-built meshes with a near
  and a far LOD and a collision cap), written as DAE by `tools/build_space_kit.py`; trees from a generator whose licence you read
  first (`packs/scl/code/space_kit/trees.py`, EZ-Tree MIT). Placement by `adapter/space.py` and `packs/scl/space/`. Blender only
  looks at it (`tools/render/space_kit.py`); the shapes are scripts so they are deterministic.
- **Textures: reuse, then draw.** Look in `packs/scl/sheets/tiles*.yaml` first. Only if nothing fits, a tile in a new
  `packs/scl/sheets/tiles_<batch>.yaml` (drawing in `packs/scl/code/bands/<batch>_tiles.py`) or a band sheet: see the
  `facade-textures` skill. Near-white where the landmark's tint colours it, deterministic, no text unless the brief is signs.
- Every random choice is a hash of the building's seed (`003`): no `random`, no clocks.

### 5. Stay in the budget
- 5-13k triangles and about 0.5 s per 256 m tile (`002`); detail comes from textures, one quad per wall floor. A landmark is
  drawn whole by the tile that holds its centre, so a 400 m pier is one tile's cost: keep one landmark under about 1,500
  triangles (a tower or a stadium may take more, with the reason in the test) and the lite lod under about 300. Small details
  (jet bridges, columns, clocks) are left out of the lite lod (`lite: false`).
- Count with the test of step 6 and `tools\budget_report.py <dir>` over a `tools\build_corridor.py` run that covers it
  (corridor-shaped, Santiago-wired). State the numbers in the report.

### 6. Tests
New file `packs/scl/tests/landmarks/test_<batch>.py`; helpers in `packs/scl/tests/landmarks/lm_kit.py`. A model without these is not finished:
1. **It changes the output.** The adapter's own hook gives the live outline its key (`lm_kit.hook_key`), and with the config
   that enables it removed, it does not (`014`). Config keys you add need the same proof (or a `DOC_ONLY` entry).
2. **Stock outside.** Outside the area and the patches the hook matches nothing and the existing digests hold
   (`tools\check.py`: La Moneda off, Maipú off and on). A model must never move `in_area`.
3. **Wrong-key check.** No neighbouring outline in the fixture takes the key.
4. **Deterministic.** Drawing twice gives identical arrays; it draws at `full`, `lite`, `collision` without error on the live
   ring; `packs/scl/tests/landmarks/test_landmarks.py` runs every key on awkward synthetic rings by itself (collision closed
   and as tall as `height()`).
5. **Budget** per lod, **height** within the sourced range, **materials** exist.
6. **Tier.** Not in simple unless listed.
Run `.venv\Scripts\python.exe -m pytest -q` (the engine's `tests/` and the pack's `packs/scl/tests/`: all of it). Templates:
`test_scel.py` (a patch outside the area) and `test_plaza.py` (twelve landmarks inside: hook per key, not matched when moved
outside, none in the simple tier, budget and height per key, bands exist and belong to the plaza sheets). A neighbour in the
fixture may be another landmark of ours: assert it does not take one of THIS batch's keys, not that it takes none.

### 7. Render for review
Light first: `tools\render\landmark_scene.py --task <batch> --fixture <fixture> --group <name>=<key>[,<key>] --preview` (scene and
a Blender-free picture, for winding and massing). Blender (`--render --contact NN-name`) only through `tools\heavy.py`, never
while the game is open. Textures and cameras: `references/render-review.md`. Copy what is worth showing to
`docs/progress/NN-name/` (next free number), add a line to `docs/progress/README.md` (what, when, tool, "renders only, not seen
in the game"). Look at your own pictures and say what is wrong.

### 8. Hand over
Commit in small steps in the worktree, never push. After a pack change someone must run `adapter\apply.py` (tile cache
key `SCL_HASH`) and, for a new texture, the export; the install happens only when the user asks, with the game closed. Do
neither unless the brief says so.

### 9. Report (what the user reads)
What upstream already drew and what you added; triangles per lod; the tests; what you checked by looking (paths) and what only
the game can show (scale, collision feel, night look, far lod); what is a guess; what the user decides.

## Done when
- Steps 1-9 each have their output: the "upstream draws X, we add Z" line, a header comment with sources, a fixture, the YAML
  and any piece module, the six tests green and the whole suite green, budget numbers, renders in `docs/progress/`, a commit.
- No restricted data, no photo pixel, no traced outline anywhere.

## Must not
- Move `in_area`, add a patch, or add a comuna for one model; touch `urbiq/` (new piece types go in the pack's `code/landmarks/`).
- Use `random`, clocks or hand-typed positions of measured repeated parts.
- Install, push, or render with Blender while the game is open.
- Make a model for infrastructure (`018`).

## Ad hoc steps this procedure replaces
- A new `tools/render/<batch>_scene.py` per batch (11 near copies): use `landmark_scene.py`.
- Each batch's tests re-wrote ring conversion, `drawn()` and its own adapter matching: import `lm_kit.py` (older batches keep copies).
- Outlines from `tools/landmark_live.py`: use `tools/landmark_outlines.py` for new places.
- "Area" for a landmark was never tested; four landmarks outside the 14 comunas were drawn by accident. Now
  `urbiq.area.landmark_allowed` decides.

## Where things are
| What | Where |
|---|---|
| Landmark files, fields | `packs/scl/landmarks/`, `README.md` there |
| Piece types | `urbiq/landmarks/pieces.py` (docstring), the pack's `code/landmarks/pieces_*.py` |
| Tiles and band sheets | `packs/scl/sheets/`, `packs/scl/code/bands/` |
| Kit and trees | `urbiq/space_kit/`, `packs/scl/space/`, `tools/build_space_kit.py` |
| Outlines, patches | `tools/landmark_outlines.py`, `tools/landmark_area.py`, `urbiq/area.py` |
| Scenes and contact sheets | `tools/render/landmark_scene.py` |
| Test helpers | `packs/scl/tests/landmarks/lm_kit.py`; the airport's `test_scel.py` is the template |

## Status
- **Standard now:** the 9-step procedure and the six tests; `lm_kit.py`, `landmark_outlines.py`, `landmark_scene.py` are generic
  in shape. This skill is the most standardised in the playbook (written from 144 landmarks and checked by building the airport).
- **Santiago-wired:** the footprint source's pinned Overture release, `MAIN` paths in tools (`landmark_outlines.py`,
  `commons_refs.py` hard-code the MAIN checkout), the adapter's `landmark_of`, `tiers.yaml`, `area.yaml`, the plaza and airport
  templates. Piece modules live in `packs/scl/code/landmarks/` (loaded by `urbiq/landmarks/__init__.py`).
- **Gaps:** no per-landmark cost or priority is recorded; the same agent models and draws textures (no modeler / texture-designer
  split, no separate QA); the 11 older per-batch render scenes remain as history; the in-game checks (scale, collision, night)
  are manual.
- **A second city needs:** its own pack (`packs/<id>/landmarks/`, `tiers.yaml`, `area.yaml`), tools that take the checkout root
  instead of a hard-coded MAIN, and the same fixture/test helpers; the pieces and the procedure carry over unchanged.
