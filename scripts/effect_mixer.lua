-- Ghep hieu ung cho sung (chi choi don). File nguon cua cheat-tables/effect_mixer.CT,
-- build bang: python scripts/build_effect_mixer.py
-- Cach lam: sua ban khai bao cua MOT loai dan (CUSTOM) roi cho sung dung loai dan do.
-- Moi thay doi nam trong bo nho, bo tick hoac thoat game la mat.
if syntaxcheck then return end
[ENABLE]
local CUSTOM = "ZZZZ3_Bullet_ToyGun_Twins"
local O_GUNBULLET, O_ELEMOBJ, O_ELEMTYPE, O_FX, O_VIS, O_SPAWN = 0x6E8, 0x88, 0x90, 0xA8, 0xB8, 0xC8

--@CATALOG@

local function fail(msg) showMessage(msg) error(msg) end
local function descName(d)
  if not d or d < 0x10000 then return nil end
  local p = readQword(d + 0x18)
  if p and p > 0x10000 then return readString(p, 80) end
end

local base = readQword("ItemEditData+8")
if not base or base == 0 then
  fail("Chua co du lieu: bat Backpack Editor, vao game va leo len mot be mat, roi tick lai.")
end
local tbl = base - 0x18
local count, arr = readInteger(tbl + 8), readQword(tbl)
if not count or count < 1 or count > 100000 or not arr then fail("Bang item khong hop le") end
local byName, guns = {}, {}
for i = 0, count - 1 do
  local d = readQword(arr + i * 8)
  local n = descName(d)
  if n then
    byName[n] = d
    if n:find("Firearm") and not n:find("_AI$") and not n:find("Craftplan") then guns[#guns + 1] = n end
  end
end
local bullet = byName[CUSTOM]
if not bullet then fail("Khong thay dan " .. CUSTOM) end

-- chuoi cua game: { con tro ky tu, do dai (4 byte), suc chua (4 byte) }
local function validString(slot)
  local obj = readQword(slot)
  if not obj or obj < 0x10000 then return false end
  local len = readInteger(obj + 8)
  if len == 0 then return true end
  if not len or len > 200 then return false end
  local s = readString(readQword(obj), 200)
  return s ~= nil and #s == len
end
if not validString(bullet + O_FX) or not validString(bullet + O_SPAWN) then
  fail("Cau truc dan khac voi du kien (game da cap nhat?). Khong ghi gi.")
end

-- khong giai phong cac chuoi nay: game co the con dang tro toi
MIX_STRINGS = (MIX_STRINGS and MIX_STRINGS.pid == getOpenedProcessID()) and MIX_STRINGS
  or { pid = getOpenedProcessID() }
local function gameString(s)
  if MIX_STRINGS[s] then return MIX_STRINGS[s] end
  local m = allocateMemory(32 + #s)
  if not m then fail("Khong cap phat duoc bo nho") end
  writeQword(m, m + 16)
  writeInteger(m + 8, #s)
  writeInteger(m + 12, #s)
  writeString(m + 16, s)
  writeBytes(m + 16 + #s, 0)
  MIX_STRINGS[s] = m
  return m
end

local saved, timer = nil, nil
local function stopTimer()
  if timer then timer.destroy() timer = nil end
end
local function stillThere(d, n) return descName(d) == n end

local function restore()
  stopTimer()
  if not saved then return end
  if stillThere(bullet, CUSTOM) then
    writeQword(bullet + O_ELEMOBJ, saved.elemObj)
    writeInteger(bullet + O_ELEMTYPE, saved.elemType)
    writeQword(bullet + O_FX, saved.fx)
    writeInteger(bullet + O_VIS, saved.vis)
    writeQword(bullet + O_SPAWN, saved.spawn)
  end
  for _, g in ipairs(saved.guns) do
    if stillThere(g.d, g.n) then writeQword(g.d + O_GUNBULLET, g.old) end
  end
  saved = nil
end

-- giao dien
local form = createForm(false)
form.Caption = "Ghep hieu ung cho sung"
form.Width = 760
form.Height = 640
local function label(text, x, y)
  local l = createLabel(form) l.Caption = text l.Left = x l.Top = y return l
end
local function combo(items, x, y)
  local c = createComboBox(form)
  c.Left = x c.Top = y c.Width = 360
  for _, s in ipairs(items) do c.Items.add(s) end
  c.ItemIndex = 0
  return c
end

label("1. Hieu ung sinh ra khi trung (chon nhieu: luan phien tung cai)", 10, 8)
local boxes = {}
local half = math.ceil(#SPAWNS / 2)
for i, e in ipairs(SPAWNS) do
  local b = createCheckBox(form)
  b.Caption = e[2]
  b.Left = (i <= half) and 10 or 385
  b.Top = 30 + ((i - 1) % half) * 20
  boxes[i] = b
end
local y = 40 + half * 20

label("2. Hinh anh no tai diem trung", 10, y)
local fxItems = { "(giu nguyen)" }
for _, f in ipairs(FXS) do fxItems[#fxItems + 1] = f end
local fxBox = combo(fxItems, 250, y - 4)

label("3. Nguyen to", 10, y + 30)
local elemItems = {}
for _, e in ipairs(ELEMENTS) do elemItems[#elemItems + 1] = e[1] end
local elemBox = combo(elemItems, 250, y + 26)

label("4. Kieu duong dan", 10, y + 60)
local visBox = combo(VIS, 250, y + 56)

label("Doi hieu ung luan phien moi (ms)", 10, y + 90)
local msEdit = createEdit(form)
msEdit.Left = 250 msEdit.Top = y + 86 msEdit.Width = 80 msEdit.Text = "300"

label("Ten sung (cach nhau dau phay)", 10, y + 120)
local gunEdit = createEdit(form)
gunEdit.Left = 250 gunEdit.Top = y + 116 gunEdit.Width = 360

local pick = createButton(form)
pick.Caption = "Them sung..." pick.Left = 620 pick.Top = y + 114 pick.Width = 110
pick.OnClick = function()
  local list = createStringlist()
  for _, n in ipairs(guns) do list.add(n) end
  local idx, s = showSelectionList("Chon sung", "Danh sach sung", list, false)
  if idx and idx >= 0 then
    gunEdit.Text = (gunEdit.Text == "" and "" or gunEdit.Text .. ", ") .. list[idx]
  end
  list.destroy()
end

local status = label("", 10, y + 190)

-- sung ngoai bang (vd Firearm_Rifle_Astronaut): tim theo ten trong bo nho
local function scanFind(name)
  local function pattern(bytes)
    local t = {}
    for i = 1, #bytes do t[i] = string.format("%02X", bytes[i]) end
    return table.concat(t, " ")
  end
  local nb = { name:byte(1, -1) }
  nb[#nb + 1] = 0
  local r = AOBScan(pattern(nb))
  if not r then return nil end
  local found
  for i = 0, math.min(r.Count, 40) - 1 do
    local s = tonumber(r[i], 16)
    local pb = {}
    for k = 0, 7 do pb[#pb + 1] = (s >> (8 * k)) & 0xFF end
    local r2 = AOBScan(pattern(pb))
    if r2 then
      for j = 0, math.min(r2.Count, 200) - 1 do
        local d = tonumber(r2[j], 16) - 0x18
        if descName(d) == name then
          local bn = descName(readQword(d + O_GUNBULLET))
          if bn and bn:find("Bullet") then found = d end
        end
      end
      r2.destroy()
    end
    if found then break end
  end
  r.destroy()
  return found
end

local function apply()
  restore()
  local targets, report = {}, {}
  for part in gunEdit.Text:gmatch("[^,]+") do
    local n = part:match("^%s*(.-)%s*$")
    if n ~= "" then
      local d = byName[n] or scanFind(n)
      local old = d and readQword(d + O_GUNBULLET)
      local bn = old and descName(old)
      if bn and bn:find("Bullet") then
        targets[#targets + 1] = { n = n, d = d, old = old }
      else
        report[#report + 1] = "Khong tim thay sung hop le: " .. n
      end
    end
  end
  if #targets == 0 then
    showMessage((#report > 0 and table.concat(report, "\n") .. "\n" or "") .. "Hay nhap ten sung.")
    return
  end

  local donor
  local elem = ELEMENTS[elemBox.ItemIndex + 1]
  if elem and elem[2] and elem[2] ~= "" then
    donor = byName[elem[2]]
    if not donor then showMessage("Khong thay dan mau " .. elem[2]) return end
  end

  saved = {
    elemObj = readQword(bullet + O_ELEMOBJ), elemType = readInteger(bullet + O_ELEMTYPE),
    fx = readQword(bullet + O_FX), vis = readInteger(bullet + O_VIS),
    spawn = readQword(bullet + O_SPAWN), guns = {},
  }
  if donor then
    writeQword(bullet + O_ELEMOBJ, readQword(donor + O_ELEMOBJ))
    writeInteger(bullet + O_ELEMTYPE, readInteger(donor + O_ELEMTYPE))
  elseif elem and elem[2] == "" then
    writeQword(bullet + O_ELEMOBJ, 0)
    writeInteger(bullet + O_ELEMTYPE, 0xFFFFFFFF)
  end
  if fxBox.ItemIndex > 0 then writeQword(bullet + O_FX, gameString(FXS[fxBox.ItemIndex])) end
  if visBox.ItemIndex > 0 then writeInteger(bullet + O_VIS, visBox.ItemIndex - 1) end

  local chosen = {}
  for i, b in ipairs(boxes) do
    if b.Checked then
      local item = SPAWNS[i][1]
      if byName[item] then
        chosen[#chosen + 1] = gameString(item)
      else
        report[#report + 1] = "Game khong nap item " .. item .. " (van thu)"
        chosen[#chosen + 1] = gameString(item)
      end
    end
  end
  if #chosen > 0 then writeQword(bullet + O_SPAWN, chosen[1]) end
  if #chosen > 1 then
    local k = 1
    timer = createTimer(nil, false)
    timer.Interval = math.max(50, tonumber(msEdit.Text) or 300)
    timer.OnTimer = function()
      if not stillThere(bullet, CUSTOM) then stopTimer() return end
      k = k % #chosen + 1
      writeQword(bullet + O_SPAWN, chosen[k])
    end
    timer.Enabled = true
  end

  for _, t in ipairs(targets) do
    writeQword(t.d + O_GUNBULLET, bullet)
    saved.guns[#saved.guns + 1] = t
  end
  status.Caption = string.format("Da ap dung cho %d sung, %d hieu ung sinh ra khi trung.", #targets, #chosen)
  if #report > 0 then showMessage(table.concat(report, "\n")) end
end

local ok = createButton(form)
ok.Caption = "Ap dung" ok.Left = 250 ok.Top = y + 150 ok.Width = 120
ok.OnClick = apply
local undo = createButton(form)
undo.Caption = "Khoi phuc" undo.Left = 385 undo.Top = y + 150 undo.Width = 120
undo.OnClick = function() restore() status.Caption = "Da tra ve mac dinh." end

form.Height = y + 230
form.show()
MIX_CLOSE = function() restore() form.destroy() end
[DISABLE]
if MIX_CLOSE then MIX_CLOSE() MIX_CLOSE = nil end
