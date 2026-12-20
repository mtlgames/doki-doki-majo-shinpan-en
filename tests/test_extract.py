"""Phase 4 extraction: roundtrip encode(decode()) == original bytes, and every text range covered."""
import copy
import struct
import sys
from collections import Counter
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import extract  # noqa: E402


@pytest.fixture(scope="module")
def rom():
    if not (ROOT / "rom" / "majo.nds").is_file():
        pytest.fail("rom/majo.nds missing: copy the dump before running the extraction tests")
    return extract.load_rom()


@pytest.fixture(scope="module")
def docs(rom):
    return extract.extract_all(rom)


def test_inventory_counts(docs):
    kinds = Counter(doc["kind"] for doc in docs.values())
    boxes = Counter(e["box"] for doc in docs.values() for e in doc["entries"])
    assert kinds == {
        "script": 3019, "trial": 10, "chara_names": 1, "extra_titles": 1,
        "items": 8, "arm9": 1, "banner": 1,
    }
    assert boxes == {
        "dialogue": 40205, "choice": 1322, "name": 66, "extra_title": 13,
        "item_desc": 25, "arm9": 44, "banner": 6,
    }
    assert sum(len(doc["entries"]) for doc in docs.values()) == 41681


def test_committed_extraction_matches_rom(docs):
    committed = extract.load_docs()
    assert set(committed) == set(docs)
    fields = ("id", "jp", "box", "speaker", "max", "notes")
    for rel, doc in docs.items():
        got, want = committed[rel], doc
        assert got["kind"] == want["kind"] and got["source"] == want["source"], rel
        assert len(got["entries"]) == len(want["entries"]), rel
        for a, b in zip(got["entries"], want["entries"]):
            assert {k: a.get(k) for k in fields} == {k: b.get(k) for k in fields}, (rel, b["id"])


def test_tables_match_sources_and_are_clean(docs):
    texts = extract.build_table_texts_from_docs(docs)
    for name, expected in texts.items():
        assert (ROOT / "tbl" / name).read_text(encoding="utf-8") == expected, name
    for rel, doc in docs.items():
        for e in doc["entries"]:
            assert not extract.ESCAPE_RE.search(e["jp"]), (rel, e["id"])


def test_roundtrip_all_sources(rom, docs):
    """decode(original bytes) -> JSON text; encode(JSON text, original template) == original bytes."""
    failures = []
    for rel, doc in sorted(docs.items()):
        orig = extract.source_bytes(rom, doc)
        try:
            new = extract.encode_doc(rel, orig, doc)
        except Exception as exc:  # noqa: BLE001
            failures.append(f"{rel}: {type(exc).__name__}: {exc}")
            continue
        if new != orig:
            failures.append(f"{rel}: {len(orig)} -> {len(new)} bytes")
    assert failures == []
    # Every table-based JP string also roundtrips through its table codec.
    kinds = {"script": "script", "trial": "script", "chara_names": "plain",
             "extra_titles": "plain", "items": "item", "arm9": "plain"}
    for rel, doc in docs.items():
        kind = kinds.get(doc["kind"])
        if not kind:
            continue
        table = extract.table_for(kind)
        for e in doc["entries"]:
            raw = table.encode(e["jp"])
            text, used = table.decode(raw, 0, len(raw))
            assert text == e["jp"] and used == len(raw), (rel, e["id"])
            assert table.encode(text) == raw


def test_encoder_handles_length_changes(rom, docs):
    """The encoder updates length bytes and Trial sub-script sizes (no pointer fixups in scripts)."""
    rel = "Chapter00/00/01_0_000.json"
    doc = copy.deepcopy(docs[rel])
    orig = extract.source_bytes(rom, docs[rel])
    target = doc["entries"][1]
    target["en"] = "Hello.{br}Shall we explore?"
    new = extract.encode_doc(rel, orig, doc)
    assert new != orig
    assert len(new) != len(orig)
    assert len(extract.scan_stream(new)) == len(doc["entries"])

    rel = "Trial/0_0.json"
    doc = copy.deepcopy(docs[rel])
    orig = extract.source_bytes(rom, docs[rel])
    doc["entries"][0]["en"] = "Trial line long enough to change the sub-script size."
    new = extract.encode_doc(rel, orig, doc)
    assert new != orig
    # The container still parses exactly and every sub-script has a valid stream.
    nsub = struct.unpack_from("<H", new, 0)[0]
    pos = 2
    total_entries = 0
    for _ in range(nsub):
        size, _sid = struct.unpack_from("<HH", new, pos)
        pos += 4
        sub = new[pos:pos + size]
        pos += size
        total_entries += len(extract.scan_stream(sub))
    assert pos == len(new) and total_entries == len(doc["entries"])


# ---------------------------------------------------------------- coverage

