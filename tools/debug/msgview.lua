-- In-game String Viewer for Doki Doki Majo Shinpan! (NDS, A3BJ).
-- Boots cold, warps into CProcAdvTalk (talk_ch1), waits for the real CMsgWindow
-- to open, then injects each string from BLOCK into CMsgWindow and CharaName
-- nameplate, triggers the game's own NNS_G2d redraw (0x020C7E9C = 1), captures
-- a screenshot (when SHOTS_ON ~= 0), and logs "TEXT <id>" for textcover.py.
--
-- Vars:
--   BLOCK    = path to TSV file with lines: id<TAB>speaker_id<TAB>hex_bytes
--   SHOTS_ON = 1 (default) to save s000001.png.. per string; 0 for log-only
--   SETTLE   = frames to wait per string before shooting (default 3)
-- Lua 5.1 safe (DeSmuME).

local function peek(a) return memory.readbyte(a) end
local function peek16(a) return memory.readword(a) end
local function peek32(a) return memory.readdword(a) end
local function poke(a, v) memory.writebyte(a, v) end
local function poke16(a, v) memory.writeword(a, v) end
local function poke32(a, v) memory.writedword(a, v) end

local PROC_CUR     = 0x021D0A50
local PROC_PTR     = 0x021D0A54
local SAV_CHARALV  = 0x021DA860
local SAV_DAY      = 0x021DA919
local SAV_TIME     = 0x021DA91A
local SAV_CHAPTER  = 0x021DA91B
local RT_ROOM      = 0x021DA924
local RT_USEGTIME  = 0x021DA928
local RT_OVRTIME   = 0x021DA92C
local RT_SCENEIDX  = 0x021DA92D
local TEXT_DIRTY   = 0x020C7E9C -- SetTextDirty(1) flag checked by CMsgWindow::Draw

local P_LOGO    = 0x02
local P_ADVTALK = 0x04

if not BLOCK or BLOCK == "" then
  error("msgview.lua: pass --var \"BLOCK=[[path/to/block.tsv]]\"")
end

local entries = {}
for line in io.lines(BLOCK) do
  local l = line:gsub("\r$", "")
  if l ~= "" and not l:match("^#") then
    local id, spk, hex = l:match("^([^\t]+)\t(%d+)\t([0-9a-fA-F]*)$")
    if not id then error("msgview.lua: bad line: " .. l) end
    local bytes = {}
    for h in hex:gmatch("%x%x") do
      bytes[#bytes + 1] = tonumber(h, 16)
    end
    entries[#entries + 1] = { id = id, spk = tonumber(spk), bytes = bytes }
  end
end
if #entries == 0 then error("msgview.lua: empty BLOCK " .. BLOCK) end

local shots_on = (SHOTS_ON == nil) or (SHOTS_ON ~= 0)
local settle = SETTLE or 3

local state = "boot" -- boot -> wait_box -> show -> wait_draw -> done
local safe_ticks = 0
local idx = 1
local wait_left = 0

local function inject(ptr, ent)
  local smgr = ptr + 0x214
  local mwin = ptr + 0x310
  local n = #ent.bytes
  if n > 127 then n = 127 end

  -- Write string bytes + NUL terminator into both 128-byte buffers
  for i = 1, n do
    local b = ent.bytes[i]
    poke(mwin + 0x04 + i - 1, b)
    poke(mwin + 0x84 + i - 1, b)
  end
  poke(mwin + 0x04 + n, 0)
  poke(mwin + 0x84 + n, 0)
  if shots_on then
    for i = 0, 119, 4 do
      poke32(mwin + 0x104 + i, 0)
    end
  end
  poke32(mwin + 0x17C, n) -- full length
  poke32(mwin + 0x188, n) -- triggers CMsgWindow::Update completion on next tick (buf[n] == 0x00)
  poke32(mwin + 0x18C, 0) -- not done yet -> triggers CScriptMgr::Update redraw + nameplate pipeline
  poke16(mwin + 0x180, 0) -- tick counter = 0
  poke16(mwin + 0x182, 0) -- typing speed = 0 (instant)
  poke32(mwin + 0x1A0, 0) -- speed_pending = 0

  -- Show dialogue box + speaker nameplate (CharaName.dat 0-based index)
  poke32(smgr + 0x2A0, 1)
  if ent.spk > 0 then
    poke32(smgr + 0x2A4, 1)
    poke(smgr + 0x2AC, ent.spk - 1)
  else
    poke32(smgr + 0x2A4, 0)
  end
end

L.on_frame(function(n)
  local cur_id = peek16(PROC_CUR)
  local ptr = peek32(PROC_PTR)

  if state == "boot" then
    if cur_id == P_LOGO then
      safe_ticks = safe_ticks + 1
      if safe_ticks >= 20 then
        poke(SAV_CHAPTER, 0)
        poke(SAV_DAY, 0)
        poke(SAV_TIME, 0)
        poke(RT_ROOM, 0)
        poke(SAV_CHARALV + 0, 1)
        poke(RT_OVRTIME, 0)
        poke(RT_SCENEIDX, 0)
        poke32(RT_USEGTIME, 0)
        poke16(ptr + 8, P_ADVTALK)
        state = "wait_box"
        L.log("VIEW_WARP frame " .. n)
      end
    end
    return
  end

  if state == "wait_box" then
    if cur_id == P_ADVTALK and ptr >= 0x02000000 then
      local mwin = ptr + 0x310
      -- Speed up first line so the message box opens and finishes typing quickly
      poke16(mwin + 0x182, 0)
      if peek32(mwin + 0x18C) == 1 and peek32(ptr + 0x214 + 0x2A0) == 1 then
        state = "show"
        L.log("VIEW_READY frame " .. n)
      end
    end
    return
  end

  if state == "show" then
    if idx > #entries then
      state = "done"
      L.log("VIEW_DONE count " .. #entries .. " frame " .. n)
      L.stop()
      return
    end
    inject(ptr, entries[idx])
    wait_left = settle
    state = "wait_draw"
    return
  end

  if state == "wait_draw" then
    wait_left = wait_left - 1
    if wait_left <= 0 then
      local ent = entries[idx]
      if shots_on then
        L.shot(string.format("s%06d.png", idx))
      end
      L.log("TEXT " .. ent.id)
      idx = idx + 1
      state = "show"
    end
  end
end)
