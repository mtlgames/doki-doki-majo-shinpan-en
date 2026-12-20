"""boss_cards: redraw the ability-card names and descriptions (Interface_04_01_NN_s, map view, 256x192).
The card face is a flat dark panel (indices 69 / 75 on every third row) with faint line art; the JP text is pure white
(255). Erase it to the panel pattern, then letter English with the game's vwf font in white (255)."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import gfx  # noqa: E402

DIR = "_Data/Boss/BossSubBg/"
OPTS = {"pal": DIR + "Interface_04_01_s.NCLR"}
INK = 255
CARDS = {  # n -> top card, bottom card: (name, description)
    0: [("Angel Sword", "Reflects semi-physical attacks"), ("Lulu Attack", "Lulu charges at the target")],
    1: [("Magic Missile", "Fires a bolt of light at the target"), ("Magic Missile", "Fires 2 bolts of light at the target")],
    2: [("Flask: Red Liquid", "Deals damage to the target"), ("Flask: Yellow Liquid", "Halts the target's movement")],
    3: [("Psycho Reflector", "Absorbs non-physical attributes"), ("Psycho Ball", "Absorbs a set amount: auto-fires bolts")],
    4: [("Shikigami", "Spits flames at set intervals"), None],
    5: [("Martial Arts", "Cancels out semi-physical attacks"), ("Shockwave", "Fires a shockwave at the target")],
    6: [("Meteor", "Drops a meteor on the target spot"), ("Doppelganger", "Sets a decoy on the target spot")],
    7: [("Heaven's Judgment", "Drops a light of judgment there"), ("Purification", "Fires 4 bolts of light in a row")],
}
TOPS = [49, 97]  # first erased row of each card's text area
X, W, H = 64, 172, 28


def main():
    out = ROOT / "gfx" / "out" / "boss_cards"
    out.mkdir(parents=True, exist_ok=True)
    for n, cards in CARDS.items():
        img = gfx.export(f"{DIR}Interface_04_01_{n:02d}_s.NCGR", "map", OPTS)
        px = img.load()
        for card, y in zip(cards, TOPS):
            if card is None:
                continue
            for j in range(y, y + H):
                for i in range(X, X + W):
                    if px[i, j] == INK:
                        px[i, j] = 75 if j % 3 == 1 else 69
        for card, y in zip(cards, TOPS):
            if card is None:
                continue
            for k, text in enumerate(card):
                img = gfx.letter(img, f"{X},{y + 1 + k * 13},{W},13", text,
                                 f"font=vwf size=11 ink={INK} align=l valign=c")
        img.save(out / f"Interface_04_01_{n:02d}_s.png")
    print("8 images to", out)


if __name__ == "__main__":
    main()
