# Decisions

The user's rulings on scope, style and trade-offs, newest last. Read before asking the user anything; if a later
decision replaces one, mark the old one "replaced by D<n>" instead of deleting it. Binding term spellings live in
`glossary.md`; this file holds the why.

| # | Date | Question | Options offered | Decision and reason |
|---|---|---|---|---|
| D1 | 2026-12-20 | Honorifics and name order | keep (-san), drop; JP or Western order | Keep honorifics; Western name order (given name first). Owner's standing answer for one-shot runs. |
| D2 | 2026-12-20 | Romanization source for names | official art, earlier patch, Hepburn | Official English names where they exist, else an earlier fan patch, else Hepburn without macrons. |
| D3 | 2026-12-20 | Credits | stay Japanese, translate | English. |
| D4 | 2026-12-20 | Abbreviations | engine work first (default), abbreviate | Engine work first (skill default); abbreviate only as a flagged last resort. |
| D5 | 2026-12-20 | Graphics text left in Japanese | none (default), list | Translate all of it (titles, menus, banners, cards); keep the original Japanese logo only if it has no official English version. |
| D6 | 2026-12-20 | Specs and plans | need approval, pre-approved | Pre-approved: keep going through checkpoints, report at the end. |
| D7 | 2026-12-20 | Existing saves / savestates | user's saves, none | None provided; build the debug tool as usual. |
| D8 | 2026-12-20 | Review agent for independent reviews | claude, codex, opencode, other | `antigravity:gemini-4-neon-high` (set by the run harness, which wins over other settings), run with `$SKILL/scripts/review_agent.py`. Replaced by D9. |
| D9 | 2026-12-21 | Review agent (harness changed it) | claude, codex, opencode, antigravity | `codex` (the CLI's configured default model and effort; this ChatGPT account refuses `gpt-5.5`) via `$SKILL/scripts/review_agent.py` (`tools/review_batches.py --agent`, default). The run harness names codex; it wins over D8. Reviews r001-r089 were done by antigravity. |
| D10 | 2026-12-21 | Wrong nameplates in the original script (a line tagged 西村アクジ that is plainly Maho's, etc.) | fix the nameplate in the script, keep the original tag | Keep the original tag: the English translates the line's content (so it reads as the right speaker's words) and the nameplate stays as the game shipped it. Changing tags means editing script opcodes outside the text, and the story reviewers flagged only a handful. Made by the agent under D6 (pre-approved). |
| D11 | 2026-12-21 | How far a review fix of one line spreads to identical lines (same speaker, box, JP) | every copy still holding the old English; only copies of the same exchange | Only the same exchange (the same JP lines on either side, i.e. a branch copy of the scene); empty copies are still filled from any copy. The phase 6 review found はい！, オレが… and そこかよ！ fixes overwriting answers to other questions in other chapters (`batches.copies`, `tests/test_fix_scope.py`). Made by the agent under D6. |
| D12 | 2026-12-21 | 七不思議 / 八不思議 | Seven Wonders (translator proposal), Seven (School) Mysteries | Seven School Mysteries / Seven Mysteries / Eight Mysteries: Ch.03 and Ch.08 already said "Mysteries" and Maria's notebook is about mysteries she means to solve; Ch.05's callback now matches (glossary rows). Made by the agent under D6. |
| D13 | 2026-12-21 | Yamada ID card fields (山田喜一郎 / 男 / 48歳) | leave as texture, redraw | Redrawn in both views (D5 exempts only the title logo): VWF "Kiichiro Yamada", "Male", "Age 48" on the full-screen card, the same mask scaled down on the 90x68 sprite. The fields' pseudo-script labels were cleared to make room. Made by the agent under D6. |
| D14 | 2026-12-21 | patchaudit.py flags 0.0 MB (one 512-byte block) of the original as carried verbatim | tune xdelta (-C variants tried: 4/16 large_look, small_look 2/8, chains to 500000: same block), change the redrawn art, tolerate it | Tolerate it in `tools/release.py` only when it is the single FAIL line and reads "0.0 MB": the block is an unchanged tile of `_Data/Boss/BossSubObj/Interface_04_00_05_s.NCGR` (in-file 0x6A00) that repeats an earlier tile of the same redrawn file, so xdelta stores it as a copy inside the target (decoded against a zero source it still appears). It is 512 bytes of the game's own sprite tile data, not moved files. |
