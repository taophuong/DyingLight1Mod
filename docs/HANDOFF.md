# Dying Light 1 Mod — Ghi chú nối tiếp (handoff)

Tài liệu để tiếp tục công việc ở phiên làm việc sau. Chi tiết thêm: `README.md`, `docs/findings.md`.

## Dự án là gì
Mod **chơi đơn** cho **Dying Light 1 (Enhanced Edition)** — game sở hữu trên Steam, chạy trên máy
cá nhân. Nội dung: sửa/cập nhật **mod `.pak` của người dùng**, chẩn đoán crash từ **log/dump của chính
họ**, và version-control mod trên **GitHub của họ**.

## Đường dẫn
- Game: `H:\SteamLibrary\steamapps\common\Dying Light` (build 2026-07), `DyingLightGame.exe`
- Mod đang chạy: `DW\Data6.pak` (ghi đè 50 file dữ liệu), nạp qua DIDE + native pak loading
- Project: `D:\Dying Light mod`
- Repo: https://github.com/taophuong/DyingLight1Mod (nhánh `main`)
- Log crash: `C:\Users\PC\Documents\DyingLight\out\logs\crash_*.log`
- Dump: `H:\…\Dying Light\dumps\`

## Thư mục làm việc
- `Custom Dataa/data/` — **nguồn mod** (sửa ở đây; **giữ giá trị đã mod, chỉ thêm field thiếu**)
- `Data Original/data/` — bản **gốc** game (đối chiếu khi crash)
- `pak-mods/build/` — `Data6.pak` thành phẩm
- `backups/game-files/` — backup `Data6.pak` theo timestamp
- `cheat-tables/DyingLight_cua-toi.CT` — CE table bản gọn (Health/Stamina/Speed/FOV, AOB đã verify)

## Đã làm (2026-11-29)
- **Vá crash:** `data/skills/default_levels.xml` dòng 340 thiếu dấu nháy (`v=0.0"` → `v="0.0"`) →
  đóng gói lại `Data6.pak`, đã deploy vào game. Chẩn đoán từ dump (`0xC0000005`, đọc con trỏ `-1`,
  fault trong `ntdll`) + log — chi tiết `docs/findings.md`.
- Dựng repo git + push commit đầu (`844a6ce`).
- Dựng CE table bản gọn đã verify AOB khớp game.

## Quy trình đóng gói pak
1. Sửa trong `Custom Dataa/data/`.
2. **Backup** `Data6.pak` → `backups/game-files/` (kèm timestamp).
3. Đóng gói bằng **Python `zipfile`** (môi trường không có `zip` CLI): lấy `Data6.pak`, thay file đã
   sửa → `pak-mods/build/Data6.pak` → copy sang `H:\…\DW\Data6.pak`. Mẫu: `repack_data6.py`.
4. **Test game.** Còn crash → đối chiếu `Data Original` tìm field thiếu → thêm (giữ field đã mod).
5. `git commit` + `git push`. Tác giả commit dùng **GitHub noreply**, không dùng email thật.

## Việc tiếp theo / để mở
- **Đang chờ người dùng test game** sau khi vá dòng 340.
- Nếu còn crash: diff `Custom Dataa` vs `Data Original` để tìm **field game mới cần mà mod cũ thiếu**,
  bổ sung (giữ nguyên field đã mod) → đóng gói lại → commit.
- Người dùng viết tiếng Việt → **trả lời bằng tiếng Việt**.
