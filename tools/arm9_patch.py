"""arm9_patch.py: ARM9 engine patches and string relocation via a 3rd resident autoload block.

Patches applied to arm9.bin:
  1. Typewriter step fix at 0x02047A50: advance +1 for ASCII (<0x80) and +2 for Shift-JIS (>=0x80),
     preventing odd-length ASCII runs from splitting 0x1B xx control tags.
  2. 3rd resident autoload block copied by crt0 do_autoload to 0x021E4A60 (just past static BSS end;
     module_params.bss_end stays at 0x021E4A60 so post-autoload BSS clear does not touch it, and
     OS_InitArena's main arena-lo literal at 0x0200610C is raised past the block).
  3. Pixel-accurate centering hooks in the autoload block using the exact NFTR CWDH ASCII width table:
     - Dialogue nameplate (0x0204B7B4): replaces byte_len*3 with calc_px_width(name) >> 1.
     - Unlock notice banner (0x0209A938): replaces byte_len*3 with calc_px_width(msg) >> 1.
  4. Relocated ARM9 strings: any modified string from script/arm9.json is placed in the autoload
     block and its verified 32-bit literal pointer xref is rewritten.
"""
from __future__ import annotations

import struct
from pathlib import Path

from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
from keystone import Ks, KS_ARCH_ARM, KS_MODE_ARM

ARM9_BASE = 0x02000000
ORIG_ARM9_LEN = 0xC39B8

# Module params (at 0x02000B68) & OS_InitArena main arena-lo literal (at 0x0200610C)
MP_OFF = 0x00000B68
ORIG_AL_LIST_START = 0x020C39A0
ORIG_AL_LIST_END = 0x020C39B8
ORIG_AL_DATA_START = 0x020C3620
ORIG_BSS_END = 0x021E4A60
ARENA_LO_LIT_ADDR = 0x0200610C

HOOK_BASE = 0x021E4A60

# Verified original bytes at each fixed hook site
TYPEWRITER_ADDR = 0x02047A50
TYPEWRITER_ORIG = bytes.fromhex("880194e5020080e2880184e5030000ea")

NAMEPLATE_ADDR = 0x0204B7B4
NAMEPLATE_ORIG = bytes.fromhex("830060e12001a0e1")

UNLOCK_ADDR = 0x0209A938
UNLOCK_ORIG = bytes.fromhex("2211a0e1")

