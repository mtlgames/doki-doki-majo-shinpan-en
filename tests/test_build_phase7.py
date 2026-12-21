"""Phase 7 build, boundary, pointer, graphics, and leftover-Japanese tests.

Builds a fresh English ROM into a temporary directory (never relies on stale build/majo_en.nds) and verifies:
  1. tools/romdiff.py passes on arm9.bin using the build's write log (every modified byte matches expected
     original bytes, zero overlaps, zero overwrites, zero unlogged writes).
  2. Cartridge header (0x000..0x200) and binary layout: only the 7 layout-derived header fields may change,
     their values match the rebuilt ROM exactly, all FAT entries are valid/non-overlapping, and tail padding is 0xFF.
  3. Script command streams and text containers: original vs rebuilt bytecode/container structure is byte-identical
     once text payloads and derived lengths are masked (preserving all opcodes, operands, and D10 speaker tags),
     and every payload equals the exact encoded bytes of script/*.json.
  4. Final graphics leaves (and font.NFTR): exact byte-for-byte match against fresh imports of gfx/*.tsv + .dat UVs
     and font.patch_nftr, with exact NitroFS changed-leaf set (no missing imports, no unexpected modified files).
  5. Repointed ARM9 string pointers: every 4-aligned xref targets its exact intended string start inside the autoload
     string pool (4-aligned, preceded by NUL, non-overlapping, NUL-terminated, exact bytes matching script/arm9.json).
  6. Zero leftover Japanese (including halfwidth katakana): decoded check across all containers/ARM9/banner AND an
     independent $SKILL/scripts/jp_left.py raw scan over all 3,039 built text files (standard + halfwidth + short
     kanji pass) and all 44 live ARM9 slots.
  7. Negative mutation tests proving each check rejects speaker-byte edits, header game-code edits, restored
     graphics leaves (ItemObj_Yamada.NCBR), swapped/interior/unterminated ARM9 pointers, halfwidth kana leftovers,
     and empty-EN/over-budget fallback regressions.
"""
from __future__ import annotations

import copy
import re
import struct
import subprocess
import sys
from pathlib import Path

import ndspy._common
import ndspy.rom
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import arm9_patch  # noqa: E402
import batches  # noqa: E402
import build  # noqa: E402
import check_boxes  # noqa: E402
import extract  # noqa: E402
import font  # noqa: E402
import gfx  # noqa: E402
import romdiff  # noqa: E402
from skill import SCRIPTS  # noqa: E402

JP_CHAR = re.compile(r"[\u3040-\u30ff\u3400-\u9fff\uff66-\uff9f]")
JP_LEFT_PY = Path(SCRIPTS) / "jp_left.py"

# Permitted header ranges in 0x000..0x200: arm9_size, arm7_off, fnt_off, fat_off, banner_off, used_size, header_crc16
ALLOWED_HEADER_RANGES = [
    range(0x02C, 0x030),
    range(0x030, 0x034),
    range(0x040, 0x044),
    range(0x048, 0x04C),
    range(0x068, 0x06C),
    range(0x080, 0x084),
    range(0x15E, 0x160),
]


# ---------------------------------------------------------------- reusable verifiers

def _mask_stream(data: bytes) -> tuple[bytes, list[bytes]]:
    """Replace only (u8 len, text payload) pairs in a script bytecode stream with a sentinel."""
    spans = extract.scan_stream(data)
    masked = bytearray()
    payloads: list[bytes] = []
    cursor = 0
    for sp in spans:
        len_off = sp["off"] - 1
        assert data[len_off] == len(sp["raw"])
        masked += data[cursor:len_off]
        masked += b"\xfeTEXT\xff"
        payloads.append(sp["raw"])
        cursor = sp["off"] + len(sp["raw"])
    masked += data[cursor:]
    return bytes(masked), payloads


