# Skill gotchas

- `references/platform-nds.md`: In NITRO-SDK crt0, static BSS (`bss_start..bss_end`) is zeroed *after* `do_autoload` runs; keep `module_params.bss_end` at the original end when placing a 3rd autoload block there and raise only `OS_InitArena`'s main arena-lo literal, or crt0 will wipe the copied autoload block.
- `references/platform-nds.md`: Add a 4-byte `0x00000000` guard between ARM hook instructions and a relocated string pool in an autoload block so `jp_left.py --slots` does not inspect the trailing instruction bytes right before the first string.
- `references/emulator-qa.md`: `emu.py` launches DeSmuME with cwd set to `--out`, so helper Lua scripts that call `dofile(...)` must use absolute paths.
- `references/emulator-qa.md`: `emu.py` route files parse every line as `<frames> <keys>` (`int(n)`), not bare `shot` commands; use `--shot-every N` for timed captures.
- `SKILL.md` (guard): the Claude Code guard blocks a whole Bash call containing a quoted heredoc that writes a .sh file, so any `cp` in the same call never runs either; write scripts with the Write tool and keep other commands in a separate call.
- `assets/batches.py` (check): the glossary Avoid test matched inside the required EN form ("The King of Fighters" holds Avoid "King of Fighters"), so no line could pass; blank the EN forms before the Avoid search (fixed in this repo tools/batches.py).
