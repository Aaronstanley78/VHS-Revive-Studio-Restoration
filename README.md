<p align="center">
  <img src="docs/images/banner.png" alt="VHS Revive Studio" width="100%">
</p>

<p align="center">
  <a href="../../releases/latest"><img src="https://img.shields.io/badge/download-portable%20x64-ff8a3d?style=flat-square" alt="Download"></a>
  <img src="https://img.shields.io/badge/platform-Windows%2010%20%7C%2011-3dd6c6?style=flat-square" alt="Platform">
  <img src="https://img.shields.io/badge/python-3.12-5aa9ff?style=flat-square" alt="Python">
  <img src="https://img.shields.io/badge/GUI-Qt%206%20(PySide6)-c084fc?style=flat-square" alt="Qt">
  <img src="https://img.shields.io/badge/license-MIT-9aa3b2?style=flat-square" alt="License">
</p>

<p align="center">
  <b>Desktop restoration software for digitized analog video tapes.</b><br>
  Removes dropouts, line jitter, SECAM colour fire, tape noise, flicker and colour fading
  from VHS, S-VHS and Video8 captures, with a live before/after viewer and parallel rendering.
</p>

---

## Overview

VHS Revive Studio is a portable, non-destructive restoration tool designed for the defects that are
specific to analog consumer tape. It is built around a professional restoration workflow: a chain of
specialised filters, a comparison viewer with a draggable wipe, a frame-accurate timeline, presets per
video standard and a render queue.

Particular attention has been given to **SECAM** recordings (France, Eastern Europe, Middle East),
whose colour faults ("fire", line-alternating chroma, heavy bleeding) are poorly handled by generic
video tools.

<p align="center">
  <img src="docs/images/screenshot_split.png" alt="Main window - split comparison view" width="100%">
  <br><sub>Main window: media bin, split before/after viewer, timeline and the restoration chain.</sub>
</p>

## Before and after

<p align="center">
  <img src="docs/images/before_after.png" alt="Before and after restoration" width="100%">
</p>

<p align="center">
  <img src="docs/images/detail_zoom.png" alt="Detail view" width="100%">
  <br><sub>Synthetic SECAM test clip: dropouts, chroma fire, tape noise, comb artefacts and colour bleed removed.</sub>
</p>

## Features

### Restoration chain

| Filter | Category | What it does |
|---|---|---|
| Line Jitter / TBC | Geometry | Software time-base correction: realigns jagged, wobbling scan lines (per field, iterative, optional left-edge lock) |
| Head-Switching Noise | Geometry | Masks, mirror-repairs or crops the torn band at the bottom of the frame |
| Dropout Removal | Defects | Temporal + spatial detection of oxide-loss streaks, repaired from neighbouring frames or inpainted in moving areas |
| Deinterlace | Geometry | QTGMC-style motion-compensated deinterlacing (11 speed presets, Placebo to Draft), motion-adaptive, edge-adaptive (ELA), field blend or line doubling |
| SECAM Chroma Restoration | Color | Fire and sparkle removal, Db/Dr line-alternation smoothing, luma-guided bleed reduction, chroma delay |
| Chroma Cleanup (PAL / NTSC) | Color | Luma-guided chroma denoise, chroma shift, temporal rainbow / dot-crawl suppression |
| Image Stabilizer | Geometry | Removes vertical bounce and horizontal weave by smoothing the global motion path |
| Brightness Flicker | Tone | Global or regional (4x4 grid) luminance flicker removal |
| Temporal Denoise | Noise | Motion-adaptive multi-frame averaging without ghosting |
| Spatial Denoise | Noise | Non-local means, bilateral or median |
| Colour Restoration | Color | Auto white balance, per-channel fade correction, temperature, tint, saturation (temporally smoothed) |
| Levels & Tone | Tone | Black / white point, gamma, contrast, brightness, 16-235 expansion |
| Detail Enhance | Detail | Luma-only unsharp mask with noise threshold and horizontal emphasis for VHS softness |
| Crop & Resize | Output | Border mask or crop, DVD, square-pixel 4:3, HD, Full HD and 1080p pillarbox |

