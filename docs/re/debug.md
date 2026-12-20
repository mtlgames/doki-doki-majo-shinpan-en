# Debug Tool Internals: `CProc` Manager, `GameData`, `CMsgWindow`, Save Format

All addresses verified against `rom/majo.nds` (SHA-1 `3c1c66da`) via ARM9 disassembly and live DeSmuME QA-fork tests (`python -X utf8 tools/debug/check_debug.py`).

## Process manager (`0x021D0A50`, verified)

- `0x021D0A50` (`s16`): `current_proc_id` (`0x00 .. 0x19`)
- `0x021D0A54` (`CProc*`): `current_proc_ptr`
- `[current_proc_ptr + 0x08]` (`s16`): `next_proc_id` (`-1` = none). Checked every frame by `0x02029734`, which destroys the current `CProc` and instantiates `CreateProc(next_proc_id)` (`0x02029128`).

| ID | Class | ID | Class |
|---:|---|---:|---|
| `0x00` | `CProcBootSystemLoad` | `0x0D` | `CProcTitleLoad` |
| `0x01` | `CProcBackupInit` | `0x0E` | `CProcLogue` (Prologue/Epilogue/Ending) |
| `0x02` | `CProcLogo` (warp safe screen) | `0x0F` | `CProcChapterTitle` |
| `0x03` | `CProcTitle` | `0x10` | `CProcGameOver` |
| `0x04` | `CProcAdvTalk` | `0x11` | `CProcTrialCharaSelect` (Free Witch Check) |
| `0x05` | `CProcAdvMapMove` | `0x12` | `CProcSurvivalRank` |
| `0x06` | `CProcAdvMove` | `0x13` | `CProcExtraMode` |
| `0x07` | `CProcBoss` | `0x14` | `CProcSurvivalMode` |
| `0x08` | `CProcTrial` (Witch Check) | `0x16` | `CProcSystemSave` (Unlock notices) |
| `0x09` | `CProcSchoolMove` | `0x17` | `CProcSurvivalSave` |
| `0x0A` | `CProcSave` | `0x18` | `CProcStaffRoll` (Credits) |
| `0x0B` | `CProcChapterEndSave` | `0x19` | `CProcClearSave` |
| `0x0C` | `CProcLoad` | | |

## Global `GameData` singleton (`0x021DA6E0`, verified)

- `0x021DA6E0 .. 0x021DA733` (`0x54` B): `SystemData` (5×12 B Survival Rank, `0x021DA71C..1E` unlocks for Survival/Free Trial/Extra Mode, `0x021DA71F..32` 20 extra episode unlock flags).
- `0x021DA734 .. 0x021DA91F` (`0x1EC` B): `SlotData` (`+0x000` 300 story flags, `+0x12C` 52 room `chara_lv` bytes from `ChapterSetup.dat`, `+0x160` 12 item IDs, `+0x16C` 12 chara love, `+0x178` 100 reverse panda flags, `+0x1DC` u64 play time seconds, `+0x1E4` item count, `+0x1E5` 0-based day, `+0x1E6` time `0..3`, `+0x1E7` chapter `0..7` or `8` Extra, `+0x1E8` prologue/chapter-end flag, `+0x1E9` clear flag, `+0x1EA` clear count).
- `0x021DA920 .. 0x021DA96B`: runtime session params (`+0x240` `has_save_data`, `+0x244` `talk_room_id`, `+0x248` `talk_use_global_time`, `+0x24C` `talk_override_time`, `+0x24D` `talk_scene_idx`, `+0x25C` `field_id`, `+0x25D` `trial_chara_id`, `+0x25E` `survival_hp`, `+0x266` `survival_idx`, `+0x268` `is_free_trial`, `+0x26C` `map_area_cursor`, `+0x26D` `extra_cursor`, `+0x26E` `prev_proc_id`).

## Dialogue box & string viewer (`CMsgWindow`, verified)

- In `CProcAdvTalk` / `CProcLogue`: `script_mgr = current_proc + 0x214`, `msgwin = current_proc + 0x310` (`script_mgr + 0xFC`). In `CProcTrial`: `script_mgr = current_proc + 0x0C`, `msgwin = current_proc + 0x108`.
- `msgwin + 0x04` (128 B): full string buffer; `msgwin + 0x84` (128 B): visible buffer; `msgwin + 0x104` (120 B): 10×12 B inline icon slots; `+0x17C` length; `+0x182` typing speed; `+0x188` visible pos; `+0x18C` done flag; `+0x190` drew-char trigger; `+0x1A0` speed-pending flag.
- `script_mgr + 0x2A0` show dialogue box (`1`); `+0x2A4` show speaker nameplate (`0`/`1`); `+0x2AC` 0-based `CharaName.dat` speaker index.
- Writing bytes to `msgwin + 0x04/+0x84`, setting `+0x17C = n`, `+0x188 = n`, `+0x18C = 0`, `+0x182 = 0` causes `CMsgWindow::Update` + `CScriptMgr::Update` (`0x0204B508`) to execute the game's full native completion, speaker-plate setup (`0x0209AE28`), canvas clear, and `NNS_G2dTextCanvasDrawTaggedText` draw on the next frame (used by `tools/debug/msgview.lua` + `tools/debug/strview.py`).

## Boss HP (for `GOD` cheat, verified)

- In `CProcBoss` (`0x07`) and `CProcSurvivalMode` (`0x14`): `player_actor = *(u32*)(current_proc + 0x1440)`, `max_hp = *(s16*)(player_actor + 0x39E)`, `cur_hp = *(s16*)(player_actor + 0x3A0)`.

## Save format

See [save_layout.md](../../tools/debug/save_layout.md) and `tools/debug/save.py`.
