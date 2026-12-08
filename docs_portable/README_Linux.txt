VHS REVIVE STUDIO 1.2  -  Analog Tape Restoration Suite (Portable, Linux x64)
==============================================================================

Restores digitized VHS / S-VHS / Video8 captures - SECAM, PAL and NTSC.
No installation needed: extract the folder anywhere and run:

    ./vhs-revive-studio

Optional: add the program to your application menu (no root needed):

    ./install-desktop-entry.sh            (./install-desktop-entry.sh --remove to undo)

Requirements
------------
- 64-bit Linux (x86_64) with glibc 2.28 or newer: Ubuntu 20.04+, Debian 10+, Linux Mint 20+,
  Fedora 29+, openSUSE Leap 15.3+, Arch, Manjaro ...
- An X11 or Wayland desktop session.
- Qt needs the XCB cursor library, missing on some minimal installs:
      Debian / Ubuntu / Mint : sudo apt install libxcb-cursor0
      Fedora                 : sudo dnf install xcb-util-cursor
      Arch / Manjaro         : sudo pacman -S xcb-util-cursor
  If the window does not appear, start ./vhs-revive-studio from a terminal to see the message.

Python, Qt, OpenCV, PyAV and FFmpeg are bundled in this folder.


QUICK START
-----------
1. Click IMPORT (or drag & drop video files onto the window).
2. Pick a PRESET in the RESTORE tab, e.g. "SECAM VHS - Standard".
3. Compare the result in the viewer (Split / Side by Side / Difference).
   Drag the orange split handle to wipe between original and restored.
4. Fine-tune any filter in the RESTORATION CHAIN (toggle, reorder, adjust).
5. Mark a range with I / O (optional), open the EXPORT tab, choose the
   format and resolution, click RENDER NOW.


RESTORATION FILTERS
-------------------
Line Jitter / TBC .......... software time-base correction of wobbly lines
Head-Switching Noise ....... masks / repairs the torn band at the bottom
Dropout Removal ............ removes white/black tape-dropout streaks
Deinterlace ................ QTGMC-style motion compensated (Placebo..Draft),
                             motion-adaptive, edge-adaptive, blend, double
SECAM Chroma Restoration ... "fire" & sparkle removal, Db/Dr line-alternation
                             smoothing, colour bleed, chroma delay
Chroma Cleanup (PAL/NTSC) .. chroma denoise, chroma shift, rainbow/dot-crawl
Image Stabilizer ........... removes picture bounce and weave
Brightness Flicker ......... global or regional (4x4) flicker removal
Temporal Denoise ........... motion-adaptive multi-frame noise reduction
Spatial Denoise ............ non-local means / bilateral / median
Colour Restoration ......... auto white balance, fade correction, saturation
Levels & Tone .............. black/white point, gamma, contrast, 16-235
Detail Enhance ............. luma-only sharpening tuned for VHS softness
Crop & Resize .............. border mask/crop, DVD, square-pixel, HD, 1080p


SUPPORTED INPUT
---------------
Any video FFmpeg can read: AVI, MP4, MKV, MOV, WMV, VOB, MPG, TS/M2TS, DV,
and retro game video such as LucasArts SAN/SNM, Bink, Smacker, RoQ, VQA,
Sega FILM, PlayStation STR, FLIC and many more (100+ formats).
DVD VOB files are indexed on import for exact frame-accurate seeking.


EXPORT FORMATS
--------------
H.264 MP4 (recommended), H.265 MP4,
Apple ProRes MOV (422 Proxy, LT, 422, 422 HQ, 4444, 4444 XQ),
HuffYUV AVI (HuffYUV / FFVHuff, YUV and RGB variants),
MagicYUV AVI (YUV 4:2:2 / 4:2:0 / 4:4:4, YUVA, RGB, RGBA, Grayscale),
FFV1 MKV (lossless archive).
Resolutions: Source, 720x576, 1280x720, 1920x1080, 3840x2160
(Fit with black bars / Crop to fill / Stretch, 4:3 or 16:9 picture).
Audio: keep, tape hiss reduction,
50/60 Hz hum removal, loudness normalization.


KEYBOARD SHORTCUTS
------------------
Space play/pause        Left/Right step 1 frame     Shift+Left/Right 10 frames
Home/End start/end      I / O set In / Out          1-5 viewer modes
Ctrl+I import           Ctrl+O open project         Ctrl+S save project
Ctrl+E export           Mouse wheel zoom            Double-click viewer: fit/100%


FOLDERS
-------
app/       program code          runtime/   bundled Python runtime
bin/       FFmpeg encoder        user/      your presets and error log

Built with Python, Qt (PySide6, LGPL), OpenCV, NumPy, PyAV and FFmpeg (GPL build).
