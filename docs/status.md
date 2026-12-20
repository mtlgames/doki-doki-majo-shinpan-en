# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 1. Research and recon (phase 0 setup done 2026-12-20). Last build: none yet.
- **Done:** Phase 0: dump renamed to `rom/majo.nds` (A3BJ, SHA-1 3c1c66da), DeSmuME QA fork qa-5 and xdelta3 in `tools/`, `emu.py --selfcheck` ok (boots, input, Lua), boot route `tools/routes/boot.txt` reaches the prologue text, pre-commit hook + guard canary blocked, `tools/doctor_check.py` exits 0. Once-per-project answers recorded as D1-D8 in `docs/decisions.md`. GUI keyboard input not checked by hand (unattended run); headless input works.
- **Next:** Phase 1 recon: NitroFS file list, text containers and encoding, font, graphics-text survey. The sequel repo `../doki-doki-majo-shinpan-duo-en` is likely the same engine: share findings.
- **Open bugs:** none.
- **Waiting on the user:** nothing.
