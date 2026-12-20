# Text Containers, Encoding, Script Bytecode & Control Codes

## Encoding (verified)

Verified from `_Data/font/font.NFTR` (`FINF.encoding == 2`), `NNS_G2dTextCanvasDrawTaggedText` (`0x020A4038`), and 100% decode pass across all text files:

- **Encoding:** Standard **Shift-JIS (CP932)**, including single-byte printable ASCII (`0x20..0x7E`, mapped natively in `font.NFTR`) and halfwidth katakana (`0xA1..0xDF`, used in `CharaName.dat` and 31 punctuation bytes `｡`/`･` in scripts).
- **Orientation:** Horizontal, left-to-right.

## Complete inventory of text sources (verified)

Every file in NitroFS and `arm9.bin` was scanned for Shift-JIS and UTF-16 runs. All 6 text sources in the ROM:

| # | Source | Files | Entries | Format & Verification |
|---|---|---:|---:|---|
| 1 | `_Data/Script/Chapter00..08/**/*.dat`, `_Data/Script/Logue/**/*.dat` | 3,019 | ~39,500+ msgs + 1,322 choices | Flat bytecode stream (`u16 cmd_count` + commands). **Verified:** 100% byte-exact parse, 0 errors. |
| 2 | `_Data/Script/Trial/*.dat` (`0_0..9_0`) | 10 | 700 sub-scripts | Multi-script container (`u16 nsub`, then `nsub × {u16 size, u16 id, bytes[size]}`). Each sub-script uses the same bytecode. **Verified:** 100% byte-exact parse, 0 errors. |
| 3 | `_Data/Talk/CharaName.dat` | 1 | 66 | `u8 count`, then `count × {u8 len, bytes[len], u8 color_id, u8[5] zeros}`. **Verified:** 935/935 bytes exact. Speaker IDs `1..66` in `CScriptMsg` are 1-based indices (`0` = narration). |
| 4 | `_Data/ExtraMode/Data/ExtraTitle.dat` | 1 | 13 | `u16 count`, then `count × {u16 len, bytes[len], u16 pad(0), u32 episode_id}`. **Verified:** 320/320 bytes exact. |
| 5 | `_Data/ItemData/item_data00..07.dat` | 8 | 25 | `u32 count`, then `count × {u32 icon_type, u32 len, bytes[len]}`. **Verified:** all 8 files exact to final byte. |
| 6 | `arm9.bin` (`0x020B6158 .. 0x020C3608`) | 1 | 44 | NUL-terminated Shift-JIS strings referenced by 32-bit literal pointers in ARM9 code. **Verified:** 100% of 44 strings have live ARM9 pointer xrefs. |
| 7 | NDS icon banner (`rom.iconBanner`) | 1 | 6 lang slots | UTF-16LE at `0x240`, `0x100` bytes/slot (`どきどきまじょしんぱん！\nSNK PLAYMORE`). **Verified.** |

Total script text entries across all 3,029 files under `_Data/Script/`:
- `0x03 CScriptMsg`: **40,205** strings (max original byte length = 126)
- `0x1E CScriptSubMsg`: **0** strings (supported by engine, unused in scripts)
- `0x3A CScriptChoice`: **1,322** choice strings (max original byte length = 28)

Zero other `.dat` files in NitroFS contain Japanese Shift-JIS strings (verified by scanning all 1,054 non-text `.dat` files for 2+ consecutive kana bytes -> 0 hits).

## Script bytecode format & complete opcode table (verified)

Verified directly by disassembling the script loader (`0x0204A6B8`), the opcode factory (`0x0204914C`, `cmp r4, #0x86`), all 135 `CScript*::Load` virtual methods (`vtable[3]`), and running a full parse test over all 3,029 script files (3,019 normal + 700 Trial sub-scripts) with **0 errors and 0 trailing bytes**.

- **Header:** `u16 command_count` (little-endian).
- **Body:** `command_count` sequential commands, each `u8 opcode` (`0x00 .. 0x86`) + operands.
- **No internal byte offsets/pointers inside scripts:** Jumps (`0x01 CScriptJump`, `0x02 CScriptIf`, `0x3A CScriptChoice`, `0x3C CScriptRandJump`) target logical `u8 label_id` defined by `0x00 CScriptLabel`. Therefore, **changing string lengths inside script `.dat` files requires zero pointer fixups** (only updating the `u8 len` byte per string, and for `Trial/*.dat` updating the enclosing sub-script `u16 byte_size`).

### Variable-length opcodes (5)

