# Dying Light 1 Mod

Workspace mod chơi đơn cho **Dying Light 1 Enhanced Edition** trên Steam. Dữ liệu mod nằm trong **Custom Dataa/data** và được nạp qua **DW/Data6.pak**. Các bảng Cheat Engine là công cụ riêng để thử hiệu ứng hoặc chỉnh chỉ số khi đang chơi.

## Trạng thái hiện tại

- **Ghul Potion** áp dụng bảy nhóm buff trong 600 giây. Các nhóm có cấu hình biểu tượng HUD riêng trong [mod_buffs.xml](<Custom Dataa/data/skills/mod_buffs.xml>).
- **Nắm đấm và súng Astronaut** đã có các thay đổi về sát thương và hiệu ứng trúng đòn trong những commit gần nhất. Hai tệp **inventory_gen_dlc62.scr** ở hai đường dẫn trong pak có thông số riêng.
- **Data6.pak** đang cài và bản build khớp với 50 tệp dữ liệu trong repo. Cú pháp XML/XUI và nội dung pak đã được kiểm tra trên máy. Các hiệu ứng gameplay cần kiểm tra trong game.
- Xem [ghi chú bàn giao](docs/HANDOFF.md) và [phân tích crash](docs/findings.md) để biết những thay đổi trước đó.

## Kiểm tra và đóng gói Data6.pak

Cần Python 3.10 trở lên. Chạy lệnh trong thư mục dự án.

| Việc cần làm | Lệnh |
| --- | --- |
| Kiểm tra cú pháp XML/XUI trong nguồn | `python scripts/repack.py --check` |
| Đóng gói một tệp vừa sửa | `python scripts/repack.py data/skills/mod_buffs.xml` |
| Đóng gói toàn bộ nguồn mod | `python scripts/repack.py --all` |
| Đối chiếu bản build với toàn bộ nguồn | `python scripts/repack.py --check --base "pak-mods/build/Data6.pak"` |
| Cài bản build đã kiểm tra vào game | `python scripts/repack.py --deploy` |

- Mặc định, script lấy pak nền từ bản Steam đang cài hoặc từ bản build có thời gian sửa mới hơn để nối tiếp các thay đổi chưa cài. Dùng **--base** để chỉ định pak nền, chẳng hạn một bản backup.
- Bản build mặc định nằm ở **pak-mods/build/Data6.pak**. Dùng **--output** để ghi một bản thử riêng và **--live** khi Steam nằm ở đường dẫn khác.
- Khi đóng gói, script giữ các entry ngoài danh sách cập nhật, giữ kiểu nén của các entry cũ, rồi đọc lại pak tạo ra trước khi thay bản build. **--all** đưa toàn bộ nguồn vào pak nền và giữ các entry chỉ có trong pak nền.
- Khi cài, hãy thoát game trước. Script đọc lại bản build, sao lưu pak đang cài vào **backups/game-files/** và thay bằng bản đã kiểm tra.
- Khi xử lý crash, đối chiếu với **Data Original/data** và giữ các giá trị đã mod. Lỗi cú pháp sẽ báo đường dẫn, dòng và cột. Xem log mới trong **Documents/DyingLight/out/logs/** khi cần kiểm tra hành vi trong game.

## Đường dẫn trên máy hiện tại

| Nội dung | Đường dẫn |
| --- | --- |
| Game Steam | `H:\SteamLibrary\steamapps\common\Dying Light` |
| Mod đang cài | `H:\SteamLibrary\steamapps\common\Dying Light\DW\Data6.pak` |
| Save và log | `C:\Users\PC\Documents\DyingLight\out` |
| Bản sao dữ liệu gốc dùng đối chiếu | `Data Original/data` |
| Bản sao lưu save và pak | `backups/saves` và `backups/game-files` |

## Công cụ thử trong game

- **DyingLight_cua-toi.CT** trong thư mục **cheat-tables** là bảng chỉ số dành cho bản game đã thử trước đây. FOV cũng có sẵn trong Options.
- **effect_mixer.CT** là bảng thử hiệu ứng. Nguồn tạo bảng là [build_effect_mixer.py](scripts/build_effect_mixer.py) và [effect_mixer.lua](scripts/effect_mixer.lua).
- Các bảng **.CT** có thể chạy Lua. Sao lưu save và kiểm tra nội dung bảng trước khi mở trong Cheat Engine.

[Repository trên GitHub](https://github.com/taophuong/DyingLight1Mod)
