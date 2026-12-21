"""Nitro graphics (RGCN NCGR/NCBR + NCLR + NSCR/NCER) export, import and English lettering for this game.

    python -X utf8 tools/gfx.py export ASSET VIEW --out PNG [--pal NCLR]   indexed PNG (palette from the NCLR)
    python -X utf8 tools/gfx.py import ASSET VIEW PNG --out FILE [--pal NCLR]   write the PNG's indices back
    python -X utf8 tools/gfx.py info ASSET                                 header, size, cells
    python -X utf8 tools/gfx.py gen GROUP                                  gfx/<GROUP>.tsv -> gfx/out/<GROUP>/*.png
    python -X utf8 tools/gfx.py apply [--check]                            every gfx/*.tsv row's PNG into a ROM copy
                                                                           (the build calls apply_all)

ASSET is a NitroFS path (`_Data/Title/MainTitleObject_01.NCBR`). VIEW says which pixels make the picture:
  linear       the whole bitmap (NCBR, row-major)          tiles        the tile sheet, 32 tiles wide
  map          through the same-stem .NSCR (or map=PATH)   cell:N       NCER cell N (same-stem .NCER, or ncer=PATH)
Every picture pixel maps to one byte of character data, so import writes indices back exactly where they came
from. A byte shown twice (a tile the map repeats, flipped or not) must get the same new value twice, or import
fails and names the pixels. For a map view, the option `retile=1` instead rebuilds the tile set from the
picture (deduplicated, flips found) and rewrites the NSCR; `maxtiles=N` caps it at the BG's VRAM room (the boss
skill cards: 416, since their map sits at 0x6800 - screen base 13 is hardcoded, `mov r1, #0xd` at 0x0203C1E8,
found with tools/debug/watch_bgctl.lua; bank H's 32 KB would allow 480 tiles with base 15).

The palette: `pal=PATH` in the row, else the same-stem .NCLR, else the one NCLR in the folder. 8bpp throughout;
index 0 is transparent. Import takes an indexed PNG (indices used as is) or RGB(A) whose every colour is in the
palette (exact match; alpha 0 -> index 0).

gfx/<GROUP>.tsv (one row per picture to change; # comments):
  asset<TAB>view<TAB>png<TAB>options
png is relative to gfx/out/<GROUP>/. The generator `gen` reads optional lettering rows instead:
  asset<TAB>view<TAB>png<TAB>options<TAB>rect x,y,w,h<TAB>English<TAB>style
style: key=value list: font=fredoka|nunito|vwf size=N wght=N ink=IDX outline=IDX fill=IDX|keep align=c|l|r
  valign=c|t|b xscale=F lh=N (line height) dx=N dy=N (nudge) cut=N (ink threshold 0-255) rotate=90|270
  (vertical labels: 90 reads top to bottom). Lines separated by \\n in English. Several rows may letter the same
  png: they apply in order on one picture.
"""
import argparse
import struct
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
GFX = ROOT / "gfx"
OUT = GFX / "out"
FONTS = {"fredoka": ROOT / "fonts/fredoka/Fredoka[wdth,wght].ttf", "nunito": ROOT / "fonts/nunito/Nunito[wght].ttf"}

OAM_SIZES = {(0, 0): (8, 8), (0, 1): (16, 16), (0, 2): (32, 32), (0, 3): (64, 64),
             (1, 0): (16, 8), (1, 1): (32, 8), (1, 2): (32, 16), (1, 3): (64, 32),
             (2, 0): (8, 16), (2, 1): (8, 32), (2, 2): (16, 32), (2, 3): (32, 64)}

_ROM = None


def rom():
    global _ROM
    if _ROM is None:
        import extract
        _ROM = extract.load_rom()
    return _ROM


def read(path, files=None):
    if files is not None and path in files:
        return bytes(files[path])
    r = rom()
    fid = r.filenames.idOf(path)
    if fid is None:
        raise KeyError(f"{path}: not in NitroFS")
    return bytes(r.files[fid])


def exists(path):
    return rom().filenames.idOf(path) is not None