def _kana_runs(data, mask=None):
    hits = []
    run = []
    i, n = 0, len(data)
    while i < n:
        if mask is not None and mask[i]:
            if len(run) >= 2:
                hits.append((run[0][0], "".join(c for _, c in run)))
            run = []
            i += 1
            continue
        b = data[i]
        ch, ln = None, 0
        if 0xA1 <= b <= 0xDF:
            ch, ln = bytes([b]).decode("cp932"), 1
        elif (0x81 <= b <= 0x9F or 0xE0 <= b <= 0xFC) and i + 1 < n:
            try:
                c = data[i:i + 2].decode("cp932")
                if len(c) == 1:
                    ch, ln = c, 2
            except UnicodeDecodeError:
                pass
        if ch is not None and (0x3041 <= ord(ch) <= 0x30FF or 0xFF66 <= ord(ch) <= 0xFF9F):
            run.append((i, ch))
            i += ln
        else:
            if len(run) >= 2:
                hits.append((run[0][0], "".join(c for _, c in run)))
            run = []
            i += 1
    if len(run) >= 2:
        hits.append((run[0][0], "".join(c for _, c in run)))
    return hits


def _is_jp(ch):
    cp = ord(ch)
    return (0x3000 <= cp <= 0x30FF) or (0x4E00 <= cp <= 0x9FFF) or (0xFF01 <= cp <= 0xFF60) or cp in (0x2605, 0x2606)


def _arm9_literal_xref(arm9, addr):
    pat = struct.pack("<I", addr)
    p = arm9.find(pat)
    while p >= 0:
        if p % 4 == 0:
            return True
        p = arm9.find(pat, p + 1)
    return False


def test_coverage_original_rom(rom, docs):
    """No text-like Japanese runs outside the extracted ranges in any .dat, script or ARM9 rodata."""
    # Scripts: every byte of every stream is parsed (scan_stream), and no kana run hides outside text spans.
    script_sources = {doc["source"] for doc in docs.values() if doc["kind"] in ("script", "trial")}
    assert len(script_sources) == 3029
    for fid, path in extract.nitrofs_paths(rom):
        if not path.startswith("_Data/Script/"):
            continue
        data = bytes(rom.files[fid])
        if path.startswith("_Data/Script/Trial/"):
            nsub = struct.unpack_from("<H", data, 0)[0]
            pos = 2
            for _ in range(nsub):
                size, _sid = struct.unpack_from("<HH", data, pos)
                pos += 4
                sub = data[pos:pos + size]
                pos += size
                mask = bytearray(len(sub))
                for sp in extract.scan_stream(sub):
                    mask[sp["off"]:sp["off"] + len(sp["raw"])] = b"\x01" * len(sp["raw"])
                assert _kana_runs(sub, mask) == [], path
            assert pos == len(data)
        else:
            mask = bytearray(len(data))
            for sp in extract.scan_stream(data):
                mask[sp["off"]:sp["off"] + len(sp["raw"])] = b"\x01" * len(sp["raw"])
            assert _kana_runs(data, mask) == [], path

    # Every other .dat file in NitroFS: no Shift-JIS kana runs (2+ consecutive kana).
    known_dat = {doc["source"] for doc in docs.values() if doc["source"].endswith(".dat")}
    other_dat = 0
    for fid, path in extract.nitrofs_paths(rom):
        if path.endswith(".dat") and path not in known_dat:
            other_dat += 1
            assert _kana_runs(bytes(rom.files[fid])) == [], path
    assert other_dat == 1054

    # Other structured containers consume every byte exactly (extraction raises on leftovers).
    assert sum(1 for doc in docs.values() if doc["kind"] == "chara_names") == 1
    assert sum(1 for doc in docs.values() if doc["kind"] == "extra_titles") == 1
    assert sum(1 for doc in docs.values() if doc["kind"] == "items") == 8

    # ARM9: discover every 4-aligned pointer-referenced NUL-terminated JP string in the rodata range.
    arm9 = bytes(rom.arm9)
    start, end = 0x020B6158 - extract.ARM9_BASE, 0x020C3620 - extract.ARM9_BASE
    found = set()
    off = start
    while off < end:
        if arm9[off] == 0:
            off += 1
            continue
        nul = arm9.find(b"\x00", off, min(len(arm9), off + 256))
        if nul < 0 or nul > end:
            off += 1
            continue
        try:
            text = arm9[off:nul].decode("cp932")
        except UnicodeDecodeError:
            off += 1
            continue
        valid = text and all((0x20 <= ord(c) <= 0x7E) or c == "\n" or _is_jp(c) for c in text)
        if valid and any(_is_jp(c) for c in text) and nul - off >= 2:
            addr = extract.ARM9_BASE + off
            if _arm9_literal_xref(arm9, addr):
                found.add(addr)
        off += 1
    expected = {addr for addr, _note in extract.ARM9_STRINGS}
    assert len(expected) == 44
    assert found == expected

    # Banner: all six fixed UTF-16LE slots are decoded and zero-padded.
    banner = bytes(rom.iconBanner)
    for i in range(extract.BANNER_SLOTS):
        s = extract.BANNER_SLOT_START + i * extract.BANNER_SLOT_SIZE
        slot = banner[s:s + extract.BANNER_SLOT_SIZE]
        text = slot.decode("utf-16-le")
        nul = text.find("\x00")
        assert nul >= 0 and all(c == "\x00" for c in text[nul:])
