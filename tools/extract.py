"""extract.py: extract all text sources of rom/majo.nds into script/*.json and generate tbl/*.tbl.

    python -X utf8 tools/extract.py dump [--force]       write script/*.json and tbl/*.tbl (missing only unless --force)
    python -X utf8 tools/extract.py tables [--force]     write only tbl/*.tbl
    python -X utf8 tools/extract.py roundtrip            decode -> encode every source from the original ROM; must be byte-identical
    python -X utf8 tools/extract.py stats                entry counts per source

Sources (docs/re/text.md): _Data/Script/**/*.dat (Chapter00..08, Logue, Trial),
_Data/Talk/CharaName.dat, _Data/ExtraMode/Data/ExtraTitle.dat, _Data/ItemData/item_data00..07.dat,
arm9.bin hardcoded strings, and the NDS icon banner.  The text format is described in docs/script-format.md.

English is never clobbered: dump without --force writes only missing files.  Encoding for a translation reads the
original bytes as the template and replaces each text slot by its id, updating length fields (and Trial sub-script
sizes) so changed string lengths need no pointer fixups.
"""
from __future__ import annotations

import functools
import json
import re
import struct
import sys
from collections import Counter
from pathlib import Path

import ndspy.rom

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from check_rom import check  # noqa: E402
from tbl import Table  # noqa: E402

ORIG = ROOT / "rom" / "majo.nds"
SCRIPT_DIR = ROOT / "script"
TBL_DIR = ROOT / "tbl"

ARM9_BASE = 0x02000000
ARM9_STRINGS = [
    (0x020B6158, "Backlog speaker label for choices"),
    (0x020BED88, "Save confirmation prompt"),
    (0x020BEDA8, "Saving progress message"),
    (0x020BEDB8, "Saving animated dot"),
    (0x020BEDBC, "Save complete message"),
    (0x020C0D84, "Yes button/choice"),
    (0x020C0D8C, "No button/choice"),
    (0x020C1068, "Save write error (copy 1)"),
    (0x020C10B0, "Save read error (copy 1)"),
    (0x020C1264, "Save slot fullwidth digit 0"),
    (0x020C1268, "Save slot fullwidth digit 1"),
    (0x020C126C, "Save slot fullwidth digit 2"),
    (0x020C1270, "Save slot fullwidth digit 3"),
    (0x020C1274, "Save slot fullwidth digit 4"),
    (0x020C1278, "Save slot fullwidth digit 5"),
    (0x020C127C, "Save slot fullwidth digit 6"),
    (0x020C1280, "Save slot fullwidth digit 7"),
    (0x020C1284, "Save slot fullwidth digit 8"),
    (0x020C1288, "Save slot fullwidth digit 9"),
    (0x020C128C, "Corrupted save data"),
    (0x020C12A4, "Clear save label"),
    (0x020C12B4, "Clear star marker"),
    (0x020C12B8, "Final chapter label in save slot"),
    (0x020C12C0, "Chapter N format in save slot"),
    (0x020C12C8, "Day N format in save slot"),
    (0x020C12D4, "Chapter end marker in save slot"),
    (0x020C12DC, "Time of day: Midnight"),
    (0x020C12E4, "Time of day: Morning"),
    (0x020C12EC, "Time of day: Afternoon"),
    (0x020C12F4, "Time of day: After School"),
    (0x020C17E4, "Load confirmation prompt"),
    (0x020C1804, "Loading progress message"),
    (0x020C1814, "Loading animated dot"),
    (0x020C1818, "Load complete message"),
    (0x020C2C4C, "Unlock notice: Survival Mode"),
    (0x020C2C70, "Unlock notice: Free Witch Check"),
    (0x020C2C9C, "Unlock notice: Extra Episodes"),
    (0x020C2CC4, "Save write error (copy 2)"),
    (0x020C2D0C, "Save read error (copy 2)"),
    (0x020C2DF4, "Save read error (copy 3)"),
    (0x020C31F4, "Save write error (copy 3)"),
    (0x020C323C, "Backup memory init message"),
    (0x020C3260, "Backup init animated dot"),
    (0x020C35EC, "Save confirmation prompt (copy 2)"),
]

BANNER_SLOT_START = 0x240
BANNER_SLOT_SIZE = 0x100
BANNER_SLOTS = 6

# Control-code tokens per table variant.  Control codes are long keys (hex bytes) in tbl/*.tbl.
SCRIPT_CONTROLS = [
    ("1B01", "br"),
    ("1B02", "color1"),
    ("1B03", "color2"),
    ("1B15", "icon0"),
    ("1B16", "icon1"),
    ("1B17", "icon2"),
    ("1B141B01", "speed1"),
    ("1B141B02", "speed2"),
    ("1B141B03", "speed3"),
    ("1B141B04", "speed4"),
    ("1B141B06", "speed6"),
    ("1B141B07", "speed7"),
    ("1B141B08", "speed8"),
    ("1B141B09", "speed9"),
]
ITEM_CONTROLS = [("0A", "nl"), ("1B01", "color1"), ("1B02", "color2")]
PLAIN_CONTROLS = [("0A", "nl")]

