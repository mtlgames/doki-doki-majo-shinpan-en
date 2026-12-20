# Save File Layout (`*.dsv` / 8 KiB EEPROM)

Verified by disassembling `0x02025098..0x02025A40` (CARD backup driver) and `0x0207BFE0..0x0207C4D0` (`CBackupData`), and confirmed byte-exact against game-written `work/saves/base.dsv` (`8,314` bytes = `8,192` B EEPROM + `122` B DeSmuME footer).

## Checksum algorithm (`0x02025328`)

Every guarded block ends with a 32-bit unsigned little-endian **byte sum**:

```python
checksum = sum(block_bytes) & 0xFFFFFFFF
```

## EEPROM map (`0x0000 .. 0x0CB7`, 3,256 bytes used of 8,192)

| Offset | Size | Description |
|---|---:|---|
| `0x0000` | 8 | Magic header: `b"DOKIMAJO"` (`0x020B0694`) |
| `0x0008` | 8 | System `valid` header: `u32 valid` (`1`), `u32 byte_sum(4B)` |
| `0x0010` | 8 | System `bank` header: `u32 active_bank` (`0` or `1`), `u32 byte_sum(4B)` |
| `0x0018` | `0x5C` | System Copy 0: `0x54` B `SystemData` + `u32 valid=1` (`+0x54`) + `u32 byte_sum(0x58 B)` (`+0x58`) |
| `0x0074` | `0x5C` | System Copy 1 (redundant bank 1, same layout) |
| `0x00D0` | `0x3F8` | **Save Slot 0** (`0x00D0 + 0 * 0x3F8`) |
| `0x04C8` | `0x3F8` | **Save Slot 1** (`0x00D0 + 1 * 0x3F8`) |
| `0x08C0` | `0x3F8` | **Save Slot 2** (`0x00D0 + 2 * 0x3F8`) |
| `0x2000` | 122 | DeSmuME `.dsv` footer (preserve verbatim on edit) |

## `SystemData` (`0x54` bytes, RAM `0x021DA6E0`)

| Offset | Size | Field |
|---|---:|---|
| `+0x00` | `0x3C` | Survival Ranking table (`5 × 12 B`: `u32 time_sec`, `u32 pad`, `s16 defeats`, `s16 pad`; default time `0x057E3F` = 99:59:59) |
| `+0x3C` | 1 | `unlock_survival` (`0`/`1`; unlocked at ≥25 pandas) |
| `+0x3D` | 1 | `unlock_free_trial` (`0`/`1`; unlocked at ≥50 pandas) |
| `+0x3E` | 1 | `unlock_extra_mode` (`0`/`1`) |
| `+0x3F` | 20 | `extra_unlocked[0..19]` (`0`/`1` per Extra Episode; 13 episodes `0..12`) |
| `+0x53` | 1 | Padding |

## Save Slot block (`0x3F8` bytes per slot `i = 0, 1, 2`)

| Rel Offset | Size | Description |
|---|---:|---|
| `+0x000` | 8 | Slot `valid` header: `u32 valid` (`1`), `u32 byte_sum(4B)` |
| `+0x008` | 8 | Slot `bank` header: `u32 active_bank` (`0` or `1`), `u32 byte_sum(4B)` |
| `+0x010` | `0x1F4` | Slot Copy 0: `0x1EC` B `SlotData` + `u32 valid=1` (`+0x1EC`) + `u32 byte_sum(0x1F0 B)` (`+0x1F0`) |
| `+0x204` | `0x1F4` | Slot Copy 1 (redundant bank 1, same layout) |

## `SlotData` (`0x1EC` bytes, RAM `0x021DA734`)

| Offset | Size | Field |
|---|---:|---|
| `+0x000` | `0x12C` | `story_flags[0..299]` |
| `+0x12C` | `0x34` | `chara_lv[0..51]` (per-room/character conversation level; initialized from `ChapterSetup.dat`) |
| `+0x160` | 12 | `items[0..11]` (item IDs) |
| `+0x16C` | 12 | `chara_love[0..11]` |
| `+0x178` | `0x64` | `pandas[0..99]` (reverse panda capture flags `0`/`1`) |
| `+0x1DC` | 8 | `play_time` (`u64`, in seconds; display capped at `0x057E3F` = 99:59:59) |
| `+0x1E4` | 1 | `item_count` (`0..12`) |
| `+0x1E5` | 1 | `day` (0-based: `0` = Day 1, max `98` = Day 99) |
| `+0x1E6` | 1 | `time_of_day` (`0`=Morning, `1`=Afternoon, `2`=After School, `3`=Midnight) |
| `+0x1E7` | 1 | `chapter` (`0..7` = Chapters 1..8) |
| `+0x1E8` | 1 | `is_chapter_end` (`0`=normal field resume -> `CProcAdvMapMove`, `1`=chapter end -> next chapter `CProcLogue`) |
| `+0x1E9` | 1 | `is_clear_save` (`1`=Clear Data ★ -> New Game+ `CProcLogue`) |
| `+0x1EA` | 1 | `clear_count` (New Game+ loop counter, capped at `99`) |
| `+0x1EB` | 1 | Reserved |
