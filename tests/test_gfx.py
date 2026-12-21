"""tools/gfx.py: export then import an unchanged picture gives the original bytes, for every view kind; every
gfx/*.tsv row imports cleanly (no clash on shared character bytes); sibling .dat UV patching works; and every
redrawn PNG stays strictly inside its redraw rectangles with documented adjacent-art waivers only."""
import collections
import sys
from pathlib import Path

import numpy as np
from PIL import Image
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import gfx  # noqa: E402
import gfx_boss_cards  # noqa: E402

CASES = [
    ("_Data/AdvMove/SubBack/TalkBg_01_01_s.NCGR", "map", ""),
    ("_Data/Search/Interface_02_00_s.NCGR", "cell:23", ""),
    ("_Data/scene/ChapterTitle/Object/TitleString_00.NCBR", "cell:1", ""),
    ("_Data/Title/MainTitleObject_01.NCBR", "linear", ""),
    ("_Data/Boss/BossSubBg/Interface_04_01_00_s.NCGR", "map", "pal=_Data/Boss/BossSubBg/Interface_04_01_s.NCLR"),
]

# Extra rects drawn by generator scripts on files that also have TSV lettering rows
EXTRA_RECTS = {
    ("misc_menus", "gameover_btn.png"): [(0, 57, 30, 176)],  # vertical GAME OVER in tools/gfx_misc_menus.py
}

# Narrow verified waivers where adjacent non-text art enters the 4px margin (max l, r, t, b spill allowed)
SPILL_WAIVERS = {
    # Circular BACK button sits at x=80 inside the 4px right margin of Start (0,24,79,26), biasing row bg mode
    ("misc_menus", "survival_btn.png", (0, 24, 79, 26)): (0, 1, 0, 0),
    # Horizontal card border rule lines at y=32 and y=44 cross the top/sides of the name/sex field
    ("event_props", "TalkBg_02_12_m.png", (131, 33, 108, 13)): (2, 3, 1, 0),
}


def _spill(px, rect, pad=4):
    """Same 8-connected margin spill check as $SKILL/scripts/rectcover.py (zero external dependency)."""
    x, y, w, h = rect
    H, W = len(px), len(px[0])
    x0, y0, x1, y1 = max(x - pad, 0), max(y - pad, 0), min(x + w + pad, W), min(y + h + pad, H)
    ink = set()
    for j in range(y0, y1):
        row = px[j][x0:x] + px[j][x + w : x1] if y <= j < y + h and (x > x0 or x + w < x1) else px[j][x0:x1]
        bg = collections.Counter(row).most_common(1)[0][0]
        ink.update((i, j) for i in range(x0, x1) if px[j][i] != bg)
    seen = {p for p in ink if x <= p[0] < x + w and y <= p[1] < y + h}
    todo = list(seen)
    while todo:
        i, j = todo.pop()
        for di in (-1, 0, 1):
            for dj in (-1, 0, 1):
                q = (i + di, j + dj)
                if q in ink and q not in seen:
                    seen.add(q)
                    todo.append(q)
    if not seen:
        return 0, 0, 0, 0, False
    xs, ys = [p[0] for p in seen], [p[1] for p in seen]
    outside = [p for p in seen if not (x <= p[0] < x + w and y <= p[1] < y + h)]
    art = bool(pad) and any(p[0] in (x0, x1 - 1) or p[1] in (y0, y1 - 1) for p in outside)
    return max(x - min(xs), 0), max(max(xs) - (x + w - 1), 0), max(y - min(ys), 0), max(max(ys) - (y + h - 1), 0), art


def _changed_outside(orig_rgba, new_rgba, rects):
    a = np.asarray(orig_rgba)
    b = np.asarray(new_rgba)
    diff = np.any(a != b, axis=-1)
    for rx, ry, rw, rh in rects:
        diff[ry : ry + rh, rx : rx + rw] = False
    ys, xs = np.nonzero(diff)
    return list(zip(xs.tolist(), ys.tolist()))


@pytest.mark.parametrize("asset,view,opts", CASES)
def test_roundtrip(asset, view, opts, tmp_path):
    o = gfx.parse_opts(opts)
    png = tmp_path / "rt.png"
    gfx.export(asset, view, o).save(png)
    assert gfx.import_png(asset, view, png, o) == gfx.read(asset)


def test_retile_roundtrip(tmp_path):
    """retile=1 rebuilds tiles + map; the picture shown through the new pair is pixel-identical, and the tile count
    never grows for an unchanged picture (flipped duplicates are found)."""
    asset, o = "_Data/Boss/BossSubBg/Interface_04_01_00_s.NCGR", {"pal": "_Data/Boss/BossSubBg/Interface_04_01_s.NCLR"}
    png = tmp_path / "rt.png"
    before = gfx.export(asset, "map", o)
    before.save(png)
    files = gfx.import_retile(asset, png, {**o, "maxtiles": "416"})
    after = gfx.export(asset, "map", o, files=files)
    assert after.tobytes() == before.tobytes()
    assert gfx.Char(files[asset]).size <= gfx.Char(gfx.read(asset)).size


