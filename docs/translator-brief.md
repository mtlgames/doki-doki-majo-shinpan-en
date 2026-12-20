# Translator brief - Doki Doki Majo Shinpan! (NDS, SNK 2007)

You translate part of the Japanese script of Doki Doki Majo Shinpan! into English for a fan patch. It is a comedy
adventure / visual novel: self-styled "mild delinquent" Akuji Nishimura is blackmailed by the Angel Realm into
hunting witches at his academy, with the lazy, lecherous angel Lulu at his side. Tone: fast slapstick banter, teen
romance, lots of gags and parody, some heartfelt beats. Rated for teens: suggestive humour stays as suggestive as the
Japanese, no more, no less.
Work only on the batches named in your dispatch, one at a time in the order given, each to a passing check before the
next. Do all translation yourself; do not dispatch subagents.
Read files over ~4 KB in parts (Read with offset/limit); a whole read of a big file may come back cut (an
output-trimming plugin returns a stub instead of the text). This brief and the terms file are small: read them whole.

## Read first
1. `docs/style-reference.md` - character voices and approved example pairs. Match this voice.
2. `build/terms_<batch>.txt` - binding glossary rows for this batch (full table in `glossary.md` if you need more).
3. `docs/synopsis.md` - plot per chapter and pitfalls (who is disguised, who is the witch). Read the section for the
   chapter your batch is in (the ids start with it: `Chapter03/...` is Chapter 03, `Logue/Chapter03/...` its prologue
   and epilogue, `Trial/N_0` the witch trials). Don't give a reveal away early.
4. `docs/notes/<chapter>.md` (`chapter03.md`, `trials.md`) - that chapter's characters, terms, parodies and the puns
   that need a creative rendering. Read the part about puns and terms; grep it for words in your batch.

## Input: `work/tl/<batch>.tsv`
`id<TAB>speaker<TAB>box<TAB>limit<TAB>Japanese`. speaker is the Japanese nameplate (empty = narration, which is
Akuji's inner voice or plain description, written in first person "I" where the JP is his thoughts). box is dialogue,
choice, etc.; limit is the box: `212px x3 127B` = 3 lines of 212 pixels, at most 127 bytes. `{br}` in the Japanese
is only its line break: translate the box as one utterance. Lines are in story order: use neighbours for context.
Files under several directories with the same text are alternative branches of one scene: translate each
consistently (the same JP gets the same English unless context differs).

## Output: `work/tl/<batch>.out.tsv`, written with your file-write tool (not a shell heredoc)
`id<TAB>English`, every input id once, same order. Plain ASCII: straight quotes `"` and `'`, `...` for …, `--` for
a dash, `~` for a drawn-out ー/〜 at the end of a cutesy line. `♪` may stay. No fullwidth characters, no tabs.
Do NOT write `{br}` in dialogue: the merge wraps each line to the box by pixel width. Write `{br}` only for a forced
break (a notice laid out on purpose, like `{br}   You caught a Reverse Panda!!` whose JP starts with a blank line and
indent: keep the leading blank line and spaces). Copy every other code exactly: `{color2}`..`{color1}` around the same
highlighted words, `{icon0}`/`{icon1}`/`{icon2}` (small inline icons, e.g. a heart or note) where the JP has them,
`{speedN}` typing-speed codes at the same point of the line. `{icon1}{icon0}` where a line breaks off or trails
("もしも{icon1}{icon0}", "...使命を{icon1}{icon0}") is the game's long cut-off dash drawn as two sprites: keep the pair at
the same point and do not add your own `--` or `...` before it ("Hello{icon1}{icon0}", "and capture{icon1}{icon0}").
A line that appears in several branch copies of a scene is batched once; your English is copied to the others.

## Fit
A dialogue box holds 3 lines of 212 px (about 40-45 characters each, ~120 characters total, 127 bytes including
codes). Trial top-screen strips (`Trial/...` ids) hold 2 lines of 232 px. Choices are ONE line of 168 px (about
30-35 characters). Most lines fit easily; if one doesn't, tighten the wording without losing meaning. Dry-run:
`python -X utf8 tools/batches.py fit --id <id> "English text"`.

## Validate
Run `python -X utf8 tools/batches.py check <batch>` from the repo root and fix every reported id until it prints OK.

## Style
- Faithful: keep the information and order of ideas; adapt idiom, not meaning; add nothing, skip nothing. Adapt
  wordplay so the joke still lands (no translator notes, no "(pun)"). Parodies of real titles get an English parody
  that a reader recognises (`docs/notes/` suggests some).
- Natural, punchy, modern English dialogue. Not stiff, not over-localised with memes or slang that will date.
- Keep the speaker audible (see the style reference): Akuji's gruff casual teen voice and deadpan retorts; Lulu's
  pompous third-person "Lulu-sama" bragging, sing-song faux-polite です/ですよー ("you know~", "indeed!"), and sleazy
  old-man leering (Lulu's いひひ "Heh-heh-heh" - sleazy, never the cute "Ehehe", which is Maho's えへへ; ぐへへ "Guhehehe"); Maria's bossy ～わよ/～なさい; Maho's earnest cheer
  catchphrases. JP register markers carry voice and must become English devices, not vanish. A line any speaker could
  have said is a mistake.
- Use names and terms exactly as in the glossary. Never abbreviate a name or term to fit; if a line can't fit
  without losing meaning, keep the meaning and report it as `LONG: id`.
- Honorifics kept, hyphenated, Western name order: `アクジ君` -> `Akuji-kun`, `西村クン` -> `Nishimura-kun`,
  `まほちゃん` -> `Maho-chan`, `イブ先生` -> `Eve-sensei`, `ルル様` -> `Lulu-sama`, `西村センパイ` ->
  `Nishimura-senpai`, `安倍さん` -> `Abe-san`. Full names in Western order: `赤井まほ` -> `Maho Akai`. A bare family
  name stays bare (`西村` -> `Nishimura`). No honorific in JP, none in English.
- Punctuation: 「」 -> "...", 『』 (titles, quoted speech on a sign or PA) -> "...", ・・・/… -> `...`, ！？ ->
  `?!`, ！！ -> `!!` (keep doubled marks when the JP doubles them), ― / ── -> `--`. Stammers `あ、あの` -> `U-Um`.
  Laughs and cries romanised or Englished by feel: `いひひひ` (Lulu) -> `Heh-heh-heh`, `えへへ` (Maho) -> `Ehehe`, `ふふふ` -> `Fufufu`, `うわっ` ->
  `Whoa!`. Sound effects as plain words: `*thud*` style is fine for narration-less SFX lines.
- Akuji's narration (speaker empty, his thoughts) is first person, present or past to match the JP.
- `{color2}..{color1}` highlights names, clues and key words: wrap the English equivalent of the highlighted words.

## Consistency
Never edit `glossary.md`. For a recurring name or term not in it, pick a form, use it consistently, and report it.

## Report (reply with only this)
Files written and entry count; then any lines: `NEW TERM: jp -> en`, `UNSURE: id - note`, `LONG: id - note`.

## Lessons from review (wave 1)
- Lulu's いひひ is a leer: "Heh-heh-heh". Translations from before this rule are normalised in one pass later.
- Spelled-out letters and acrostics (Kokkuri-san boards, chants) must spell a grammatical English result end to end,
  across every line the spelling spans, including lines shared with other branches.
- Idioms: translate the meaning, not the image (ピンと来る = "jumps out at", not "rings a bell" unless memory).
- Trailing spaces: the check wants the JP's trailing padding; the Edit tool strips them, so add them with a small
  scratchpad script after your last edit, then re-run check.
