"""Block until a file matching one of the globs appears or changes size, or the timeout passes (for a controller
waiting on background agents without a sleep loop of its own).

    python tools/wait_change.py --timeout 540 "work/tl/b*.out.tsv" "work/review/*.report.md"
Prints the changed paths; exit 0 on change, 1 on timeout.
"""
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def snap(globs):
    return {p: p.stat().st_size for g in globs for p in ROOT.glob(g)}


def main(argv):
    timeout = 540
    if "--timeout" in argv:
        i = argv.index("--timeout")
        timeout = int(argv[i + 1])
        argv = argv[:i] + argv[i + 2:]
    before = snap(argv)
    end = time.time() + timeout
    while time.time() < end:
        time.sleep(15)
        now = snap(argv)
        changed = [p for p in now if before.get(p) != now[p]]
        if changed:
            time.sleep(20)  # let the writer finish
            for p in changed:
                print(p.relative_to(ROOT).as_posix())
            return 0
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
