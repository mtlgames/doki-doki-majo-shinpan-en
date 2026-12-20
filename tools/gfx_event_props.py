"""event_props: headlines on the story-CG props (tabloid, UMA newspaper, magazine; TalkBg_*_m cell 0, 256x192) and the
Yamada ID card (ItemObj_Yamada, linear 128x256). The papers are drawn tilted, so a tsv row can't do them. Per label:
  1. the JP's core pixels (listed palette indices inside a window) are found,
  2. the core grown by `grow` px is erased by copying, along each row, the nearest untouched index (left or right),
  3. the English is set in fredoka (tilted to the JP's own angle, centred on the JP core, scaled to its length) with
     an ink index and optional rings of outline indices.
Only palette indices the picture already uses are written; pixels outside the printed rects don't change."""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import gfx  # noqa: E402

MAIN = "_Data/Bg/Talk/Event/Main/TalkBg_"


def dilate(mask, n):
    img = Image.fromarray((mask * 255).astype(np.uint8))
    for _ in range(n):
        img = img.filter(ImageFilter.MaxFilter(3))
    return np.asarray(img) > 0


def core_of(idx, win, ids):
    x, y, w, h = win
    core = np.zeros(idx.shape, bool)
    core[y:y + h, x:x + w] = np.isin(idx[y:y + h, x:x + w], ids)
    return core


def axis_of(core):
    ys, xs = np.nonzero(core)
    cx, cy = xs.mean(), ys.mean()
    vals, vecs = np.linalg.eigh(np.cov(np.vstack([xs - cx, -(ys - cy)])))
    vx, vy = vecs[:, 1]
    if vx < 0 or (abs(vx) < 1e-9 and vy < 0):
        vx, vy = -vx, -vy
    return float(np.degrees(np.arctan2(vy, vx)))  # direction of the long axis, ccw from +x, y up