| Opcode | Class (RTTI) | `Load()` Addr | Operand Layout |
|---|---|---|---|
| `0x02` | `CScriptIf` | `0x02053A70` | `u8 true_lbl, u8 false_lbl, u8 flag`, then recursive `IfBox` (`0x02053CC0`: `u8 count`; if `count > 0`: `u8 ops[count-1]`, then `count × {u8 type; type==0 -> IfBox, type==1 -> 7B IfData}`) |
| `0x03` | `CScriptMsg` | `0x0204BB68` | `u8 speaker_id, u8 byte_len, bytes[byte_len]` (**TEXT**) |
| `0x1E` | `CScriptSubMsg` | `0x0204BB68` | `u8 speaker_id, u8 byte_len, bytes[byte_len]` (**TEXT**, 0 uses in ROM) |
| `0x3A` | `CScriptChoice` | `0x0205E56C` | `u8 count`; if `count > 0`: `u8 label_ids[count]`, then `count × {u8 byte_len, bytes[byte_len]}` (**TEXT**) |
| `0x3C` | `CScriptRandJump` | `0x020538C0` | `u8 count, u8 label_ids[count]` |

### Fixed-size opcodes (130)

Operand byte lengths (excluding the 1-byte opcode):
- **0 B:** `0x05` KeyWait, `0x06` MsgWait, `0x1F` SubMsgWait, `0x23` ShakeWait, `0x25` FadeWait, `0x35` ChangeBossMode, `0x3D` ChangeMoveMode, `0x43..0x45` SetTrialEndFlg, `0x4A` DispAlphaWait, `0x4B` DispRGBWait, `0x56..0x59` *BgOffset*Wait, `0x5A` ChangeEpilogueEnd, `0x5B` ChangeChapterTitle, `0x5C` ChangeEnding, `0x5E` StopBgm, `0x5F` BgmWait, `0x6B` ChangeSearch, `0x72` AddTime, `0x7F` ChangeEpilogue, `0x82` ChangeGameClear, `0x83` PlayTrialRandVoice, `0x86` ChangeExSelect.
- **1 B:** `0x00` Label, `0x01` Jump, `0x04` Wait, `0x10` SetMsgWindow, `0x13..0x16` Chara*Wait, `0x1C..0x1D` SubChara*Wait, `0x20` SetMsgState, `0x21` SetSubMsgState, `0x24` SetSubMsgWindow, `0x2E..0x30` *FeelParam, `0x33` ChangeScene, `0x34` ChangeTrialMode, `0x3B` SetTrialCharaLv, `0x3E` SetTime, `0x3F` SetSearchReturnIcon, `0x46` SetDispAlpha, `0x5D` PlayBgm, `0x63` StopSeVoice, `0x64` SeVoiceWait, `0x66` SetBgmVolume, `0x6C` AddItem, `0x6F` ItemAnimeWait, `0x71` ItemExtraMoveWait, `0x79` DelItem, `0x7A` GetPanda, `0x7B..0x7D` SetTrialKeyState, `0x84..0x85` ItemPos*Wait.
- **2 B:** `0x07` SetCharaActive, `0x08` SetCharaAlpha, `0x11` SetBGCollision, `0x17` SetSubCharaActive, `0x26` SetCharaLv, `0x28` SetItemActive, `0x31` SetTrialEffectActive, `0x36` SetFadeIn, `0x37` SetFadeOut, `0x40` AddFlg, `0x41` ChangeScript, `0x4C..0x4D` Set*MsgSpeed, `0x4E..0x51` Set*BgOffset*, `0x61` PlaySe, `0x68` SetSeVoiceVolume, `0x6D` SetItemAnimeLoop, `0x6E` SetItemAnimeState, `0x73..0x75` *CharaLove, `0x77` SetCollisionGroup, `0x7E` SetItemAnimeActive, `0x80` SetActiveCharaFadeOut.
- **3 B:** `0x09..0x0A` SetCharaPosX/Y, `0x12` SetCharaCollision, `0x18..0x19` SetSubCharaPosX/Y, `0x22` SetShake, `0x27` SetFlg, `0x29..0x2A` SetItemPosX/Y, `0x2B` SetItemCollision, `0x32` SetTrialEffectLoop, `0x38` SetFlgRand, `0x47` SetDispRGB, `0x48` MoveDispAlpha, `0x62` PlayVoice, `0x67` MoveBgmVolume, `0x6A` ChangeTalk, `0x76` ChangeMainBg.
- **4 B:** `0x0B` SetCharaRGB, `0x0C` MoveCharaAlpha, `0x42` FillClearFlg, `0x52..0x55` Move*BgOffset*, `0x69` MoveSeVoiceVolume.
- **5 B:** `0x0D..0x0E` MoveCharaPosX/Y, `0x1A..0x1B` MoveSubCharaPosX/Y, `0x2C..0x2D` MoveItemPosX/Y, `0x49` MoveDispRGB, `0x78` SetTalkEffectActive, `0x81` SetActiveCharaChange.
- **6 B:** `0x0F` MoveCharaRGB, `0x39` SetFlash, `0x70` SetItemExtraMove.
- **8 B:** `0x60` SetBgmFadeTime.
- **9 B:** `0x65` SetSeVoiceFadeTime.