Every filter can be enabled, bypassed, reordered and reset. Temporal filters see the output of the
filters placed before them, and every stage is cached so stepping through frames stays responsive.

### QTGMC-style deinterlacing

The QTGMC-style mode follows the approach of the well-known QTGMC script: every field is bobbed to full
height with edge-directed interpolation, the neighbouring fields are motion-compensated onto the current
one with dense optical flow, and the results are blended with per-pixel confidence weights. A
halo-limited sharpening step restores detail, and an optional source-match mode keeps the original lines
of the displayed field untouched. It is an independent implementation built into the application, not
the AviSynth / VapourSynth script, so no external plugins are needed.

<p align="center">
  <img src="docs/images/deinterlace_comparison.png" alt="Deinterlacing comparison" width="100%">
  <br><sub>Moving object on an interlaced test clip: QTGMC-style output is free of combing and stair-stepping.</sub>
</p>

| QTGMC preset | Temporal radius | Motion search | Speed |
|---|---|---|---|
| Placebo, Very Slow | 2 | Optical flow, high quality | Slowest |
| Slower, Slow | 2 | Optical flow, fast | Slow |
| Medium, Fast | 1 | Optical flow, fast | Medium |
| Faster to Ultra Fast | 1 | Optical flow, ultra fast | Fast |
| Draft | 0 | None (edge-directed bob only) | Fastest |

### Presets

- SECAM VHS - Standard
- SECAM VHS - Heavy damage
- SECAM VHS - Best quality (QTGMC)
- PAL VHS - Standard
- NTSC VHS - Standard
- Light clean (good tape)
- Retro game video (FMV)
- Archive master (no deinterlace)
- Bypass (no processing)

Custom presets can be saved from the current chain and are stored next to the program.

### Viewer and workflow

- Five viewing modes: Restored, Original, Split (draggable wipe), Side by Side, Difference (x4 heat map)
- Zoom and pan (mouse wheel, double-click for fit / 100 %)
- Timeline with thumbnail strip, In / Out range and playhead, frame-accurate stepping and playback
- Drag and drop import, multiple clips per project, per-clip settings
- Projects saved as `.vhsr` files (JSON)
- Snapshot of the restored frame to PNG
- Automatic detection of resolution, frame rate, standard (625 / 525 lines), codec, scan type and audio

<p align="center">
  <img src="docs/images/screenshot_restore_chain.png" alt="Restoration chain and filter parameters" width="49%">
  <img src="docs/images/screenshot_side_by_side_export.png" alt="Side by side view and export settings" width="49%">
</p>

<p align="center">
  <img src="docs/images/screenshot_difference.png" alt="Difference view" width="49%">
  <img src="docs/images/screenshot_start.png" alt="Start screen" width="49%">
</p>

### Export

| Format | Codec variants | Use |
|---|---|---|
| H.264 MP4 | - | Recommended for viewing and sharing |
| H.265 / HEVC MP4 | - | Smaller files at the same quality |
| Apple ProRes MOV | 422 Proxy, 422 LT, 422, 422 HQ, 4444, **4444 XQ** | Editing in NLE software; 4444 XQ for the highest quality master |
| HuffYUV AVI | HuffYUV YUV 4:2:2 (classic), HuffYUV RGB 24-bit, HuffYUV RGBA 32-bit, FFVHuff YUV 4:2:0, FFVHuff YUV 4:2:2, FFVHuff YUV 4:4:4, FFVHuff RGB | Lossless, compatible with the classic HuffYUV VfW codec |
| MagicYUV AVI | YUV 4:2:2 (M8Y2), YUV 4:2:0 (M8Y0), YUV 4:4:4 (M8Y4), YUVA 4:4:4:4 (M8YA), RGB (M8RG), RGBA (M8RA), Grayscale (M8G0) | Fast lossless intermediate, compatible with the MagicYUV codec |
| FFV1 MKV | - | Mathematically lossless archive master |

HuffYUV and MagicYUV offer a choice of prediction method (median for the smallest files, left for the
fastest encoding). AVI exports carry uncompressed PCM audio.

