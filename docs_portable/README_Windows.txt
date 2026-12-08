VHS REVIVE STUDIO 2.1.0  -  Analog Tape Restoration Suite (Portable)
===================================================================

Captures and restores VHS / S-VHS / Video8 tapes - SECAM, PAL and NTSC.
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
5. Mark a range with I / O (optional), open the EXPORT tab, choose the
   format and resolution, click RENDER NOW.


NEW IN 2.1
----------
LEFT RAIL: ten categories (Video Restoration, Tape Doctor, Auto Restore, AI
  Restoration, Color, Audio, Video Scopes, Advanced Tools, Batch, Export).
AUDIO: Prepare A/B, Play, then switch A (original) / B (restored) live.
TAPE DOCTOR: measures the audio/video offset when it can; "Apply audio delay".
AI tab: optional NVIDIA CUDA pack (2.5 GB download on request), optional
  OpenCL for Spatial Denoise (Measure first).
Heavy presets render much faster (cache sized to the chain).


NEW IN 2.0  -  ADVANCED ANALOG RECOVERY
-------------------------------------
TAPE DOCTOR (tab DOCTOR): click "Analyse Clip". 23 defects are measured on
  extracts of the whole tape, with level and confidence, a quality score,
  the probable standard and field order. "Save Diagnostic Report" writes it
  as HTML, PDF, text or JSON.
AUTO RESTORE (same tab): Light, Balanced, Heavy or Archive Preservation.
  Preview shows it in the viewer, Apply keeps it (Ctrl+Z undoes it).
NEW FILTERS: Advanced Tracking Repair, Luma / Chroma Ghost Removal, Chroma
  Dropout Repair, Freeze Frame Repair, VHS Halo Removal, Anti-Ringing,
  Deblocking, Debanding, Film Grain Preservation, Black & White Recovery.
  Deinterlace now offers double rate (50p / 59.94p) and automatic field order.
SCENES button: finds the cuts; temporal filters never mix two shots.
SCOPES button: waveform, RGB parade, vectorscope, histograms.
MASKS and KEYFRAMES: under every filter. Draw a rectangle, ellipse or free
  shape on the picture to limit the filter to an area; turn on "Animate" to
  change a setting over time.
COMPARE: T = original / restored, H = split direction, Snapshot >
  Comparison saves both pictures side by side.
AUDIO section: hiss, clicks, crackle, hum (50/60 Hz + harmonics), EQ,
  loudness, limiter, delay, wow & flutter, Apollo AI, with waveform,
  spectrogram, meters and before / after extracts.
BATCH section: restore a whole folder with one preset or Auto Restore.
  Sources are never overwritten; failed files are listed in the report.
EXPORT: profiles (archive, editing, YouTube...), AV1, DNxHR, hardware
  encoders (tested, automatic fallback), frame rate, size estimate and a
  restoration report next to each video.
AI tab: hardware, AI device, models, measured speed estimate.
  VRNE (VHS Revive Neural Engine): no model is included yet; the filter
  stays hidden until a trained and validated model is installed.
UNDO / REDO: Ctrl+Z / Ctrl+Y.  AUTO-SAVE: every 3 minutes (gear button);
  after a crash the program offers to restore the last auto-save.
Projects and presets from 1.x open unchanged.
Guides: docs folder of the project on GitHub (VHS, audio, AI, VRNE training).


CAPTURE
-------
Click CAPTURE at the top of the window to transfer a tape to the computer.
Works with any capture device Windows sees: Dazzle DVC, Pinnacle, Hauppauge,
Elgato, ezcap, AVerMedia, Roxio, generic USB 2.0 grabbers, PCI tuner cards,
HDMI capture devices... Install the device driver first.
  1. Connect the VCR (yellow composite or S-Video + red/white audio).
  2. Choose the video device, its audio input, the video input socket and
     the TV standard (SECAM tapes: choose SECAM; set the driver to SECAM
     with "Driver settings" if it offers it).
  3. Press PREVIEW, check the picture and the audio meters (peaks around
     -12 dB, never in the red).
  4. Choose Interlaced (as on the tape, best for later QTGMC restoration)
     or Progressive, the resolution (SD, HD, Full HD, 2K, 4K), the folder
     and optionally "Stop after" with the length of the tape.
  5. Press RECORD, start the tape. Press STOP at the end.
The file is FFV1 (lossless) video with 24-bit PCM audio in a .mov file,
about 25 to 30 GB per hour in SD. Watch the "Dropped" counter: it should
stay at 0 (close other programs, use a fast drive, capture in SD).
Telecine: "Inverse telecine" rebuilds the original 24 fps film frames of
cinema films on tape (NTSC 3:2 to 23.976p, PAL 2:2 to 25p).
Apollo AI audio: after the capture, the Apollo model restores the sound
(less hiss, cleaner highs). The original sound can be kept as a second
audio track. Apollo is fast on a graphics card, slow on the CPU only.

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


AI MODELS FROM OPENMODELDB (PREVIEW AND EXPORT)
-----------------------------------------------
The "AI Model (OpenModelDB)" filter in the Restore tab runs a VHS restoration / upscaling model on
every frame, in the preview and in the export. Pick the model in the drop-down list:
  - All 13 VHS models of openmodeldb.info are included (pre-converted to ONNX) and work
    immediately and offline: no download, no conversion. Fast ones: 2x-LiveActionV1-SPAN,
    1x-AzuMPEG, 1x-BleedOut-Compact, the "Small" NES / Sega models. The ESRGAN, RealPLKSR and
    OmniSR models are heavy: use a graphics card.
  - "Import file" accepts other .onnx, .pth or .safetensors models; OpenModelDB files are
    recognised automatically by their checksum.
The models run on the graphics card through DirectML (NVIDIA, AMD or Intel), or on the CPU.
Presets: "AI restoration - 2x LiveAction SPAN (fast)" and "AI restoration - 2x VHS2HD".
Model licenses: see models/MODEL_LICENSES.txt.


BUILT-IN AI ENGINE (NVAI-OPEN)
------------------------------
The Export tab offers an AI stage after the restoration:
  - SeedVR2 AI restoration (720p / 1080p / source size)
  - RelayVSR x2 AI upscale (long videos are split and joined automatically)
Nothing to install by hand: the first time an AI stage is used (or with "Install AI Engine"),
VHS Revive Studio downloads NVAI-open from GitHub, sets it up silently in the ai_engine folder,
starts it in the background, downloads the model it needs and stops it when you quit.
Needs: internet for the first setup, about 10 GB of disk space plus 2.5 to 9 GB per model,
an NVIDIA or AMD graphics card with 8 GB or more of video memory. An existing NVAI-open
installation is detected and used.


VHSIFY: DIGITAL VIDEO TO VHS
----------------------------
The reverse of restoration. Choose a "VHSify" preset (PAL, NTSC, Worn rental tape, 90s camcorder)
or enable the VHSify filter: SD 4:3 frame, VHS resolution and colour bleed, tape noise, line jitter,
head-switching band, dropouts, tracking noise, PLAY / REC / camcorder date display, and the cassette
sound on export (hiss, band-limiting, flutter).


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