def verify_header_and_layout(orig_bytes: bytes, new_bytes: bytes) -> None:
    """Verify NDS header fields, CRC16, binary section boundaries, FAT layout, and 0xFF tail padding."""
    assert len(new_bytes) == len(orig_bytes), f"ROM size changed: {len(orig_bytes)} -> {len(new_bytes)}"

    # Only the 7 layout-derived header fields may differ in 0x000..0x200
    errs, _ = romdiff.check(orig_bytes[:0x200], new_bytes[:0x200], ALLOWED_HEADER_RANGES, [])
    assert not errs, "unexpected NDS header changes:\n" + "\n".join(errs)

    # Header CRC16 must be valid
    want_crc = ndspy._common.crc16(new_bytes[:0x15E])
    got_crc = struct.unpack_from("<H", new_bytes, 0x15E)[0]
    assert got_crc == want_crc, f"header CRC16 mismatch: {got_crc:#06x} != {want_crc:#06x}"

    # Verify ndsrom.save preserved 0x1000..0x1004
    assert new_bytes[0x1000:0x1004] == orig_bytes[0x1000:0x1004]

    orig_rom = ndspy.rom.NintendoDSRom(orig_bytes)
    new_rom = ndspy.rom.NintendoDSRom(new_bytes)

    arm9_off, _arm9_entry, _arm9_ram, arm9_size = struct.unpack_from("<4I", new_bytes, 0x020)
    arm7_off, _arm7_entry, _arm7_ram, arm7_size = struct.unpack_from("<4I", new_bytes, 0x030)
    fnt_off, fnt_size, fat_off, fat_size = struct.unpack_from("<4I", new_bytes, 0x040)
    banner_off = struct.unpack_from("<I", new_bytes, 0x068)[0]
    used_size = struct.unpack_from("<I", new_bytes, 0x080)[0]

    assert arm9_size == len(new_rom.arm9)
    assert new_bytes[arm9_off : arm9_off + arm9_size] == bytes(new_rom.arm9)
    assert arm7_size == len(orig_rom.arm7)
    assert new_bytes[arm7_off : arm7_off + arm7_size] == bytes(orig_rom.arm7)
    assert new_bytes[banner_off : banner_off + 0x840] == bytes(new_rom.iconBanner)
    assert fat_size == 7720 * 8

    # Verify every FAT entry lies within used_size, matches new_rom.files, and never overlaps any other section
    regions: list[tuple[int, int, str]] = [
        (0, 0x200, "header"),
        (arm9_off, arm9_off + arm9_size, "arm9"),
        (arm7_off, arm7_off + arm7_size, "arm7"),
        (fnt_off, fnt_off + fnt_size, "fnt"),
        (fat_off, fat_off + fat_size, "fat"),
        (banner_off, banner_off + 0x840, "banner"),
    ]
    max_end = 0
    for fid in range(7720):
        start, end = struct.unpack_from("<II", new_bytes, fat_off + fid * 8)
        assert start <= end <= used_size, f"FAT[{fid}] out of bounds: {start:#x}..{end:#x} > {used_size:#x}"
        assert new_bytes[start:end] == bytes(new_rom.files[fid]), f"FAT[{fid}] bytes mismatch"
        if end > max_end:
            max_end = end
        regions.append((start, end, f"file:{fid}"))

    assert used_size == max_end, f"header used_size {used_size:#x} != max FAT end {max_end:#x}"
    regions.sort()
    for (s1, e1, n1), (s2, e2, n2) in zip(regions, regions[1:]):
        assert e1 <= s2, f"overlapping ROM regions: {n1} ({s1:#x}..{e1:#x}) and {n2} ({s2:#x}..{e2:#x})"

    # Tail padding past used_size must be all 0xFF
    tail = new_bytes[used_size:]
    assert tail == b"\xff" * len(tail), "non-0xFF byte found past used_rom_size"