# Fixed operand sizes (excluding opcode) for the 130 fixed-size script opcodes (docs/re/text.md).
FIXED_SIZES = {
    0x00: 1, 0x01: 1, 0x04: 1, 0x05: 0, 0x06: 0, 0x07: 2, 0x08: 2, 0x09: 3, 0x0A: 3, 0x0B: 4,
    0x0C: 4, 0x0D: 5, 0x0E: 5, 0x0F: 6, 0x10: 1, 0x11: 2, 0x12: 3, 0x13: 1, 0x14: 1, 0x15: 1,
    0x16: 1, 0x17: 2, 0x18: 3, 0x19: 3, 0x1A: 5, 0x1B: 5, 0x1C: 1, 0x1D: 1, 0x1F: 0, 0x20: 1,
    0x21: 1, 0x22: 3, 0x23: 0, 0x24: 1, 0x25: 0, 0x26: 2, 0x27: 3, 0x28: 2, 0x29: 3, 0x2A: 3,
    0x2B: 3, 0x2C: 5, 0x2D: 5, 0x2E: 1, 0x2F: 1, 0x30: 1, 0x31: 2, 0x32: 3, 0x33: 1, 0x34: 1,
    0x35: 0, 0x36: 2, 0x37: 2, 0x38: 3, 0x39: 6, 0x3B: 1, 0x3D: 0, 0x3E: 1, 0x3F: 1, 0x40: 2,
    0x41: 2, 0x42: 4, 0x43: 0, 0x44: 0, 0x45: 0, 0x46: 1, 0x47: 3, 0x48: 3, 0x49: 5, 0x4A: 0,
    0x4B: 0, 0x4C: 2, 0x4D: 2, 0x4E: 2, 0x4F: 2, 0x50: 2, 0x51: 2, 0x52: 4, 0x53: 4, 0x54: 4,
    0x55: 4, 0x56: 0, 0x57: 0, 0x58: 0, 0x59: 0, 0x5A: 0, 0x5B: 0, 0x5C: 0, 0x5D: 1, 0x5E: 0,
    0x5F: 0, 0x60: 8, 0x61: 2, 0x62: 3, 0x63: 1, 0x64: 1, 0x65: 9, 0x66: 1, 0x67: 3, 0x68: 2,
    0x69: 4, 0x6A: 3, 0x6B: 0, 0x6C: 1, 0x6D: 2, 0x6E: 2, 0x6F: 1, 0x70: 6, 0x71: 1, 0x72: 0,
    0x73: 2, 0x74: 2, 0x75: 2, 0x76: 3, 0x77: 2, 0x78: 5, 0x79: 1, 0x7A: 1, 0x7B: 1, 0x7C: 1,
    0x7D: 1, 0x7E: 2, 0x7F: 0, 0x80: 2, 0x81: 5, 0x82: 0, 0x83: 0, 0x84: 1, 0x85: 1, 0x86: 0,
}

TOKEN_RE = re.compile(r"\{[a-z]+\d*\}")
ESCAPE_RE = re.compile(r"\[[0-9A-Fa-f]{2}\]")


# ---------------------------------------------------------------- ROM helpers

def load_rom(path=ORIG):
    check()
    return ndspy.rom.NintendoDSRom.fromFile(str(path))


def get_file(rom, path):
    fid = rom.filenames.idOf(path)
    if fid is None:
        raise KeyError(f"{path}: not in NitroFS")
    return bytes(rom.files[fid])


def nitrofs_paths(rom):
    out = []

    def walk(folder, prefix=""):
        for idx, name in enumerate(folder.files):
            out.append((folder.firstID + idx, f"{prefix}/{name}" if prefix else name))
        for subname, sub in folder.folders:
            walk(sub, f"{prefix}/{subname}" if prefix else subname)

    walk(rom.filenames)
    return out


def source_bytes(rom, doc):
    src = doc["source"]
    if src == "arm9.bin":
        return bytes(rom.arm9)
    if src == "iconBanner":
        return bytes(rom.iconBanner)
    return get_file(rom, src)


# ---------------------------------------------------------------- tables

_TABLE_CACHE = {}


def table_for(kind):
    name = {"script": "jp.tbl", "item": "jp_item.tbl", "plain": "jp_plain.tbl"}[kind]
    if kind not in _TABLE_CACHE:
        _TABLE_CACHE[kind] = Table.load(TBL_DIR / name)
    return _TABLE_CACHE[kind]


def clear_table_cache():
    _TABLE_CACHE.clear()


