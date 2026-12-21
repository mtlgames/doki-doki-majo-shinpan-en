-- Debug warp for Doki Doki Majo Shinpan! (NDS, A3BJ).
-- From a cold boot, waits for CProcLogo (proc_id == 2, after boot/backup init),
-- writes GameData (0x021DA6E0) for SCENE, and triggers CProcManager switch (0x021D0A58).
--
-- Usage:
--   emu.py rom/majo.nds --out work/qa/warp --script tools/debug/warp.lua --var "SCENE='talk_ch1'" --frames 600 --sheet
--   Options (--var NAME=1): GOD (pin HP in Boss/Survival), FAST (instant text in Talk/Logue/Trial).
--   scene_states.py regen passes SCENE_FLAG / SCENE_VAL and checks SCENE_OK / SCENE_FAIL in log.txt.
--   Lua 5.1 safe (DeSmuME).

local function peek(a) return memory.readbyte(a) end
local function peek16(a) return memory.readword(a) end
local function peek32(a) return memory.readdword(a) end
local function poke(a, v) memory.writebyte(a, v) end
local function poke16(a, v) memory.writeword(a, v) end
local function poke32(a, v) memory.writedword(a, v) end

-- Key RAM addresses (verified from arm9.bin)
local PROC_CUR     = 0x021D0A50 -- s16 current_proc_id (0x00..0x19)
local PROC_PTR     = 0x021D0A54 -- CProc* current_proc
local PROC_NEXT    = 0x021D0A58 -- s16 next_proc_id (written to switch proc cleanly)

local GD_BASE      = 0x021DA6E0 -- CGameData / SystemData (0x54 B)
local GD_SURV_RANK = 0x021DA6E0 -- 5 x 12 B survival ranking entries
local GD_UL_SURV   = 0x021DA71C -- u8 unlock Survival Mode
local GD_UL_TRIAL  = 0x021DA71D -- u8 unlock Free Witch Check
local GD_UL_EXTRA  = 0x021DA71E -- u8 unlock Extra Episodes
local GD_UL_EP     = 0x021DA71F -- u8[20] extra episode unlocked flags

local SAV_BASE     = 0x021DA734 -- Slot save data (0x1EC B)
local SAV_FLAGS    = 0x021DA734 -- u8[300] story flags
local SAV_CHARALV  = 0x021DA860 -- u8[52] room/character conversation level
local SAV_ITEMS    = 0x021DA894 -- u8[12] inventory item IDs
local SAV_LOVE     = 0x021DA8A0 -- u8[12] character love values
local SAV_PANDAS   = 0x021DA8AC -- u8[100] reverse panda capture flags
local SAV_ITEMCNT  = 0x021DA918 -- u8 inventory item count
local SAV_DAY      = 0x021DA919 -- u8 current day
local SAV_TIME     = 0x021DA91A -- u8 time of day (0=Morning, 1=Afternoon, 2=AfterSchool, 3=Midnight)
local SAV_CHAPTER  = 0x021DA91B -- u8 chapter (0..7 = Ch1..Ch8, 8 = Extra)
local SAV_PROLOGUE = 0x021DA91C -- u8 1 = Prologue, 0 = Epilogue/normal
local SAV_CLEARFLG = 0x021DA91D -- u8 1 = Clear save
local SAV_CLEARCNT = 0x021DA91E -- u8 clear count

local RT_HASSAVE   = 0x021DA920 -- u32 has_save_data (shows Continue on title)
local RT_ROOM      = 0x021DA924 -- u8 talk_room_id
local RT_USEGTIME  = 0x021DA928 -- u32 talk_use_global_time (1=use SAV_TIME, 0=use RT_OVRTIME)
local RT_OVRTIME   = 0x021DA92C -- u8 talk_override_time
local RT_SCENEIDX  = 0x021DA92D -- u8 talk_scene_idx
local RT_FIELDID   = 0x021DA93C -- u8 field_id (AdvMove / SchoolMove)
local RT_TRIALCH   = 0x021DA93D -- u8 trial_chara_id (0..7)
local RT_SURV_HP   = 0x021DA93E -- s16 survival starting HP
local RT_SURV_IDX  = 0x021DA946 -- s16 survival boss index
local RT_FREETRIAL = 0x021DA948 -- u32 is_free_trial (1=Free Witch Check)
local RT_MAPCUR    = 0x021DA94C -- u8 AdvMapMove area cursor
local RT_EXTRACUR  = 0x021DA94D -- u8 ExtraMode cursor
local RT_PREVPROC  = 0x021DA94E -- s16 prev_proc_id (used by GameOver Retry)

