---
name: archetypes
description: Define a city pack's building types (archetype files, their families, façade bands, roofs and palettes) from look-only references, and check them with renders and tests. Use when a pack needs its first set of archetypes or a type the rules cannot yet express (found while surveying zones).
---

# archetypes

An archetype is one building type of the city. The engine draws one quad per wall floor from a texture band, so detail
comes from the bands, not geometry (tile budget about 0.5 s and 5-13k triangles per 256 m tile, `docs/decisions/002`).
The engine adds no archetypes of its own (`docs/decisions/022`): a pack with none draws nothing. A pack's types are
three kinds of files, all inside `packs/<id>/`:

| What | File | Read by |
|---|---|---|
| The type | `archetypes/<name>.yaml` (file name = the archetype's key) | `urbiq.design.archetypes()`, validated at load |
| Its façade bands | `sheets/bne_urbiq_<id>_facade_<name>.yaml` (up to 8 bands of 512 px on a 2048 x 4096 sheet) | `urbiq/atlas.py` |
| How each band is drawn | `code/bands/<name>.py`, one `@band` function per band | `urbiq.textures` |

Field-by-field reference: `packs/scl/archetypes/README.md` and `packs/scl/sheets/README.md`. Read them; this skill
says how to decide what goes in them.

## Inputs
- The survey of `zones-and-rules` (era, floors, materials, use per zone and neighbourhood): what building types the
  city has, and where each is common.
- Look-only references (below) for each type.
- The rules that will pick the type (zone mixes, floors tiers). A new archetype is drawn in the game only once
  `rules.yaml` picks it, and that file belongs to `zones-and-rules`: say so in the hand-over.

## How many, and what is a type
Santiago has 21 archetypes in `packs/scl/archetypes/` (plus 12 older ones in `archetypes_v1/` for the simple-tier look).
The first set (the pilot, 12) was one day's work; nine more came with the outer comunas (`docs/scope/new_archetypes.md`).
Think in four groups by what the mesher needs to know:
- **Houses, 1-2 floors**: `suburban_house`, `casa_50s`, `poblacion_house`, `condo_house`, `colonial_row`, `rowhouse_1900`.
- **Walk-up and mid-rise blocks**: `bloque_walkup`, `social_block`, `midrise_res`, `neoclassic`, `modern_continuous`.
- **Towers**: `highrise_res`, `torre_residencial`, `glass_tower`, `brutalist_slab`.
- **Shops and sheds**: `commercial_low`, `strip_commercial`, `galpon`, plus `liber`, `jambo` (chain boxes) and
  `parish_church` (a church type the rules pick by class).
Start from what the survey says is common, not from what is photogenic. Add a type only when the output shows a footprint
class no existing type fits; a look that differs in detail is a family, not a type (`archetype_gap.md`: the missing
exposed-brick house became families of existing types and a sheet, not a new archetype).
A first simple-tier pack can stop at 8-12 types.

## What an archetype file holds
- `label` (words), `floors: [min, max]` (used only when the map gives neither floors nor height), `floor_h`,
  `ground_h` (metres).
- `families`: the looks a building can take, each with `name`, `weight`, `ground`, `upper`, `top`, `side` (band lists)
  and optional per-family `palette`, `roof`, `roof_look`, `pitch`, `continuous`. A building takes one family (weighted,
  by hash), then one ground and one top band; its upper floors take the `upper` variants floor by floor, the same floor
  on every wall so it reads continuous round a corner, never more than 2 in a row.
  Variants differ in incidental detail (a balcony, a closed shutter, an AC unit); families differ as a whole
  (punched windows against ribbon windows).
- `roof: [[shape, weight]...]` (flat, gabled, hipped), `pitch` in degrees, `roof_look: [[material, [tints]]...]`.
- `wall` (plain side-wall material) and `palette` (RGB 0..1 wall tints; the façade bands are drawn near-white and the
  tint is the vertex colour, so palette is where the city's colour lives); `cornice`, `parapet`, `balcony` (metres),
  `setback_top` (share of 6+ floor buildings with a set-back top), `continuous` (party walls blank).
- Mapping to the rest: **bands** give windows, doors, balconies, shopfronts; the **roof** fields give the roof the
  mesher builds; **`rules.yaml`** names the archetype in mixes and `families:` rows that pick a family by zone, year,
  area or comuna. `archetype_traits.yaml` (era range, material shares) lets neighbourhoods reweigh a mix; a type
  missing from it is never reweighed.
- Load-time checks (`urbiq/design.py` `validate`): all fields present; `families` non-empty; unique names; weight above
  0; `ground` and `upper` non-empty lists, `top` and `side` a list or `null`; every name a real band or `@tile`
  material (one or the other, not mixed); all `upper` variants (and all `side`) share `bays`, `w_m`, `h_m`. A bad file
  fails with its name and the problem.

## Deriving types from look-only references
References are for looking at. No photo pixel enters a texture, a test or git; draw a type from several references,
never one façade pixel for pixel (`docs/AGENT_BRIEF.md` "References", `docs/city_tool/PLAYBOOK.md` C3).
1. **Collect 6-10 references per type**: Wikimedia Commons (record file page URL, author, licence per file) and
   Mapillary (CC BY-SA; API v4 bbox queries of about 0.004 degrees; most frames are dashcam views down the road, expect
   to keep 15-20 %, and down-street frames show upper floors best). Token in a file, never in a URL or a log; a few
   requests per second; generic user agent. Keep `data/reference/<type>/index.json` (id, lat, lon, creator, licence,
   note) beside the images; `data/` is not in git.
2. **Write `observations.md`** (what repeats): bay width and rhythm, window proportion and proportion to wall, ground
   floor use, balconies and railings, cornice and parapet, roof form and material, colours, grime and weathering,
   what differs between examples. Findings from Santiago: `docs/progress/06-texture-AB-photo-references/observations.md`.
3. **Draw** the bands from the observations: real façades are weathered (streaks under sills and parapets, patched
   paint near the ground, cables, AC units), so draw wear in, not a clean grid. Glass, iron, wood and signs in their own
   colours, walls near-white. Deterministic: numpy and Pillow only, no host fonts, no text unless the brief is signs.
4. **Families share bays and window positions** and vary incidental detail so no detail repeats on every floor.
5. No photos at all? A simple tier works from general knowledge and the zone survey (Santiago's `v1` set: written
   blind of photos, `archetypes_v1/`); photo passes are the complex tier.

## Steps (one archetype)
1. Write `archetypes/<name>.yaml` and the sheet `sheets/bne_urbiq_<id>_facade_<name>.yaml` (`kind: bands`, bands in
   slot order, `h_m`, `w_m`, `bays`, `draw:` description). Never add bands to a shipped sheet; make a new sheet.
2. Write the band functions in `code/bands/<name>.py`; the module is loaded just by existing. Helpers: `_base.py`,
   `prims.py`.
3. Draw only your sheet at quarter scale and look:
   `.venv\Scripts\python.exe -m urbiq.textures --out out/textures --only bne_urbiq_<id>_facade_<name> --scale 0.25`
   (draw the other sheets the archetype names into the same folder once, or the whole set at `--scale 0.25`).
   Preview: `.venv\Scripts\python.exe -c "from urbiq.textures import preview; print(preview.archetype_preview('out/textures', '<name>'))"`
   (three buildings side by side in three palette tints); `contact_sheet.png` shows every band at true aspect.
4. Street-scale render: `tools/render/new_archetypes_scene.py --tex <dir> --out <dir> [--only a,b]` (a 20 m street
   of each, Blender, one process at a time through `tools/heavy.py`; `--no-render` writes only the OBJ).
   Copy the sheets worth keeping to `docs/progress/NN-<name>/` with a line in its README.
5. Tell the owner of `rules.yaml` which zone mixes and `families:` rows should name it; a type nobody picks is dead
   config (`zones-and-rules`).
6. Full texture export for installs is heavy (about 9-30 min): `python -m urbiq.textures --out out/textures`
   through `tools/heavy.py`, only when the user asks.

## Done when
- Renders: the preview and a street scene next to the references; state honestly what still looks wrong (scale of
  windows, too clean, wrong roof). Photo passes get an A/B against the earlier set (`tools/ab_texture_sheets.py`).
- Load and band tests: `.venv\Scripts\python.exe -m pytest tests\test_design.py tests\test_assets.py
  packs\scl\tests\test_new_archetypes.py tests\textures -q`. They check: every archetype loads and is deterministic
  (`design.make` twice equals), mapped floors or height win, choices vary with the seed, every band and material an
  archetype names exists, one file per archetype, every band fills its slot and repeats its bays.
- Per-pack test like `test_new_archetypes.py`: each new type's family names and sheets are pinned, a band exists for
  every name, the archetype draws at 1 and its max floors.
- Golden fixtures: `tests/test_golden.py` compares the classifier's and mesher's output on sampled real buildings
  with `native/fixtures/` (made by `tools/golden.py`). An archetype or rule change legitimately breaks it: rerun
  `tools/golden.py` (heavy-ish, `SCL_DATA` set), review the diff of the design rows, commit the fixtures; the Rust port
  must follow (`docs/rust_port/`).
- Dead config: every archetype is named by a rule; the `tests/test_dead_config.py` guard and
  `test_rules_zones.py` (every rule names an existing archetype) pass.
- Determinism: the same seed gives the same design on every run and machine (`docs/decisions/003`).
- Textures and meshes appear in game only after `adapter/apply.py` and an install; the look at driving speed and the
  scale of windows are for the user to check in the game.

## Must not
- Put photo pixels in a texture or the repo, or copy one façade pixel for pixel; use real brand logos or signage.
- Edit the engine, a shipped sheet, or another agent's archetype; rename a band (archetypes name bands).
- Add geometry for detail a band can show; exceed the tile budget.
- Use random numbers without a seed hash; use fonts from the host.
- Add a type nobody will pick, or a family key with no effect.

## Status
- Standard now: the archetype schema, loader validation, sheets and `@band` mechanism, previews, new-archetype render
  scene, determinism and slot tests, golden fixtures.
- Santiago-wired: every archetype and band (`packs/scl/code/bands/` has 20+ modules for façade bands and ~25 for
  landmarks; only the façade ones are this skill's); the reference lists (`data/reference/neoclassic`, `midrise_res`);
  names and palettes; the 12 `archetypes_v1` and the `BNE_URBIQ_TEX=v1` switch (the simple tier look).
- Santiago-wired in code: `design.ARCHETYPES_DIR` and the error text read `packs/scl/sheets/`; material names
  `bne_urbiq_scl_*` appear in archetype files (`wall`, `roof_look`); `urbiq/textures/preview.py` and
  `tools/render/new_archetypes_scene.py` list Santiago's six types; `tools/design_bins.py` and
  `archetype_traits.yaml` are Santiago tables.
- Gaps: no generator that proposes a first archetype set from the zone survey; no pack-level validator that every
  archetype is picked by a rule; no tool that fetches references (Mapillary and Commons are manual, agent-driven with
  `docs/AGENT_BRIEF.md`'s recipe); the reference `index.json` format is a convention, not checked; the brick-house gap
  shows archetype-level scoring tables can hide family-level looks.
- A second city needs: its own types from its survey, a copy of the schema checks per pack id, the sheet and band
  folders, and agents with a licence-aware reference recipe. Start from Santiago's structure, not its values.