def verify_text_containers_and_streams(orig_rom: ndspy.rom.NintendoDSRom, new_rom: ndspy.rom.NintendoDSRom, docs: dict) -> None:
    """Compare original and rebuilt script streams and text containers with only payloads and derived lengths masked."""
    script_tbl = extract.table_for("script")
    plain_tbl = extract.table_for("plain")
    item_tbl = extract.table_for("item")

    for rel, doc in sorted(docs.items()):
        kind = doc["kind"]
        entries = doc["entries"]
        if kind == "arm9":
            continue
        if kind == "banner":
            orig_ban = bytes(orig_rom.iconBanner)
            new_ban = bytes(new_rom.iconBanner)
            assert len(new_ban) == len(orig_ban) == 0x840
            errs, _ = romdiff.check(orig_ban, new_ban, [range(0x002, 0x004), range(0x240, 0x840)], [])
            assert not errs, "\n".join(errs)
            want_crc = ndspy._common.crc16(new_ban[0x20:0x840])
            assert struct.unpack_from("<H", new_ban, 0x002)[0] == want_crc
            built_ban = extract.extract_banner("banner", new_ban)["entries"]
            for want_e, got_e in zip(entries, built_ban):
                assert got_e["jp"] == extract.pick_text(want_e), want_e["id"]
            continue

        fid = orig_rom.filenames.idOf(doc["source"])
        orig_data = bytes(orig_rom.files[fid])
        new_data = bytes(new_rom.files[fid])

        if kind == "script":
            orig_masked, _ = _mask_stream(orig_data)
            new_masked, new_payloads = _mask_stream(new_data)
            assert new_masked == orig_masked, f"{doc['source']}: non-text bytecode or speaker tag changed"
            assert len(new_payloads) == len(entries), doc["source"]
            for e, raw in zip(entries, new_payloads):
                assert raw == script_tbl.encode(extract.pick_text(e)), e["id"]

        elif kind == "trial":
            orig_nsub = struct.unpack_from("<H", orig_data, 0)[0]
            new_nsub = struct.unpack_from("<H", new_data, 0)[0]
            assert new_nsub == orig_nsub, doc["source"]
            opos = npos = 2
            eidx = 0
            for si in range(orig_nsub):
                osize, osid = struct.unpack_from("<HH", orig_data, opos)
                nsize, nsid = struct.unpack_from("<HH", new_data, npos)
                assert nsid == osid, f"{doc['source']} sub {si}: sid changed {osid} -> {nsid}"
                osub = orig_data[opos + 4 : opos + 4 + osize]
                nsub = new_data[npos + 4 : npos + 4 + nsize]
                opos += 4 + osize
                npos += 4 + nsize
                omasked, _ = _mask_stream(osub)
                nmasked, npayloads = _mask_stream(nsub)
                assert nmasked == omasked, f"{doc['source']} sub {si}: non-text bytecode or speaker tag changed"
                for raw in npayloads:
                    e = entries[eidx]
                    eidx += 1
                    assert raw == script_tbl.encode(extract.pick_text(e)), e["id"]
            assert opos == len(orig_data) and npos == len(new_data) and eidx == len(entries), doc["source"]

        elif kind == "chara_names":
            assert new_data[0] == orig_data[0] == len(entries)
            opos = npos = 1
            for e in entries:
                olen, nlen = orig_data[opos], new_data[npos]
                otail = orig_data[opos + 1 + olen : opos + 1 + olen + 6]
                ntail = new_data[npos + 1 + nlen : npos + 1 + nlen + 6]
                assert ntail == otail, f"{e['id']}: CharaName trailing metadata changed"
                raw = new_data[npos + 1 : npos + 1 + nlen]
                assert raw == plain_tbl.encode(extract.pick_text(e)), e["id"]
                opos += 1 + olen + 6
                npos += 1 + nlen + 6
            assert opos == len(orig_data) and npos == len(new_data)

        elif kind == "extra_titles":
            assert struct.unpack_from("<H", new_data, 0)[0] == struct.unpack_from("<H", orig_data, 0)[0] == len(entries)
            opos = npos = 2
            for e in entries:
                olen = struct.unpack_from("<H", orig_data, opos)[0]
                nlen = struct.unpack_from("<H", new_data, npos)[0]
                otail = orig_data[opos + 2 + olen : opos + 2 + olen + 6]
                ntail = new_data[npos + 2 + nlen : npos + 2 + nlen + 6]
                assert ntail == otail, f"{e['id']}: ExtraTitle trailing metadata changed"
                raw = new_data[npos + 2 : npos + 2 + nlen]
                assert raw == plain_tbl.encode(extract.pick_text(e)), e["id"]
                opos += 2 + olen + 6
                npos += 2 + nlen + 6
            assert opos == len(orig_data) and npos == len(new_data)

        elif kind == "items":
            assert struct.unpack_from("<I", new_data, 0)[0] == struct.unpack_from("<I", orig_data, 0)[0] == len(entries)
            opos = npos = 4
            for e in entries:
                oicon, olen = struct.unpack_from("<II", orig_data, opos)
                nicon, nlen = struct.unpack_from("<II", new_data, npos)
                assert nicon == oicon, f"{e['id']}: item icon changed {oicon} -> {nicon}"
                raw = new_data[npos + 8 : npos + 8 + nlen]
                assert raw == item_tbl.encode(extract.pick_text(e)), e["id"]
                opos += 8 + olen
                npos += 8 + nlen
            assert opos == len(orig_data) and npos == len(new_data)


def expected_gfx_leaves(orig_bytes: bytes) -> tuple[int, dict[str, bytes]]:
    """Independently compute every expected final graphics/.dat leaf from orig ROM and gfx/*.tsv."""
    scratch_rom = ndspy.rom.NintendoDSRom(orig_bytes)
    count, paths = gfx.apply_all(scratch_rom, check=False)
    leaves = {p: bytes(scratch_rom.files[scratch_rom.filenames.idOf(p)]) for p in paths}
    return count, leaves


