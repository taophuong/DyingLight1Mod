# Dying Light 1 — Ghi chú kỹ thuật (findings)

Tổng hợp những gì đã khảo sát trực tiếp trên máy, để khỏi phải tìm lại.

## Engine & công cụ
- Game: **Dying Light 1 Enhanced Edition** (Techland Chrome Engine 6). Tên nội bộ thư mục: **`DW`** ("Dying World"), DLC `DW_DLC*`.
- **KHÔNG có framework inject kiểu REFramework** (đó là của game RE Engine/Capcom). Không hook/Lua live tùy biến được như bên RE.
- Có sẵn **`DevTools\DyingLightPlayer.exe`** (bộ công cụ mod chính thức của Techland) + folder loose `DevTools\DW\Data`.
- **DIDE** (mod loader bạn từng cài ở folder D: rác): README gốc ghi rõ *"Enable the in-game developer menu (**not supported for Dying Light**)"* và DL chỉ hỗ trợ *"(partial)"* → trên DL1 DIDE **chỉ load custom pak**, KHÔNG mở được dev menu.

## Cấu trúc .pak (quan trọng)
- File `.pak` là **ZIP chuẩn** → mở/sửa bằng 7-Zip, hoặc `unzip` (có sẵn trong môi trường).
- Game **tự load các `DataN.pak`**; số cao ghi đè số thấp. **`DW\Data3.pak` hiện RỖNG (132 byte)** → đây là **chỗ nhét mod chuẩn**, KHÔNG cần DIDE.
- Base paks ở `H:\...\Dying Light\DW\`: `Data0.pak` (~19MB, chứa config/loot/AI), `Data2.pak` (~67MB, 722 file `.scr`), các `DataXx.pak` ngôn ngữ, `Speech*.pak`.

## File gameplay đã định vị (trong `Data0.pak`)
- **Chỉ số/khởi đầu người chơi:** `data/default_player_setup.scr` — nhưng đây là **setup khởi đầu** (skill mở sẵn, item theo level, tutorial), **KHÔNG phải** số Health/Stamina/Speed để chỉnh.
- **Loot/đồ:** `data/scripts/inventory/*.loot` — `default.loot`, `special.loot` (317KB), `containers.loot`, `item_sets.loot`, `wasteland.loot`…
- **AI/độ khó:** `data/ai/human/human_data_custom_preset_*.dat`.
- **Dev/debug:** `data/quickaccessvarsdefault.scr` dùng cú pháp `Page("QuickAccessVars"){ Alias("Tên","BiếnGốc",...) }` → hệ thống **sysdbg page** của engine (bảng biến live), mặc định chỉ có biến perf (FPS, object count…). FOV là cvar engine; Health/Stamina/Speed là **giá trị gameplay**, không chắc expose ra sysdbg.

## Vì sao 4 giá trị (Health/Stamina/Speed/FOV) không chỉnh live bằng file
- Chúng là **giá trị runtime trong bộ nhớ**, nạp một lần lúc load save từ nhiều file (skill tree Health1/2/3, độ khó…).
- Sửa file `.scr` → chỉ áp dụng khi **load lại save**, và rải rác nhiều nơi → không "live".
- → Cách live đúng: **Cheat Engine** (sửa bộ nhớ) hoặc **Developer Menu native** (nếu bật được — bản Enhanced mới hay bị vá).
- **FOV:** DL1 Enhanced đã có **slider FOV trong Options** → thường khỏi cần tool.

## Thử nghiệm Data3.pak trước đây
1. `unzip` file gốc từ `Data0.pak` → sửa text trong `pak-mods/src/`.
2. Đóng gói lại thành ZIP (nén normal) → đổi đuôi `.pak` → đặt tên `Data3.pak` → bỏ vào `H:\...\DW\`.
3. **Luôn backup `Data3.pak` gốc** (rỗng) trước. Không bao giờ sửa trực tiếp `Data0/Data2.pak`.

## CẬP NHẬT: mod thật của người chơi = `Data6.pak` (không phải Data3)
- Game thật trên H: GIỜ có **`Data6.pak`** (+ `Data4.pak`) và **DIDE loader** (`dsound.dll`+`dide_mod.ini`).
- `Data6.pak` **ghi đè 50 file** gốc: `data/enums/*.def`, `data/skills/*.xml` (gồm `default_levels.xml`,
  `common_skills.xml`, `stamina_skills.xml`…), `data/menu/**/*.xui`, `data/maps/*/*.scr`,
  `data/scripts/inventory*.scr`, các `*.bin` localization.
- Đã extract để đối chiếu: `Custom Dataa/data` (mod) vs `Data Original/data` (gốc).

## Phân tích crash 2026-11-29 (ĐÃ GIẢI — nguyên nhân = MOD, không phải Cheat Engine)
Đây là đính chính: ban đầu mình nghi Cheat Engine, nhưng bằng chứng cho thấy **do mod cũ**:
1. **Dump** `dumps\6.2026.0705.1852-PC-20261129-181656-….dmp`: `ExceptionCode 0xC0000005`
   (ACCESS_VIOLATION), **đọc địa chỉ `0xFFFFFFFFFFFFFFFF`** (con trỏ rác -1), fault trong `ntdll.dll`
   → kiểu hỏng-bộ-nhớ/con-trỏ-rỗng khi đọc dữ liệu thiếu.
2. **Log** `crash_20261129_182616071.log`: lặp 48× `Failed to parse 'default_levels.xml' expected ' or "
   at ln 340, col 51`. Lỗi này **CHỈ** có ở phiên có mod, **không** có ở bất kỳ log cũ nào.
3. File `default_levels.xml` trong `Data0.pak` (gốc) **không hỏng** → file bị parse lỗi là **bản mod đè lên**.
4. **Dòng 340 bản mod**: `<prop n="ZombieChargeAttackImpulseVerticle" v=0.0"/>` — **thiếu dấu nháy mở**
   (`v=0.0"` thay vì `v="0.0"`). Cả file parse hỏng → thiếu data level/skill → đọc field rỗng → crash.
5. Quét toàn mod: **chỉ đúng 1 lỗi cú pháp này**. Đã vá + đóng gói lại `Data6.pak` (2026-11-29).
6. Bài học: mod đời **2025-08** đè game đời **2026-07** → lệch 206 dòng chỉ riêng file này (field cũ/mới
   khác nhau). Nếu còn crash → đối chiếu `Data Original`, **chỉ thêm field thiếu**, giữ nguyên field đã mod.

## Công cụ kiểm tra dump (tái dùng)
`scripts/parse_dump.py` đọc minidump (MDMP): lấy ExceptionCode + ExceptionAddress + map vào module.
[repack.py](../scripts/repack.py) kiểm tra và đóng gói Data6.pak bằng Python. Xem [các lệnh trong README](../README.md#kiểm-tra-và-đóng-gói-data6pak).
