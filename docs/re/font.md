# Font & Text Rendering

## Font asset: `_Data/font/font.NFTR` (verified)

The entire game uses a single Nitro Font Resource (`_Data/font/font.NFTR`, 150,100 bytes), loaded by 11 call sites in `arm9.bin` via `0x020260A0` (`NNS_G2dFontInitAuto` at `0x020A4480`).

Verified by parsing the binary NFTR blocks:
- **Header:** magic `RTFN`, BOM `0xFEFF`, version `0x0100`, 77 blocks (`1 FNIF`, `1 PLGC`, `1 HDWC`, `74 PAMC`).
- **`FINF` (`0x10`):** `type=0`, `linefeed=11`, `alt_idx=0`, defaults `(left=0, width=12, char_width=12)`, **`encoding=2` (Shift-JIS)**.
- **`CGLP` (`0x2C`, 120,904 B):**
  - Cell size: **12×11 px**, `17 bytes/glyph`, **1 bpp**, `baseline=10`, `max_char_width=12`, `rotation=0`
  - Glyph count: **7,111 glyphs**
- **`CWDH` (`0x1D874`, 21,352 B):**
  - Per-glyph `(left, glyph_width, char_width)` for all 7,111 glyphs (`0..7110`).
  - Current `char_width` distribution: **6,953 glyphs at 12 px** (fullwidth JP/symbols), **158 glyphs at 6 px** (95 ASCII `0x20..0x7E` + 63 halfwidth katakana).
- **`CMAP` (74 blocks, `0x22BDC .. EOF`):**
  - Block 0 (`type=0` direct): **ASCII `0x0020 .. 0x007E` -> glyphs `0 .. 94`** (all 95 printable ASCII characters already mapped!).
  - Remaining 73 blocks: Shift-JIS fullwidth symbols, hiragana, katakana, halfwidth katakana, JIS level 1 & 2 kanji (`0x8140 .. 0xEAA4`).

## Rendering pipeline & native VWF (verified)

Verified by disassembling `0x0202638C..0x020264FC`, `0x02047B90..0x02047C40`, and `0x020A4038..0x020A4140`:

- **Draw calls:**
  - `0x0202638C` -> `0x020A4140` (`NNS_G2dTextCanvasDrawText`, plain strings)
  - `0x020263FC` -> `0x020A4038` (`NNS_G2dTextCanvasDrawTaggedText`, tagged strings with `0x1B` callback)
- **Native VWF confirmed:** Inside `0x020A4038`, every glyph calls `0x020A37D4` (`NNS_G2dCharCanvasDrawChar`), which draws the 1bpp bitmap and returns `char_width` from `CWDH` in `r0`. The loop then computes `x += char_width + hSpace` (`0x020A4120..0x020A4124`).
  - Therefore, **true variable-width (proportional) English works out-of-the-box** simply by updating glyph bitmaps and `CWDH` `(left, glyph_width, char_width)` widths for `0x20..0x7E` inside `_Data/font/font.NFTR` — zero VWF assembly hooks needed!
- **Drop shadow:** Dialogue drawing (`0x02047B90`) renders the string twice when shadow is enabled (`[obj+0x194] != 0`): first at `(x+1, y+1)` in palette color `3` (shadow), then at `(x, y)` in palette color `1` (foreground).
- **Line pitch:** `0x1B 0x01` advances `y += 14` (`0x0E`) px in both Dialogue (`0x02047CFC`) and Backlog (`0x02092204`).

## Phase 5 engine spike implementation (verified in-game)

1. **Proportional VWF font (`fonts/vwf_en.txt`, `fonts/vwf_widths.tsv`, `tools/font.py`):**
   - Custom MIT 12×11 1bpp proportional glyph set for all 95 printable ASCII characters (`0x20..0x7E`, baseline row 8, 9 px caps, 6 px x-height, 2 px descenders; 5 px caps / 4 px lowercase + 1 px inter-glyph advance).
   - Verified `hSpace = 0` across all 10 `NNS_G2dTextCanvas` setup callers (`0x0202620C`) and zero auto-wrap in `NNS_G2dTextCanvasDrawText` / `DrawTaggedText`.
   - Verified in-game with the 95-char + double-space glyph torture shot (`docs/screenshots/boxes/torture.png`).
2. **ARM9 patches & 3rd resident autoload block (`tools/arm9_patch.py`):**
   - **Typewriter `+1`/`+2` step (`0x02047A50`):** 4 instructions in-place (`add r0, r1, #1; add r0, r0, r2, lsr #31; str r0, [r4, #0x188]; b 0x02047A70`) so single-byte ASCII advances `+1` and Shift-JIS `>= 0x80` advances `+2` without splitting `0x1B xx` tags.
   - **3rd resident autoload block (`0x021E4A60`):** appended to `arm9.bin` before the relocated 3-entry autoload list (`module_params.bss_end` stays at `0x021E4A60` so post-autoload BSS zeroing stops strictly before the block; `OS_InitArena` main arena-lo literal at `0x0200610C` is raised past the block). Holds the 96-byte `CWDH` width table, `calc_px_width`, UI centering hooks, and all relocated ARM9 strings (all 44 verified 1-to-1 literal pointer xrefs).
   - **Pixel-accurate UI centering & layout fixes:** dialogue nameplate (`0x0204B7B4`, center `0x35`), unlock notice banner (`0x0209A938`), Save/Load confirm & complete (`0x0207B614`, `0x0207B6FC`, `0x0208FD18`, `0x0208FE00`, `0x020AA134`), Yes/No 48 px pill buttons (hooked at `0x0208A740` / `0x0208A764` after `lr` is consumed), Saving/Loading/BackupInit centered progress text + dynamic 4 px animated dots (`0x0207B678`/`C4`, `0x0208FD7C`/`C8`, `0x0209CCBC`/`F0`/`34`), and save-slot Time/Star column spacing (`0x0208D0E8` `0x77->0x64`, `0x0208D11C` `0x9C->0xA4`).
3. **Width gate (`docs/boxes.tsv`, `tools/check_boxes.py`, `docs/screenshots/boxes/`):**
   - All 41,681 entries classified into 21 exact screen-layout groups, each measured in-game with pixel rulers and committed proof shots (`boxes: 0 problems`).
