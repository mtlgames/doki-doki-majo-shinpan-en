"""Room-name banners (AdvMove/SubBack/TalkBg_*_s) and area ribbons (AdvMove/MainBack/AreaBg_*_s).

The Japanese is white (palette index 255) lettering on a soft dark halo, composited over 8bpp artwork, so a plain
rect fill cannot clear it. For every label: find the white ink, erase it and its antialiased rim (filled in from
the halo around it, so the English sits on the original dark panel), draw the English (white ink, a one pixel
half-tone edge) and, where the English is wider than the Japanese was, extend the halo with a darkening measured
from the original. Every changed pixel is snapped to a colour the file's own palette already uses. Pixels outside
the label rect are never touched.

    python -X utf8 tools/gfx_room_banners.py            writes gfx/out/room_banners/*.png and gfx/out/area_maps/*.png
"""
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gfx  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
INK = 255
FONT = ("nunito", 13, "800")  # (font, size, wght); vwf would be ("vwf", 11, None)
CUT = 110
SIGMA = 2.0
PAD_L, PAD_T, PAD_R, PAD_B = 4, 4, 5, 5  # plate margin round the ink (the old halo falls down-right)
CORNER = 4
HALL_RECT = (74, 66, 90, 50)
HALL_FONT = ("nunito", 23, "800")
HALL_MAXW = 80
ROOM_RECT = (50, 62, 156, 42)  # x, y, w, h: covers every banner's JP incl. halo
AREA_RECT = (36, 62, 184, 42)
ROOM_MAXW = 142
AREA_MAXW = 160
BAND = (30, 60, 226, 104)  # where JP ink is searched (x0, y0, x1, y1)

SUB = "_Data/AdvMove/SubBack/TalkBg_%s_s.NCGR"
MAIN = "_Data/AdvMove/MainBack/AreaBg_%s_s.NCGR"

ROOMS = {
    "01_01": "Staff Room", "01_02": "Library", "01_03": "Science Room", "01_04": "AV Room",
    "01_05": "Nurse's Office", "01_06": "Music Room", "01_09": "Girls' Locker Room",
    "02_00": "Hallway (3-A)", "02_01": "Entrance", "02_02": "School Gate", "02_03": "Clock Tower",
    "02_04": "Grounds", "02_05": "Rooftop", "02_06": "Outside Gym Storehouse", "02_07": "Gym Storehouse",
    "02_08": "Gym", "02_09": "Pool", "02_10": "Cafeteria", "02_11": "School Store", "02_12": "Walkway",
    "02_13": "Stairs", "03_00": "Way Home", "03_01": "Shopping District", "03_02": "Back Alley",
    "03_03": "Shrine", "03_04": "Maid Cafe", "03_05": "Office District", "03_06": "Akuji's House",
    "03_07": "Cafe", "03_08": "Maho's House", "04_02": "Hallway (2-D)", "04_03": "Hallway (1-C)",
    "04_05": "Clock Tower", "04_06": "Grounds",
}
AREAS = {
    "00_00": "Around the Grounds", "00_01": "Classroom Building", "00_02": "Special Classroom Building",
    "00_03": "Around the School Gate", "00_04": "Shopping District", "00_05": "Residential Area",
    "01_00": "Around the Grounds", "01_03": "Around the School Gate",
}


def disk(r):
    return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))


def dist_to(mask):
    """Distance of every pixel to the mask (and to the mask moved 1 px down-right: the halo falls that way)."""
    m = mask.astype(np.uint8)
    m = np.maximum(m, np.roll(np.roll(m, 1, 0), 1, 1))
    return cv2.distanceTransform((1 - m).astype(np.uint8), cv2.DIST_L2, 3)


def text_mask(text, spec, maxw):
    font = gfx.ttf(spec[0], spec[1], spec[2])
    mask = Image.new("L", (400, 60), 0)
    if isinstance(font, gfx.VwfFont):
        font.draw(mask, 0, 0, text)
    else:
        gfx.ImageDraw.Draw(mask).text((0, 0), text, font=font, fill=255)
    g = mask.crop(mask.getbbox())
    w = g.width
    if w > maxw:
        g = g.resize((maxw, g.height), Image.LANCZOS)
    xs = g.width / w
    g = g.point(lambda v: 255 if v >= CUT else 0)
    return np.array(g) > 0, xs


