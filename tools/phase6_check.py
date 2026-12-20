"""Phase 6 (Translate) done-when, as one command (docs/status.json):

    python -X utf8 tools/phase6_check.py

1. `batches.py lint`: every Japanese line has English (or a script/keep_jp.txt reason), every check passes.
2. Reviewer pass: every batch in work/tl/ is listed in docs/review-ledger.tsv with status approved or fixed (no
   open Critical/Important).
3. Story pass: `qa_gate.py check work/qa/story/manifest.tsv work/qa/story/verdicts` (every chapter ok/fixed, current).
4. Graphics: every group in GROUPS has gfx/<group>.tsv rows, and every row imports cleanly (gfx.apply_all).
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from skill import SKILL  # noqa: E402

GROUPS = ["title", "prologue", "chapter_titles", "hud_menus", "area_maps", "room_banners", "search", "trial_select",
          "boss_vs", "boss_cards", "boss_plates", "boss_tutorial", "misc_menus", "event_props"]


def run(cmd):
    r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.returncode, (r.stdout + r.stderr).strip()


def main():
    bad = []
    code, out = run([sys.executable, "-X", "utf8", "tools/batches.py", "lint"])
    if code:
        bad.append("lint: " + "\n  ".join(out.splitlines()[:12]))
    batches = sorted(p.stem for p in (ROOT / "work/tl").glob("b[0-9][0-9][0-9].tsv"))
    ledger = ROOT / "docs/review-ledger.tsv"
    done = set()
    if ledger.exists():
        for line in ledger.read_text(encoding="utf-8").splitlines():
            cells = line.split("\t")
            if len(cells) >= 3 and cells[2] in ("approved", "fixed"):
                done |= set(cells[0].split())
    if missing := [b for b in batches if b not in done]:
        bad.append(f"review: {len(missing)} batches without an approved/fixed review: {missing[:10]}")
    code, out = run([sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts/qa_gate.py"), "check",
                     "work/qa/story/manifest.tsv", "work/qa/story/verdicts"])
    if code:
        bad.append("story pass: " + "\n  ".join(out.splitlines()[-8:]))
    if missing := [g for g in GROUPS if not (ROOT / f"gfx/{g}.tsv").exists()]:
        bad.append(f"graphics: groups without gfx/<group>.tsv: {missing}")
    try:
        import gfx
        n, assets = gfx.apply_all(gfx.rom(), check=True)
    except Exception as e:  # noqa: BLE001 - report any import failure as a gate failure
        bad.append(f"graphics: {e}")
    for b in bad:
        print("FAIL " + b)
    print("phase 6: " + ("ok" if not bad else f"{len(bad)} failing"))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
