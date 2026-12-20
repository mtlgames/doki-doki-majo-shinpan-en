"""font.py: proportional 1bpp English VWF font builder for _Data/font/font.NFTR.

Reads fonts/vwf_en.txt (95 printable ASCII glyphs 0x20..0x7E in 12x11 cells), updates CGLP bitmaps
and CWDH (left, glyph_width, char_width) metrics inside _Data/font/font.NFTR, exports widths TSV for
boxes.py / lint, and renders a zoomed preview sheet for visual inspection.

    python -X utf8 tools/font.py preview [--out work/scratch/font_preview.png]
    python -X utf8 tools/font.py widths  [--out fonts/vwf_widths.tsv]
"""
from __future__ import annotations

import argparse
import re
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FONT_SRC = ROOT / "fonts" / "vwf_en.txt"
WIDTHS_TSV = ROOT / "fonts" / "vwf_widths.tsv"

CELL_W = 12
CELL_H = 11
GLYPH_BYTES = 17  # ceil(12 * 11 / 8) = 17
ASCII_FIRST = 0x20
ASCII_LAST = 0x7E
ASCII_COUNT = ASCII_LAST - ASCII_FIRST + 1  # 95

HEADER_RE = re.compile(r"^\[([0-9A-Fa-f]{2})\]\s+(\S+)(.*)$")


def load_glyphs(path: Path = FONT_SRC) -> dict[int, dict]:
    """Parse fonts/vwf_en.txt -> {codepoint: {'rows': [str], 'left': int, 'gw': int, 'adv': int}}."""
    lines = path.read_text(encoding="utf-8").splitlines()
    glyphs: dict[int, dict] = {}
    i = 0
    while i < len(lines):
        line = lines[i].strip()
        if not line or line.startswith("#"):
            i += 1
            continue
        m = HEADER_RE.match(line)
        if not m:
            raise ValueError(f"{path}:{i + 1}: unexpected line {line!r}")
        code = int(m.group(1), 16)
        rest = m.group(3)
        opts = {}
        for tok in rest.split():
            k, _, v = tok.partition("=")
            if k in ("left", "adv", "gw"):
                opts[k] = int(v)
        i += 1
        rows = []
        for r in range(CELL_H):
            if i >= len(lines):
                raise ValueError(f"{path}: truncated glyph 0x{code:02X}")
            row = lines[i].strip()
            if len(row) != CELL_W or set(row) - {".", "#"}:
                raise ValueError(f"{path}:{i + 1}: bad bitmap row for 0x{code:02X}: {row!r}")
            rows.append(row)
            i += 1
        # Compute tight ink width
        max_x = -1
        for row in rows:
            pos = row.rfind("#")
            if pos > max_x:
                max_x = pos
        gw = opts.get("gw", max_x + 1 if max_x >= 0 else 0)
        left = opts.get("left", 0)
        adv = opts.get("adv", left + gw + 1 if gw > 0 else 3)
        if not (-128 <= left <= 127) or not (0 <= gw <= CELL_W) or not (1 <= adv <= CELL_W):
            raise ValueError(f"{path}: bad metrics for 0x{code:02X}: left={left}, gw={gw}, adv={adv}")
        if code in glyphs:
            raise ValueError(f"{path}: duplicate glyph 0x{code:02X}")
        glyphs[code] = {"rows": rows, "left": left, "gw": gw, "adv": adv}

    missing = [c for c in range(ASCII_FIRST, ASCII_LAST + 1) if c not in glyphs]
    if missing:
        raise ValueError(f"{path}: missing ASCII glyphs {[hex(c) for c in missing[:10]]}")
    return glyphs


def pack_glyph_1bpp(rows: list[str]) -> bytes:
    """Pack 12x11 bitmap rows MSB-first into 17 bytes (NFTR 1bpp CGLP format)."""
    bits = "".join("1" if c == "#" else "0" for row in rows for c in row)
    assert len(bits) == CELL_W * CELL_H == 132
    bits += "0" * (GLYPH_BYTES * 8 - len(bits))
    return bytes(int(bits[j : j + 8], 2) for j in range(0, len(bits), 8))


def ascii_widths(path: Path = FONT_SRC) -> list[int]:
    """Return 96-byte advance table for ASCII 0x20..0x7F (0x7F defaults to 6)."""
    glyphs = load_glyphs(path)
    out = [glyphs[c]["adv"] for c in range(ASCII_FIRST, ASCII_LAST + 1)]
    out.append(6)  # 0x7F placeholder
    return out


def char_width_map(path: Path = FONT_SRC) -> dict[str, int]:
    """Return {char: px_advance} for ASCII 0x20..0x7E (plus fullwidth/halfwidth defaults)."""
    glyphs = load_glyphs(path)
    return {chr(c): glyphs[c]["adv"] for c in range(ASCII_FIRST, ASCII_LAST + 1)}


def measure_px(text: str, widths: dict[str, int] | None = None) -> int:
    """Measure pixel width of a single line (no control tokens) matching NNS_G2dTextCanvas."""
    if widths is None:
        widths = char_width_map()
    total = 0
    for ch in text:
        if ch in widths:
            total += widths[ch]
        elif 0xFF61 <= ord(ch) <= 0xFF9F:  # halfwidth katakana
            total += 6
        else:
            total += 12  # fullwidth Shift-JIS
    return total


