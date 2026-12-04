-- abshots: automated A/B screenshots for the Santiago poses (docs/ab/camera.md "Saved camera poses").
-- GE Lua extension. Not part of the game install or of BeamNG.Earth; it lives in
-- <user folder>/mods/unpacked/abshots/lua/ge/extensions/abshots.lua (a copy is kept in tools/ab_shots/).
--
--   FS:mount('/mods/unpacked/abshots/') extensions.abshots.run("complex")
--
--   extensions.abshots.run(setup, only, opts)
--       setup: file prefix, files are <user folder>/screenshots/ab/<setup>_<pose>.png
--       only:  nil (all 7), "centro_1,nunoa_1", or a table of pose names
--       opts:  { hideui = true, ext = "png"|"jpg", settle = 3, here = true }
--              hideui: hide the game UI for the instant of each shot (default: UI stays, like the earlier shots)
--              settle: least seconds after placing the camera (default 3; far poses get more)
--              here:   the first pose's teleport is where you already are: do not teleport for it
--   extensions.abshots.stop()     stop at once (restores the UI)
--   extensions.abshots.status()   where the run is
--   extensions.abshots.list()     the pose names
--   extensions.abshots.photoshoot()   watch for tools/photoshoot.py's commands (all setups in one go)
local M = {}
local LOG = 'abshots'

-- name, teleport {lat, lon}, camera {x, y, z}, quaternion {x, y, z, w}. A pose is valid only after its own teleport.
-- The 2026-12-02 set (docs/ab/new_poses.md): one teleport per pose, the anchors as the game log reports them.
local POSES = {
  { 'centro_1', { -33.44, -70.64 }, { 283.8498, 270.6889, 590.7309 }, { -0.049938, 0.043361, 0.654193, 0.753431 } },
  { 'providencia_1', { -33.43, -70.62 }, { 203.0309, 236.8879, 623.5811 }, { 0.056579, -0.046027, 0.629380, 0.773668 } },
  { 'sanhattan_1', { -33.42, -70.60 }, { 53.0408, -193.3298, 734.8563 }, { -0.073535, -0.004562, 0.061745, -0.995369 } },
  { 'las_condes_1', { -33.41, -70.55 }, { 416.4010, 191.5349, 736.3955 }, { 0.159279, -0.087537, 0.473615, 0.861775 } },
  { 'nunoa_1', { -33.45, -70.60 }, { 357.0690, -79.0357, 606.4896 }, { -0.013925, 0.014811, -0.728400, -0.684850 } },
  { 'la_florida_1', { -33.51, -70.60 }, { -278.3250, -377.1552, 615.1784 }, { -0.043815, -0.175497, 0.954215, -0.238233 } },
  { 'estacion_central_1', { -33.45, -70.68 }, { 111.0009, -48.2583, 545.3865 }, { -0.059105, -0.130433, 0.901458, -0.408495 } },
}

-- waits, in seconds of real time (dtReal)
local READY_HOLD = 2.0   -- beamngEarth_api.ready() true this long in a row after a teleport
local READY_CAP = 180    -- stop waiting for a teleport after this (3 min)
local POST_READY = 5.0   -- more time after ready: near tiles, trees, roads
local QUIET_HOLD = 3   -- the mod's queues (far tiles, roads, trees) empty this long (they can pause between batches)
local OUT_DIR = 'screenshots/ab/'
local FILE_CAP = 20      -- wait this long for the screenshot file

local run = nil          -- the run in progress, or nil

-- (log goes to beamng.log and the console; print only shows in the sandboxed console during the pasted line itself)
local function say(msg)
  log('I', LOG, msg)
end

local function earth() return rawget(_G, 'beamngEarth_core'), rawget(_G, 'beamngEarth_api') end

local function dist(p) return math.sqrt(p[3][1] ^ 2 + p[3][2] ^ 2) end

