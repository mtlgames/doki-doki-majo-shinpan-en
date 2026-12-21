"""misc_menus: the five survival ranking panels (Interface_07_01_s, map view, 256x192). The panel is a translucent
purple plate over the hall picture, so a flat fill would show: erase the JP ("N位" white with blue outline, "人抜き"
thin white) by copying the nearest untouched index along each row, then letter English with the vwf font.
Run after `tools/gfx.py gen misc_menus` (the other images of the group come from the tsv rows)."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import gfx  # noqa: E402

ASSET = "_Data/SurvivalRank/Interface_07_01_s.NCGR"
WHITE, BLUE = 253, 12
# per panel: (x0, y0, x1, y1) of the "N位" ink and of the "人抜き" ink (measured on the original)
PANELS = [((53, 9, 73, 21), (122, 10, 156, 20)),
          ((71, 47, 93, 59), (142, 48, 176, 58)),
          ((51, 85, 73, 97), (122, 86, 156, 96)),
          ((71, 123, 93, 135), (142, 124, 176, 134)),
          ((51, 161, 73, 173), (122, 162, 156, 172))]
ORD = ["1st", "2nd", "3rd", "4th", "5th"]


def erase(px, box, ids):
    x0, y0, x1, y1 = box
    for j in range(y0 - 1, y1 + 2):
        row = [i for i in range(x0 - 2, x1 + 3) if px[i, j] in ids]
        if not row:
            continue
        lo, hi = x0 - 2, x1 + 2
        for i in range(lo, hi + 1):
            if px[i, j] in ids:
                # nearest index on the row that is not ink (left first)
                a = i
                while a > lo - 4 and px[a, j] in ids:
                    a -= 1
                b = i
                while b < hi + 4 and px[b, j] in ids:
                    b += 1
                px[i, j] = px[a, j] if i - a <= b - i else px[b, j]


def main():
    out = ROOT / "gfx" / "out" / "misc_menus"
    out.mkdir(parents=True, exist_ok=True)
    img = gfx.export(ASSET, "map", {})
    px = img.load()
    for left, right in PANELS:
        erase(px, left, (WHITE, BLUE))
        erase(px, right, (WHITE,))
    for k, (left, right) in enumerate(PANELS):
        x0, y0, x1, y1 = left
        img = gfx.letter(img, f"{x0 - 2},{y0 - 1},26,{y1 - y0 + 3}", ORD[k],
                         f"font=vwf size=11 ink={WHITE} outline={BLUE} align=l valign=c")
        x0, y0, x1, y1 = right
        img = gfx.letter(img, f"{x0 - 1},{y0 - 1},{x1 - x0 + 3},{y1 - y0 + 3}", "Beaten",
                         f"font=vwf size=11 ink={WHITE} align=r valign=c")
    img.save(out / "survival_rank.png")
    print("survival_rank.png written")
    game_over(out / "gameover_btn.png")


def game_over(path):
    """The vertical GAME OVER bar: the JP glyphs lie on their side reading bottom to top inside x 0-29, y 57-232 (the
    swirls above and below stay). gfx.letter limits a label to 4x its rect's width, so letter it flat in a 176x30
    strip and turn the strip a quarter turn counter-clockwise."""
    from PIL import Image
    sheet = Image.open(path)  # rows of the tsv are already applied (Retry, Title)
    strip = Image.new("P", (176, 30), 0)
    strip.putpalette(sheet.getpalette())
    strip = gfx.letter(strip, "0,0,176,30", "GAME OVER",
                       "font=fredoka size=26 wght=700 ink=66 outline=4 fill=0 align=c valign=c")
    sheet.paste(strip.transpose(Image.ROTATE_90), (0, 57))
    sheet.save(path)
    print("GAME OVER lettered")


if __name__ == "__main__":
    main()
