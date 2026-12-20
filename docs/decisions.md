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
