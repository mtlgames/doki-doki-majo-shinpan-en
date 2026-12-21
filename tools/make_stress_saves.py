"""Generate Phase 8 stress saves in work/saves/stress_*.dsv from game-written base.dsv.

Covers:
  - stress_longest.dsv: widest item descriptions (Ch.3 6 items), widest time ("After School"),
    2-digit Day 10, all 13 Extra Episodes unlocked (widest "Happy-Go-Lucky Summer Break"),
    plus Slot 1 (Ch.7 Day 1 Morning) and Slot 2 (Clear Data Final Day 99 Midnight 99:59:59).
  - stress_max.dsv: max Day 99, max playtime 99:59:59, max 12-item inventory, 100/100 Reverse Pandas,
    all modes/episodes unlocked, Clear Data in Slot 2.
  - stress_zero_one.dsv: 0/1 edge cases (Day 1, 0s playtime, 0 pandas in Slot 0; 1s, 1 panda,
    Chapter End "End" marker in Slot 1).
  - stress_corrupt.dsv: valid Slot 0 (Ch.4 Day 5 Afternoon) + intentionally corrupted Slot 1
    checksum to exercise the ARM9 "Save data corrupted." banner on Save/Load screens.
"""
from __future__ import annotations

import shutil
import struct
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "debug"))

import save as save_mod  # noqa: E402
from skill import SCRIPTS  # noqa: E402

PY = [sys.executable, "-X", "utf8"]
SAVES = ROOT / "work" / "saves"
BASE = SAVES / "base.dsv"


def ensure_base() -> Path:
    SAVES.mkdir(parents=True, exist_ok=True)
    if BASE.exists():
        return BASE
    make_dir = ROOT / "work" / "qa" / "make_save"
    r = subprocess.run(
        PY + [
            str(Path(SCRIPTS) / "emu.py"), str(ROOT / "build" / "majo_en.nds"),
            "--out", str(make_dir),
            "--script", str(ROOT / "tools" / "debug" / "warp.lua"),
            "--var", "SCENE='save_confirm'",
            "--route-str", "380 -;8 a;240 -",
        ],
        cwd=ROOT,
    )
    if r.returncode != 0:
        sys.exit(r.returncode)
    dsv = make_dir / "majo_en.dsv"
    if not dsv.exists():
        dsv = make_dir / "majo.dsv"
    shutil.copy(dsv, BASE)
    return BASE


def _make_slot(
    base_sd: bytearray,
    *,
    chapter: int,
    day: int,
    time: int,
    playtime: int,
    items: list[int],
    pandas: int,
    chapter_end: int = 0,
    clear: int = 0,
    clear_count: int = 0,
) -> bytes:
    sd = bytearray(base_sd)
    sd[0x12C:0x160] = bytes(save_mod.CH0_CHARALV)
    sd[0x1E7] = chapter
    sd[0x1E5] = day
    sd[0x1E6] = time
    struct.pack_into("<Q", sd, 0x1DC, playtime)
    sd[0x1E8] = chapter_end
    sd[0x1E9] = clear
    sd[0x1EA] = clear_count
    sd[0x160:0x16C] = bytes(12)
    for i, iid in enumerate(items[:12]):
        sd[0x160 + i] = iid
    sd[0x1E4] = min(12, len(items))
    sd[0x178:0x1DC] = bytes(100)
    for i in range(min(100, pandas)):
        sd[0x178 + i] = 1
    return bytes(sd)


def _sys_unlocked() -> bytes:
    sys_data = save_mod.default_sys_data()
    sys_data[0x3C] = 1
    sys_data[0x3D] = 1
    sys_data[0x3E] = 1
    for i in range(13):
        sys_data[0x3F + i] = 1
    struct.pack_into("<IIhh", sys_data, 0, 754, 0, 8, 0)
    struct.pack_into("<IIhh", sys_data, 12, 1234, 0, 7, 0)
    struct.pack_into("<IIhh", sys_data, 24, 2345, 0, 6, 0)
    struct.pack_into("<IIhh", sys_data, 36, 3599, 0, 5, 0)
    struct.pack_into("<IIhh", sys_data, 48, 359999, 0, 1, 0)
    return bytes(sys_data)


