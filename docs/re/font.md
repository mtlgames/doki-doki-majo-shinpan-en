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

## Plan for Phase 5 engine spike (preview)

1. Test rendering crisp proportional 1bpp English glyphs (e.g. 5–8 px wide, fitting cleanly in the 12×11 cell with 1 px drop-shadow clearance) in `_Data/font/font.NFTR` with updated `CWDH` metrics.
2. Patch the ARM9 typewriter `+2`-byte step at `0x02047A50` to step `+1` for single-byte ASCII (`< 0x80`) and `+2` for 2-byte Shift-JIS (`>= 0x80`) so `0x1B` tags are never split and typing is smooth.
3. Measure exact pixel widths and line counts in-game for every text box group (dialogue, choices, character nameplate, item title/description, extra episode list, save/load slots, confirmation/unlock banners, backlog) and record them in `docs/boxes.tsv`.
