---
name: render-review
description: Render a pack's tiles, sheets and landmarks offline, compare them with look-only references, and write "what looks wrong" findings. Use after any layer changes and before an install.
---

# render-review

## Purpose
Judge the output a pack produces, not the intent behind it: look at renders next to references at street-level scale and
report what is wrong, specifically enough that the owning role can fix it.

## Inputs
- A built pack state (worktree), textures (`out/textures/`, or placeholders), the layer or place under review.
- Look-only references (photos, Commons, Mapillary). They are viewed, never copied: no photo pixel enters a texture, the
  pack or the repo.

## Steps
1. Pick the cheapest render that answers the question:
   - Texture bands, one material: `python -m urbiq.textures --out <dir> --only <material> --scale 0.25` (light).
   - Current vs previous bands per archetype: `tools/ab_texture_sheets.py` (light).
   - A landmark group on its live outline: `tools/render/landmark_scene.py --task <t> --fixture <outlines.json> --group name=key,key`
     (no flag = OBJ scene and triangle counts; `--preview` = Blender-free picture, light; `--render` = Blender, heavy;
     `--contact NN-name` = contact sheet, also copied to `docs/progress/`).
   - A built row or block (OBJ from `urbiq.mesh`): `blender -b --factory-startup -P tools/render/render.py -- <scene.obj> --views street,aerial`
     (heavy). The other `tools/render/*.py` are per-batch scenes (kit, trees, Metro, front walls, archetypes).
   - In-game A/B across setups: `tools/photoshoot.py`, then `tools/ab_compare.py` (needs the game running and a human to
     load the level; ask first, about 15 min per setup).
2. Heavy renders (Blender, full-size sheets) go through the gate: `python tools/heavy.py -- <command>`. Never while the
   user's game is open.
3. Open each image (do not infer from file names). Check at street level (eye height about 1.5 m) and from the aerial
   view, beside 2-3 references of the same type.
4. Run the numeric checks that go with renders: `tools/lint_tiles.py` (paving, paint, kit, trees on carriageways, signs) and
   `tools/budget_report.py <dir>` (over a `tools/build_corridor.py` run) / `tools/budget_count.py` (triangles per tile against the upstream budget, about 5-13k per
   256 m tile).
5. Write findings with the template below. Copy renders worth keeping to `docs/progress/NN-name/` with one line in its
   README, and commit them.

## What to look for
- Repeats: the same detail on every floor or bay, identical neighbours. Variants share bays and window positions and differ
  only in incidental detail.
- Scale: floor height, doors and windows against a person-sized reference; lettering readable at distance.
- Weathering: streaks, patched paint near the ground, AC units, cables. Too clean reads as fake.
- Tint: wall surfaces near-white so the building tint colours them; glass, iron, wood in their own colours.
- Seams: band edges, stretched UVs, visible tiling on long walls.
- Geometry: flipped faces, z-fighting, roofs not meeting walls, holes at corners, trees or kit on carriageways.
- Massing: footprint, height and roof shape against the references; landmark silhouette at distance.
- Budget: detail should come from textures, not geometry.

Landmark scenes in detail (textures folder, cameras): `playbook/skills/landmarks/references/render-review.md`.

## Findings template
```
### <short title>            severity: blocks install | should fix | polish
- Where: <place / material / archetype / landmark key> (render file or coordinates)
- Sees: <what is visible, one or two sentences>
- Expected: <what the reference shows> (reference: <URL or id>, look-only)
- Likely owner: <role> / <file or rule to change>
- Verified by: <render path / lint output>
```
End the review with what was verified by renders and tests, and what only a human can verify in the game.

## Done when
- Every image cited was opened; findings use the template and each has an owner.
- Lint and budget checks ran for tile-level changes and their output is quoted.
- Renders are in `out/<task>/` (not in git) except those copied to `docs/progress/`.

## Must not
- Copy or trace reference pixels; commit large renders outside `docs/progress/`; run Blender or full-size sheets outside
  the heavy gate; judge from a description of the change instead of the output; edit the engine or the pack (it reports).

## Status
- Standard now: the offline render tools, lint and budget checks, the findings template.
- Santiago-wired: paths hardcoded in some per-batch `tools/render/*_scene.py`, the default folder of
  `tools/ab_compare.py`, the in-game poses (`docs/ab/sites.md`).
- A second city needs: its own outline fixtures, reference sets and photoshoot poses, with `landmark_scene.py` pointed at
  its pack.
