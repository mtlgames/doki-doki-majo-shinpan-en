"""Phase 8 Emulator QA Tour for Doki Doki Majo Shinpan! (NDS).

Runs cold-boot emulator tours in parallel via $SKILL/scripts/pool.py (desmume-headless),
building readable contact sheets (menus full frames at --div 1, dialogue/choices/items/names
as zoomed --zoom 2 box crops) for every game mode, flow screen, graphics group, stress save,
and widest/edge-case text stress sets.

Usage:
  python -X utf8 tools/tour.py                              # EN tour -> work/qa/tour
  python -X utf8 tools/tour.py --jp                         # JP ref tour -> work/qa/tour_jp
  python -X utf8 tools/tour.py title_menus ch6_title        # re-tour specific scenes
  python -X utf8 tools/tour.py --list                       # list all tour scene names
"""
from __future__ import annotations

import argparse
import hashlib
import os
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from skill import SCRIPTS  # noqa: E402

sys.path.append(str(SCRIPTS))
import pool  # noqa: E402
import extract  # noqa: E402
import font  # noqa: E402

PY = [sys.executable, "-X", "utf8"]
EMU = str(Path(SCRIPTS) / "emu.py")
SHEET = str(Path(SCRIPTS) / "sheet.py")
WARP = str(ROOT / "tools" / "debug" / "warp.lua")
MSGVIEW = str(ROOT / "tools" / "debug" / "msgview.lua")
CHOICEVIEW = str(ROOT / "tools" / "debug" / "choiceview.lua")

# Crop boxes (NDS dual screen 256x384: top 0..191, bottom 192..383)
CROP_DLG = "0,296,256,88"       # ADV / Logue dialogue box + nameplate
CROP_TRIAL_DLG = "0,136,256,56" # Trial top-screen 2-line dialogue strip
CROP_CHOICE = "0,206,256,178"   # Choice pills + dialogue box
CROP_BOT = "0,192,256,192"      # Full bottom screen (menus/items/save/load)
CROP_TOP = "0,0,256,192"        # Full top screen (banners/cards/hints/DayInfo)


def _file_sha1(path: Path) -> str:
    h = hashlib.sha1()
    with path.open("rb") as f:
        for blk in iter(lambda: f.read(1 << 20), b""):
            h.update(blk)
    return h.hexdigest()


def _dedupe_frames(pngs: list[Path], max_frames: int = 8) -> list[Path]:
    """Keep visually distinct, non-blank frames (up to max_frames evenly sampled)."""
    uniq: list[Path] = []
    prev_sig: bytes | None = None
    for p in pngs:
        try:
            with Image.open(p) as im:
                rgb = im.convert("RGB")
                extrema = rgb.getextrema()
                if all(hi - lo < 8 for lo, hi in extrema):
                    continue  # flat/black fade frame
                sig = rgb.resize((64, 96)).tobytes()
        except Exception:
            continue
        if prev_sig is not None and sig == prev_sig:
            continue
        prev_sig = sig
        uniq.append(p)
    if not uniq and pngs:
        uniq = [pngs[-1]]
    if len(uniq) <= max_frames:
        return uniq
    if max_frames <= 1:
        return [uniq[-1]]
    # Evenly sample including first and last
    idxs = [round(i * (len(uniq) - 1) / (max_frames - 1)) for i in range(max_frames)]
    seen: set[int] = set()
    return [uniq[i] for i in idxs if not (i in seen or seen.add(i))]


def _make_sheet(
    shots: list[Path],
    out_png: Path,
    *,
    crop: str | None = None,
    zoom: int = 1,
    cols: int = 4,
    div: int = 1,
) -> None:
    cmd = PY + [SHEET, *[str(p) for p in shots], "--cols", str(cols), "--div", str(div), "--out", str(out_png)]
    if crop:
        cmd += ["--crop", crop]
    if zoom > 1:
        cmd += ["--zoom", str(zoom)]
    r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"sheet.py failed for {out_png}: {r.stdout}{r.stderr}")