def erase(idx, mask, side="nearest"):
    """Fill each masked run of a row from its left neighbour, right neighbour, or each half from the nearer one."""
    H, W = idx.shape
    out = idx.copy()
    if isinstance(side, int):  # a flat paper colour
        out[mask] = side
        return out
    for j in range(H):
        row = mask[j]
        if not row.any():
            continue
        i = 0
        while i < W:
            if not row[i]:
                i += 1
                continue
            k = i
            while k < W and row[k]:
                k += 1
            left = idx[j, i - 1] if i > 0 else idx[j, k] if k < W else 0
            right = idx[j, k] if k < W else left
            half = {"nearest": (i + k) // 2, "left": k, "right": i}[side]
            out[j, i:half] = left
            out[j, half:k] = right
            i = k
    return out


def render(lines, size, angle, xscale=1.0, weight=700, lh=None, font="fredoka", align="c"):
    """Boolean mask of the lines of text, set at `angle` degrees counter-clockwise (0 = left to right)."""
    s = 4
    f = gfx.ttf(font, size * s, weight)
    lh = lh or size * 1.15
    wmax = max(int(f.getlength(t)) for t in lines) + 8 * s
    m = Image.new("L", (wmax, int(lh * s * len(lines)) + 8 * s), 0)
    d = ImageDraw.Draw(m)
    for i, t in enumerate(lines):
        w = f.getlength(t)
        x = {"l": 0, "r": wmax - 8 * s - w}.get(align, (wmax - 8 * s - w) / 2) + 4 * s
        d.text((x, i * lh * s + 4 * s), t, font=f, fill=255)
    m = m.crop(m.getbbox())
    if xscale != 1:
        m = m.resize((max(1, round(m.width * xscale)), m.height), Image.LANCZOS)
    if angle:
        m = m.rotate(angle, expand=True, resample=Image.BICUBIC)
    m = m.resize((max(1, round(m.width / s)), max(1, round(m.height / s))), Image.BOX)
    return np.asarray(m) >= 110


def render_crisp(lines, angle, align="c", lh=12, scale=1):
    """The game's own pixel font, kept pixel-exact: quarter turns by transposing, the remaining tilt as a row/column
    shear (nearest neighbour), so every stroke stays one crisp pixel."""
    f = gfx.VwfFont(scale)
    wmax = max(f.getlength(t) for t in lines)
    m = Image.new("L", (wmax + 2, int(lh * len(lines)) + 2), 0)
    for i, t in enumerate(lines):
        w = f.getlength(t)
        x = {"l": 0, "r": wmax - w}.get(align, (wmax - w) // 2) + 1
        f.draw(m, x, int(i * lh) + 1, t)
    m = m.crop(m.getbbox())
    k = int(round(angle / 90.0)) % 4  # quarter turns ccw
    resid = angle - round(angle / 90.0) * 90
    a = np.rot90(np.asarray(m), k)
    t = np.tan(np.radians(resid))
    h, w = a.shape
    if abs(t) > 1e-6:
        if k % 2 == 0:  # reading along x: shift rows up/down with x
            pad = int(abs(t) * w) + 2
            out = np.zeros((h + 2 * pad, w), a.dtype)
            for x in range(w):
                s = int(round(-t * (x - w / 2) * (1 if k == 0 else -1)))
                out[pad + s:pad + s + h, x] = a[:, x]
        else:  # reading along y: shift columns left/right with y
            pad = int(abs(t) * h) + 2
            out = np.zeros((h, w + 2 * pad), a.dtype)
            for y in range(h):
                s = int(round(t * (y - h / 2) * (1 if k == 3 else -1)))
                out[y, pad + s:pad + s + w] = a[y]
        a = out
    return a >= 128


def place(idx, mask, cx, cy, ink, rings=()):
    """Draw `mask` centred on (cx, cy) in ink, with rings = [(index, width px), ...] growing outwards."""
    H, W = idx.shape
    mh, mw = mask.shape
    ox, oy = round(cx - mw / 2), round(cy - mh / 2)
    full = np.zeros((H, W), bool)
    y0, y1, x0, x1 = max(oy, 0), min(oy + mh, H), max(ox, 0), min(ox + mw, W)
    full[y0:y1, x0:x1] = mask[y0 - oy:y1 - oy, x0 - ox:x1 - ox]
    out, touched = idx.copy(), full.copy()
    grown, prev = 0, full
    for index, width in rings:
        grown += width
        cur = dilate(full, grown)
        out[cur & ~prev] = index
        touched |= cur
        prev = cur
    out[full] = ink
    return out, touched


def length_along(core, angle_deg):
    ys, xs = np.nonzero(core)
    a = np.radians(angle_deg)
    t = xs * np.cos(a) - ys * np.sin(a)
    return float(t.max() - t.min() + 1)


class Pic:
    def __init__(self, asset, view, opts=None):
        self.img = gfx.export(asset, view, opts or {})
        self.pal = self.img.getpalette()
        self.orig = np.asarray(self.img).copy()
        self.idx = self.orig.copy()
        self.touched = np.zeros(self.idx.shape, bool)

    def label(self, win, ids, lines, size, grow=3, angle=None, ink=None, rings=(), xscale=1.0, fit=None,
              weight=700, lh=None, reading=0, align="c", dx=0, dy=0, anchor="c", font="fredoka", fill="nearest", band=None, crisp=False, erase_it=True):
        """win=(x,y,w,h) holds only this label's JP; ids = its ink indices. angle = text direction (ccw degrees,
        None = measured from the core; vertical labels pass reading=-90 to read top to bottom)."""
        if isinstance(ids, (int, float)):  # a luminance threshold: every pixel darker than it
            lum = np.array(self.pal, float).reshape(-1, 3).mean(axis=1)
            x, y, w, h = win
            core = np.zeros(self.orig.shape, bool)
            core[y:y + h, x:x + w] = lum[self.orig[y:y + h, x:x + w]] < ids
        else:
            core = core_of(self.orig, win, ids)
        if band:  # keep only core pixels within hw px of the segment (x0, y0)-(x1, y1)
            x0, y0, x1, y1, hw = band
            yy, xx = np.mgrid[0:core.shape[0], 0:core.shape[1]]
            sx, sy = x1 - x0, y1 - y0
            tt = np.clip(((xx - x0) * sx + (yy - y0) * sy) / (sx * sx + sy * sy), 0, 1)
            core &= np.hypot(xx - (x0 + tt * sx), yy - (y0 + tt * sy)) <= hw
        if not core.any():
            raise ValueError(f"{lines}: no ink in {win}")
        long_axis = axis_of(core)
        base = long_axis if angle is None else angle
        if ink == "auto":  # the darkest index the core pixels really use
            lum = np.array(self.pal, float).reshape(-1, 3).mean(axis=1)
            used, counts = np.unique(self.orig[core], return_counts=True)
            ink = int(min((u for u, c in zip(used, counts) if c >= 4), key=lambda u: lum[u]))
        ang = base + reading  # reading direction of the English, ccw degrees (y up)
        ys, xs = np.nonzero(core)
        mask_erase = dilate(core, grow)
        if erase_it:
            self.idx = erase(self.idx, mask_erase, fill)
            self.touched |= mask_erase
        if not lines:  # erase only
            yy, xx = np.nonzero(mask_erase)
            print(f"  erase only  rect {xx.min()},{yy.min()},{xx.max() - xx.min() + 1},{yy.max() - yy.min() + 1}")
            return
        probe = render(lines, size, 0, xscale, weight, lh, font, align) if not crisp else None
        if fit:  # scale the size so the text's longest line spans `fit` x the JP's length
            jp = length_along(core, long_axis)
            size = max(4, round(size * fit * jp / max(probe.shape[1], 1)))
            probe = render(lines, size, 0, xscale, weight, lh, font, align)
        if crisp:
            mask = render_crisp(lines, ang, align, lh or 12)
            probe = render_crisp(lines, 0, align, lh or 12)
        else:
            mask = render(lines, size, ang, xscale, weight, lh, font, align)
        a = np.radians(ang)
        ux, uy = np.cos(a), -np.sin(a)  # reading direction in screen coordinates
        vx, vy = -uy, ux
        t, s = xs * ux + ys * uy, xs * vx + ys * vy
        tc = (t.min() + probe.shape[1] / 2) if anchor == "start" else (t.max() - probe.shape[1] / 2) if anchor == "end" \
            else (t.min() + t.max()) / 2
        sc = (s.min() + s.max()) / 2
        cx, cy = tc * ux + sc * vx + dx, tc * uy + sc * vy + dy
        self.idx, t = place(self.idx, mask, cx, cy, ink, rings)
        self.touched |= t
        yy, xx = np.nonzero(mask_erase | t)
        print(f"  {lines} size {size} angle {base + reading:.1f}  rect {xx.min()},{yy.min()},"
              f"{xx.max() - xx.min() + 1},{yy.max() - yy.min() + 1}")

    def save(self, path):
        img = Image.fromarray(self.idx, "P")
        img.putpalette(self.pal)
        img.info["transparency"] = 0
        img.save(path, transparency=0)


def main():
    out = ROOT / "gfx" / "out" / "event_props"
    out.mkdir(parents=True, exist_ok=True)

    # ---- tabloid (01_13): blue column, red 226 with white 40 / blue 63 rings, white 40 columns
    p = Pic(MAIN + "01_13_m.NCBR", "cell:0")
    print("tabloid")
    p.label((132, 8, 66, 36), [226], ["Yet Again"], 13, grow=4, ink=226, rings=[(40, 1), (63, 1)], fit=1.0)
    p.label((132, 40, 58, 152), [226], ["Sighted?"], 36, grow=5, ink=226, rings=[(40, 2), (63, 1)], reading=180,
            anchor="start", fill="right")
    p.label((205, 22, 50, 134), [40], ["Flying"], 28, grow=3, ink=40, reading=180, anchor="start",
            band=(238, 24, 222, 152, 14))
    p.label((172, 15, 48, 177), [40], ["Humanoid"], 28, grow=3, ink=40, reading=180, anchor="start",
            band=(207, 18, 186, 192, 13))
    p.save(out / "TalkBg_01_13_m.png")

    # ---- UMA newspaper (01_21): blurred teal print on pale paper
    p = Pic(MAIN + "01_21_m.NCBR", "cell:0")
    print("newspaper")
    p.label((115, 139, 12, 10), 218, [], 0, grow=1)  # the JP's long-vowel bar and "!" that run past the band
    p.label((113, 149, 8, 12), 218, [], 0, grow=1)
    p.label((119, 80, 33, 82), 218, ["Town in", "Total Panic!"], 11, grow=1, ink="auto", reading=180, anchor="start",
            band=(141, 83, 123, 158, 11), lh=11.5, crisp=True)
    p.save(out / "TalkBg_01_21_m.png")

    # ---- magazine (01_22): white headline with black outline, tilted
    p = Pic(MAIN + "01_22_m.NCBR", "cell:0")
    print("magazine")
    band = (88, 10, 228, 31, 15)
    p.label((70, 0, 75, 45), [1], [], 0, grow=3, band=band)  # over the grey photo: copy the neighbours
    p.label((145, 0, 92, 45), [1], [], 0, grow=3, band=band, fill=255)  # over the white page
    p.label((153, 0, 84, 46), 245, [], 0, grow=0, band=(88, 10, 228, 31, 12), fill=255)  # its grey edge pixels
    p.label((70, 0, 175, 45), [1], ["Black Shadow Racing", "Through the Moonlit Night!!"], 12, grow=3, ink=255,
            rings=[(1, 1)], band=band, lh=12, dy=2, anchor="start", crisp=True, erase_it=False)
    p.save(out / "TalkBg_01_22_m.png")

    # ---- Yamada ID card: name 山田喜一郎, sex 男, age 48歳 (and their pseudo-script labels, whose slots the English
    # needs) cleared to each row's own stripe, then set in the VWF in the card's dark blue, left-aligned with the
    # KIICHIRO-YAMADA heading. The small sprite (ItemObj_Yamada, 90x68 at the top left of 128x256) is the same card
    # scaled by 90/256: its fields are cleared the same way and get the English mask scaled down (3 px text, as
    # unreadable as the JP it replaces at that size; the full-screen card is the one the player reads).
    big = Pic(MAIN + "02_12_m.NCBR", "cell:0")
    small = Pic("_Data/scene/Object/ItemObj_Yamada.NCBR", "linear")
    print("id card")
    fields = [((131, 33, 108, 13), [("Kiichiro Yamada", 131, 34, "l"), ("Male", 237, 34, "r")]),
              ((131, 47, 70, 12), [("Age 48", 131, 48, "l")])]
    f = gfx.VwfFont(1)
    text = Image.new("L", big.idx.shape[::-1], 0)
    for rect, words in fields:
        clear_rows(big, rect)
        for word, x, y, align in words:
            f.draw(text, x - f.getlength(word) if align == "r" else x, y, word)
    mask = np.asarray(text) > 0
    big.idx[mask] = 102  # (24, 131, 172): the heading's dark blue
    big.touched |= mask
    big.save(out / "TalkBg_02_12_m.png")
    for rect in ((46, 12, 41, 4), (46, 17, 25, 4)):  # the same fields between the small card's rule lines
        clear_rows(small, rect)
    cover = np.asarray(text.resize((90, 68), Image.BOX), float) / 255
    dark, mid = nearest(small, (57, 156, 205)), nearest(small, (156, 213, 238))  # the small card's softer blues
    for level, index in ((0.18, mid), (0.4, dark)):
        hit = np.zeros(small.idx.shape, bool)
        hit[:68, :90] = cover >= level
        small.idx[hit] = index
        small.touched |= hit
    small.save(out / "ItemObj_Yamada.png")


def clear_rows(pic, rect):
    """Each row of rect takes that row's most common index across the rect: the card's stripes and rule lines stay,
    the lettering goes."""
    x, y, w, h = rect
    for j in range(y, y + h):
        vals, counts = np.unique(pic.orig[j, x:x + w], return_counts=True)
        pic.idx[j, x:x + w] = vals[counts.argmax()]
    pic.touched[y:y + h, x:x + w] = True
    print(f"  cleared rect {x},{y},{w},{h}")


def nearest(pic, rgb):
    """The index the picture already uses whose colour is closest to rgb."""
    pal = np.array(pic.pal, float).reshape(-1, 3)
    used = np.unique(pic.orig)
    used = used[used != 0]
    return int(used[np.argmin(((pal[used] - rgb) ** 2).sum(axis=1))])


if __name__ == "__main__":
    main()
