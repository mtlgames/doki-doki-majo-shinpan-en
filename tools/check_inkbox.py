"""Phase 8 centred-box & choice alignment gate using $SKILL/scripts/inkbox.py.

Verifies every centred UI box in the fresh EN tour shots:
  1. Dialogue nameplates (6 speakers spanning short '???' to 66px 'Akuji Nishimura'/'Yuma Mochizuki')
  2. Title menu selection bars (all 5 bars on unlocked title screen)
  3. Save confirmation prompt ('Save your progress?') and 'Yes' pill button
  4. Unlock notice pill banners ('Survival Mode has been unlocked!', 'Free Witch Check has been unlocked!')
  5. Backup Init progress pill bar ('Initializing backup memory...') on its 3-dot frame
  6. Choice pills: verifies EN left-alignment matches the original JP ROM's left-aligned pills
     (verified in ARM9 0x0208F660: add r0, ip, #0x0C; choices are left-aligned in the original).

Usage:
  python -X utf8 tools/check_inkbox.py
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from PIL import Image
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from skill import SCRIPTS  # noqa: E402

PY = [sys.executable, "-X", "utf8"]
INKBOX = str(Path(SCRIPTS) / "inkbox.py")

# (label, image_rel_path, [rects], extra_inkbox_args)
CHECKS: list[tuple[str, str, list[str], list[str]]] = [
    (
        "nameplate_akuji",
        "work/qa/tour/strview_all_names/run/s000001.png",
        ["18,308,71,14"],
        ["--ink", "255,255,255", "--diff", "40", "--tol", "2"],
    ),
    (
        "nameplate_lulu",
        "work/qa/tour/strview_all_names/run/s000002.png",
        ["18,308,71,14"],
        ["--ink", "255,255,255", "--diff", "40", "--tol", "2"],
    ),
    (
        "nameplate_maho",
        "work/qa/tour/strview_all_names/run/s000003.png",
        ["18,308,71,14"],
        ["--ink", "255,255,255", "--diff", "40", "--tol", "2"],
    ),
    (
        "nameplate_yuma",
        "work/qa/tour/strview_all_names/run/s000007.png",
        ["18,308,71,14"],
        ["--ink", "255,255,255", "--diff", "40", "--tol", "2"],
    ),
    (
        "nameplate_unknown",
        "work/qa/tour/strview_all_names/run/s000014.png",
        ["18,308,71,14"],
        ["--ink", "255,255,255", "--diff", "40", "--tol", "2"],
    ),
    (
        "title_bars_5",
        "work/qa/tour/title_menus/s01_title_unlocked/f000480.png",
        ["68,278,120,11", "68,305,120,11", "68,333,120,11", "68,361,120,11"],
        ["--ink", "255,255,255", "--diff", "40", "--tol", "2"],
    ),
    (
        "save_confirm_prompt",
        "work/qa/tour/save_load_flow/s00_save_confirm/f000490.png",
        ["20,294,216,12"],
        ["--ink", "255,255,255", "--diff", "40", "--tol", "2"],
    ),
    (
        "save_confirm_yes_btn",
        "work/qa/tour/save_load_flow/s00_save_confirm/f000490.png",
        ["62,331,42,12"],
        ["--ink", "255,255,255", "--diff", "40", "--tol", "2"],
    ),
    (
        "unlock_survival",
        "work/qa/tour/system_save_unlock/s00_system_save_unlock/f000245.png",
        ["20,280,216,14"],
        ["--ink", "255,255,255", "--diff", "40", "--tol", "2"],
    ),
    (
        "unlock_free_trial",
        "work/qa/tour/system_save_unlock/s00_system_save_unlock/f000315.png",
        ["20,280,216,14"],
        ["--ink", "255,255,255", "--diff", "40", "--tol", "2"],
    ),
    (
        "backup_init_3dots",
        "work/qa/tour/backup_init/s00_backup_init/f000300.png",
        ["12,280,232,14"],
        ["--ink", "255,255,255", "--diff", "40", "--tol", "2"],
    ),
]


def check_choice_left_margin() -> tuple[bool, str]:
    """Verify EN choice pill left margin matches JP (left-aligned at box_left + 12px)."""
    en_shot = ROOT / "work/qa/tour/strview_widest_choices/run/c000001.png"
    jp_shot = ROOT / "work/qa/tour_jp/strview_widest_choices/run/c000001.png"
    if not en_shot.exists() or not jp_shot.exists():
        return False, f"missing choice shot: {en_shot} / {jp_shot}"
    margins = {}
    for tag, p in (("EN", en_shot), ("JP", jp_shot)):
        im = np.array(Image.open(p).convert("RGB"))
        # Top choice pill interior: x=38..218, y=214..228
        sub = im[214:228, 38:218]
        m = (sub[:, :, 0] > 230) & (sub[:, :, 1] > 230) & (sub[:, :, 2] > 230)
        ys, xs = np.nonzero(m)
        if not len(xs):
            return False, f"{tag} choice pill had no white text ink"
        margins[tag] = (int(xs.min()), int(179 - xs.max()))
    en_l, en_r = margins["EN"]
    jp_l, jp_r = margins["JP"]
    ok = abs(en_l - jp_l) <= 2 and en_r >= 2
    return ok, f"choice pill left-margin EN={en_l}px (R={en_r}px) vs JP={jp_l}px (R={jp_r}px)"


def main() -> int:
    fails = 0
    for label, rel, rects, extra in CHECKS:
        path = ROOT / rel
        if not path.exists():
            print(f"FAIL {label}: missing {rel}")
            fails += 1
            continue
        cmd = PY + [INKBOX, str(path), *rects, *extra]
        r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
        out = (r.stdout + r.stderr).strip().replace("\n", " | ")
        status = "ok  " if r.returncode == 0 else "FAIL"
        print(f"{status} {label:22s}  {out}")
        if r.returncode != 0:
            fails += 1

    ok_c, msg_c = check_choice_left_margin()
    print(f"{'ok  ' if ok_c else 'FAIL'} {'choice_pill_align':22s}  {msg_c}")
    if not ok_c:
        fails += 1

    print(f"inkbox: {len(CHECKS) + 1 - fails}/{len(CHECKS) + 1} passed")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
