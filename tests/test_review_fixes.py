"""tools/review_fixes.py: parse both backticked-id and plain-id report lines without leaking enclosing backticks."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import review_fixes  # noqa: E402

SAMPLE = """\
### Issues

#### Critical
- `Chapter01/00/01_0_000:0010` - JP - wrong meaning - `Corrected line.`

#### Important
Chapter05/13/02_0_000:02F1 - 「先輩たちも気をつけてください」 - plural lost - `Be careful, Senpai! Both of you!`
- Chapter06/37/01_3_001:000E - 「店の机」 - awkward - That desk comes with the shop.
Logue/Chapter00/00_0_100:0020 - JP - note without suggestion

#### Minor
Chapter05/00/01_0_000:0030 - JP - style nit - `Should be ignored.`
"""


def test_mixed_format_parsing():
    got = [(sec, key, fix) for sec, key, fix, _ in review_fixes.items(SAMPLE)]
    assert got == [
        ("critical", "Chapter01/00/01_0_000:0010", "Corrected line."),
        ("important", "Chapter05/13/02_0_000:02F1", "Be careful, Senpai! Both of you!"),
        ("important", "Chapter06/37/01_3_001:000E", "That desk comes with the shop."),
        ("important", "Logue/Chapter00/00_0_100:0020", None),
    ]
