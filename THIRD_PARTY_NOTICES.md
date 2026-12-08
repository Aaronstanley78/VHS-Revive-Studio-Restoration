# Third-party notices

The VHS Revive Studio source code is licensed under the MIT License. The portable releases (Windows,
macOS, Linux) bundle the following third-party components, each distributed under its own license. They are
included unmodified as separate programs or dynamically loaded libraries.

| Component | Version | License | Project |
|---|---|---|---|
| CPython (python-build-standalone) | 3.12.8 | Python Software Foundation License | https://www.python.org |
| Qt 6 | 6.12 | LGPL v3 | https://www.qt.io |
| PySide6 / Shiboken6 | 6.9 | LGPL v3 | https://www.qt.io/qt-for-python |
| OpenCV (opencv-python-headless) | 5.1.0 | Apache License 2.0 | https://opencv.org |
| NumPy | 2.5.5 | BSD 3-Clause | https://numpy.org |
| PyAV (with bundled FFmpeg shared libraries) | 19.0.2 | BSD 3-Clause (PyAV), LGPL (FFmpeg libraries) | https://pyav.basswood.io |
| FFmpeg (static build from imageio-ffmpeg) | 7.x | GPL v3 (includes x264 and x265) | https://ffmpeg.org |
| Microsoft Visual C++ Runtime (Windows only) | 14.x | Microsoft redistributable license | https://learn.microsoft.com/cpp |
| ONNX Runtime (DirectML on Windows, CoreML on macOS, CPU on Linux) | 1.23 | MIT License | https://onnxruntime.ai |
| FlatBuffers, Protocol Buffers (ONNX Runtime dependencies) | - | Apache 2.0, BSD 3-Clause | https://github.com/google |
| python-sounddevice | 0.5.6 | MIT License | https://github.com/spatialaudio/python-sounddevice |
| PortAudio (Windows and macOS builds, via sounddevice) | 19.7 | MIT-style PortAudio license | https://www.portaudio.com |
| cffi / pycparser | 2.x / 3.x | MIT / BSD 3-Clause | https://cffi.readthedocs.io |
| Apollo audio restoration model (converted to ONNX) | - | CC BY-SA 4.0 | https://github.com/JusperLee/Apollo |
| 13 OpenModelDB models (converted to ONNX) | - | CC0, MIT, WTFPL, CC BY-NC-SA 4.0 (see `models/MODEL_LICENSES.txt`) | https://openmodeldb.info |

## AI models

Each converted model keeps the license of its original. Models under **CC BY-NC-SA 4.0** may only be used
for non-commercial purposes; their authors, original files and SHA-256 checksums are listed in
`models/MODEL_LICENSES.txt`. No VRNE model is included in 2.0.0; VRNE models trained by users carry the
license written in their model card.

## LGPL components (Qt, PySide6)

Qt and PySide6 are dynamically linked and can be replaced by the user: the libraries are located in
`runtime/Lib/site-packages/PySide6` and `runtime/Lib/site-packages/shiboken6` of the portable package.
The corresponding source code is available from https://download.qt.io and
https://code.qt.io/cgit/pyside/pyside-setup.git.

## GPL component (FFmpeg)

The file `bin/ffmpeg.exe` is an unmodified GPL build of FFmpeg run as a separate process. Its source
code is available from https://ffmpeg.org/download.html and the build scripts from
https://github.com/imageio/imageio-ffmpeg.

## Optional downloads (not included in the archives)

The **NVIDIA CUDA pack** is downloaded from PyPI only when the user asks for it in the AI tab:
`onnxruntime-gpu` (MIT License) and the NVIDIA CUDA runtime, cuBLAS, cuFFT, cuRAND, NVRTC, nvJitLink and cuDNN
wheels, distributed by NVIDIA under the NVIDIA Software License Agreement / CUDA EULA shown on their PyPI pages.
VHS Revive Studio does not redistribute them.
