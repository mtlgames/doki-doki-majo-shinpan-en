"""Turn review reports into fix rows and polish notes.

    python -X utf8 tools/review_fixes.py work/review/rNNN.report.md [..] --out work/review/rNNN.fix.tsv

Critical and Important issues (one line each: `id - JP gist - problem - suggested EN`) become id<TAB>English rows in
--out, for the controller to read and then apply with `batches.py fix FILE --since work/review/rNNN.txt`. Minor issues
are appended to docs/polish.md under the report's name (once per report). Prints the rows so they can be checked.
"""
import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ITEM = re.compile(r"^- `?([A-Za-z0-9_/]+:[0-9A-Fa-f]{4})`?\s*(?:[-,/].*)?$")


def issues(text):
    level, out = None, []
    for line in text.splitlines():
        m = re.match(r"^#{2,5}\s*(Critical|Important|Minor)", line)
        if m:
            level = m.group(1)
            continue
        if line.startswith("### "):
            level = None
        if level and line.startswith("- "):
            m = ITEM.match(line)
            if m:
                out.append((level, m.group(1), line))
    return out


def suggestion(line):
    """The last ' - ' segment, without backticks or quotes around it."""
    s = line.rsplit(" - ", 1)[-1].strip()
    if s.startswith("`") and s.endswith("`"):
        s = s[1:-1]
    elif len(s) > 1 and s[0] == s[-1] == '"':
        s = s[1:-1]
    return s


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("reports", nargs="+")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    rows, polish = [], []
    for rep in a.reports:
        p = Path(rep)
        found = issues(p.read_text(encoding="utf-8"))
        for level, ident, line in found:
            if level == "Minor":
                polish.append((p.stem, line))
            else:
                rows.append((ident, suggestion(line)))
    Path(a.out).write_text("".join(f"{i}\t{e}\n" for i, e in rows), encoding="utf-8", newline="\n")
    pol = ROOT / "docs/polish.md"
    old = pol.read_text(encoding="utf-8") if pol.exists() else "# Polish notes (Minor review issues, one pass later)\n"
    for stem in dict.fromkeys(s for s, _ in polish):
        if f"## {stem}\n" in old:
            continue
        old += f"\n## {stem}\n" + "".join(line + "\n" for s, line in polish if s == stem)
    pol.write_text(old, encoding="utf-8", newline="\n")
    for i, e in rows:
        print(f"{i}\t{e}")
    print(f"{len(rows)} fix rows, {len(polish)} minor", file=sys.stderr)


if __name__ == "__main__":
    main()
