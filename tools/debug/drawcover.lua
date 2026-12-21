-- Runtime text draw coverage hook for Doki Doki Majo Shinpan! (NDS, A3BJ).
-- Requires --debugger on DeSmuME so L.on_exec fires reliably.
-- Hooks:
--   0x02026300 DrawTextWrapper(x, y, const char* str, color, ...)   -> r2 = str
--   0x020A4038 NNS_G2dTextCanvasDrawTaggedText(canvas, x, y, c, [sp]=str) -> [sp] = str
--   0x020118C4 sprintf(dst, fmt, arg0, arg1)                        -> r1 = fmt, r2/r3 = args
--   0x0204AAA8 CBackLog::Add(smgr, spk_str, msg_str)                -> r1 = spk_str
-- Matches each drawn C-string's exact raw bytes against TEXTMAP (hex_id<TAB>hex_bytes)
-- and logs "TEXT <hex_id>" once per id for textcover.py.
-- Lua 5.1 safe (DeSmuME).

if not TEXTMAP or TEXTMAP == "" then
  error("drawcover.lua: pass --var \"TEXTMAP=[[path/to/map.tsv]]\"")
end

local by_bytes = {}
local by_ptr = {}
local seen = {}

local function hex_to_str(h)
  return (h:gsub("%x%x", function(cc) return string.char(tonumber(cc, 16)) end))
end

for line in io.lines(TEXTMAP) do
  local l = line:gsub("\r$", "")
  if l ~= "" and not l:match("^#") then
    local kind, id, val = l:match("^([^\t]+)\t([^\t]+)\t([^\t]*)$")
    if kind == "BYTES" then
      local s = hex_to_str(val)
      if not by_bytes[s] then by_bytes[s] = {} end
      by_bytes[s][#by_bytes[s] + 1] = id
    elseif kind == "PTR" then
      local addr = tonumber(val, 16)
      if addr then
        if not by_ptr[addr] then by_ptr[addr] = {} end
        by_ptr[addr][#by_ptr[addr] + 1] = id
      end
    end
  end
end

local function emit(ids)
  if not ids then return end
  for _, id in ipairs(ids) do
    if not seen[id] then
      seen[id] = true
      L.log("TEXT " .. id)
    end
  end
end

local function read_cstr(addr)
  if addr < 0x02000000 or addr >= 0x02400000 then return nil end
  local t = {}
  for i = 0, 255 do
    local b = memory.readbyte(addr + i)
    if b == 0 then break end
    t[i + 1] = string.char(b)
  end
  return table.concat(t)
end

local function check_addr(addr)
  if addr < 0x02000000 or addr >= 0x02400000 then return end
  local p = by_ptr[addr]
  if p then emit(p) end
  local s = read_cstr(addr)
  if s and s ~= "" then
    emit(by_bytes[s])
  end
end

L.on_exec(0x02026300, function()
  check_addr(memory.getregister("arm9.r2"))
end)

L.on_exec(0x020263fc, function()
  check_addr(memory.getregister("arm9.r2"))
end)

L.on_exec(0x020A4038, function()
  local sp = memory.getregister("arm9.r13")
  if sp >= 0x02000000 and sp < 0x02400000 then
    check_addr(memory.readdword(sp))
  end
end)

L.on_exec(0x020118C4, function()
  check_addr(memory.getregister("arm9.r1"))
  check_addr(memory.getregister("arm9.r2"))
  check_addr(memory.getregister("arm9.r3"))
end)

L.on_exec(0x0204AAA8, function()
  check_addr(memory.getregister("arm9.r1"))
end)