def _table_texts(chars):
    chars = set(chars) | {chr(c) for c in range(0x20, 0x7F)}
    byte_to_char = {}
    for ch in sorted(chars):
        try:
            b = ch.encode("cp932")
        except UnicodeEncodeError as exc:
            raise ValueError(f"cannot encode {ch!r} as CP932: {exc}") from None
        if len(b) not in (1, 2):
            raise ValueError(f"unexpected CP932 byte length {len(b)} for {ch!r}")
        if b in byte_to_char and byte_to_char[b] != ch:
            raise ValueError(f"CP932 bytes {b.hex()} map to both {byte_to_char[b]!r} and {ch!r}")
        byte_to_char[b] = ch
    base = []
    for b in sorted(byte_to_char):
        ch = byte_to_char[b]
        val = r"\s" if ch == " " else ch
        base.append(f"{b.hex().upper()}={val}")
    header = [
        "# Shift-JIS/ASCII character table. Generated by tools/extract.py tables.",
        "# Control-code tokens are listed after the characters.",
    ]

    def make(controls):
        lines = list(header) + base
        if controls:
            lines.append("")
            lines.append("# control codes (tokens)")
            lines.extend(f"{key}={{{name}}}" for key, name in controls)
        return "\n".join(lines) + "\n"

    en = [
        "# English target table: printable ASCII (font maps 0x20..0x7E natively).",
        "# Control tokens come from the tbl/jp*.tbl variant for the source.",
    ]
    for c in range(0x20, 0x7F):
        ch = chr(c)
        val = r"\s" if ch == " " else ch
        en.append(f"{c:02X}={val}")
    return {
        "jp.tbl": make(SCRIPT_CONTROLS),
        "jp_item.tbl": make(ITEM_CONTROLS),
        "jp_plain.tbl": make(PLAIN_CONTROLS),
        "en.tbl": "\n".join(en) + "\n",
    }


def build_table_texts_from_docs(docs):
    chars = set()
    for doc in docs.values():
        if doc["kind"] == "banner":
            continue
        for e in doc["entries"]:
            chars.update(TOKEN_RE.sub("", e["jp"]))
    return _table_texts(chars)


def _raw_chunks_from_rom(rom, script_files):
    """Yield every raw Shift-JIS text payload chunk (for character-table bootstrap)."""
    for fid, path in script_files:
        data = bytes(rom.files[fid])
        if path.startswith("_Data/Script/Trial/"):
            if len(data) < 2:
                raise ValueError(f"{path}: too short")
            nsub = struct.unpack_from("<H", data, 0)[0]
            pos = 2
            for _ in range(nsub):
                if pos + 4 > len(data):
                    raise ValueError(f"{path}: truncated sub-script header")
                size, _sid = struct.unpack_from("<HH", data, pos)
                pos += 4
                if pos + size > len(data):
                    raise ValueError(f"{path}: truncated sub-script")
                for sp in scan_stream(data[pos:pos + size]):
                    yield sp["raw"]
                pos += size
            if pos != len(data):
                raise ValueError(f"{path}: trailing bytes")
        else:
            for sp in scan_stream(data):
                yield sp["raw"]

    cn = get_file(rom, "_Data/Talk/CharaName.dat")
    pos = 1
    for _ in range(cn[0]):
        ln = cn[pos]
        off = pos + 1
        yield cn[off:off + ln]
        pos = off + ln + 6
    if pos != len(cn):
        raise ValueError("CharaName: trailing bytes")

    et = get_file(rom, "_Data/ExtraMode/Data/ExtraTitle.dat")
    pos = 2
    for _ in range(struct.unpack_from("<H", et, 0)[0]):
        ln = struct.unpack_from("<H", et, pos)[0]
        off = pos + 2
        yield et[off:off + ln]
        pos = off + ln + 6
    if pos != len(et):
        raise ValueError("ExtraTitle: trailing bytes")

    for i in range(8):
        d = get_file(rom, f"_Data/ItemData/item_data{i:02d}.dat")
        pos = 4
        for _ in range(struct.unpack_from("<I", d, 0)[0]):
            _icon, ln = struct.unpack_from("<II", d, pos)
            off = pos + 8
            yield d[off:off + ln]
            pos = off + ln
        if pos != len(d):
            raise ValueError(f"item_data{i:02d}: trailing bytes")

    arm9 = bytes(rom.arm9)
    for addr, _note in ARM9_STRINGS:
        off = addr - ARM9_BASE
        end = arm9.find(b"\x00", off)
        if end < 0:
            raise ValueError(f"ARM9 string at {addr:#010x}: no terminator")
        yield arm9[off:end]


def write_tables_from_rom(rom, force=False, only_missing=True):
    script_files = sorted(
        [(fid, path) for fid, path in nitrofs_paths(rom) if path.startswith("_Data/Script/")],
        key=lambda x: x[1],
    )
    chars = set()
    for raw in _raw_chunks_from_rom(rom, script_files):
        text = raw.decode("cp932")
        chars.update(ch for ch in text if ord(ch) >= 0x20 and ord(ch) != 0x7F)
    texts = _table_texts(chars)
    written = skipped = 0
    TBL_DIR.mkdir(parents=True, exist_ok=True)
    for name, text in texts.items():
        path = TBL_DIR / name
        if path.exists() and not force and only_missing:
            skipped += 1
            continue
        path.write_text(text, encoding="utf-8", newline="\n")
        written += 1
    clear_table_cache()
    return written, skipped