def test_patch_uv():
    dat = gfx.read("_Data/AdvMove/MenuIcon/Interface_00_00_00_m.dat")
    patched = gfx.patch_uv(dat, "4:0,147,107,160")
    assert len(patched) == len(dat)
    off = 1 + 4 * 5
    assert list(patched[off : off + 5]) == [0, 147, 107, 160, dat[off + 4]]
    assert patched[:off] == dat[:off]
    assert patched[off + 5 :] == dat[off + 5 :]


def test_rows_import():
    n, files = gfx.apply_all(gfx.rom(), check=True)
    assert n >= 161
    assert "_Data/AdvMove/MenuIcon/Interface_00_00_00_m.dat" in files


def test_gfx_rects_and_outside():
    """Repeatable rectangle check over TSV-rect PNGs, Yamada ID cards, and boss ability cards."""
    if not (ROOT / "rom" / "majo.nds").is_file():
        pytest.skip("rom/majo.nds absent")
    issues = []

    # 1. All TSV rows with explicit rects (grouped by asset+view+png; uv= applies to .dat, not export)
    for tsv in sorted(gfx.GFX.glob("*.tsv")):
        group = tsv.stem
        by_png = {}
        png_opts = {}
        for r in gfx.rows(group):
            asset, view, png, opts = (r + [""] * 4)[:4]
            rect = tuple(int(v) for v in r[4].split(",")) if len(r) >= 5 and r[4] else None
            key = (asset, view, png)
            by_png.setdefault(key, []).append(rect)
            o = {k: v for k, v in gfx.parse_opts(opts).items() if k != "uv"}
            if o:
                png_opts[key] = o
        for (asset, view, png), rects in by_png.items():
            valid = [rc for rc in rects if rc is not None]
            if not valid:
                continue
            orig = gfx.export(asset, view, png_opts.get((asset, view, png), {})).convert("RGBA")
            new = Image.open(gfx.OUT / group / png).convert("RGBA")
            assert new.size == orig.size, f"{group}/{png} size mismatch"
            rgb = np.asarray(orig)[..., :3]
            px = [[tuple(p) for p in row] for row in rgb.tolist()]
            for rc in valid:
                l, rt, t, b, art = _spill(px, rc)
                if not art and (l or rt or t or b):
                    cap = SPILL_WAIVERS.get((group, png, rc))
                    if not cap or any(v > c for v, c in zip((l, rt, t, b), cap)):
                        issues.append(f"{group}/{png} {rc}: spill {(l, rt, t, b)}")
            all_rects = valid + EXTRA_RECTS.get((group, png), [])
            bad = _changed_outside(orig, new, all_rects)
            if bad:
                issues.append(f"{group}/{png}: {len(bad)} px changed outside {all_rects} (first {bad[:4]})")

    # 2. Yamada ID card (both full-screen and small sprite: transparency preserved, zero changes outside fields)
    for asset, view, png, rects in [
        ("_Data/Bg/Talk/Event/Main/TalkBg_02_12_m.NCBR", "cell:0", "TalkBg_02_12_m.png", [(131, 33, 108, 13), (131, 47, 70, 12)]),
        ("_Data/scene/Object/ItemObj_Yamada.NCBR", "linear", "ItemObj_Yamada.png", [(46, 12, 41, 4), (46, 17, 25, 4)]),
    ]:
        orig = gfx.export(asset, view, {}).convert("RGBA")
        new = Image.open(gfx.OUT / "event_props" / png).convert("RGBA")
        bad = _changed_outside(orig, new, rects)
        if bad:
            issues.append(f"event_props/{png}: {len(bad)} px changed outside {rects}")
        w, h = orig.size
        po = orig.load()
        px = [[po[x, y][:3] for x in range(w)] for y in range(h)]
        for rc in rects:
            l, rt, t, b, art = _spill(px, rc)
            if not art and (l or rt or t or b):
                cap = SPILL_WAIVERS.get(("event_props", png, rc))
                if not cap or any(v > c for v, c in zip((l, rt, t, b), cap)):
                    issues.append(f"event_props/{png} {rc}: spill {(l, rt, t, b)}")

    # 3. Boss ability cards: zero changes outside text rects and zero white (255) JP ink within 4px outside
    for n, cards in gfx_boss_cards.CARDS.items():
        asset = f"{gfx_boss_cards.DIR}Interface_04_01_{n:02d}_s.NCGR"
        orig_p = gfx.export(asset, "map", gfx_boss_cards.OPTS)
        new_p = Image.open(gfx.OUT / "boss_cards" / f"Interface_04_01_{n:02d}_s.png")
        rects = [(gfx_boss_cards.X, y, gfx_boss_cards.W, gfx_boss_cards.H) for card, y in zip(cards, gfx_boss_cards.TOPS) if card is not None]
        bad = _changed_outside(orig_p.convert("RGBA"), new_p.convert("RGBA"), rects)
        if bad:
            issues.append(f"boss_cards/{n:02d}: {len(bad)} px changed outside {rects}")
        px_i = orig_p.load()
        for rx, ry, rw, rh in rects:
            for j in range(ry - 4, ry + rh + 4):
                for i in range(rx - 4, rx + rw + 4):
                    if not (rx <= i < rx + rw and ry <= j < ry + rh) and px_i[i, j] == gfx_boss_cards.INK:
                        issues.append(f"boss_cards/{n:02d}: white JP ink at ({i},{j}) outside {(rx, ry, rw, rh)}")
                        break

    assert not issues, "\n".join(issues)