# Single-instruction UI centering & animated-dot sites (all verified 4-byte ARM instructions)
CENTER_256_SITES: list[tuple[int, bytes, str]] = [
    (0x0207B614, bytes.fromhex("2c00a0e3"), "save_confirm_x"),
    (0x0207B6FC, bytes.fromhex("4400a0e3"), "save_done_x"),
    (0x0208FD18, bytes.fromhex("2c00a0e3"), "load_confirm_x"),
    (0x0208FE00, bytes.fromhex("4400a0e3"), "load_done_x"),
    (0x020AA134, bytes.fromhex("2c00a0e3"), "save_confirm2_x"),
]
CENTER_BTN48_YES_ADDR = 0x0208A740
CENTER_BTN48_YES_ORIG = bytes.fromhex("ee6efeeb")  # bl #0x2026300
CENTER_BTN48_NO_ADDR = 0x0208A764
CENTER_BTN48_NO_ORIG = bytes.fromhex("e56efeeb")  # bl #0x2026300
DRAW_TEXT_WRAPPER = 0x02026300
PROGRESS_SL_SITES: list[tuple[int, bytes, str]] = [
    (0x0207B678, bytes.fromhex("92a0a0e3"), "save_prog_dots"),
    (0x0208FD7C, bytes.fromhex("92a0a0e3"), "load_prog_dots"),
]
DOT_STEP_SITES: list[tuple[int, bytes, bytes, str]] = [
    (0x0207B6C4, bytes.fromhex("0ca08ae2"), bytes.fromhex("04a08ae2"), "save_dot_step"),  # add sl, sl, #4
    (0x0208FDC8, bytes.fromhex("0ca08ae2"), bytes.fromhex("04a08ae2"), "load_dot_step"),  # add sl, sl, #4
    (0x0209CD34, bytes.fromhex("0c9089e2"), bytes.fromhex("049089e2"), "binit_dot_step"),  # add sb, sb, #4
    (0x0204B7BC, bytes.fromhex("340060e2"), bytes.fromhex("350060e2"), "nameplate_cx"),    # rsb r0, r0, #0x35 (53)
    (0x0208D0E8, bytes.fromhex("771086e2"), bytes.fromhex("641086e2"), "slot_time_x"),     # add r1, r6, #0x64 (100)
    (0x0208D11C, bytes.fromhex("9c0086e2"), bytes.fromhex("a40086e2"), "slot_star_x"),     # add r0, r6, #0xa4 (164; 64px for Time)
    (0x0208D018, bytes.fromhex("1d0086e2"), bytes.fromhex("270086e2"), "slot_corrupt_x"),  # add r0, r6, #0x27 (39; centers 100px 'Save data is corrupted' at r6+89)
    # CDayInfo::Draw: English "Day N" order ("Day" at X=60 -> 32..53, tens at X=68 -> 56..80)
    (0x0207B19C, bytes.fromhex("1729a0e3"), bytes.fromhex("0f29a0e3"), "day_label_x"),         # mov r2, #0x3c000 (60)
    (0x0207B220, bytes.fromhex("1729a0e3"), bytes.fromhex("0f29a0e3"), "day_label_glow_x"),    # mov r2, #0x3c000 (60)
    (0x0207AE20, bytes.fromhex("0208a0e3"), bytes.fromhex("1109a0e3"), "day_tens_flip1_x"),    # mov r0, #0x44000 (68)
    (0x0207AF38, bytes.fromhex("0238a0e3"), bytes.fromhex("1139a0e3"), "day_tens_flip2_x"),    # mov r3, #0x44000 (68)
    (0x0207B08C, bytes.fromhex("0228a0e3"), bytes.fromhex("1129a0e3"), "day_tens_glow_x"),     # mov r2, #0x44000 (68)
    (0x0207B12C, bytes.fromhex("0228a0e3"), bytes.fromhex("1129a0e3"), "day_tens_static_x"),   # mov r2, #0x44000 (68)
    # CDataMenu: widen Reverse Pandas header ("Reverse Pandas Caught", w=108) and adjust wings + 1/2 counter
    (0x0209C3F0, bytes.fromhex("7410a0e3"), bytes.fromhex("7310a0e3"), "data_panda_hdr_x"),    # mov r1, #0x73 (115 -> 61..169)
    (0x0209C434, bytes.fromhex("3d10a0e3"), bytes.fromhex("3510a0e3"), "data_wing_l_x"),       # mov r1, #0x35 (53 -> 47..59)
    (0x0209C478, bytes.fromhex("c100a0e3"), bytes.fromhex("c500a0e3"), "data_wing_r_x"),       # mov r0, #0xc5 (197 -> 191..203)
    (0x0209C4D0, bytes.fromhex("ae10a0e3"), bytes.fromhex("b410a0e3"), "data_page_slash_x"),   # mov r1, #0xb4 (180 -> 174..186)
    (0x0209C51C, bytes.fromhex("a920a0e3"), bytes.fromhex("af20a0e3"), "data_page_num_x"),     # mov r2, #0xaf (175 -> 172..178)
]
# CDayInfo ones-digit dynamic X sites (68 if <10 else 92)
DAY_ONES_SITES: list[tuple[int, bytes, str, str]] = [
    (0x0207B164, bytes.fromhex("0e29a0e3"), "day_ones_x", "day_ones_static_x"),
    (0x0207AEB0, bytes.fromhex("0e29a0e3"), "day_ones_x", "day_ones_flip1_x"),
    (0x0207AF78, bytes.fromhex("0e29a0e3"), "day_next_ones_x_r2", "day_ones_flip2_x"),
    (0x0207B0BC, bytes.fromhex("0ec9a0e3"), "day_next_ones_x_ip", "day_ones_glow_x"),
]
BINIT_X_ADDR = 0x0209CCBC
BINIT_X_ORIG = bytes.fromhex("0e00a0e3")
BINIT_DOTS_ADDR = 0x0209CCF0
BINIT_DOTS_ORIG = bytes.fromhex("ce90a0e3")
BINIT_STR_PTR_ADDR = 0x0209CD48

