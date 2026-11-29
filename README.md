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
| Deinterlace | Geometry | Motion-adaptive, edge-adaptive (ELA), field blend or line doubling |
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

### Presets

- SECAM VHS - Standard
- SECAM VHS - Heavy damage
- PAL VHS - Standard
- NTSC VHS - Standard
- Light clean (good tape)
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

| Format | Use |
|---|---|
| H.264 MP4 | Recommended for viewing and sharing |
| H.265 / HEVC MP4 | Smaller files at the same quality |
| ProRes 422 HQ MOV | Editing in NLE software |
| FFV1 MKV | Mathematically lossless archive master |

- Parallel rendering: the selected range is split into segments rendered by several processes, then joined without re-encoding
- Quality (CRF) and encoder speed controls, In / Out range or whole clip
- Audio: keep track, tape hiss reduction, 50 / 60 Hz mains hum removal, loudness normalization (EBU R128)
- Render queue with progress, speed, remaining time, cancel and log

## Download

Get the portable build from the [Releases](../../releases/latest) page:

1. Download `VHS_Revive_Studio_1.0_Portable_x64.rar`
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
5. Mark a range with **I** and **O** (optional), open the **Export** tab and click **Render Now**.

### Keyboard shortcuts

| Key | Action | Key | Action |
|---|---|---|---|
| Space | Play / pause | I / O | Set In / Out point |
| Left / Right | Previous / next frame | Shift + Left / Right | Jump 10 frames |
| Home / End | Go to In / Out | 1 to 5 | Viewer mode |
| Ctrl + I | Import | Ctrl + O | Open project |
| Ctrl + S | Save project | Ctrl + E | Export |

## Supported input

AVI, MP4, MKV, MOV, MPG / MPEG, VOB, TS / M2TS / MTS, DV, WMV, FLV, WebM, 3GP, M4V, ASF, including
lossless capture codecs (HuffYUV, FFV1, Lagarith via FFmpeg), DV and MPEG-2. SECAM, PAL and NTSC
captures in 576i, 480i and other resolutions.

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
