#!/usr/bin/env bash
# Warp-shot a list of scenes (tools/debug/scenes.tsv names) on one ROM, one emu.py run each, with a sheet.
#   bash tools/debug/warp_tour.sh ROM OUTDIR scene [scene ...]
# Copy the ROM first if a build may run meanwhile. Prints "<scene> <exit>" per scene; logs in OUTDIR/<scene>.log.
cd "$(dirname "$0")/../.." || exit 1
rom=$1; out=$2; shift 2
S="$(python tools/skill.py)"
mkdir -p "$out"
for sc in "$@"; do
  python -X utf8 "$S/scripts/emu.py" "$rom" --out "$out/$sc" --script tools/debug/warp.lua --var "SCENE='$sc'" \
    --frames 900 --sheet > "$out/$sc.log" 2>&1
  echo "$sc $?"
done
