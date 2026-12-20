"""Draft a fix TSV from a reviewer report's Critical and Important items (docs/reviewer-brief.md format).

    python -X utf8 tools/review_fixes.py work/review/rNNN.report.md [--out work/review/rNNN.fix.tsv]

Each item line looks like "- `id` - JP (context) - problem - `suggested English`": the first backticked span is the
id, the last one the suggestion. Items with no suggestion are listed on stderr for a hand fix. Read the draft before
applying it with `batches.py fix FILE --since work/review/rNNN.txt`.
"""
import re
import sys
from pathlib import Path

ITEM = re.compile(r"^\s*[-*]\s+`([^`]+)`(.*)$")
SPAN = re.compile(r"`([^`]*)`")
PLAIN = re.compile(r"^\s*(?:[-*]\s+)?((?:Logue/)?[A-Za-z0-9_]+/[^\s:]+(?::[0-9A-Fa-f]+)+)\s+-\s+(.*)$")


def items(text):
    section = None
    for line in text.splitlines():
        head = line.strip().lower()
        if head.startswith("#"):
            section = "critical" if "critical" in head else "important" if "important" in head else None
            continue
        if section is None:
            continue
        m = ITEM.match(line)
        if m:
            rest = SPAN.findall(m.group(2))
            yield section, m.group(1).strip(), (rest[-1] if rest else None), line.strip()
            continue
        # unquoted form: "- id - JP - problem - suggestion" (codex; suggestion may still be in backticks)
        m = PLAIN.match(line)
        if m:
            parts = m.group(2).split(" - ")
            fix = parts[-1].strip() if len(parts) >= 3 else None
            if fix and len(fix) >= 2 and fix.startswith("`") and fix.endswith("`") and "`" not in fix[1:-1]:
                fix = fix[1:-1]
            yield section, m.group(1), fix, line.strip()


def main(argv):
    report = Path(argv[0])
    out = Path(argv[argv.index("--out") + 1]) if "--out" in argv else None
    rows = []
    for section, key, fix, line in items(report.read_text(encoding="utf-8")):
        if fix and "\t" not in fix and ":" in key:
            rows.append(f"{key}\t{fix}")
        else:
            print(f"NO FIX [{section}] {line[:200]}", file=sys.stderr)
    text = "".join(r + "\n" for r in rows)
    if out:
        out.write_text(text, encoding="utf-8", newline="\n")
        print(f"{out}: {len(rows)} rows")
    else:
        sys.stdout.write(text)


if __name__ == "__main__":
    main(sys.argv[1:])
