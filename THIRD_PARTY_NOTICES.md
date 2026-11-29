# Third-party notices

The VHS Revive Studio source code is licensed under the MIT License. The portable Windows release
bundles the following third-party components, each distributed under its own license. They are
included unmodified as separate programs or dynamically loaded libraries.

| Component | Version | License | Project |
|---|---|---|---|
| CPython (python-build-standalone) | 3.12.8 | Python Software Foundation License | https://www.python.org |
| Qt 6 | 6.12 | LGPL v3 | https://www.qt.io |
| PySide6 / Shiboken6 | 6.12.0 | LGPL v3 | https://www.qt.io/qt-for-python |
| OpenCV (opencv-python-headless) | 5.1.0 | Apache License 2.0 | https://opencv.org |
| NumPy | 2.5.5 | BSD 3-Clause | https://numpy.org |
| PyAV (with bundled FFmpeg shared libraries) | 19.0.2 | BSD 3-Clause (PyAV), LGPL (FFmpeg libraries) | https://pyav.basswood.io |
| FFmpeg (static build from imageio-ffmpeg) | 7.x | GPL v3 (includes x264 and x265) | https://ffmpeg.org |
| Microsoft Visual C++ Runtime | 14.x | Microsoft redistributable license | https://learn.microsoft.com/cpp |

## LGPL components (Qt, PySide6)

Qt and PySide6 are dynamically linked and can be replaced by the user: the libraries are located in
`runtime/Lib/site-packages/PySide6` and `runtime/Lib/site-packages/shiboken6` of the portable package.
The corresponding source code is available from https://download.qt.io and
https://code.qt.io/cgit/pyside/pyside-setup.git.

## GPL component (FFmpeg)

The file `bin/ffmpeg.exe` is an unmodified GPL build of FFmpeg run as a separate process. Its source
code is available from https://ffmpeg.org/download.html and the build scripts from
https://github.com/imageio/imageio-ffmpeg.
