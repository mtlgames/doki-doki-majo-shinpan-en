"""Phase 5 engine spike tests: VWF NFTR font, ARM9 autoload + hooks, and boxes.py width gate."""
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import arm9_patch  # noqa: E402
import check_boxes  # noqa: E402
import extract  # noqa: E402
import font  # noqa: E402


def test_vwf_font_glyphs_and_widths_sync():
    glyphs = font.load_glyphs()
    assert len(glyphs) == 95
    widths = font.ascii_widths()
    assert len(widths) == 96
    # Verify fonts/vwf_widths.tsv matches fonts/vwf_en.txt
    tsv_lines = font.WIDTHS_TSV.read_text(encoding="utf-8").splitlines()
    assert len(tsv_lines) == 95
    for idx, line in enumerate(tsv_lines):
        ch, _, px = line.partition("\t")
        assert ch == chr(0x20 + idx)
        assert int(px) == widths[idx]
    # Verify longest full character names fit inside the 66px nameplate budget
    wmap = font.char_width_map()
    for full_name in ("Akuji Nishimura", "Kiichiro Yamada", "Yuma Mochizuki", "Merry Watabiki", "Angel Lulu"):
        assert font.measure_px(full_name, wmap) <= 66, full_name


def test_nftr_and_arm9_patch():
    if not (ROOT / "rom" / "majo.nds").is_file():
        pytest.skip("rom/majo.nds absent")
    rom = extract.load_rom()
    # NFTR patch preserves file size and updates ASCII glyphs + CWDH widths
    orig_nftr = extract.get_file(rom, "_Data/font/font.NFTR")
    new_nftr = font.patch_nftr(orig_nftr)
    assert len(new_nftr) == len(orig_nftr)
    assert new_nftr != orig_nftr

    # ARM9 patch passes original-bytes, interior-branch, and capstone checks, plus string relocation
    reloc = {
        0x020B6158: b"Choice",
        0x020BED88: b"Save game data?",
        0x020C2C4C: b"Survival Mode unlocked!",
    }
    new_arm9, info = arm9_patch.patch_arm9(bytes(rom.arm9), font.ascii_widths(), reloc)
    assert info["relocated"] == 3
    assert info["al3_size"] % 32 == 0
    assert info["new_arena_lo"] == arm9_patch.HOOK_BASE + info["al3_size"]
    assert len(new_arm9) > len(rom.arm9)


def test_boxes_width_gate():
    r = subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "tools" / "check_boxes.py")], cwd=ROOT)
    assert r.returncode == 0
