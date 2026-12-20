"""Unit tests for tools/debug/save.py EEPROM layout and checksums."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools" / "debug"))
import save as sav  # noqa: E402


def test_sys_and_slot_roundtrip():
    buf = bytearray(sav.EEPROM_SIZE + 122)
    buf[:8] = sav.MAGIC
    sd = sav.default_sys_data()
    sd[0x3C] = 1
    sd[0x3D] = 1
    sd[0x3E] = 1
    for i in range(13):
        sd[0x3F + i] = 1
    sav.write_sys_block(buf, bytes(sd))

    got_sys, ok_sys = sav.read_sys_block(buf)
    assert ok_sys is True
    assert bytes(got_sys) == bytes(sd)

    slot = bytearray(sav.SLOT_DATA_SIZE)
    slot[0x1E4] = 3
    slot[0x160:0x163] = bytes([0, 2, 5])
    slot[0x1E5] = 4
    slot[0x1E6] = 2
    slot[0x1E7] = 6
    sav.write_slot_block(buf, 1, bytes(slot))

    got_slot, ok_slot = sav.read_slot_block(buf, 1)
    assert ok_slot is True
    assert bytes(got_slot) == bytes(slot)
    # Empty slot 0 returns (None, False)
    assert sav.read_slot_block(buf, 0) == (None, False)

    # Corrupting one byte breaks checksum
    buf[sav.SLOT_BASE_OFF + sav.SLOT_STRIDE + sav.SLOT_COPY_REL[0] + 0x1E7] ^= 0x01
    _, ok_corrupt = sav.read_slot_block(buf, 1)
    assert ok_corrupt is False
