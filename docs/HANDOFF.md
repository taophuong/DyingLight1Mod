# Dying Light 1 Mod — Bàn giao

[README](../README.md) có các lệnh kiểm tra, đóng gói và cài **Data6.pak**. [Ghi chú kỹ thuật](findings.md) lưu phân tích engine, pak và log crash.

## Trạng thái ngày 2026-11-29

- Nguồn mod nằm trong **Custom Dataa/data**. Bản Steam trên ổ **H:** và bản build có cùng SHA-256. Hai pak đọc được toàn bộ, mỗi pak chứa đủ 50 tệp dữ liệu khớp từng byte với nguồn, năm entry thư mục và **placeholder.file**.
- Lỗi dấu nháy từng làm **default_levels.xml** không nạp được đã được vá. Kiểm tra cú pháp đã chạy thành công cho tất cả 23 tệp XML/XUI trong nguồn. Các XML trong **data/skills** có thể chứa nhiều phần tử cấp cao nhất.
- Ghul Potion hiện kích hoạt bảy buff riêng. Những thay đổi gần nhất về nắm đấm và súng Astronaut đã có trong kho mã và pak. Hai bản **inventory_gen_dlc62.scr** có giá trị khác nhau, chẳng hạn tốc độ bắn và lượng đạn. Giữ đúng đường dẫn của tệp cần sửa.
- [repack.py](../scripts/repack.py) là công cụ đóng gói chính. [repack_data6.py](../scripts/repack_data6.py) chuyển lần đóng gói **default_levels.xml** sang cùng công cụ.
- Cú pháp và nội dung pak đã được kiểm tra. Cần thử trong game để xác nhận hiệu ứng Ghul Potion, nắm đấm và Astronaut.
