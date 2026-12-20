-- Logs each call of the BG-control setter at 0x020A20B0 (r0 = BG number, 4-7 = sub engine; r1 screen size,
-- r2 colour mode, r3 screen base, [sp] char base) with its caller (lr). Run after warp.lua.
local n = 0
memory.registerexec(0x020A20B0, function()
  if n >= 60 then return end
  n = n + 1
  local sp = memory.getregister("arm9.r13")
  L.log(string.format("BGCTL bg=%d size=%d col=%d scr=%d chr=%d lr=%08X", memory.getregister("arm9.r0"),
    memory.getregister("arm9.r1"), memory.getregister("arm9.r2"), memory.getregister("arm9.r3"),
    memory.readdword(sp), memory.getregister("arm9.r14")))
end)
-- the screen loader above that, 0x020A17BC(bg, NSCR header, r2, r3, [sp+8] screen base, [sp+12] char base)
memory.registerexec(0x020A17BC, function()
  if n >= 60 then return end
  local sp = memory.getregister("arm9.r13")
  L.log(string.format("BGLOAD bg=%d r2=%08X r3=%08X st=%d,%d,%d,%d lr=%08X", memory.getregister("arm9.r0"),
    memory.getregister("arm9.r2"), memory.getregister("arm9.r3"), memory.readdword(sp), memory.readdword(sp + 4),
    memory.readdword(sp + 8), memory.readdword(sp + 12), memory.getregister("arm9.r14")))
end)
-- the dispatcher above it, 0x020A1BCC(bg, type, ..., [sp+4] screen base, [sp+8] char base)
memory.registerexec(0x020A1BCC, function()
  if n >= 60 then return end
  local sp = memory.getregister("arm9.r13")
  L.log(string.format("BGDISP bg=%d type=%d s0=%d s1=%d s2=%d lr=%08X", memory.getregister("arm9.r0"),
    memory.getregister("arm9.r1"), memory.readdword(sp), memory.readdword(sp + 4), memory.readdword(sp + 8),
    memory.getregister("arm9.r14")))
end)
-- its wrapper 0x020A1F60(bg, colour, size_w, size_h, [sp] screen base, [sp+4] char base): who passes the bases
memory.registerexec(0x020A1F60, function()
  if n >= 60 then return end
  local sp = memory.getregister("arm9.r13")
  L.log(string.format("BGWRAP bg=%d scr=%d chr=%d lr=%08X", memory.getregister("arm9.r0"), memory.readdword(sp),
    memory.readdword(sp + 4), memory.getregister("arm9.r14")))
end)