def generate() -> list[Path]:
    base = ensure_base()
    orig = bytearray(base.read_bytes())
    base_sd, _ = save_mod.read_slot_block(orig, 0)
    if base_sd is None:
        base_sd = bytearray(save_mod.SLOT_DATA_SIZE)

    out_paths: list[Path] = []

    # 1. stress_longest.dsv
    buf = bytearray(orig)
    save_mod.write_sys_block(buf, _sys_unlocked())
    save_mod.write_slot_block(
        buf, 0,
        _make_slot(base_sd, chapter=2, day=9, time=2, playtime=45296, items=[0, 1, 2, 3, 4, 5], pandas=25),
    )
    save_mod.write_slot_block(
        buf, 1,
        _make_slot(base_sd, chapter=6, day=0, time=0, playtime=61, items=[0], pandas=1),
    )
    save_mod.write_slot_block(
        buf, 2,
        _make_slot(base_sd, chapter=7, day=98, time=3, playtime=359999, items=list(range(12)), pandas=100, clear=1, clear_count=99),
    )
    p = SAVES / "stress_longest.dsv"
    p.write_bytes(buf)
    out_paths.append(p)

    # 2. stress_max.dsv
    buf = bytearray(orig)
    save_mod.write_sys_block(buf, _sys_unlocked())
    save_mod.write_slot_block(
        buf, 0,
        _make_slot(base_sd, chapter=7, day=98, time=2, playtime=359999, items=list(range(12)), pandas=100),
    )
    save_mod.write_slot_block(
        buf, 1,
        _make_slot(base_sd, chapter=7, day=98, time=3, playtime=359999, items=list(range(12)), pandas=100, chapter_end=1),
    )
    save_mod.write_slot_block(
        buf, 2,
        _make_slot(base_sd, chapter=7, day=98, time=3, playtime=359999, items=list(range(12)), pandas=100, clear=1, clear_count=99),
    )
    p = SAVES / "stress_max.dsv"
    p.write_bytes(buf)
    out_paths.append(p)

    # 3. stress_zero_one.dsv
    buf = bytearray(orig)
    save_mod.write_sys_block(buf, bytes(save_mod.default_sys_data()))
    save_mod.write_slot_block(
        buf, 0,
        _make_slot(base_sd, chapter=0, day=0, time=0, playtime=0, items=[0], pandas=0),
    )
    save_mod.write_slot_block(
        buf, 1,
        _make_slot(base_sd, chapter=0, day=0, time=1, playtime=1, items=[0], pandas=1, chapter_end=1),
    )
    p = SAVES / "stress_zero_one.dsv"
    p.write_bytes(buf)
    out_paths.append(p)

    # 4. stress_corrupt.dsv (Slot 0 valid, Slot 1 corrupted checksum so Load/Save shows "Save data corrupted.")
    buf = bytearray(orig)
    save_mod.write_sys_block(buf, _sys_unlocked())
    save_mod.write_slot_block(
        buf, 0,
        _make_slot(base_sd, chapter=3, day=4, time=1, playtime=12345, items=[0, 1, 2], pandas=50),
    )
    save_mod.write_slot_block(
        buf, 1,
        _make_slot(base_sd, chapter=1, day=1, time=1, playtime=500, items=[0], pandas=5),
    )
    # Corrupt both redundant copies' checksums in Slot 1 while keeping slot valid header intact
    s1_base = save_mod.SLOT_BASE_OFF + 1 * save_mod.SLOT_STRIDE
    for rel in save_mod.SLOT_COPY_REL:
        csum_off = s1_base + rel + save_mod.SLOT_DATA_SIZE + 4
        buf[csum_off] ^= 0xFF
    p = SAVES / "stress_corrupt.dsv"
    p.write_bytes(buf)
    out_paths.append(p)

    for path in out_paths:
        save_mod.cmd_inspect(str(path))
    return out_paths


if __name__ == "__main__":
    generate()
