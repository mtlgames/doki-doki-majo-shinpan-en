-- In-game Choice Viewer for Doki Doki Majo Shinpan! (NDS, A3BJ).
-- Boots cold, warps into talk_choice (Chapter00/50/01_0_000), advances to the real
-- CChoiceWindow, then injects choice options from BLOCK (3 per page) into
-- CChoiceButton+0x48 pointers pointing to a scratch buffer in high Main RAM,
-- triggers NNS_G2d redraw (0x020C7E9C = 1), captures optional screenshots, and
-- logs "TEXT <hex_id>" for textcover.py.
--
-- Vars:
--   BLOCK    = TSV: hex_id<TAB>hex_bytes
--   SHOTS_ON = 1 (default) or 0
--   SETTLE   = frames per batch of 3 choices (default 3)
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
local TEXT_DIRTY   = 0x020C7E9C

-- Unused high Main RAM scratch (3 x 128 B = 384 B, safely below ARM7/IPC at 0x023E0000)
local SCRATCH_BASE = 0x023D8000
local P_LOGO       = 0x02
local P_ADVTALK    = 0x04

if not BLOCK or BLOCK == "" then
  error("choiceview.lua: pass --var \"BLOCK=[[path/to/block.tsv]]\"")
end

local entries = {}
for line in io.lines(BLOCK) do
  local l = line:gsub("\r$", "")
  if l ~= "" and not l:match("^#") then
    local id, hex = l:match("^([^\t]+)\t([0-9a-fA-F]*)$")
    if not id then error("choiceview.lua: bad line: " .. l) end
    local bytes = {}
    for h in hex:gmatch("%x%x") do
      bytes[#bytes + 1] = tonumber(h, 16)
    end
    entries[#entries + 1] = { id = id, bytes = bytes }
  end
end
if #entries == 0 then error("choiceview.lua: empty BLOCK " .. BLOCK) end

local shots_on = (SHOTS_ON == nil) or (SHOTS_ON ~= 0)
local settle = SETTLE or 3

local state = "boot"
local safe_ticks = 0
local idx = 1
local page = 0
local wait_left = 0
local mash_cd = 0
local warm = 0

local function get_choice_btns(ptr)
  local smgr = ptr + 0x214
  local cwin = peek32(smgr + 0x8C)
  if cwin < 0x02000000 or cwin >= 0x02400000 then return nil end
  local cnt = peek(cwin + 8)
  local arr = peek32(cwin + 4)
  if cnt < 2 or cnt > 8 or arr < 0x02000000 or arr >= 0x02400000 then return nil end
  local btns = {}
  local active = 0
  for i = 0, cnt - 1 do
    local b = peek32(arr + i * 4)
    if b >= 0x02000000 and b < 0x02400000 then
      local sp = peek32(b + 0x48)
      if sp >= 0x02000000 and sp < 0x02400000 then
        active = active + 1
      end
      btns[#btns + 1] = b
    end
  end
  if active >= 2 then return btns, active end
  return nil
end

local function write_str(addr, bytes)
  local n = #bytes
  if n > 126 then n = 126 end
  for i = 1, n do poke(addr + i - 1, bytes[i]) end
  poke(addr + n, 0)
end

local active_slots = 3
local cur_batch = {}

L.on_frame(function(n)
  local cur_id = peek16(PROC_CUR)
  local ptr = peek32(PROC_PTR)

  if state == "boot" then
    if cur_id == P_LOGO then
      safe_ticks = safe_ticks + 1
      if safe_ticks >= 20 then
        poke(SAV_CHAPTER, 0)
        poke(SAV_DAY, 1)
        poke(SAV_TIME, 0)
        poke(RT_ROOM, 50)
        poke(SAV_CHARALV + 50, 1)
        poke(RT_OVRTIME, 0)
        poke(RT_SCENEIDX, 0)
        poke32(RT_USEGTIME, 0)
        poke16(ptr + 8, P_ADVTALK)
        state = "wait_choice"
        L.log("CVIEW_WARP frame " .. n)
      end
    end
    return
  end

  if state == "wait_choice" then
    if cur_id == P_ADVTALK and ptr >= 0x02000000 then
      poke16(ptr + 0x310 + 0x182, 0) -- instant text
      local btns, act = get_choice_btns(ptr)
      if btns and act >= 2 then
        warm = warm + 1
        if warm >= 45 then
          active_slots = act
          state = "show"
          L.log("CVIEW_READY slots=" .. act .. " frame " .. n)
        end
        return
      end
      -- Mash A periodically until choice window appears
      mash_cd = mash_cd + 1
      if mash_cd % 24 == 1 then
        L.press("a", 6)
      end
    end
    return
  end

  if state == "show" then
    if idx > #entries then
      state = "done"
      L.log("CVIEW_DONE count " .. #entries .. " frame " .. n)
      L.stop()
      return
    end
    local btns = get_choice_btns(ptr)
    if not btns then return end
    cur_batch = {}
    for s = 1, active_slots do
      local addr = SCRATCH_BASE + (s - 1) * 128
      if idx <= #entries then
        write_str(addr, entries[idx].bytes)
        cur_batch[#cur_batch + 1] = entries[idx].id
        idx = idx + 1
      else
        write_str(addr, { 0x2D }) -- "-"
      end
      poke32(btns[s] + 0x48, addr)
    end
    poke32(TEXT_DIRTY, 1)
    poke32(ptr + 0x310 + 0x18C, 0) -- trigger CScriptMgr full bottom-screen text redraw
    wait_left = settle
    state = "wait_draw"
    return
  end

  if state == "wait_draw" then
    wait_left = wait_left - 1
    if wait_left <= 0 then
      page = page + 1
      if shots_on then
        L.shot(string.format("c%06d.png", page))
      end
      for _, eid in ipairs(cur_batch) do
        L.log("TEXT " .. eid)
      end
      state = "show"
    end
  end
end)
