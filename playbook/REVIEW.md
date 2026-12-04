# Playbook review (3 Dec 2026)

State of each skill before the user's review. **Ready** = the procedure is complete and was carried out on Santiago;
**draft** = usable, but steps are manual or depend on Santiago-wired code in ways the skill can only describe;
**gap** = the skill mostly documents Santiago code that a pack cannot reuse. Every skill also waits on the engine
to-do list (`skills/pack-format/references/second-city.md`): no second pack id runs today.

Totals: 7 ready, 7 draft, 1 gap.

## Per skill
- **city-research** (approved by the user, 3 Dec: added local-source discovery, types as evidence supports; research
  files live in the pack). Sources, licences, the city as knowledge, what upstream does, `research.md` +
  `research.json`. No probe command or fill-rate tool: the agent counts by hand. Santiago has no `research.md`.
- **tier-plan** (approved by the user, 3 Dec: separate `plan.json` in the pack, kept current in merge commits;
  infrastructure in simple; custom must work: per-module switches are an engine to-do). Module catalogue with Santiago's costs, simple/complex/custom, `plan.md` + `plan.json`.
  Nothing reads `plan.json` yet; "custom" can only pick among the fixed switch setups.
- **pack-format** (approved by the user, 3 Dec: packs hold data and offline scripts only; landmark pieces become an
  engine library, `second-city.md` 1b). Layout table, scaffold (`tools/new_pack.py`), validator with engine-guard, tests. Default
  added: research and plan files live in the pack as documentation (the validator ignores them).
- **data-fetch** (draft). Area, OSM land use, footprints, Open Buildings heights, run-time files. Every pipeline
  script reads `packs/scl` and EPSG:32719. Fixed: removed citations of pipeline/report.py and open_buildings_compare.py
  (they no longer exist).
- **zones-and-rules** (approved by the user, 3 Dec: no blind predictions, no "never edit predictions" rule, no scoring
  step; steps are district sheet, neighbourhoods, zone grid, rules, automatic mix check; `use` / `material` rules are
  fed from the source plug-ins). `tools/check_mixes.py` names the step that took the buildings; the agent fixes the
  cause in pack data, or marks an allowed exception with a reason, or escalates after 3 tries. Santiago's old
  `docs/zones/knowledge_predictions.md` stays as history.
- **archetypes** (ready). Types, families, roofs, palettes from look-only references; load, band, golden tests.
- **facade-textures** (ready). Band sheets by script, walkthrough, night windows, tests.
- **landmarks** (ready). The 9-step procedure from 144 landmarks and the airport. Fixed: piece modules live in the
  pack's `code/landmarks/`; `budget_report.py` needs a corridor build dir. Replaces the old Claude Code skill "modeler".
- **add-place** (ready for Santiago). Rewritten to link `data-fetch` and `zones-and-rules` steps instead of repeating
  them; its role table now uses the playbook's role names.
- **vegetation** (draft). Tree mix by district over upstream's canopy trees, EZ-Tree shapes. Group names are
  hard-coded in `adapter/space.py`; waits on upstream #1545 / #1232.
- **public-space** (draft). Kit, paving, parks rules, generic A/B. Paving names and priorities live in the adapter.
- **commerce** (draft). Signs, parody brands, supermarkets. Chain regexes and the two supermarket types are code.
- **infrastructure** (gap). Metro viaduct, bridge railings, river colour, landmark-only patch. All but the patch are
  Santiago modules in `adapter/`.
- **render-review** (ready). Cheapest-render ladder, what to look for, findings template.
- **install-and-release** (ready for Santiago). Native build, apply, check, play, release, notices.

## Defaults applied (change any of them)
- Roles: `add-place` moved from modeler to zones-and-rules; `archetypes/` is written by texture-designer (who writes
  the matching sheets and bands), zones-and-rules reads it; data-engineer and integrator no longer list `pipeline/`
  or `adapter/` in `writes` (engine code, a separate engine task); every `writes` path is in pack-format's layout.
- `_agreements.md` stays in `playbook/agents/` (the underscore marks it as not a role).
- Metro and bridges: `bridges.yaml` belongs to public-space-builder (it has the `infrastructure` skill); `metro.json`
  is a pipeline output written by data-engineer.
- `plan.json` stays separate from `pack.yaml` (process vs identity).
- Claude Code: `tools/sync_skills.py` writes one stub per skill in `.claude/skills/` (same front matter, a pointer to
  the playbook file); a test fails when a stub is stale. `/modeler` is now `/landmarks`.

## Questions only the user can answer
1. Plan in `plan.json` (default) or in `pack.yaml`?
2. Research and plan files inside the pack (default) or under `docs/`?
3. Write Santiago's `research.md` and `plan.json` as the worked example (an agent task, about a day)?
4. Brand gap: a chain found in the data but missing from `brands.yaml` keeps its real name. Should the engine refuse
   it (engine change), or is "list every chain" in the skill enough?
5. An infrastructure role of its own, or keep Metro/bridges with public-space-builder (default)?
6. Emit upstream #1512's storefront pack format instead of `signs.json`?
7. Which second city, and which engine to-do items to do before it (`second-city.md` section 1 is the minimum)?
