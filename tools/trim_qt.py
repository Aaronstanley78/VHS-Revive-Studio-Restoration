"""Trim a PySide6 installation to the Qt modules VHS Revive Studio needs (Linux and macOS).

Keeps QtCore / QtGui / QtWidgets / QtSvg, the platform-integration plugins and every Qt library
those binaries load (dependency closure computed from the ELF / Mach-O headers), and deletes the rest.

Usage: python trim_qt.py <site-packages> <linux|macos>
"""
import os
import re
import shutil
import subprocess
import sys

SP, PLAT = sys.argv[1], sys.argv[2]
PS = os.path.join(SP, "PySide6")
QT = os.path.join(PS, "Qt")
KEEP_MODULES = {"QtCore", "QtGui", "QtWidgets", "QtSvg", "QtSvgWidgets", "QtDBus", "QtOpenGL"}
KEEP_PLUGINS = {"platforms", "imageformats", "iconengines", "platformthemes", "platforminputcontexts",
                "xcbglintegrations", "wayland-decoration-client", "wayland-graphics-integration-client",
                "wayland-shell-integration", "styles", "generic"}


def is_binary(p):
    try:
        with open(p, "rb") as fh:
            head = fh.read(4)
    except OSError:
        return False
    return head in (b"\x7fELF", b"\xcf\xfa\xed\xfe", b"\xca\xfe\xba\xbe", b"\xce\xfa\xed\xfe")


def deps(path):
    """Names of the Qt libraries a binary loads."""
    out = set()
    if PLAT == "linux":
        r = subprocess.run(["readelf", "-d", path], capture_output=True, text=True)
        for m in re.finditer(r"\(NEEDED\).*\[(.+?)\]", r.stdout):
            name = m.group(1)
            if name.startswith("libQt6") or name.startswith("libicu") or name.startswith("libshiboken") \
                    or name.startswith("libpyside"):
                out.add(name)
    else:
        from macholib.MachO import MachO
        try:
            mo = MachO(path)
        except Exception:
            return out
        for h in mo.headers:
            for _lc, _cmd, data in h.commands:
                if isinstance(data, bytes) and b"Qt" in data:
                    s = data.rstrip(b"\0").decode("utf-8", "replace")
                    m = re.search(r"(Qt\w+)\.framework", s)
                    if m:
                        out.add(m.group(1))
    return out


def lib_index():
    """Map library name -> path inside Qt/lib."""
    idx = {}
    lib = os.path.join(QT, "lib")
    for name in os.listdir(lib):
        p = os.path.join(lib, name)
        if PLAT == "linux":
            idx[name] = p
        elif name.endswith(".framework"):
            idx[name[:-10]] = p
    return idx


def framework_binary(fw):
    name = os.path.basename(fw)[:-10]
    for cand in (os.path.join(fw, "Versions", "A", name), os.path.join(fw, name)):
        if os.path.isfile(cand):
            return cand
    return None


def main():
    # 1. python modules
    for f in os.listdir(PS):
        p = os.path.join(PS, f)
        if f.endswith(".pyi"):
            os.remove(p)
            continue
        m = re.match(r"(Qt\w+)\.(abi3\.so|cpython.*\.so|pyd)$", f)
        if m and m.group(1) not in KEEP_MODULES:
            os.remove(p)
    for d in ("qml", "translations", "metatypes", "libexec", "doc", "include", "typesystems", "glue",
              "scripts", "resources"):
        for base in (PS, QT):
            shutil.rmtree(os.path.join(base, d), ignore_errors=True)
    for f in os.listdir(PS):
        if f.endswith((".exe", ".app")) or f in ("designer", "assistant", "linguist", "lupdate", "lrelease",
                                                  "qmlls", "qmllint", "qmlformat", "balsam", "balsamui",
                                                  "uic", "rcc", "qmlcachegen", "qmltyperegistrar"):
            p = os.path.join(PS, f)
            shutil.rmtree(p, ignore_errors=True) if os.path.isdir(p) else os.remove(p)
    # 2. plugins
    plug = os.path.join(QT, "plugins")
    for d in os.listdir(plug):
        if d not in KEEP_PLUGINS:
            shutil.rmtree(os.path.join(plug, d), ignore_errors=True)
    shutil.rmtree(os.path.join(plug, "imageformats", "libqpdf.so"), ignore_errors=True)
    for f in ("libqpdf.so", "libqpdf.dylib"):
        p = os.path.join(plug, "imageformats", f)
        if os.path.exists(p):
            os.remove(p)
    # 3. dependency closure over everything that remains outside Qt/lib
    idx = lib_index()
    roots = []
    for base, _dirs, files in os.walk(PS):
        if base.startswith(os.path.join(QT, "lib")):
            continue
        for f in files:
            p = os.path.join(base, f)
            if is_binary(p):
                roots.append(p)
    for base, _dirs, files in os.walk(os.path.join(SP, "shiboken6")):
        for f in files:
            p = os.path.join(base, f)
            if is_binary(p):
                roots.append(p)
    needed, todo = set(), []
    for r in roots:
        todo += list(deps(r))
    while todo:
        n = todo.pop()
        if n in needed or n not in idx:
            continue
        needed.add(n)
        target = idx[n]
        b = framework_binary(target) if PLAT == "macos" else target
        if b:
            todo += list(deps(b))
    removed = 0
    for n, p in idx.items():
        if n not in needed and ("Qt" in n):
            shutil.rmtree(p, ignore_errors=True) if os.path.isdir(p) else os.remove(p)
            removed += 1
    missing = set()
    for r in roots:
        for n in deps(r):
            if n not in idx:
                missing.add((os.path.relpath(r, SP), n))
    print("kept Qt libraries: %d, removed: %d" % (len(needed), removed))
    print("kept:", ", ".join(sorted(needed)))
    unresolved = [m for m in missing if m[1].startswith(("libQt6", "Qt"))]
    if unresolved:
        print("UNRESOLVED:", unresolved[:20])


main()