## Text control codes (verified)

Verified by disassembling all three `NNS_G2dTagCallback` handlers:

### Dialogue (`0x02047C48`) & Backlog (`0x02092160`)
All tags begin with `0x1B` followed by 1 byte:
- `0x1B 0x01`: **Line break** (`x = start_x`, `y += 14` px; counted in backlog for line wrapping).
- `0x1B 0x02`: **Default text color** (color index 1).
- `0x1B 0x03`: **Highlight text color** (color index 2; e.g. red/emphasis).
- `0x1B 0x14` followed by `0x1B <N>`: **Set typing speed to `<N>`** (ticks/char). `0x1B 0x14` sets `speed_pending = 1` (`[obj+0x1A0]`); the immediately following `0x1B <N>` writes `<N>` to `[obj+0x182]` and clears the flag! Used with `N` in `{1, 2, 4, 6, 7, 8, 9}` across scripts. In Backlog (`0x02092160`), `0x1B 0x14` skips the next `0x1B <N>` without drawing.
- `0x1B 0x15`: **Inline icon 0** (spawns icon sprite type 0 at cursor, advances `x += 12` px; max 10 icons/message).
- `0x1B 0x16`: **Inline icon 1** (icon sprite type 1, `x += 12` px).
- `0x1B 0x17`: **Inline icon 2** (icon sprite type 2, `x += 12` px).
- *(Internal backlog-only, injected by `CScriptChoice` at `0x0205E68C`)*: `0x1B 0x04` (unchosen choice color 1), `0x1B 0x05` (chosen choice color 5).

### Item descriptions (`0x0208EE14`)
- `0x1B 0x01`: Body text color (index 1).
- `0x1B 0x02`: Item title highlight color (index 2).
- `0x0A` (`\n`): Standard `NNS_G2d` line break.

## Hardcoded ARM9 strings (verified)

All 44 Shift-JIS strings in `arm9.bin` (`0x020B6158 .. 0x020C3608`) with verified ARM9 literal pointer xrefs:

