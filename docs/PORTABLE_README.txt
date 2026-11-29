VHS REVIVE STUDIO 1.0  -  Analog Tape Restoration Suite (Portable)
===================================================================

Restores digitized VHS / S-VHS / Video8 captures - SECAM, PAL and NTSC.
No installation needed: extract the folder anywhere (USB stick, D:\, ...)
and double-click "VHS Revive Studio.exe".

Requirements: Windows 10/11 64-bit. A multi-core CPU is recommended
(rendering runs several frames in parallel).


QUICK START
-----------
1. Click IMPORT (or drag & drop video files onto the window).
2. Pick a PRESET in the RESTORE tab, e.g. "SECAM VHS - Standard".
3. Compare the result in the viewer (Split / Side by Side / Difference).
   Drag the orange split handle to wipe between original and restored.
4. Fine-tune any filter in the RESTORATION CHAIN (toggle, reorder, adjust).
5. Mark a range with I / O (optional), open the EXPORT tab, click RENDER NOW.


RESTORATION FILTERS
-------------------
Line Jitter / TBC .......... software time-base correction of wobbly lines
Head-Switching Noise ....... masks / repairs the torn band at the bottom
Dropout Removal ............ removes white/black tape-dropout streaks
Deinterlace ................ motion-adaptive, edge-adaptive, blend, double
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


EXPORT FORMATS
--------------
H.264 MP4 (recommended), H.265 MP4, ProRes 422 HQ MOV (editing),
FFV1 MKV (lossless archive). Audio: keep, tape hiss reduction,
50/60 Hz hum removal, loudness normalization.


KEYBOARD SHORTCUTS
------------------
Space play/pause        Left/Right step 1 frame     Shift+Left/Right 10 frames
Home/End start/end      I / O set In / Out          1-5 viewer modes
Ctrl+I import           Ctrl+O open project         Ctrl+S save project
Ctrl+E export           Mouse wheel zoom            Double-click viewer: fit/100%


FOLDERS
-------
app\       program code          runtime\   bundled Python runtime
bin\       FFmpeg encoder        user\      your presets and error log

If the program does not start, run "Launch (debug console).bat" to see the error.

Built with Python, Qt (PySide6, LGPL), OpenCV, NumPy and FFmpeg (GPL build).
