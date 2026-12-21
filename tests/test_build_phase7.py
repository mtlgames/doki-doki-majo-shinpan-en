"""Phase 7 build, boundary, pointer, graphics, and leftover-Japanese tests.

Builds a fresh English ROM into a temporary directory (never relies on stale build/majo_en.nds) and verifies:
  1. tools/romdiff.py passes on arm9.bin BOTH with the build's write log AND independently against the
     explicit permitted ARM9 address ranges (with writes=[]), so a stray write cannot self-authorize.
  2. Cartridge header (0x000..0x200), full header gap (0x200..arm9_off), relocated 12-byte ARM9 footer
     (arm9PostData), binary section boundaries, FAT layout, and every inter-section/inter-file/tail gap (0xFF).
  3. Built ARM9 module parameters and autoload descriptor list: parses the final footer, module_params,
     and all 3 autoload records to derive the actual loader file-to-RAM mapping, verifying both original
     records and the new 3rd block (hooks + string pool) fit within Main RAM and <= arena_lo.
  4. Script command streams and text containers: original vs rebuilt bytecode/container structure is byte-identical
     once text payloads and derived lengths are masked (preserving all opcodes, operands, and D10 speaker tags),
     and every payload equals the exact encoded bytes of script/*.json.
  5. Final graphics leaves (and font.NFTR): exact byte-for-byte match against fresh imports of gfx/*.tsv + .dat UVs
     and font.patch_nftr, with exact NitroFS changed-leaf set (no missing imports, no unexpected modified files).
  6. Repointed ARM9 string pointers: every 4-aligned xref targets its exact intended string start inside the
     loader-copied 3rd autoload block (4-aligned, preceded by NUL, non-overlapping, NUL-terminated, exact bytes).
  7. Zero leftover Japanese (including halfwidth katakana): decoded check across all containers/ARM9/banner AND an
     independent $SKILL/scripts/jp_left.py raw scan over all 3,039 built text files (standard + halfwidth + short
     kanji pass) and all 44 live ARM9 slots (resolved via the parsed autoload descriptors).
  8. Negative mutation tests proving each check rejects shortened autoload lists, stray logged ARM9 writes,
     header gap/footer/inter-section-gap mutations, speaker-byte edits, header game-code edits, restored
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

ARM9_FOOTER_MAGIC = 0xDEC00621
ARM9_MAIN_RAM_HI = 0x023E0000  # NITRO SDK ARM9 main-arena ceiling (below ARM7/shared IPC region)
MAX_AL3_EXTENSION = 0x1000  # Bounded growth window for 3rd autoload payload + 3-entry autoload list


def allowed_arm9_ranges() -> list[range]:
    """Independently derive every permitted ARM9 offset span (no write-log self-authorization)."""
    base = arm9_patch.ARM9_BASE
    spans: list[range] = [
        # module_params.autoload_list_start / end (8 bytes at 0x000B68..0x000B70)
        range(arm9_patch.MP_OFF, arm9_patch.MP_OFF + 8),
        # OS_InitArena main arena-lo literal (4 bytes at 0x00610C..0x006110)
        range(arm9_patch.ARENA_LO_LIT_ADDR - base, arm9_patch.ARENA_LO_LIT_ADDR - base + 4),
        # Verified fixed hook & layout sites
        range(arm9_patch.TYPEWRITER_ADDR - base, arm9_patch.TYPEWRITER_ADDR - base + len(arm9_patch.TYPEWRITER_ORIG)),
        range(arm9_patch.NAMEPLATE_ADDR - base, arm9_patch.NAMEPLATE_ADDR - base + len(arm9_patch.NAMEPLATE_ORIG)),
        range(arm9_patch.UNLOCK_ADDR - base, arm9_patch.UNLOCK_ADDR - base + len(arm9_patch.UNLOCK_ORIG)),
        range(arm9_patch.CENTER_BTN48_YES_ADDR - base, arm9_patch.CENTER_BTN48_YES_ADDR - base + 4),
        range(arm9_patch.CENTER_BTN48_NO_ADDR - base, arm9_patch.CENTER_BTN48_NO_ADDR - base + 4),
        range(arm9_patch.BINIT_X_ADDR - base, arm9_patch.BINIT_X_ADDR - base + 4),
        range(arm9_patch.BINIT_DOTS_ADDR - base, arm9_patch.BINIT_DOTS_ADDR - base + 4),
    ]
    for addr, orig_b, _label in arm9_patch.CENTER_256_SITES:
        spans.append(range(addr - base, addr - base + len(orig_b)))
    for addr, orig_b, _label in arm9_patch.PROGRESS_SL_SITES:
        spans.append(range(addr - base, addr - base + len(orig_b)))
    for addr, orig_b, _repl, _label in arm9_patch.DOT_STEP_SITES:
        spans.append(range(addr - base, addr - base + len(orig_b)))
    for addr, orig_b, _hname, _label in arm9_patch.DAY_ONES_SITES:
        spans.append(range(addr - base, addr - base + len(orig_b)))
    for xrefs in arm9_patch.ARM9_STRING_XREFS.values():
        for xr in xrefs:
            spans.append(range(xr - base, xr - base + 4))
    # Bounded 3rd autoload block + 3-entry autoload list starting at original autoload list offset (0xC39A0)
    al_off = arm9_patch.ORIG_AL_LIST_START - base
    spans.append(range(al_off, al_off + MAX_AL3_EXTENSION))
    return spans


def verify_arm9_writes_and_ranges(orig_arm9: bytes, new_arm9: bytes, writes: list) -> None:
    """Verify ARM9 changes against both the build write log and independent permitted spans."""
    al_off = arm9_patch.ORIG_AL_LIST_START - arm9_patch.ARM9_BASE
    assert len(new_arm9) <= al_off + MAX_AL3_EXTENSION, (
        f"ARM9 grew past bounded autoload extension: {len(new_arm9):#x} > {al_off + MAX_AL3_EXTENSION:#x}"
    )

    # 1. Exact write-log verification (expected orig bytes, no clobbers, no overlaps, no unlogged writes)
    errs_w, ok_w = romdiff.check(orig_arm9, new_arm9, [], writes)
    assert not errs_w, "ARM9 write-log check failed:\n" + "\n".join(errs_w)
    assert ok_w > 0

    # 2. Independent range-only check (writes=[] so a stray logged write cannot self-authorize)
    allowed = allowed_arm9_ranges()
    errs_r, ok_r = romdiff.check(orig_arm9, new_arm9, allowed, [])
    assert not errs_r, "ARM9 independent allowed-ranges check failed:\n" + "\n".join(errs_r)
    assert ok_r == ok_w

    # 3. Also reject any logged write span (even a no-op) outside the independently permitted spans
    for off, want_orig, _want_new, label in writes:
        end = off + len(want_orig)
        if not any(r.start <= off and end <= r.stop for r in allowed):
            raise AssertionError(f"logged ARM9 write {label!r} at {off:#x}..{end:#x} lies outside permitted ranges")


def parse_arm9_autoload_map(orig_arm9: bytes, new_arm9: bytes, new_footer: bytes) -> dict:
    """Parse final ARM9 footer, module_params, and autoload records to derive actual loader copy regions."""
    assert len(new_footer) == 12, f"unexpected ARM9 footer length {len(new_footer)}"
    magic, mp_off, unk = struct.unpack("<3I", new_footer)
    assert magic == ARM9_FOOTER_MAGIC, f"bad ARM9 footer magic: {magic:#010x}"
    assert mp_off == arm9_patch.MP_OFF, f"unexpected module_params offset in footer: {mp_off:#x}"
    assert unk == 0, f"unexpected ARM9 footer trailing word: {unk:#x}"
    assert mp_off + 28 <= len(new_arm9), "module_params out of ARM9 bounds"

    base = arm9_patch.ARM9_BASE
    orig_mp = struct.unpack_from("<7I", orig_arm9, mp_off)
    new_mp = struct.unpack_from("<7I", new_arm9, mp_off)
    # al_data_start, bss_start, bss_end, compressed_end, sdk_version must stay intact
    assert new_mp[2:] == orig_mp[2:], f"module_params tail changed: {orig_mp[2:]} -> {new_mp[2:]}"

    orig_al_start, orig_al_end, al_data_start, _bss_start, bss_end, _comp_end, _sdk_ver = orig_mp
    new_al_start, new_al_end = new_mp[0], new_mp[1]

    assert base <= new_al_start < new_al_end, f"invalid autoload list bounds: {new_al_start:#x}..{new_al_end:#x}"
    assert (new_al_end - new_al_start) % 12 == 0, f"unaligned autoload list size: {new_al_end - new_al_start}"
    new_list_off = new_al_start - base
    new_list_end_off = new_al_end - base
    assert new_list_end_off <= len(new_arm9), (
        f"autoload list end {new_list_end_off:#x} exceeds ARM9 size {len(new_arm9):#x}"
    )

    def _read_records(buf: bytes, start_addr: int, end_addr: int) -> list[tuple[int, int, int]]:
        off = start_addr - base
        count = (end_addr - start_addr) // 12
        return [struct.unpack_from("<3I", buf, off + i * 12) for i in range(count)]

    orig_recs = _read_records(orig_arm9, orig_al_start, orig_al_end)
    new_recs = _read_records(new_arm9, new_al_start, new_al_end)
    assert len(orig_recs) == 2
    assert len(new_recs) == 3, f"expected 3 autoload records (2 original + 1 added), got {len(new_recs)}"
    assert new_recs[:2] == orig_recs, f"original autoload records changed: {orig_recs} -> {new_recs[:2]}"

    # Walk actual loader copy sizes from al_data_start to derive exact file offsets
    cursor = al_data_start - base
    mapped: list[dict] = []
    for idx, (dst, sz, bss) in enumerate(new_recs):
        assert sz > 0, f"autoload record {idx} has zero copy size"
        assert cursor + sz <= new_list_off, (
            f"autoload record {idx} copy {cursor:#x}..{cursor + sz:#x} overruns autoload list at {new_list_off:#x}"
        )
        mapped.append({"dst": dst, "size": sz, "bss": bss, "file_off": cursor})
        cursor += sz

    assert cursor == new_list_off, (
        f"autoload copy data ends at {cursor:#x}, expected autoload list at {new_list_off:#x}"
    )
    assert new_list_end_off == len(new_arm9), (
        f"autoload list ends at {new_list_end_off:#x}, ARM9 length is {len(new_arm9):#x}"
    )

    al3 = mapped[2]
    assert al3["dst"] == bss_end == arm9_patch.HOOK_BASE, (
        f"3rd autoload dst {al3['dst']:#x} != bss_end/HOOK_BASE {bss_end:#x}"
    )
    assert al3["bss"] == 0, f"unexpected 3rd autoload BSS size {al3['bss']:#x}"
    assert al3["size"] % 4 == 0, f"unaligned 3rd autoload size {al3['size']:#x}"

    # Verify the copied 3rd block actually contains the full hook code + 4-byte NUL guard
    hook_blob, hooks = arm9_patch.build_hook_code(font.ascii_widths())
    assert al3["size"] > len(hook_blob) + 4, (
        f"3rd autoload copy size {al3['size']:#x} too small for hooks ({len(hook_blob):#x}) + string pool"
    )
    got_hooks = new_arm9[al3["file_off"] : al3["file_off"] + len(hook_blob)]
    assert got_hooks == hook_blob, "copied 3rd autoload block does not match expected hook code"
    guard_off = al3["file_off"] + len(hook_blob)
    assert new_arm9[guard_off : guard_off + 4] == b"\x00\x00\x00\x00", "missing 4-byte NUL guard after hook code"
    for hname, haddr in hooks.items():
        assert al3["dst"] <= haddr < al3["dst"] + len(hook_blob), f"hook {hname} ({haddr:#x}) outside copied block"

    # Verify Main RAM bounds and arena-lo literal
    new_arena_lo = struct.unpack_from("<I", new_arm9, arm9_patch.ARENA_LO_LIT_ADDR - base)[0]
    al3_ram_end = al3["dst"] + al3["size"]
    assert al3_ram_end <= new_arena_lo, (
        f"3rd autoload block ends at {al3_ram_end:#x} past OS_InitArena arena_lo {new_arena_lo:#x}"
    )
    assert new_arena_lo <= ARM9_MAIN_RAM_HI, (
        f"OS_InitArena arena_lo {new_arena_lo:#x} exceeds ARM9 main RAM limit {ARM9_MAIN_RAM_HI:#x}"
    )

    return {
        "records": mapped,
        "al3_dst": al3["dst"],
        "al3_size": al3["size"],
        "al3_file_off": al3["file_off"],
        "al3_file_end": al3["file_off"] + al3["size"],
        "pool_start": al3["dst"] + len(hook_blob) + 4,
        "static_end_off": al_data_start - base,
        "arena_lo": new_arena_lo,
    }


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
    """Verify NDS header fields, CRC16, header gap, ARM9 footer, section/FAT layout, and all 0xFF gaps."""
    assert len(new_bytes) == len(orig_bytes), f"ROM size changed: {len(orig_bytes)} -> {len(new_bytes)}"

    # Only the 7 layout-derived header fields may differ in 0x000..0x200
    errs, _ = romdiff.check(orig_bytes[:0x200], new_bytes[:0x200], ALLOWED_HEADER_RANGES, [])
    assert not errs, "unexpected NDS header changes:\n" + "\n".join(errs)

    # Header CRC16 must be valid
    want_crc = ndspy._common.crc16(new_bytes[:0x15E])
    got_crc = struct.unpack_from("<H", new_bytes, 0x15E)[0]
    assert got_crc == want_crc, f"header CRC16 mismatch: {got_crc:#06x} != {want_crc:#06x}"

    orig_rom = ndspy.rom.NintendoDSRom(orig_bytes)
    new_rom = ndspy.rom.NintendoDSRom(new_bytes)

    orig_arm9_off, _, _, orig_arm9_size = struct.unpack_from("<4I", orig_bytes, 0x020)
    arm9_off, _arm9_entry, _arm9_ram, arm9_size = struct.unpack_from("<4I", new_bytes, 0x020)
    arm7_off, _arm7_entry, _arm7_ram, arm7_size = struct.unpack_from("<4I", new_bytes, 0x030)
    fnt_off, fnt_size, fat_off, fat_size = struct.unpack_from("<4I", new_bytes, 0x040)
    banner_off = struct.unpack_from("<I", new_bytes, 0x068)[0]
    used_size = struct.unpack_from("<I", new_bytes, 0x080)[0]

    # Entire preserved header gap (0x200..arm9_off) must match original byte-for-byte
    assert arm9_off == orig_arm9_off, f"arm9_off changed: {orig_arm9_off:#x} -> {arm9_off:#x}"
    gap_errs, _ = romdiff.check(orig_bytes[0x200:arm9_off], new_bytes[0x200:arm9_off], [], [])
    assert not gap_errs, "unexpected header-gap (0x200..arm9_off) changes:\n" + "\n".join(gap_errs)

    # Relocated 12-byte ARM9 footer (arm9PostData) must match original byte-for-byte
    orig_footer = orig_bytes[orig_arm9_off + orig_arm9_size : orig_arm9_off + orig_arm9_size + 12]
    footer_off = arm9_off + arm9_size
    footer_end = footer_off + len(orig_footer)
    new_footer = new_bytes[footer_off:footer_end]
    assert len(orig_footer) == 12 and bytes(orig_rom.arm9PostData) == orig_footer
    assert new_footer == orig_footer, (
        f"relocated ARM9 footer at {footer_off:#x} changed: {orig_footer.hex()} -> {new_footer.hex()}"
    )
    assert bytes(new_rom.arm9PostData) == orig_footer, "ndspy arm9PostData mismatch"

    assert arm9_size == len(new_rom.arm9)
    assert new_bytes[arm9_off : arm9_off + arm9_size] == bytes(new_rom.arm9)
    assert arm7_size == len(orig_rom.arm7)
    assert new_bytes[arm7_off : arm7_off + arm7_size] == bytes(orig_rom.arm7)
    assert new_bytes[banner_off : banner_off + 0x840] == bytes(new_rom.iconBanner)
    assert fat_size == 7720 * 8

    # Verify every FAT entry lies within used_size, matches new_rom.files, never overlaps any section,
    # and every inter-section / inter-file gap is strictly 0xFF padding
    regions: list[tuple[int, int, str]] = [
        (0, 0x200, "header"),
        (0x200, arm9_off, "header_gap"),
        (arm9_off, arm9_off + arm9_size, "arm9"),
        (footer_off, footer_end, "arm9_footer"),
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
    assert regions[0][0] == 0
    for (s1, e1, n1), (s2, e2, n2) in zip(regions, regions[1:]):
        assert e1 <= s2, f"overlapping ROM regions: {n1} ({s1:#x}..{e1:#x}) and {n2} ({s2:#x}..{e2:#x})"
        if e1 < s2:
            gap = new_bytes[e1:s2]
            assert gap == b"\xff" * len(gap), (
                f"non-0xFF byte in inter-section gap between {n1} and {n2} ({e1:#x}..{s2:#x})"
            )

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
    new_footer: bytes,
    docs: dict,
) -> None:
    """Validate every ARM9 string xref via the parsed autoload descriptor mapping."""
    al_map = parse_arm9_autoload_map(orig_arm9, new_arm9, new_footer)
    al3_dst = al_map["al3_dst"]
    al3_size = al_map["al3_size"]
    al3_off = al_map["al3_file_off"]
    al3_end = al_map["al3_file_end"]
    pool_start = al_map["pool_start"]
    static_end_off = al_map["static_end_off"]

    plain_tbl = extract.table_for("plain")
    arm9_entries = {int(e["id"].split(":")[1], 16): e for e in docs["arm9.json"]["entries"]}
    assert set(arm9_entries) == set(arm9_patch.ARM9_STRING_XREFS)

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
            end = new_arm9.find(b"\x00", off, static_end_off)
            assert end >= 0, f"{orig_addr:#x}: missing NUL terminator in static rodata"
            assert new_arm9[off:end] == expected_raw, f"{orig_addr:#x}: static string bytes mismatch"
            continue

        assert ptr != orig_addr, f"stale ARM9 literal ref to {orig_addr:#x}"
        assert pool_start <= ptr < al3_dst + al3_size, (
            f"{orig_addr:#x}: pointer {ptr:#x} outside copied autoload string pool "
            f"[{pool_start:#x}, {al3_dst + al3_size:#x})"
        )
        assert (ptr - al3_dst) % 4 == 0, f"{orig_addr:#x}: unaligned pointer {ptr:#x}"

        off = al3_off + (ptr - al3_dst)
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
    orig_rom: ndspy.rom.NintendoDSRom,
    new_rom: ndspy.rom.NintendoDSRom,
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

    # 2. Decoded check across all 44 live ARM9 string slots (resolved from parsed autoload descriptors)
    new_arm9 = bytes(new_rom.arm9)
    al_map = parse_arm9_autoload_map(bytes(orig_rom.arm9), new_arm9, bytes(new_rom.arm9PostData))
    al3_dst = al_map["al3_dst"]
    al3_size = al_map["al3_size"]
    al3_off = al_map["al3_file_off"]
    al3_end = al_map["al3_file_end"]
    static_end_off = al_map["static_end_off"]
    plain_tbl = extract.table_for("plain")
    slots_lines: list[str] = []
    for orig_addr, xrefs in sorted(arm9_patch.ARM9_STRING_XREFS.items()):
        for xr in xrefs:
            xoff = xr - arm9_patch.ARM9_BASE
            ptr = struct.unpack_from("<I", new_arm9, xoff)[0]
            if al3_dst <= ptr < al3_dst + al3_size:
                toff = al3_off + (ptr - al3_dst)
                end = new_arm9.find(b"\x00", toff, al3_end)
            else:
                toff = ptr - arm9_patch.ARM9_BASE
                assert 0 <= toff < static_end_off, f"arm9:{orig_addr:08X} -> {ptr:08X}: unmapped runtime address"
                end = new_arm9.find(b"\x00", toff, static_end_off)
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
    """romdiff.py passes on ARM9 both with the build write log AND independently against permitted ranges."""
    writes = romdiff.load_writes(str(built_rom["writes_txt"]))
    assert len(writes) == len(built_rom["meta"]["arm9_info"]["writes"])
    verify_arm9_writes_and_ranges(
        bytes(built_rom["orig_rom"].arm9),
        bytes(built_rom["new_rom"].arm9),
        writes,
    )


def test_header_and_binary_layout(built_rom):
    """NDS cartridge header, header gap, relocated ARM9 footer, layout, and all 0xFF gaps verify cleanly."""
    verify_header_and_layout(built_rom["orig_bytes"], built_rom["new_bytes"])


def test_arm9_relocated_strings_exact(built_rom):
    """Every ARM9 string xref targets its exact intended string inside the loader-copied 3rd autoload block."""
    verify_arm9_string_pointers(
        bytes(built_rom["orig_rom"].arm9),
        bytes(built_rom["new_rom"].arm9),
        bytes(built_rom["new_rom"].arm9PostData),
        built_rom["docs"],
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
    verify_no_leftover_japanese(built_rom["orig_rom"], built_rom["new_rom"], tmp_path)


# ---------------------------------------------------------------- negative mutation tests

def test_negative_shortened_autoload_list_rejected(built_rom):
    """Shortening module_params.autoload_list_end (dropping the 3rd autoload record) must be caught."""
    orig_arm9 = bytes(built_rom["orig_rom"].arm9)
    new_arm9 = bytearray(built_rom["new_rom"].arm9)
    footer = bytes(built_rom["new_rom"].arm9PostData)
    al_end_off = arm9_patch.MP_OFF + 4  # 0xB6C
    cur_end = struct.unpack_from("<I", new_arm9, al_end_off)[0]
    struct.pack_into("<I", new_arm9, al_end_off, cur_end - 12)
    with pytest.raises(AssertionError, match="expected 3 autoload records"):
        verify_arm9_string_pointers(orig_arm9, bytes(new_arm9), footer, built_rom["docs"])


def test_negative_stray_logged_arm9_write_rejected(built_rom):
    """A stray ARM9 write at 0x10000 with a matching write-log entry must fail the independent range check."""
    orig_arm9 = bytes(built_rom["orig_rom"].arm9)
    new_arm9 = bytearray(built_rom["new_rom"].arm9)
    writes = romdiff.load_writes(str(built_rom["writes_txt"]))
    orig_4 = orig_arm9[0x10000:0x10004]
    mut_4 = bytes([orig_4[0] ^ 1]) + orig_4[1:]
    new_arm9[0x10000:0x10004] = mut_4
    writes_with_stray = list(writes) + [(0x10000, orig_4, mut_4, "stray_write")]
    # Confirm the write-log-only check would have accepted it, proving the independent range check is what catches it
    errs_w, _ = romdiff.check(orig_arm9, bytes(new_arm9), [], writes_with_stray)
    assert not errs_w
    with pytest.raises(AssertionError, match="independent allowed-ranges check failed"):
        verify_arm9_writes_and_ranges(orig_arm9, bytes(new_arm9), writes_with_stray)


def test_negative_header_gap_and_footer_and_padding_mutations_rejected(built_rom):
    """Mutations in header gap (0x300), relocated ARM9 footer (mp_off), and inter-section padding must be caught."""
    orig_bytes = built_rom["orig_bytes"]

    # 1. Flip byte at ROM offset 0x300 (inside 0x200..arm9_off header gap)
    mut_gap = bytearray(built_rom["new_bytes"])
    mut_gap[0x300] ^= 0x01
    with pytest.raises(AssertionError, match="header-gap"):
        verify_header_and_layout(orig_bytes, bytes(mut_gap))

    # 2. Mutate relocated ARM9 footer mp_off (+4 past arm9_off + arm9_size, e.g. 0xC7F48: 0xB68 -> 0xB69)
    mut_ftr = bytearray(built_rom["new_bytes"])
    arm9_off, _, _, arm9_size = struct.unpack_from("<4I", mut_ftr, 0x020)
    mp_off_pos = arm9_off + arm9_size + 4
    struct.pack_into("<I", mut_ftr, mp_off_pos, struct.unpack_from("<I", mut_ftr, mp_off_pos)[0] + 1)
    with pytest.raises(AssertionError, match="relocated ARM9 footer"):
        verify_header_and_layout(orig_bytes, bytes(mut_ftr))

    # 3. Mutate 0xFF inter-section padding between arm9_footer and arm7
    mut_pad = bytearray(built_rom["new_bytes"])
    pad_off = arm9_off + arm9_size + 12
    arm7_off = struct.unpack_from("<I", mut_pad, 0x030)[0]
    assert pad_off < arm7_off
    mut_pad[pad_off] = 0x00
    with pytest.raises(AssertionError, match="non-0xFF byte in inter-section gap"):
        verify_header_and_layout(orig_bytes, bytes(mut_pad))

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
            bytes(built_rom["new_rom"].arm9PostData),
            built_rom["docs"],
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
            bytes(built_rom["new_rom"].arm9PostData),
            built_rom["docs"],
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
            bytes(built_rom["new_rom"].arm9PostData),
            built_rom["docs"],
        )


def test_negative_missing_arm9_terminator_rejected(built_rom):
    """Removing the NUL terminator of a relocated ARM9 string must be caught."""
    new_arm9 = bytearray(built_rom["new_rom"].arm9)
    footer = bytes(built_rom["new_rom"].arm9PostData)
    al_map = parse_arm9_autoload_map(bytes(built_rom["orig_rom"].arm9), bytes(new_arm9), footer)
    # Clobber NUL terminators from the last relocated string through al3_file_end
    last_xref = arm9_patch.ARM9_STRING_XREFS[0x020C35EC][0]
    last_ptr = struct.unpack_from("<I", new_arm9, last_xref - arm9_patch.ARM9_BASE)[0]
    last_off = al_map["al3_file_off"] + (last_ptr - al_map["al3_dst"])
    for i in range(last_off, al_map["al3_file_end"]):
        if new_arm9[i] == 0:
            new_arm9[i] = ord("X")
    with pytest.raises(AssertionError, match="missing NUL terminator"):
        verify_arm9_string_pointers(
            bytes(built_rom["orig_rom"].arm9),
            bytes(new_arm9),
            footer,
            built_rom["docs"],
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
        verify_no_leftover_japanese(built_rom["orig_rom"], mutated, tmp_path)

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