| Resolution | Use |
|---|---|
| Source (chain output) | Keeps the size produced by the restoration chain |
| 720x576 | SD / DVD PAL, flagged as 4:3 |
| 1280x720 | HD 720p |
| 1920x1080 | Full HD 1080p |
| 3840x2160 | 4K UHD |

When a resolution is selected, the picture aspect (4:3, 16:9 anamorphic or square pixels) and the
scaling mode can be chosen: **Fit** keeps the whole picture with black bars (pillarbox), **Crop to fill**
fills the frame by trimming the top and bottom, **Stretch** fills the frame without preserving the shape.
Scaling uses Lanczos resampling and the correct display aspect ratio is written to the file.

- Parallel rendering: the selected range is split into segments rendered by several processes, then joined without re-encoding
- Export resolution selector (Source, 720x576, 1280x720, 1920x1080, 3840x2160) with Fit / Crop / Stretch scaling
- Quality (CRF) and encoder speed controls, In / Out range or whole clip
- Audio: keep track, tape hiss reduction, 50 / 60 Hz mains hum removal, loudness normalization (EBU R128)
- Render queue with progress, speed, remaining time, cancel and log

## Download

Get the portable build from the [Releases](../../releases/latest) page:

1. Download `VHS_Revive_Studio_1.2_Portable_x64.rar`
2. Extract it anywhere (internal drive, external drive, USB stick)
3. Run `VHS Revive Studio.exe`

No installation and no administrator rights are required. Python, Qt, OpenCV and FFmpeg are bundled.
If the program does not start, run `Launch (debug console).bat` to see the error message.

### System requirements

| | Minimum | Recommended |
|---|---|---|
| OS | Windows 10 64-bit | Windows 11 64-bit |
| CPU | 4 cores | 8 cores or more |
| RAM | 4 GB | 8 GB or more |
| Disk | 500 MB + space for renders | SSD |

Rendering speed for a standard-definition capture with the full SECAM preset is roughly 2 to 5 frames
per second per process; the parallel renderer multiplies this by the number of worker processes.

## Quick start

1. Click **Import** (or drop video files onto the window).
2. Choose a preset in the **Restore** tab, for example *SECAM VHS - Standard*.
3. Inspect the result in the viewer; drag the orange handle to wipe between original and restored.
4. Adjust filters in the restoration chain. Double-click a parameter to reset it.
5. Mark a range with **I** and **O** (optional), open the **Export** tab, choose the format and
   resolution, then click **Render Now**.

### Keyboard shortcuts

| Key | Action | Key | Action |
|---|---|---|---|
| Space | Play / pause | I / O | Set In / Out point |
| Left / Right | Previous / next frame | Shift + Left / Right | Jump 10 frames |
| Home / End | Go to In / Out | 1 to 5 | Viewer mode |
| Ctrl + I | Import | Ctrl + O | Open project |
| Ctrl + S | Save project | Ctrl + E | Export |

## Supported input

VHS Revive Studio opens any video FFmpeg can read. Files are decoded with the most reliable backend for
their format: OpenCV for common containers, and a frame-indexed FFmpeg decoder (PyAV) for everything
else. The frame-indexed decoder scans the file once on import, which gives an exact frame count and
frame-accurate seeking even in DVD VOB files and transport streams.

| Group | Examples |
|---|---|
| Common video | AVI, MP4, M4V, MKV, MOV, WMV, ASF, FLV, WebM, OGV / OGM, 3GP, RM / RMVB, MXF, NUT, Y4M, IVF, raw H.264 / HEVC / MPEG-2, GIF |
| DVD, camcorder, broadcast | VOB, MPG / MPEG, M2P, M2V, TS, M2TS, MTS, TOD, MOD, DV, HDV, VRO, EVO, DAT (VCD), WTV, DVR-MS |
| Retro game and multimedia | LucasArts SAN / SNM (SMUSH), Bink (BIK), Smacker (SMK), id RoQ, Westwood VQA, Sega FILM / CPK, PlayStation STR, Interplay MVE, Autodesk FLIC (FLI / FLC), DXA, id CIN, Sierra VMD, EA (WVE, VP6, UV, MAD), Xbox XMV, Nintendo THP, Cryo HNM, 4X Movie, Gremlin GDV, Tiertex SEQ, Deluxe Paint ANM, Escape RPL, Bethesda VID, and more |