# Verified 1-to-1 literal pointer xrefs for all 44 ARM9 strings (docs/re/text.md)
ARM9_STRING_XREFS: dict[int, list[int]] = {
    0x020B6158: [0x0205E7B4],
    0x020BED88: [0x0207B62C],
    0x020BEDA8: [0x0207B6D8],
    0x020BEDB8: [0x0207B6E0],
    0x020BEDBC: [0x0207B714],
    0x020C0D84: [0x0208A770],
    0x020C0D8C: [0x0208A774],
    0x020C1068: [0x0208BC98],
    0x020C10B0: [0x0208BC9C],
    0x020C1264: [0x0208C570],
    0x020C1268: [0x0208C574],
    0x020C126C: [0x0208C578],
    0x020C1270: [0x0208C57C],
    0x020C1274: [0x0208C580],
    0x020C1278: [0x0208C584],
    0x020C127C: [0x0208C588],
    0x020C1280: [0x0208C58C],
    0x020C1284: [0x0208C590],
    0x020C1288: [0x0208C594],
    0x020C128C: [0x0208D154],
    0x020C12A4: [0x0208D158],
    0x020C12B4: [0x0208D15C],
    0x020C12B8: [0x0208D1F4],
    0x020C12C0: [0x0208D1F8],
    0x020C12C8: [0x0208D2E0],
    0x020C12D4: [0x0208D2E4],
    0x020C12DC: [0x0208D3EC],
    0x020C12E4: [0x0208D3F0],
    0x020C12EC: [0x0208D3F4],
    0x020C12F4: [0x0208D3F8],
    0x020C17E4: [0x0208FD30],
    0x020C1804: [0x0208FDDC],
    0x020C1814: [0x0208FDE4],
    0x020C1818: [0x0208FE18],
    0x020C2C4C: [0x02099C78],
    0x020C2C70: [0x02099CD8],
    0x020C2C9C: [0x02099D38],
    0x020C2CC4: [0x0209A45C],
    0x020C2D0C: [0x0209A460],
    0x020C2DF4: [0x0209AD7C],
    0x020C31F4: [0x0209CD44],
    0x020C323C: [0x0209CD48],
    0x020C3260: [0x0209CD54],
    0x020C35EC: [0x020AA14C],
}

# Verified runtime buffer limits for ARM9 strings
ARM9_MAX_BYTES: dict[int, int] = {
    0x020B6158: 31,  # CBackLog speaker buffer [obj+0x0C] (32B)
    0x020C2C4C: 63,  # Unlock notice buffer [r4+0x2C..0x6B] (64B)
    0x020C2C70: 63,  # Unlock notice buffer
    0x020C2C9C: 63,  # Unlock notice buffer
    0x020C12C0: 31,  # sprintf stack buffer [sp+8..sp+2B] (36B)
    0x020C12C8: 31,  # sprintf stack buffer [sp+8..sp+2B] (36B)
}


def encode_bl(src_addr: int, dst_addr: int) -> bytes:
    """Encode an unconditional ARM BL instruction from src_addr to dst_addr."""
    delta = dst_addr - (src_addr + 8)
    if delta % 4 != 0 or not (-0x02000000 <= delta <= 0x01FFFFFC):
        raise ValueError(f"BL out of range: {src_addr:#x} -> {dst_addr:#x}")
    imm24 = (delta >> 2) & 0x00FFFFFF
    return struct.pack("<I", 0xEB000000 | imm24)


