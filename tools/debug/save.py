"""Save editor for Doki Doki Majo Shinpan! (NDS, A3BJ) DeSmuME .dsv files.

Always starts from a game-written .dsv base (never zeros) and updates every
32-bit byte-sum checksum (0x02025328) across the system block and 3 save slots.

Usage:
  python -X utf8 tools/debug/save.py inspect work/saves/base.dsv
  python -X utf8 tools/debug/save.py edit work/saves/base.dsv -o work/saves/ch4_mid.dsv \\
      --slot 0 --chapter 3 --day 4 --time 1 --items 0,1,2,3,4,5 --pandas 40 --unlock-all
"""
import argparse
import struct
import sys

MAGIC = b"DOKIMAJO"
EEPROM_SIZE = 0x2000

SYS_HDR_OFF = 0x0008
SYS_COPY_OFF = (0x0018, 0x0074)
SYS_DATA_SIZE = 0x54
SYS_COPY_SIZE = 0x5C

SLOT_BASE_OFF = 0x00D0
SLOT_STRIDE = 0x3F8
SLOT_COPY_REL = (0x010, 0x204)
SLOT_DATA_SIZE = 0x1EC
SLOT_COPY_SIZE = 0x1F4

TIME_NAMES = {0: "Morning", 1: "Afternoon", 2: "AfterSchool", 3: "Midnight"}

# Chapter00/ChapterSetup.dat default active room levels (52 bytes)
CH0_CHARALV = [1 if (i <= 15 or 19 <= i <= 25 or i == 50) else 0 for i in range(52)]


def bsum(data: bytes) -> int:
    return sum(data) & 0xFFFFFFFF


def pack_u32_guarded(val: int) -> bytes:
    raw = struct.pack("<I", val & 0xFFFFFFFF)
    return raw + struct.pack("<I", bsum(raw))


def check_u32_guarded(buf: bytes, off: int):
    val, stored = struct.unpack_from("<2I", buf, off)
    return val, stored == bsum(buf[off : off + 4])


def write_sys_block(buf: bytearray, sys_data: bytes, bank: int = 0) -> None:
    assert len(sys_data) == SYS_DATA_SIZE
    buf[SYS_HDR_OFF : SYS_HDR_OFF + 8] = pack_u32_guarded(1)
    buf[SYS_HDR_OFF + 8 : SYS_HDR_OFF + 16] = pack_u32_guarded(bank)
    payload = sys_data + struct.pack("<I", 1)
    rec = payload + struct.pack("<I", bsum(payload))
    for off in SYS_COPY_OFF:
        buf[off : off + SYS_COPY_SIZE] = rec


def read_sys_block(buf: bytes):
    valid, vok = check_u32_guarded(buf, SYS_HDR_OFF)
    bank, bok = check_u32_guarded(buf, SYS_HDR_OFF + 8)
    if not (vok and bok and valid == 1 and bank in (0, 1)):
        return None, False
    off = SYS_COPY_OFF[bank]
    rec = buf[off : off + SYS_COPY_SIZE]
    rvalid, rsum = struct.unpack_from("<2I", rec, SYS_DATA_SIZE)
    ok = rvalid == 1 and rsum == bsum(rec[: SYS_DATA_SIZE + 4])
    return bytearray(rec[:SYS_DATA_SIZE]), ok


def write_slot_block(buf: bytearray, slot: int, slot_data: bytes, bank: int = 0) -> None:
    assert 0 <= slot < 3
    assert len(slot_data) == SLOT_DATA_SIZE
    base = SLOT_BASE_OFF + slot * SLOT_STRIDE
    buf[base : base + 8] = pack_u32_guarded(1)
    buf[base + 8 : base + 16] = pack_u32_guarded(bank)
    payload = slot_data + struct.pack("<I", 1)
    rec = payload + struct.pack("<I", bsum(payload))
    for rel in SLOT_COPY_REL:
        buf[base + rel : base + rel + SLOT_COPY_SIZE] = rec


def read_slot_block(buf: bytes, slot: int):
    base = SLOT_BASE_OFF + slot * SLOT_STRIDE
    valid, vok = check_u32_guarded(buf, base)
    bank, bok = check_u32_guarded(buf, base + 8)
    if not (vok and bok and valid == 1 and bank in (0, 1)):
        return None, False
    off = base + SLOT_COPY_REL[bank]
    rec = buf[off : off + SLOT_COPY_SIZE]
    rvalid, rsum = struct.unpack_from("<2I", rec, SLOT_DATA_SIZE)
    ok = rvalid == 1 and rsum == bsum(rec[: SLOT_DATA_SIZE + 4])
    return bytearray(rec[:SLOT_DATA_SIZE]), ok


def default_sys_data() -> bytearray:
    data = bytearray(SYS_DATA_SIZE)
    for i in range(5):
        struct.pack_into("<IIhh", data, i * 12, 0x057E3F, 0, 0, 0)
    return data


