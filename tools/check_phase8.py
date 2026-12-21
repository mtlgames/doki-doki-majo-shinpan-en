"""Phase 8 done-when gate, as one command:
  1. Smoke passes on build/majo_en.nds (emu.py --smoke).
  2. Visual-QA manifest & verdicts pass (qa_gate.py check work/qa/manifest.tsv work/qa/verdicts)
     on build/majo_en.nds's current hash (covering all modes, zoomed dialogue/name/choice crops,
     every graphics-text group in docs/re/graphics.md, and all 4 stress-save menu tours).
  3. All 4 stress saves exist (work/saves/stress_*.dsv) and appear in work/qa/manifest.tsv.
  4. Centred UI boxes & choice alignment pass inkbox.py (tools/check_inkbox.py).
  5. Text coverage exits 0 (textcover.py work/qa/cover build/strings.tsv --waive docs/text_unshown.tsv).

Usage:
  python -X utf8 tools/check_phase8.py
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from skill import SCRIPTS  # noqa: E402

PY = [sys.executable, "-X", "utf8"]
STRESS_SAVES = ("stress_longest", "stress_max", "stress_zero_one", "stress_corrupt")


def main() -> int:
    rom = ROOT / "build" / "majo_en.nds"
    manifest = ROOT / "work" / "qa" / "manifest.tsv"
    if not rom.exists():
        print(f"FAIL: missing {rom}")
        return 1
    if not manifest.exists():
        print(f"FAIL: missing {manifest}")
        return 1

    # Verify stress saves & their tour sheets in manifest
    m_text = manifest.read_text(encoding="utf-8")
    for name in STRESS_SAVES:
        sav = ROOT / "work" / "saves" / f"{name}.dsv"
        if not sav.exists():
            print(f"FAIL: missing stress save {sav}")
            return 1
        if f"{name}/" not in m_text:
            print(f"FAIL: stress save tour {name} missing from {manifest}")
            return 1
    print(f"stress saves: {len(STRESS_SAVES)}/{len(STRESS_SAVES)} present & in manifest")

    steps = [
        ("smoke", PY + [str(Path(SCRIPTS) / "emu.py"), str(rom), "--out", "work/qa/smoke", "--route", "tools/routes/boot.txt", "--smoke"]),
        ("qa_gate", PY + [str(Path(SCRIPTS) / "qa_gate.py"), "check", "work/qa/manifest.tsv", "work/qa/verdicts"]),
        ("inkbox", PY + ["tools/check_inkbox.py"]),
        ("textcover", PY + [str(Path(SCRIPTS) / "textcover.py"), "work/qa/cover", "build/strings.tsv", "--waive", "docs/text_unshown.tsv"]),
    ]
    for label, cmd in steps:
        r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
        out = (r.stdout + r.stderr).strip().splitlines()
        summary = out[-1] if out else f"exit {r.returncode}"
        print(f"{label:10s}: exit {r.returncode}  {summary}")
        if r.returncode != 0:
            for line in out[-25:]:
                print("  " + line)
            return 1

    print("phase 8 ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