def encode_b(src_addr: int, dst_addr: int) -> bytes:
    """Encode an unconditional ARM B instruction from src_addr to dst_addr."""
    delta = dst_addr - (src_addr + 8)
    if delta % 4 != 0 or not (-0x02000000 <= delta <= 0x01FFFFFC):
        raise ValueError(f"B out of range: {src_addr:#x} -> {dst_addr:#x}")
    imm24 = (delta >> 2) & 0x00FFFFFF
    return struct.pack("<I", 0xEA000000 | imm24)


def _asm(src: str, addr: int) -> bytes:
    ks = Ks(KS_ARCH_ARM, KS_MODE_ARM)
    enc, _ = ks.asm(src, addr)
    if not enc:
        raise RuntimeError(f"keystone failed at {addr:#x}")
    return bytes(enc)


def build_hook_code(widths: list[int]) -> tuple[bytes, dict[str, int]]:
    """Build [ascii_widths(96B) + calc_px_width + UI centering hooks].

    Returns (blob_bytes, hook_addrs_dict).
    """
    if len(widths) != 96:
        raise ValueError(f"expected 96 ASCII widths, got {len(widths)}")
    blob = bytearray(bytes(widths))
    assert len(blob) == 0x60

    code_base = HOOK_BASE + len(blob)
    asm_src = f"""
    calc_px_width:
        mov r1, r0
        mov r0, #0
        ldr r3, lit_widths
    px_loop:
        ldrb r2, [r1], #1
        cmp r2, #0
        bxeq lr
        cmp r2, #0x1b
        beq px_skip_next
        cmp r2, #0x20
        blo px_loop
        cmp r2, #0x80
        bhs px_non_ascii
        sub r2, r2, #0x20
        ldrb r2, [r3, r2]
        add r0, r0, r2
        b px_loop
    px_non_ascii:
        cmp r2, #0xa1
        blo px_sjis
        cmp r2, #0xe0
        bhs px_sjis
        add r0, r0, #6
        b px_loop
    px_sjis:
        add r0, r0, #12
    px_skip_next:
        ldrb r2, [r1]
        cmp r2, #0
        addne r1, r1, #1
        b px_loop
    lit_widths:
        .word {HOOK_BASE:#010x}
    """
    calc_bytes = _asm(asm_src, code_base)
    calc_addr = code_base
    blob += calc_bytes

    segments: list[tuple[int, int]] = [(calc_addr, len(calc_bytes) - 4)]
    hooks: dict[str, int] = {}

    def add_hook(name: str, part1_asm: str, part2_asm: str, trailing_words: list[int] | None = None):
        h_addr = HOOK_BASE + len(blob)
        p1 = _asm(part1_asm, h_addr)
        bl_ins = encode_bl(h_addr + len(p1), calc_addr)
        p2 = _asm(part2_asm, h_addr + len(p1) + 4)
        blob.extend(p1 + bl_ins + p2)
        segments.append((h_addr, len(p1) + 4 + len(p2)))
        for w in trailing_words or []:
            blob.extend(struct.pack("<I", w))
        hooks[name] = h_addr

    # 1. Dialogue nameplate: ip = CharaNameEntry* ([ip] = name) -> r0 = width >> 1
    add_hook(
        "nameplate",
        "push {r1, r2, r3, ip, lr}\nldr r0, [ip]",
        "lsr r0, r0, #1\npop {r1, r2, r3, ip, pc}",
    )

    # 2. Unlock notice banner: r4+0x2c = msg -> r1 = width >> 1
    add_hook(
        "unlock",
        "push {r0, r2, r3, ip, lr}\nadd r0, r4, #0x2c",
        "lsr r1, r0, #1\npop {r0, r2, r3, ip, pc}",
    )

    # 3. Full-width 256px screen centering: r2 = str -> r0 = 128 - (width >> 1)
    add_hook(
        "center_256",
        "push {r1, r2, r3, ip, lr}\nmov r0, r2",
        "rsb r0, r0, #0x100\nlsr r0, r0, #1\npop {r1, r2, r3, ip, pc}",
    )

    # 4. Yes/No 48px pill button centering (hooked at bl 0x02026300 so lr is already free!):
    #    Yes arrives with r0 = btn_x + 12; No arrives with r0 = btn_x + 6; r2 = str.
    #    Recomputes r0 = btn_x + ((48 - width) >> 1) and tail-branches to DRAW_TEXT_WRAPPER.
    for hname, orig_off in (("btn48_yes", 12), ("btn48_no", 6)):
        h_addr = HOOK_BASE + len(blob)
        p1 = _asm(f"push {{r0, r1, r2, r3, ip, lr}}\nmov r0, r2", h_addr)
        bl_ins = encode_bl(h_addr + len(p1), calc_addr)
        p2 = _asm(
            f"rsb r0, r0, #0x30\nasr r0, r0, #1\nldr r1, [sp]\nsub r1, r1, #{orig_off}\n"
            f"add r0, r1, r0\nstr r0, [sp]\npop {{r0, r1, r2, r3, ip, lr}}",
            h_addr + len(p1) + 4,
        )
        tail_b = encode_b(h_addr + len(p1) + 4 + len(p2), DRAW_TEXT_WRAPPER)
        blob.extend(p1 + bl_ins + p2 + tail_b)
        segments.append((h_addr, len(p1) + 4 + len(p2) + 4))
        hooks[hname] = h_addr

    # 5. Save/Load progress text + 3 animated dots (12px for 3 dots at 4px step):
    #    r2 = str -> r0 = (256 - (w + 12)) >> 1, sl = r0 + w + 1
    add_hook(
        "progress_sl",
        "push {r1, r2, r3, ip, lr}\nmov r0, r2",
        "add r1, r0, #12\nrsb r1, r1, #0x100\nlsr r1, r1, #1\nadd sl, r1, r0\nadd sl, sl, #1\nmov r0, r1\npop {r1, r2, r3, ip, pc}",
    )

    # 6. Backup init text X: r2 = str -> r0 = (256 - (w + 12)) >> 1
    add_hook(
        "binit_x",
        "push {r1, r2, r3, ip, lr}\nmov r0, r2",
        "add r0, r0, #12\nrsb r0, r0, #0x100\nlsr r0, r0, #1\npop {r1, r2, r3, ip, pc}",
    )

    # 7. Backup init dots X: loads string ptr from [0x0209CD48] -> sb = ((256 - (w + 12)) >> 1) + w + 1
    #    Preserve Z flag from `ands r8, r1, #3` at 0x0209CCEC (`cmp r8, #0` before return) so 0x0209CCF8 addeq/popeq works!
    h_addr = HOOK_BASE + len(blob)
    binit_p1 = _asm("push {r0, r1, r2, r3, ip, lr}\nldr r0, [pc, #24]\nldr r0, [r0]", h_addr)
    binit_bl = encode_bl(h_addr + len(binit_p1), calc_addr)
    binit_p2 = _asm(
        "add r1, r0, #12\nrsb r1, r1, #0x100\nlsr r1, r1, #1\nadd sb, r1, r0\nadd sb, sb, #1\ncmp r8, #0\npop {r0, r1, r2, r3, ip, pc}",
        h_addr + len(binit_p1) + 4,
    )
    lit_off = (len(binit_p1) + 4 + len(binit_p2)) - (4 + 8)
    binit_p1 = _asm(f"push {{r0, r1, r2, r3, ip, lr}}\nldr r0, [pc, #{lit_off}]\nldr r0, [r0]", h_addr)
    binit_bl = encode_bl(h_addr + len(binit_p1), calc_addr)
    binit_p2 = _asm(
        "add r1, r0, #12\nrsb r1, r1, #0x100\nlsr r1, r1, #1\nadd sb, r1, r0\nadd sb, sb, #1\ncmp r8, #0\npop {r0, r1, r2, r3, ip, pc}",
        h_addr + len(binit_p1) + 4,
    )
    blob.extend(binit_p1 + binit_bl + binit_p2 + struct.pack("<I", BINIT_STR_PTR_ADDR))
    segments.append((h_addr, len(binit_p1) + 4 + len(binit_p2)))
    hooks["binit_dots"] = h_addr

    # 8. CDayInfo ones-digit dynamic X: 0x44000 (68px) for 1-digit days (<10), 0x5c000 (92px) for 2-digit days (>=10)
    def add_leaf(name: str, src: str):
        h_a = HOOK_BASE + len(blob)
        code = _asm(src, h_a)
        blob.extend(code)
        segments.append((h_a, len(code)))
        hooks[name] = h_a

    add_leaf(
        "day_ones_x",
        "ldrb r2, [r5, #0xcc]\ncmp r2, #10\nmovlo r2, #0x44000\nmovhs r2, #0x5c000\nbx lr",
    )
    add_leaf(
        "day_next_ones_x_r2",
        "ldrb r2, [r5, #0xcc]\nadd r2, r2, #1\ncmp r2, #10\nmovlo r2, #0x44000\nmovhs r2, #0x5c000\nbx lr",
    )
    add_leaf(
        "day_next_ones_x_ip",
        "ldrb ip, [r5, #0xcc]\nadd ip, ip, #1\ncmp ip, #10\nmovlo ip, #0x44000\nmovhs ip, #0x5c000\nbx lr",
    )

    # Sanity-verify every assembled code segment disassembles cleanly with capstone
    md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
    for seg_start, seg_len in segments:
        seg_bytes = bytes(blob[seg_start - HOOK_BASE : seg_start - HOOK_BASE + seg_len])
        insns = list(md.disasm(seg_bytes, seg_start))
        if len(insns) * 4 != len(seg_bytes):
            raise RuntimeError(f"capstone failed to decode hook code at {seg_start:#x}")

    assert len(blob) % 4 == 0
    return bytes(blob), hooks


