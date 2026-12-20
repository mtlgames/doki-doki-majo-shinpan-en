# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| `fonts/vwf_en.txt` | Drawn for this project (custom 12×11 1bpp proportional ASCII glyph set) | MIT (same as repo) | yes | In-game VWF English text (`_Data/font/font.NFTR` glyphs `0..94`, ASCII `0x20..0x7E`); also small redrawn graphics labels (`tools/gfx.py` `font=vwf`) | — |
| `fonts/fredoka/Fredoka[wdth,wght].ttf` | github.com/google/fonts `ofl/fredoka` (2026-12) | SIL OFL 1.1 (`fonts/fredoka/OFL.txt`) | yes | Large rounded graphics lettering (`tools/gfx.py` `font=fredoka`) | — |
| `fonts/nunito/Nunito[wght].ttf` | github.com/google/fonts `ofl/nunito` (2026-12) | SIL OFL 1.1 (`fonts/nunito/OFL.txt`) | yes | Graphics lettering, plain sans (`font=nunito`) | — |
