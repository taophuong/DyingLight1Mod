# Dying Light mod — Project

Workspace cá nhân để mod **Dying Light 1 (Enhanced Edition)**. Mục tiêu hiện tại: tinh chỉnh
**live trong game** (Health, Stamina, Speed; FOV đã có sẵn trong Options) bằng **Cheat Engine table**,
lưu/nạp config riêng — **không cần build lại `.pak`, không cần thoát/vào game mỗi lần**.

> ⚠️ Dùng cho **chơi đơn (single-player)**. Sao lưu save trước khi nghịch cheat (lệnh cheat có thể làm hỏng quest).

## Đường dẫn quan trọng
- **Game thật (Steam):** `H:\SteamLibrary\steamapps\common\Dying Light` — có `DyingLightGame.exe`.
- **Folder rác, BỎ QUA:** `D:\SteamLibrary\steamapps\common\Dying Light` (bản leftover, không chạy được, Steam không quản lý).
- **Save của người chơi:** `C:\Users\PC\Documents\DyingLight\out\`
- **Repo GitHub:** https://github.com/taophuong/DyingLight1Mod

## 🔧 MOD PAK — quy trình chính (Custom `Data6.pak`)

Mod của bạn = **`Data6.pak`** (ghi đè 50 file data của game). Game tự load `DataN.pak` trong
`DW\` (số cao đè số thấp); loader **DIDE** (`dsound.dll` + `dide_mod.ini`) cũng có trên H:.

### Thư mục làm việc
- `Custom Dataa/data/…` — **NGUỒN MOD của bạn** (đã extract từ Data6.pak). **SỬA Ở ĐÂY.**
- `Data Original/data/…` — bản **GỐC** của game, chỉ để **đối chiếu** khi thiếu field.
- `pak-mods/build/Data6.pak` — pak **thành phẩm** sau khi đóng gói.

### Nguyên tắc (theo yêu cầu)
- **Giữ nguyên mọi field/giá trị đã mod.** Chỉ **thêm field THIẾU** (so với Original) để hết crash.
- **Backup trước MỖI lần đổi** → `backups/game-files/` (kèm timestamp).
- Chỉ đụng tới `Custom Dataa`; đối chiếu `Data Original` **nếu bị crash**.

### Quy trình đóng gói (môi trường KHÔNG có `zip` → dùng Python)
1. Sửa file trong `Custom Dataa/data/…`.
2. **Backup** `Data6.pak` đang chạy (`cp` sang `backups/game-files/` + timestamp).
3. Đóng gói: lấy `Data6.pak` gốc, **thay đúng (các) file đã sửa** → ghi ra `pak-mods/build/Data6.pak`
   (giữ nguyên 49 file còn lại + kiểu nén). Script: `scratchpad/repack_data6.py` (zipfile).
4. Copy `build/Data6.pak` → `H:\…\DW\Data6.pak`.
5. **Vào game test.** Còn crash → mở log `Documents\DyingLight\out\logs\crash_*.log`, đối chiếu
   `Data Original` tìm field thiếu → thêm vào Custom → lặp lại từ bước 2.
6. `git commit` + `git push` lên repo.

### Lịch sử sửa lỗi
- **2026-11-29 — Crash `0xC0000005 ACCESS_VIOLATION` (đọc con trỏ `-1`).**
  Nguyên nhân: mod cũ (2025-08) đè bản game mới (2026-07); `data/skills/default_levels.xml`
  **dòng 340 thiếu dấu nháy mở** (`v=0.0"` → đúng là `v="0.0"`) → **cả file parse lỗi** → game
  thiếu dữ liệu level/skill → đọc field rỗng → crash. **Đã vá dòng 340 + đóng gói lại `Data6.pak`.**
  (Chẩn đoán từ dump `dumps\…181656….dmp` + log — KHÔNG phải do Cheat Engine.)

## Cấu trúc thư mục
```
Dying Light mod/
├── README.md              ← file này
├── Custom Dataa/data/     ← NGUỒN MOD (Data6.pak đã extract) — SỬA Ở ĐÂY
├── Data Original/data/    ← bản GỐC game — chỉ để đối chiếu field thiếu
├── pak-mods/
│   ├── src/               ← file rời đang sửa (nếu cần)
│   └── build/             ← Data6.pak thành phẩm sau đóng gói
├── backups/
│   ├── saves/             ← sao lưu save gốc trước khi cheat
│   └── game-files/        ← sao lưu Data6.pak + file gốc trước mỗi lần ghi đè
├── cheat-tables/          ← các file .CT (gồm DyingLight_cua-toi.CT bản riêng)
├── docs/
│   └── findings.md        ← ghi chú kỹ thuật đã khám phá
└── tools/                 ← ghi chú Cheat Engine / trainer / DevTools
```

## Hướng làm hiện tại (CE Table — live)
1. Tải CE Table cho Dying Light (ưu tiên bản **Enhanced Edition**, tác giả **STN**).
2. **Paste file `.CT` vào `cheat-tables/`.**
3. **Báo Claude đường dẫn file `.CT`** → Claude đọc & kiểm tra mã Lua bên trong (an toàn) rồi mới khuyên mở.
4. Mở CE (đã cài) → Open Process → `DyingLightGame.exe` → mở file `.CT`.
5. Claude sẽ **gói lại thành bảng riêng của bạn**: slider Health/Stamina/Speed + phím tắt + lưu config.

## Vì sao KHÔNG sửa file .scr để làm 4 giá trị này
Health/Stamina/Speed là **giá trị runtime** (nạp lúc load save, rải rác ở file skill/độ khó) → sửa file
**không có hiệu lực live**, phải reload. Vì vậy dùng **Cheat Engine** (sửa thẳng bộ nhớ) mới "live" được.
Mod kiểu `.pak` để dành cho loot/item (xem `docs/findings.md`).

## An toàn
- File `.CT` chứa **mã Lua tự chạy** → luôn để Claude soi trước khi chạy.
- Trainer `.exe`: chỉ tải nguồn uy tín; antivirus hay báo nhầm.
- Luôn **backup save** (`backups/saves/`) trước khi bật cheat.

## Nguồn tham khảo
- Cheat Engine (chính thức): https://cheatengine.org
- CE Table Enhanced Edition (STN): https://www.gamepressure.com/download/dying-light-cheat-table-ct-for-cheat-engine-v13022022-mod/zf146d0
- CE Table (Infinite Health/Stamina): https://vgtimes.com/games/dying-light/files/20094-.html
- FLiNG Trainer (+27, Super Speed): https://www.gamepressure.com/download/dying-light-v1490-27-trainer/zd13e40
