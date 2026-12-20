"""tools/gfx.py: export then import an unchanged picture gives the original bytes, for every view kind; and every
gfx/*.tsv row imports cleanly (no clash on shared character bytes)."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import gfx  # noqa: E402

CASES = [
    ("_Data/AdvMove/SubBack/TalkBg_01_01_s.NCGR", "map", ""),
    ("_Data/Search/Interface_02_00_s.NCGR", "cell:23", ""),
    ("_Data/scene/ChapterTitle/Object/TitleString_00.NCBR", "cell:1", ""),
    ("_Data/Title/MainTitleObject_01.NCBR", "linear", ""),
    ("_Data/Boss/BossSubBg/Interface_04_01_00_s.NCGR", "map", "pal=_Data/Boss/BossSubBg/Interface_04_01_s.NCLR"),
]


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


def test_rows_import():
    n, _ = gfx.apply_all(gfx.rom(), check=True)
    assert n >= 1
