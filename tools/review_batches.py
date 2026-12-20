"""Per-batch translation review through the project's review agent (docs/reviewer-brief.md, tools/review.py).

    python -X utf8 tools/review_batches.py bNNN [bNNN ..] [--name NAME]

Writes the pairs file work/review/NAME.txt (batches.py pairs, with its .hashes for `fix --since`), a short prompt
pointing the reviewer at the brief, the pairs file and the chapter synopsis, and the report
work/review/NAME.report.md. NAME defaults to the first batch. Exit 1 if the review produced no report.
"""
import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REVIEW = ROOT / "work/review"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("batches", nargs="+")
    ap.add_argument("--name")
    ap.add_argument("--agent", default="codex:gpt-5.5:high",
                    help="review_agent.py spec (D8); antigravity:* goes through tools/review.py")
    a = ap.parse_args(argv)
    name = a.name or a.batches[0]
    REVIEW.mkdir(parents=True, exist_ok=True)
    pairs = REVIEW / f"{name}.txt"
    r = subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "tools/batches.py"), "pairs", *a.batches,
                        "--out", str(pairs.relative_to(ROOT))], cwd=ROOT)
    if r.returncode:
        return r.returncode
    first = (ROOT / f"work/tl/{a.batches[0]}.tsv").read_text(encoding="utf-8").split("\t", 1)[0]
    chapter = first.split("/")[1] if first.startswith("Logue/") else first.split("/")[0].split(":")[0]
    prompt = REVIEW / f"{name}.prompt.md"
    prompt.write_text(
        "Read docs/reviewer-brief.md in this workspace and follow it exactly. Read-only: do not edit or create files, "
        "never run shell or terminal commands; read files only with your file-viewing tool, in parts.\n\n"
        f"Pairs file: {pairs.relative_to(ROOT).as_posix()} (batches {' '.join(a.batches)}).\n"
        f"Chapter: {chapter} - read its section of docs/synopsis.md and the puns/terms part of "
        f"docs/notes/{chapter.lower().replace('chapter', 'chapter') if chapter.startswith('Chapter') else 'trials'}.md.\n"
        "Also glossary.md and docs/style-reference.md.\n"
        "Your final message is the report in the brief's format.\n", encoding="utf-8", newline="\n")
    report = REVIEW / f"{name}.report.md"
    if a.agent.startswith("antigravity"):
        return subprocess.call([sys.executable, "-X", "utf8", str(ROOT / "tools/review.py"), str(prompt),
                                "--out", str(report), "--timeout", "2400"], cwd=ROOT)
    sys.path.append(str(ROOT / "tools"))
    from skill import SKILL
    with prompt.open(encoding="utf-8") as stdin:
        return subprocess.call([sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts/review_agent.py"), a.agent,
                                "--out", str(report)], cwd=ROOT, stdin=stdin)


if __name__ == "__main__":
    sys.exit(main())
