"""Lulu hint boxes of the boss fights (cells 0 and 1 of Interface_04_00_00_s .. 07_s.NCGR, 248x64).

The box art (speech bubble with a grid) is under the Japanese, and each boss has its own palette indices, so:
 - ink index per boss = the bright index inside the text rows,
 - the clean background under the Japanese comes from the boss's other cell (same art, other text); where both
   cells have ink on one pixel, the nearest background pixel in the same row,
 - the English is lettered with gfx.letter (project VWF pixel font, no outline) in the same two lines.

    python -X utf8 tools/gfx_boss_plates.py        -> gfx/out/boss_plates/bh_<boss>_<cell>.png
"""
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gfx

ASSET = "_Data/Boss/BossSubObj/Interface_04_00_0%d_s.NCGR"
PAL = "_Data/Boss/BossSubObj/Interface_04_s.NCLR"
RECT = (66, 18, 170, 39)  # x, y, w, h: the three Japanese lines (x 67-233, y 19-55); Japanese ink is cleaned here
TEXT = (71, 18, 165, 39)  # English goes here: clear of the bubble's tail at the lower left
STYLE = "font=vwf size=11 ink=%d fill=keep align=l valign=t dy=%d lh=13"
DY = {7: 3}  # Noel's boxes have a pink bar over the first line; start the English below it (default dy=1)

# Lulu's voice; each cell is two or three lines like the Japanese.
HINTS = [
    ("Slash her Magic Missiles with the\nAngel Sword to knock them back!", "If she leaves an opening, you\nshould send Lulu-sama charging in!"),
    ("Since she's far away,\nMaho's Magic Missiles\nare effective, aren't they?", "Quickly smash that pesky barricade\nwith the Angel Sword!"),
    ("It looks like Maho's\nMagic Missiles will get\nabsorbed, won't they?", "Attack with the minion's Angel Sword\nor Maria's flask!"),
    ("Let's slice up that nasty\ntalisman before its effect\nactivates!", "Block the flames the shikigami\nspit out with the game\notaku's barrier!"),
    ("She moves so fast, she's\nquite a handful, isn't she?", "Minion, you can knock back the\nshockwaves she fires from afar\nwith the Angel Sword!"),
    ("It seems that clone doesn't\nexplode if you hit it with\nconsecutive attacks.", "Let's crush the falling meteors\nbefore they land!"),
    ("Merry's clone looks like it\ncould be used as a\nlightning rod.", "You can knock the orbs of light\nback, but... it might be better\nto leave it to the game otaku."),
    ("She uses moves similar to\nEve-sama's, you know.", "Let's fight by combining\neveryone's strength!"),
]


def bright(img, p):
    r, g, b = img.getpalette()[p * 3:p * 3 + 3]
    return 0.3 * r + 0.59 * g + 0.11 * b > 150


def main():
    out = gfx.OUT / "boss_plates"
    out.mkdir(parents=True, exist_ok=True)
    x0, y0, w, h = RECT
    for boss, texts in enumerate(HINTS):
        cells = [gfx.export(ASSET % boss, f"cell:{c}", {"pal": PAL}) for c in (0, 1)]
        px = [c.load() for c in cells]
        cnt = Counter(px[c][x, y] for c in (0, 1) for x in range(x0, x0 + w) for y in range(22, 43)
                      if bright(cells[0], px[c][x, y]))
        ink = cnt.most_common(1)[0][0]
        for c in (0, 1):
            img = cells[c].copy()
            q, o = img.load(), px[1 - c]
            for y in range(y0, y0 + h):
                row = [(x, px[c][x, y] == ink) for x in range(x0, x0 + w)]
                for x, is_ink in row:
                    if not is_ink:
                        continue
                    if o[x, y] != ink:
                        q[x, y] = o[x, y]
                        continue
                    for d in range(1, w):  # both cells have ink here: nearest background pixel in the row
                        for xx in (x - d, x + d):
                            if x0 <= xx < x0 + w and px[c][xx, y] != ink:
                                q[x, y] = px[c][xx, y]
                                break
                        else:
                            continue
                        break
            img = gfx.letter(img, ",".join(map(str, TEXT)), texts[c].replace("\n", "\\n"),
                              STYLE % (ink, DY.get(boss, 1)))
            img.save(out / f"bh_{boss}_{c}.png")
        print(boss, "ink", ink)


if __name__ == "__main__":
    main()
