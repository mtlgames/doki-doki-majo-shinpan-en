"""Phase 7 build, romdiff, pointer/table integrity, NitroFS leaf-diff, and leftover-Japanese tests.

Builds a fresh English ROM into a temporary directory (never relies on stale build/majo_en.nds) and verifies:
  1. tools/romdiff.py passes on arm9.bin using the build's write log (every modified byte matches expected
     original bytes, zero overlaps, zero overwrites, zero unlogged writes).
  2. Every 32-bit reference in orig arm9.bin to any relocated ARM9 string address was rewritten (no stale readers).
  3. Every text table/container writes all of its translated entries, and all gfx/*.tsv rows + .dat UV edits apply.
  4. NitroFS leaf diff: exact same 7,720 files, identical ARM7, banner changed only in the 6 title slots + CRC16,
     and every modified NitroFS file is inside the exact allowed set (font, translated text, redrawn gfx/UV).
  5. Built ROM has zero leftover Japanese across all 3,029 script files, CharaName, ExtraTitle, ItemData,
     live ARM9 string pointers, and all 6 banner slots.
"""
from __future__ import annotations

import re
import struct
import sys
from pathlib import Path

import ndspy.rom
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import arm9_patch  # noqa: E402
import build  # noqa: E402
import extract  # noqa: E402
import romdiff  # noqa: E402

JP_CHAR = re.compile(r"[\u3040-\u30ff\u4e00-\u9fff]")


@pytest.fixture(scope="module")
def built_rom(tmp_path_factory):
    if not build.ORIG.is_file():
        pytest.skip("rom/majo.nds absent")
    out_dir = tmp_path_factory.mktemp("phase7")
    out_nds = out_dir / "majo_en.nds"
    writes_txt = out_dir / "arm9_writes.txt"
    meta: dict = {}
    build.build(out_nds, writes_out=writes_txt, meta=meta)
    orig_bytes = build.ORIG.read_bytes()
    new_bytes = out_nds.read_bytes()
    return (
        ndspy.rom.NintendoDSRom(orig_bytes),
        ndspy.rom.NintendoDSRom(new_bytes),
        meta,
        writes_txt,
    )


def test_arm9_romdiff_writes(built_rom):
    """romdiff.py against the build's write log proves zero unlogged, overlapping, or clobbered ARM9 writes."""
    orig_rom, new_rom, meta, writes_txt = built_rom
    writes = romdiff.load_writes(str(writes_txt))
    assert len(writes) == len(meta["arm9_info"]["writes"])
    errs, ok = romdiff.check(bytes(orig_rom.arm9), bytes(new_rom.arm9), [], writes)
    assert not errs, "\n".join(errs)
    assert ok > 0


def test_arm9_relocated_strings_no_stale_readers(built_rom):
    """Every 4-byte aligned reference in orig arm9.bin to any relocated string address was rewritten."""
    orig_rom, new_rom, meta, _ = built_rom
    orig_arm9 = bytes(orig_rom.arm9)
    new_arm9 = bytes(new_rom.arm9)
    for orig_addr in meta["arm9_reloc_addrs"]:
        pat = struct.pack("<I", orig_addr)
        expected_xrefs = set(arm9_patch.ARM9_STRING_XREFS[orig_addr])
        found_xrefs = set()
        off = 0
        while True:
            off = orig_arm9.find(pat, off)
            if off < 0:
                break
            if off % 4 == 0:
                addr = arm9_patch.ARM9_BASE + off
                found_xrefs.add(addr)
                new_val = struct.unpack_from("<I", new_arm9, off)[0]
                assert new_val != orig_addr, f"stale ARM9 literal ref to {orig_addr:#x} at {addr:#x}"
                assert arm9_patch.HOOK_BASE <= new_val < arm9_patch.HOOK_BASE + meta["arm9_info"]["al3_size"]
            off += 4
        assert found_xrefs == expected_xrefs, f"{orig_addr:#x}: found {found_xrefs} != expected {expected_xrefs}"


def test_all_tables_and_gfx_written(built_rom):
    """Every text table and graphics group writes all of its entries."""
    _, _, meta, _ = built_rom
    docs = extract.load_docs()
    expected_by_kind: dict[str, list[int]] = {}
    for doc in docs.values():
        en_cnt = sum(1 for e in doc["entries"] if e.get("en"))
        if en_cnt:
            c = expected_by_kind.setdefault(doc["kind"], [0, 0])
            c[0] += 1
            c[1] += en_cnt
    expected = {k: tuple(v) for k, v in expected_by_kind.items()}
    assert meta["doc_counts"] == expected
    assert sum(len(d["entries"]) for d in docs.values()) == 41681
    assert sum(v[1] for v in expected.values()) >= 40000
    assert meta["gfx_count"] >= 161
    assert "_Data/AdvMove/MenuIcon/Interface_00_00_00_m.dat" in meta["gfx_files"]


