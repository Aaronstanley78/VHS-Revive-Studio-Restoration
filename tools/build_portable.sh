#!/usr/bin/env bash
# Builds the Windows x64 portable package from Linux.
# Requirements: python3 + pip, curl, tar, unzip, mingw-w64 (x86_64-w64-mingw32-gcc / windres), rar (optional)
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
VER="1.2.0"
PYVER="3.12.8"
PYTAG="20241206"
OUT="$ROOT/dist"
PKG="$OUT/VHS Revive Studio"
DL="$OUT/download"

rm -rf "$PKG"; mkdir -p "$PKG/bin" "$PKG/user/presets" "$DL/wheels"

# 1. Standalone CPython for Windows
if [ ! -f "$DL/python.tar.gz" ]; then
  curl -L -o "$DL/python.tar.gz" \
    "https://github.com/astral-sh/python-build-standalone/releases/download/${PYTAG}/cpython-${PYVER}+${PYTAG}-x86_64-pc-windows-msvc-install_only.tar.gz"
fi
tar -xzf "$DL/python.tar.gz" -C "$OUT" && mv "$OUT/python" "$PKG/runtime"
R="$PKG/runtime"
rm -rf "$R/Lib/test" "$R/Lib/idlelib" "$R/Lib/tkinter" "$R/Lib/turtledemo" "$R/Lib/ensurepip" \
       "$R/tcl" "$R/include" "$R/libs" "$R/Scripts"
find "$R" -name "*.pdb" -delete
rm -f "$R"/DLLs/_test*.pyd "$R"/DLLs/_tkinter.pyd "$R"/DLLs/tcl86t.dll "$R"/DLLs/tk86t.dll

# 2. Windows wheels
pip download --only-binary=:all: --platform win_amd64 --python-version 3.12 --implementation cp \
  -d "$DL/wheels" -r "$ROOT/requirements.txt" imageio-ffmpeg
SP="$R/Lib/site-packages"
pip install --no-deps --no-compile --target "$SP" --platform win_amd64 --python-version 3.12 \
  --implementation cp --only-binary=:all: "$DL"/wheels/pyside6_essentials*.whl "$DL"/wheels/shiboken6*.whl \
  "$DL"/wheels/numpy*.whl "$DL"/wheels/opencv*.whl "$DL"/wheels/av-*.whl
rm -rf "$SP/pip" "$SP"/pip-*.dist-info

# 3. Trim Qt to Core / Gui / Widgets / Svg
Q="$SP/PySide6"
rm -f "$Q"/*.exe "$Q"/*.pyi
rm -rf "$Q"/{doc,glue,include,lib,metatypes,qml,resources,scripts,typesystems,translations}
rm -rf "$Q"/plugins/{designer,qmltooling,sqldrivers,networkinformation,tls,vectorimageformats,generic,platforminputcontexts}
rm -f "$Q"/plugins/imageformats/qpdf.dll
rm -f "$Q"/Qt6Designer*.dll "$Q"/Qt6Help.dll "$Q"/Qt6Labs*.dll "$Q"/Qt6Lottie*.dll "$Q"/Qt6Qml*.dll \
      "$Q"/Qt6Quick*.dll "$Q"/Qt6Test.dll "$Q"/Qt6UiTools.dll "$Q"/Qt6Sql.dll "$Q"/Qt6Network.dll \
      "$Q"/Qt6Concurrent.dll "$Q"/Qt6DBus.dll "$Q"/Qt6Xml.dll
for m in QtQml QtQuick QtQuickControls2 QtQuickWidgets QtQuickTest QtDesigner QtHelp QtUiTools QtSql QtTest \
         QtNetwork QtConcurrent QtDBus QtXml QtLabsStyleKit QtQmlFeatures; do rm -f "$Q/$m.pyd"; done
find "$SP" -name "__pycache__" -prune -exec rm -rf {} +

# 4. FFmpeg (static GPL build shipped in the imageio-ffmpeg wheel)
rm -rf "$DL/iff"; mkdir -p "$DL/iff"
unzip -q -o "$DL"/wheels/imageio_ffmpeg*win_amd64.whl -d "$DL/iff"
cp "$DL"/iff/imageio_ffmpeg/binaries/ffmpeg-win*.exe "$PKG/bin/ffmpeg.exe"

# 5. Application + launcher
cp -r "$ROOT/app" "$PKG/app"; find "$PKG/app" -name "__pycache__" -prune -exec rm -rf {} +
( cd "$ROOT/launcher"
  x86_64-w64-mingw32-windres launcher.rc -O coff -o "$OUT/launcher.res"
  x86_64-w64-mingw32-gcc -O2 -municode -mwindows -s -o "$PKG/VHS Revive Studio.exe" launcher.c "$OUT/launcher.res" )
printf '@echo off\r\ncd /d "%%~dp0"\r\n"runtime\\python.exe" "app\\main.py" %%*\r\npause\r\n' > "$PKG/Launch (debug console).bat"
cp "$ROOT/docs/PORTABLE_README.txt" "$PKG/README.txt"

# 6. Archive
cd "$OUT"
if command -v rar >/dev/null; then
  rar a -m5 -ma5 -md256m -s -r -idq "VHS_Revive_Studio_${VER%.0}_Portable_x64.rar" "VHS Revive Studio"
else
  zip -qr9 "VHS_Revive_Studio_${VER%.0}_Portable_x64.zip" "VHS Revive Studio"
fi
echo "Done: $OUT"