# ---------------------------------------------------------------- script parser

def skip_ifbox(data, pos, depth=0):
    if depth > 64:
        raise ValueError("IfBox nested too deep")
    if pos >= len(data):
        raise ValueError("truncated IfBox")
    cnt = data[pos]
    pos += 1
    if cnt:
        pos += cnt - 1
        for _ in range(cnt):
            if pos >= len(data):
                raise ValueError("truncated IfBox child")
            t = data[pos]
            pos += 1
            if t == 0:
                pos = skip_ifbox(data, pos, depth + 1)
            elif t == 1:
                if pos + 7 > len(data):
                    raise ValueError("truncated IfBox data")
                pos += 7
            else:
                raise ValueError(f"unknown IfBox child type {t}")
    return pos


def scan_stream(data):
    """Walk one script bytecode stream; return text spans with payload offsets and raw bytes."""
    if len(data) < 2:
        raise ValueError("script stream too short")
    count = struct.unpack_from("<H", data, 0)[0]
    pos = 2
    spans = []
    for ci in range(count):
        if pos >= len(data):
            raise ValueError(f"truncated before command {ci}/{count}")
        op = data[pos]
        pos += 1
        if op == 0x02:
            if pos + 3 > len(data):
                raise ValueError(f"truncated If at 0x{pos - 1:X}")
            pos = skip_ifbox(data, pos + 3)
        elif op in (0x03, 0x1E):
            if pos + 2 > len(data):
                raise ValueError(f"truncated Msg at 0x{pos - 1:X}")
            spk = data[pos]
            ln = data[pos + 1]
            off = pos + 2
            if off + ln > len(data):
                raise ValueError(f"truncated Msg text at 0x{pos - 1:X}")
            spans.append({"op": op, "off": off, "raw": data[off:off + ln], "speaker": spk})
            pos = off + ln
        elif op == 0x3A:
            if pos >= len(data):
                raise ValueError(f"truncated Choice at 0x{pos - 1:X}")
            n = data[pos]
            pos += 1
            if n:
                if pos + n > len(data):
                    raise ValueError(f"truncated Choice labels at 0x{pos - 2:X}")
                pos += n
                for j in range(n):
                    if pos >= len(data):
                        raise ValueError(f"truncated Choice option {j} at 0x{pos - 1:X}")
                    ln = data[pos]
                    off = pos + 1
                    if off + ln > len(data):
                        raise ValueError(f"truncated Choice text at 0x{pos - 1:X}")
                    spans.append({
                        "op": op, "off": off, "raw": data[off:off + ln],
                        "option": j, "count": n,
                    })
                    pos = off + ln
        elif op == 0x3C:
            if pos >= len(data):
                raise ValueError(f"truncated RandJump at 0x{pos - 1:X}")
            n = data[pos]
            pos += 1
            if pos + n > len(data):
                raise ValueError(f"truncated RandJump labels at 0x{pos - 2:X}")
            pos += n
        elif op in FIXED_SIZES:
            pos += FIXED_SIZES[op]
        else:
            raise ValueError(f"unknown opcode 0x{op:02X} at 0x{pos - 1:X} (command {ci}/{count})")
    if pos != len(data):
        raise ValueError(f"trailing bytes: parsed {pos}, length {len(data)}")
    return spans


def script_id(rel, sub, off):
    return f"{rel}:{sub}:{off:04X}" if sub is not None else f"{rel}:{off:04X}"


def make_entry(eid, jp, box, speaker="", max_bytes=0, notes=""):
    entry = {
        "id": eid,
        "jp": jp,
        "en": "",
        "max": max_bytes,
        "box": box,
        "speaker": speaker,
        "status": "untranslated",
    }
    if notes:
        entry["notes"] = notes
    return entry


def _span_entry(rel, sub, sp, names):
    eid = script_id(rel, sub, sp["off"])
    raw = sp["raw"]
    jp = table_for("script").decode(raw, 0, len(raw))[0]
    if sp["op"] in (0x03, 0x1E):
        spk = sp["speaker"]
        name = names[spk - 1] if 1 <= spk <= len(names) else ""
        notes = "" if spk == 0 or name else f"speaker id {spk}"
        return make_entry(eid, jp, "dialogue", speaker=name, max_bytes=127, notes=notes)
    n = sp["count"]
    j = sp["option"]
    return make_entry(eid, jp, "choice", max_bytes=127, notes=f"choice option {j + 1}/{n}")


