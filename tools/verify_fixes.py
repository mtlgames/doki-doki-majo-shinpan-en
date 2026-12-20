"""List fix rows (id<TAB>English) whose English is not what script/ now holds (re-wrap ignored).

    python -X utf8 tools/verify_fixes.py work/review/*.fix.tsv
"""
import re
import sys

import batches


def flat(s):
    return re.sub(r" *\{br\} *", " ", s).strip()


def main(files):
    idx = batches.index()
    bad = 0
    for f in files:
        for line in open(f, encoding="utf-8"):
            if "\t" not in line:
                continue
            k, en = line.rstrip("\n").split("\t", 1)
            cur = flat(idx[k].get("en", "")) if k in idx else "<no such id>"
            if cur != flat(en):
                bad += 1
                print(f"{f}: {k} | now: {cur[:100]} | fix: {en[:100]}")
    print(f"not applied: {bad}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
