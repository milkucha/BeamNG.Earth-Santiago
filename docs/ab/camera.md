# Same free-camera pose for A/B screenshots

Console: the game's Lua console (`~`), context **GE** (game engine Lua, where `core_camera` lives).

**A. Print the pose** (any camera mode; reads the rendered camera). Prints one ready line B:

    local x,y,z=core_camera.getPositionXYZ() local a,b,c,d=core_camera.getQuatXYZW() print(string.format("core_camera.setPosRot(0,%.4f,%.4f,%.4f,%.6f,%.6f,%.6f,%.6f)",x,y,z,a,b,c,d))

**B. Restore it**: paste the printed line. It only works with the free camera active (Shift+C): `setPosRot` returns
without doing anything otherwise.

Also note the lat/lon the same spot teleports to, so the setup is the same:

    print(beamngEarth_core.status())   -- anchorKey in it; or: print(beamngEarth_api and beamngEarth_api.position())

## Procedure
1. Same setup (server env) and the same teleport each time: `beamngEarth_core.teleport(lat, lon)` (docs/ab/sites.md).
   The world's origin is the teleport's snapped anchor (geodesy.lua `snapAnchor`, line 266), so the same teleport gives
   the same x,y,z frame. A pose printed after a rebase (driving > the rebase distance away) is in another frame: take
   the pose right after the teleport, without driving off.
2. Wait until the tiles around the site are loaded (the car is set down and the status bar shows the place; the mod says
   "the place loads and the player is set down some seconds later", api.lua:208) before pasting B.
3. Shift+C (free camera), paste B, screenshot.

## Where each function comes from (game install `C:\Program Files (x86)\Steam\steamapps\common\BeamNG.drive`)
- `core_camera.getPositionXYZ` : lua/ge/extensions/core/camera.lua:1816 (exported 2140); reads `finalCameraData.pos`
- `core_camera.getQuatXYZW`    : camera.lua:1866 (exported 2146); reads `finalCameraData.rot`
- `core_camera.setPosRot(pid, px,py,pz, rx,ry,rz,rw)` : camera.lua:1761 (exported 2121); `pid` 0 = player; calls
  `setPosition` (1430) and `setRotation` (1363), both only act while the global camera is `free`
- The mod itself calls the same function: beamng_earth core.lua `M.moveCamera` (~line 505) `cam.setPosRot(0, x,y,z, q...)`

## Not verified
Nothing was run in the game. I did not check how the console echoes a multi-statement line (if `local` lines fail,
use three `print`-free statements with globals, e.g. drop `local`). Rotation is the quaternion, exact; FOV is not
saved (`core_camera.getFovDeg()` / `setFOV(0, deg)` camera.lua:1370 if you changed it).

## Saved camera poses (teleport to the site's lat/lon first, then Shift+C, then paste)

| Name | Teleport | Pose |
|---|---|---|
| centro_1 | -33.44, -70.64 | `core_camera.setPosRot(0,283.8498,270.6889,590.7309,-0.049938,0.043361,0.654193,0.753431)` |
| providencia_1 | -33.43, -70.62 | `core_camera.setPosRot(0,203.0309,236.8879,623.5811,0.056579,-0.046027,0.629380,0.773668)` |
| sanhattan_1 | -33.42, -70.60 | `core_camera.setPosRot(0,53.0408,-193.3298,734.8563,-0.073535,-0.004562,0.061745,-0.995369)` |
| las_condes_1 | -33.41, -70.55 | `core_camera.setPosRot(0,416.4010,191.5349,736.3955,0.159279,-0.087537,0.473615,0.861775)` |
| nunoa_1 | -33.45, -70.60 | `core_camera.setPosRot(0,357.0690,-79.0357,606.4896,-0.013925,0.014811,-0.728400,-0.684850)` |
| la_florida_1 | -33.51, -70.60 | `core_camera.setPosRot(0,-278.3250,-377.1552,615.1784,-0.043815,-0.175497,0.954215,-0.238233)` |
| estacion_central_1 | -33.45, -70.68 | `core_camera.setPosRot(0,111.0009,-48.2583,545.3865,-0.059105,-0.130433,0.901458,-0.408495)` |

The 14 poses used before 2026-12-02 (centro_lastarria ... estacion_central_street_3) are in git history (this file at ccb34a5).

## Photoshoot: all setups in one command
`tools/photoshoot.py` shoots stock, simple and complex in a row, switching the world server itself.

1. No world server running. In PowerShell, from the project folder: `.venv\Scripts\python.exe tools\photoshoot.py`.
   It copies `tools\ab_shots\abshots.lua` into the game's `mods\unpacked\abshots\` (fresh every run), starts the
   first setup's server and waits for the game, as long as it takes (a line a minute).
2. Start the game and load the BeamNG.Earth level (it connects to that server).
3. Paste in the GE console (`~`) the one line the script printed:
   `FS:mount('/mods/unpacked/abshots/') extensions.unload('abshots') extensions.abshots.photoshoot()`
   (works whether or not the extension was loaded before in this game session).

