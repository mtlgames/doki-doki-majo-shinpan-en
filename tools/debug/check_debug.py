"""Phase 2 check: regenerate all scene states + boot-check edited saves + verify string viewer.

Runs from any shell without "$(...)" expansion:
    python -X utf8 tools/debug/check_debug.py
"""
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.append(os.path.join(REPO, "tools"))
from skill import SCRIPTS  # noqa: E402

PY = [sys.executable, "-X", "utf8"]
ROM = os.path.join(REPO, "rom", "majo.nds")
SAV_ROUTE = "520 -;8 a;140 -;8 a;80 -;8 a;260 -"


def run(cmd):
    r = subprocess.run(cmd, cwd=REPO)
    if r.returncode != 0:
        sys.exit(r.returncode)


def ensure_saves():
    saves_dir = os.path.join(REPO, "work", "saves")
    os.makedirs(saves_dir, exist_ok=True)
    base = os.path.join(saves_dir, "base.dsv")
    if not os.path.exists(base):
        make_dir = os.path.join(REPO, "work", "qa", "make_save")
        run(PY + [
            os.path.join(SCRIPTS, "emu.py"), ROM,
            "--out", make_dir,
            "--script", os.path.join(HERE, "warp.lua"),
            "--var", "SCENE='save_confirm'",
            "--route-str", "380 -;8 a;240 -",
        ])
        shutil.copy(os.path.join(make_dir, "majo.dsv"), base)

    save_py = os.path.join(HERE, "save.py")
    cases = [
        ("case_ch1_day1.dsv", ["--slot", "0", "--chapter", "0", "--day", "0", "--time", "0",
                               "--playtime", "3661", "--items", "0,1,2,3", "--pandas", "10",
                               "--charalv-ch0", "--init-sys"]),
        ("case_ch4_mid.dsv",  ["--slot", "0", "--chapter", "3", "--day", "4", "--time", "1",
                               "--playtime", "45000", "--items", "0,1,2,3,4,5,6,7", "--pandas", "40",
                               "--charalv-ch0", "--unlock-all"]),
        ("case_ch8_max.dsv",  ["--slot", "0", "--chapter", "7", "--day", "98", "--time", "3",
                               "--playtime", "359999", "--items", "0,1,2,3,4,5,6,7,8,9,10,11", "--pandas", "100",
                               "--charalv-ch0", "--unlock-all", "--copy-clear-slot2"]),
    ]
    for name, flags in cases:
        run(PY + [save_py, "edit", base, "-o", os.path.join(saves_dir, name)] + flags)


def main():
    ensure_saves()
    # 1. Regenerate all scene states + boot-check all edited save cases
    run(PY + [
        os.path.join(SCRIPTS, "scene_states.py"), "regen",
        os.path.join(HERE, "scenes.tsv"),
        "--rom", ROM,
        "--warp", os.path.join(HERE, "warp.lua"),
        "--out", os.path.join(REPO, "work", "states"),
        "--jobs", "6",
        "--sav-cases", os.path.join(REPO, "work", "saves", "case_*.dsv"),
        "--sav-route", SAV_ROUTE,
        "--sav-flag", "0x021D0A50=0x05",
    ])
    # 2. Verify in-game string viewer renders and logs arbitrary script strings
    run(PY + [
        os.path.join(HERE, "strview.py"),
        "--rom", ROM,
        "--out", os.path.join(REPO, "work", "qa", "strview_check"),
        "--script-file", "_Data/Script/Chapter00/00/01_0_000.dat",
        "--limit", "9",
        "--sheet",
    ])
    print("Phase 2 check ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
