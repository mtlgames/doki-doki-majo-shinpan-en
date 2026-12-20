"""Per-batch progress: output present, merged into script/, review report present.

    python -X utf8 tools/batch_status.py            one line per batch with a state
    python -X utf8 tools/batch_status.py --todo     only batches still lacking output or merge
"""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent))
import batches as B  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent


def main(argv):
    todo = "--todo" in argv
    idx = B.index()
    reviewed = {p.stem[1:] for p in (ROOT / "work/review").glob("r[0-9][0-9][0-9].report.md")}
    for path in B.existing():
        name = path.stem
        ids = [r[0] for r in B.read_tsv(path)]
        out = B.read_out(name)
        have = sum(1 for i in ids if idx.get(i) and (idx[i].get("en") or "").strip())
        state = "no-output"
        if out:
            state = "merged" if have == len(ids) else f"output ({have}/{len(ids)} in script)"
        elif have == len(ids):
            state = "merged(no out file)"
        if todo and state.startswith("merged"):
            continue
        print(f"{name}\t{len(ids)}\t{state}")
    print(f"review reports: {len(reviewed)}", file=sys.stderr)


if __name__ == "__main__":
    main(sys.argv[1:])
