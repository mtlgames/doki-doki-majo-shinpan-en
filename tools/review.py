"""Run one read-only review with this project's review agent (docs/decisions.md D8: antigravity:gemini-4-neon-high).

    python -X utf8 tools/review.py PROMPT.md --out REPORT.md [--spec antigravity:MODEL] [--timeout 1800]

The skill's review_agent.py knows claude/codex/opencode only; this drives the Antigravity CLI (`agy`) in plan mode
(read-only) from the repo root, so the reviewer can Read the files the prompt names. Keep the prompt short and point
it at files (brief, pairs file, terms): Windows caps a command line near 32k characters. Other specs are passed on
to the skill's review_agent.py. Exit 1 if the report is empty.
"""
import argparse
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
from skill import SKILL  # noqa: E402

DEFAULT = "antigravity:gemini-4-neon-high"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("prompt")
    ap.add_argument("--out", required=True)
    ap.add_argument("--spec", default=DEFAULT)
    ap.add_argument("--timeout", type=int, default=1800)
    a = ap.parse_args(argv)
    prompt = Path(a.prompt).read_text(encoding="utf-8")
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.unlink(missing_ok=True)
    agent, _, model = a.spec.partition(":")
    if agent != "antigravity":
        with open(a.prompt, encoding="utf-8") as f:
            return subprocess.call([sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts/review_agent.py"),
                                    a.spec, "--out", str(out)], stdin=f)
    if len(prompt) > 24000:
        sys.exit("prompt too long for one command line: put the material in a file and tell the reviewer to Read it")
    agy = shutil.which("agy") or sys.exit("agy (Antigravity CLI) not on PATH")
    cmd = [agy, "--model", model or "gemini-4-neon-high", "--mode", "plan", "--print-timeout", f"{a.timeout}s",
           f"-p={prompt}"]
    r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace",
                       timeout=a.timeout + 120)
    text = r.stdout.strip()
    out.write_text(text + "\n" if text else "", encoding="utf-8", newline="\n")
    if r.returncode or not text:
        print(f"review failed (exit {r.returncode}): {r.stderr.strip()[-800:]}", file=sys.stderr)
        return 1
    print(f"{len(text)} chars to {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
