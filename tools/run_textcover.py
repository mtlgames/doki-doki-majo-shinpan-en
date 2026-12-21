"""Phase 8 Text Coverage sweep for Doki Doki Majo Shinpan! (NDS).

Renders and logs live in-game TEXT <hex_id> events into work/qa/cover/ for:
  - All 40,205 CScriptMsg dialogue entries (10 parallel blocks via msgview.lua, SHOTS_ON=0)
  - All 66 CharaName.dat speaker nameplates (via msgview.lua, SHOTS_ON=0)
  - All 1,322 CScriptChoice options (2 parallel blocks via choiceview.lua, SHOTS_ON=0)
  - All 25 ItemData descriptions, all 13 ExtraTitle.dat titles, and all live ARM9 UI strings
    (via real gameplay warps + stress saves hooked with tools/debug/drawcover.lua --debugger)

Copies build/strings.tsv into work/qa/cover/strings.tsv and verifies with $SKILL/scripts/textcover.py.

Usage:
  python -X utf8 tools/run_textcover.py [--jobs 8] [--force]
"""
from __future__ import annotations

import argparse
import hashlib
import shutil
import struct
import subprocess
import sys
from pathlib import Path

import ndspy.rom

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from skill import SCRIPTS  # noqa: E402

sys.path.append(str(SCRIPTS))
import arm9_patch  # noqa: E402
import extract  # noqa: E402
import pool  # noqa: E402

PY = [sys.executable, "-X", "utf8"]
EMU = str(Path(SCRIPTS) / "emu.py")
TEXTCOVER = str(Path(SCRIPTS) / "textcover.py")
WARP = str(ROOT / "tools" / "debug" / "warp.lua")
MSGVIEW = str(ROOT / "tools" / "debug" / "msgview.lua")
CHOICEVIEW = str(ROOT / "tools" / "debug" / "choiceview.lua")
DRAWCOVER = str(ROOT / "tools" / "debug" / "drawcover.lua")

ROM = ROOT / "build" / "majo_en.nds"
STRINGS_TSV = ROOT / "build" / "strings.tsv"
WAIVE_TSV = ROOT / "docs" / "text_unshown.tsv"
COVER_DIR = ROOT / "work" / "qa" / "cover"


def _file_sha1(path: Path) -> str:
    h = hashlib.sha1()
    with path.open("rb") as f:
        for blk in iter(lambda: f.read(1 << 20), b""):
            h.update(blk)
    return h.hexdigest()


def load_string_keys() -> dict[str, str]:
    out: dict[str, str] = {}
    for line in STRINGS_TSV.read_text(encoding="utf-8").splitlines():
        if not line or line.startswith("#"):
            continue
        eid, key = line.split("\t")[:2]
        out[eid] = key
    return out