def extract_script_doc(rel, path, data, names):
    entries = []
    if path.startswith("_Data/Script/Trial/"):
        kind = "trial"
        if len(data) < 2:
            raise ValueError(f"{path}: too short")
        nsub = struct.unpack_from("<H", data, 0)[0]
        pos = 2
        for si in range(nsub):
            if pos + 4 > len(data):
                raise ValueError(f"{path}: truncated sub-script header")
            size, _sid = struct.unpack_from("<HH", data, pos)
            pos += 4
            if pos + size > len(data):
                raise ValueError(f"{path}: truncated sub-script {si}")
            sub = data[pos:pos + size]
            pos += size
            for sp in scan_stream(sub):
                entries.append(_span_entry(rel, si, sp, names))
        if pos != len(data):
            raise ValueError(f"{path}: trailing {len(data) - pos} bytes")
    else:
        kind = "script"
        for sp in scan_stream(data):
            entries.append(_span_entry(rel, None, sp, names))
    return {"source": path, "kind": kind, "entries": entries}


# ---------------------------------------------------------------- other sources

def extract_chara_names(rel, data):
    if not data:
        raise ValueError("CharaName: empty")
    count = data[0]
    pos = 1
    entries = []
    for i in range(count):
        if pos >= len(data):
            raise ValueError("CharaName: truncated")
        ln = data[pos]
        off = pos + 1
        if off + ln + 6 > len(data):
            raise ValueError("CharaName: truncated entry")
        raw = data[off:off + ln]
        jp = table_for("plain").decode(raw, 0, len(raw))[0]
        entries.append(make_entry(
            f"{rel}:{off:04X}", jp, "name", max_bytes=31, notes=f"speaker id {i + 1}"
        ))
        pos = off + ln + 6
    if pos != len(data):
        raise ValueError(f"CharaName: trailing {len(data) - pos} bytes")
    return {"source": "_Data/Talk/CharaName.dat", "kind": "chara_names", "entries": entries}


def extract_extra_titles(rel, data):
    if len(data) < 2:
        raise ValueError("ExtraTitle: too short")
    count = struct.unpack_from("<H", data, 0)[0]
    pos = 2
    entries = []
    for _ in range(count):
        if pos + 2 > len(data):
            raise ValueError("ExtraTitle: truncated")
        ln = struct.unpack_from("<H", data, pos)[0]
        off = pos + 2
        if off + ln + 6 > len(data):
            raise ValueError("ExtraTitle: truncated entry")
        raw = data[off:off + ln]
        jp = table_for("plain").decode(raw, 0, len(raw))[0]
        eid = struct.unpack_from("<I", data, off + ln + 2)[0]
        entries.append(make_entry(
            f"{rel}:{off:04X}", jp, "extra_title", notes=f"extra episode id {eid}"
        ))
        pos = off + ln + 6
    if pos != len(data):
        raise ValueError(f"ExtraTitle: trailing {len(data) - pos} bytes")
    return {"source": "_Data/ExtraMode/Data/ExtraTitle.dat", "kind": "extra_titles", "entries": entries}


def extract_items(rel, data):
    if len(data) < 4:
        raise ValueError(f"{rel}: too short")
    count = struct.unpack_from("<I", data, 0)[0]
    pos = 4
    entries = []
    for _ in range(count):
        if pos + 8 > len(data):
            raise ValueError(f"{rel}: truncated")
        icon, ln = struct.unpack_from("<II", data, pos)
        off = pos + 8
        if off + ln > len(data):
            raise ValueError(f"{rel}: truncated entry")
        raw = data[off:off + ln]
        jp = table_for("item").decode(raw, 0, len(raw))[0]
        entries.append(make_entry(f"{rel}:{off:04X}", jp, "item_desc", notes=f"icon type {icon}"))
        pos = off + ln
    if pos != len(data):
        raise ValueError(f"{rel}: trailing {len(data) - pos} bytes")
    return {"source": f"_Data/{rel}.dat", "kind": "items", "entries": entries}


def extract_arm9(rel, arm9):
    entries = []
    for addr, note in ARM9_STRINGS:
        off = addr - ARM9_BASE
        if off < 0 or off >= len(arm9):
            raise ValueError(f"ARM9 string address {addr:#010x} out of range")
        end = arm9.find(b"\x00", off)
        if end < 0:
            raise ValueError(f"ARM9 string at {addr:#010x}: no NUL terminator")
        raw = arm9[off:end]
        jp = table_for("plain").decode(raw, 0, len(raw))[0]
        entries.append(make_entry(f"{rel}:0x{addr:08X}", jp, "arm9", notes=note))
    return {"source": "arm9.bin", "kind": "arm9", "entries": entries}


