# ROM Map, Filesystem, Compression & Free Space

## Header and ROM identity (verified)

Verified by `ndspy.rom.NintendoDSRom.fromFile("rom/majo.nds")` and `tools/check_rom.py`:

- **ROM:** `rom/majo.nds` (No-Intro *Doki Doki Majo Shinpan! (Japan).nds*), 134,217,728 bytes (128 MiB)
- **SHA-1:** `3c1c66daf867c06a83deb4fac996c873679d7f2f`
- **Title / Game Code / Maker:** `DOKIMAJO` / `A3BJ` / `H4` (SNK Playmore), version `0`, unit `0`
- **Banner (`rom.iconBanner`, 2,112 bytes):** 6 UTF-16LE slots (`0x240`, `0x100` bytes each), all currently `'どきどきまじょしんぱん！\nSNK PLAYMORE'`.
- **Overlays:** **None** (0 ARM9 overlays, 0 ARM7 overlays). All game code resides in `arm9.bin`.

## ARM9 memory map & free space (verified)

Verified from header, `arm9PostData` (`2106c0de 680b0000 00000000` -> module params at offset `0xB68`), and ARM9 literal xrefs:

- **ARM9 binary:** 801,208 bytes (`0xC39B8`), loaded at `0x02000000`, entry `0x02000800`.
- **Compression:** **Uncompressed** (`compressed_static_end == 0x0`).
- **SDK version:** `0x03027532` (NITRO-SDK 3.2 + NITRO-System `NNS_G2d` + CRI ADX/AHX middleware).
- **Static sections:**
  - Code + data (`arm9.bin` static image): `0x02000000 .. 0x020C3620`
  - Rodata / RTTI / strings: `~0x020AE8C0 .. 0x020C3620` (contains full Itanium C++ ABI RTTI names for `CProc*` and `CScript*` classes and all NitroFS file path format strings)
  - Static BSS: `0x020C3620 .. 0x021E4A60` (`0x121440` bytes)
- **Autoload table** (`0x020C39A0 .. 0x020C39B8`, 2 entries; data starts at `0x020C3620`):
  - `[0]` ITCM `0x01FF8000`, size `0x320`, bss `0x0` (end `0x01FF8320`, arena-lo ref at `0x02006118`)
  - `[1]` DTCM `0x027E0000`, size `0x60`, bss `0x20` (end `0x027E0080`, refs at `0x02005790`, `0x0200611C`, `0x0200624C`)
- **Free space for code hooks & relocated ARM9 strings (verified):**
  - Main RAM arena-lo literal `0x021E4A60` (`bss_end`) is referenced at only **2 addresses** in `arm9.bin`:
    1. `0x02000B78` (module params `bss_end`)
    2. `0x0200610C` (`OS_InitArena` main arena-lo initialization)
  - Following `platform-nds.md`: adding a 3rd resident autoload block at `0x021E4A60` and raising `0x0200610C` (plus updating autoload list end / data pointers) cleanly reserves arbitrary main RAM for ARM9 code hooks (typewriter 1-byte ASCII fix, Phase 2 warp hook) and relocated ARM9 strings without touching ITCM or static BSS.
- **ARM7 binary:** `0x289C0` bytes at `0x02380000` (untouched).

## NitroFS structure & compression (verified)

Verified by walking `rom.filenames` across all 7,720 files:

- **Total files:** 7,720 named files (no unnamed files, no NARC/PAK sub-archives).
- **Compression:** **None.** Every NitroFS file is stored uncompressed:
  - `.dat` (4,093 files, 2.47 MB): script bytecode, item/name/title text tables, UV-rect tables, collision/layout data
  - `.nclr` (934 files, 585 KB, magic `RLCN`): Nitro palettes
  - `.ncbr` (814 files, 25.4 MB, magic `RGCN`, flags `0x1`): linear 8bpp (3 files 4bpp) Nitro character bitmaps / 3D textures
  - `.ncer` (686 files, 137 KB, magic `RECN`): Nitro OAM cell banks
  - `.ahx` (441 files, 3.66 MB): CRI AHX voice / SE audio
  - `.nanr` (401 files, 54 KB, magic `RNAN`): Nitro cell animations
  - `.ncgr` (175 files, 8.50 MB, magic `RGCN`, flags `0x0`): tiled 8bpp Nitro character graphics
  - `.nscr` (146 files, 261 KB, magic `RCSN`): Nitro BG tilemaps
  - `.adx` (28 files, 71.8 MB): CRI ADX BGM audio
  - `.nftr` (1 file, 150 KB, magic `RTFN`): `_Data/font/font.NFTR`
  - `.sdat` (1 file, 910 KB, magic `SDAT`): `_Data/Sound/sound_data.sdat`

## Top-level game process classes (verified, for Phase 2 debug tool)

All 27 `CProc*` RTTI class names present in `arm9.bin` rodata:
`CProc`, `CProcBootSystemLoad`, `CProcBackupInit`, `CProcLogo`, `CProcTitle`, `CProcTitleLoad`, `CProcLogue`, `CProcChapterTitle`, `CProcAdvMove`, `CProcAdvMapMove`, `CProcSchoolMove`, `CProcAdvTalk`, `CProcTrial`, `CProcBoss`, `CProcGameOver`, `CProcBackUp`, `CProcSave`, `CProcLoad`, `CProcClearSave`, `CProcChapterEndSave`, `CProcSystemSave`, `CProcSurvivalMode`, `CProcSurvivalRank`, `CProcSurvivalSave`, `CProcTrialCharaSelect`, `CProcExtraMode`, `CProcStaffRoll`.

## Prior work (verified)

Checked `https://git.sr.ht/~dajolly/dokimajo-en` (xdelta patch against the same clean `A3BJ` dump, SHA-1 `3c1c66da`). Diffing the patched image against `rom/majo.nds` confirmed:
- It modified only `_Data/Script/*`, `_Data/Talk/CharaName.dat`, `_Data/ExtraMode/Data/ExtraTitle.dat`, and `_Data/ItemData/item_data00..07.dat`.
- It did **not** patch `arm9.bin` (missing all 44 embedded ARM9 UI/save/load/unlock strings and the +2-byte typewriter quirk), `rom.iconBanner`, `_Data/font/font.NFTR`, or any graphics-text assets.
- Our project translates cleanly from scratch (no files copied from prior work) and covers all script, data, ARM9, banner, font, and graphics text.