local function earthReady()
  local _, api = earth()
  if not api then return false end
  local ok, v = pcall(api.ready)
  return ok and v == true
end

local function anchorId()
  local core = earth()
  if not (core and core._state) then return nil end
  local ok, st = pcall(core._state)
  return ok and st and st.anchorId or nil
end

-- Everything BeamNG.Earth still has to load, from the same sources as its own loading line (core.lua loadLine,
-- loadprogress.lua): the server's load_progress for this anchor (ground, roads & buildings, trees, distant land: tiles
-- done of wanted), what the mod still has to place (roads.queued: meshes to create and walk; trees pending; far tiles
-- queued and farfield not done), meshes still to delete, and no anchor / terrain request under way.
-- Returns busy (bool) and a one-line summary of the counts.
local function queues()
  local busy, parts = false, {}
  local function add(name, v, isBusy)
    parts[#parts + 1] = name .. '=' .. tostring(v)
    if isBusy then busy = true end
  end
  local core = earth()
  local st = core and core._state and select(2, pcall(core._state))
  if type(st) == 'table' then
    local lp = st.loadProgress
    if type(lp) == 'table' and lp.anchorId == st.anchorId then
      for _, k in ipairs({ 'ground', 'roads', 'trees', 'far' }) do
        local p = lp[k]
        if type(p) == 'table' and tonumber(p[1]) and tonumber(p[2]) then
          add(k, p[1] .. '/' .. p[2], tonumber(p[1]) < tonumber(p[2]))
        end
      end
      if type(lp.net) == 'table' then add('downloads', tonumber(lp.net[1]) or 0, false) end  -- (logged only: never 0 for long)
    else
      add('progress', 'none', true)       -- (no counts from the server for this anchor yet)
    end
    add('anchorReq', st.pending and st.pending.purpose or '-', st.pending ~= nil)
    add('terrainReq', st.terrainPending and 'yes' or '-', st.terrainPending ~= nil)
  end
  local okR, R = pcall(require, 'beamngEarth/roads')
  if okR and R then
    local q = R.queued and R.queued() or 0
    add('roadsQ', q, q > 0)
    local okS, rs = pcall(R.status)
    if okS and rs then add('deleting', rs.deleting or 0, (rs.deleting or 0) > 0) end
  end
  local okT, ts = pcall(function() return require('beamngEarth/trees').status() end)
  -- trees.status().pending counts every unfinished or EMPTY tree tile out to ~1.5 km, so it climbs into the thousands
  -- and takes minutes. Trees are placed nearest the car first (trees.lua pass order), 250 a frame, so the ones in view
  -- are in within seconds of everything else settling: treesQ is waited on for TREE_GRACE s at most after that.
  local treesBusy = false
  if okT and ts then add('treesQ', ts.pending or 0, false); treesBusy = (ts.pending or 0) > 0 end
  local okF, ff = pcall(function() return require('beamngEarth/farfield').brief() end)
  if okF and ff then add('farQ', (ff.queued or 0) .. (ff.done == false and ' (not done)' or ''),
    (ff.queued or 0) > 0 or ff.done == false) end
  return busy, table.concat(parts, ' '), treesBusy
end

local TREE_GRACE = 60  -- s: the longest the tree queue is waited on once everything else is done (see queues)
local quietCache = { t = -1, busy = true, text = '', restSince = nil }
local function quiet(now)
  if now - quietCache.t >= 0.5 then       -- (status() walks every tile: twice a second is enough)
    local rest, text, trees = queues()
    if rest then quietCache.restSince = nil elseif not quietCache.restSince then quietCache.restSince = now end
    quietCache.busy = rest or (trees and now - quietCache.restSince < TREE_GRACE)
    quietCache.text = text
    quietCache.t = now
  end
  return not quietCache.busy
end

local function setUi(visible)
  if ui_visibility and ui_visibility.set then pcall(ui_visibility.set, visible) end
end

local lastResult = nil   -- { setup, shots, why } of the last run (the photoshoot's status)

local function finish(why)
  if not run then return end
  if run.uiHidden then setUi(true) end
  lastResult = { setup = run.setup, shots = run.shots, why = why, incomplete = run.incomplete }
  for _, s in ipairs(run.incomplete) do say('INCOMPLETE ' .. run.setup .. ' ' .. s) end
  say(string.format('%s: %d shot(s) in %.0f s. Files: %s%s_<pose>.%s under %s', why, run.shots, os.clock() - run.t0,
    OUT_DIR, run.setup, run.ext, tostring(FS:getUserPath())))
  run = nil
end

local function camPos()
  if core_camera and core_camera.getPositionXYZ then
    local ok, x, y, z = pcall(core_camera.getPositionXYZ)
    if ok then return x, y, z end
  end
end

-- freeze the clock at opts.clock ("HH:MM", default 09:30): the game's time is 0 at noon, 0.5 at midnight
-- (ge_utils.lua:701, celestial.lua:316); play=false stops it (environment.lua:767)
local function freezeClock(opts)
  if not (core_environment and core_environment.setTimeOfDay) then return end
  local h, m = tostring(opts.clock or '09:30'):match('^(%d+):(%d+)$')
  if not h then return end
  core_environment.setTimeOfDay({ time = ((tonumber(h) * 3600 + tonumber(m) * 60) / 86400 + 0.5) % 1, play = false })
end

local function applyPose(p)
  local c, q = p[3], p[4]
  core_camera.setPosRot(0, c[1], c[2], c[3], q[1], q[2], q[3], q[4])
end

local function nextPose()
  run.i = run.i + 1
  local p = run.list[run.i]
  if not p then return finish('done') end
  run.pose, run.t, run.tries = p, 0, 0
  run.phase = (p[2] ~= run.at) and 'teleport' or 'cam'
  say(string.format('[%d/%d] %s%s', run.i, #run.list, p[1], run.phase == 'teleport' and ' (teleport first)' or ''))
end

-- the world's origin moved (a rebase): the saved pose is in the old frame, so teleport again (once), else skip
local function originMoved(r, p)
  r.tries = r.tries + 1
  if r.tries > 1 then
    say('WARNING: the origin moved twice for ' .. p[1] .. '; skipping it')
    return nextPose()
  end
  say('the origin moved (rebase); teleporting again for ' .. p[1])
  r.at, r.phase, r.t = nil, 'teleport', 0
end

local function step(dt)
  local r = run
  r.t = r.t + dt
  r.clock = r.clock + dt
  local p = r.pose
  local ph = r.phase
  if ph == 'teleport' then
    local core = earth()
    if not core then return finish('stopped: BeamNG.Earth is not loaded') end
    local ok, res = pcall(core.teleport, p[2][1], p[2][2], 'abshots', { record = false })
    if not ok or not res then return finish('stopped: teleport to ' .. p[2][1] .. ', ' .. p[2][2] .. ' refused: ' .. tostring(res)) end
    r.at, r.phase, r.t, r.readyFor = p[2], 'teleporting', 0, 0
  elseif ph == 'teleporting' then
    if r.t >= 1 and earthReady() then r.readyFor = r.readyFor + dt else r.readyFor = 0 end
    if r.readyFor >= READY_HOLD then
      r.phase, r.t = 'postready', 0
    elseif r.t > READY_CAP then
      say('WARNING: the world was not ready after ' .. READY_CAP .. ' s; going on anyway')
      r.phase, r.t = 'postready', 0
    end
  elseif ph == 'postready' then
    if r.t >= POST_READY then r.anchor, r.phase, r.t = anchorId(), 'cam', 0 end
  elseif ph == 'cam' then
    if not (core_camera and commands and commands.isFreeCamera and commands.setFreeCamera) then
      return finish('stopped: no camera API')
    end
    if not commands.isFreeCamera() then commands.setFreeCamera() end
    r.phase, r.t = 'cam2', 0
  elseif ph == 'cam2' then
    if not commands.isFreeCamera() then
      if r.t > 2 then return finish('stopped: could not switch to the free camera') end
      return
    end
    if r.anchor and anchorId() ~= r.anchor then return originMoved(r, p) end
    applyPose(p)
    r.phase, r.t, r.quietFor, r.said = 'settle', 0, 0, 0
    r.settleMin = (r.opts.settle or 3) + 4 * dist(p) / 1000     -- far poses: more time
    r.settleCap = r.opts.cap or 180    -- wait for the queues up to 3 min (opts.cap to change)
    quietCache.t = -math.huge          -- (counts taken afresh after the camera moved)
  elseif ph == 'settle' then
    -- keep the pose (the mod can move a free camera it takes for the player)
    local x, y, z = camPos()
    local c = p[3]
    if x and (x - c[1]) ^ 2 + (y - c[2]) ^ 2 + (z - c[3]) ^ 2 > 0.25 then applyPose(p) end
    -- (ready() too: no teleport under way, the ground in)
    if quiet(r.clock) and earthReady() then r.quietFor = r.quietFor + dt else r.quietFor = 0 end
    if r.t - (r.said or 0) >= 15 then
      r.said = r.t
      say(string.format('  still loading %s: %.0f s  %s', p[1], r.t, quietCache.text))
    end
    if r.anchor and anchorId() ~= r.anchor then return originMoved(r, p) end
    if r.t >= r.settleMin and (r.quietFor >= QUIET_HOLD or r.t >= r.settleCap) then
      if r.quietFor < QUIET_HOLD then
        say(string.format('WARNING: still loading at %s after %.0f s, shooting anyway: %s', p[1], r.t, quietCache.text))
        r.incomplete[#r.incomplete + 1] = p[1] .. ': ' .. quietCache.text
      end
      r.queuesAtShot = quietCache.text
      applyPose(p)
      freezeClock(r.opts)     -- (again before each shot: a teleport or reload may reset the clock)
      if r.opts.hideui ~= false then setUi(false); r.uiHidden = true end
      r.phase, r.t = 'shot', 0
    end
  elseif ph == 'shot' then
    if r.t < 0.5 then return end     -- (a few frames with the UI gone and the pose applied)
    local name = r.setup .. '_' .. p[1]
    r.rel = OUT_DIR .. name
    r.file = r.rel .. '.' .. r.ext
    local sx, sy, sz = camPos()
    say(string.format('SHOT %s  t=%s  cam=%.1f,%.1f,%.1f  queues: %s', name, os.date('%Y-%m-%d %H:%M:%S'), sx or 0,
      sy or 0, sz or 0, tostring(r.queuesAtShot)))
    if FS:fileExists(r.file) then FS:removeFile(r.file) end
    screenshot.doScreenshot(nil, nil, r.rel, r.ext)
    r.phase, r.t = 'writing', 0
  elseif ph == 'writing' then
    if FS:fileExists(r.file) then
      r.phase, r.t = 'after', 0
    elseif r.t > FILE_CAP then
      r.tries = r.tries + 1
      if r.tries > 2 then
        say('WARNING: no file for ' .. r.file .. '; skipping it')
        if r.uiHidden then setUi(true); r.uiHidden = false end
        return nextPose()
      end
      r.phase, r.t = 'shot', 0.5    -- retry (a shot is ignored while another is still in progress)
    end
  elseif ph == 'after' then
    if r.t >= 1.0 then              -- (the capture job closes just after the file appears)
      r.shots = r.shots + 1
      if r.uiHidden then setUi(true); r.uiHidden = false end
      nextPose()
    end
  end
end

-- Photoshoot (tools/photoshoot.py): the driver restarts the world server in each setup and writes a command file; this
-- polls it and writes a status file. The game reconnects by itself (net.lua, every 2 s) and the mod resyncs to the new
-- server (core.lua hello). Old-session building tiles the new server does not send again stay as orphans for up to
-- 120 s (roads.lua ORPHAN_MAX_S / FAR_GEO_ORPHAN_S), so a run starts only FRESH_HOLD after a new session's hello.
local CMD_FILE = OUT_DIR .. 'photoshoot_cmd.json'
local STATUS_FILE = OUT_DIR .. 'photoshoot_status.json'
local FRESH_HOLD = 130
local watch = nil        -- { poll, session, age, doneSession, job }

local function session()
  local core = earth()
  if not (core and core._state) then return nil end
  local ok, st = pcall(core._state)
  return ok and st and st.sessionId or nil
end

local function writeStatus(t)
  t.at = os.date('%Y-%m-%d %H:%M:%S')
  jsonWriteFile(STATUS_FILE, t, false, nil, true)
end

local function watchStep(dt)
  local w = watch
  local sid = session()
  if sid ~= w.session then w.session, w.age = sid, 0 else w.age = w.age + dt end
  local job = w.job
  if job and job.state == 'running' and not run then
    w.doneSession, job.state = w.session, 'done'
    writeStatus({ id = job.id, state = 'done', setup = job.setup, shots = lastResult and lastResult.shots or 0,
      why = lastResult and lastResult.why or '?', incomplete = lastResult and lastResult.incomplete or {} })
  elseif job and job.state == 'waiting' and job.reload and w.doneSession and not job.reloadT and sid
      and sid ~= w.doneSession then
    -- --reload-level: a fresh level instead of the orphan hold (freeroam.lua startFreeroamByName -> core_levels.startLevel;
    -- this extension stays loaded: unload mode 'manual', set in M.photoshoot)
    say('photoshoot: reloading the level for the new server')
    job.reloadT = 0
    freeroam_freeroam.startFreeroamByName('beamng_earth')
  elseif job and job.state == 'waiting' and job.reloadT then
    job.reloadT = job.reloadT + dt
    if job.reloadT >= 20 and earthReady() then job.reloadT, job.reload = nil, false; w.doneSession = nil end
  elseif job and job.state == 'waiting' and not job.reload and sid and sid ~= w.doneSession
      and (w.doneSession == nil or w.age >= FRESH_HOLD) and earthReady() then
    if M.run(job.setup, job.only, job.opts) then
      job.state = 'running'
      writeStatus({ id = job.id, state = 'running', setup = job.setup })
    else
      job.state = 'failed'
      writeStatus({ id = job.id, state = 'failed', setup = job.setup, why = 'run refused (see the log)' })
    end
  end
  w.poll = w.poll + dt
  if w.poll < 1 then return end
  w.poll = 0
  local cmd = jsonReadFile(CMD_FILE)
  if type(cmd) ~= 'table' or cmd.id == nil or (job and job.id == cmd.id) then return end
  if cmd.stop then
    if run then finish('stopped by the photoshoot') end
    w.job = { id = cmd.id, state = 'stopped' }
    writeStatus({ id = cmd.id, state = 'stopped' })
    return
  end
  if run then return end   -- (a run started by hand: the command waits for it)
  w.job = { id = cmd.id, setup = tostring(cmd.setup or ''), only = cmd.only, opts = type(cmd.opts) == 'table' and cmd.opts or {},
    state = 'waiting', reload = cmd.reload == true and w.doneSession ~= nil }
  say(string.format('photoshoot: command %s, setup "%s": waiting for a new server session, then %d s', tostring(cmd.id),
    w.job.setup, FRESH_HOLD))
  writeStatus({ id = cmd.id, state = 'waiting', setup = w.job.setup })
end

function M.onUpdate(dtReal)
  if run then
    local ok, err = pcall(step, dtReal or 0)
    if not ok then
      log('E', LOG, 'run aborted: ' .. tostring(err))
      finish('aborted by an error')
    end
  end
  if watch then
    local ok, err = pcall(watchStep, dtReal or 0)
    if not ok then log('E', LOG, 'photoshoot watch error: ' .. tostring(err)) end
  end
end

-- Watch for tools/photoshoot.py's commands (until photoshoot(false) or the extension is unloaded).
function M.photoshoot(on)
  if on == false then watch = nil; say('photoshoot: off'); return end
  if not FS:directoryExists(OUT_DIR) then FS:directoryCreate(OUT_DIR, true) end
  local sid = session()
  -- (kept loaded across a level reload: main.lua setExtensionUnloadMode, as BeamNG.Earth's modScript does)
  setExtensionUnloadMode('abshots', 'manual')
  -- (the command already in the file is the driver's first one: tools/photoshoot.py writes it before this is pasted)
  watch = { poll = 0, session = sid, age = 0, doneSession = nil }
  writeStatus({ state = 'watching' })
  say('photoshoot: watching ' .. CMD_FILE .. ' under ' .. tostring(FS:getUserPath()) .. '. Now run tools/photoshoot.py')
end

function M.list()
  local t = {}
  for _, p in ipairs(POSES) do t[#t + 1] = p[1] end
  return table.concat(t, ', ')
end

function M.status()
  if not run then return 'idle' end
  return string.format('%s: pose %d/%d %s, phase %s, %.0f s', run.setup, run.i, #run.list,
    run.pose and run.pose[1] or '-', run.phase, run.t)
end

function M.stop()
  if run then finish('stopped by the user') else say('nothing running') end
end

function M.run(setup, only, opts)
  if run then say('already running (' .. M.status() .. '); extensions.abshots.stop() first'); return false end
  setup = (tostring(setup or ''):gsub('[^%w_%-]', '_'))
  if setup == '' then say('usage: extensions.abshots.run("setupname" [, "pose1,pose2"] [, {hideui=true}])'); return false end
  if type(only) == 'table' and not only[1] and opts == nil then only, opts = nil, only end  -- run("x", {hideui=true})
  local set
  if type(only) == 'string' then
    set = {}
    for n in only:gmatch('[^,%s]+') do set[n] = true end
  elseif type(only) == 'table' then
    set = {}
    for _, n in ipairs(only) do set[n] = true end
  end
  local list = {}
  for _, p in ipairs(POSES) do if not set or set[p[1]] then list[#list + 1] = p end end
  if #list == 0 then say('no such pose. Poses: ' .. M.list()); return false end
  local core, api = earth()
  if not (core and api) then say('BeamNG.Earth is not loaded (no beamngEarth_core / beamngEarth_api)'); return false end
  if not earthReady() then say('the BeamNG.Earth world is not ready (level loaded, a teleport finished?)'); return false end
  if not (screenshot and screenshot.doScreenshot) then say('no screenshot module'); return false end
  opts = type(opts) == 'table' and opts or {}
  local ext = opts.ext
  if not ext then
    local f = tostring(settings and settings.getValue and settings.getValue('screenshotFormat') or ''):lower()
    ext = (f == 'jpg' or f == 'jpeg') and 'jpg' or 'png'
  end
  if not FS:directoryExists(OUT_DIR) then FS:directoryCreate(OUT_DIR, true) end
  freezeClock(opts)
  run = { setup = setup, list = list, i = 0, t = 0, shots = 0, clock = 0, incomplete = {}, ext = ext, opts = opts, t0 = os.clock(), phase = 'idle',
    at = opts.here and list[1][2] or nil }
  say(string.format('run "%s": %d pose(s) -> %s%s_<pose>.%s under %s. Stop: extensions.abshots.stop()', setup, #list,
    OUT_DIR, setup, ext, tostring(FS:getUserPath())))
  nextPose()
  return true
end

return M
