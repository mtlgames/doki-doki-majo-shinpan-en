"""Boss VS splash banners (BossVs_01_00_1m .. 07_1m.NCBR): 'VS <name>' vertical, reading top to bottom.
The Japanese is fat pale-pink lettering with a two-tone pink border and a different palette index set in each
file, so the indices are read from the original: border distance 1 = outer ring, 2-3 = inner ring, deep inside =
fill. The border is 2 px (outer ring 1 px, inner ring 1 px) so Latin counters stay open.

    python -X utf8 tools/gfx_boss_vs.py        -> gfx/out/boss_vs/bvs_N.png
"""
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gfx
from PIL import Image, ImageDraw, ImageFont

D = "_Data/Boss/BattleDirectMsg/BossVs_01_0%d_1m.NCBR"
NAMES = ["Maho Akai", "Maria Abe", "Renge Oda", "Ayame Mido", "Yuma Mochizuki", "Merry Watabiki", "Eve Seiya", "Noel Seiya"]
RECT = (71, 0, 37, 216)  # x, y, w, h: whole JP column (x 72-106, y 1-214); transparent around it
SIZE, WGHT = 22, 700
COL = 89  # centre column of the Japanese lettering


def mode(vals, default):
    return Counter(vals).most_common(1)[0][0] if vals else default


def indices(img):
    """(outer, inner, fill) palette indices of the original lettering from distance to transparency."""
    x0, y0, w, h = RECT
    px = img.load()
    on = {(x, y) for x in range(x0, x0 + w) for y in range(y0, y0 + h) if px[x, y]}
    dist = {}
    frontier = {p for p in on if any((p[0] + dx, p[1] + dy) not in on for dx in (-1, 0, 1) for dy in (-1, 0, 1))}
    d = 1
    while frontier:
        for p in frontier:
            dist[p] = d
        rest = on - set(dist)
        frontier = {p for p in rest if any((p[0] + dx, p[1] + dy) in dist and dist[(p[0] + dx, p[1] + dy)] == d
                                          for dx in (-1, 0, 1) for dy in (-1, 0, 1))}
        d += 1
    outer = mode([px[p] for p, v in dist.items() if v == 1], 1)
    inner = mode([px[p] for p, v in dist.items() if v == 2], outer)
    fill = mode([px[p] for p, v in dist.items() if v >= 4], inner)
    return outer, inner, fill


def label(text):
    """1-bit mask of 'VS <text>' lettered horizontally in Fredoka bold, thresholded."""
    f = ImageFont.truetype(str(gfx.FONTS["fredoka"]), SIZE)
    f.set_variation_by_axes([float(WGHT), 100.0])
    m = Image.new("L", (400, 60), 0)
    ImageDraw.Draw(m).text((4, 40), "VS " + text, font=f, fill=255, anchor="ls")  # common baseline y=40
    cap, desc = -f.getbbox("H", anchor="ls")[1], f.getbbox("gjy", anchor="ls")[3]
    m = m.crop((m.getbbox()[0], 40 - cap, m.getbbox()[2], 40 + desc))  # same band for every name
    return m.point(lambda v: 255 if v >= 128 else 0), cap, desc


def main():
    out = gfx.OUT / "boss_vs"
    out.mkdir(parents=True, exist_ok=True)
    x0, y0, w, h = RECT
    for i, name in enumerate(NAMES):
        img = gfx.export(D % i, "linear", {})
        outer, inner, fill = indices(img)
        px = img.load()
        for x in range(x0, x0 + w):
            for y in range(y0, y0 + h):
                px[x, y] = 0
        m, cap, desc = label(name)
        m = m.rotate(-90, expand=True)  # clockwise: reads top to bottom, glyph tops to the right
        gw, gh = m.size
        if gh + 4 > h or gw + 4 > w:
            raise ValueError(f"{name}: {gw}x{gh} does not fit {w}x{h}")
        ox = COL - desc - cap // 2  # cap-height band centred on the Japanese column (x 73-105)
        oy = y0 + 2
        on = {(ox + a, oy + b) for a in range(gw) for b in range(gh) if m.getpixel((a, b))}
        ring1 = {(x + dx, y + dy) for x, y in on for dx in (-1, 0, 1) for dy in (-1, 0, 1)} - on
        ring2 = {(x + dx, y + dy) for x, y in ring1 for dx in (-1, 0, 1) for dy in (-1, 0, 1)} - on - ring1
        for p in ring2:
            px[p] = outer
        for p in ring1:
            px[p] = inner
        for p in on:
            px[p] = fill
        img.save(out / f"bvs_{i}.png")
        print(i, name, (outer, inner, fill), f"{gw}x{gh}")


if __name__ == "__main__":
    main()