def verify_graphics_and_nitrofs_leaves(
    orig_rom: ndspy.rom.NintendoDSRom,
    new_rom: ndspy.rom.NintendoDSRom,
    docs: dict,
    exp_gfx: dict[str, bytes],
) -> None:
    """Verify exact NitroFS path set, NFTR patch, final graphics leaves against TSV imports, and exact changed set."""
    orig_paths = {path: fid for fid, path in extract.nitrofs_paths(orig_rom)}
    new_paths = {path: fid for fid, path in extract.nitrofs_paths(new_rom)}
    assert orig_paths == new_paths
    assert len(orig_paths) == 7720

    # Verify font.NFTR matches font.patch_nftr exactly
    nftr_path = "_Data/font/font.NFTR"
    nftr_fid = orig_paths[nftr_path]
    assert bytes(new_rom.files[nftr_fid]) == font.patch_nftr(bytes(orig_rom.files[nftr_fid]))

    # Verify every expected graphics/.dat leaf matches the TSV import byte-for-byte and actually changed
    for path, want_bytes in sorted(exp_gfx.items()):
        fid = orig_paths[path]
        orig_leaf = bytes(orig_rom.files[fid])
        got_leaf = bytes(new_rom.files[fid])
        assert want_bytes != orig_leaf, f"gfx import for {path} is a no-op"
        assert got_leaf == want_bytes, f"built leaf {path} does not match expected gfx/*.tsv import"

    # Verify exact set of modified NitroFS leaves (neither unexpected nor missing changes)
    expected_text_changed = set()
    for rel, doc in docs.items():
        if doc["kind"] in ("arm9", "banner"):
            continue
        fid = orig_paths[doc["source"]]
        orig_leaf = bytes(orig_rom.files[fid])
        if extract.encode_doc(rel, orig_leaf, doc) != orig_leaf:
            expected_text_changed.add(doc["source"])

    expected_changed = {nftr_path} | expected_text_changed | set(exp_gfx)
    actual_changed = {
        path
        for path, fid in orig_paths.items()
        if bytes(new_rom.files[fid]) != bytes(orig_rom.files[fid])
    }
    unexpected = sorted(actual_changed - expected_changed)
    missing = sorted(expected_changed - actual_changed)
    assert not unexpected, f"unexpected NitroFS leaves modified ({len(unexpected)}): {unexpected[:20]}"
    assert not missing, f"expected NitroFS leaves not modified ({len(missing)}): {missing[:20]}"


def verify_arm9_string_pointers(
    orig_arm9: bytes,
    new_arm9: bytes,
    docs: dict,
    al3_size: int,
) -> None:
    """Validate every ARM9 string xref points to its intended, aligned, non-overlapping, NUL-terminated string."""
    plain_tbl = extract.table_for("plain")
    arm9_entries = {int(e["id"].split(":")[1], 16): e for e in docs["arm9.json"]["entries"]}
    assert set(arm9_entries) == set(arm9_patch.ARM9_STRING_XREFS)

    hook_blob, _ = arm9_patch.build_hook_code(font.ascii_widths())
    pool_start = arm9_patch.HOOK_BASE + len(hook_blob) + 4  # past widths + hook code + 4B NUL guard
    al3_off = arm9_patch.ORIG_AL_LIST_START - arm9_patch.ARM9_BASE
    al3_end = al3_off + al3_size

    seen_spans: list[tuple[int, int, int]] = []  # (off, end_excl, orig_addr)

    for orig_addr, xrefs in sorted(arm9_patch.ARM9_STRING_XREFS.items()):
        entry = arm9_entries[orig_addr]
        expected_raw = plain_tbl.encode(extract.pick_text(entry))
        lim = arm9_patch.ARM9_MAX_BYTES.get(orig_addr)
        if lim is not None:
            assert len(expected_raw) <= lim, f"{orig_addr:#x}: {len(expected_raw)}B > {lim}B"

        # Verify every 4-aligned literal reference in orig arm9 is accounted for
        pat = struct.pack("<I", orig_addr)
        found_xrefs = set()
        pos = 0
        while True:
            pos = orig_arm9.find(pat, pos)
            if pos < 0:
                break
            if pos % 4 == 0:
                found_xrefs.add(arm9_patch.ARM9_BASE + pos)
            pos += 4
        assert found_xrefs == set(xrefs), f"{orig_addr:#x}: found {found_xrefs} != expected {set(xrefs)}"

        orig_off = orig_addr - arm9_patch.ARM9_BASE
        orig_end = orig_arm9.find(b"\x00", orig_off)
        assert orig_end >= 0
        orig_raw = orig_arm9[orig_off:orig_end]

        ptrs = {struct.unpack_from("<I", new_arm9, xr - arm9_patch.ARM9_BASE)[0] for xr in xrefs}
        assert len(ptrs) == 1, f"{orig_addr:#x}: xrefs disagree on target {ptrs}"
        ptr = next(iter(ptrs))

        if expected_raw == orig_raw and ptr == orig_addr:
            off = orig_addr - arm9_patch.ARM9_BASE
            end = new_arm9.find(b"\x00", off, al3_off)
            assert end >= 0, f"{orig_addr:#x}: missing NUL terminator in static rodata"
            assert new_arm9[off:end] == expected_raw, f"{orig_addr:#x}: static string bytes mismatch"
            continue

        assert ptr != orig_addr, f"stale ARM9 literal ref to {orig_addr:#x}"
        assert pool_start <= ptr < arm9_patch.HOOK_BASE + al3_size, (
            f"{orig_addr:#x}: pointer {ptr:#x} outside autoload string pool "
            f"[{pool_start:#x}, {arm9_patch.HOOK_BASE + al3_size:#x})"
        )
        assert (ptr - arm9_patch.HOOK_BASE) % 4 == 0, f"{orig_addr:#x}: unaligned pointer {ptr:#x}"

        off = al3_off + (ptr - arm9_patch.HOOK_BASE)
        assert new_arm9[off - 1] == 0, f"{orig_addr:#x}: interior pointer {ptr:#x} (preceding byte {new_arm9[off - 1]:#04x})"
        end = new_arm9.find(b"\x00", off, al3_end)
        assert end >= 0, f"{orig_addr:#x}: missing NUL terminator at {ptr:#x}"
        got_raw = new_arm9[off:end]
        assert got_raw == expected_raw, f"{orig_addr:#x} -> {ptr:#x}: got {got_raw!r}, expected {expected_raw!r}"

        # Reject duplicate or overlapping target spans (catches interior/shared pointers)
        span_end = end + 1
        for s_off, s_end, other_addr in seen_spans:
            assert span_end <= s_off or off >= s_end, (
                f"{orig_addr:#x} ({off:#x}..{span_end:#x}) overlaps {other_addr:#x} ({s_off:#x}..{s_end:#x})"
            )
        seen_spans.append((off, span_end, orig_addr))


