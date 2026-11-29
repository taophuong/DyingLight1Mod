import zipfile, shutil, sys, os
try: sys.stdout.reconfigure(encoding="utf-8")
except Exception: pass

LIVE   = "H:/SteamLibrary/steamapps/common/Dying Light/DW/Data6.pak"
FIXED  = "D:/Dying Light mod/Custom Dataa/data/skills/default_levels.xml"
BUILD  = "D:/Dying Light mod/pak-mods/build/Data6.pak"
TARGET = "data/skills/default_levels.xml"

os.makedirs(os.path.dirname(BUILD), exist_ok=True)
with open(FIXED, "rb") as f:
    fixed = f.read()

replaced = False
with zipfile.ZipFile(LIVE, "r") as zin:
    items = zin.infolist()
    with zipfile.ZipFile(BUILD, "w") as zout:
        for it in items:
            data = zin.read(it.filename)
            if it.filename == TARGET:
                data = fixed; replaced = True
            zi = zipfile.ZipInfo(it.filename, date_time=it.date_time)
            zi.compress_type = it.compress_type       # giữ nguyên kiểu nén từng file
            zi.external_attr = it.external_attr
            zi.internal_attr = it.internal_attr
            zi.create_system = it.create_system
            zout.writestr(zi, data)

print("Đã thay default_levels.xml trong pak:", replaced)
print("Số file trong pak mới:", len(items))

# Đưa vào game
shutil.copy(BUILD, LIVE)
print("Đã copy pak mới -> game:", LIVE)

# Kiểm chứng: đọc lại default_levels.xml từ pak mới, xem dòng 340
with zipfile.ZipFile(LIVE, "r") as z:
    txt = z.read(TARGET).decode("utf-8", "replace").splitlines()
print("\nDòng 340 trong pak ĐÃ ĐÓNG GÓI:")
print("  ", txt[339].strip() if len(txt) >= 340 else "(khong co dong 340)")
print("Tổng số dòng:", len(txt))
