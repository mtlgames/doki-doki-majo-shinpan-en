"""Show a fix TSV against the script: id, JP, current English, proposed English (rows already applied are skipped).

    python -X utf8 tools/fix_preview.py work/review/rNNN.fix.tsv [...]
"""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent))
import batches as B  # noqa: E402


def main(argv):
    idx = B.index()
    for f in argv:
        same = 0
        for row in B.read_tsv(Path(f)):
            e = idx.get(row[0])
            if e is None:
                print(f"{f}: unknown id {row[0]}")
                continue
            cur = (e.get("en") or "").replace("{br}", " ")
            if " ".join(cur.split()) == " ".join(row[1].replace("{br}", " ").split()):
                same += 1
                continue
            print(f"{row[0]}\n  JP  {e['jp']}\n  NOW {cur}\n  NEW {row[1]}")
        print(f"== {f}: {same} rows already applied")


if __name__ == "__main__":
    main(sys.argv[1:])
