import sys, struct
try: sys.stdout.reconfigure(encoding="utf-8")
except Exception: pass

path = sys.argv[1]
f = open(path, "rb")

def rd(off, n):
    f.seek(off); return f.read(n)

hdr = rd(0, 32)
sig, ver, nstreams, dirrva = struct.unpack_from("<4sIII", hdr, 0)
print("Signature:", sig, "| streams:", nstreams)
if sig != b"MDMP":
    print("Khong phai minidump hop le"); sys.exit(0)

dirs = {}
d = rd(dirrva, nstreams*12)
for i in range(nstreams):
    stype, dsize, rva = struct.unpack_from("<III", d, i*12)
    dirs[stype] = (dsize, rva)

EXC_CODES = {
 0xC0000005:"ACCESS_VIOLATION (truy cap bo nho sai)",
 0xC0000374:"HEAP_CORRUPTION (hong heap)",
 0xC00000FD:"STACK_OVERFLOW",
 0xC000001D:"ILLEGAL_INSTRUCTION (lenh may khong hop le)",
 0xC0000096:"PRIVILEGED_INSTRUCTION",
 0x80000003:"BREAKPOINT",
 0xE06D7363:"C++ EXCEPTION",
 0xC0000409:"STACK_BUFFER_OVERRUN",
}

# ---- Module list (type 4) ----
mods = []
if 4 in dirs:
    _, rva = dirs[4]
    nmod = struct.unpack_from("<I", rd(rva,4),0)[0]
    arr = rd(rva+4, nmod*108)
    for i in range(nmod):
        base, size = struct.unpack_from("<QI", arr, i*108)
        nameRva = struct.unpack_from("<I", arr, i*108+20)[0]
        lnb = rd(nameRva,4)
        if len(lnb) < 4: continue
        ln = struct.unpack_from("<I", lnb,0)[0]
        name = rd(nameRva+4, ln).decode("utf-16-le", "replace")
        mods.append((base, size, name))

def module_of(addr):
    for base,size,name in mods:
        if base <= addr < base+size:
            return name, addr-base
    return None, None

# ---- Exception stream (type 6) ----
if 6 in dirs:
    _, rva = dirs[6]
    es = rd(rva, 168)
    tid = struct.unpack_from("<I", es, 0)[0]
    # MINIDUMP_EXCEPTION starts at offset 8
    code, flags = struct.unpack_from("<II", es, 8)
    excRec, excAddr = struct.unpack_from("<QQ", es, 16)
    nparams = struct.unpack_from("<I", es, 32)[0]
    params = struct.unpack_from("<15Q", es, 40)
    print("\n========= NGUYEN NHAN CRASH =========")
    print(f"Ma loi (ExceptionCode): 0x{code:08X}  -> {EXC_CODES.get(code,'(khong ro)')}")
    print(f"Dia chi gay loi (ExceptionAddress): 0x{excAddr:016X}")
    mname, moff = module_of(excAddr)
    if mname:
        print(f"  => Nam trong module: {mname}  (offset +0x{moff:X})")
    else:
        print(f"  => KHONG nam trong module nao da nap (dia chi la, co the bo nho da bi hong/ghi de)")
    if code == 0xC0000005 and nparams>=2:
        rw = {0:"doc",1:"ghi",8:"thuc thi (DEP)"}.get(params[0], str(params[0]))
        print(f"  Kieu truy cap: {rw}  tai dia chi 0x{params[1]:016X}")
        tname,_=module_of(params[1])
        print(f"  Vung bi truy cap thuoc: {tname or '(khong thuoc module nao)'}")
else:
    print("Khong co Exception stream")

# ---- quick look: is faulting module the game dll or a driver? ----
print("\n(Mot so module lien quan:)")
for base,size,name in mods:
    low=name.lower()
    if any(k in low for k in ("gamedll","engine_x64","nvwgf","nvd3d","nvcuda","amdxc","ntdll","kernelbase","dyinglight")):
        print(f"  {name}  base=0x{base:X} size=0x{size:X}")