def letter(im, rect, text, spec, maxw):
    x0, y0, rw, rh = rect
    idx = np.array(im).astype(np.int32)
    pal = np.array(im.getpalette()[:768], dtype=np.float32).reshape(-1, 3)
    H, W = idx.shape
    rgb = pal[idx]
    inrect = np.zeros((H, W), bool)
    inrect[y0:y0 + rh, x0:x0 + rw] = True
    bx0, by0, bx1, by1 = BAND
    band = np.zeros((H, W), bool)
    band[by0:by1, bx0:bx1] = True
    ink = (idx == INK) & band & inrect
    if not ink.any():
        raise ValueError("no JP ink found")
    ys, xs = np.nonzero(ink)
    cx = (xs.min() + xs.max() + 1) / 2
    cy = (ys.min() + ys.max() + 1) / 2
    inkm = ink.astype(np.uint8)
    # the pink ribbon (wings, heart) lies over/beside the plate and is never touched
    r_, g_, b_ = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    pink = (r_ > 200) & (b_ > 150) & (r_ - g_ > 30) & (b_ - g_ > 10) & ~(cv2.dilate(inkm, disk(2)) > 0)
    # the English
    gm, xsc = text_mask(text, spec, maxw)
    gh, gw = gm.shape
    ox = int(round(cx - gw / 2))
    oy = int(round(cy - gh / 2))
    new = np.zeros((H, W), bool)
    new[oy:oy + gh, ox:ox + gw] = gm
    # one dark plate under the label, covering the old halo and the new text: art blurred from outside it, darkened
    nys, nxs = np.nonzero(new)
    px0, px1 = min(xs.min(), nxs.min()) - PAD_L, max(xs.max(), nxs.max()) + PAD_R
    py0, py1 = min(ys.min(), nys.min()) - PAD_T, max(ys.max(), nys.max()) + PAD_B
    core = np.zeros((H, W), np.uint8)
    core[py0 + CORNER:py1 - CORNER + 1, px0 + CORNER:px1 - CORNER + 1] = 1
    plate = cv2.dilate(core, disk(CORNER)) > 0
    # darkening measured on this file: ring 2-3 px from the ink against the art 10-12 px away
    dold = dist_to(inkm > 0)
    near = (dold >= 2) & (dold < 4) & ~pink
    far = (dold >= 10) & (dold < 13) & ~pink & ~plate
    if far.sum() > 20:
        ratio = np.clip(rgb[near].mean(0) / np.maximum(rgb[far].mean(0), 1), 0.3, 0.75)
    else:
        ratio = np.array([0.5, 0.5, 0.55], np.float32)
    inplate = plate & ~pink & inrect
    known = (~plate & ~pink).astype(np.float32)
    bg = rgb.copy()
    todo = inplate.copy()
    for s in (4.0, 8.0, 16.0, 32.0):
        num = cv2.GaussianBlur(rgb * known[..., None], (0, 0), s)
        den = cv2.GaussianBlur(known, (0, 0), s)
        ok = todo & (den > 0.15)
        bg[ok] = (num / np.maximum(den, 1e-3)[..., None])[ok]
        todo &= ~ok
    bg[todo] = (num / np.maximum(den, 1e-3)[..., None])[todo]
    out = rgb.copy()
    out[inplate] = bg[inplate] * ratio
    dnew = dist_to(new)
    edge = (dnew <= 1.5) & ~new & ~pink
    out[edge] = 0.45 * 255 + 0.55 * out[edge]
    out[new] = 255
    changed = inplate | edge | new
    if (changed & ~inrect).any():
        raise ValueError(f"{text!r}: lettering leaves rect {rect}")
    used = [i for i in np.unique(idx) if i != 0]
    cand = pal[used]
    sel = np.nonzero(changed)
    cols = out[sel]
    d = ((cols[:, None, :] - cand[None, :, :]) ** 2).sum(2)
    pick = np.array(used)[d.argmin(1)]
    pick[new[sel]] = INK
    res = idx.copy()
    res[sel] = pick
    img = Image.fromarray(res.astype(np.uint8), "P")
    img.putpalette(im.getpalette())
    return img, xsc, (gw, gh)