-- CProc IDs (from CreateProc jump table at 0x02029128)
local P_TITLE        = 0x03
local P_ADVTALK      = 0x04
local P_ADVMAPMOVE   = 0x05
local P_ADVMOVE      = 0x06
local P_BOSS         = 0x07
local P_TRIAL        = 0x08
local P_SCHOOLMOVE   = 0x09
local P_SAVE         = 0x0A
local P_CHENDSAVE    = 0x0B
local P_LOAD         = 0x0C
local P_TITLELOAD    = 0x0D
local P_LOGUE        = 0x0E
local P_CHTITLE      = 0x0F
local P_GAMEOVER     = 0x10
local P_TRIALSELECT  = 0x11
local P_SURVRANK     = 0x12
local P_EXTRAMODE    = 0x13
local P_SURVMODE     = 0x14
local P_SYSSAVE      = 0x16
local P_SURVSAVE     = 0x17
local P_STAFFROLL    = 0x18
local P_CLEARSAVE    = 0x19

-- PROJECT 1: Safe screen = CProcLogo (proc_id == 2), after boot/backup init completes.
local SAFE_ADDR, SAFE_VAL = PROC_CUR, 0x02
local safe_ticks = 0

-- Helper to build common scene descriptors
local function talk_scene(ch, room, lv, time, idx, post)
  return {
    proc = P_ADVTALK,
    w8 = {
      [SAV_CHAPTER] = ch,
      [SAV_DAY] = 1,
      [SAV_TIME] = time,
      [RT_ROOM] = room,
      [SAV_CHARALV + room] = lv,
      [RT_OVRTIME] = time,
      [RT_SCENEIDX] = idx,
    },
    w32 = { [RT_USEGTIME] = 0 },
    post = post,
  }
end

local function chtitle_scene(ch)
  return {
    proc = P_CHTITLE,
    w8 = { [SAV_CHAPTER] = ch, [SAV_DAY] = 1, [SAV_TIME] = 0 },
  }
end

local function boss_scene(ch)
  return {
    proc = P_BOSS,
    w8 = { [SAV_CHAPTER] = ch, [SAV_DAY] = 1, [SAV_TIME] = 2 },
  }
end

local function trial_scene(chara_id, is_free)
  return {
    proc = P_TRIAL,
    w8 = { [SAV_CHAPTER] = chara_id, [RT_TRIALCH] = chara_id },
    w32 = { [RT_FREETRIAL] = is_free and 1 or 0 },
  }
end

