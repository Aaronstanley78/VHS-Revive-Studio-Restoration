VHS REVIVE STUDIO 1.2  -  Analog Tape Restoration Suite (Portable, macOS)
=========================================================================

Restores digitized VHS / S-VHS / Video8 captures - SECAM, PAL and NTSC.

Which version?
--------------
- macOS-AppleSilicon : Macs with an M1, M2, M3, M4 (or later) chip
- macOS-Intel        : Macs with an Intel processor
  (Apple menu > About This Mac shows "Chip" or "Processor")

Requirements: macOS 13 Ventura or later.

Installation
------------
1. Extract the RAR archive (The Unarchiver, Keka or BetterZip open RAR files).
2. Drag "VHS Revive Studio.app" into your Applications folder (or keep it anywhere).
3. The app is not signed with an Apple Developer ID, so macOS blocks it the first time.
   Open the Terminal app and run this command once:

       xattr -dr com.apple.quarantine "/Applications/VHS Revive Studio.app"

   (adjust the path if you placed the app elsewhere). Alternatively: try to open the app,
   then go to System Settings > Privacy & Security and click "Open Anyway".
4. Double-click "VHS Revive Studio".

Presets and logs are stored in ~/Library/Application Support/VHS Revive Studio.
Python, Qt, OpenCV, PyAV and FFmpeg are bundled inside the app.

Keyboard shortcuts use the Command key on macOS (Cmd+I import, Cmd+S save, Cmd+E export).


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
Cmd+I import           Cmd+O open project         Cmd+S save project
Cmd+E export           Mouse wheel zoom            Double-click viewer: fit/100%


Built with Python, Qt (PySide6, LGPL), OpenCV, NumPy, PyAV and FFmpeg (GPL build).