def extract_banner(rel, banner):
    entries = []
    for i in range(BANNER_SLOTS):
        start = BANNER_SLOT_START + i * BANNER_SLOT_SIZE
        slot = banner[start:start + BANNER_SLOT_SIZE]
        if len(slot) != BANNER_SLOT_SIZE:
            raise ValueError(f"banner slot {i}: short")
        text = slot.decode("utf-16-le")
        nul = text.find("\x00")
        if nul < 0:
            raise ValueError(f"banner slot {i}: no NUL terminator")
        if any(c != "\x00" for c in text[nul:]):
            raise ValueError(f"banner slot {i}: non-zero bytes after terminator")
        raw_text = text[:nul]
        jp = raw_text.replace("\n", "{nl}")
        if "{" in jp.replace("{nl}", "") or "}" in jp.replace("{nl}", ""):
            raise ValueError(f"banner slot {i}: brace in text {raw_text!r}")
        entries.append(make_entry(f"{rel}:{i}", jp, "banner", notes=f"NDS banner language slot {i}"))
    return {"source": "iconBanner", "kind": "banner", "entries": entries}


# ---------------------------------------------------------------- extract all

def extract_all(rom):
    docs = {}
    chara = extract_chara_names("Talk/CharaName", get_file(rom, "_Data/Talk/CharaName.dat"))
    docs["Talk/CharaName.json"] = chara
    docs["ExtraMode/ExtraTitle.json"] = extract_extra_titles(
        "ExtraMode/ExtraTitle", get_file(rom, "_Data/ExtraMode/Data/ExtraTitle.dat")
    )
    for i in range(8):
        rel = f"ItemData/item_data{i:02d}"
        docs[rel + ".json"] = extract_items(rel, get_file(rom, f"_Data/{rel}.dat"))
    docs["arm9.json"] = extract_arm9("arm9", bytes(rom.arm9))
    docs["banner.json"] = extract_banner("banner", bytes(rom.iconBanner))

    names = [e["jp"] for e in chara["entries"]]
    script_files = sorted(
        [(fid, path) for fid, path in nitrofs_paths(rom) if path.startswith("_Data/Script/")],
        key=lambda x: x[1],
    )
    for fid, path in script_files:
        rel = path[len("_Data/Script/"):-len(".dat")]
        data = bytes(rom.files[fid])
        docs[rel + ".json"] = extract_script_doc(rel, path, data, names)
    return docs


# ---------------------------------------------------------------- encoding

def entry_map(doc):
    out = {}
    for e in doc["entries"]:
        if e["id"] in out:
            raise ValueError(f"duplicate id {e['id']!r} in {doc.get('source', '?')}")
        out[e["id"]] = e
    return out


def pick_text(entry):
    en = entry.get("en", "")
    return en if en else entry["jp"]


def _encode_entry(table, eid, entry):
    data = table.encode(pick_text(entry))
    max_bytes = entry.get("max") or 0
    if max_bytes and len(data) > max_bytes:
        raise ValueError(f"{eid}: {len(data)} bytes exceeds max {max_bytes}")
    return data


def encode_stream(orig, entries, rel, sub=None):
    spans = scan_stream(orig)
    out = bytearray()
    cursor = 0
    used = []
    choice_total = 0
    for sp in spans:
        eid = script_id(rel, sub, sp["off"])
        if eid not in entries:
            raise KeyError(f"{eid}: not in extraction document")
        entry = entries[eid]
        used.append(eid)
        new = _encode_entry(table_for("script"), eid, entry)
        if len(new) > 255:
            raise ValueError(f"{eid}: {len(new)} bytes > 255 (u8 length field)")
        len_off = sp["off"] - 1
        out += orig[cursor:len_off]
        out.append(len(new))
        out += new
        cursor = sp["off"] + len(sp["raw"])
        if sp["op"] == 0x3A:
            if sp["option"] == 0:
                choice_total = 0
            choice_total += len(new)
            if sp["option"] == sp["count"] - 1:
                need = choice_total + 4 * sp["count"] - 2
                if need > 127:
                    raise ValueError(
                        f"{rel} choice at 0x{len_off:X}: {need} bytes incl. backlog tags exceeds 127"
                    )
    out += orig[cursor:]
    if len(used) != len(set(used)):
        raise ValueError(f"{rel}: duplicate text slot ids")
    return bytes(out), set(used)


def encode_script_file(rel, orig, entries, trial):
    if not trial:
        new, used = encode_stream(orig, entries, rel, None)
        if used != set(entries):
            raise ValueError(f"{rel}: unused entries {sorted(set(entries) - used)[:4]}")
        return new
    if len(orig) < 2:
        raise ValueError(f"{rel}: too short")
    nsub = struct.unpack_from("<H", orig, 0)[0]
    out = bytearray(orig[:2])
    pos = 2
    used_all = set()
    for si in range(nsub):
        if pos + 4 > len(orig):
            raise ValueError(f"{rel}: truncated sub-script header")
        size, sid = struct.unpack_from("<HH", orig, pos)
        pos += 4
        if pos + size > len(orig):
            raise ValueError(f"{rel}: truncated sub-script {si}")
        sub = orig[pos:pos + size]
        pos += size
        new_sub, used = encode_stream(sub, entries, rel, si)
        if len(new_sub) > 0xFFFF:
            raise ValueError(f"{rel} sub {si}: {len(new_sub)} bytes > 65535 (u16 size)")
        out += struct.pack("<HH", len(new_sub), sid)
        out += new_sub
        used_all |= used
    if pos != len(orig):
        raise ValueError(f"{rel}: trailing {len(orig) - pos} bytes")
    if used_all != set(entries):
        raise ValueError(f"{rel}: unused entries {sorted(set(entries) - used_all)[:4]}")
    return bytes(out)


