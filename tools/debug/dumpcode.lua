-- Logs ARM9 words around addresses (DUMP = "0x0203A8C0:24,0x02021FD0:24", start:count) once at frame DUMP_AT
-- (default 850), for reading code that is decompressed or in an overlay. Run after warp.lua.
local at = DUMP_AT or 850
L.on_frame(function(n)
  if n ~= at then return end
  for spec in string.gmatch(DUMP or "", "[^,]+") do
    local a, c = string.match(spec, "(0x%x+):(%d+)")
    a, c = tonumber(a), tonumber(c)
    for i = 0, c - 1 do
      L.log(string.format("DUMP %08X %08X", a + i * 4, memory.readdword(a + i * 4)))
    end
  end
end)
