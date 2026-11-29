"""Dong goi lai Data6.pak: backup -> thay file -> build -> (tuy chon) deploy.

  python scripts/repack.py data/menu/scr/menuingame.xui [file khac...]
  python scripts/repack.py --deploy          # chi chep ban build vao game
"""
import hashlib, os, shutil, subprocess, sys, time, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIVE = r"H:\SteamLibrary\steamapps\common\Dying Light\DW\Data6.pak"
BUILD = os.path.join(ROOT, "pak-mods", "build", "Data6.pak")
SRC = os.path.join(ROOT, "Custom Dataa")
BACKUP = os.path.join(ROOT, "backups", "game-files")


def md5(path):
    with open(path, "rb") as f:
        return hashlib.md5(f.read()).hexdigest()


def backup(path, stamp):
    dst = os.path.join(BACKUP, f"{os.path.basename(path)}.{stamp}.bak")
    shutil.copy2(path, dst)
    print("backup:", dst)


def build(targets):
    new = {}
    for t in targets:
        with open(os.path.join(SRC, t), "rb") as f:
            new[t] = f.read()
    tmp = BUILD + ".tmp"
    with zipfile.ZipFile(LIVE) as zin, zipfile.ZipFile(tmp, "w") as zout:
        missing = set(new) - set(zin.namelist())
        if missing:
            sys.exit(f"Khong co trong pak: {missing}")
        for it in zin.infolist():
            data = new.get(it.filename, zin.read(it.filename))
            zout.writestr(it, data, compress_type=it.compress_type)
    with zipfile.ZipFile(LIVE) as a, zipfile.ZipFile(tmp) as b:
        assert b.testzip() is None
        assert a.namelist() == b.namelist()
        changed = [n for n in a.namelist() if a.read(n) != b.read(n)]
        assert all(b.read(n) == d for n, d in new.items())
    os.replace(tmp, BUILD)
    print("build:", BUILD, "| entry thay doi:", changed)


def deploy():
    tasks = subprocess.run(["tasklist"], capture_output=True, text=True, errors="replace").stdout
    if "DyingLightGame.exe" in tasks:
        sys.exit("Game dang chay - thoat game roi chay lai voi --deploy.")
    backup(LIVE, time.strftime("%Y%m%d-%H%M%S"))
    shutil.copy2(BUILD, LIVE)
    assert md5(BUILD) == md5(LIVE)
    print("da deploy vao game:", LIVE)


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--deploy"]
    if args:
        build([a.replace("\\", "/") for a in args])
    if "--deploy" in sys.argv:
        deploy()
    elif not args:
        sys.exit(__doc__)
