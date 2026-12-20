"""Phase 3 identity build: unpack and repack rom/majo.nds with no edits is byte-identical to the original."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import build as builder  # noqa: E402


def test_identity_rebuild(tmp_path):
    orig_path = ROOT / "rom" / "majo.nds"
    if not orig_path.is_file():
        pytest.fail("rom/majo.nds missing: copy the dump before running the identity test")
    out = builder.build(tmp_path / "majo_en.nds", identity=True)
    orig = orig_path.read_bytes()
    new = out.read_bytes()
    assert len(new) == len(orig), f"sizes differ: {len(new):#x} vs {len(orig):#x}"
    if new != orig:
        diffs = [c for c in range(0, len(orig), 0x1000) if new[c:c + 0x1000] != orig[c:c + 0x1000]]
        first = ", ".join(hex(c) for c in diffs[:8])
        pytest.fail(f"{len(diffs)} differing 4 KiB blocks, first at {first}")