def run(group, table, tmpl, rect, maxw, spec=FONT):
    out = ROOT / "gfx" / "out" / group
    out.mkdir(parents=True, exist_ok=True)
    for key, text in table.items():
        asset = tmpl % key
        im = gfx.export(asset, "map", {})
        img, xsc, size = letter(im, rect, text, spec, maxw)
        img.save(out / (Path(asset).stem + ".png"))
        flag = "  SQUEEZED %.2f" % xsc if xsc < 1 else ""
        print(f"{group} {key} {text!r} {size[0]}x{size[1]}{flag}")


def hallway():
    """TalkBg_01_10_s: the plain hallway has no ribbon, just big hand-lettered white 廊下 with a black outline
    on flat art. Erase it (filled from the surrounding art) and letter 'Hallway' the same way."""
    asset = SUB % "01_10"
    im = gfx.export(asset, "map", {})
    idx = np.array(im).astype(np.int32)
    pal = np.array(im.getpalette()[:768], dtype=np.float32).reshape(-1, 3)
    H, W = idx.shape
    x0, y0, rw, rh = HALL_RECT
    inrect = np.zeros((H, W), bool)
    inrect[y0:y0 + rh, x0:x0 + rw] = True
    tb = np.zeros((H, W), bool)  # the JP's own box (242 is also plain white in the window art outside it)
    tb[70:112, 80:158] = True
    ink = np.isin(idx, [242, 243, 244]) & tb
    dark = pal[idx].sum(2) < 240
    text_px = ink | (dark & (cv2.dilate(ink.astype(np.uint8), disk(3)) > 0) & tb)
    ys, xs = np.nonzero(text_px)
    cx, cy = (xs.min() + xs.max() + 1) / 2, (ys.min() + ys.max() + 1) / 2
    erase = (cv2.dilate(text_px.astype(np.uint8), disk(1)) > 0) & inrect
    rgb = pal[idx]
    bg = rgb.copy()
    for x in range(W):  # the art here is vertical stripes (door and window frames): interpolate down each column
        col = erase[:, x]
        y = 0
        while y < H:
            if col[y]:
                y1 = y
                while y1 < H and col[y1]:
                    y1 += 1
                top, bot = rgb[y - 1, x], rgb[min(y1, H - 1), x]
                for k in range(y, y1):
                    t = (k - y + 1) / (y1 - y + 1)
                    bg[k, x] = top * (1 - t) + bot * t
                y = y1
            else:
                y += 1
    gm, xsc = text_mask("Hallway", HALL_FONT, HALL_MAXW)
    gh, gw = gm.shape
    ox, oy = int(round(cx - gw / 2)), int(round(cy - gh / 2))
    new = np.zeros((H, W), bool)
    new[oy:oy + gh, ox:ox + gw] = gm
    outline = (cv2.dilate(new.astype(np.uint8), disk(2)) > 0) & ~new
    res = idx.copy()
    used = [i for i in np.unique(idx) if i != 0]
    sel = np.nonzero(erase)
    d = ((bg[sel][:, None, :] - pal[used][None, :, :]) ** 2).sum(2)
    res[sel] = np.array(used)[d.argmin(1)]
    res[outline] = 110
    res[new] = 242
    changed = erase | outline | new
    if (changed & ~inrect).any():
        raise ValueError("Hallway: lettering leaves rect")
    img = Image.fromarray(res.astype(np.uint8), "P")
    img.putpalette(im.getpalette())
    out = ROOT / "gfx" / "out" / "room_banners"
    img.save(out / "TalkBg_01_10_s.png")
    print(f"room_banners 01_10 'Hallway' {gw}x{gh}")


def main():
    run("room_banners", ROOMS, SUB, ROOM_RECT, ROOM_MAXW)
    hallway()
    run("area_maps", AREAS, MAIN, AREA_RECT, AREA_MAXW)


if __name__ == "__main__":
    main()