def patch_nftr(nftr_bytes: bytes, path: Path = FONT_SRC) -> bytes:
    """Replace glyphs 0..94 (ASCII 0x20..0x7E) in _Data/font/font.NFTR with VWF glyphs + metrics."""
    if nftr_bytes[:4] != b"RTFN":
        raise ValueError("not an NFTR file")
    glyphs = load_glyphs(path)
    out = bytearray(nftr_bytes)

    # Locate PLGC and HDWC blocks from FINF
    hsize = struct.unpack_from("<H", out, 12)[0]
    if out[hsize : hsize + 4] != b"FNIF":
        raise ValueError("missing FINF block")
    cglp_data_off, cwdh_data_off, _cmap = struct.unpack_from("<III", out, hsize + 16)
    # FINF offsets point to payload right after block header (magic+size = 8 bytes)
    cglp_blk = cglp_data_off - 8
    cwdh_blk = cwdh_data_off - 8
    if out[cglp_blk : cglp_blk + 4] != b"PLGC" or out[cwdh_blk : cwdh_blk + 4] != b"HDWC":
        raise ValueError("unexpected NFTR block offsets")

    cw, ch, glen, _base, _maxw, bpp, _rot = struct.unpack_from("<BBHBBBB", out, cglp_blk + 8)
    if (cw, ch, glen, bpp) != (CELL_W, CELL_H, GLYPH_BYTES, 1):
        raise ValueError(f"unexpected CGLP format: {cw}x{ch} glen={glen} bpp={bpp}")

    first_idx, last_idx, _nxt = struct.unpack_from("<HHI", out, cwdh_blk + 8)
    if first_idx != 0 or last_idx < ASCII_COUNT - 1:
        raise ValueError(f"unexpected CWDH range: {first_idx}..{last_idx}")

    cglp_glyphs = cglp_blk + 16
    cwdh_entries = cwdh_blk + 16

    for idx in range(ASCII_COUNT):
        code = ASCII_FIRST + idx
        g = glyphs[code]
        packed = pack_glyph_1bpp(g["rows"])
        g_off = cglp_glyphs + idx * GLYPH_BYTES
        out[g_off : g_off + GLYPH_BYTES] = packed
        w_off = cwdh_entries + idx * 3
        struct.pack_into("<bBB", out, w_off, g["left"], g["gw"], g["adv"])

    return bytes(out)


def write_widths_tsv(out_path: Path = WIDTHS_TSV, src: Path = FONT_SRC) -> Path:
    """Write 'char<TAB>px' TSV for boxes.py --widest --widths."""
    glyphs = load_glyphs(src)
    lines = [f"{chr(c)}\t{glyphs[c]['adv']}" for c in range(ASCII_FIRST, ASCII_LAST + 1)]
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    return out_path


def render_preview(out_path: Path, src: Path = FONT_SRC, scale: int = 3) -> Path:
    """Render a zoomed PNG preview of all 95 glyphs plus sample proportional sentences."""
    from PIL import Image

    glyphs = load_glyphs(src)
    samples = [
        " !\"#$%&'()*+,-./0123456789:;<=>?",
        "@ABCDEFGHIJKLMNOPQRSTUVWXYZ[\\]^_",
        "`abcdefghijklmnopqrstuvwxyz{|}~",
        "The quick brown fox jumps over the lazy dog.",
        "Akuji Nishimura | Angel Lulu | Maho Akai | Kiichiro Yamada",
        "Yuma Mochizuki | Merry Watabiki | Ayame Mido | Maria Abe",
    ]
    pad = 6
    line_h = 14
    w = 320
    h = pad * 2 + len(samples) * line_h + 4
    img = Image.new("RGB", (w, h), (22, 24, 48))
    px = img.load()

    def draw_line(text: str, x0: int, y0: int):
        x = x0
        for ch in text:
            code = ord(ch)
            if code not in glyphs:
                continue
            g = glyphs[code]
            # Drop shadow at (x+1, y+1) then white foreground at (x, y)
            for dy, row in enumerate(g["rows"]):
                for dx, bit in enumerate(row):
                    if bit == "#":
                        sx, sy = x + g["left"] + dx + 1, y0 + dy + 1
                        if 0 <= sx < w and 0 <= sy < h:
                            px[sx, sy] = (10, 10, 20)
            for dy, row in enumerate(g["rows"]):
                for dx, bit in enumerate(row):
                    if bit == "#":
                        fx, fy = x + g["left"] + dx, y0 + dy
                        if 0 <= fx < w and 0 <= fy < h:
                            px[fx, fy] = (255, 255, 255)
            x += g["adv"]

    for i, s in enumerate(samples):
        draw_line(s, pad, pad + i * line_h)

    img = img.resize((w * scale, h * scale), Image.NEAREST)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path)
    return out_path


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p1 = sub.add_parser("preview", help="render zoomed PNG preview of the VWF font")
    p1.add_argument("--out", type=Path, default=ROOT / "work" / "scratch" / "font_preview.png")
    p2 = sub.add_parser("widths", help="write fonts/vwf_widths.tsv")
    p2.add_argument("--out", type=Path, default=WIDTHS_TSV)
    a = ap.parse_args(argv)
    if a.cmd == "preview":
        p = render_preview(a.out)
        print(f"wrote {p}")
    elif a.cmd == "widths":
        p = write_widths_tsv(a.out)
        print(f"wrote {p}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