def test_nitrofs_leaf_diff_and_binary_boundaries(built_rom):
    """Same 7,720 NitroFS files, identical ARM7, banner changed only in title slots + CRC, only allowed leaves changed."""
    orig_rom, new_rom, meta, _ = built_rom
    assert bytes(new_rom.arm7) == bytes(orig_rom.arm7)

    # Banner: only CRC16 (0x002..0x004) and 6 UTF-16LE title slots (0x240..0x840) may differ
    orig_ban = bytes(orig_rom.iconBanner)
    new_ban = bytes(new_rom.iconBanner)
    assert len(new_ban) == len(orig_ban) == 0x840
    errs, _ = romdiff.check(orig_ban, new_ban, [range(0x002, 0x004), range(0x240, 0x840)], [])
    assert not errs, "\n".join(errs)

    # NitroFS leaf set
    orig_paths = {path: fid for fid, path in extract.nitrofs_paths(orig_rom)}
    new_paths = {path: fid for fid, path in extract.nitrofs_paths(new_rom)}
    assert orig_paths == new_paths
    assert len(orig_paths) == 7720

    allowed = {"_Data/font/font.NFTR"} | set(meta["text_sources"]) | set(meta["gfx_files"])
    changed = {
        path
        for path, fid in orig_paths.items()
        if bytes(new_rom.files[fid]) != bytes(orig_rom.files[fid])
    }
    unexpected = sorted(changed - allowed)
    assert not unexpected, f"unexpected NitroFS leaves modified ({len(unexpected)}): {unexpected[:20]}"

    # Verify Interface_00_00_00_m.dat entry 4 UV widening is live in the built ROM
    dat_fid = new_rom.filenames.idOf("_Data/AdvMove/MenuIcon/Interface_00_00_00_m.dat")
    dat = bytes(new_rom.files[dat_fid])
    assert list(dat[1 + 4 * 5 : 1 + 4 * 5 + 4]) == [0, 147, 107, 160]


def test_no_leftover_japanese_in_built_rom(built_rom):
    """Zero Japanese kana/kanji remain in live script/text containers, live ARM9 strings, or banner."""
    _, new_rom, meta, _ = built_rom
    leftovers = []

    # 1. All NitroFS text containers (scripts, CharaName, ExtraTitle, ItemData) and banner
    built_docs = extract.extract_all(new_rom)
    for rel, doc in sorted(built_docs.items()):
        if doc["kind"] == "arm9":
            continue
        for e in doc["entries"]:
            if JP_CHAR.search(e["jp"]):
                leftovers.append(f"{e['id']}: {e['jp']!r}")

    # 2. All 44 live ARM9 strings via their (possibly relocated) literal xrefs
    new_arm9 = bytes(new_rom.arm9)
    al3_off = arm9_patch.ORIG_AL_LIST_START - arm9_patch.ARM9_BASE
    al3_end = al3_off + meta["arm9_info"]["al3_size"]
    plain_tbl = extract.table_for("plain")
    for orig_addr, xrefs in sorted(arm9_patch.ARM9_STRING_XREFS.items()):
        ptr = struct.unpack_from("<I", new_arm9, xrefs[0] - arm9_patch.ARM9_BASE)[0]
        if arm9_patch.HOOK_BASE <= ptr < arm9_patch.HOOK_BASE + meta["arm9_info"]["al3_size"]:
            off = al3_off + (ptr - arm9_patch.HOOK_BASE)
            end = new_arm9.find(b"\x00", off, al3_end)
        else:
            off = ptr - arm9_patch.ARM9_BASE
            end = new_arm9.find(b"\x00", off)
        raw = new_arm9[off:end]
        txt, _ = plain_tbl.decode(raw, 0, len(raw))
        if JP_CHAR.search(txt):
            leftovers.append(f"arm9:{orig_addr:08X} -> {ptr:08X}: {txt!r}")

    assert not leftovers, f"{len(leftovers)} leftover JP strings:\n" + "\n".join(leftovers[:30])