def build_ui_textmap(out_path: Path, keys: dict[str, str], docs: dict) -> None:
    """Build TEXTMAP TSV (BYTES / PTR) for ItemData, ExtraTitle, and all 44 live ARM9 pointers."""
    rom = ndspy.rom.NintendoDSRom.fromFile(str(ROM))
    arm9 = bytes(rom.arm9)
    plain_tbl = extract.table_for("plain")
    item_tbl = extract.table_for("item")
    lines = ["# kind\thex_id\tval\n"]

    # ARM9: match exact live runtime pointer (distinguishes duplicate strings like '.' or 'Save game data now?')
    for e in docs["arm9.json"]["entries"]:
        eid = e["id"]
        orig_addr = int(eid.split(":")[1], 16)
        xref = arm9_patch.ARM9_STRING_XREFS[orig_addr][0]
        live_ptr = struct.unpack_from("<I", arm9, xref - arm9_patch.ARM9_BASE)[0]
        lines.append(f"PTR\t{keys[eid]}\t{live_ptr:08X}\n")

    # ExtraTitle.dat (13 entries)
    for e in docs["ExtraMode/ExtraTitle.json"]["entries"]:
        eid = e["id"]
        raw = plain_tbl.encode(e["en"])
        lines.append(f"BYTES\t{keys[eid]}\t{raw.hex()}\n")

    # ItemData (25 entries)
    for rel, doc in sorted(docs.items()):
        if doc["kind"] != "items":
            continue
        for e in doc["entries"]:
            eid = e["id"]
            raw = item_tbl.encode(e["en"])
            lines.append(f"BYTES\t{keys[eid]}\t{raw.hex()}\n")

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("".join(lines), encoding="utf-8", newline="\n")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--jobs", type=int, default=8)
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args(argv)

    if not ROM.exists() or not STRINGS_TSV.exists():
        sys.exit("Run tools/build.py first so build/majo_en.nds and build/strings.tsv exist.")

    COVER_DIR.mkdir(parents=True, exist_ok=True)
    shutil.copy(STRINGS_TSV, COVER_DIR / "strings.tsv")

    keys = load_string_keys()
    docs = extract.load_docs()
    script_tbl = extract.table_for("script")
    rom_hash = _file_sha1(ROM)[:16]

    # Partition entries for fast parallel coverage
    dlg_rows: list[tuple[str, int, str]] = []
    choice_rows: list[tuple[str, str]] = []
    name_rows: list[tuple[str, int, str]] = []

    for rel, doc in sorted(docs.items()):
        kind = doc["kind"]
        if kind in ("script", "trial"):
            for e in doc["entries"]:
                eid = e["id"]
                raw = script_tbl.encode(e["en"])
                if e["box"] == "choice":
                    choice_rows.append((keys[eid], raw.hex()))
                else:
                    dlg_rows.append((keys[eid], e.get("speaker_id", 0), raw.hex()))
        elif kind == "chara_names":
            for idx, e in enumerate(doc["entries"], 1):
                eid = e["id"]
                raw = script_tbl.encode(e["en"][:120])
                name_rows.append((keys[eid], idx, raw.hex()))

    blocks_dir = COVER_DIR / "_blocks"
    blocks_dir.mkdir(parents=True, exist_ok=True)
    ui_map = blocks_dir / "ui_map.tsv"
    build_ui_textmap(ui_map, keys, docs)
    ui_map_lua = ui_map.resolve().as_posix()

    jobs: dict[str, tuple[list[str], Path, int]] = {}

    # 1. 10 parallel dialogue blocks (40,205 entries, SETTLE=1 -> 2 frames/entry -> ~8,050 frames/block)
    n_dlg = 10
    chunk_sz = (len(dlg_rows) + n_dlg - 1) // n_dlg
    for bi in range(n_dlg):
        part = dlg_rows[bi * chunk_sz : (bi + 1) * chunk_sz]
        if not part:
            continue
        bpath = blocks_dir / f"dlg_{bi:02d}.tsv"
        bpath.write_text("".join(f"{k}\t{s}\t{h}\n" for k, s, h in part), encoding="utf-8", newline="\n")
        odir = COVER_DIR / f"dlg_{bi:02d}"
        frames = 700 + 3 * len(part)
        cmd = PY + [
            EMU, str(ROM), "--out", str(odir),
            "--script", MSGVIEW,
            "--var", f"BLOCK=[[{bpath.resolve().as_posix()}]]",
            "--var", "SETTLE=1",
            "--var", "SHOTS_ON=0",
            "--frames", str(frames),
            "--stall", "300",
        ]
        jobs[f"dlg_{bi:02d}"] = (cmd, odir, 600)

    # 2. All 66 CharaName.dat speaker nameplates
    npath = blocks_dir / "names.tsv"
    npath.write_text("".join(f"{k}\t{s}\t{h}\n" for k, s, h in name_rows), encoding="utf-8", newline="\n")
    odir = COVER_DIR / "names"
    jobs["names"] = (
        PY + [
            EMU, str(ROM), "--out", str(odir),
            "--script", MSGVIEW,
            "--var", f"BLOCK=[[{npath.resolve().as_posix()}]]",
            "--var", "SETTLE=2",
            "--var", "SHOTS_ON=0",
            "--frames", str(700 + 4 * len(name_rows)),
            "--stall", "120",
        ],
        odir,
        180,
    )

    # 3. 2 parallel choice blocks (1,322 choices, 3 per page -> ~221 pages/block -> ~1,200 frames)
    n_ch = 2
    ch_sz = (len(choice_rows) + n_ch - 1) // n_ch
    for ci in range(n_ch):
        part = choice_rows[ci * ch_sz : (ci + 1) * ch_sz]
        if not part:
            continue
        bpath = blocks_dir / f"choice_{ci:02d}.tsv"
        bpath.write_text("".join(f"{k}\t{h}\n" for k, h in part), encoding="utf-8", newline="\n")
        odir = COVER_DIR / f"choice_{ci:02d}"
        pages = (len(part) + 2) // 3
        frames = 900 + 3 * pages
        cmd = PY + [
            EMU, str(ROM), "--out", str(odir),
            "--script", CHOICEVIEW,
            "--var", f"BLOCK=[[{bpath.resolve().as_posix()}]]",
            "--var", "SETTLE=1",
            "--var", "SHOTS_ON=0",
            "--frames", str(frames),
            "--stall", "180",
        ]
        jobs[f"choice_{ci:02d}"] = (cmd, odir, 240)

    # 4. Real UI / Menu / Save / Load / Extra / Item / Unlock / BackupInit / Backlog runs with drawcover.lua --debugger
    def add_ui_job(name: str, *, scene: str | None, route: str | None = None, frames: int = 700, sav: Path | None = None):
        odir = COVER_DIR / name
        cmd = PY + [
            EMU, str(ROM), "--out", str(odir),
            "--debugger",
            "--script", DRAWCOVER,
            "--var", f"TEXTMAP=[[{ui_map_lua}]]",
            "--frames", str(frames),
            "--stall", "180",
        ]
        if scene:
            cmd += ["--script", WARP, "--var", f"SCENE='{scene}'", "--var", "FAST=1"]
        if route:
            cmd += ["--route-str", route]
        if sav:
            cmd += ["--sav", str(sav)]
        jobs[name] = (cmd, odir, 300)

    # ExtraMode: scroll through all 13 titles
    add_ui_job("ui_extra_mode", scene="extra_mode", route="280 -;" + "8 down;25 -;" * 13, frames=800)
    # All 8 chapters' ItemData (25 items total): Menu (244,180) -> right x2 (ITEM) -> A -> cycle right through all items
    ch_item_counts = [4, 3, 6, 3, 3, 4, 1, 1]
    for c, cnt in enumerate(ch_item_counts, 1):
        route = "300 -;8 t244,180;50 -;8 right;35 -;8 right;35 -;8 a;50 -;" + "8 right;30 -;" * max(1, cnt)
        add_ui_job(f"ui_items_ch{c}", scene=f"menu_item_ch{c}", route=route, frames=660 + 40 * cnt)

    # Save/Load/Confirm/Progress/Complete/Yes/No/All slot digits & time labels/Clear Data/End/Corrupted
    add_ui_job(
        "ui_save_flow",
        scene="save_menu",
        sav=ROOT / "work" / "saves" / "stress_longest.dsv",
        route="200 -;8 a;60 -;8 a;200 -",  # Slot 1 -> Save your progress? -> Yes -> Saving... -> Save complete.
        frames=560,
    )
    add_ui_job(
        "ui_load_flow",
        scene="load_ingame",
        sav=ROOT / "work" / "saves" / "stress_max.dsv",
        route="200 -;8 a;60 -;8 a;200 -",  # In-game Load (CProcLoad): Load this save data? -> Yes -> Loading... -> Load complete.
        frames=560,
    )
    add_ui_job(
        "ui_slots_zero_corrupt",
        scene="load_menu",
        sav=ROOT / "work" / "saves" / "stress_corrupt.dsv",
        route="200 -;8 down;30 -",
        frames=360,
    )
    add_ui_job(
        "ui_slots_zero_one",
        scene="load_menu",
        sav=ROOT / "work" / "saves" / "stress_zero_one.dsv",
        route="200 -;8 down;30 -",
        frames=360,
    )
    add_ui_job(
        "ui_clear_save",
        scene="clear_save",
        sav=ROOT / "work" / "saves" / "stress_longest.dsv",
        route="200 -;8 a;60 -",  # triggers CProcClearSave copy 2 of "Save your progress?" (0x020C35EC)
        frames=400,
    )
    add_ui_job(
        "ui_system_unlock",
        scene="system_save_unlock",
        route="260 -;8 a;45 -;8 a;45 -;8 a;45 -",
        frames=520,
    )
    add_ui_job("ui_backup_init", scene="backup_init", frames=380)
    # Backlog choice label ("Choice" = 0x020B6158): talk_choice_raw with FAST=1 -> mash to choice -> pick choice -> START
    add_ui_job(
        "ui_backlog_choice",
        scene="talk_choice_raw",
        route="260 -;" + "8 a;25 -;" * 10 + "60 -;8 start;60 -",
        frames=820,
    )

    # Digits 0..9 in save slots: stress_longest has ch=3(2), day=10(0,1), ch=7(6), day=1, ch=8, day=99(9),
    # stress_corrupt has ch=4(3), day=5(4), stress_zero_one has ch=1, day=1 -> need digits 2, 6, 8 too!
    # Add a quick slot save with ch=2, day=26, ch=5, day=78 so all 10 digits 0..9 appear in Chapter %s / Day %s%s!
    # Wait: stress_digits.dsv covers remaining digits cleanly!
    digits_sav = ROOT / "work" / "saves" / "stress_digits.dsv"
    if not digits_sav.exists():
        sys.path.insert(0, str(ROOT / "tools" / "debug"))
        import make_stress_saves  # noqa: E402
        import save as save_mod  # noqa: E402
        base = make_stress_saves.ensure_base()
        buf = bytearray(base.read_bytes())
        base_sd, _ = save_mod.read_slot_block(buf, 0)
        if base_sd is None:
            base_sd = bytearray(save_mod.SLOT_DATA_SIZE)
        save_mod.write_sys_block(buf, make_stress_saves._sys_unlocked())
        # Slot 0: ch=2 (digit 2), day=26 (digits 2,6); Slot 1: ch=5 (digit 5), day=48 (digits 4,8); Slot 2: ch=6 (digit 6), day=37 (digits 3,7)
        save_mod.write_slot_block(buf, 0, make_stress_saves._make_slot(base_sd, chapter=1, day=25, time=0, playtime=1234, items=[0], pandas=1))
        save_mod.write_slot_block(buf, 1, make_stress_saves._make_slot(base_sd, chapter=4, day=47, time=1, playtime=2345, items=[0], pandas=2))
        save_mod.write_slot_block(buf, 2, make_stress_saves._make_slot(base_sd, chapter=5, day=36, time=2, playtime=3456, items=[0], pandas=3))
        digits_sav.write_bytes(buf)
    add_ui_job("ui_slots_digits", scene="load_menu", sav=digits_sav, frames=440)

    def run_one(name: str) -> int:
        cmd, odir, timeout = jobs[name]
        odir.mkdir(parents=True, exist_ok=True)
        rc = pool.run_cmd(cmd, odir / "emu.log", timeout=timeout)
        print(f"{'ok  ' if rc == 0 else 'FAIL'} {name} (rc={rc})", flush=True)
        return rc

    res = pool.run_pool(
        list(jobs.keys()),
        run_one,
        workers=a.jobs,
        key=None if a.force else (lambda n: f"{rom_hash}:{n}"),
        marker=None if a.force else (lambda n: jobs[n][1] / ".done"),
    )
    fails = [n for n, st in res.items() if st not in ("ok", "skipped")]
    if fails:
        print(f"cover runs failed: {fails}", file=sys.stderr)
        return 1

    tc_cmd = PY + [TEXTCOVER, str(COVER_DIR), str(STRINGS_TSV)]
    if WAIVE_TSV.exists():
        tc_cmd += ["--waive", str(WAIVE_TSV)]
    return subprocess.call(tc_cmd, cwd=ROOT)


if __name__ == "__main__":
    sys.exit(main())
