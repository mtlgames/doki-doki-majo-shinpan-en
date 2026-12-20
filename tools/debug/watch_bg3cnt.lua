-- Logs the ARM9 PC and LR of every write to the sub engine's BG3CNT (0x0400100E), to find the code that sets the
-- boss sub-screen's screen base. Run after warp.lua:
--   emu.py build/majo_en.nds --out work/qa/bgw --script tools/debug/warp.lua --script tools/debug/watch_bg3cnt.lua
--     --var "SCENE='boss_ch1'" --frames 900
local seen = 0
memory.registerwrite(0x04001008, 8, function(addr, size)  -- BG0-3CNT: catches 32-bit stores to BG2/3CNT too
  if seen < 40 then
    seen = seen + 1
    L.log(string.format("BG3CNT write pc=%08X lr=%08X val=%04X", memory.getregister("arm9.r15"),
      memory.getregister("arm9.r14"), memory.readword(0x0400100E)))
  end
end)