-- PROJECT 2: Scene table covering all CProc modes, chapters, menus, bosses, trials, endings, credits
local SCENES = {
  -- Title screens
  title = {
    proc = P_TITLE,
    w8 = { [GD_UL_SURV] = 0, [GD_UL_TRIAL] = 0, [GD_UL_EXTRA] = 0 },
    w32 = { [RT_HASSAVE] = 0 },
  },
  title_unlocked = {
    proc = P_TITLE,
    w8 = { [GD_UL_SURV] = 1, [GD_UL_TRIAL] = 1, [GD_UL_EXTRA] = 1 },
    w32 = { [RT_HASSAVE] = 1 },
  },

  -- Prologue, Chapter Epilogue, Final Ending
  prologue = {
    proc = P_LOGUE,
    w8 = { [SAV_CHAPTER] = 0, [SAV_PROLOGUE] = 1, [RT_SCENEIDX] = 0, [SAV_DAY] = 1, [SAV_TIME] = 0 },
  },
  ch1_epilogue = {
    proc = P_LOGUE,
    w8 = { [SAV_CHAPTER] = 0, [SAV_PROLOGUE] = 0, [RT_SCENEIDX] = 0, [SAV_DAY] = 1, [SAV_TIME] = 2 },
  },
  ending = {
    proc = P_LOGUE,
    w8 = { [SAV_CHAPTER] = 7, [SAV_PROLOGUE] = 0, [RT_SCENEIDX] = 0, [SAV_DAY] = 1, [SAV_TIME] = 3 },
  },

  -- All 8 Chapter Title Cards (TitleString_00..07)
  ch1_title = chtitle_scene(0),
  ch2_title = chtitle_scene(1),
  ch3_title = chtitle_scene(2),
  ch4_title = chtitle_scene(3),
  ch5_title = chtitle_scene(4),
  ch6_title = chtitle_scene(5),
  ch7_title = chtitle_scene(6),
  ch8_title = chtitle_scene(7),

  -- Map / Movement / School Floor / DayInfo times of day (SAV_DAY is 0-based: 0 = Day 1)
  map_morning     = { proc = P_ADVMAPMOVE, charalv_ch0 = true, w8 = { [SAV_CHAPTER] = 0, [SAV_DAY] = 0, [SAV_TIME] = 0, [RT_MAPCUR] = 0 } },
  map_afternoon   = { proc = P_ADVMAPMOVE, charalv_ch0 = true, w8 = { [SAV_CHAPTER] = 1, [SAV_DAY] = 1, [SAV_TIME] = 1, [RT_MAPCUR] = 1 } },
  map_afterschool = { proc = P_ADVMAPMOVE, charalv_ch0 = true, w8 = { [SAV_CHAPTER] = 2, [SAV_DAY] = 2, [SAV_TIME] = 2, [RT_MAPCUR] = 2 } },
  map_midnight    = { proc = P_ADVMAPMOVE, charalv_ch0 = true, w8 = { [SAV_CHAPTER] = 3, [SAV_DAY] = 3, [SAV_TIME] = 3, [RT_MAPCUR] = 3 } },
  move_campus     = {
    proc = P_ADVMOVE,
    charalv_ch0 = true,
    w8 = { [SAV_CHAPTER] = 0, [SAV_DAY] = 0, [SAV_TIME] = 0, [RT_FIELDID] = 0 },
    post = { { "-", 90 }, { "right", 6 }, { "-", 30 } },
  },
  move_town       = {
    proc = P_ADVMOVE,
    charalv_ch0 = true,
    w8 = { [SAV_CHAPTER] = 0, [SAV_DAY] = 0, [SAV_TIME] = 1, [RT_FIELDID] = 4 },
    post = { { "-", 90 }, { "right", 6 }, { "-", 30 } },
  },
  school_move     = {
    proc = P_SCHOOLMOVE,
    charalv_ch0 = true,
    w8 = { [SAV_CHAPTER] = 0, [SAV_DAY] = 0, [SAV_TIME] = 0, [RT_FIELDID] = 1 },
  },
  menu_item       = {
    proc = P_ADVMAPMOVE,
    charalv_ch0 = true,
    w8 = { [SAV_CHAPTER] = 0, [SAV_DAY] = 0, [SAV_TIME] = 0, [RT_MAPCUR] = 0 },
    items = { 0, 1, 2, 3 },
    post = { { "-", 90 }, { "t244,180", 8 }, { "-", 50 }, { "t128,40", 8 }, { "-", 50 }, { "t128,136", 8 }, { "-", 60 }, { "a", 6 }, { "-", 30 } },
  },
  menu_data       = {
    proc = P_ADVMAPMOVE,
    charalv_ch0 = true,
    w8 = { [SAV_CHAPTER] = 0, [SAV_DAY] = 0, [SAV_TIME] = 0, [RT_MAPCUR] = 0 },
    pandas = 30,
    post = { { "-", 90 }, { "t244,180", 8 }, { "-", 50 }, { "right", 8 }, { "-", 50 }, { "a", 6 }, { "-", 60 } },
  },

  -- Adventure Talk, Choices, Backlog, Extra dialogue
  talk_ch1    = talk_scene(0, 0, 1, 0, 0),
  talk_ch4    = talk_scene(3, 0, 1, 0, 0),
  talk_ch8    = talk_scene(7, 0, 1, 0, 0),
  talk_extra  = talk_scene(8, 0, 0, 0, 0),
  talk_choice = talk_scene(0, 50, 1, 0, 0, {
    { "-", 100 }, { "a", 6 }, { "-", 50 }, { "a", 6 }, { "-", 50 },
    { "a", 6 }, { "-", 50 }, { "a", 6 }, { "-", 50 }, { "a", 6 }, { "-", 50 },
    { "a", 6 }, { "-", 50 }, { "a", 6 }, { "-", 50 },
  }),
  talk_backlog = talk_scene(0, 0, 1, 0, 0, {
    { "-", 100 }, { "a", 6 }, { "-", 120 }, { "a", 6 }, { "-", 120 }, { "start", 6 }, { "-", 60 },
  }),

  -- Witch Check (Trial) & Free Witch Check Select
  trial_maho        = trial_scene(0, false),
  trial_maria       = trial_scene(1, false),
  trial_eve         = trial_scene(6, false),
  trial_noel        = trial_scene(7, false),
  free_trial_select = {
    proc = P_TRIALSELECT,
    w8 = { [GD_UL_TRIAL] = 1, [SAV_CLEARFLG] = 1 },
  },

  -- All 8 Boss Battles (BossVs, BossSubBg skill cards, BossSubObj Lulu hints)
  boss_ch1_vs = boss_scene(0),
  boss_ch1 = boss_scene(0),
  boss_ch2 = boss_scene(1),
  boss_ch3 = boss_scene(2),
  boss_ch4 = boss_scene(3),
  boss_ch5 = boss_scene(4),
  boss_ch6 = boss_scene(5),
  boss_ch7 = boss_scene(6),
  boss_ch8 = boss_scene(7),

  -- Survival Ranking & Survival Battle
  survival_rank = {
    proc = P_SURVRANK,
    w8 = { [GD_UL_SURV] = 1 },
  },
  survival_battle = {
    proc = P_SURVMODE,
    w8 = { [GD_UL_SURV] = 1, [SAV_CHAPTER] = 0 },
    w16 = { [RT_SURV_HP] = 400, [RT_SURV_IDX] = 0 },
  },

  -- Extra Mode (all 13 episodes unlocked!)
  extra_mode = {
    proc = P_EXTRAMODE,
    w8 = {
      [GD_UL_EXTRA] = 1, [RT_EXTRACUR] = 0,
      [GD_UL_EP + 0] = 1, [GD_UL_EP + 1] = 1, [GD_UL_EP + 2] = 1, [GD_UL_EP + 3] = 1,
      [GD_UL_EP + 4] = 1, [GD_UL_EP + 5] = 1, [GD_UL_EP + 6] = 1, [GD_UL_EP + 7] = 1,
      [GD_UL_EP + 8] = 1, [GD_UL_EP + 9] = 1, [GD_UL_EP + 10] = 1, [GD_UL_EP + 11] = 1,
      [GD_UL_EP + 12] = 1,
    },
  },

  -- Save / Load / ChapterEndSave / ClearSave / SystemSave Unlock / GameOver / Credits
  save_menu        = { proc = P_SAVE,      charalv_ch0 = true, w8 = { [SAV_CHAPTER] = 0, [SAV_DAY] = 0, [SAV_TIME] = 0 } },
  save_confirm     = {
    proc = P_SAVE,
    charalv_ch0 = true,
    w8 = { [SAV_CHAPTER] = 0, [SAV_DAY] = 0, [SAV_TIME] = 0 },
    post = { { "-", 90 }, { "a", 8 }, { "-", 45 } },
  },
  load_menu        = { proc = P_TITLELOAD, w32 = { [RT_HASSAVE] = 1 } },
  chapter_end_save = { proc = P_CHENDSAVE, w8 = { [SAV_CHAPTER] = 0, [SAV_DAY] = 3, [SAV_TIME] = 2 } },
  clear_save       = { proc = P_CLEARSAVE, w8 = { [SAV_CHAPTER] = 7, [SAV_DAY] = 5, [SAV_TIME] = 3, [SAV_CLEARFLG] = 1 } },
  system_save_unlock = {
    proc = P_SYSSAVE,
    w8 = { [GD_UL_SURV] = 0, [GD_UL_TRIAL] = 0, [GD_UL_EXTRA] = 0 },
    pandas = 55, -- >= 50 unlocks Survival + Free Witch Check banners!
  },
  game_over = {
    proc = P_GAMEOVER,
    w16 = { [RT_PREVPROC] = P_BOSS },
  },
  credits = {
    proc = P_STAFFROLL,
    w8 = { [SAV_CHAPTER] = 7 },
  },

  -- Additional Phase 8 QA scenes (event prop CGs, boss tutorial + Search mode, BackupInit, per-chapter Item menus)
  backup_init = {
    proc = 0x01,
  },
  load_ingame = {
    proc = P_LOAD,
    w32 = { [RT_HASSAVE] = 1 },
  },
  talk_choice_raw = talk_scene(0, 50, 1, 0, 0),
  event_yamada = {
    proc = P_LOGUE,
    w8 = { [SAV_CHAPTER] = 0, [SAV_PROLOGUE] = 1, [RT_SCENEIDX] = 2, [SAV_DAY] = 1, [SAV_TIME] = 0 },
  },
  event_tabloid = talk_scene(4, 0, 15, 0, 0),
  event_uma     = talk_scene(4, 0, 2, 3, 1),
  event_shadow  = {
    proc = P_LOGUE,
    w8 = { [SAV_CHAPTER] = 4, [SAV_PROLOGUE] = 1, [RT_SCENEIDX] = 0, [SAV_DAY] = 1, [SAV_TIME] = 3 },
  },
  boss_tutorial = talk_scene(0, 0, 9, 3, 0),
  -- All 6 AdvMove area maps (00..05 daytime, 00 & 03 midnight)
  area_00 = { proc = P_ADVMAPMOVE, charalv_ch0 = true, w8 = { [SAV_CHAPTER] = 0, [SAV_DAY] = 0, [SAV_TIME] = 0, [RT_MAPCUR] = 0 } },
  area_01 = { proc = P_ADVMAPMOVE, charalv_ch0 = true, w8 = { [SAV_CHAPTER] = 0, [SAV_DAY] = 0, [SAV_TIME] = 0, [RT_MAPCUR] = 1 } },
  area_02 = { proc = P_ADVMAPMOVE, charalv_ch0 = true, w8 = { [SAV_CHAPTER] = 0, [SAV_DAY] = 0, [SAV_TIME] = 0, [RT_MAPCUR] = 2 } },
  area_03 = { proc = P_ADVMAPMOVE, charalv_ch0 = true, w8 = { [SAV_CHAPTER] = 0, [SAV_DAY] = 0, [SAV_TIME] = 0, [RT_MAPCUR] = 3 } },
  area_04 = { proc = P_ADVMAPMOVE, charalv_ch0 = true, w8 = { [SAV_CHAPTER] = 0, [SAV_DAY] = 0, [SAV_TIME] = 0, [RT_MAPCUR] = 4 } },
  area_05 = { proc = P_ADVMAPMOVE, charalv_ch0 = true, w8 = { [SAV_CHAPTER] = 0, [SAV_DAY] = 0, [SAV_TIME] = 0, [RT_MAPCUR] = 5 } },
  area_night_00 = { proc = P_ADVMAPMOVE, charalv_ch0 = true, w8 = { [SAV_CHAPTER] = 3, [SAV_DAY] = 3, [SAV_TIME] = 3, [RT_MAPCUR] = 0 } },
  area_night_03 = { proc = P_ADVMAPMOVE, charalv_ch0 = true, w8 = { [SAV_CHAPTER] = 3, [SAV_DAY] = 3, [SAV_TIME] = 3, [RT_MAPCUR] = 3 } },
  -- Per-chapter Item menus to view all 25 ItemData descriptions in-game
  menu_item_ch1 = { proc = P_ADVMAPMOVE, charalv_ch0 = true, w8 = { [SAV_CHAPTER] = 0, [SAV_DAY] = 0, [SAV_TIME] = 0 }, items = { 0, 1, 2, 3 } },
  menu_item_ch2 = { proc = P_ADVMAPMOVE, charalv_ch0 = true, w8 = { [SAV_CHAPTER] = 1, [SAV_DAY] = 1, [SAV_TIME] = 0 }, items = { 0, 1, 2 } },
  menu_item_ch3 = { proc = P_ADVMAPMOVE, charalv_ch0 = true, w8 = { [SAV_CHAPTER] = 2, [SAV_DAY] = 2, [SAV_TIME] = 0 }, items = { 0, 1, 2, 3, 4, 5 } },
  menu_item_ch4 = { proc = P_ADVMAPMOVE, charalv_ch0 = true, w8 = { [SAV_CHAPTER] = 3, [SAV_DAY] = 3, [SAV_TIME] = 0 }, items = { 0, 1, 2 } },
  menu_item_ch5 = { proc = P_ADVMAPMOVE, charalv_ch0 = true, w8 = { [SAV_CHAPTER] = 4, [SAV_DAY] = 4, [SAV_TIME] = 0 }, items = { 0, 1, 2 } },
  menu_item_ch6 = { proc = P_ADVMAPMOVE, charalv_ch0 = true, w8 = { [SAV_CHAPTER] = 5, [SAV_DAY] = 5, [SAV_TIME] = 0 }, items = { 0, 1, 2, 3 } },
  menu_item_ch7 = { proc = P_ADVMAPMOVE, charalv_ch0 = true, w8 = { [SAV_CHAPTER] = 6, [SAV_DAY] = 6, [SAV_TIME] = 0 }, items = { 0 } },
  menu_item_ch8 = { proc = P_ADVMAPMOVE, charalv_ch0 = true, w8 = { [SAV_CHAPTER] = 7, [SAV_DAY] = 7, [SAV_TIME] = 0 }, items = { 0 } },
}

