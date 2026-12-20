"""Vertical Free Witch Check nameplates (ts_03, ts_04): English lettered horizontally with gfx.letter on a
transposed crop, then turned back, so it reads bottom to top like the Japanese (glyph tops to the left).
gfx.letter sizes its scratch mask from the rect width, so a 16 px wide vertical rect cannot take a long name.

    python -X utf8 tools/gfx_trial_select.py        -> gfx/out/trial_select/ts_03.png, ts_04.png
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gfx

D = "_Data/TrialCharaSelect/Interface/"
STYLE = "font=vwf size=11 ink={ink} outline=1 fill={bg} align=c valign=c"
# the two files have different palettes: (ink, plate colour) = (9, 6) in 03, (13, 9) in 04
PLATES = {
    "ts_03": (D + "Interface_08_00_03_m.NCBR", (9, 6), ["Maho Akai", "Maria Abe", "Renge Oda", "Ayame Mido", "Yuma Mochizuki"]),
    "ts_04": (D + "Interface_08_00_04_m.NCBR", (13, 9), ["Merry Watabiki", "Eve Seiya", "Noel Seiya"]),
}
X0, STEP, Y, W, H = 6, 24, 22, 16, 116


def main():
    out = gfx.OUT / "trial_select"
    out.mkdir(parents=True, exist_ok=True)
    for png, (asset, (ink, bg), names) in PLATES.items():
        img = gfx.export(asset, "linear", {})
        for i, name in enumerate(names):
            box = (X0 + STEP * i, Y, X0 + STEP * i + W, Y + H)
            horiz = img.crop(box).rotate(-90, expand=True)  # clockwise: a bottom-to-top label becomes left to right
            horiz = gfx.letter(horiz, f"0,0,{H},{W}", name, STYLE.format(ink=ink, bg=bg))
            img.paste(horiz.rotate(90, expand=True), box[:2])
        img.save(out / f"{png}.png")
        print(f"{png}: {len(names)} plates")


if __name__ == "__main__":
    main()
