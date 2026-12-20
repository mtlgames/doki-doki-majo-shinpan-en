"""Apply one batch review: draft rNNN.fix.tsv from the report, drop rows that fail `batches.py check` (listed for a
hand fix), then `batches.py fix --since` the pairs file.

    python -X utf8 tools/apply_review.py r101 [r105 ...]
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REVIEW = ROOT / "work/review"
PY = [sys.executable, "-X", "utf8"]


def run(*args):
    return subprocess.run([*PY, *args], cwd=ROOT, capture_output=True, text=True, encoding="utf-8")


def main(names):
    for name in names:
        since = []
        if name.endswith(".report.md"):  # a story-pass report: no pairs file to compare against
            report = Path(name)
            fix = report.with_name(report.name.replace(".report.md", ".fix.tsv"))
            name = report.name.replace(".report.md", "")
        else:
            report, fix = REVIEW / f"{name}.report.md", REVIEW / f"{name}.fix.tsv"
            since = ["--since", str(REVIEW / f"{name}.txt")]
        if not report.exists() or not report.read_text(encoding="utf-8").strip():
            print(f"{name}: no report")
            continue
        r = run("tools/review_fixes.py", str(report), "--out", str(fix))
        if r.stderr.strip():
            print(r.stderr.strip())
        dry = run("tools/batches.py", "fix", str(fix), "--dry")
        bad = {line.strip().split(":", 2)[0] + ":" + line.strip().split(":", 2)[1]
               for line in dry.stdout.splitlines() if line.startswith("  ") and line.count(":") >= 2}
        if bad:
            rows = [l for l in fix.read_text(encoding="utf-8").splitlines() if l.split("\t")[0] not in bad]
            fix.write_text("".join(r + "\n" for r in rows), encoding="utf-8", newline="\n")
            print(f"{name}: dropped {len(bad)} rows failing check: {' '.join(sorted(bad))}")
        out = run("tools/batches.py", "fix", str(fix), *since)
        print(f"{name}: " + " | ".join(l for l in out.stdout.splitlines() if l.startswith("merged") or "skipped" in l))


if __name__ == "__main__":
    main(sys.argv[1:])
