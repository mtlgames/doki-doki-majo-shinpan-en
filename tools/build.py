"""build.py: build build/majo_en.nds from rom/majo.nds.

Checks the dump against rom.sha1 first, then unpacks and repacks the NitroFS ROM through ndsrom.save()
(ndspy's save() is not byte-exact). With no edits yet this is the identity build (Phase 3).

    python -X utf8 tools/build.py [--out PATH]
"""
import argparse
import sys
from pathlib import Path

import ndspy.rom

from check_rom import check
import ndsrom

ROOT = Path(__file__).resolve().parents[1]
ORIG = ROOT / "rom" / "majo.nds"
OUT = ROOT / "build" / "majo_en.nds"


def build(out=OUT):
    check()
    orig = ORIG.read_bytes()
    rom = ndspy.rom.NintendoDSRom(orig)
    # Edits (font, scripts, graphics, ARM9 hooks) are applied to `rom` here in later phases.
    data = ndsrom.save(rom, orig)
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(data)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, default=OUT, help="output ROM path (default build/majo_en.nds)")
    a = ap.parse_args(argv)
    out = build(a.out)
    try:
        shown = out.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        shown = str(out)
    print(f"built {shown} ({out.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