| Address | Xref(s) | Original Shift-JIS | Context |
|---|---|---|---|
| `0x020B6158` | `0x0205E7B4` | `選択肢` | Backlog speaker label for choices |
| `0x020BED88` | `0x0207B62C` | `セーブしてもよろしいですか？` | Save confirmation prompt |
| `0x020BEDA8` | `0x0207B6D8` | `セーブ中です` | Saving progress message |
| `0x020BEDB8` | `0x0207B6E0` | `．` | Saving animated dot |
| `0x020BEDBC` | `0x0207B714` | `セーブが終わりました` | Save complete message |
| `0x020C0D84` | `0x0208A770` | `はい` | Yes button/choice |
| `0x020C0D8C` | `0x0208A774` | `いいえ` | No button/choice |
| `0x020C1068` | `0x0208BC98` | `データを書けませんでした。\n電源を切って、カードを差込み直してください` | Save write error (1 of 3 copies) |
| `0x020C10B0` | `0x0208BC9C` | `データを読めませんでした。\n電源を切って、カードを差込み直してください` | Save read error (1 of 3 copies) |
| `0x020C1264..88` | `0x0208C570..94` | `０` .. `９` (10 strings, 4B stride) | Save slot fullwidth digits |
| `0x020C128C` | `0x0208D154` | `データが壊れています` | Corrupted save data |
| `0x020C12A4` | `0x0208D158` | `クリアデータ` | Clear save label |
| `0x020C12B4` | `0x0208D15C` | `★` | Clear star marker |
| `0x020C12B8` | `0x0208D1F4` | `最終話` | Final chapter label in save slot |
| `0x020C12C0` | `0x0208D1F8` | `第%s話` | Chapter N format in save slot |
| `0x020C12C8` | `0x0208D2E0` | `%s%s日目` | Day N format in save slot |
| `0x020C12D4` | `0x0208D2E4` | `終了` | Chapter end marker in save slot |
| `0x020C12DC` | `0x0208D3EC` | `真夜中` | Time of day: Midnight |
| `0x020C12E4` | `0x0208D3F0` | `午前` | Time of day: Morning |
| `0x020C12EC` | `0x0208D3F4` | `午後` | Time of day: Afternoon |
| `0x020C12F4` | `0x0208D3F8` | `放課後` | Time of day: After School |
| `0x020C17E4` | `0x0208FD30` | `ロードしてもよろしいですか？` | Load confirmation prompt |
| `0x020C1804` | `0x0208FDDC` | `ロード中です` | Loading progress message |
| `0x020C1814` | `0x0208FDE4` | `．` | Loading animated dot |
| `0x020C1818` | `0x0208FE18` | `ロードが終わりました` | Load complete message |
| `0x020C2C4C` | `0x02099C78` | `サバイバルモードが追加されました` | Unlock notice: Survival Mode |
| `0x020C2C70` | `0x02099CD8` | `フリー魔女チェックモードが追加されました` | Unlock notice: Free Witch Check |
| `0x020C2C9C` | `0x02099D38` | `エクストラエピソードが追加されました` | Unlock notice: Extra Episodes |
| `0x020C2CC4` | `0x0209A45C` | `データを書けませんでした。\n...` | Save write error (copy 2) |
| `0x020C2D0C` | `0x0209A460` | `データを読めませんでした。\n...` | Save read error (copy 2) |
| `0x020C2DF4` | `0x0209AD7C` | `データを読めませんでした。\n...` | Save read error (copy 3) |
| `0x020C31F4` | `0x0209CD44` | `データを書けませんでした。\n...` | Save write error (copy 3) |
| `0x020C323C` | `0x0209CD48` | `バックアップメモリの初期化中です` | Backup memory init message |
| `0x020C3260` | `0x0209CD54` | `．` | Backup init animated dot |
| `0x020C35EC` | `0x020AA14C` | `セーブしてもよろしいですか？` | Save confirmation prompt (copy 2) |

## Critical buffer limits & typewriter quirk (verified)

Verified directly in ARM9 disassembly — MUST be enforced/addressed in Phases 4–5:

1. **128-byte (`0x80`) dialogue & backlog buffer limit:**
   - `CMsgWindow` (`0x02047960..0x02047A94`): full string buffer at `[obj+0x04..0x83]` (128 B) and visible typewriter buffer at `[obj+0x84..0x103]` (128 B).
   - `CBackLog` (`0x020917DC..0x0209187C`): speaker name buffer at `[obj+0x0C]` is **32 bytes (`0x20`)** (max 31 B + NUL); message buffer at `[obj+0xA8]` is **128 bytes (`0x80`)** (max 127 B + NUL).
   - `CScriptChoice` (`0x0205E690..0x0205E79C`): formats all options combined into a **128-byte (`0x80`)** stack buffer `[sp+0x04]` for the backlog (`\x1b\x04` or `\x1b\x05` per option + `\x1b\x01` separators).
   - **Rule:** Every `CScriptMsg` string MUST be `<= 127` bytes (127 single-byte ASCII chars is ~2× the character capacity of 126-byte Shift-JIS), every `CharaName.dat` entry `<= 31` bytes, and the sum of choices in one `CScriptChoice` plus `4*n - 2` tag bytes `<= 127` bytes.
2. **Typewriter `+2`-byte step quirk (`0x02047A50..0x02047A5C`):**
   - On every typing tick, `CMsgWindow::Update` skips `0x1B xx` (`+2`), `0x0D xx` (`+2`), `0x0A` (`+1`), and then **unconditionally advances `pos += 2`** (`0x02047A54: add r0, r0, #2`) for all other bytes!
   - If an English line has an **odd number of 1-byte ASCII chars before a `0x1B xx` tag**, `pos += 2` steps onto the `0x1B` byte and copies a half-tag into the visible buffer, mis-syncing `0x1B 0x01` / `0x1B 0x14`!
   - **Fix (Phase 5):** Patch `0x02047A50` (a 4-instruction ARM9 hook using `r2`, already sign-extended by `ldrsb r2, [r0, #4]` at `0x02047A14`): advance `+1` when `r2 >= 0` (ASCII `0x00..0x7F`) and `+2` when `r2 < 0` (Shift-JIS lead byte `0x80..0xFF`).
