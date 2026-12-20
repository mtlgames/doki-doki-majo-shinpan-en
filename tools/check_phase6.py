"""Phase 6 done-when, as one command: every JP line has English and passes check (`batches.py lint`), the story
manifest covers the current chapter files, and every chapter has a current story-pass ok/fixed
(`qa_gate.py check work/qa/story/manifest.tsv work/qa/story/verdicts`).

    python -X utf8 tools/check_phase6.py
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
from skill import SKILL  # noqa: E402

PY = [sys.executable, "-X", "utf8"]


def main():
    steps = [
        [*PY, "tools/batches.py", "lint"],
        [*PY, "tools/batches.py", "chapters"],
        [*PY, str(Path(SKILL) / "scripts/qa_gate.py"), "check", "work/qa/story/manifest.tsv", "work/qa/story/verdicts"],
    ]
    for cmd in steps:
        r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
        tail = (r.stdout + r.stderr).strip().splitlines()[-3:]
        print(f"{' '.join(cmd[2:4])}: exit {r.returncode}" + ("" if r.returncode == 0 else "\n  " + "\n  ".join(tail)))
        if r.returncode:
            return 1
    # chapters rewrote the chapter files from script/: qa_gate check fails on any file whose hash moved since init
    print("phase 6 ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
