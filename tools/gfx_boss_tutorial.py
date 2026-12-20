"""boss_tutorial: the tutorial callouts (TalkBg_04_NN_s, map view, 256x192) are dark navy lettering with a soft white
glow, lying on the stage picture (some tilted along an arrow). A tsv row can't do that, so this script
  1. finds the JP ink (dark navy pixels in a window), erases it and its glow by interpolating each row's background
     between the nearest untouched pixels left and right,
  2. letters the English (fredoka, tilted to the JP's own angle, centred on the JP ink),
  3. adds a soft white glow (blend, then nearest colour among the picture's own palette entries).
Only pixels inside each label's reported rect change (printed by the script)."""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import gfx  # noqa: E402

DIR = "_Data/Bg/Talk/Event/Sub/TalkBg_04_"
WEIGHT = 700
GLOW = (1.0, 0.95, 0.7, 0.35)  # white blend at distance 0 (ink) .. 3 px from the lettering
INK_RGB = (24, 16, 65)

# image -> labels: (window x,y,w,h holding only that JP label's ink, English, size, tilt)  tilt None = measure it
LABELS = {
    0: [((21, 35, 96, 13), "Switch Character", 11, 0),
        ((158, 31, 96, 13), "Target HP Gauge", 11, 0),
        ((12, 95, 41, 15), "Minion", 13, 0),
        ((9, 111, 48, 16), "HP Gauge", 11, 0),
        ((100, 140, 68, 14), "Reload Gauge", 11, 0),
        ((186, 129, 50, 17), "MP Gauge", 11, 0)],
    1: [((50, 62, 70, 60), "Slide", 18, None)],
    2: [((50, 75, 85, 60), "Slide!", 18, None)],
    3: [((145, 105, 95, 38), "Charge", 18, 0)],
    4: [((135, 115, 115, 55), "Here we go~!", 15, None)],
}


def is_ink(c):
    r, g, b = c
    return r + g + b <= 150 and b >= r


def dilate(mask, n):
    img = Image.fromarray((mask * 255).astype(np.uint8))
    for _ in range(n):
        img = img.filter(ImageFilter.MaxFilter(3))
    return np.asarray(img) > 0


def render(text, size, angle):
    """Binary mask of the English at the given tilt (degrees, counter-clockwise)."""
    s = 4
    font = gfx.ttf("fredoka", size * s, WEIGHT)
    w = int(font.getlength(text)) + 8 * s
    m = Image.new("L", (w, size * s * 2), 0)
    ImageDraw.Draw(m).text((4 * s, size * s // 2), text, font=font, fill=255)
    m = m.crop(m.getbbox())
    if angle:
        m = m.rotate(angle, expand=True, resample=Image.BICUBIC)
    m = m.resize((max(1, round(m.width / s)), max(1, round(m.height / s))), Image.BOX)
    return np.asarray(m) >= 120


def label(rgb, used, win, text, size, tilt, reach=4, inpaint=False):
    H, W, _ = rgb.shape
    x, y, w, h = win
    ink = np.zeros((H, W), bool)
    for j in range(y, y + h):
        for i in range(x, x + w):
            if is_ink(tuple(int(v) for v in rgb[j, i])):
                ink[j, i] = True
    ys, xs = np.nonzero(ink)
    if not len(xs):
        raise ValueError(f"{text}: no ink in window {win}")
    # tilt from the ink's principal axis (reading direction, up to the right = positive)
    if tilt is None:
        cx, cy = xs.mean(), ys.mean()
        cov = np.cov(np.vstack([xs - cx, -(ys - cy)]))
        vals, vecs = np.linalg.eigh(cov)
        vx, vy = vecs[:, 1]
        if vx < 0:
            vx, vy = -vx, -vy
        tilt = float(np.degrees(np.arctan2(vy, vx)))
    # erase: the ink, its edge, and the light glow around it (not the dark arrows it touches)
    light = rgb.sum(axis=2) >= 300
    erase = dilate(ink, 1) | (dilate(ink, reach) & light)
    fixed = rgb.copy().astype(float)
    for j in range(H):
        row = erase[j]
        if not row.any():
            continue
        i = 0
        while i < W:
            if row[i]:
                k = i
                while k < W and row[k]:
                    k += 1
                left, right = (i - 1 if i > 0 else None), (k if k < W else None)
                for t in range(i, k):
                    if left is None:
                        fixed[j, t] = rgb[j, right]
                    elif right is None:
                        fixed[j, t] = rgb[j, left]
                    else:
                        a = (t - left) / (right - left)
                        fixed[j, t] = (1 - a) * rgb[j, left] + a * rgb[j, right]
                i = k
            else:
                i += 1
    if inpaint:  # busy backgrounds (circle, arrow, streaks): fill from all sides instead of along the row
        import cv2
        fixed = cv2.inpaint(rgb, erase.astype(np.uint8) * 255, 3, cv2.INPAINT_TELEA).astype(float)
    # English: centred on the JP ink's bounding box (along the tilt's own axes the bbox is close enough)
    mask = render(text, size, tilt)
    mh, mw = mask.shape
    cxm, cym = (xs.min() + xs.max()) / 2, (ys.min() + ys.max()) / 2
    ox, oy = round(cxm - mw / 2), round(cym - mh / 2)
    full = np.zeros((H, W), bool)
    full[oy:oy + mh, ox:ox + mw] = mask
    out = fixed
    layers = [full]
    for n in range(1, 4):
        layers.append(dilate(full, n))
    for n in (3, 2, 1):
        ring = layers[n] & ~layers[n - 1]
        a = GLOW[n]
        out[ring] = (1 - a) * out[ring] + a * 255
    out[full] = INK_RGB
    touched = erase | layers[3]
    return out, touched, tilt


def main():
    out = ROOT / "gfx" / "out" / "boss_tutorial"
    out.mkdir(parents=True, exist_ok=True)
    for n, labels in LABELS.items():
        base = gfx.export(f"{DIR}{n:02d}_s.NCGR", "map", {})
        pal = base.getpalette()
        orig = np.asarray(base)
        used = sorted({int(v) for v in np.unique(orig) if v != 0})
        table = np.array([pal[3 * k:3 * k + 3] for k in used], float)
        lut = np.zeros((256, 3), np.uint8)
        lut[:len(pal) // 3] = np.array(pal, np.uint8).reshape(-1, 3)
        rgb = lut[orig]
        union = np.zeros(orig.shape, bool)
        res = rgb.astype(float)
        for win, text, size, tilt in labels:
            res_u8 = np.clip(np.rint(res), 0, 255).astype(np.uint8)
            res, touched, t = label(res_u8, used, win, text, size, tilt, 3 if n == 2 else 4, n == 2)
            union |= touched
            ys, xs = np.nonzero(touched)
            print(f"{n:02d} {text!r}: tilt {t:.1f}  rect {xs.min()},{ys.min()},{xs.max() - xs.min() + 1},{ys.max() - ys.min() + 1}")
        idx = orig.copy()
        for j, i in zip(*np.nonzero(union)):
            d = ((table - res[j, i]) ** 2).sum(axis=1)
            idx[j, i] = used[int(d.argmin())]
        img = Image.fromarray(idx, "P")
        img.putpalette(pal)
        img.save(out / f"TalkBg_04_{n:02d}_s.png")


if __name__ == "__main__":
    main()