def _run_emu(
    rom: Path,
    out_dir: Path,
    *,
    scene: str | None = None,
    script: str | None = WARP,
    extra_vars: list[str] | None = None,
    route_str: str | None = None,
    frames: int = 600,
    shot_every: int = 0,
    sav: Path | None = None,
    timeout: int = 180,
) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    cmd = PY + [EMU, str(rom), "--out", str(out_dir), "--frames", str(frames), "--stall", "120"]
    if script:
        cmd += ["--script", script]
    if scene:
        cmd += ["--var", f"SCENE='{scene}'"]
    for v in extra_vars or []:
        cmd += ["--var", v]
    if route_str:
        cmd += ["--route-str", route_str]
    if shot_every:
        cmd += ["--shot-every", str(shot_every)]
    if sav:
        cmd += ["--sav", str(sav)]
    rc = pool.run_cmd(cmd, out_dir / "emu.log", timeout=timeout)
    if rc != 0:
        raise RuntimeError(f"emu failed ({rc}): {out_dir / 'emu.log'}")
    shots = sorted(p for p in out_dir.glob("f*.png"))
    final = out_dir / "final.png"
    if not shots and final.exists():
        shots = [final]
    return shots


# ---------------------------------------------------------------- Scene definitions

def _tour_warp_multi(
    rom: Path,
    out_dir: Path,
    sub_specs: list[dict],
    *,
    crop: str | None = None,
    zoom: int = 1,
    cols: int = 4,
    max_per_sub: int = 4,
    extra_crop_sheet: tuple[str, str, int, int] | None = None,
) -> None:
    """Run one or more cold-boot sub-warps and assemble a clean contact sheet."""
    picked: list[Path] = []
    for idx, sp in enumerate(sub_specs):
        sub_dir = out_dir / f"s{idx:02d}_{sp.get('tag', sp.get('scene', 'run'))}"
        if sub_dir.exists():
            shutil.rmtree(sub_dir, ignore_errors=True)
        shots = _run_emu(
            rom,
            sub_dir,
            scene=sp.get("scene"),
            script=sp.get("script", WARP),
            extra_vars=sp.get("vars"),
            route_str=sp.get("route"),
            frames=sp.get("frames", 600),
            shot_every=sp.get("shot_every", 0),
            sav=sp.get("sav"),
        )
        # Drop early boot/logo frames before warp settles
        min_frame = sp.get("min_frame", 240)
        filtered = []
        for p in shots:
            if p.stem.startswith("f") and p.stem[1:].isdigit():
                if int(p.stem[1:]) >= min_frame:
                    filtered.append(p)
            else:
                filtered.append(p)
        if not filtered:
            filtered = shots[-1:]
        picked.extend(_dedupe_frames(filtered, max_frames=sp.get("max_frames", max_per_sub)))

    if not picked:
        raise RuntimeError(f"no frames captured in {out_dir}")
    # Clean any stale sheets from an older tour layout before writing fresh ones
    for old_sh in out_dir.glob("*sheet*.png"):
        old_sh.unlink(missing_ok=True)
    if extra_crop_sheet and not crop:
        # Caller requested only zoomed crop sheet(s) — skip unreadable tiny dual-screen sheet
        if isinstance(extra_crop_sheet, list):
            for fname, ecrop, ezoom, ecols in extra_crop_sheet:
                _make_sheet(picked, out_dir / fname, crop=ecrop, zoom=ezoom, cols=min(ecols, len(picked)), div=1)
        else:
            fname, ecrop, ezoom, ecols = extra_crop_sheet
            _make_sheet(picked, out_dir / fname, crop=ecrop, zoom=ezoom, cols=min(ecols, len(picked)), div=1)
        return
    eff_cols = min(cols, len(picked))
    eff_zoom = zoom if zoom > 1 else (2 if eff_cols <= 2 and not crop else 1)
    _make_sheet(picked, out_dir / "sheet.png", crop=crop, zoom=eff_zoom, cols=eff_cols, div=1)
    if extra_crop_sheet:
        items = extra_crop_sheet if isinstance(extra_crop_sheet, list) else [extra_crop_sheet]
        for fname, ecrop, ezoom, ecols in items:
            _make_sheet(picked, out_dir / fname, crop=ecrop, zoom=ezoom, cols=min(ecols, len(picked)), div=1)