def verify_no_leftover_japanese(
    new_rom: ndspy.rom.NintendoDSRom,
    al3_size: int,
    tmp_dir: Path,
) -> None:
    """Decoded check (with halfwidth kana) plus independent jp_left.py scan over raw text files and live ARM9 slots."""
    leftovers: list[str] = []

    # 1. Decoded check across all NitroFS text containers and banner
    built_docs = extract.extract_all(new_rom)
    for rel, doc in sorted(built_docs.items()):
        if doc["kind"] == "arm9":
            continue
        for e in doc["entries"]:
            if JP_CHAR.search(e["jp"]):
                leftovers.append(f"{e['id']}: {e['jp']!r}")

    # 2. Decoded check across all 44 live ARM9 string slots
    new_arm9 = bytes(new_rom.arm9)
    al3_off = arm9_patch.ORIG_AL_LIST_START - arm9_patch.ARM9_BASE
    al3_end = al3_off + al3_size
    plain_tbl = extract.table_for("plain")
    slots_lines: list[str] = []
    for orig_addr, xrefs in sorted(arm9_patch.ARM9_STRING_XREFS.items()):
        for xr in xrefs:
            xoff = xr - arm9_patch.ARM9_BASE
            ptr = struct.unpack_from("<I", new_arm9, xoff)[0]
            if arm9_patch.HOOK_BASE <= ptr < arm9_patch.HOOK_BASE + al3_size:
                toff = al3_off + (ptr - arm9_patch.HOOK_BASE)
                end = new_arm9.find(b"\x00", toff, al3_end)
            else:
                toff = ptr - arm9_patch.ARM9_BASE
                end = new_arm9.find(b"\x00", toff, al3_off)
            assert end >= 0, f"arm9:{orig_addr:08X} -> {ptr:08X}: missing NUL terminator"
            slots_lines.append(f"{xoff:X} {toff:X}")
            raw = new_arm9[toff:end]
            txt, _ = plain_tbl.decode(raw, 0, len(raw))
            if JP_CHAR.search(txt):
                leftovers.append(f"arm9:{orig_addr:08X} -> {ptr:08X}: {txt!r}")

    assert not leftovers, f"{len(leftovers)} decoded leftover JP strings:\n" + "\n".join(leftovers[:30])

    # 3. Independent jp_left.py scan over raw bytes of all 3,039 built NitroFS text files
    text_paths = sorted(
        path
        for _fid, path in extract.nitrofs_paths(new_rom)
        if path.startswith("_Data/Script/")
        or path in ("_Data/Talk/CharaName.dat", "_Data/ExtraMode/Data/ExtraTitle.dat")
        or path.startswith("_Data/ItemData/item_data")
    )
    assert len(text_paths) == 3039
    blob = bytearray()
    for p in text_paths:
        blob += bytes(new_rom.files[new_rom.filenames.idOf(p)])
        blob += b"\x00\x00"
    text_bin = tmp_dir / "built_text_regions.bin"
    text_bin.write_bytes(blob)

    for extra in (
        ["--sjis", "--halfwidth", "--min", "3"],
        ["--sjis", "--kanji-runs", "--min", "2"],
    ):
        r = subprocess.run(
            [sys.executable, "-X", "utf8", str(JP_LEFT_PY), str(text_bin), *extra, "--limit", "50"],
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        assert r.returncode == 0, f"jp_left.py ({' '.join(extra)}) found runs in text regions:\n{r.stdout}{r.stderr}"

    # 4. Independent jp_left.py scan over actual live ARM9 slots (including halfwidth kana and short kanji)
    arm9_bin = tmp_dir / "built_arm9.bin"
    arm9_bin.write_bytes(new_arm9)
    slots_txt = tmp_dir / "built_arm9_slots.txt"
    slots_txt.write_text("\n".join(slots_lines) + "\n", encoding="utf-8", newline="\n")
    r = subprocess.run(
        [
            sys.executable,
            "-X",
            "utf8",
            str(JP_LEFT_PY),
            str(arm9_bin),
            "--sjis",
            "--halfwidth",
            "--kanji-runs",
            "--min",
            "1",
            "--slots",
            str(slots_txt),
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    assert r.returncode == 0, f"jp_left.py found runs in live ARM9 slots:\n{r.stdout}{r.stderr}"


# ---------------------------------------------------------------- fixture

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
    docs = extract.load_docs()
    gfx_count, exp_gfx = expected_gfx_leaves(orig_bytes)
    return {
        "orig_bytes": orig_bytes,
        "new_bytes": new_bytes,
        "orig_rom": ndspy.rom.NintendoDSRom(orig_bytes),
        "new_rom": ndspy.rom.NintendoDSRom(new_bytes),
        "meta": meta,
        "writes_txt": writes_txt,
        "docs": docs,
        "gfx_count": gfx_count,
        "exp_gfx": exp_gfx,
        "out_dir": out_dir,
    }


# ---------------------------------------------------------------- positive tests

def test_arm9_romdiff_writes(built_rom):
    """romdiff.py against the build's write log proves zero unlogged, overlapping, or clobbered ARM9 writes."""
    writes = romdiff.load_writes(str(built_rom["writes_txt"]))
    assert len(writes) == len(built_rom["meta"]["arm9_info"]["writes"])
    errs, ok = romdiff.check(bytes(built_rom["orig_rom"].arm9), bytes(built_rom["new_rom"].arm9), [], writes)
    assert not errs, "\n".join(errs)
    assert ok > 0


def test_header_and_binary_layout(built_rom):
    """NDS cartridge header and binary layout only change in the 7 permitted layout-derived fields."""
    verify_header_and_layout(built_rom["orig_bytes"], built_rom["new_bytes"])


def test_arm9_relocated_strings_exact(built_rom):
    """Every ARM9 string xref targets its exact intended, aligned, non-overlapping, NUL-terminated string."""
    verify_arm9_string_pointers(
        bytes(built_rom["orig_rom"].arm9),
        bytes(built_rom["new_rom"].arm9),
        built_rom["docs"],
        built_rom["meta"]["arm9_info"]["al3_size"],
    )


def test_all_tables_streams_and_gfx_exact(built_rom):
    """Every script command stream, text container, font, and graphics leaf matches expected imports exactly."""
    docs = built_rom["docs"]
    assert sum(len(d["entries"]) for d in docs.values()) == 41681
    assert built_rom["gfx_count"] >= 161
    assert "_Data/AdvMove/MenuIcon/Interface_00_00_00_m.dat" in built_rom["exp_gfx"]
    assert "_Data/scene/Object/ItemObj_Yamada.NCBR" in built_rom["exp_gfx"]

    verify_text_containers_and_streams(built_rom["orig_rom"], built_rom["new_rom"], docs)
    verify_graphics_and_nitrofs_leaves(built_rom["orig_rom"], built_rom["new_rom"], docs, built_rom["exp_gfx"])
    assert bytes(built_rom["new_rom"].arm7) == bytes(built_rom["orig_rom"].arm7)

    # Verify Interface_00_00_00_m.dat entry 4 UV widening is live in the built ROM
    dat_fid = built_rom["new_rom"].filenames.idOf("_Data/AdvMove/MenuIcon/Interface_00_00_00_m.dat")
    dat = bytes(built_rom["new_rom"].files[dat_fid])
    assert list(dat[1 + 4 * 5 : 1 + 4 * 5 + 4]) == [0, 147, 107, 160]


def test_no_leftover_japanese_and_jp_left_scan(built_rom, tmp_path):
    """Zero leftover Japanese (incl. halfwidth kana) in decoded containers and independent jp_left.py raw scans."""
    verify_no_leftover_japanese(built_rom["new_rom"], built_rom["meta"]["arm9_info"]["al3_size"], tmp_path)


# ---------------------------------------------------------------- negative mutation tests

def test_negative_speaker_byte_mutation_rejected(built_rom):
    """Mutating a script speaker byte (D10) inside a translated script file must be caught."""
    mutated = ndspy.rom.NintendoDSRom(built_rom["new_bytes"])
    fid = mutated.filenames.idOf("_Data/Script/Chapter00/00/01_0_000.dat")
    raw = bytearray(mutated.files[fid])
    assert raw[0x21] == 0
    raw[0x21] = 1
    mutated.files[fid] = bytes(raw)
    with pytest.raises(AssertionError, match="non-text bytecode or speaker tag changed"):
        verify_text_containers_and_streams(built_rom["orig_rom"], mutated, built_rom["docs"])


def test_negative_cartridge_game_code_mutation_rejected(built_rom):
    """Mutating the cartridge game code in the NDS header must be caught."""
    mutated = bytearray(built_rom["new_bytes"])
    mutated[0x00C:0x010] = b"XXXX"
    struct.pack_into("<H", mutated, 0x15E, ndspy._common.crc16(mutated[:0x15E]))
    with pytest.raises(AssertionError, match="unexpected NDS header changes"):
        verify_header_and_layout(built_rom["orig_bytes"], bytes(mutated))


def test_negative_restored_yamada_ncbr_rejected(built_rom):
    """Restoring the original ItemObj_Yamada.NCBR (violating D13) must be caught."""
    mutated = ndspy.rom.NintendoDSRom(built_rom["new_bytes"])
    fid = mutated.filenames.idOf("_Data/scene/Object/ItemObj_Yamada.NCBR")
    mutated.files[fid] = bytes(built_rom["orig_rom"].files[fid])
    with pytest.raises(AssertionError, match="ItemObj_Yamada.NCBR"):
        verify_graphics_and_nitrofs_leaves(
            built_rom["orig_rom"], mutated, built_rom["docs"], built_rom["exp_gfx"]
        )


def test_negative_swapped_arm9_pointer_rejected(built_rom):
    """Redirecting the chapter format pointer (0x0208D1F8) to the day format string must be caught."""
    new_arm9 = bytearray(built_rom["new_rom"].arm9)
    ch_xref_off = 0x0208D1F8 - arm9_patch.ARM9_BASE
    day_xref_off = 0x0208D2E0 - arm9_patch.ARM9_BASE
    new_arm9[ch_xref_off : ch_xref_off + 4] = new_arm9[day_xref_off : day_xref_off + 4]
    with pytest.raises(AssertionError, match="0x20c12c0"):
        verify_arm9_string_pointers(
            bytes(built_rom["orig_rom"].arm9),
            bytes(new_arm9),
            built_rom["docs"],
            built_rom["meta"]["arm9_info"]["al3_size"],
        )


def test_negative_interior_arm9_pointer_rejected(built_rom):
    """Pointing an ARM9 xref into the interior of a string (unaligned or aligned suffix) must be caught."""
    new_arm9 = bytearray(built_rom["new_rom"].arm9)
    ch_xref_off = 0x0208D1F8 - arm9_patch.ARM9_BASE
    orig_ptr = struct.unpack_from("<I", new_arm9, ch_xref_off)[0]
    struct.pack_into("<I", new_arm9, ch_xref_off, orig_ptr + 1)
    with pytest.raises(AssertionError, match="unaligned pointer"):
        verify_arm9_string_pointers(
            bytes(built_rom["orig_rom"].arm9),
            bytes(new_arm9),
            built_rom["docs"],
            built_rom["meta"]["arm9_info"]["al3_size"],
        )

    # Also test a 4-byte-aligned interior pointer (pointing "." to a 4-aligned interior offset of another string)
    new_arm9_2 = bytearray(built_rom["new_rom"].arm9)
    dot_xref_off = 0x0207B6E0 - arm9_patch.ARM9_BASE
    done_xref_off = 0x0207B714 - arm9_patch.ARM9_BASE  # "Save complete." -> offset +12 is "e." (or +4 is " complete.")
    done_ptr = struct.unpack_from("<I", new_arm9_2, done_xref_off)[0]
    struct.pack_into("<I", new_arm9_2, dot_xref_off, done_ptr + 4)
    with pytest.raises(AssertionError, match="interior pointer"):
        verify_arm9_string_pointers(
            bytes(built_rom["orig_rom"].arm9),
            bytes(new_arm9_2),
            built_rom["docs"],
            built_rom["meta"]["arm9_info"]["al3_size"],
        )


def test_negative_missing_arm9_terminator_rejected(built_rom):
    """Removing the NUL terminator of a relocated ARM9 string must be caught."""
    new_arm9 = bytearray(built_rom["new_rom"].arm9)
    al3_off = arm9_patch.ORIG_AL_LIST_START - arm9_patch.ARM9_BASE
    al3_size = built_rom["meta"]["arm9_info"]["al3_size"]
    al3_end = al3_off + al3_size
    # Clobber NUL terminators from the last relocated string through al3_end
    last_xref = arm9_patch.ARM9_STRING_XREFS[0x020C35EC][0]
    last_ptr = struct.unpack_from("<I", new_arm9, last_xref - arm9_patch.ARM9_BASE)[0]
    last_off = al3_off + (last_ptr - arm9_patch.HOOK_BASE)
    for i in range(last_off, al3_end):
        if new_arm9[i] == 0:
            new_arm9[i] = ord("X")
    with pytest.raises(AssertionError, match="missing NUL terminator"):
        verify_arm9_string_pointers(
            bytes(built_rom["orig_rom"].arm9),
            bytes(new_arm9),
            built_rom["docs"],
            al3_size,
        )


def test_negative_halfwidth_kana_rejected(built_rom, tmp_path):
    """Halfwidth katakana ('ｱｸｼ') must be caught by lint, decoded check, and jp_left.py."""
    sample_entry = {"id": "Talk/CharaName:0002", "jp": "西村アクジ", "box": "name", "max": 31}
    lint_errs = batches.problems(sample_entry, "ｱｸｼ", [])
    assert any("Japanese left in the English" in e for e in lint_errs), lint_errs

    # Inject CP932 'ｱｸｼ' into the first name of CharaName.dat in memory
    mutated = ndspy.rom.NintendoDSRom(built_rom["new_bytes"])
    fid = mutated.filenames.idOf("_Data/Talk/CharaName.dat")
    doc = copy.deepcopy(built_rom["docs"]["Talk/CharaName.json"])
    doc["entries"][0]["en"] = "ｱｸｼ"
    mutated.files[fid] = extract.encode_doc("Talk/CharaName.json", bytes(built_rom["orig_rom"].files[fid]), doc)
    with pytest.raises(AssertionError, match="decoded leftover JP"):
        verify_no_leftover_japanese(mutated, built_rom["meta"]["arm9_info"]["al3_size"], tmp_path)

    # Also prove jp_left.py catches 'ｱｸｼ' directly in raw CharaName.dat bytes
    cn_bin = tmp_path / "chara_hw.bin"
    cn_bin.write_bytes(bytes(mutated.files[fid]))
    r = subprocess.run(
        [sys.executable, "-X", "utf8", str(JP_LEFT_PY), str(cn_bin), "--sjis", "--halfwidth", "--min", "3"],
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    assert r.returncode == 1 and "ｱｸｼ" in r.stdout


def test_negative_empty_en_and_overbudget_fallback_rejected():
    """Empty English on a nonempty display string fails lint, and an over-budget fallback fails width checks."""
    over_entry = {
        "id": "Chapter01/00/10_2_001:00CD",
        "jp": "………………………………………………{br}………………………………………………{br}……………………………………………。",
        "en": "",
        "box": "dialogue",
        "max": 127,
    }
    punc_entry = {
        "id": "Chapter00/00/01_0_004:020B",
        "jp": "{icon1}{icon2}！？",
        "en": "",
        "box": "dialogue",
        "max": 127,
    }
    assert batches.needs_english(over_entry)
    assert batches.needs_english(punc_entry)
    assert batches.width_problems(over_entry, over_entry["jp"], rewrap=False)

    sel_raw, is_jp = check_boxes.selected_text(over_entry)
    assert is_jp and sel_raw == over_entry["jp"]
    sel_drawn = check_boxes.as_drawn(sel_raw, "dialogue", is_jp=is_jp).replace("\n", "\\n")
    box_errs = check_boxes.check_vwf_and_lines([(over_entry["id"], "dialogue", sel_drawn, sel_drawn)])
    assert any("216px exceeds max 212px" in e for e in box_errs), box_errs
