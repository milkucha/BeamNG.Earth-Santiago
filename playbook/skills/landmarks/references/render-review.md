# Render for review (step 7 of the landmarks skill)

- `.venv\Scripts\python.exe tools\render\landmark_scene.py --task <batch> --fixture packs/scl/tests/landmarks/<batch>_outlines.json
  --group <name>=<key>[,<key>] --preview` writes the scene and a Blender-free picture. Light: use it while the machine is busy,
  and for winding and massing.
- The scene tool reads textures from `--textures` (default `out/textures` of the main checkout, which was EMPTY on 3 Dec) and
  passes it to `render.py` as `--tex`; before, `render.py` looked in the worktree's own `out/textures`, found nothing and drew flat
  grey. Make a per-task folder with only what the batch uses: list the materials with `lm_kit.drawn(key, ring, "full").materials`,
  then `python -m urbiq.textures --out out/<task>/tex --scale 0.5 --no-previews --only <material> ...` (1 min for 15 materials)
  and pass `--textures out/<task>/tex`.
- Cameras: `--cam name=lat,lon,h,lat,lon,h[,lens]` puts a camera on the real map (an eye in the plaza, a target on the front);
  `--views <prefix,...>` renders only those. Neighbours under 80 m2 (kiosks, benches) are left out of the scene so they do not
  block the view.
- Blender: `.venv\Scripts\python.exe tools\heavy.py -- <python> tools\render\landmark_scene.py ... --render --contact NN-name` adds
  street and aerial views with the real textures and the contact sheet. The game open means no room: run only `--preview` then.
  `tools\heavy.py` waits for 11 GB free. On 3 Dec the user said not to wait, and a 12-landmark render with 8 cameras took about a
  minute, so it was run directly, one at a time, after checking that `data/.heavy.lock` did not exist (the RAM reserve is soft when
  the user is not working, `docs/decisions/024`).
- Copy what is worth showing to `docs/progress/NN-name/` (next free number), add a line to `docs/progress/README.md` (what, when,
  tool, "renders only, not seen in the game"). Look at your own pictures and say what is wrong.
