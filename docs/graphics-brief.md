# Graphics brief - Doki Doki Majo Shinpan! (NDS)

You redraw Japanese text drawn as graphics (banners, plates, menu labels, cards, story props) in English for a fan
patch. Work only on the groups named in your dispatch, one at a time in the order given, each one finished before
the next. Do all the drawing yourself; do not dispatch subagents.
Read files over ~4 KB in parts (Read with offset/limit): an output-trimming plugin returns a stub for a big whole
read. `$SKILL` = the folder `python tools/skill.py` prints.

## Read first
1. `work/gfx/<group>.txt` - your assets, the Japanese text and suggested English.
2. The pilot `gfx/title.tsv` and `python -X utf8 tools/gfx.py --help` - how this game's images are made: one tsv row
   per text label, lettered by `tools/gfx.py gen <group>` into `gfx/out/<group>/*.png`; the build imports them.
   Copy the pilot's approach; don't invent another one.
3. `glossary.md` (names and terms exactly) and `docs/fonts.md` (only fonts under `fonts/`: `vwf` = the game's own
   12x11 pixel font, crisp, best for labels up to ~12 px tall; `fredoka` rounded bold and `nunito` plain sans for
   bigger lettering; `wght=` sets the weight, e.g. `wght=600`).
4. `$SKILL/references/graphics.md` §Edit and re-import and §Lettering.

## How to work
- `python -X utf8 tools/gfx.py info ASSET` lists the sibling files (NSCR, NCER, NCLR, .dat) and cell count.
- Export the original: `python -X utf8 tools/gfx.py export ASSET VIEW --out work/gfx/src/<name>.png [--opts "pal=..."]`
  (VIEW: linear | map | cell:N | tiles). Zoom it with `python -X utf8 $SKILL/scripts/sheet.py PNG --zoom 3 --out
  <scratch>.png` and Read that. Read pixel indices with a short throwaway PIL script (P-mode PNG: the value is the
  palette index) to pick the ink, outline and background indices of the original lettering.
- Write `gfx/<group>.tsv`: `asset<TAB>view<TAB>png<TAB>options<TAB>rect<TAB>English<TAB>style`, one row per label;
  rows for the same png apply in order on one picture. rect = x,y,w,h covering the WHOLE Japanese label (dakuten,
  outline, shadow). style: `font= size= wght= ink= outline= fill= align= valign= xscale= lh= dx= dy= cut= rotate=`.
  `fill=IDX` clears the rect to that index first (use the label's background index; for text over artwork use a
  rect hugging the glyphs and the background index around them). Run `python -X utf8 tools/gfx.py gen <group>`.
- A row can't express it (gradient fill, two-colour outline, a shadow, inpainting over a photo, a bitmap the
  generator can't place): write `tools/gfx_<group>.py` that produces the PNGs into `gfx/out/<group>/` from the
  exported originals, and list its outputs in `gfx/<group>.tsv` with only the first 4 columns. Only palette indices
  the original uses; index 0 is transparent.
- The png must keep the exact size of the exported view. Never move or change pixels outside the label rects.
- Shared tiles: in map and cell views two picture pixels can point at the same character byte (a repeated tile).
  `python -X utf8 tools/gfx.py apply --check` imports every row and fails on such a clash, naming pixels: then shrink
  the rect off the shared tile (usually blank border tiles) or report it.

## You may write only
- `gfx/<group>.tsv`, `gfx/out/<group>/`, `tools/gfx_<group>.py`, scratch files under `work/gfx/`. Don't edit
  `tools/gfx.py`, the build, `glossary.md` or another group's files; don't run the build or an emulator, and don't
  commit. If you need a change to shared code, describe it in your report.

## Style
- One font, size and fill per label class within a group (all room banners alike). Full words: condense (`xscale`
  0.8-0.9) or a smaller size before abbreviating; if it still won't fit, report the shortest wording you'd accept.
- Match the original's colours (its ink, outline/glow indices) and position (centred where the JP is centred).
- Vertical Japanese labels: English rotated (`rotate=90`, reads top to bottom) unless stacked letters read better on
  that art; say which you chose.
- Readable at 1x on a DS screen: check zoomed, every letter clear, no mushy anti-aliasing (TTF lettering is
  thresholded to the ink index; raise `size` or `wght` if strokes break up, tune `cut=`).

## Check every image, offline
- `python -X utf8 $SKILL/scripts/sheet.py gfx/out/<group>/<png> --compare work/gfx/src/<orig>.png --zoom 3 --out
  <scratch>.png` and Read it: every letter readable, nothing left of the Japanese.
- `python -X utf8 $SKILL/scripts/rectcover.py work/gfx/src/<orig>.png x,y,w,h.. --new gfx/out/<group>/<png>` exits
  0 (rects cover the Japanese, no pixel changed outside them).
- `python -X utf8 tools/gfx.py apply --check` exits 0.

## Report (your final message)
Per group: rows done, rows not done and why, new terms (`JP<TAB>EN`), shared-code changes you need, and which
warp scene shows each image (`tools/debug/scenes.tsv`) if you know.
