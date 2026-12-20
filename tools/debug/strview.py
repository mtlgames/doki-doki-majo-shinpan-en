"""Drive tools/debug/msgview.lua to render arbitrary script strings in-game.

Extracts CScriptMsg strings from a ROM (or reads a pre-built TSV of
id<TAB>speaker_id<TAB>hex_bytes), runs msgview.lua in a single cold boot via
emu.py, logs "TEXT <id>" for textcover.py, and optionally builds a zoomed
text-box contact sheet (dialogue box crop: 0,296,256,88 at --zoom 2).

Usage:
  python -X utf8 tools/debug/strview.py --rom rom/majo.nds --out work/qa/strview_test \\
      --script-file _Data/Script/Chapter00/00/01_0_000.dat --limit 16 --sheet
  python -X utf8 tools/debug/strview.py --rom build/majo_en.nds --out work/qa/strview_b0 \\
      --block work/qa/block0.tsv --sheet
"""
import argparse
import os
import struct
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(REPO, "tools"))
from skill import SKILL  # noqa: E402

FIXED = {}
for op in [
    0x05, 0x06, 0x1F, 0x23, 0x25, 0x35, 0x3D, 0x43, 0x44, 0x45, 0x4A, 0x4B,
    0x56, 0x57, 0x58, 0x59, 0x5A, 0x5B, 0x5C, 0x5E, 0x5F, 0x6B, 0x72, 0x7F,
    0x82, 0x83, 0x86,
]:
    FIXED[op] = 0
for op in [
    0x00, 0x01, 0x04, 0x10, 0x13, 0x14, 0x15, 0x16, 0x1C, 0x1D, 0x20, 0x21,
    0x24, 0x2E, 0x2F, 0x30, 0x33, 0x34, 0x3B, 0x3E, 0x3F, 0x46, 0x5D, 0x63,
    0x64, 0x66, 0x6C, 0x6F, 0x71, 0x79, 0x7A, 0x7B, 0x7C, 0x7D, 0x84, 0x85,
]:
    FIXED[op] = 1
for op in [
    0x07, 0x08, 0x11, 0x17, 0x26, 0x28, 0x31, 0x36, 0x37, 0x40, 0x41, 0x4C,
    0x4D, 0x4E, 0x4F, 0x50, 0x51, 0x61, 0x68, 0x6D, 0x6E, 0x73, 0x74, 0x75,
    0x77, 0x7E, 0x80,
]:
    FIXED[op] = 2
for op in [
    0x09, 0x0A, 0x12, 0x18, 0x19, 0x22, 0x27, 0x29, 0x2A, 0x2B, 0x32, 0x38,
    0x47, 0x48, 0x62, 0x67, 0x6A, 0x76,
]:
    FIXED[op] = 3
for op in [0x0B, 0x0C, 0x42, 0x52, 0x53, 0x54, 0x55, 0x69]:
    FIXED[op] = 4
for op in [0x0D, 0x0E, 0x1A, 0x1B, 0x2C, 0x2D, 0x49, 0x78, 0x81]:
    FIXED[op] = 5
for op in [0x0F, 0x39, 0x70]:
    FIXED[op] = 6
FIXED[0x60] = 8
FIXED[0x65] = 9


def _skip_ifbox(data: bytes, p: int) -> int:
    cnt = data[p]
    p += 1
    if cnt > 0:
        p += cnt - 1
        for _ in range(cnt):
            t = data[p]
            p += 1
            p = _skip_ifbox(data, p) if t == 0 else p + 7
    return p


