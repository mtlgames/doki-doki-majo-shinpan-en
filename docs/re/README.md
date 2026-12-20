# Reverse-engineering notes

One file per subsystem (text engine, pointers, compression, font, graphics). Mark every finding with how far it is
proven, so a later session doesn't build on a guess:

- **verified** - and how: a decoded known string, a corrupt-and-boot test, a breakpoint hit on the drawing path, a
  passing roundtrip test. Name the test or savestate.
- **guess** - and why it seems likely (byte pattern, another game, an earlier patch's notes). Promote it to verified
  before code depends on it.

Addresses are for the dump in `rom.sha1` unless a note says otherwise.

| File | Covers | State |
|---|---|---|
| [rom-map.md](rom-map.md) | ROM header, ARM9 memory map & free space, NitroFS layout (no compression/NARCs), `CProc*` classes, prior work diff | verified |
| [text.md](text.md) | Shift-JIS/ASCII encoding, all 6 text containers, 135 script opcodes, `0x1B` control codes, 44 ARM9 strings, 128-byte buffers & `+2` typewriter quirk | verified |
| [font.md](font.md) | `_Data/font/font.NFTR` layout, native `NNS_G2d` VWF support, drop-shadow rendering, Phase 5 font/typewriter spike plan | verified |
| [graphics.md](graphics.md) | Complete static graphics-text survey (~103 in-scope Japanese assets, Nitro `NCBR`/`NCGR`/`NCER`/`NSCR`/`.dat` formats, credits already EN) | verified |
| [debug.md](debug.md) | `CProcManager` (25 process IDs), `GameData` RAM map, `CMsgWindow` string-viewer hooks, Boss HP (`GOD`), save layout pointer | verified |
