"""Prologue story lines (PrologueString.NCBR): English lettering for the six 256 px wide lines.

The texture is 128 px wide but each line is 256 px wide on screen, stored in two pieces: the left half in one slice
(rows a), the right half in the next slice (rows b), the line centred on the join. Slices (from the .dat UVs):
0 y0-31, 1 y32-63, 2 y64-75, 3 y76-87, 4 y88-119, 5 y120-151, 6 y152-163, 7 y164-175. The tool's rect lettering
can't wrap a line across two rects, so this script letters each line on a 256x11 strip and cuts it in half.

    python -X utf8 tools/gfx_prologue.py        -> gfx/out/prologue/PrologueString.png
"""
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gfx  # noqa: E402

ASSET = "_Data/scene/Object/PrologueString.NCBR"
INK = 30  # white, the original's ink
H = 11    # the original lines are 11 rows tall

# (left-half y, right-half y, English): original rows of each line, from the survey of the exported picture
LINES = [
    (0, 32, "Once upon a time, this world had"),
    (21, 53, "just a little magic in it"),
    (64, 76, "and just a few witches lived here"),
    (88, 120, "In time, even the witches' existence"),
    (109, 141, "was forgotten by everyone..."),
    (152, 164, "...And now, the present day--"),
]


def build():
    img = gfx.export(ASSET, "linear", {}).copy()
    for ya, yb, text in LINES:
        strip = Image.new("P", (256, H), 0)
        strip.putpalette(img.getpalette())
        strip = gfx.letter(strip, f"0,0,256,{H}", text, f"font=vwf size=11 ink={INK} fill=0 align=c valign=c")
        for y, box in ((ya, (0, 0, 128, H)), (yb, (128, 0, 256, H))):
            img.paste(strip.crop(box), (0, y))
    out = gfx.OUT / "prologue"
    out.mkdir(parents=True, exist_ok=True)
    img.save(out / "PrologueString.png")
    print("wrote", out / "PrologueString.png")


if __name__ == "__main__":
    build()
