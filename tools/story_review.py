"""Story pass for one chapter through the review agent (docs/story-reviewer-brief.md, D9), then its verdict.

    python -X utf8 tools/story_review.py 01_chapter_00 [--agent codex]

Reads work/qa/story/chapters/<name>.txt (regenerate with `batches.py chapters` + `qa_gate.py init` first), writes
the report work/qa/story/reports/<name>.report.md and records it with `qa_gate.py verdict` into
work/qa/story/verdicts/<name>.tsv (Minors to docs/polish.md). Exit 1 if no report.
"""
import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
from skill import SKILL  # noqa: E402

STORY = ROOT / "work/qa/story"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("chapter")
    ap.add_argument("--agent", default="codex")
    ap.add_argument("--round2", action="store_true", help="re-review after the first pass's fixes")
    a = ap.parse_args(argv)
    chapter = STORY / "chapters" / f"{a.chapter}.txt"
    if not chapter.exists():
        sys.exit(f"{chapter} missing")
    notes = a.chapter.split("_", 1)[1].replace("_final", "")
    notes = "trials" if "trial" in notes else notes.replace("_", "")
    reports = STORY / "reports"
    reports.mkdir(parents=True, exist_ok=True)
    prompt = (
        "Read docs/story-reviewer-brief.md in this workspace and follow it exactly. Read-only: do not edit or create "
        "files. Read big files in parts.\n\n"
        f"Chapter file: {chapter.relative_to(ROOT).as_posix()} (read ALL of it, to its `## END` line).\n"
        f"Chapter notes: docs/notes/{notes}.md. Also docs/synopsis.md (this chapter's section), "
        "docs/style-reference.md and glossary.md.\n"
        + ("This is a second pass: an earlier story pass's Critical/Important items were fixed. Judge the chapter as "
           "it stands; Critical/Important only for problems a player would notice (broken continuity, wrong "
           "meaning, a lost beat or joke), stylistic preferences as Minor.\n" if a.round2 else "")
        + "Your final message is the report in the brief's format.\n")
    (reports / f"{a.chapter}.prompt.md").write_text(prompt, encoding="utf-8", newline="\n")
    report = reports / f"{a.chapter}.report.md"
    r = subprocess.run([sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts/review_agent.py"), a.agent,
                        "--out", str(report)], cwd=ROOT, input=prompt.encode("utf-8"))
    if r.returncode or not report.exists() or not report.read_text(encoding="utf-8").strip():
        return 1
    return subprocess.call([sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts/qa_gate.py"), "verdict",
                            str(report), str(STORY / "verdicts" / f"{a.chapter}.tsv"), "--polish",
                            str(ROOT / "docs/polish.md")], cwd=ROOT)


if __name__ == "__main__":
    sys.exit(main())
