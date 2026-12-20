"""check.py: the repo's one-command check (tests + text lint). The pre-commit hook runs it.

    python -X utf8 tools/check.py            # fast tests (ROM tests skip when rom/ is absent)
    python -X utf8 tools/check.py --slow     # also the slow tests (full rebuilds)

Runs pytest over tests/ (when it holds tests), then tools/lint.py and tools/batches.py check once they exist."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PY = [sys.executable, "-X", "utf8"]


def main():
    tests = ROOT / "tests"
    if tests.is_dir() and any(tests.glob("test_*.py")):
        args = PY + ["-m", "pytest", "-q", str(tests)]
        if "--slow" not in sys.argv:
            args += ["-m", "not slow"]
        rc = subprocess.call(args, cwd=ROOT)
        if rc:
            return rc
    for tool, extra in (("lint.py", []), ("batches.py", ["check"])):
        path = ROOT / "tools" / tool
        if path.exists() and (tool != "batches.py" or (ROOT / "work" / "tl").exists() or (ROOT / "script").exists()):
            rc = subprocess.call(PY + [str(path)] + extra, cwd=ROOT)
            if rc:
                return rc
    print("check ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
