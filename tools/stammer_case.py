"""Write a fix TSV that capitalises the word after a capital stammer ("P-please" -> "P-Please"), the brief's style.

    python -X utf8 tools/stammer_case.py work/review/stammer.fix.tsv
then `batches.py fix work/review/stammer.fix.tsv`.
"""
import re
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent))
import batches as B  # noqa: E402

STAMMER = re.compile(r"\b([A-Z])-((?:[A-Za-z]-)*)([a-z])")


def fix(en):
    def rep(m):
        if m.group(1).lower() != m.group(3):
            return m.group(0)
        return f"{m.group(1)}-{m.group(2)}{m.group(3).upper()}"
    return STAMMER.sub(rep, en)


def main(out):
    rows = []
    for key, e in B.index().items():
        en = e.get("en") or ""
        new = fix(en)
        if new != en:
            rows.append(f"{key}\t{new.replace('{br}', ' ')}")
    Path(out).write_text("".join(r + "\n" for r in rows), encoding="utf-8", newline="\n")
    print(f"{out}: {len(rows)} rows")


if __name__ == "__main__":
    main(sys.argv[1])
