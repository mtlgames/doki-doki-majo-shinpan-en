"""build.py: build build/majo_en.nds from rom/majo.nds.

Checks the dump against rom.sha1 first, applies the VWF NFTR font, ARM9 patches (typewriter +1/+2
step, 3rd autoload block, pixel-accurate nameplate/unlock centering, relocated ARM9 strings),
re-encodes all modified text containers from script/*.json, and repacks via ndsrom.save().

    python -X utf8 tools/build.py [--out PATH] [--lang en]
    python -X utf8 tools/build.py --identity [--out PATH]
    python -X utf8 tools/build.py --marker [--out work/qa/marker/majo_marker.nds] [--qa ID=TEXT ...]
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

import ndspy.rom

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from check_rom import check  # noqa: E402
import arm9_patch  # noqa: E402
import extract  # noqa: E402
import font  # noqa: E402
import gfx  # noqa: E402
import ndsrom  # noqa: E402

ORIG = ROOT / "rom" / "majo.nds"
OUT = ROOT / "build" / "majo_en.nds"

# Exact marker strings for ARM9 entries that have format specifiers or fixed roles
ARM9_MARKERS: dict[int, str] = {
    0x020B6158: "[C] Choice",
    0x020BED88: "[SC1] Save game data now?",
    0x020BEDA8: "[SP1] Saving",
    0x020BEDB8: ".",
    0x020BEDBC: "[SD1] Save complete.",
    0x020C0D84: "Yes",
    0x020C0D8C: "No",
    0x020C1068: "[EW1] Could not write data.{nl}Turn power off and reinsert card.",
    0x020C10B0: "[ER1] Could not read data.{nl}Turn power off and reinsert card.",
    0x020C1264: "0",
    0x020C1268: "1",
    0x020C126C: "2",
    0x020C1270: "3",
    0x020C1274: "4",
    0x020C1278: "5",
    0x020C127C: "6",
    0x020C1280: "7",
    0x020C1284: "8",
    0x020C1288: "9",
    0x020C128C: "[CR] Save data corrupted.",
    0x020C12A4: "[CL] Clear Data",
    0x020C12B4: "*",
    0x020C12B8: "Final",
    0x020C12C0: "Chapter %s",
    0x020C12C8: "Day %s%s",
    0x020C12D4: "End",
    0x020C12DC: "Midnight",
    0x020C12E4: "Morning",
    0x020C12EC: "Afternoon",
    0x020C12F4: "After School",
    0x020C17E4: "[LC1] Load this save data?",
    0x020C1804: "[LP1] Loading",
    0x020C1814: ".",
    0x020C1818: "[LD1] Load complete.",
    0x020C2C4C: "[UL1] Survival Mode unlocked!",
    0x020C2C70: "[UL2] Free Witch Check unlocked!",
    0x020C2C9C: "[UL3] Extra Episodes unlocked!",
    0x020C2CC4: "[EW2] Could not write data.{nl}Turn power off and reinsert card.",
    0x020C2D0C: "[ER2] Could not read data.{nl}Turn power off and reinsert card.",
    0x020C2DF4: "[ER3] Could not read data.{nl}Turn power off and reinsert card.",
    0x020C31F4: "[EW3] Could not write data.{nl}Turn power off and reinsert card.",
    0x020C323C: "[BI] Initializing backup memory",
    0x020C3260: ".",
    0x020C35EC: "[SC2] Save game data now?",
}

CHOICE_OPT_RE = re.compile(r"choice option (\d+)/(\d+)")


def make_marker_text(rel: str, kind: str, entry: dict, index: int) -> str:
    """Generate a safe, box-appropriate ASCII marker string containing the entry's short id."""
    eid = entry["id"]
    short = eid.split(":")[-1]
    box = entry["box"]

    if kind == "arm9":
        addr = int(eid.split(":")[1], 16)
        return ARM9_MARKERS[addr]
    if kind == "banner":
        return f"[B{short}] Doki Doki Majo Shinpan!{{nl}}SNK PLAYMORE"
    if kind == "chara_names":
        return f"[N{index + 1:02d}] Name{index + 1:02d}"
    if kind == "extra_titles":
        return f"[E{index + 1:02d}] Extra Episode Title"
    if kind == "items":
        return (
            f"{{color2}}[I{index + 1:02d}:{short}] Item Title Marker{{color1}}{{nl}}"
            f"Item description line 2 width check abcdefg.{{nl}}"
            f"Item description line 3 right edge check!"
        )
    if box == "choice":
        m = CHOICE_OPT_RE.search(entry.get("notes", ""))
        n_opts = int(m.group(2)) if m else 3
        budget = max(8, (127 - (4 * n_opts - 2)) // n_opts)
        s = f"[{short}] Choice option marker text"
        return s[:budget]
    if rel.startswith("Trial/"):
        s = f"[{short}] Trial line 1 quick brown fox{{br}}Line 2 lazy dog 0123456789 end!"
        return s[:120]
    # ADV / Logue 3-line dialogue box (tests odd-length ASCII before {br} for typewriter fix)
    s = (
        f"[{short}] Quick brown fox jumps over the{{br}}"
        f"lazy dog! 0123456789 ABCDEFGHIJKLMNOP{{br}}"
        f"Line 3 marker: check right edge & box!"
    )
    assert len(s.encode("ascii")) <= 127
    return s


def parse_qa_overrides(items: list[str] | None) -> dict[str, str]:
    out: dict[str, str] = {}
    for item in items or []:
        eid, sep, text = item.partition("=")
        if not sep:
            raise ValueError(f"--qa expects ID=TEXT, got {item!r}")
        out[eid] = text
    return out


def build(
    out: Path = OUT,
    *,
    lang: str = "en",
    identity: bool = False,
    marker: bool = False,
    qa: dict[str, str] | None = None,
    writes_out: Path | None = None,
    meta: dict | None = None,
) -> Path:
    check()
    orig = ORIG.read_bytes()
    rom = ndspy.rom.NintendoDSRom(orig)

    if not identity:
        qa = qa or {}
        # 1. Patch NFTR font with proportional English glyphs
        nftr_fid = rom.filenames.idOf("_Data/font/font.NFTR")
        rom.files[nftr_fid] = font.patch_nftr(bytes(rom.files[nftr_fid]))
        widths = font.ascii_widths()

        # 2. Load script docs and apply translations / marker / QA overrides
        docs = extract.load_docs()
        arm9_reloc: dict[int, bytes] = {}
        plain_tbl = extract.table_for("plain")
        doc_counts: dict[str, list[int]] = {}  # kind -> [docs_written, entries_written]
        text_sources: set[str] = set()

        for rel, doc in sorted(docs.items()):
            kind = doc["kind"]
            entries = doc["entries"]
            changed = False
            patched_entries = []
            en_written = 0

            for idx, e in enumerate(entries):
                eid = e["id"]
                text = qa.get(eid)
                if text is None:
                    text = e.get(lang, "")
                if not text and marker:
                    text = make_marker_text(rel, kind, e, idx)
                if text:
                    changed = True
                    en_written += 1
                    ne = dict(e)
                    ne["en"] = text
                    patched_entries.append(ne)
                else:
                    patched_entries.append(e)

            if not changed:
                continue

            counts = doc_counts.setdefault(kind, [0, 0])
            counts[0] += 1
            counts[1] += en_written

            if kind == "arm9":
                orig_arm9 = bytes(rom.arm9)
                for e in patched_entries:
                    if not e.get("en"):
                        continue
                    addr = int(e["id"].split(":")[1], 16)
                    off = addr - extract.ARM9_BASE
                    end = orig_arm9.find(b"\x00", off)
                    orig_raw = orig_arm9[off:end]
                    new_raw = plain_tbl.encode(e["en"])
                    if new_raw != orig_raw:
                        arm9_reloc[addr] = new_raw
            elif kind == "banner":
                new_doc = dict(doc, entries=patched_entries)
                rom.iconBanner = extract.encode_doc(rel, bytes(rom.iconBanner), new_doc)
            else:
                fid = rom.filenames.idOf(doc["source"])
                new_doc = dict(doc, entries=patched_entries)
                rom.files[fid] = extract.encode_doc(rel, bytes(rom.files[fid]), new_doc)
                text_sources.add(doc["source"])

        # 2b. Redrawn graphics text + sibling .dat UV patches (gfx/*.tsv rows -> gfx/out/<group>/*.png)
        gfx_count, gfx_files = gfx.apply_all(rom)

        # 3. Patch ARM9 (typewriter fix, 3rd autoload block, UI centering/layout hooks, relocated ARM9 strings)
        new_arm9, arm9_info = arm9_patch.patch_arm9(bytes(rom.arm9), widths, arm9_reloc)
        rom.arm9 = new_arm9

        if writes_out is not None:
            writes_out = Path(writes_out)
            writes_out.parent.mkdir(parents=True, exist_ok=True)
            lines = [
                f"{off:X} {orig_b.hex()} {new_b.hex()} {label}\n"
                for off, orig_b, new_b, label in arm9_info["writes"]
            ]
            writes_out.write_text("".join(lines), encoding="utf-8", newline="\n")

        if meta is not None:
            meta.update(
                doc_counts={k: tuple(v) for k, v in doc_counts.items()},
                text_sources=sorted(text_sources),
                gfx_count=gfx_count,
                gfx_files=gfx_files,
                arm9_info=arm9_info,
                arm9_reloc_addrs=sorted(arm9_reloc),
            )

    data = ndsrom.save(rom, orig)
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(data)

    if not identity and not marker:
        str_lines = ["# id\tkey\n"]
        txt_lines = ["id\tgroup\tjp\ten\n"]
        seq = 0
        for rel, doc in sorted(docs.items()):
            for e in doc["entries"]:
                seq += 1
                eid = e["id"]
                grp = e.get("box", doc["kind"])
                jp = e.get("jp", "").replace("\t", " ").replace("\n", "\\n")
                en = (qa.get(eid) if qa and eid in qa else e.get(lang, "")).replace("\t", " ").replace("\n", "\\n")
                str_lines.append(f"{eid}\t{seq:06X}\n")
                txt_lines.append(f"{eid}\t{grp}\t{jp}\t{en}\n")
        (out.parent / "strings.tsv").write_text("".join(str_lines), encoding="utf-8", newline="\n")
        (out.parent / "text.tsv").write_text("".join(txt_lines), encoding="utf-8", newline="\n")

    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, default=OUT, help="output ROM path (default build/majo_en.nds)")
    ap.add_argument("--lang", default="en", help="target language field in script/*.json (default en)")
    ap.add_argument("--identity", action="store_true", help="unpack and repack with no edits")
    ap.add_argument("--marker", action="store_true", help="fill untranslated entries with [id] markers")
    ap.add_argument("--qa", action="append", metavar="ID=TEXT", help="override one entry by id (repeatable)")
    ap.add_argument("--writes", type=Path, help="write ARM9 romdiff write-log to PATH")
    a = ap.parse_args(argv)
    out = build(
        a.out,
        lang=a.lang,
        identity=a.identity,
        marker=a.marker,
        qa=parse_qa_overrides(a.qa),
        writes_out=a.writes,
    )
    try:
        shown = out.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        shown = str(out)
    print(f"built {shown} ({out.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
