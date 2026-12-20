-- Logs both engines' DISPCNT and BG0-3CNT once a second (run after warp.lua to see where a scene's BG
-- character and screen bases sit in VRAM, e.g. before growing a tile set):
--   emu.py build/majo_en.nds --out work/qa/bg --script tools/debug/warp.lua --script tools/debug/bgregs.lua
--     --var "SCENE='boss_ch1'" --frames 900
-- L: the emu.py driver's helper table (warp.lua uses it the same way)
L.on_frame(function(n)
  if n % 60 ~= 0 then return end
  local s = "BGREGS frame " .. n
  for _, base in ipairs({0x04000000, 0x04001000}) do
    s = s .. string.format(" | %s DISPCNT=%08X", base == 0x04000000 and "main" or "sub", memory.readdword(base))
    for i = 0, 3 do
      s = s .. string.format(" BG%dCNT=%04X", i, memory.readword(base + 8 + i * 2))
    end
  end
  s = s .. string.format(" VRAMCNT_C=%02X VRAMCNT_H=%02X VRAMCNT_I=%02X", memory.readbyte(0x04000242),
    memory.readbyte(0x04000248), memory.readbyte(0x04000249))
  L.log(s)
end)
