"""Verify a macOS app bundle from any OS: architecture of every Mach-O file and resolution of every
non-system dylib it loads (@rpath, @loader_path, @executable_path).

Usage: python check_macho.py "<App>.app" <arm64|x86_64>
"""
import os
import sys

from macholib.MachO import MachO
from macholib.mach_o import LC_RPATH, LC_LOAD_DYLIB, LC_LOAD_WEAK_DYLIB, LC_REEXPORT_DYLIB, CPU_TYPE_NAMES

APP, ARCH = sys.argv[1], sys.argv[2]
EXE_DIR = os.path.join(APP, "Contents", "Resources", "runtime", "bin")
want = {"arm64": "ARM64", "x86_64": "x86_64"}[ARCH]
SYSTEM = ("/usr/lib/", "/System/Library/")

files, bad_arch, unresolved = 0, [], []
for base, _d, names in os.walk(APP):
    for n in names:
        p = os.path.join(base, n)
        if os.path.islink(p) or not os.path.isfile(p):
            continue
        with open(p, "rb") as fh:
            magic = fh.read(4)
        if magic not in (b"\xcf\xfa\xed\xfe", b"\xca\xfe\xba\xbe", b"\xbe\xba\xfe\xca"):
            continue
        try:
            mo = MachO(p)
        except Exception:
            continue
        files += 1
        archs = [CPU_TYPE_NAMES.get(h.header.cputype, str(h.header.cputype)) for h in mo.headers]
        hdr = next((h for h in mo.headers if CPU_TYPE_NAMES.get(h.header.cputype) == want), None)
        if hdr is None:
            bad_arch.append((os.path.relpath(p, APP), archs))
            continue
        rpaths, loads = [], []
        for lc, cmd, data in hdr.commands:
            if lc.cmd == LC_RPATH:
                rpaths.append(data.rstrip(b"\0").decode())
            elif lc.cmd in (LC_LOAD_DYLIB, LC_LOAD_WEAK_DYLIB, LC_REEXPORT_DYLIB):
                loads.append((data.rstrip(b"\0").decode(), lc.cmd == LC_LOAD_WEAK_DYLIB))
        ldir = os.path.dirname(p)

        def subst(s):
            return s.replace("@loader_path", ldir).replace("@executable_path", EXE_DIR)

        for name, weak in loads:
            if name.startswith(SYSTEM) or weak:
                continue
            if name.startswith("@rpath/"):
                ok = any(os.path.exists(os.path.normpath(os.path.join(subst(r), name[7:]))) for r in rpaths)
            else:
                ok = os.path.exists(os.path.normpath(subst(name)))
            if not ok:
                unresolved.append((os.path.relpath(p, APP), name))
print("Mach-O files checked:", files)
print("missing %s slice:" % ARCH, len(bad_arch))
for b in bad_arch[:15]:
    print("   ", b)
print("unresolved libraries:", len(unresolved))
for u in unresolved[:30]:
    print("   ", u)
