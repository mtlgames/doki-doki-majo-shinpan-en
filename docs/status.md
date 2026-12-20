# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 2. Debug tool (Phase 1 recon done 2026-12-20). Last build: none yet.
- **Done:**
  - Phase 0: dump `rom/majo.nds` (A3BJ, SHA-1 `3c1c66da`), DeSmuME QA fork qa-5 and xdelta3 in `tools/`, `emu.py --selfcheck` ok, `tools/routes/boot.txt`, pre-commit hook + guard canary blocked, `tools/doctor_check.py` exits 0, rulings D1–D8 in `docs/decisions.md`.
  - Phase 1: full RE verified and documented in `docs/re/` (`rom-map.md`, `text.md`, `font.md`, `graphics.md`). Uncompressed ARM9 (0 overlays), 7,720 uncompressed NitroFS files (0 NARCs). Shift-JIS + native ASCII in `_Data/font/font.NFTR` with native `NNS_G2d` VWF support. All 135 script opcodes (`0x00..0x86`) disassembled from `0x0204914C` and 100% byte-exact parsed across all 3,029 script files (40,205 dialogue + 1,322 choices), plus `CharaName.dat` (66), `ExtraTitle.dat` (13), `ItemData` (25), 44 hardcoded ARM9 UI/save/unlock strings, and NDS banner. Identified critical 128-byte `CMsgWindow`/`Backlog`/`Choice` buffer limits and the `+2`-byte typewriter quirk at `0x02047A54` (fix in Phase 5). Static sweep of all 989 `NCGR`/`NCBR` assets catalogued ~103 in-scope Japanese graphics files (credits `StaffRoll` are already English).
- **Next:** Phase 2 debug tool: build `tools/debug/warp.lua` + `tools/debug/scenes.tsv` (using `CProc*` classes & scene/chapter state in ARM9) to reach every scene, menu, chapter card, boss, trial, extra mode, game over, and ending from a cold boot via `scene_states.py regen`, plus string viewer and save cases.
- **Open bugs:** none.
- **Waiting on the user:** nothing.
