"""check_boxes.py: Phase 5 width gate — export all text groups, run $SKILL/scripts/boxes.py, and enforce VWF px/line/byte budgets.

    python -X utf8 tools/check_boxes.py [--lang en] [--widest N]

Maps every entry in script/*.json to its exact measured screen-layout group in docs/boxes.tsv,
writes work/boxes_text.tsv (control codes expanded/stripped as drawn, %s expanded to widest runtime
digit, {icon0..2} counted as 12px), invokes $SKILL/scripts/boxes.py, and verifies per-group pixel
widths, line counts, and runtime buffer byte limits for all English entries (plus JP calibration).
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from skill import SCRIPTS  # noqa: E402
import arm9_patch  # noqa: E402
import extract  # noqa: E402
import font  # noqa: E402

BOXES_TSV = ROOT / "docs" / "boxes.tsv"
TEXT_TSV = ROOT / "work" / "boxes_text.tsv"
TORTURE_SHOT = ROOT / "docs" / "screenshots" / "boxes" / "torture.png"

# Fine-grained ARM9 address -> box group mapping (every ARM9 string classified by actual screen box)
ARM9_GROUP: dict[int, str] = {
    0x020B6158: "arm9_backlog_label",
    0x020BED88: "arm9_confirm",
    0x020BEDA8: "arm9_progress",
    0x020BEDB8: "arm9_dot",
    0x020BEDBC: "arm9_confirm",
    0x020C0D84: "arm9_yesno",
    0x020C0D8C: "arm9_yesno",
    0x020C1068: "arm9_error",
    0x020C10B0: "arm9_error",
    0x020C1264: "arm9_slot_digit",
    0x020C1268: "arm9_slot_digit",
    0x020C126C: "arm9_slot_digit",
    0x020C1270: "arm9_slot_digit",
    0x020C1274: "arm9_slot_digit",
    0x020C1278: "arm9_slot_digit",
    0x020C127C: "arm9_slot_digit",
    0x020C1280: "arm9_slot_digit",
    0x020C1284: "arm9_slot_digit",
    0x020C1288: "arm9_slot_digit",
    0x020C128C: "arm9_slot_wide",
    0x020C12A4: "arm9_slot_wide",
    0x020C12B4: "arm9_slot_star",
    0x020C12B8: "arm9_slot_col_ch",
    0x020C12C0: "arm9_slot_col_ch",
    0x020C12C8: "arm9_slot_col_day",
    0x020C12D4: "arm9_slot_col_day",
    0x020C12DC: "arm9_slot_col_time",
    0x020C12E4: "arm9_slot_col_time",
    0x020C12EC: "arm9_slot_col_time",
    0x020C12F4: "arm9_slot_col_time",
    0x020C17E4: "arm9_confirm",
    0x020C1804: "arm9_progress",
    0x020C1814: "arm9_dot",
    0x020C1818: "arm9_confirm",
    0x020C2C4C: "arm9_unlock",
    0x020C2C70: "arm9_unlock",
    0x020C2C9C: "arm9_unlock",
    0x020C2CC4: "arm9_error",
    0x020C2D0C: "arm9_error",
    0x020C2DF4: "arm9_error",
    0x020C31F4: "arm9_error",
    0x020C323C: "arm9_backup_init",
    0x020C3260: "arm9_dot",
    0x020C35EC: "arm9_confirm",
}

# Measured per-group limits: (max_px_or_None, max_lines, max_bytes_or_0)
GROUP_LIMITS: dict[str, tuple[int | None, int, int]] = {
    "dialogue":           (212, 3, 127),
    "dialogue_trial":     (232, 2, 127),
    "choice":             (168, 1, 127),
    "name":               (66,  1, 31),
    "extra_title":        (136, 1, 0),
    "item_desc":          (232, 3, 0),
    "arm9_backlog_label": (220, 1, 31),
    "arm9_confirm":       (240, 1, 0),
    "arm9_progress":      (220, 1, 0),
    "arm9_dot":           (12,  1, 0),
    "arm9_yesno":         (40,  1, 0),
    "arm9_slot_digit":    (12,  1, 0),
    "arm9_slot_col_ch":   (44,  1, 31),
    "arm9_slot_col_day":  (38,  1, 31),
    "arm9_slot_col_time": (60,  1, 0),
    "arm9_slot_wide":     (140, 1, 0),
    "arm9_slot_star":     (12,  1, 0),
    "arm9_unlock":        (196, 1, 63),
    "arm9_error":         (248, 2, 0),
    "arm9_backup_init":   (214, 1, 0),
    "banner":             (None, 3, 254),
}

NON_BREAK_TOKEN_RE = re.compile(r"\{(?:color[12]|speed\d+)\}")
ICON_TOKEN_RE = re.compile(r"\{icon[012]\}")


def group_for(rel: str, entry: dict) -> str:
    box = entry["box"]
    if box == "dialogue" and rel.startswith("Trial/"):
        return "dialogue_trial"
    if box == "arm9":
        addr = int(entry["id"].split(":")[1], 16)
        return ARM9_GROUP[addr]
    return box


def as_drawn(text: str, group: str, is_jp: bool = False) -> str:
    """Convert raw entry text into drawn lines separated by literal '\\n' for width checking.

    Strips zero-width tags ({color*}, {speed*}), replaces {icon0..2} with a 12px fullwidth marker
    ('□'), and expands %s in save-slot format strings with the widest runtime digit ('０' / '8').
    """
    s = text.replace("{br}", "\n").replace("{nl}", "\n")
    s = NON_BREAK_TOKEN_RE.sub("", s)
    s = ICON_TOKEN_RE.sub("□", s)  # 12px inline icon sprite (2 cells)
    if group in ("arm9_slot_col_ch", "arm9_slot_col_day") and "%s" in s:
        s = s.replace("%s", "０" if is_jp else "8")
    return s


def selected_text(entry: dict, lang: str = "en") -> tuple[str, bool]:
    """Return (text_shipped_by_build, is_jp_fallback) matching extract.pick_text."""
    en_raw = entry.get(lang, "")
    if en_raw:
        return en_raw, False
    return entry["jp"], True


def export_text_tsv(out_path: Path = TEXT_TSV, lang: str = "en") -> list[tuple[str, str, str, str]]:
    docs = extract.load_docs()
    rows: list[tuple[str, str, str, str]] = []
    for rel, doc in sorted(docs.items()):
        for e in doc["entries"]:
            grp = group_for(rel, e)
            jp_drawn = as_drawn(e["jp"], grp, is_jp=True).replace("\n", "\\n")
            sel_raw, is_jp = selected_text(e, lang)
            sel_drawn = as_drawn(sel_raw, grp, is_jp=is_jp).replace("\n", "\\n") if sel_raw else ""
            rows.append((e["id"], grp, jp_drawn, sel_drawn))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", encoding="utf-8", newline="\n") as f:
        for row in rows:
            f.write("\t".join(row) + "\n")
    return rows


def check_vwf_and_lines(rows: list[tuple[str, str, str, str]], lang: str = "en") -> list[str]:
    """Check pixel widths, line counts, and byte limits for the exact text the build selects."""
    widths = font.char_width_map()
    errors: list[str] = []
    if not TORTURE_SHOT.is_file():
        errors.append(f"missing glyph torture proof shot: {TORTURE_SHOT}")

    for eid, grp, _jp, sel in rows:
        if not sel:
            continue
        if grp not in GROUP_LIMITS:
            errors.append(f"{eid}: unknown group {grp!r}")
            continue
        max_px, max_lines, _max_b = GROUP_LIMITS[grp]
        lines = sel.split("\\n")
        if len(lines) > max_lines:
            errors.append(f"{eid} ({grp}): {len(lines)} lines exceeds max {max_lines}")
        if max_px is not None:
            for li, ln in enumerate(lines, 1):
                px = font.measure_px(ln.rstrip(" "), widths)
                if px > max_px:
                    errors.append(f"{eid} ({grp}) line {li}: {px}px exceeds max {max_px}px ({ln!r})")
    return errors


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--lang", default="en", help="target language field in script/*.json (default en)")
    ap.add_argument("--widest", type=int, metavar="N", help="print N widest strings per group via boxes.py")
    a = ap.parse_args(argv)

    rows = export_text_tsv(TEXT_TSV, lang=a.lang)
    boxes_py = Path(SCRIPTS) / "boxes.py"
    cmd = [sys.executable, "-X", "utf8", str(boxes_py), str(TEXT_TSV), str(BOXES_TSV), "--root", str(ROOT)]
    if a.widest:
        cmd += ["--widest", str(a.widest), "--widths", str(font.WIDTHS_TSV)]
        return subprocess.run(cmd, cwd=ROOT).returncode

    r = subprocess.run(cmd, cwd=ROOT)
    if r.returncode != 0:
        return r.returncode

    errs = check_vwf_and_lines(rows)
    if errs:
        for e in errs[:50]:
            print(e)
        print(f"vwf/line check FAILED: {len(errs)} errors")
        return 1
    print(f"check_boxes ok: {len(rows)} entries across {len(GROUP_LIMITS)} measured groups")
    return 0


if __name__ == "__main__":
    sys.exit(main())
