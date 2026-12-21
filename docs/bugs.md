# Playtest bugs and rulings

Agent playtests of the v1.0 release candidate (`build/majo_en.nds`, 2026-12-21), one playtester per chapter 1-8
(`work/playtest/ch*/report.md`, gitignored). Every report line is below with its ruling.

How they played: `work/states/*.dst` are Japanese-ROM debug states (they show Japanese text and go black on the English
build: by design, not a bug), so playtesters warped on the English build (`emu.py build/majo_en.nds --script
tools/debug/warp.lua --var "SCENE='<name>'"`) and used the edited saves in `work/saves/`. Warped scenes carry few
story flags, so the map offers no events; dialogue, choice, item/data/load/save menus, chapter cards, all 8 boss
battles, ending and credits were read in English instead. Real story events were read by the story passes
(`work/qa/story`, 10 chapters `ok`) and the full-text coverage run (41,666 of 41,681 strings shown in game, 15 waived).

| Report line | Ruling |
|---|---|
| ch1-ch4, ch7: `*_title.dst` shows Japanese then a black screen | Not a bug: a Japanese-ROM state. Playtesters regenerated states on the English build; the chapter cards read English. |
| ch1/ch2/ch3/ch4: title and Load/Save screens still show the Japanese logo "どきどき魔女神判!" | Ruled in D5: the game title logo has no official English version and stays Japanese. |
| ch4: double-tapping Ayame repeats the same "hard to talk to" line, wrapping with a short second line | The game repeats that line (its own behaviour); the wrap is the box's natural break. Not changed. |
| ch5, ch2: red banner on the top screen of the Load confirm screen shows a strip of scrolling glyphs | The original's animated ribbon (it scrolls the `DOKIMAJO!` art; same in the Japanese game). Not changed. |
| ch6: boss HUD plate reads "MERY" while the glossary says "Merry" | The plate is the game's own Latin HUD art, identical in the Japanese ROM (as AYAME, YUMA...). Left as shipped; not a text string. |
| ch2: nothing responds on the zoomed area map of a warped state | Warp state without story flags: no events exist to tap. Same on the original. Not a bug. |
| ch2: "empty." lowercase on slots | The original's own Latin graphic (`empty` already EN in the survey). Not changed. |
| ch7: tapping the Data panel's close X does nothing; B closes it | Original behaviour (same code path, untouched). Not changed. |
| ch5: tapping "DATA" opened Load | Playtester tap offset (the ring rotates before it opens). Not a bug. |
| ch1: Chapter 1 card not seen | Seen in cold-boot warp shots (`work/qa/tour/chapter_titles_1_4`); reads "Chapter 1". |

## Visual QA after the release polish pass

The 476-line polish pass (`docs/polish.md`) changed text on screens the earlier tour had passed; all 50 scenes were
re-toured on the final build and re-judged by codex (2 passes): 63/63 sheets ok. It raised two orphan-line issues
(Lulu's "search~?" and "witches, you know!" at `Chapter00/00/01_0_000`), both fixed by rebalancing the breaks. The
`talk_backlog` scene timing was lengthened in `tools/debug/warp.lua` so the EN build's slower typewriter reaches the
backlog.