def encode_chara_names(rel, orig, entries):
    if not orig:
        raise ValueError(f"{rel}: empty")
    count = orig[0]
    pos = 1
    out = bytearray([count])
    used = set()
    for _ in range(count):
        if pos >= len(orig):
            raise ValueError(f"{rel}: truncated")
        ln = orig[pos]
        off = pos + 1
        end = off + ln
        if end + 6 > len(orig):
            raise ValueError(f"{rel}: truncated entry")
        eid = f"{rel}:{off:04X}"
        if eid not in entries:
            raise KeyError(eid)
        used.add(eid)
        new = _encode_entry(table_for("plain"), eid, entries[eid])
        if len(new) > 255:
            raise ValueError(f"{eid}: {len(new)} bytes > 255")
        out.append(len(new))
        out += new
        out += orig[end:end + 6]
        pos = end + 6
    if pos != len(orig):
        raise ValueError(f"{rel}: trailing {len(orig) - pos} bytes")
    if used != set(entries):
        raise ValueError(f"{rel}: unused entries {sorted(set(entries) - used)[:4]}")
    return bytes(out)


def encode_extra_titles(rel, orig, entries):
    if len(orig) < 2:
        raise ValueError(f"{rel}: too short")
    count = struct.unpack_from("<H", orig, 0)[0]
    pos = 2
    out = bytearray(orig[:2])
    used = set()
    for _ in range(count):
        if pos + 2 > len(orig):
            raise ValueError(f"{rel}: truncated")
        ln = struct.unpack_from("<H", orig, pos)[0]
        off = pos + 2
        end = off + ln
        if end + 6 > len(orig):
            raise ValueError(f"{rel}: truncated entry")
        eid = f"{rel}:{off:04X}"
        if eid not in entries:
            raise KeyError(eid)
        used.add(eid)
        new = _encode_entry(table_for("plain"), eid, entries[eid])
        if len(new) > 0xFFFF:
            raise ValueError(f"{eid}: {len(new)} bytes > 65535")
        out += struct.pack("<H", len(new)) + new + orig[end:end + 6]
        pos = end + 6
    if pos != len(orig):
        raise ValueError(f"{rel}: trailing {len(orig) - pos} bytes")
    if used != set(entries):
        raise ValueError(f"{rel}: unused entries {sorted(set(entries) - used)[:4]}")
    return bytes(out)


def encode_items(rel, orig, entries):
    if len(orig) < 4:
        raise ValueError(f"{rel}: too short")
    count = struct.unpack_from("<I", orig, 0)[0]
    pos = 4
    out = bytearray(orig[:4])
    used = set()
    for _ in range(count):
        if pos + 8 > len(orig):
            raise ValueError(f"{rel}: truncated")
        icon, ln = struct.unpack_from("<II", orig, pos)
        off = pos + 8
        end = off + ln
        if end > len(orig):
            raise ValueError(f"{rel}: truncated entry")
        eid = f"{rel}:{off:04X}"
        if eid not in entries:
            raise KeyError(eid)
        used.add(eid)
        new = _encode_entry(table_for("item"), eid, entries[eid])
        out += struct.pack("<II", icon, len(new)) + new
        pos = end
    if pos != len(orig):
        raise ValueError(f"{rel}: trailing {len(orig) - pos} bytes")
    if used != set(entries):
        raise ValueError(f"{rel}: unused entries {sorted(set(entries) - used)[:4]}")
    return bytes(out)


def encode_arm9(rel, orig, entries):
    out = bytearray(orig)
    used = set()
    for addr, _note in ARM9_STRINGS:
        off = addr - ARM9_BASE
        end = orig.find(b"\x00", off)
        if end < 0:
            raise ValueError(f"ARM9 string at {addr:#010x}: no terminator")
        eid = f"{rel}:0x{addr:08X}"
        if eid not in entries:
            raise KeyError(eid)
        used.add(eid)
        new = _encode_entry(table_for("plain"), eid, entries[eid])
        if len(new) != end - off:
            raise ValueError(
                f"{eid}: ARM9 string length changes {end - off} -> {len(new)}; "
                "relocation into free RAM/rodata is Phase 7 work"
            )
        out[off:end] = new
    if used != set(entries):
        raise ValueError(f"{rel}: unused entries {sorted(set(entries) - used)[:4]}")
    return bytes(out)