-- PROJECT 3: Trigger clean CProc transition via current_proc->next_proc_id ([*(u32*)0x021D0A54 + 8])
local function trigger(sc)
  if sc.charalv_ch0 then
    for i = 0, 15 do poke(SAV_CHARALV + i, 1) end
    for i = 19, 25 do poke(SAV_CHARALV + i, 1) end
    poke(SAV_CHARALV + 50, 1)
  end
  if sc.w8 then for a, v in pairs(sc.w8) do poke(a, v) end end
  if sc.w16 then for a, v in pairs(sc.w16) do poke16(a, v) end end
  if sc.w32 then for a, v in pairs(sc.w32) do poke32(a, v) end end
  if sc.pandas then
    for i = 0, sc.pandas - 1 do poke(SAV_PANDAS + i, 1) end
  end
  if sc.items then
    poke(SAV_ITEMCNT, #sc.items)
    for i, id in ipairs(sc.items) do poke(SAV_ITEMS + i - 1, id) end
  end
  local ptr = peek32(PROC_PTR)
  poke16(ptr + 8, sc.proc)
  if sc.post then
    for _, step in ipairs(sc.post) do
      L.press(step[1], step[2])
    end
  end
end

-- PROJECT 4: Opt-in cheats, applied every frame
local function cheats()
  local cur_id = peek16(PROC_CUR)
  local ptr = peek32(PROC_PTR)
  if ptr == 0 then return end
  if GOD then
    -- Pin player HP to max HP in Boss (0x07) and SurvivalMode (0x14)
    if cur_id == P_BOSS or cur_id == P_SURVMODE then
      local actor = peek32(ptr + 0x1440)
      if actor >= 0x02000000 and actor < 0x02400000 then
        local maxhp = peek16(actor + 0x39E)
        if maxhp > 0 then poke16(actor + 0x3A0, maxhp) end
      end
    end
  end
  if FAST then
    -- Set message typing speed to 0 (instant per-tick) in AdvTalk/Logue/Trial
    local msgwin = nil
    if cur_id == P_ADVTALK or cur_id == P_LOGUE then
      msgwin = ptr + 0x310 -- script_mgr (0x214) + 0xFC
    elseif cur_id == P_TRIAL then
      msgwin = ptr + 0x108 -- script_mgr (0x0C) + 0xFC
    end
    if msgwin then
      poke16(msgwin + 0x182, 0)
    end
  end
end

local warped = SCENE == nil or SCENE == "" -- no SCENE: only cheats + flag check (--sav-cases)
if not warped and not SCENES[SCENE] then error("warp.lua: no scene " .. tostring(SCENE)) end
local last
L.on_frame(function(n)
  cheats()
  if not warped then
    if peek(SAFE_ADDR) == SAFE_VAL then
      safe_ticks = safe_ticks + 1
      if safe_ticks >= 20 then
        trigger(SCENES[SCENE])
        warped = true
        L.log("WARP " .. SCENE .. " frame " .. n)
      end
    end
  end
  if SCENE_FLAG then
    local ok = warped and peek(SCENE_FLAG) == SCENE_VAL
    if ok ~= last then
      L.log((ok and "SCENE_OK " or "SCENE_FAIL ") .. (SCENE or "-") .. " frame " .. n)
      last = ok
    end
  end
end)