def _check_no_interior_branch(arm9: bytes, addr: int, size: int):
    """Fail if any branch/call within +-4 KB lands strictly inside (addr, addr + size)."""
    off = addr - ARM9_BASE
    lo = max(0, off - 4096)
    hi = min(len(arm9), off + size + 4096)
    md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
    for ins in md.disasm(arm9[lo:hi], ARM9_BASE + lo):
        if ins.mnemonic.startswith("b") and not ins.mnemonic.startswith(("bic", "bx", "blx")):
            if ins.op_str.startswith("#"):
                try:
                    t = int(ins.op_str[1:], 0)
                    if addr < t < addr + size:
                        raise ValueError(f"branch at {ins.address:#x} targets interior {t:#x} of {addr:#x}+{size}")
                except ValueError as exc:
                    if "targets interior" in str(exc):
                        raise


def patch_arm9(
    orig_arm9: bytes,
    widths: list[int],
    relocated_strings: dict[int, bytes] | None = None,
) -> tuple[bytes, dict]:
    """Apply all Phase 5 ARM9 patches + optional string relocations.

    relocated_strings: {orig_addr: new_raw_bytes_without_nul} for strings whose bytes changed.
    Returns (new_arm9_bytes, info_dict).
    """
    if len(orig_arm9) != ORIG_ARM9_LEN:
        raise ValueError(f"unexpected arm9 length {len(orig_arm9):#x}, expected {ORIG_ARM9_LEN:#x}")

    # Verify module params and arena-lo literal
    mp = struct.unpack_from("<5I", orig_arm9, MP_OFF)
    if mp != (ORIG_AL_LIST_START, ORIG_AL_LIST_END, ORIG_AL_DATA_START, ORIG_AL_DATA_START, ORIG_BSS_END):
        raise ValueError(f"unexpected module_params: {[hex(x) for x in mp]}")
    if struct.unpack_from("<I", orig_arm9, ARENA_LO_LIT_ADDR - ARM9_BASE)[0] != ORIG_BSS_END:
        raise ValueError("unexpected OS_InitArena main arena-lo literal")

    # Verify original bytes + no interior branches at every hook site
    fixed_checks = [
        (TYPEWRITER_ADDR, TYPEWRITER_ORIG, "typewriter"),
        (NAMEPLATE_ADDR, NAMEPLATE_ORIG, "nameplate_halfw"),
        (UNLOCK_ADDR, UNLOCK_ORIG, "unlock_halfw"),
        (CENTER_BTN48_YES_ADDR, CENTER_BTN48_YES_ORIG, "yes_btn_draw"),
        (CENTER_BTN48_NO_ADDR, CENTER_BTN48_NO_ORIG, "no_btn_draw"),
        (BINIT_X_ADDR, BINIT_X_ORIG, "binit_x"),
        (BINIT_DOTS_ADDR, BINIT_DOTS_ORIG, "binit_dots"),
    ]
    fixed_checks.extend(CENTER_256_SITES)
    fixed_checks.extend(PROGRESS_SL_SITES)
    fixed_checks.extend((addr, orig_b, label) for addr, orig_b, _, label in DOT_STEP_SITES)
    fixed_checks.extend((addr, orig_b, label) for addr, orig_b, _, label in DAY_ONES_SITES)
    for addr, expected, label in fixed_checks:
        off = addr - ARM9_BASE
        if orig_arm9[off : off + len(expected)] != expected:
            raise ValueError(f"{label} @ {addr:#x}: original bytes mismatch")
        if len(expected) > 4:
            _check_no_interior_branch(orig_arm9, addr, len(expected))

    # Build 3rd autoload block payload: [widths + hook code + 4B NUL guard + relocated strings]
    hook_blob, hooks = build_hook_code(widths)
    al3 = bytearray(hook_blob)
    al3 += b"\x00\x00\x00\x00"

    reloc_addrs: dict[int, int] = {}
    if relocated_strings:
        for orig_addr, new_raw in sorted(relocated_strings.items()):
            if orig_addr not in ARM9_STRING_XREFS:
                raise KeyError(f"unknown ARM9 string address {orig_addr:#x}")
            lim = ARM9_MAX_BYTES.get(orig_addr)
            if lim and len(new_raw) > lim:
                raise ValueError(f"ARM9 string {orig_addr:#x}: {len(new_raw)}B exceeds runtime buffer {lim}B")
            if b"\x00" in new_raw:
                raise ValueError(f"ARM9 string {orig_addr:#x}: embedded NUL byte")
            new_addr = HOOK_BASE + len(al3)
            al3 += new_raw + b"\x00"
            while len(al3) % 4 != 0:
                al3.append(0)
            reloc_addrs[orig_addr] = new_addr

    # Pad 3rd autoload block to 32-byte alignment for clean cache-line flushing
    while len(al3) % 32 != 0:
        al3.append(0)
    al3_size = len(al3)

    # Assemble new arm9.bin:
    # [0 .. 0xC39A0) = original static + ITCM/DTCM autoload payloads
    # [0xC39A0 .. 0xC39A0 + al3_size) = 3rd autoload payload
    # [0xC39A0 + al3_size .. +36) = 3-entry autoload list (ITCM, DTCM, HOOK_BASE)
    orig_al_list = orig_arm9[ORIG_AL_LIST_START - ARM9_BASE : ORIG_AL_LIST_END - ARM9_BASE]
    new_al_list = orig_al_list + struct.pack("<III", HOOK_BASE, al3_size, 0)

    out = bytearray(orig_arm9[: ORIG_AL_LIST_START - ARM9_BASE])
    out += al3
    new_al_list_start = ARM9_BASE + len(out)
    out += new_al_list
    new_al_list_end = ARM9_BASE + len(out)

    writes: list[tuple[int, bytes, bytes, str]] = []

    def put_off(off: int, data: bytes, label: str):
        orig_slice = orig_arm9[off : off + len(data)]
        if len(orig_slice) < len(data):
            orig_slice = orig_slice + b"\xff" * (len(data) - len(orig_slice))
        writes.append((off, orig_slice, bytes(data), label))
        out[off : off + len(data)] = data

    def put_addr(addr: int, data: bytes, label: str):
        put_off(addr - ARM9_BASE, data, label)

    # Record the appended 3rd autoload payload + 3-entry autoload list
    al_off = ORIG_AL_LIST_START - ARM9_BASE
    put_off(al_off, bytes(out[al_off:]), "autoload3_and_list")

    # Update module_params autoload_list_start / end (leave bss_end at 0x021E4A60!)
    put_off(MP_OFF, struct.pack("<II", new_al_list_start, new_al_list_end), "module_params_al_list")
    # Raise OS_InitArena main arena-lo literal past our 3rd autoload block
    new_arena_lo = HOOK_BASE + al3_size
    put_addr(ARENA_LO_LIT_ADDR, struct.pack("<I", new_arena_lo), "arena_lo_lit")

    # Patch 1: Typewriter +1/+2 step
    tw_code = (
        _asm("add r0, r1, #1\nadd r0, r0, r2, lsr #31\nstr r0, [r4, #0x188]", TYPEWRITER_ADDR)
        + encode_b(TYPEWRITER_ADDR + 12, 0x02047A70)
    )
    assert len(tw_code) == 16
    put_addr(TYPEWRITER_ADDR, tw_code, "typewriter")

    # Patch 2: Nameplate pixel-width centering
    np_patch = encode_bl(NAMEPLATE_ADDR, hooks["nameplate"]) + _asm("nop", NAMEPLATE_ADDR + 4)
    assert len(np_patch) == 8
    put_addr(NAMEPLATE_ADDR, np_patch, "nameplate_halfw")

    # Patch 3: Unlock notice banner pixel-width centering
    put_addr(UNLOCK_ADDR, encode_bl(UNLOCK_ADDR, hooks["unlock"]), "unlock_halfw")

    # Patch 4: Save/Load confirm, complete, Yes/No buttons, progress + animated dots, DayInfo & DataMenu
    for addr, _, label in CENTER_256_SITES:
        put_addr(addr, encode_bl(addr, hooks["center_256"]), label)
    put_addr(CENTER_BTN48_YES_ADDR, encode_bl(CENTER_BTN48_YES_ADDR, hooks["btn48_yes"]), "yes_btn_draw")
    put_addr(CENTER_BTN48_NO_ADDR, encode_bl(CENTER_BTN48_NO_ADDR, hooks["btn48_no"]), "no_btn_draw")
    for addr, _, label in PROGRESS_SL_SITES:
        put_addr(addr, encode_bl(addr, hooks["progress_sl"]), label)
    for addr, _, repl, label in DOT_STEP_SITES:
        put_addr(addr, repl, label)
    for addr, _, hname, label in DAY_ONES_SITES:
        put_addr(addr, encode_bl(addr, hooks[hname]), label)
    put_addr(BINIT_X_ADDR, encode_bl(BINIT_X_ADDR, hooks["binit_x"]), "binit_x")
    put_addr(BINIT_DOTS_ADDR, encode_bl(BINIT_DOTS_ADDR, hooks["binit_dots"]), "binit_dots")

    # Patch 5: Rewrite verified literal pointer xrefs for relocated ARM9 strings
    for orig_addr, new_addr in reloc_addrs.items():
        for xref in ARM9_STRING_XREFS[orig_addr]:
            xoff = xref - ARM9_BASE
            cur = struct.unpack_from("<I", out, xoff)[0]
            if cur != orig_addr:
                raise ValueError(f"xref {xref:#x} held {cur:#x}, expected {orig_addr:#x}")
            put_addr(xref, struct.pack("<I", new_addr), f"xref_{orig_addr:08x}")

    info = {
        "hook_base": HOOK_BASE,
        "al3_size": al3_size,
        "new_arena_lo": new_arena_lo,
        "hooks": hooks,
        "relocated": len(reloc_addrs),
        "new_arm9_len": len(out),
        "writes": writes,
    }
    return bytes(out), info
