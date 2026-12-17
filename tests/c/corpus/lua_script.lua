local function fib(n) if n < 2 then return n end return fib(n-1) + fib(n-2) end
print(fib(24), 7 // 2, 7 % 3, 2^10, 10 / 4, 1e308 * 10, -0.0, math.pi, math.maxinteger, math.mininteger, 3 | 5, ~0 >> 60)
local t = {}
for i = 1, 200 do t[i] = (i * 7919) % 1000 end
table.sort(t)
print(t[1], t[100], t[200], #t, table.concat({1, 2, 3}, "-"), select("#", 1, 2, 3))
print(string.format("%5.2f|%-8s|%x|%q|%g|%d", 3.14159, "akwaaba", 255, "a\nb", 1e20, -67), ("Kumasi"):rep(2, ","), ("Ghana"):upper():reverse())
print(string.find("hello world", "o w"), string.gsub("banku and kenkey", "%a+", string.upper), ("x=1, y=2"):match("y=(%d+)"))
local ok, err = pcall(function() error({code = 67}) end)
print(ok, type(err), err.code, pcall(function() local x = nil; return x.y end))
local co = coroutine.wrap(function(a) local b = coroutine.yield(a + 1); local c = coroutine.yield(b * 2); return c - 1 end)
print(co(1), co(10), co(68))
local mt = setmetatable({}, { __index = function(_, k) return k .. "!" end, __add = function(a, b) return 67 end, __call = function(self, x) return x * 2 end })
print(mt.kofi, mt + 1, mt(21), tostring(1/0), tostring(0/0) ~= tostring(0/0), math.floor(-3.5), math.tointeger(3.0), 1 < 2, "a" < "b")
goto done
print("skipped")
::done::
local s = 0; for w in ("accra tema kumasi tamale"):gmatch("%a+") do s = s + #w end
print(s, utf8.char(228, 8364), #utf8.char(8364), os.time{year=2026, month=12, day=2, hour=12} > 0, tostring(nil), tonumber("0x10"), tonumber("1e2"), 2^53 == 2^53 + 1)
collectgarbage(); print(collectgarbage("count") > 0, string.pack("<i4", 67):byte(1, -1))
