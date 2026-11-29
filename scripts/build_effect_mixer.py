"""Lap danh muc hieu ung tu du lieu game va dong goi effect_mixer.lua thanh file .CT."""
import os
import re
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DW = r"H:\SteamLibrary\steamapps\common\Dying Light\DW"

# file script hieu luc: ban trong Data6 (data/scripts/) de len ban goc cung ten
files = {}
for pak, prefix in (("Data0.pak", "data/scripts/inventory/"), ("Data6.pak", "data/scripts/")):
    with zipfile.ZipFile(os.path.join(DW, pak)) as z:
        for n in z.namelist():
            if n.startswith(prefix) and n.endswith(".scr"):
                files[n.split("/")[-1]] = z.read(n).decode("utf-8", "replace")

spawns, fxs = {}, set()
for text in files.values():
    for m in re.finditer(r'(?m)^[ \t]*Item\s*\(\s*"([^"]+)"\s*,\s*(\w+)\s*\)[^{;]*\{', text):
        j, depth = m.end(), 1
        while depth:
            depth += {"{": 1, "}": -1}.get(text[j], 0)
            j += 1
        body = text[m.end():j]
        fx = re.search(r'(?m)^\s*ExplosionFx\("([^"]+)"', body)
        dev = re.search(r'(?m)^\s*DeveloperEffect\("([^"]+)"', body)
        if fx:
            fxs.add(fx.group(1))
        if m.group(2) == "CategoryType_Throwable" and (fx or dev):
            parts = []
            if fx:
                parts.append(re.sub(r"(_sequence)?(\.fx)?$", "", fx.group(1)))
            if dev:
                parts.append(dev.group(1))
            spawns.setdefault(" + ".join(parts), []).append(m.group(1))

# moi hieu ung giu mot item dai dien: uu tien ten "Throwable_...", khong phai ban cho AI
catalog = []
for effect, names in spawns.items():
    best = min(names, key=lambda n: (n.startswith("AI_") or "_AI" in n, not n.startswith("Throwable_"), len(n)))
    catalog.append((best, effect))
catalog.sort(key=lambda c: c[1].lower())


def lua_str(s):
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'


elements = [
    ("(giu nguyen)", None), ("(khong co)", ""),
    ("Lua", "Bullet_Shotgun_Incendiary_A"), ("Dien - va cham", "Bullet_Impact"),
    ("Dien - giat", "ZZZZ_Bullet_Arrow_Shock"), ("Doc", "ZZZZ3_Bullet_Bolt_Poison"),
    ("Choang", "ZZZZ3_Bullet_Bolt_Stunning"), ("No (kem phao hoa)", "ZZZZ_Bullet_Arrow_Explode"),
]
vis = ["(giu nguyen)", "Khong", "Mui ten", "Mui ten dien", "Mui ten lua", "Mui ten no", "Ten no",
       "Ten no doc", "Ten no choang", "Ten no va cham", "Dan truong dien"]

lines = ["local SPAWNS = {"]
lines += [f"  {{{lua_str(i)}, {lua_str(e)}}}," for i, e in catalog]
lines += ["}", "local FXS = {" + ", ".join(lua_str(f) for f in sorted(fxs)) + "}"]
lines += ["local ELEMENTS = {" + ", ".join(
    "{" + lua_str(n) + (", " + lua_str(d) if d is not None else "") + "}" for n, d in elements) + "}"]
lines += ["local VIS = {" + ", ".join(lua_str(v) for v in vis) + "}"]

with open(os.path.join(ROOT, "scripts", "effect_mixer.lua"), encoding="utf-8") as f:
    script = f.read()
assert script.count("--@CATALOG@") == 1 and "]]>" not in script
script = "{$lua}\n" + script.replace("--@CATALOG@", "\n".join(lines))

xml = f"""<?xml version="1.0" encoding="utf-8"?>
<CheatTable CheatEngineTableVersion="45">
  <CheatEntries>
    <CheatEntry>
      <ID>3200</ID>
      <Description>"GHEP HIEU UNG cho sung (bang chon) - can Backpack Editor"</Description>
      <VariableType>Auto Assembler Script</VariableType>
      <AssemblerScript><![CDATA[{script}]]></AssemblerScript>
    </CheatEntry>
  </CheatEntries>
</CheatTable>
"""
out = os.path.join(ROOT, "cheat-tables", "effect_mixer.CT")
with open(out, "w", encoding="utf-8", newline="\n") as f:
    f.write(xml)
print(out, "| hieu ung sinh ra:", len(catalog), "| hinh anh no:", len(fxs))
for item, effect in catalog:
    print(f"  {effect:55s} {item}")