def _tour_strview_widest_dlg(rom: Path, out_dir: Path, is_jp: bool) -> None:
    """Render top widest ADV dialogue lines + translator UNSURE/special lines via msgview.lua."""
    docs = extract.load_docs()
    w = font.ascii_widths()

    def px_width(s: str) -> int:
        import re
        s = re.sub(r"\{icon\d\}", "  ", s)
        s = re.sub(r"\{[^}]+\}", "", s)
        return sum(w[ord(c) - 32] if 32 <= ord(c) < 128 else 12 for c in s)

    special_ids = [
        "Chapter01/00/10_2_001:00CD",      # 3x39 dots
        "Chapter08/04/00_0_001:0917",      # {icon2} dash
        "Logue/Chapter00/10_0_000:0722",   # space-indented notice
        "Chapter00/00/09_3_000:1079",      # space-indented tutorial heading
        "Chapter00/00/09_3_000:13E4",      # space-indented Character Switch
    ]
    by_id: dict[str, tuple[dict, str]] = {}
    adv_ranked: list[tuple[int, str, dict]] = []
    time_cards: list[tuple[str, dict]] = []
    for rel, doc in sorted(docs.items()):
        if doc["kind"] not in ("script",):
            continue
        for e in doc["entries"]:
            if e["box"] != "dialogue":
                continue
            by_id[e["id"]] = (e, rel)
            en = e.get("en", "")
            if "Minutes Later" in en or "Hours Later" in en:
                if len(time_cards) < 3:
                    time_cards.append((e["id"], e))
            lines = en.split("{br}")
            mw = max((px_width(ln) for ln in lines), default=0)
            adv_ranked.append((mw, e["id"], e))

    chosen: list[dict] = []
    seen: set[str] = set()
    for sid in special_ids:
        if sid in by_id and sid not in seen:
            chosen.append(by_id[sid][0])
            seen.add(sid)
    for sid, e in time_cards:
        if sid not in seen:
            chosen.append(e)
            seen.add(sid)
    for _mw, sid, e in sorted(adv_ranked, reverse=True):
        if sid not in seen:
            chosen.append(e)
            seen.add(sid)
        if len(chosen) >= 16:
            break

    tbl = extract.table_for("script")
    out_dir.mkdir(parents=True, exist_ok=True)
    block = out_dir / "block.tsv"
    lines = []
    for idx, e in enumerate(chosen, 1):
        txt = e["jp"] if is_jp else e["en"]
        raw = tbl.encode(txt)
        spk = e.get("speaker_id", 0)
        lines.append(f"{idx:06X}\t{spk}\t{raw.hex()}\n")
    block.write_text("".join(lines), encoding="utf-8", newline="\n")

    sub = out_dir / "run"
    if sub.exists():
        shutil.rmtree(sub, ignore_errors=True)
    _run_emu(
        rom,
        sub,
        script=MSGVIEW,
        extra_vars=[f"BLOCK=[[{block.resolve().as_posix()}]]", "SETTLE=3", "SHOTS_ON=1"],
        frames=700 + 6 * len(chosen),
    )
    shots = sorted(sub.glob("s*.png"))
    _make_sheet(shots[:8], out_dir / "sheet_1.png", crop=CROP_DLG, zoom=2, cols=2, div=1)
    if shots[8:]:
        _make_sheet(shots[8:16], out_dir / "sheet_2.png", crop=CROP_DLG, zoom=2, cols=2, div=1)


def _tour_strview_all_names(rom: Path, out_dir: Path, is_jp: bool) -> None:
    """Render all 66 CharaName.dat speaker nameplates in-game via msgview.lua."""
    docs = extract.load_docs()
    names = docs["Talk/CharaName.json"]["entries"]
    tbl = extract.table_for("script")
    out_dir.mkdir(parents=True, exist_ok=True)
    block = out_dir / "block.tsv"
    lines = []
    for idx, e in enumerate(names, 1):
        label = e["jp"] if is_jp else e["en"]
        sample = f"Speaker #{idx:02d}: {label}" if not is_jp else e["jp"]
        raw = tbl.encode(sample[:120])
        lines.append(f"{idx:06X}\t{idx}\t{raw.hex()}\n")
    block.write_text("".join(lines), encoding="utf-8", newline="\n")

    sub = out_dir / "run"
    if sub.exists():
        shutil.rmtree(sub, ignore_errors=True)
    _run_emu(
        rom,
        sub,
        script=MSGVIEW,
        extra_vars=[f"BLOCK=[[{block.resolve().as_posix()}]]", "SETTLE=3", "SHOTS_ON=1"],
        frames=700 + 6 * len(names),
    )
    shots = sorted(sub.glob("s*.png"))
    # 66 nameplates -> 4 crisp sheets of 18/18/18/12 tiles (cropped to nameplate+top of dlg at --zoom 2)
    chunk_sz = 18
    for ci in range(0, len(shots), chunk_sz):
        part = shots[ci : ci + chunk_sz]
        _make_sheet(part, out_dir / f"sheet_{ci // chunk_sz + 1}.png", crop="0,296,256,56", zoom=2, cols=3, div=1)