def block(data, magic):
    """(offset of the block's payload, block size) for a Nitro block by magic."""
    pos = struct.unpack_from("<H", data, 0x0C)[0]
    for _ in range(struct.unpack_from("<H", data, 0x0E)[0]):
        mag, size = struct.unpack_from("<4sI", data, pos)
        if mag == magic:
            return pos + 8, size
        pos += size
    raise ValueError(f"no {magic!r} block")


class Char:
    """RGCN character data: header fields and where the pixel bytes start."""

    def __init__(self, data):
        self.data = bytearray(data)
        p, _ = block(self.data, b"RAHC")
        self.h_tiles, self.w_tiles, fmt, self.mapping, flags, self.size, off = struct.unpack_from("<HHIIIII", self.data, p)
        self.bpp = 4 if fmt == 3 else 8
        self.linear = bool(flags & 1)
        self.off = p + off
        if self.bpp != 8:
            raise ValueError("4bpp graphics are not handled (none are in scope in this game)")

    def width(self):
        return 256 if self.w_tiles == 0xFFFF else self.w_tiles * 8


def palette(path, files=None):
    """256 RGB tuples from an NCLR's first bank."""
    data = read(path, files)
    p, _ = block(data, b"TTLP")
    _fmt, _ext, size, off = struct.unpack_from("<IIII", data, p)
    raw = data[p + off: p + off + size]
    out = []
    for i in range(0, min(len(raw), 512) - 1, 2):
        c = struct.unpack_from("<H", raw, i)[0]
        out.append(((c & 31) * 255 // 31, (c >> 5 & 31) * 255 // 31, (c >> 10 & 31) * 255 // 31))
    return out + [(255, 0, 255)] * (256 - len(out))


def sibling(asset, ext):
    stem = asset.rsplit(".", 1)[0]
    for cand in (f"{stem}.{ext}", f"{stem}.{ext.lower()}"):
        if exists(cand):
            return cand
    return None


def find_palette(asset, opts):
    if opts.get("pal"):
        return opts["pal"]
    if p := sibling(asset, "NCLR"):
        return p
    folder = asset.rsplit("/", 1)[0]
    import extract
    cands = [p for _, p in extract.nitrofs_paths(rom()) if p.rsplit("/", 1)[0] == folder and p.upper().endswith(".NCLR")]
    if len(cands) == 1:
        return cands[0]
    raise ValueError(f"{asset}: give pal=PATH (palettes in the folder: {cands})")


def pixel_map(asset, view, opts, files=None):
    """(width, height, {(x, y): byte offset into the file}) for a view of the asset."""
    ch = Char(read(asset, files))
    pix = {}
    if view == "linear":
        w = ch.width()
        h = ch.size // w
        for y in range(h):
            for x in range(w):
                pix[x, y] = ch.off + y * w + x
        return w, h, pix
    if view == "tiles":
        n = ch.size // 64
        w, h = 256, (n + 31) // 32 * 8
        for t in range(n):
            for py in range(8):
                for px in range(8):
                    pix[t % 32 * 8 + px, t // 32 * 8 + py] = ch.off + t * 64 + py * 8 + px
        return w, h, pix
    if view == "map":
        m = read(opts.get("map") or sibling(asset, "NSCR"), files)
        p, _ = block(m, b"NRCS")
        sw, sh, _mode, _fmt, size = struct.unpack_from("<HHHHI", m, p)
        tw = sw // 8
        for i in range(size // 2):
            e = struct.unpack_from("<H", m, p + 12 + i * 2)[0]
            t, hf, vf = e & 0x3FF, e >> 10 & 1, e >> 11 & 1
            tx, ty = i % tw, i // tw
            for py in range(8):
                for px in range(8):
                    sx, sy = (7 - px) if hf else px, (7 - py) if vf else py
                    pix[tx * 8 + px, ty * 8 + py] = ch.off + t * 64 + sy * 8 + sx
        return sw, sh, pix
    if view.startswith("cell:"):
        n = int(view[5:])
        c = read(opts.get("ncer") or sibling(asset, "NCER"), files)
        p, _ = block(c, b"KBEC")
        ncells, attr, cell_off, mode = struct.unpack_from("<HHII", c, p)
        boundary = 32 << (mode & 3) if mode < 4 else 32
        esz = 16 if attr & 1 else 8
        cells = p + cell_off
        oam_base = cells + ncells * esz
        noam, _cattr, oam_off = struct.unpack_from("<HHI", c, cells + n * esz)
        objs = []
        for i in range(noam):
            a0, a1, a2 = struct.unpack_from("<HHH", c, oam_base + oam_off + i * 6)
            y = (a0 & 0xFF) - 256 * ((a0 & 0xFF) >= 128)
            x = (a1 & 0x1FF) - 512 * ((a1 & 0x1FF) >= 256)
            w, h = OAM_SIZES[(a0 >> 14 & 3, a1 >> 14 & 3)]
            objs.append((x, y, w, h, a2 & 0x3FF, a1 >> 12 & 1, a1 >> 13 & 1))
        x0, y0 = min(o[0] for o in objs), min(o[1] for o in objs)
        W = max(o[0] + o[2] for o in objs) - x0
        H = max(o[1] + o[3] for o in objs) - y0
        for x, y, w, h, t, hf, vf in reversed(objs):  # OAM 0 on top
            base = ch.off + t * boundary
            for py in range(h):
                for px in range(w):
                    sx, sy = (w - 1 - px) if hf else px, (h - 1 - py) if vf else py
                    if ch.linear:
                        off = base + sy * w + sx
                    else:
                        off = base + ((sy // 8) * (w // 8) + sx // 8) * 64 + sy % 8 * 8 + sx % 8
                    pix[x - x0 + px, y - y0 + py] = off
        return W, H, pix
    raise ValueError(f"unknown view {view!r}")


def export(asset, view, opts, files=None):
    """Indexed PIL image of the view, palette attached."""
    data = read(asset, files)
    w, h, pix = pixel_map(asset, view, opts, files)
    img = Image.new("P", (w, h), 0)
    px = img.load()
    for (x, y), off in pix.items():
        if off < len(data):
            px[x, y] = data[off]
    pal = palette(find_palette(asset, opts), files)
    img.putpalette([c for rgb in pal for c in rgb])
    img.info["transparency"] = 0
    return img


def indices(img, pal):
    """2D index access for an indexed PNG, or RGB(A) matched exactly to the palette."""
    if img.mode == "P":
        return img.load()
    rgba = img.convert("RGBA")
    lut = {}
    for i, c in enumerate(pal):
        lut.setdefault(c, i)
    out = Image.new("P", img.size)
    po, pi = out.load(), rgba.load()
    bad = set()
    for y in range(img.height):
        for x in range(img.width):
            r, g, b, a = pi[x, y]
            if a == 0:
                po[x, y] = 0
            elif (r, g, b) in lut:
                po[x, y] = lut[r, g, b]
            else:
                bad.add((r, g, b))
    if bad:
        raise ValueError(f"colours not in the palette: {sorted(bad)[:8]} ({len(bad)} total)")
    return po


def import_png(asset, view, png, opts, files=None):
    """The asset's bytes with the PNG's indices written into its character data."""
    data = bytearray(read(asset, files))
    w, h, pix = pixel_map(asset, view, opts, files)
    img = Image.open(png)
    if img.size != (w, h):
        raise ValueError(f"{png}: {img.size}, the view is {(w, h)}")
    px = indices(img, palette(find_palette(asset, opts), files))
    wrote, clash = {}, []
    for (x, y), off in pix.items():
        v = px[x, y]
        if off in wrote and wrote[off][0] != v:
            clash.append(((x, y), wrote[off][1]))
            continue
        wrote[off] = (v, (x, y))
    if clash:
        raise ValueError(f"{png}: {len(clash)} pixels share character bytes with others but differ, e.g. {clash[:4]}")
    for off, (v, _) in wrote.items():
        if off < len(data):
            data[off] = v
    return bytes(data)


def _tile_keys(px, tx, ty):
    """The 8x8 tile at (tx, ty) as bytes, plain and h/v/hv flipped."""
    rows = [bytes(px[tx * 8 + x, ty * 8 + y] for x in range(8)) for y in range(8)]
    plain = b"".join(rows)
    h = b"".join(r[::-1] for r in rows)
    v = b"".join(rows[::-1])
    hv = b"".join(r[::-1] for r in rows[::-1])
    return plain, h, v, hv


def import_retile(asset, png, opts, files=None):
    """Map view with new tiles: rebuild the NCGR's character data from the PNG (8x8 tiles deduplicated, flips
    included) and rewrite the NSCR to point at them. Returns {path: bytes} for both files. maxtiles=N (option)
    is the VRAM room for this BG's characters; more distinct tiles than that fails."""
    data = bytearray(read(asset, files))
    nscr_path = opts.get("map") or sibling(asset, "NSCR")
    m = bytearray(read(nscr_path, files))
    ch = Char(data)
    if ch.linear:
        raise ValueError(f"{asset}: retile needs tiled character data")
    p, _ = block(m, b"NRCS")
    sw, sh, _mode, _fmt, msize = struct.unpack_from("<HHHHI", m, p)
    img = Image.open(png)
    if img.size != (sw, sh):
        raise ValueError(f"{png}: {img.size}, the map is {(sw, sh)}")
    px = indices(img, palette(find_palette(asset, opts), files))
    tiles, seen = [], {}
    entries = []
    tw = sw // 8
    for i in range(msize // 2):
        tx, ty = i % tw, i // tw
        old = struct.unpack_from("<H", m, p + 12 + i * 2)[0]
        keys = _tile_keys(px, tx, ty)
        for flip, k in enumerate(keys):  # 0 plain, 1 h, 2 v, 3 hv
            if k in seen:
                t = seen[k]
                break
        else:
            t, flip = len(tiles), 0
            tiles.append(keys[0])
            seen.setdefault(keys[0], t)
        hf, vf = flip & 1, flip >> 1
        entries.append((old & 0xF000) | (vf << 11) | (hf << 10) | t)
    limit = int(opts.get("maxtiles", 1024))
    if len(tiles) > limit:
        raise ValueError(f"{png}: {len(tiles)} distinct tiles, over maxtiles={limit}")
    for i, e in enumerate(entries):
        struct.pack_into("<H", m, p + 12 + i * 2, e)
    rows_t = (len(tiles) + 31) // 32
    tiles += [bytes(64)] * (rows_t * 32 - len(tiles))
    chars = b"".join(tiles)
    rp, rsize = block(data, b"RAHC")
    start, end = rp - 8, rp - 8 + rsize          # the RAHC block, header included
    head = bytearray(data[start:ch.off])         # block header + RAHC fields
    struct.pack_into("<I", head, 4, len(head) + len(chars))
    struct.pack_into("<HH", head, 8, rows_t, 32)
    struct.pack_into("<I", head, 8 + 16, len(chars))
    rest = bytearray(data[end:])
    if rest[:4] == b"SOPC":                      # SOPC keeps the sheet's width/height in tiles
        struct.pack_into("<HH", rest, 12, 32, rows_t)
    out = bytearray(data[:start]) + head + chars + rest
    struct.pack_into("<I", out, 8, len(out))
    return {asset: bytes(out), nscr_path: bytes(m)}


def parse_opts(s):
    return dict(kv.split("=", 1) for kv in (s or "").split() if "=" in kv)


def rows(group):
    path = GFX / f"{group}.tsv"
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip() and not line.startswith("#"):
            yield line.split("\t")


# ---- lettering ----

class VwfFont:
    """The project's in-game pixel font (fonts/vwf_en.txt, 12x11 1bpp), crisp at its native size; size=2 doubles."""

    def __init__(self, scale=1):
        import font as vwf
        self.glyphs, self.scale = vwf.load_glyphs(), scale

    def getlength(self, text):
        return sum(self.glyphs[ord(c)]["adv"] for c in text) * self.scale

    def draw(self, mask, x, y, text):
        px = mask.load()
        for c in text:
            g = self.glyphs[ord(c)]
            for r, row in enumerate(g["rows"]):
                for col, bit in enumerate(row):
                    if bit == "#":
                        for i in range(self.scale):
                            for j in range(self.scale):
                                px[x + (g["left"] + col) * self.scale + i, y + r * self.scale + j] = 255
            x += g["adv"] * self.scale


def ttf(name, size, wght=None):
    if name == "vwf":
        return VwfFont(max(1, size // 11))
    f = ImageFont.truetype(str(FONTS[name]), size)
    if wght:
        try:
            f.set_variation_by_axes([float(wght)] + ([100.0] if "wdth" in FONTS[name].name else []))
        except OSError:
            pass
    return f


def letter(base, rect, text, style):
    """Draw English into rect of an indexed image: fill the rect (fill=IDX, or keep), text in ink with a 1 px
    outline index. Only the palette's own indices are written; no antialiasing below 14 px."""
    st = parse_opts(style)
    img = base.copy()
    x, y, w, h = (int(v) for v in rect.split(","))
    if st.get("fill", "keep") != "keep":
        ImageDraw.Draw(img).rectangle([x, y, x + w - 1, y + h - 1], fill=int(st["fill"]))
    lines = text.split("\\n")
    size = int(st.get("size", 12))
    font = ttf(st.get("font", "fredoka"), size, st.get("wght"))
    outline = int(st["outline"]) if "outline" in st else None
    pad = 1 if outline is not None else 0
    lh = int(st.get("lh", size + 1))
    scale = float(st.get("xscale", 1))
    mask = Image.new("L", (w * 4, h * 4 + lh * len(lines)), 0)
    d = ImageDraw.Draw(mask)
    widest = max(font.getlength(line) for line in lines)
    for i, line in enumerate(lines):
        lx = {"l": 0, "r": widest - font.getlength(line)}.get(st.get("align", "c"), (widest - font.getlength(line)) / 2)
        if isinstance(font, VwfFont):
            font.draw(mask, round(lx), i * lh, line)
        else:
            d.text((round(lx), i * lh), line, font=font, fill=255)
    bbox = mask.getbbox()
    if not bbox:
        return img
    glyphs = mask.crop(bbox)
    if scale != 1:
        glyphs = glyphs.resize((max(1, round(glyphs.width * scale)), glyphs.height), Image.LANCZOS)
    glyphs = glyphs.point(lambda v: 255 if v >= int(st.get("cut", 110)) else 0)
    if st.get("rotate"):  # vertical labels: 90 = reads top to bottom, 270 = bottom to top
        glyphs = glyphs.rotate(-int(st["rotate"]), expand=True)
    gw, gh = glyphs.size
    align, valign = st.get("align", "c"), st.get("valign", "c")
    ox = x + pad + {"l": 0, "r": w - 2 * pad - gw}.get(align, (w - 2 * pad - gw) // 2) + int(st.get("dx", 0))
    oy = y + pad + {"t": 0, "b": h - 2 * pad - gh}.get(valign, (h - 2 * pad - gh) // 2) + int(st.get("dy", 0))
    if gw + 2 * pad > w or gh + 2 * pad > h:
        raise ValueError(f"{text!r}: {gw + 2 * pad}x{gh + 2 * pad} px does not fit rect {w}x{h} (size/xscale)")
    gp, ip = glyphs.load(), img.load()
    ink = int(st.get("ink", 1))
    on = {(i, j) for j in range(gh) for i in range(gw) if gp[i, j]}
    if outline is not None:
        for i, j in on:
            for di in (-1, 0, 1):
                for dj in (-1, 0, 1):
                    if (i + di, j + dj) not in on:
                        ip[ox + i + di, oy + j + dj] = outline
    for i, j in on:
        ip[ox + i, oy + j] = ink
    return img


def gen(group):
    out = OUT / group
    out.mkdir(parents=True, exist_ok=True)
    made = {}
    for r in rows(group):
        asset, view, png, opts = (r + [""] * 4)[:4]
        if len(r) < 7:
            continue
        rect, text, style = r[4], r[5], r[6]
        o = parse_opts(opts)
        base = made.get(png) or export(asset, view, o)
        made[png] = letter(base, rect, text, style)
    for png, img in made.items():
        img.save(out / png)
    print(f"{len(made)} images to {out}")
    return 0


# ---- build hook ----

def patch_uv(dat: bytes, spec: str) -> bytes:
    """Patch one or more UV rects in a sibling .dat table (`u8 count` + `count * (u8 x0, y0, x1, y1, flags)`).

    spec format: `INDEX:x0,y0,x1,y1` (semicolon-separated for multiple entries). Preserves flags and tail bytes.
    """
    out = bytearray(dat)
    if not out:
        raise ValueError("empty .dat table")
    count = out[0]
    for item in spec.split(";"):
        idx_s, sep, coords_s = item.partition(":")
        if not sep:
            raise ValueError(f"bad uv spec {item!r}; want IDX:x0,y0,x1,y1")
        idx = int(idx_s)
        x0, y0, x1, y1 = (int(v) for v in coords_s.split(","))
        if not (0 <= idx < count):
            raise ValueError(f"uv index {idx} out of range (count={count})")
        off = 1 + idx * 5
        if off + 5 > len(out):
            raise ValueError(f"uv entry {idx} past end of .dat ({len(out)} bytes)")
        if not (0 <= x0 <= x1 <= 255 and 0 <= y0 <= y1 <= 255):
            raise ValueError(f"uv coords out of byte range: {(x0, y0, x1, y1)}")
        out[off : off + 4] = bytes((x0, y0, x1, y1))
    return bytes(out)


def apply_all(rom_obj, check=False):
    """Write every gfx/*.tsv row's PNG (and optional sibling .dat UV edits) into rom_obj, in order."""
    files, count = {}, 0
    for tsv in sorted(GFX.glob("*.tsv")):
        group = tsv.stem
        for r in rows(group):
            asset, view, png, opts = (r + [""] * 4)[:4]
            path = OUT / group / png
            if not path.exists():
                raise FileNotFoundError(f"{tsv.name}: {path} missing (run gfx.py gen {group})")
            fid = rom_obj.filenames.idOf(asset)
            cur = {asset: bytes(rom_obj.files[fid])}
            o = parse_opts(opts)
            if view == "map" and o.get("retile"):
                files.update(import_retile(asset, path, o, files={**cur, **files}))
            else:
                files[asset] = import_png(asset, view, path, o, files={**cur, **files})
            if o.get("uv"):
                dat_path = sibling(asset, "dat")
                if not dat_path:
                    raise FileNotFoundError(f"{tsv.name}: no sibling .dat for {asset}")
                dat_cur = files.get(dat_path) or bytes(rom_obj.files[rom_obj.filenames.idOf(dat_path)])
                files[dat_path] = patch_uv(dat_cur, o["uv"])
            count += 1
    if not check:
        for asset, data in files.items():
            rom_obj.files[rom_obj.filenames.idOf(asset)] = data
    return count, sorted(files)


def info(asset):
    ch = Char(read(asset))
    print(f"{asset}: {ch.bpp}bpp {'linear' if ch.linear else 'tiled'} w_tiles={ch.w_tiles} h_tiles={ch.h_tiles} "
          f"mapping={ch.mapping} size={ch.size} width={ch.width()}")
    for ext in ("NSCR", "NCER", "NCLR", "dat"):
        if p := sibling(asset, ext):
            print(f"  {ext}: {p}")
    if c := sibling(asset, "NCER"):
        d = read(c)
        p, _ = block(d, b"KBEC")
        print(f"  cells: {struct.unpack_from('<H', d, p)[0]}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("export"); e.add_argument("asset"); e.add_argument("view"); e.add_argument("--out", required=True)
    e.add_argument("--opts", default="")
    i = sub.add_parser("import"); i.add_argument("asset"); i.add_argument("view"); i.add_argument("png")
    i.add_argument("--out", required=True); i.add_argument("--opts", default="")
    n = sub.add_parser("info"); n.add_argument("asset")
    g = sub.add_parser("gen"); g.add_argument("group")
    a = sub.add_parser("apply"); a.add_argument("--check", action="store_true")
    args = ap.parse_args(argv)
    if args.cmd == "export":
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        export(args.asset, args.view, parse_opts(args.opts)).save(args.out)
        print(f"wrote {args.out}")
    elif args.cmd == "import":
        Path(args.out).write_bytes(import_png(args.asset, args.view, args.png, parse_opts(args.opts)))
        print(f"wrote {args.out}")
    elif args.cmd == "info":
        info(args.asset)
    elif args.cmd == "gen":
        return gen(args.group)
    elif args.cmd == "apply":
        n, assets = apply_all(rom(), check=True)
        print(f"{n} rows, {len(assets)} assets import cleanly")
    return 0


if __name__ == "__main__":
    sys.exit(main())
