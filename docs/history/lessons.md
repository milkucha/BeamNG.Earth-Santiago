# Lessons

> Note (2026-12-03): the restricted sources named below (the SII cadastre, the exposure model, the CMN register) were dropped and their files, tools and figures removed (`docs/decisions/028-no-restricted-sources.md`). What mentions them is history.

Mistakes we made and what we changed because of them. Add one when something goes wrong in a way the next agent could
repeat. Keep each to: what happened, why it mattered, what we do now.

**Work that never reached the game.** Area-wide runtime files were rebuilt in an agent's
worktree and in `out/area`, but main and the install kept an old set, so the
14 comunas classified with the default zone in game. Gitignored files don't travel with a merge.
*Now:* when work produces gitignored runtime files, copy them into MAIN's `scl/assets/` before the install and say so
in the report. Check what the runtime actually reads (`014`).

**Calibration that measured nothing.** The corrections went into the predictions document instead of the
rules the classifier reads, then the document was scored, so the score showed a gain that wasn't in the output.
*Now:* score the classified output (`tools/score_place.py`), never an intent document. Keep blind predictions blind.

**Config the code never read.** The 40 neighbourhoods had `era`, `materials` and `floors` fields that no code used.
They looked like knowledge in the game and changed nothing.
*Now:* `tests/test_dead_config.py`: every key changes the output in a test, or is listed in `DOC_ONLY` with a reason.

**A confounded comparison.** Rules written from Wikipedia seemed to score worse than the model's own knowledge. The
two sets covered different areas with different outlines. A controlled test on the same 28 areas showed no
difference (`012`).
*Now:* compare like with like (same areas, same outlines, one thing changed) before concluding.

**A claim from a biased subset.** "OSM finds most tower heights" was read from a count made only among buildings
that already had an OSM or Overture floor value, so it said little about the buildings with none (most of them).
*Now:* say how the sample was picked, and check a claim on the whole area or a random sample before it drives a
decision.

**Old tiles after a data change.** BeamNG.Earth caches built tiles under a key that hashes the server's top-level
`.py` files and the `BNE_*` variables. Our `scl/` tree (code and data) enters that key only through `SCL_HASH`, which
`adapter/apply.py` writes into the installed `server/santiago.py`. Files changed without rerunning `apply.py`, or
anything the key can't see, leave the game showing old tiles. One agent reported that the key ignores `scl/`
entirely; that misses `SCL_HASH`, but the safe habit is the same.
*Now:* after any change to `scl/` run `adapter/apply.py`. If in doubt, set `BNGE_SIM_BUMP=<new tag>` for the server or
delete `data/bne-cache/revisit/` with the server closed (`docs/ARCHITECTURE.md`, gotchas).

**An unasked measurement.** A brief included a full texture export just to time the incremental one. It cost an hour
and proved what was obvious.
*Now:* ask before adding timing or proof runs to a brief (`024`).

**A misread scope.** "Expand the area" was read as 20 new comunas, and an agent started fetching them before the user
saw the plan.
*Now:* restate a scope change in one line and get a yes before dispatching.

**Heavy jobs stalled behind the game.** `tools/heavy.py` waited 30+ minutes for 11 GB free while the game ran.
*Now:* the RAM reserve is soft when the user isn't working; with the game open run only light steps (`024`).

**A landmark with no area test.** `landmark_of` matched footprints anywhere, so four landmarks outside the 14 comunas
(Hipódromo, Templo Votivo, a Cementerio hemicycle) were drawn although 006 says nothing changes outside. Found while
adding the airport, whose polygon had no effect for the same reason.
*Now:* `scl.area.landmark_allowed` decides (the area, a landmark-only patch, or the `outside_landmarks` list that keeps the
four as they were), and a test removes each config key and sees the output change (`025`).
