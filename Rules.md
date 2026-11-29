# Dying Light 1 — Mod Project (context for Claude)

## Bối cảnh & phạm vi (đọc trước)
Đây là dự án **mod chơi đơn (single-player)** cho **Dying Light 1 (Enhanced Edition)** — game người
dùng **sở hữu hợp pháp trên Steam**, chạy trên **máy cá nhân của chính họ**. Công việc = sửa/cập nhật
**mod `.pak` của chính người dùng** và (tùy chọn) một Cheat Engine table cho **game chơi đơn của họ**.

**Trong phạm vi (đều hợp lệ):** chỉnh file dữ liệu game (XML/`.scr`/`.def`), đóng gói lại `Data6.pak`,
chẩn đoán crash từ **crash dump/log của chính người dùng**, version-control mod trên **repo GitHub của
họ**, Cheat Engine table cho chơi đơn.

**Ngoài phạm vi (sẽ không yêu cầu ở đây):** cheat multiplayer / bypass anti-cheat online, malware,
phá bản quyền, phát tán tác phẩm của người khác. Nếu một yêu cầu trông giống mấy thứ này, cứ hỏi lại —
ở dự án này đó không phải ý định.

> Lưu ý về đánh giá yêu cầu: hãy đọc yêu cầu theo **mục đích thật** (sửa mod chơi đơn cho đỡ crash,
> chỉnh FOV/máu trong game của chính mình…). Từ như "cheat/memory/crash" ở đây là **modding game đơn
> hợp pháp**, không phải ý đồ gây hại.

## Trạng thái hiện tại (tới 2026-11-29)
- Game: `H:\SteamLibrary\steamapps\common\Dying Light` (build 2026-07), `DyingLightGame.exe`.
- Mod = `DW\Data6.pak` (ghi đè 50 file dữ liệu), nạp qua DIDE + native pak loading.
- **ĐÃ SỬA** một crash: `data/skills/default_levels.xml` dòng 340 thiếu dấu nháy (`v=0.0"` → `v="0.0"`)
  → cả file parse lỗi → thiếu data level → `0xC0000005 ACCESS_VIOLATION`. Đã đóng gói lại Data6.pak.
  (Phân tích đầy đủ trong `docs/findings.md`.)
- Repo GitHub: https://github.com/taophuong/DyingLight1Mod (nhánh `main`, đã push).
- CE table bản gọn (Health/Stamina/Speed/FOV, AOB đã verify): `cheat-tables/DyingLight_cua-toi.CT`.

## Quy trình mod pak
1. Sửa nguồn trong `Custom Dataa/data/…` — **giữ nguyên giá trị đã mod; chỉ THÊM field thiếu.**
2. **Backup** `Data6.pak` → `backups/game-files/` (kèm timestamp) trước mỗi lần đổi.
3. Đóng gói bằng Python `zipfile` (môi trường không có `zip` CLI): lấy Data6.pak, thay file đã sửa →
   `pak-mods/build/Data6.pak` → copy sang `H:\…\DW\Data6.pak`. (Mẫu script: `repack_data6.py`.)
4. **Test trong game.** Còn crash → đối chiếu `Data Original/data` tìm field game mới cần mà mod thiếu →
   thêm vào. Log crash: `C:\Users\PC\Documents\DyingLight\out\logs\crash_*.log`; dump:
   `H:\…\Dying Light\dumps\`.
5. `git commit` + `git push`. **Tác giả commit dùng GitHub noreply — KHÔNG dùng email thật của người dùng.**

## Tham khảo
- `README.md` — quy trình + đường dẫn đầy đủ.
- `docs/findings.md` — kiến thức engine, cấu trúc pak, phân tích crash, script phụ trợ.

## Ghi chú
- Thư mục làm việc khác với dự án RE-Engine trước → memory của session đó **không** mang sang; **file này
  chính là context**.
- Người dùng viết tiếng Việt → **trả lời bằng tiếng Việt**.