def cmd_inspect(path: str) -> int:
    raw = open(path, "rb").read()
    print(f"File: {path} ({len(raw)} bytes, magic={raw[:8]!r})")
    if raw[:8] != MAGIC:
        print("  WARNING: bad magic!")
    sys_data, sys_ok = read_sys_block(raw)
    if sys_data is not None:
        ul = (sys_data[0x3C], sys_data[0x3D], sys_data[0x3E])
        eps = sum(1 for b in sys_data[0x3F:0x4C] if b)
        print(f"  System: ok={sys_ok} unlock(surv,trial,extra)={ul} extra_eps={eps}/13")
    else:
        print("  System: uninitialized/empty")
    for s in range(3):
        sd, ok = read_slot_block(raw, s)
        if sd is None:
            print(f"  Slot {s}: empty")
            continue
        ptime = struct.unpack_from("<Q", sd, 0x1DC)[0]
        icnt, day, tod, ch, chend, clr, clrcnt = sd[0x1E4:0x1EB]
        pandas = sum(1 for b in sd[0x178:0x1DC] if b)
        items = list(sd[0x160 : 0x160 + icnt])
        print(
            f"  Slot {s}: ok={ok} ch={ch + 1} day={day + 1} time={TIME_NAMES.get(tod, tod)} "
            f"items={items} pandas={pandas} ptime={ptime}s chend={chend} clear={clr}({clrcnt})"
        )
    return 0


def cmd_edit(args) -> int:
    raw = bytearray(open(args.base, "rb").read())
    if len(raw) < EEPROM_SIZE:
        sys.exit(f"{args.base}: too small ({len(raw)} bytes)")
    if raw[:8] != MAGIC:
        raw[:8] = MAGIC

    # System block edits
    sys_data, _ = read_sys_block(raw)
    if sys_data is None:
        sys_data = default_sys_data()
    if args.unlock_all:
        sys_data[0x3C] = 1
        sys_data[0x3D] = 1
        sys_data[0x3E] = 1
        for i in range(13):
            sys_data[0x3F + i] = 1
        # Sample survival rank entries
        struct.pack_into("<IIhh", sys_data, 0, 1234, 0, 8, 0)
        struct.pack_into("<IIhh", sys_data, 12, 2345, 0, 6, 0)
        write_sys_block(raw, bytes(sys_data))
    elif args.init_sys:
        write_sys_block(raw, bytes(sys_data))

    # Slot edits
    sd, _ = read_slot_block(raw, args.slot)
    if sd is None:
        # Clone slot 0 if available, else fresh zeroed slot
        sd0, _ = read_slot_block(raw, 0)
        sd = bytearray(sd0) if sd0 is not None else bytearray(SLOT_DATA_SIZE)
    if args.chapter is not None:
        sd[0x1E7] = args.chapter
    if args.day is not None:
        sd[0x1E5] = args.day
    if args.time is not None:
        sd[0x1E6] = args.time
    if args.playtime is not None:
        struct.pack_into("<Q", sd, 0x1DC, args.playtime)
    if args.chapter_end is not None:
        sd[0x1E8] = args.chapter_end
    if args.clear is not None:
        sd[0x1E9] = args.clear
    if args.clear_count is not None:
        sd[0x1EA] = args.clear_count
    if args.items is not None:
        ids = [int(x) for x in args.items.split(",") if x.strip()]
        if len(ids) > 12:
            sys.exit("--items: max 12 items")
        sd[0x160:0x16C] = bytes(12)
        for i, item_id in enumerate(ids):
            sd[0x160 + i] = item_id
        sd[0x1E4] = len(ids)
    if args.pandas is not None:
        sd[0x178:0x1DC] = bytes(100)
        for i in range(min(100, args.pandas)):
            sd[0x178 + i] = 1
    if args.charalv_ch0:
        sd[0x12C:0x160] = bytes(CH0_CHARALV)
    write_slot_block(raw, args.slot, bytes(sd))

    if args.copy_clear_slot2:
        sd2 = bytearray(sd)
        sd2[0x1E7] = 7
        sd2[0x1E5] = 4
        sd2[0x1E6] = 3
        sd2[0x1E9] = 1
        sd2[0x1EA] = 1
        write_slot_block(raw, 2, bytes(sd2))

    with open(args.out, "wb") as f:
        f.write(raw)
    return cmd_inspect(args.out)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_ins = sub.add_parser("inspect", help="inspect a .dsv file and verify checksums")
    p_ins.add_argument("path")

    p_ed = sub.add_parser("edit", help="edit a game-written .dsv base and fix checksums")
    p_ed.add_argument("base", help="game-written base .dsv file")
    p_ed.add_argument("-o", "--out", required=True, help="output .dsv path")
    p_ed.add_argument("--slot", type=int, default=0, choices=[0, 1, 2])
    p_ed.add_argument("--chapter", type=int, help="0-based chapter (0..7)")
    p_ed.add_argument("--day", type=int, help="0-based day (0..98)")
    p_ed.add_argument("--time", type=int, choices=[0, 1, 2, 3], help="0=Morning,1=Afternoon,2=AfterSchool,3=Midnight")
    p_ed.add_argument("--playtime", type=int, help="play time in seconds (max 359999 = 99:59:59)")
    p_ed.add_argument("--items", help="comma-separated item IDs (max 12)")
    p_ed.add_argument("--pandas", type=int, help="capture first N reverse pandas (0..100)")
    p_ed.add_argument("--chapter-end", type=int, choices=[0, 1])
    p_ed.add_argument("--clear", type=int, choices=[0, 1])
    p_ed.add_argument("--clear-count", type=int)
    p_ed.add_argument("--charalv-ch0", action="store_true", help="populate Chapter00 active room levels")
    p_ed.add_argument("--unlock-all", action="store_true", help="unlock Survival, Free Witch Check, and all 13 Extra Episodes")
    p_ed.add_argument("--init-sys", action="store_true", help="initialize system block with valid checksum")
    p_ed.add_argument("--copy-clear-slot2", action="store_true", help="also write a Clear Data save into slot 2")

    a = ap.parse_args(argv)
    if a.cmd == "inspect":
        return cmd_inspect(a.path)
    return cmd_edit(a)


if __name__ == "__main__":
    sys.exit(main())