def encode_banner(rel, orig, entries):
    out = bytearray(orig)
    used = set()
    for i in range(BANNER_SLOTS):
        start = BANNER_SLOT_START + i * BANNER_SLOT_SIZE
        end = start + BANNER_SLOT_SIZE
        if end > len(orig):
            raise ValueError(f"{rel}: banner too short")
        eid = f"{rel}:{i}"
        if eid not in entries:
            raise KeyError(eid)
        used.add(eid)
        text = pick_text(entries[eid])
        if "{" in text.replace("{nl}", "") or "}" in text.replace("{nl}", ""):
            raise ValueError(f"{eid}: unknown token in banner text {text!r}")
        enc = text.replace("{nl}", "\n").encode("utf-16-le")
        if len(enc) > BANNER_SLOT_SIZE - 2:
            raise ValueError(f"{eid}: {len(enc)} UTF-16 bytes exceed the 0x100-byte banner slot")
        out[start:end] = enc + b"\x00" * (BANNER_SLOT_SIZE - len(enc))
    if used != set(entries):
        raise ValueError(f"{rel}: unused entries {sorted(set(entries) - used)[:4]}")
    import ndspy._common
    struct.pack_into("<H", out, 0x002, ndspy._common.crc16(out[0x20:0x840]))
    return bytes(out)


def encode_doc(rel, orig, doc):
    base = rel[:-5] if rel.endswith(".json") else rel
    kind = doc["kind"]
    entries = entry_map(doc)
    if kind in ("script", "trial"):
        return encode_script_file(base, orig, entries, kind == "trial")
    if kind == "chara_names":
        return encode_chara_names(base, orig, entries)
    if kind == "extra_titles":
        return encode_extra_titles(base, orig, entries)
    if kind == "items":
        return encode_items(base, orig, entries)
    if kind == "arm9":
        return encode_arm9(base, orig, entries)
    if kind == "banner":
        return encode_banner(base, orig, entries)
    raise ValueError(f"{rel}: unknown kind {kind!r}")


# ---------------------------------------------------------------- dump / verify

def load_docs(script_dir=SCRIPT_DIR):
    docs = {}
    if not script_dir.is_dir():
        return docs
    for path in sorted(script_dir.rglob("*.json")):
        doc = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(doc, dict) or "entries" not in doc:
            continue
        docs[path.relative_to(script_dir).as_posix()] = doc
    return docs


def write_json(path, doc):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


def write_docs(docs, force=False):
    written = skipped = 0
    for rel, doc in sorted(docs.items()):
        path = SCRIPT_DIR / rel
        if path.exists() and not force:
            skipped += 1
            continue
        write_json(path, doc)
        written += 1
    return written, skipped


def verify_roundtrip(rom):
    docs = extract_all(rom)
    errors = []
    for rel, doc in sorted(docs.items()):
        orig = source_bytes(rom, doc)
        try:
            new = encode_doc(rel, orig, doc)
        except Exception as exc:  # noqa: BLE001 - report every failure together
            errors.append(f"{rel}: {type(exc).__name__}: {exc}")
            continue
        if new != orig:
            pos = next((i for i, (a, b) in enumerate(zip(orig, new)) if a != b), min(len(orig), len(new)))
            errors.append(f"{rel}: bytes differ (orig {len(orig)}, new {len(new)}, first diff 0x{pos:X})")
    return docs, errors


def stats(docs):
    kinds = Counter(doc["kind"] for doc in docs.values())
    boxes = Counter(e["box"] for doc in docs.values() for e in doc["entries"])
    total = sum(len(doc["entries"]) for doc in docs.values())
    return kinds, boxes, total


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    cmd, args = argv[0], argv[1:]
    force = "--force" in args
    if cmd == "dump":
        rom = load_rom()
        tw, ts = write_tables_from_rom(rom, force=force)
        docs = extract_all(rom)
        w, s = write_docs(docs, force=force)
        print(f"script: {len(docs)} docs, {w} written, {s} skipped; tables: {tw} written, {ts} skipped")
        return 0
    if cmd == "tables":
        rom = load_rom()
        tw, ts = write_tables_from_rom(rom, force=force)
        print(f"tables: {tw} written, {ts} skipped")
        return 0
    if cmd == "roundtrip":
        rom = load_rom()
        docs, errors = verify_roundtrip(rom)
        kinds, boxes, total = stats(docs)
        if errors:
            print("\n".join(errors[:50]))
            print(f"roundtrip FAILED: {len(errors)} sources")
            return 1
        print(f"roundtrip ok: {len(docs)} sources, {total} entries")
        print("kinds:", dict(kinds))
        print("boxes:", dict(boxes))
        return 0
    if cmd == "stats":
        rom = load_rom()
        docs, errors = verify_roundtrip(rom)
        kinds, boxes, total = stats(docs)
        print(f"{len(docs)} sources, {total} entries; errors {len(errors)}")
        for k, v in sorted(kinds.items()):
            print(f"  {k}: {v} files")
        for k, v in sorted(boxes.items()):
            print(f"  box {k}: {v} entries")
        return 1 if errors else 0
    print(f"unknown command {cmd!r}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