Codecs include MPEG-1/2/4, H.264, HEVC, VP8/9, AV1, DV, HuffYUV, FFV1, Lagarith, MJPEG, Cinepak, Indeo,
Smacker, RoQ, VQA, SANM and many other legacy codecs. Files with an unknown extension can still be
dropped onto the window: they are opened if FFmpeg recognises a video stream. The decoder used for a
clip is shown in the Clip Information panel.

## Running from source

```bash
git clone https://github.com/<your-account>/vhs-revive-studio.git
cd vhs-revive-studio
python -m pip install -r requirements.txt
python -m pip install -r requirements-optional.txt   # bundled FFmpeg, if FFmpeg is not installed
python app/main.py
```

Python 3.10 or newer is required. FFmpeg is looked up in `bin/`, then in the `imageio-ffmpeg` package,
then on the system `PATH`.

### Test clip and benchmark

```bash
python tools/make_test_vhs.py test_vhs.avi 75     # synthetic damaged SECAM clip (needs ffmpeg on PATH)
python tools/bench.py test_vhs.avi "SECAM VHS - Standard"
```

### Building the portable package

The Windows portable build can be produced on Linux:

```bash
sudo apt install mingw-w64 rar unzip curl
./tools/build_portable.sh
```

The script downloads a standalone CPython for Windows, installs the Windows wheels, trims unused Qt
modules, adds FFmpeg, compiles the native launcher (`launcher/launcher.c`) with its icon and creates the
archive in `dist/`.

## Project structure

```
vhs-revive-studio/
  app/
    main.py                  entry point
    vhsrevive/
      engine/
        filters.py           the 14 restoration filters
        pipeline.py          random-access, per-stage cached processing graph
        export.py            parallel segment renderer, FFmpeg concat and audio mux
        presets.py           built-in and user presets
        video_io.py          decoding (OpenCV / FFmpeg), encoding pipe, media probing
      gui/
        main_window.py       main window, media bin, tabs, render queue
        viewer.py            comparison viewer (split, side by side, difference)
        timeline.py          timeline with thumbnails and In / Out range
        params.py            auto-generated filter parameter editor
        theme.py             stylesheet, palette and vector icons
        workers.py           preview, thumbnail and render threads
  launcher/                  native Windows launcher (C) and icon
  tools/                     test clip generator, benchmark, portable build script
  docs/images/               screenshots used in this README
```

## How it works

- **Pipeline.** Each enabled filter is a stage. A frame at stage *k* is computed from the frames of stage
  *k - 1* inside the filter's temporal radius. Results are cached by a signature of all upstream
  settings, so changing one parameter only recomputes the stages after it.
- **Long temporal windows.** The stabilizer, flicker and colour filters base their statistics on the
  unprocessed source frames, which keeps wide windows cheap while correcting the processed frame.
- **SECAM chroma.** Chroma is restored in YCrCb: vertical line-alternation smoothing, a spatial or
  temporal median reference to detect fire, soft replacement of outliers and a luma-guided filter that
  snaps colour back to object edges.
- **Rendering.** Ranges are split into segments, each rendered by its own process and encoded with the
  same settings; FFmpeg joins them with stream copy and muxes the processed audio.

## Roadmap

- Optional GPU acceleration
- AI-based dropout inpainting and super-resolution
- Double-rate (50p / 60p) deinterlacing output
- Region masks to restrict filters to parts of the image
- Batch watch folder

## License

The source code is released under the [MIT License](LICENSE).

The portable release bundles third-party software under their own licenses, see
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). In particular, the bundled FFmpeg binary is a GPL
build and Qt / PySide6 are used under the LGPL v3.

## Acknowledgements

Inspired by the workflow of professional film restoration suites. Built with
[Python](https://www.python.org), [Qt for Python](https://www.qt.io/qt-for-python),
[OpenCV](https://opencv.org), [NumPy](https://numpy.org) and [FFmpeg](https://ffmpeg.org).