def _tour_strview_widest_choices(rom: Path, out_dir: Path, is_jp: bool) -> None:
    """Render top 15 widest CScriptChoice strings in the real choice pills via choiceview.lua."""
    docs = extract.load_docs()
    w = font.ascii_widths()

    def px_width(s: str) -> int:
        return sum(w[ord(c) - 32] if 32 <= ord(c) < 128 else 12 for c in s)

    ranked = []
    for _rel, doc in sorted(docs.items()):
        for e in doc["entries"]:
            if e["box"] == "choice":
                ranked.append((px_width(e["en"]), e["id"], e))
    chosen = []
    seen_en: set[str] = set()
    for _mw, _eid, e in sorted(ranked, reverse=True):
        if e["en"] not in seen_en:
            seen_en.add(e["en"])
            chosen.append(e)
        if len(chosen) >= 15:
            break

    tbl = extract.table_for("script")
    out_dir.mkdir(parents=True, exist_ok=True)
    block = out_dir / "block.tsv"
    lines = []
    for idx, e in enumerate(chosen, 1):
        txt = e["jp"] if is_jp else e["en"]
        lines.append(f"{idx:06X}\t{tbl.encode(txt).hex()}\n")
    block.write_text("".join(lines), encoding="utf-8", newline="\n")

    sub = out_dir / "run"
    if sub.exists():
        shutil.rmtree(sub, ignore_errors=True)
    _run_emu(
        rom,
        sub,
        script=CHOICEVIEW,
        extra_vars=[f"BLOCK=[[{block.resolve().as_posix()}]]", "SETTLE=3", "SHOTS_ON=1"],
        frames=900,
    )
    shots = sorted(sub.glob("c*.png"))
    _make_sheet(shots, out_dir / "sheet.png", crop="0,206,256,110", zoom=2, cols=2, div=1)


def _stress_menu_tour(rom: Path, out_dir: Path, sav_name: str, *, include_corrupt_only: bool = False) -> None:
    """Boot a stress save cold via --sav: Title -> Continue (already default!) -> Load -> Field -> Item -> Data."""
    sav = ROOT / "work" / "saves" / sav_name
    if not sav.exists():
        raise FileNotFoundError(f"missing stress save {sav}; run tools/make_stress_saves.py")
    if include_corrupt_only:
        # With a save present, Title defaults cursor to Continue! Just press A to open Load screen showing Slot 1 corrupted.
        route = "440 -;8 a;90 -"
        _tour_warp_multi(
            rom,
            out_dir,
            [{"tag": "load", "script": None, "sav": sav, "route": route, "frames": 600, "shot_every": 45, "min_frame": 400, "max_frames": 4}],
            crop=CROP_BOT,
            zoom=2,
            cols=2,
        )
        return

    # Full menu tour from cold boot with --sav (Continue is default when save exists!):
    # 1. Title screen -> A opens Load screen (3 slots: Chapter, Day, Time, Play Time, Clear Data ★, End)
    # 2. A -> A loads Slot 0 -> Field (DayInfo HUD: Day 1 / Day 10 / Day 99 + time badge)
    # 3. Tap MENU (244,180) -> right x2 -> A opens Item menu (showing item description!)
    # 4. B -> B -> right -> A opens Data modal (Reverse Pandas Caught!)
    route = (
        "440 -;"                            # Title screen (Continue highlighted)
        "8 a;80 -;"                         # Open Load screen (all 3 slots)
        "8 a;50 -;8 a;160 -;"               # Confirm Load Slot 0 -> Field (DayInfo!)
        "8 t244,180;50 -;"                  # Open Menu wheel (SAVE default)
        "8 right;35 -;8 right;35 -;8 a;60 -;"  # Move to ITEM -> open Item menu (description visible!)
        "8 b;45 -;"                         # Close Item menu -> back to Menu wheel
        "8 left;35 -;8 a;60 -"              # Move left from ITEM to DATA -> open Data modal!
    )
    _tour_warp_multi(
        rom,
        out_dir,
        [{"tag": sav_name.replace(".dsv", ""), "script": None, "sav": sav, "route": route, "frames": 1220, "shot_every": 55, "min_frame": 420, "max_frames": 8}],
        crop=CROP_BOT,
        zoom=2,
        cols=2,
    )


