# Rules for agents working on this repo in parallel

Read `CLAUDE.md` first, then `docs/README.md`. Several agents work at the same time, each in its own git worktree.
These rules keep them from colliding and keep the machine usable. They are also the start of the playbook for doing
another city. The names: engine `urbiq/`, Santiago pack `packs/scl/`, materials `bne_urbiq_scl_*`, switches `BNE_URBIQ_*`
(`docs/decisions/023-naming.md`, applied 3 Dec).

**Smallest complete change.** Reuse what the repo already has before writing new code; no options, abstractions or
features nobody asked for; finish every caller, test and fixture the change touches. A known limit gets a code comment
`shortcut: <the limit>, <when to upgrade>`. End your report with one line on what you skipped or did not check.

## Where things are
- **MAIN** = the main checkout of this repo (the folder holding `data/`, `out/`, `upstream/` and `.venv/`; tools that
  need it read `SCL_MAIN`, else the repo root). Your worktree is a copy
  of the tracked files only. Everything gitignored exists only in MAIN:
  - Python: `MAIN\.venv\Scripts\python.exe`. Run it from your worktree root so `urbiq` and `packs/scl` are your copy.
  - `MAIN\data\` data and references (never in git). `MAIN\out\` generated files. Write your outputs to
    `MAIN\out\<your-task>\` and references to `MAIN\data\reference\<name>\`.
  - `MAIN\out\textures\` the current full-size textures (version of the last install).
  - `MAIN\upstream\` BeamNG.Earth v1.10.1-beta, patched. Read-only.
- Do not modify anything else in MAIN. Do not touch another agent's worktree.

## Your files
Your brief names the files you own. Edit only those, plus new files you create. Shared code
(`urbiq/model.py`, `urbiq/design.py`, `urbiq/atlas.py`, `urbiq/mesh/*`, `urbiq/textures/prims.py`, `canvas.py`,
`bands/_base.py`, `urbiq/landmarks/pieces.py`, `adapter/*`, existing tests) is not yours unless the brief says so:
put new helpers in your own modules, and describe any change you need in shared code in your report as an exact
snippet. New tests go in new test files.

## Heavy jobs
Several agents share the machine. The 8 GB RAM reserve is soft when the user isn't working; with the game open (game
and server take about 19 GB of 32 GB) run only light steps. Don't add timing or proof runs the brief didn't ask for.
- Iterate small: `python -m urbiq.textures --out <dir> --only <material> --scale 0.25` (see
  `packs/scl/sheets/README.md`).
- Anything heavy (a full-size sheet, Blender, a corridor build, anything over ~1.5 GB or a minute of all cores)
  goes through the lock, which waits its turn:
  `MAIN\.venv\Scripts\python.exe MAIN\tools\heavy.py -- <command...>`
- At most 2 processes of your own at a time. Blender: `C:\Program Files\Blender Foundation\Blender 5.0\blender.exe`,
  headless, always through the lock.

## References
- Reference photos are for looking at only. No photo pixels may enter any texture or the repo. Do not trace one
  façade pixel for pixel: draw the type from several references.
- Mapillary: API v4 `https://graph.mapillary.com/images` (`bbox=minLon,minLat,maxLon,maxLat`, small boxes of
  ~0.004°, `fields=id,geometry,compass_angle,captured_at,is_pano,creator,thumb_1024_url`, header
  `Authorization: OAuth <token>`). The token is the only line of `MAIN\data\mapillary_token.txt`: never print it,
  never put it in a URL or a file. User-Agent "santiago-reference/0.1", a few requests per second at most, cache
  API JSON under `MAIN\data\reference\_api\`. Most coverage is dashcam footage looking down the road: expect to
  keep 15-20 % of candidates; down-street frames are the best view of upper floors. Keep an `index.json` (id,
  lat, lon, creator, "CC BY-SA 4.0, Mapillary", a note) beside the images you keep.
- Wikimedia Commons: fine for reference; record file page URL, author and licence in the same way.
- Earlier references: `MAIN\data\reference\neoclassic\`, `midrise_res\`; findings in
  `docs/progress/06-texture-AB-photo-references/observations.md`.
- Landmark research (drawings, dimensions, photos), as far as it has got: `MAIN\data\landmark_refs\`.
- No personal details in any request.

## Textures
- Script-drawn only (numpy + Pillow), deterministic, no fonts from the host, no text unless your brief is about
  signs. Layout rules: `packs/scl/sheets/README.md`. Archetype rules: `packs/scl/archetypes/README.md`.
- A new sheet is a new file `packs/scl/sheets/bne_urbiq_scl_<name>.yaml` (8 bands of 512 px on 2048 x 4096) and a new
  module in `packs/scl/code/bands/`. New tile materials go in your own `packs/scl/sheets/tiles_<name>.yaml`
  (a file with a `tiles:` mapping), not in `tiles.yaml`.
- Wall surfaces near-white so the building's tint colours them; glass, iron, wood, signs, soot in their own
  colours. Real façades are weathered: streaks under sills and parapets, patched paint near the ground, AC
  units, cables. Variants of one family share bays, `w_m`, `h_m` and window positions, and differ in incidental
  things (an AC unit, a closed shutter, a glazed-in balcony, a plant), so no detail repeats on every floor.

## Quality bar
Look at your own output (Read tool) next to the references, at street-level scale, and iterate. Say honestly in
your report what still looks wrong.

Rules and data must reach the output: every new key in a rule or data file gets a test that changes it and sees the
output change (`tests/test_dead_config.py`), or a `DOC_ONLY` entry with the reason. Judge the classified or built
output, not a document.

## Commits and report
- Commit in your worktree branch: small commits, short imperative subject saying what changed ("Draw the
  Estación Central shed front"), a body only when the why is not obvious, no AI trailers, no co-author lines. Never
  push, never merge into main, never install into the game unless the brief says so.
- Keep `MAIN\.venv\Scripts\python.exe -m pytest -q` passing (the engine's `tests/` and the pack's `packs/scl/tests/`) in your worktree.
- Final report, under 350 words: what you made, files, what you verified by looking (paths of previews in
  `MAIN\out\<your-task>\`), exact snippets for any shared-code change you need, branch name and commits, weak
  spots, and anything the user should decide.