From then on it is unattended: every setup, every pose, the compare images (`compare\` next to the shots,
`tools/ab_compare.py`), and the server it started is stopped at the end. About 15 minutes a setup. Options:
`--setups stock,complex`, `--poses centro_1,nunoa_1`, `--from complex` (resume after a stop), `--no-compare`,
`--reload-level`. Ctrl+C stops cleanly (the server it started is stopped, the game's run is stopped). It refuses to
start while another world server holds the port. Server logs: `out\photoshoot\server_<setup>.log`.

Before each shot every BeamNG.Earth loading queue must be empty for 3 s, and `beamngEarth_api.ready()` true: the
server's load progress for the anchor (ground, roads & buildings, trees, distant land: done = wanted), the mod's
queues (`roads.queued`, roads `deleting`, `farfield.brief().queued` and `done`), and no
anchor or terrain request under way: the same sources as the mod's own loading line (`core.lua` loadLine,
`loadprogress.lua`). Downloads in flight are logged but not waited on (the world downloads almost all the time). The
mod's tree queue (`trees.status().pending`) counts far and empty tree tiles too and takes minutes to drain, so it
is waited on for at most 60 s (`TREE_GRACE`) once everything else is done; trees go in nearest the car first. After
3 minutes it shoots anyway, logs `WARNING ... shooting anyway` and `INCOMPLETE <setup> <pose>: <counts>`, and the
status file and the driver's output list those shots. Every `SHOT` line carries the queue counts.

`--reload-level`: after each server switch the extension reloads the level (`freeroam_freeroam.startFreeroamByName`,
game `lua/ge/extensions/freeroam/freeroam.lua`) instead of the 130 s hold. It stays loaded through that because
`photoshoot()` sets its unload mode to manual (`setExtensionUnloadMode`, game `lua/ge/main.lua`, as BeamNG.Earth's
own modScript does). It shoots once the level is back and ready (at least 20 s after the reload).

How it switches (read in `upstream/mod/.../beamngEarth/`): the driver stops the server (its whole process tree) and
starts the next one with `tools/play.py --setup`. The game survives that: `net.lua` reconnects every 2 s, and
`core.lua`'s hello handler resyncs the same origin with the new server and drops the old session's anchor tiles. The
building geotiles of the old session stay as orphans until the new server sends the same content again (kept: it is
identical), sends other content for them (replaced), or 120 s pass (`roads.lua` `ORPHAN_MAX_S`, `FAR_GEO_ORPHAN_S`).
So the extension starts a setup only 130 s after a new session's hello, then teleports to the first site. No level
reload is needed. Nothing is cached client-side across sessions: the server's shape files are per session
(`/temp/beamngEarth/<session>/`), and server-side each setup has its own tile cache (keyed on the `BNE_*` variables).
Channel: the driver writes `screenshots\ab\photoshoot_cmd.json`, the extension polls it once a second and writes
`photoshoot_status.json` (watching / waiting / running / done / failed / stopped).

First real run: the user's, on 2026-12-02 (stock, simple, complex; the `Santiago tiers` page at
`out/ab_tiers/index.html`). A few shots hit the 3-minute cap and may show unfinished trees.

## Automated run
`tools/ab_shots/abshots.lua` shoots all 7 poses by itself: for each pose it teleports (only when the teleport point
changes), waits for the world, switches to the free camera, places the camera, waits for the mod's tile queues to
empty, takes the screenshot. The poses are inside the file (same numbers as the table above).

Installed (no game files touched) as `%LOCALAPPDATA%\BeamNG\BeamNG.drive\current\mods\unpacked\abshots\lua\ge\extensions\abshots.lua`.
Copy it there again after editing the one in `tools/ab_shots/`.

**Paste in the GE console** (the sandboxed one is fine: it shares the game's globals), with the BeamNG.Earth level loaded
and the world ready, with the setup you want to shoot already switched on:

    FS:mount('/mods/unpacked/abshots/') extensions.abshots.run("complex")

The `FS:mount` makes the game see the new folder without a restart (the game itself does the same after unpacking a
mod); after a restart the folder is mounted by the game and the line can start at `extensions.abshots.run(...)`.
To reload an edited file: `extensions.unload('abshots')`, then paste again.

- Name: `run("<setup>")`. Files: `...\BeamNG.drive\current\screenshots\ab\<setup>_<pose>.png` (jpg if the game's
  screenshot format is jpg), e.g. `complex_centro_1.png`. Same name again overwrites.
- Some poses only: `run("complex", "centro_1,nunoa_1")`. Pose names: `extensions.abshots.list()`.
- Hide the UI for the instant of each shot: `run("complex", nil, {hideui=true})` (default keeps it, like the earlier shots).
- Already standing at the first pose's teleport point: `{here=true}` skips its teleport.
- Progress: console / `beamng.log`, lines `[abshots]`; each `SHOT <setup>_<pose> t=<time>` is logged as it is taken.
  `extensions.abshots.status()` says where it is.
- Time: 7 teleports, each followed by the strict loading check (at least 3 s settled, trees at most 60 s more, at most 3 min), then the shot.
- Stop: `extensions.abshots.stop()`. It also stops (and says why) when a teleport is refused or the free camera cannot be set.
- Leave the mouse and keyboard alone during the run; do not drive or move the free camera. A run leaves the free camera on
  (Shift+C to go back).
- If the world's origin moves during a pose (a rebase) the pose would be wrong: the run teleports again once, else skips
  that pose with a WARNING.
