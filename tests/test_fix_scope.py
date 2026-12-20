"""tools/batches.py merge: a review fix to one line spreads only to copies of the same exchange, never to the same
JP line answering something else (phase 6 review: fixing Chapter07/40 `オレが…` overwrote the promise in Chapter07/02)."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import batches  # noqa: E402


def scene(path, before, line_en, after):
    es = [
        {"id": f"{path}:0001", "jp": before, "box": "dialogue", "speaker": "西村アクジ", "en": "x"},
        {"id": f"{path}:0002", "jp": "オレが…", "box": "dialogue", "speaker": "", "en": line_en},
        {"id": f"{path}:0003", "jp": after, "box": "dialogue", "speaker": "西村アクジ", "en": "y"},
    ]
    return [(e["id"], e, c) for e, c in zip(es, batches.exchanges(es))]


def test_fix_leaves_other_exchange():
    scorch = scene("Chapter07/40/01_3_006", "たしか…", "I'll...", "マリアが…")
    branch = scene("Chapter07/40/01_3_007", "たしか…", "I'll...", "マリアが…")  # same exchange, another branch
    promise = scene("Chapter07/02/01_0_000", "まほたち…", "I'll...", "頑張ろうぜ")  # same line, other exchange
    out = batches.copies(scorch + branch + promise, {"Chapter07/40/01_3_006:0002": "It was me..."})
    assert out.get("Chapter07/40/01_3_007:0002") == "It was me..."
    assert "Chapter07/02/01_0_000:0002" not in out


def test_empty_copies_still_filled():
    """Translation merges: split batched one copy of a repeated line, merge gives its English to every empty copy."""
    first = scene("Chapter07/40/01_3_006", "たしか…", "", "マリアが…")
    other = scene("Chapter07/02/01_0_000", "まほたち…", "", "頑張ろうぜ")
    out = batches.copies(first + other, {"Chapter07/40/01_3_006:0002": "It was me..."})
    assert out.get("Chapter07/02/01_0_000:0002") == "It was me..."


def test_copy_with_own_english_kept():
    """A same-exchange copy that a reviewer already changed on its own keeps its English."""
    a = scene("Chapter07/40/01_3_006", "たしか…", "I'll...", "マリアが…")
    b = scene("Chapter07/40/01_3_007", "たしか…", "Me...", "マリアが…")
    out = batches.copies(a + b, {"Chapter07/40/01_3_006:0002": "It was me..."})
    assert "Chapter07/40/01_3_007:0002" not in out
