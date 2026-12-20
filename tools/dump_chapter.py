"""Plain reading dump of script JSON for synopsis and review work: one line per entry, `id | speaker | JP | EN`.

    python -X utf8 tools/dump_chapter.py GLOB [GLOB ..] --out FILE

GLOBs are under script/ (e.g. "Logue/Chapter01/**/*.json" "Chapter01/**/*.json"), in the order given.
"""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("globs", nargs="+")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    rows = []
    for g in a.globs:
        for path in sorted((ROOT / "script").glob(g)):
            doc = json.loads(path.read_text(encoding="utf-8"))
            rows.append(f"## {path.relative_to(ROOT / 'script').as_posix()}")
            for e in doc["entries"]:
                text = e["jp"].replace("{br}", "")
                rows.append(f"{e['id'].rsplit(':', 1)[-1]} | {e.get('speaker', '')} | {text} | {e.get('en', '')}")
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(rows) + "\n", encoding="utf-8", newline="\n")
    print(f"{len(rows)} lines to {out}")


if __name__ == "__main__":
    main()