def extract_script_msgs(rom_path: str, script_files: list[str], limit: int = 0):
    import ndspy.rom

    rom = ndspy.rom.NintendoDSRom.fromFile(rom_path)
    out = []
    for path in script_files:
        fid = rom.filenames.idOf(path)
        if fid is None:
            sys.exit(f"strview.py: {path} not found in {rom_path}")
        data = bytes(rom.files[fid])
        n = struct.unpack_from("<H", data, 0)[0]
        p = 2
        msg_idx = 0
        for _ in range(n):
            op = data[p]
            p += 1
            if op == 0x02:
                p = _skip_ifbox(data, p + 3)
            elif op in (0x03, 0x1E):
                spk = data[p]
                ln = data[p + 1]
                raw = data[p + 2 : p + 2 + ln]
                p += 2 + ln
                sid = f"{path}#m{msg_idx:04d}"
                out.append((sid, spk, raw.hex()))
                msg_idx += 1
                if limit and len(out) >= limit:
                    return out
            elif op == 0x3A:
                cnt = data[p]
                p += 1
                if cnt > 0:
                    p += cnt
                    for _ in range(cnt):
                        p += 1 + data[p]
            elif op == 0x3C:
                p += 1 + data[p]
            else:
                p += FIXED[op]
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rom", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--block", help="existing block TSV (id<TAB>speaker_id<TAB>hex_bytes)")
    ap.add_argument("--script-file", action="append", help="NitroFS script path(s) to extract CScriptMsg from")
    ap.add_argument("--limit", type=int, default=0, help="max messages to extract from --script-file")
    ap.add_argument("--settle", type=int, default=3, help="frames to wait per string before shooting")
    ap.add_argument("--no-shots", action="store_true", help="log TEXT lines only, skip per-string PNGs")
    ap.add_argument("--sheet", action="store_true", help="build zoomed dialogue-box contact sheet(s)")
    a = ap.parse_args(argv)

    os.makedirs(a.out, exist_ok=True)
    if a.block:
        block_path = os.path.abspath(a.block)
        count = sum(1 for ln in open(block_path, encoding="utf-8") if ln.strip() and not ln.startswith("#"))
    elif a.script_file:
        rows = extract_script_msgs(a.rom, a.script_file, a.limit)
        block_path = os.path.abspath(os.path.join(a.out, "block.tsv"))
        with open(block_path, "w", encoding="utf-8", newline="\n") as f:
            for sid, spk, hx in rows:
                f.write(f"{sid}\t{spk}\t{hx}\n")
        count = len(rows)
    else:
        sys.exit("Pass --block or --script-file")

    # Generous frame cap: ~450 boot+warp + (settle+2)*count + 200 margin
    frames = 650 + (a.settle + 2) * count
    msgview = os.path.join(HERE, "msgview.lua")
    emu_py = os.path.join(SKILL, "scripts", "emu.py")
    block_lua = block_path.replace("\\", "/")
    cmd = [
        sys.executable, "-X", "utf8", emu_py, a.rom,
        "--out", a.out,
        "--script", msgview,
        "--var", f"BLOCK=[[{block_lua}]]",
        "--var", f"SETTLE={a.settle}",
        "--var", f"SHOTS_ON={0 if a.no_shots else 1}",
        "--frames", str(frames),
        "--smoke",
    ]
    r = subprocess.run(cmd)
    if r.returncode != 0:
        return r.returncode

    # Verify all strings were logged
    log_path = os.path.join(a.out, "log.txt")
    logged = [ln.strip() for ln in open(log_path, encoding="utf-8") if ln.startswith("TEXT ")]
    print(f"strview: logged {len(logged)}/{count} strings in {a.out}")
    if len(logged) != count:
        return 1

    if a.sheet and not a.no_shots:
        shots = sorted(
            os.path.join(a.out, f) for f in os.listdir(a.out)
            if f.startswith("s") and f.endswith(".png")
        )
        sheet_py = os.path.join(SKILL, "scripts", "sheet.py")
        out_sheet = os.path.join(a.out, "sheet.png")
        r2 = subprocess.run([
            sys.executable, "-X", "utf8", sheet_py, *shots,
            "--crop", "0,296,256,88", "--zoom", "2", "--cols", "2", "--out", out_sheet,
        ])
        if r2.returncode != 0:
            return r2.returncode
    return 0


if __name__ == "__main__":
    sys.exit(main())