def build_scene_registry() -> dict[str, callable]:
    """Return ordered dict of scene_name -> runner(rom, out_dir, is_jp)."""
    reg: dict[str, callable] = {}

    # A. Title, Prologue, Ending, Credits, Game Over (all --zoom 2 --cols 2 for crisp legibility!)
    reg["title_menus"] = lambda r, d, j: _tour_warp_multi(
        r, d,
        [
            {"scene": "title", "frames": 480, "shot_every": 60, "min_frame": 420, "max_frames": 1},
            {"scene": "title_unlocked", "frames": 480, "shot_every": 60, "min_frame": 420, "max_frames": 1},
        ],
        crop=CROP_BOT, zoom=2, cols=2,
    )
    reg["prologue_cards"] = lambda r, d, j: _tour_warp_multi(
        r, d,
        [{"scene": "prologue", "frames": 1100, "shot_every": 70, "min_frame": 250, "max_frames": 6}],
        crop=CROP_BOT, zoom=2, cols=2,
    )
    reg["game_over_flow"] = lambda r, d, j: _tour_warp_multi(
        r, d,
        [{"scene": "game_over", "frames": 560, "shot_every": 35, "min_frame": 240, "max_frames": 6}],
        extra_crop_sheet=[("top_sheet.png", CROP_TOP, 2, 2), ("bot_sheet.png", CROP_BOT, 2, 2)],
    )
    reg["ending_flow"] = lambda r, d, j: _tour_warp_multi(
        r, d,
        [{"scene": "ending", "vars": ["FAST=1"], "route": "260 -;" + "8 a;40 -;" * 10, "frames": 760, "shot_every": 50, "min_frame": 280, "max_frames": 6}],
        extra_crop_sheet=("dlg_sheet.png", CROP_DLG, 2, 2),
    )
    reg["credits_flow"] = lambda r, d, j: _tour_warp_multi(
        r, d,
        [{"scene": "credits", "frames": 960, "shot_every": 110, "min_frame": 260, "max_frames": 6}],
        cols=3,
    )

    # B. All 8 Chapter Title Cards (grouped into 2 clean 4-card sheets for crisp zoomed comparison!)
    reg["chapter_titles_1_4"] = lambda r, d, j: _tour_warp_multi(
        r, d,
        [{"scene": f"ch{i}_title", "frames": 640, "shot_every": 40, "min_frame": 420, "max_frames": 1} for i in range(1, 5)],
        crop=CROP_TOP, zoom=2, cols=2,
    )
    reg["chapter_titles_5_8"] = lambda r, d, j: _tour_warp_multi(
        r, d,
        [{"scene": f"ch{i}_title", "frames": 640, "shot_every": 40, "min_frame": 420, "max_frames": 1} for i in range(5, 9)],
        crop=CROP_TOP, zoom=2, cols=2,
    )

    # C. DayInfo, Area Maps, Room Banners, Movement, School Floor, Data Modal
    reg["map_times"] = lambda r, d, j: _tour_warp_multi(
        r, d,
        [{"scene": s, "frames": 440, "shot_every": 60, "min_frame": 340, "max_frames": 1}
         for s in ("map_morning", "map_afternoon", "map_afterschool", "map_midnight")],
        crop=CROP_BOT, zoom=2, cols=2,
    )
    reg["area_maps_day"] = lambda r, d, j: _tour_warp_multi(
        r, d,
        [{"scene": f"area_0{i}", "frames": 420, "shot_every": 60, "min_frame": 330, "max_frames": 1} for i in range(6)],
        crop=CROP_TOP, zoom=2, cols=3,
    )
    reg["area_maps_night"] = lambda r, d, j: _tour_warp_multi(
        r, d,
        [{"scene": s, "frames": 420, "shot_every": 60, "min_frame": 330, "max_frames": 1} for s in ("area_night_00", "area_night_03")],
        crop=CROP_TOP, zoom=2, cols=2,
    )
    reg["move_campus_rooms"] = lambda r, d, j: _tour_warp_multi(
        r, d,
        [{"scene": "move_campus", "route": "320 -;" + "8 right;45 -;" * 6, "frames": 680, "shot_every": 45, "min_frame": 300, "max_frames": 6}],
        crop=CROP_TOP, zoom=2, cols=3,
    )
    reg["move_town_rooms"] = lambda r, d, j: _tour_warp_multi(
        r, d,
        [{"scene": "move_town", "route": "320 -;" + "8 right;45 -;" * 6, "frames": 680, "shot_every": 45, "min_frame": 300, "max_frames": 6}],
        crop=CROP_TOP, zoom=2, cols=3,
    )
    reg["school_move_rooms"] = lambda r, d, j: _tour_warp_multi(
        r, d,
        [{"scene": "school_move", "route": "320 -;" + "8 right;40 -;" * 3 + "8 up;40 -;" + "8 right;40 -;" * 3, "frames": 740, "shot_every": 45, "min_frame": 300, "max_frames": 6}],
        crop=CROP_TOP, zoom=2, cols=3,
    )
    reg["menu_data_ui"] = lambda r, d, j: _tour_warp_multi(
        r, d,
        [{"scene": "menu_data", "frames": 560, "shot_every": 60, "min_frame": 460, "max_frames": 2}],
        crop=CROP_BOT, zoom=2, cols=2,
    )

    # D. Dialogue, Choices, Backlog, Trials, Event Prop CGs, Boss Tutorial & Search (all --zoom 2!)
    reg["talk_ch1"] = lambda r, d, j: _tour_warp_multi(
        r, d,
        [{"scene": "talk_ch1", "vars": ["FAST=1"], "route": "260 -;" + "8 a;45 -;" * 6, "frames": 640, "shot_every": 45, "min_frame": 280, "max_frames": 6}],
        extra_crop_sheet=[("dlg_sheet.png", CROP_DLG, 2, 2), ("top_sheet.png", CROP_TOP, 2, 2)],
    )
    for sc in ("talk_ch4", "talk_ch8", "talk_extra"):
        reg[sc] = (lambda s: lambda r, d, j: _tour_warp_multi(
            r, d,
            [{"scene": s, "vars": ["FAST=1"], "route": "260 -;" + "8 a;45 -;" * 6, "frames": 640, "shot_every": 45, "min_frame": 280, "max_frames": 6}],
            extra_crop_sheet=("dlg_sheet.png", CROP_DLG, 2, 2),
        ))(sc)

    reg["talk_choice"] = lambda r, d, j: _tour_warp_multi(
        r, d,
        [{"scene": "talk_choice_raw", "vars": ["FAST=1"], "route": "260 -;" + "8 a;30 -;" * 6 + "80 -", "frames": 620, "shot_every": 35, "min_frame": 420, "max_frames": 4}],
        crop=CROP_CHOICE, zoom=2, cols=2,
    )
    reg["talk_backlog"] = lambda r, d, j: _tour_warp_multi(
        r, d,
        [{"scene": "talk_backlog", "vars": ["FAST=1"], "frames": 640, "shot_every": 50, "min_frame": 460, "max_frames": 4}],
        crop=CROP_BOT, zoom=2, cols=2,
    )

    for sc in ("trial_maho", "trial_maria", "trial_eve", "trial_noel"):
        reg[sc] = (lambda s: lambda r, d, j: _tour_warp_multi(
            r, d,
            [{"scene": s, "vars": ["FAST=1"], "route": "320 -;" + "8 a;45 -;" * 5 + "8 t220,175;60 -;", "frames": 740, "shot_every": 50, "min_frame": 300, "max_frames": 6}],
            extra_crop_sheet=("dlg_sheet.png", CROP_TRIAL_DLG, 2, 2),
        ))(sc)

    reg["event_yamada"] = lambda r, d, j: _tour_warp_multi(
        r, d,
        [{"scene": "event_yamada", "vars": ["FAST=1"], "route": "260 -;" + "8 a;35 -;" * 22, "frames": 1220, "shot_every": 55, "min_frame": 300, "max_frames": 6}],
        crop=CROP_BOT, zoom=2, cols=2,
    )
    reg["event_props_ch4"] = lambda r, d, j: _tour_warp_multi(
        r, d,
        [
            {"scene": "event_tabloid", "vars": ["FAST=1"], "route": "260 -;" + "8 a;35 -;" * 12, "frames": 820, "shot_every": 55, "min_frame": 300, "max_frames": 2},
            {"scene": "event_uma", "vars": ["FAST=1"], "route": "260 -;" + "8 a;35 -;" * 10, "frames": 760, "shot_every": 55, "min_frame": 300, "max_frames": 2},
            {"scene": "event_shadow", "vars": ["FAST=1"], "route": "260 -;" + "8 a;35 -;" * 10, "frames": 760, "shot_every": 55, "min_frame": 300, "max_frames": 2},
        ],
        crop=CROP_BOT, zoom=2, cols=2,
    )
    reg["boss_tutorial_search"] = lambda r, d, j: _tour_warp_multi(
        r, d,
        [{"scene": "boss_tutorial", "vars": ["FAST=1"], "route": "260 -;" + "8 a;25 -;" * 36, "frames": 1500, "shot_every": 65, "min_frame": 300, "max_frames": 6}],
        extra_crop_sheet=[("top_sheet.png", CROP_TOP, 2, 2), ("dlg_sheet.png", CROP_DLG, 2, 2)],
    )

    # E. All 8 Boss Battles (VS splash on bottom + Skill Card/Nameplate/Lulu Hints on top, both --zoom 2!)
    for ch in range(1, 9):
        reg[f"boss_ch{ch}"] = (lambda c: lambda r, d, j: _tour_warp_multi(
            r, d,
            [{
                "scene": f"boss_ch{c}",
                "vars": ["GOD=1"],
                "route": "460 -;8 l;60 -;8 t128,96;60 -",
                "frames": 680,
                "shot_every": 40,
                "min_frame": 250,
                "max_frames": 6,
            }],
            extra_crop_sheet=("top_sheet.png", CROP_TOP, 2, 2),
        ))(ch)

    reg["free_trial_select"] = lambda r, d, j: _tour_warp_multi(
        r, d,
        [{"scene": "free_trial_select", "route": "300 -;" + "8 right;35 -;" * 7, "frames": 680, "shot_every": 45, "min_frame": 280, "max_frames": 6}],
        extra_crop_sheet=[("top_sheet.png", CROP_TOP, 2, 2), ("bot_sheet.png", CROP_BOT, 2, 2)],
    )
    reg["survival_mode"] = lambda r, d, j: _tour_warp_multi(
        r, d,
        [
            {"scene": "survival_rank", "sav": ROOT / "work" / "saves" / "stress_longest.dsv", "frames": 440, "shot_every": 60, "min_frame": 320, "max_frames": 2},
            {"scene": "survival_battle", "vars": ["GOD=1"], "frames": 520, "shot_every": 60, "min_frame": 320, "max_frames": 2},
        ],
        extra_crop_sheet=[("top_sheet.png", CROP_TOP, 2, 2), ("bot_sheet.png", CROP_BOT, 2, 2)],
    )
    reg["extra_mode"] = lambda r, d, j: _tour_warp_multi(
        r, d,
        [{"scene": "extra_mode", "route": "300 -;" + "8 down;30 -;" * 6 + "8 a;140 -", "frames": 760, "shot_every": 55, "min_frame": 280, "max_frames": 6}],
        extra_crop_sheet=[("top_sheet.png", CROP_TOP, 2, 2), ("bot_sheet.png", CROP_BOT, 2, 2)],
    )

    # F. Save/Load/Confirm/Progress/Complete/Unlock/BackupInit + All 25 Item Descriptions
    reg["save_load_flow"] = lambda r, d, j: _tour_warp_multi(
        r, d,
        [
            {"scene": "save_confirm", "sav": ROOT / "work" / "saves" / "stress_longest.dsv", "route": "440 -;8 a;80 -", "frames": 620, "shot_every": 35, "min_frame": 360, "max_frames": 3},
            {"scene": "load_menu", "sav": ROOT / "work" / "saves" / "stress_longest.dsv", "route": "340 -;8 a;45 -;8 a;80 -", "frames": 580, "shot_every": 35, "min_frame": 300, "max_frames": 3},
            {"scene": "chapter_end_save", "frames": 460, "shot_every": 60, "min_frame": 340, "max_frames": 1},
            {"scene": "clear_save", "frames": 460, "shot_every": 60, "min_frame": 340, "max_frames": 1},
        ],
        crop=CROP_BOT, zoom=2, cols=2,
    )
    reg["system_save_unlock"] = lambda r, d, j: _tour_warp_multi(
        r, d,
        [{"scene": "system_save_unlock", "route": "260 -;8 a;45 -;8 a;45 -;8 a;45 -", "frames": 520, "shot_every": 35, "min_frame": 240, "max_frames": 4}],
        crop=CROP_BOT, zoom=2, cols=2,
    )
    reg["backup_init"] = lambda r, d, j: _tour_warp_multi(
        r, d,
        [{"scene": "backup_init", "frames": 360, "shot_every": 25, "min_frame": 220, "max_frames": 4}],
        crop=CROP_BOT, zoom=2, cols=2,
    )
    # Open Item menu (MENU -> right x2 -> A) for Chapters 1-4 and 5-8 to view opened item descriptions!
    item_open = "300 -;8 t244,180;50 -;8 right;35 -;8 right;35 -;8 a;50 -;8 right;35 -;8 right;35 -"
    reg["items_ch1_4"] = lambda r, d, j: _tour_warp_multi(
        r, d,
        [{"scene": f"menu_item_ch{c}", "route": item_open, "frames": 680, "shot_every": 45, "min_frame": 500, "max_frames": 2} for c in range(1, 5)],
        crop=CROP_BOT, zoom=2, cols=2,
    )
    reg["items_ch5_8"] = lambda r, d, j: _tour_warp_multi(
        r, d,
        [{"scene": f"menu_item_ch{c}", "route": item_open, "frames": 680, "shot_every": 45, "min_frame": 500, "max_frames": 2} for c in range(5, 9)],
        crop=CROP_BOT, zoom=2, cols=2,
    )

    # G. Stress Saves (4 cold-boot --sav tours)
    reg["stress_longest"] = lambda r, d, j: _stress_menu_tour(r, d, "stress_longest.dsv")
    reg["stress_max"] = lambda r, d, j: _stress_menu_tour(r, d, "stress_max.dsv")
    reg["stress_zero_one"] = lambda r, d, j: _stress_menu_tour(r, d, "stress_zero_one.dsv")
    reg["stress_corrupt"] = lambda r, d, j: _stress_menu_tour(r, d, "stress_corrupt.dsv", include_corrupt_only=True)

    # H. String Viewer & Choice Viewer Stress Sheets (widest lines, UNSURE lines, all 66 nameplates, widest choices)
    reg["strview_widest_dlg"] = _tour_strview_widest_dlg
    reg["strview_all_names"] = _tour_strview_all_names
    reg["strview_widest_choices"] = _tour_strview_widest_choices

    return reg


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("scenes", nargs="*", help="specific scene names to run (default: all)")
    ap.add_argument("--rom", type=Path, default=ROOT / "build" / "majo_en.nds")
    ap.add_argument("--out", type=Path, default=ROOT / "work" / "qa" / "tour")
    ap.add_argument("--jp", action="store_true", help="shortcut for --rom rom/majo.nds --out work/qa/tour_jp")
    ap.add_argument("--jobs", type=int, default=8)
    ap.add_argument("--force", action="store_true", help="re-run even if done marker matches")
    ap.add_argument("--list", action="store_true", help="list all scene names and exit")
    a = ap.parse_args(argv)

    reg = build_scene_registry()
    if a.list:
        for name in reg:
            print(name)
        print(f"({len(reg)} scenes)")
        return 0

    if a.jp:
        a.rom = ROOT / "rom" / "majo.nds"
        a.out = ROOT / "work" / "qa" / "tour_jp"

    if not a.rom.exists():
        sys.exit(f"ROM not found: {a.rom}")

    targets = a.scenes if a.scenes else list(reg.keys())
    unknown = [s for s in targets if s not in reg]
    if unknown:
        sys.exit(f"unknown scene(s): {', '.join(unknown)}")

    is_jp = a.rom.resolve() == (ROOT / "rom" / "majo.nds").resolve()
    rom_hash = _file_sha1(a.rom)[:16]
    tour_hash = _file_sha1(Path(__file__))[:12]
    warp_hash = _file_sha1(Path(WARP))[:12]

    def job_key(name: str) -> str:
        return f"{rom_hash}:{tour_hash}:{warp_hash}:{name}"

    def run_one(name: str) -> int:
        sc_dir = a.out / name
        try:
            reg[name](a.rom, sc_dir, is_jp)
            sheets = sorted(sc_dir.glob("*sheet*.png"))
            if not sheets:
                print(f"FAIL {name}: no sheet produced", file=sys.stderr, flush=True)
                return 1
            print(f"ok   {name} ({len(sheets)} sheet(s))", flush=True)
            return 0
        except Exception as exc:
            print(f"FAIL {name}: {exc}", file=sys.stderr, flush=True)
            return 1

    a.out.mkdir(parents=True, exist_ok=True)
    res = pool.run_pool(
        targets,
        run_one,
        workers=a.jobs,
        key=None if a.force else job_key,
        marker=None if a.force else (lambda n: a.out / n / ".done"),
    )
    fails = [(n, st) for n, st in res.items() if st not in ("ok", "skipped")]
    for n, st in fails:
        print(f"FAIL {n}: {st}", file=sys.stderr)
    total_sheets = len(list(a.out.glob("**/*sheet*.png")))
    print(f"tour ({a.rom.name} -> {a.out}): {len(targets) - len(fails)}/{len(targets)} scenes ok, {total_sheets} sheets")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
