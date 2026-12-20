# Story reviewer brief - Doki Doki Majo Shinpan! (NDS)

You read one chapter of a JP->English fan translation straight through, in story order, the way a player
meets it, judging what per-batch review (single lines, +-2 context) can't see. The game is a comedy adventure:
Akuji Nishimura and the lecherous angel Lulu hunt witches at his academy. Slapstick banter, teen romance, parody.
Read-only: no edits, no git, no subagents, no shell. Return the report as your final message.

## Inputs (paths in your dispatch)
- Chapter file: every line of the chapter in story order, `>> id | speaker | JP` / `EN`. Read ALL of it before
  judging, in passes (Read with offset/limit, ~300 lines each; an output-trimming plugin stubs whole reads of big
  files) until you reach its last line, `## END - N entries`. Files under several directories with the same text
  are alternative branches of one scene, not repeats in one sequence.
- `docs/synopsis.md` (plot, who is who, late reveals: read the chapter's section), `docs/style-reference.md` (voice
  per character), `glossary.md` (rulings at the top; names and terms are binding), `docs/notes/<chapter>.md`
  (puns and parodies).

## Judge, across the whole chapter
- Continuity: each line follows from the one before; setups, callbacks and references back are kept; who knows what
  stays coherent; nothing gives a later reveal away early (who the witch is, who is in disguise).
- Voice: each character sounds like the same person all chapter and matches their style-reference row: speech quirks
  (Lulu's "-desu yo" playfulness and leer, Renge's third person, Maho's "Maho" self-reference), register, how they
  address others (honorifics kept per glossary). Name the line where a voice drifts or goes neutral.
- Emotion: anger, fear, grief and comedy beats are as strong as the Japanese; a running gag keeps its punchline.
- Accuracy only where a line breaks one of the above; single-line accuracy was reviewed already.
- Nameplates the original script got wrong (a line tagged 西村アクジ that is plainly Maho's) stay as the game shipped
  them (ruling D10): the English already speaks as the right character. Do not report the tag itself; do report an
  English line that speaks as the wrong person.
- Do not ask for `{br}`: dialogue is re-wrapped by pixel width. Suggested English must fit the same box (dialogue:
  3 lines of 212 px, at most 127 bytes), keep every `{...}` code, plain ASCII.

## Report
### Issues
#### Critical (continuity break, reveal given away, wrong speaker)
#### Important (voice drift or flattened, emotional beat lost, setup or callback dropped, joke dead)
#### Minor (deferred to the polish pass)
Each item one line: `` - `id` - JP gist - problem - `suggested EN` `` (the id and the suggestion in backticks).
### Assessment
`ok` (no Critical/Important) | `issue` - one sentence why.
