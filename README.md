<p align="center">
  <img src="docs/images/banner.png" alt="VHS Revive Studio" width="100%">
</p>

<p align="center">
  <a href="../../releases/latest"><img src="https://img.shields.io/badge/download-2.1.0%20portable-ff8a3d?style=flat-square" alt="Download"></a>
  <img src="https://img.shields.io/badge/platform-Windows%20%7C%20macOS%20%7C%20Linux-3dd6c6?style=flat-square" alt="Platform">
  <img src="https://img.shields.io/badge/python-3.12-5aa9ff?style=flat-square" alt="Python">
  <img src="https://img.shields.io/badge/GUI-Qt%206%20(PySide6)-c084fc?style=flat-square" alt="Qt">
  <img src="https://img.shields.io/badge/offline-no%20telemetry-8be37a?style=flat-square" alt="Offline">
  <img src="https://img.shields.io/badge/license-MIT-9aa3b2?style=flat-square" alt="License">
</p>

<p align="center">
  <b>Free, offline restoration software for digitized analog video tapes.</b><br>
  Diagnoses the tape, then removes dropouts, tracking errors, line jitter, SECAM colour fire, ghosts, noise,
  flicker and colour fading from VHS, S-VHS, Video8, Hi8, Betamax and DV captures, and restores their sound.
</p>

---

## Contents

[Overview](#overview) · [What's new](#whats-new) · [Before and after](#before-and-after) ·
[Features](#features) · [Presets](#presets) · [Download](#download) · [Quick start](#quick-start) ·
[Supported input](#supported-input) · [Running from source](#running-from-source) ·
[Project structure](#project-structure) · [How it works](#how-it-works) ·
[Known limitations](#known-limitations) · [License](#license)

## Overview

VHS Revive Studio is a portable, non-destructive restoration tool designed for the defects that are
specific to analog consumer tape. It follows a professional restoration workflow: a diagnosis of the tape,
a chain of specialised filters, a comparison viewer with a draggable wipe, video scopes, a frame-accurate
timeline, presets per medium and standard, batch processing and a render queue.

Particular attention has been given to **SECAM** recordings (France, Eastern Europe, Middle East), whose
colour faults ("fire", line-alternating chroma, heavy bleeding) are poorly handled by generic video tools.

- **Offline and private**: no account, no telemetry, no video ever leaves the computer.
- **Non-destructive**: source files are never modified, exports never overwrite an existing file.
- **Honest measurements**: every diagnosis value is measured, estimates show their confidence, and AI
  models only appear once they are installed and, for VRNE, validated.

<p align="center">
  <img src="docs/images/screenshot_split.png" alt="Main window - split comparison view" width="100%">
  <br><sub>Main window: navigation rail, media bin, split before/after viewer, timeline and restoration chain.</sub>
</p>

## What's new

### 2.1.0

| Area | What is new |
|---|---|
| Navigation | Left rail with ten work categories: Video Restoration, Tape Doctor, Auto Restore, AI Restoration, Color, Audio, Video Scopes, Advanced Tools, Batch, Export (plus Capture) |
| Advanced Tools | Scene list, overview of masks and keyframes, comparison settings, undo history |
| Audio | In-app playback with seamless A / B switching between original and restored sound |
| Tape Doctor | Audio / video offset estimation with one-click correction |
| AI | VRNE Detail, Halo, Dropout, Tracking, Temporal and Super Resolution x2 / x4 modules (training tools); optional NVIDIA CUDA pack downloaded on request; optional OpenCL acceleration |
| Speed | Render cache sized to the chain: heavy presets up to 5.7x faster |

### 2.0.0 - Advanced Analog Recovery Update

| Area | What is new |
|---|---|
| Diagnosis | **VHS Tape Doctor**: 23 measured defects with severity and confidence, quality score, probable standard, field order, recommended preset; reports in HTML / PDF / TXT / JSON |
| Automatic restoration | **Auto Restore**: Light, Balanced, Heavy, Archive Preservation, previewed before being applied |
| Deinterlacing | Automatic field order, **double rate 50p / 59.94p** |
| New filters | Tracking repair, luma and chroma ghost removal, chroma dropout repair, freeze frame repair, halo removal, anti-ringing, deblocking, debanding, film grain preservation, black & white recovery |
| Professional tools | Video scopes, masks, keyframes, scene detection, split direction, A/B toggle, comparison snapshots |
| Productivity | Undo / redo, auto-save and crash recovery, batch folders, restoration report, performance estimate |
| Export | AV1, DNxHR, hardware encoders with automatic fallback, profiles, frame rate, size estimate |

<table>
  <tr>
    <td width="50%"><img src="docs/images/screenshot_doctor.png" alt="VHS Tape Doctor"><br><sub><b>VHS Tape Doctor</b>: measured defects, score, standard, field order.</sub></td>
    <td width="50%"><img src="docs/images/screenshot_auto_restore.png" alt="Auto Restore"><br><sub><b>Auto Restore</b>: recommendations previewed in the viewer before applying.</sub></td>
  </tr>
  <tr>
    <td><img src="docs/images/screenshot_scopes.png" alt="Video scopes"><br><sub><b>Video scopes</b> (RGB parade) with a top / bottom split.</sub></td>
    <td><img src="docs/images/screenshot_restore_chain.png" alt="Masks and keyframes"><br><sub><b>Selective restoration</b>: an ellipse mask limits Temporal Denoise; keyframes animate its strength.</sub></td>
  </tr>
  <tr>
    <td><img src="docs/images/screenshot_audio.png" alt="Audio restoration"><br><sub><b>Audio</b>: settings, waveform, spectrogram, measurements, meters, A/B playback.</sub></td>
    <td><img src="docs/images/screenshot_tools.png" alt="Advanced tools"><br><sub><b>Advanced Tools</b>: detected scenes, masks / keyframes overview, history.</sub></td>
  </tr>
  <tr>
    <td><img src="docs/images/screenshot_ai.png" alt="AI restoration"><br><sub><b>AI Restoration</b>: hardware, device, CUDA pack, OpenCL, models, VRNE.</sub></td>
    <td><img src="docs/images/screenshot_batch.png" alt="Batch processing"><br><sub><b>Batch</b>: a preset or Auto Restore per file, pause, cancel, report.</sub></td>
  </tr>
</table>

Full details: [CHANGELOG](CHANGELOG.md) · [Release notes](RELEASE_NOTES.md)

## Before and after

<p align="center">
  <img src="docs/images/before_after.png" alt="Before and after restoration" width="100%">
</p>

<p align="center">
  <img src="docs/images/detail_zoom.png" alt="Detail view" width="100%">
  <br><sub>Synthetic SECAM test clip: dropouts, chroma fire, tape noise, comb artefacts and colour bleed removed.</sub>
</p>

## Features

### Diagnosis: VHS Tape Doctor and Auto Restore

The Tape Doctor measures the selected clip on extracts spread over the whole tape (24 by default):
luminance and chrominance noise, colour instability, bleeding and shift, dropouts, tracking errors, noise
bands, horizontal jitter, vertical instability, flicker, duplicated and frozen frames, ghosts, blur,
halos, compression artefacts, banding, levels, saturation, audio noise, clipping and hum. Each defect has
a value, a level (None, Mild, Moderate, Severe), a confidence and a note. It also reports the probable
standard (PAL / SECAM / NTSC, marked as an estimate), interlacing and field order, content type, the
audio / video offset when it can be measured, a quality score and a recommended preset.

**Auto Restore** turns the diagnosis into a restoration chain in four modes:

| Mode | Use |
|---|---|
| Light | Gentle clean-up that keeps the original look |
| Balanced | Recommended for most tapes, double-rate deinterlacing |
| Heavy | Badly damaged tapes |
| Archive Preservation | Repairs defects only: no sharpening, no colour change, original frame rate |

The recommendation is shown in the viewer with **Preview** and applied with **Apply** (Ctrl+Z undoes it).

### Restoration chain (28 filters)

| Filter | Category | What it does |
|---|---|---|
| Line Jitter / TBC | Geometry | Software time-base correction: realigns jagged, wobbling scan lines |
| Head-Switching Noise | Geometry | Masks, mirror-repairs or crops the torn band at the bottom of the frame |
| Advanced Tracking Repair | Defects | Finds bands damaged by tracking errors and rebuilds them from the neighbouring frames |
| Dropout Removal | Defects | Detects oxide-loss streaks and repairs them from neighbouring frames or by inpainting |
| Chroma Dropout Repair | Color | Restores colour lost for a few lines or frames from the previous and next frames |
| Freeze Frame Repair | Defects | Finds repeated frames in moving scenes; marks them or rebuilds them by motion-compensated interpolation (listed in the report) |
| Deinterlace | Geometry | QTGMC-style, motion-adaptive, edge-adaptive, Bob, blend or line doubling; single or double rate; automatic field order |
| SECAM Chroma Restoration | Color | Fire and sparkle removal, Db/Dr line-alternation smoothing, luma-guided bleed reduction, chroma delay |
| Chroma Cleanup (PAL / NTSC) | Color | Luma-guided chroma denoise, chroma shift, rainbow / dot-crawl suppression |
| Chroma Ghost Removal | Color | Removes measured chroma echoes, colour trails and fringes |
| Luma Ghost Removal | Defects | Finds picture echoes by edge autocorrelation and cancels them |
| Image Stabilizer | Geometry | Removes vertical bounce and horizontal weave |
| Brightness Flicker | Tone | Global or regional luminance flicker removal |
| Deblocking | Noise | Removes the 8x8 blocks of videos digitised in MPEG-2 / MPEG-4 / DivX |
| Temporal Denoise | Noise | Motion-adaptive multi-frame averaging without ghosting |
| Spatial Denoise | Noise | Non-local means, bilateral or median (optional OpenCL) |
| VRNE Neural Engine | AI | VHS Revive Neural Engine models (shown when a validated model is installed) |
| Film Grain Preservation | Noise | Puts back part of the original grain to avoid a waxy look |
| AI Model (OpenModelDB) | AI | 13 bundled VHS clean-up, de-artefacting and upscaling models |
| Colour Restoration | Color | Auto white balance, fade correction, temperature, tint, saturation |
| Black & White Recovery | Tone | Pure grey output, contrast and grey-scale restoration for monochrome archives |
| Levels & Tone | Tone | Black / white point, gamma, contrast, brightness, 16-235 expansion |
| VHS Halo Removal | Detail | Reduces bright and dark rims around edges |
| Anti-Ringing | Detail | Smooths ripples parallel to strong edges |
| Debanding | Tone | Removes steps in smooth gradients |
| Detail Enhance | Detail | Luma-only sharpening with noise threshold |
| Crop & Resize | Output | Border mask or crop, DVD, square-pixel 4:3, HD, Full HD, pillarbox |
| VHSify | Effect | The reverse: gives modern video an authentic VHS look |

Every filter can be enabled, bypassed, reordered, reset, limited to an area with a **mask** (rectangle,
ellipse or free shape, with edge softness, opacity and inversion) and animated with **keyframes**. The
chain list can show one category at a time.

### Deinterlacing

The QTGMC-style mode bobs every field with edge-directed interpolation, motion-compensates the
neighbouring fields with dense optical flow and blends them with per-pixel confidence weights, followed by
halo-limited sharpening. It is an independent implementation, not the AviSynth / VapourSynth script, so no
external plugins are needed. Double-rate output gives 50p / 59.94p with the motion of every field.

<p align="center">
  <img src="docs/images/deinterlace_comparison.png" alt="Deinterlacing comparison" width="100%">
  <br><sub>Moving object on an interlaced test clip: QTGMC-style output is free of combing and stair-stepping.</sub>
</p>

### Viewer, scopes and comparison

- Viewing modes: Restored, Original, Split (vertical or horizontal wipe), Side by Side, Difference
- **T** switches instantly between original and restored; **H** changes the split direction
- Comparison snapshots (side by side or above / below, labelled) and restored-frame snapshots
- **Video scopes**: luma waveform, RGB parade, vectorscope with colour targets, luma and RGB histograms,
  crushed-black and clipped-white indicators, on the original or the restored picture
- **Scene detection**: temporal filters never mix two shots; cuts are shown on the timeline
- Zoom and pan shared by both pictures, timeline with thumbnails, In / Out range, frame-accurate stepping

<p align="center">
  <img src="docs/images/screenshot_side_by_side_export.png" alt="Side by side view and export settings" width="49%">
  <img src="docs/images/screenshot_difference.png" alt="Difference view" width="49%">
</p>

### Audio restoration

Tape hiss, clicks, crackle, clipping repair, 50 / 60 Hz hum with harmonics, DC offset, rumble high-pass,
low-pass, 10-band equaliser, balance, channel modes (mono mix, left or right only...), EBU R128 loudness,
limiter, audio delay, **wow & flutter correction** and **Apollo AI** restoration. Waveform, spectrogram,
measurements (peak, noise floor, clipping, DC, hum, balance, bandwidth), level meters and in-app A / B
playback. Seven audio presets (VHS Hi-Fi, linear mono track, worn tape, mains hum 50 / 60 Hz, camcorder
voice, archive).

### AI

| Engine | Details |
|---|---|
| OpenModelDB models (bundled) | AzuMPEG, BaldrickVHSFix, BleedOut, NES / SEGA composite clean-up, ToonVHS, VHS-Sharpen, 2xLiveAction SPAN, VHS upscale and denoise, VHS2HD, NumericFrames; ONNX Runtime with DirectML (Windows), CoreML (macOS) or the processor (Linux); automatic retry with smaller tiles, then the processor, when the graphics card runs out of memory |
| NVAI-open (optional download) | SeedVR2 restoration and RelayVSR x2 upscaling on NVIDIA cards |
| VRNE - VHS Revive Neural Engine | Denoise, Chroma, Detail Recovery, Halo, Dropout, Tracking, Temporal, Super Resolution x2 / x4: degradation generator, training, validation against the classical filters and ONNX export in [`tools/vrne`](tools/vrne/README.md). No VRNE model is shipped yet |
| NVIDIA CUDA pack (optional) | Downloaded from PyPI only on request (about 2.5 GB), used instead of the bundled runtime after a restart |
| OpenCL (optional) | Spatial Denoise on the graphics card, with a processor / OpenCL measurement |

The AI tab shows the hardware, lets you choose the processing device, tests the hardware encoders and
measures the real speed of the current chain (per chain or per filter) with processor, memory and NVIDIA
GPU use, and the estimated export time.

### Capture

Records from any capture device (DirectShow, AVFoundation, V4L2) in SD, HD, Full HD, 2K or 4K, interlaced
or progressive, to lossless FFV1 in MOV, with optional inverse telecine and Apollo AI audio clean-up after
the capture.

### Batch, reports, projects

- **Batch**: add a folder (with sub-folders) or files, choose a preset or Auto Restore per file, pause,
  cancel; failed files are reported and the batch continues; nothing is overwritten
- **Restoration report** next to each export (HTML, PDF, TXT or JSON): settings, filters, models, Tape
  Doctor result, frames rebuilt by freeze repair, statistics and warnings
- **Undo / redo** (Ctrl+Z / Ctrl+Y) of filter settings, order, masks, keyframes, presets and audio
- **Auto-save** every few minutes with crash recovery; projects (`.vhsr`) are written atomically with a
  `.bak` copy; 1.x projects open unchanged

### Export

| Format | Codec variants | Use |
|---|---|---|
| H.264 MP4 | Software, NVIDIA NVENC, Intel Quick Sync, AMD AMF, Apple VideoToolbox | Viewing and sharing |
| H.265 / HEVC MP4 | Software, NVENC, Quick Sync, AMF, VideoToolbox | Smaller files |
| AV1 MKV | Software (SVT-AV1), NVENC, Quick Sync, AMF | Smallest files |
| Avid DNxHR MOV | LB, SQ, HQ, HQX (10-bit), 444 (10-bit) | Editing |
| Apple ProRes MOV | 422 Proxy, LT, 422, HQ, 4444, 4444 XQ | Editing, masters |
| HuffYUV AVI | HuffYUV 4:2:2 / RGB / RGBA, FFVHuff 4:2:0 / 4:2:2 / 4:4:4 / RGB | Lossless |
| MagicYUV AVI | 4:2:2, 4:2:0, 4:4:4, 4:4:4:4, RGB, RGBA, Grayscale | Fast lossless intermediate |
| FFV1 MKV | - | Lossless archive master |

- Hardware encoders are tested with a real 1-second encode; if one fails, the export falls back to the
  software encoder and says so in the log
- Profiles: Archive lossless, Archive mezzanine, Editing, YouTube 1080p, YouTube 4K, Small file
- Resolution (Source, 720x576, 1280x720, 1920x1080, 3840x2160) with Fit / Crop / Stretch and correct
  display aspect; Rec.709 conversion for HD outputs
- Output frame rate: as restored, 25p, 29.97p, 50p, 59.94p
- Size estimate, export log, parallel rendering limited by the available memory, render queue

## Presets

30 built-in presets, each with a description, level and target medium:

| Medium | Presets |
|---|---|
| SECAM VHS | Standard, Heavy damage, Extreme Damage, Natural Colors, Best quality (QTGMC) |
| PAL / NTSC VHS | PAL VHS - Standard, NTSC VHS - Standard, Long Play Recovery, EP/SLP Recovery |
| By content | TV Broadcast, Animation, Family Memories, Authentic Look, Black & White, Retro game video (FMV) |
| Other formats | S-VHS - High Detail, Video8, Hi8, Digital8, MiniDV, Betamax |
| General | Light clean, Archive master, AI restoration (2x VHS2HD, 2x LiveAction SPAN), Bypass |
| Effects | VHSify - Digital to VHS (PAL / NTSC), Worn rental tape, 90s camcorder |

User presets (with description and audio settings) can be saved, exported and imported.

## Download

Get the portable build from the [Releases](../../releases/latest) page:

| System | Archive | Start |
|---|---|---|
| Windows 10 / 11 x64 | `VHS-Revive-Studio-2.1.0-Windows-x64.rar` | `VHS Revive Studio.exe` |
| macOS Apple Silicon | `VHS-Revive-Studio-2.1.0-macOS-AppleSilicon.rar` | `VHS Revive Studio.app` (right-click > Open the first time) |
| macOS Intel | `VHS-Revive-Studio-2.1.0-macOS-Intel.rar` | `VHS Revive Studio.app` |
| Linux x64 | `VHS-Revive-Studio-2.1.0-Linux-x64.rar` | `vhs-revive-studio` |

Extract the archive anywhere (internal drive, external drive, USB stick). No installation and no
administrator rights are required: Python, Qt, OpenCV, FFmpeg, ONNX Runtime and the AI models are
bundled. On Windows, `Launch (debug console).bat` shows the error message if the program does not start.

| | Minimum | Recommended |
|---|---|---|
| CPU | 4 cores | 8 cores or more |
| RAM | 4 GB | 8 GB or more (heavy presets use about 400-600 MB per render process) |
| Graphics | - | DirectML (Windows), Apple Silicon or NVIDIA card for AI models |
| Disk | 1 GB + space for renders | SSD |

## Quick start

1. Click **Import** (or drop video files onto the window).
2. Open **Tape Doctor** and click **Analyse Clip**, then **Auto Restore > Preview / Apply**, or choose a
   preset in **Video Restoration** (for example *SECAM VHS - Standard*).
3. Compare in the viewer: drag the orange handle, press **T** for original / restored, open the scopes.
4. Adjust filters; draw masks or add keyframes under any filter if needed.
5. Set the sound in **Audio** (listen with Prepare A/B).
6. Mark a range with **I** and **O** (optional), open **Export**, choose a profile, then **Render Now**.

| Key | Action | Key | Action |
|---|---|---|---|
| Space | Play / pause | I / O | Set In / Out point |
| Left / Right | Previous / next frame | Shift + Left / Right | Jump 10 frames |
| Home / End | Go to In / Out | 1 to 5 | Viewer mode |
| T | Original / restored | H | Split direction |
| Ctrl + Z | Undo | Ctrl + Y | Redo |
| Ctrl + I | Import | Ctrl + O | Open project |
| Ctrl + S | Save project | Ctrl + E | Export |

Guides: [VHS restoration](docs/guides/VHS_RESTORATION_GUIDE.md) · [Audio](docs/guides/AUDIO_GUIDE.md) ·
[AI](docs/guides/AI_GUIDE.md) · [VRNE training](tools/vrne/README.md)

## Supported input

VHS Revive Studio opens any video FFmpeg can read, with OpenCV for common containers and a frame-indexed
FFmpeg decoder (PyAV) for everything else (exact frame count and frame-accurate seeking, even in DVD VOB
files and transport streams).

| Group | Examples |
|---|---|
| Common video | AVI, MP4, M4V, MKV, MOV, WMV, ASF, FLV, WebM, OGV, 3GP, RM / RMVB, MXF, NUT, Y4M, raw H.264 / HEVC / MPEG-2 |
| DVD, camcorder, broadcast | VOB, MPG, M2P, M2V, TS, M2TS, MTS, TOD, MOD, DV, HDV, VRO, EVO, DAT (VCD), WTV, DVR-MS |
| Retro game and multimedia | SMUSH (SAN / SNM), Bink, Smacker, RoQ, VQA, Sega FILM, PlayStation STR, Interplay MVE, FLIC, and more |

## Running from source

```bash
git clone https://github.com/Aaronstanley78/VHS-Revive-Studio-Restoration.git
cd VHS-Revive-Studio-Restoration
python -m pip install -r requirements.txt
python -m pip install -r requirements-optional.txt   # bundled FFmpeg, if FFmpeg is not installed
python app/main.py
```

Python 3.10 or newer is required. FFmpeg is looked up in `bin/`, then in the `imageio-ffmpeg` package,
then on the system `PATH`. The AI models are not stored in the repository (they are in the portable
archives); without them the AI Model filter offers to download or import a model.

```bash
python tests/test_v2.py                              # test suite (23 tests, synthetic clips)
python tests/regress.py check clip.avi ref.npz       # preset regression against reference renders
python tools/make_test_vhs.py test_vhs.avi 75        # synthetic damaged SECAM clip
python tools/vrne/train.py --help                    # VRNE training
```

## Project structure

```
app/
  main.py                    entry point
  vhsrevive/
    engine/
      pipeline.py            per-stage cached processing graph (rates, scenes, masks, keyframes)
      filter_base.py         filter, parameter, mask and keyframe base classes
      filters.py, filters_v2.py   the 28 restoration filters
      analysis.py            objective measurements (noise, comb, jitter, ghosts, audio...)
      doctor.py, autorestore.py, avsync.py   Tape Doctor, Auto Restore, A/V offset
      scenes.py              scene detection
      audio.py, apollo_audio.py   audio restoration, Apollo AI
      export.py, batch.py, report.py   rendering, batch, restoration reports
      project_io.py, history.py        atomic projects, auto-save, undo / redo
      ai_models.py, gpu_pack.py, ocl.py, hardware.py, benchmark.py
      presets.py, video_io.py, capture.py
    gui/                     main window, navigation rail, viewer, timeline, scopes, Tape Doctor, audio,
                             A/B player, batch, AI, advanced tools, masks / keyframes, capture
    vrne/                    VRNE degradation generator and ONNX inference
tools/                       test clip generator, benchmark, model conversion, portable build
tools/vrne/                  VRNE training, validation, comparison and ONNX export
tests/                       test suite and preset regression
docs/guides/                 user guides;  docs/images/  screenshots used in this README
launcher/                    native Windows launcher and icons
```

## How it works

- **Pipeline.** Each enabled filter is a stage. A frame at stage *k* is computed from the frames of stage
  *k - 1* inside the filter's temporal radius, limited to the current scene. Results are cached by a
  signature of all upstream settings, so changing one parameter only recomputes the stages after it. The
  cache is sized to the temporal windows of the chain so sequential rendering never computes a frame twice.
- **Masks and keyframes** are applied per stage: a filter's output is blended with its input through a
  feathered mask, and keyframed parameters are interpolated at the source frame.
- **Double rate.** A stage can change the frame rate (field-rate deinterlacing); every later stage works in
  the new index space.
- **Measurements.** The Tape Doctor uses block-based noise estimation, comb and field-order tests, edge
  autocorrelation for ghosts, line-offset tracking for jitter, audio spectra for hiss and hum, and a
  cross-correlation of picture changes and sound onsets for the audio / video offset.
- **Rendering.** Ranges are split into segments rendered by separate processes (as many as the memory
  allows), joined by FFmpeg with stream copy, then muxed with the processed audio.

## Known limitations

- No VRNE model is included: they appear once trained on licensed footage and validated (see `tools/vrne`).
- Hardware encoders, CUDA and OpenCL speed could not be tested on the build machine (no graphics card);
  hardware encoders are test-encoded before use and fall back to software.
- Graphics card use in the performance estimate is measured on NVIDIA cards only.
- The A/V offset needs sudden events seen and heard together; otherwise it is reported as not estimated.
- Wow & flutter correction needs steady tones (music).
- On Linux, in-app audio playback needs the `libportaudio2` package (otherwise the system player is used).
- The macOS builds are not signed.
- The interface is in English.

## License

VHS Revive Studio is released under the [MIT License](LICENSE). Third-party components and AI models keep
their own licenses, listed in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md); some bundled models are
licensed for non-commercial use only (CC BY-NC-SA 4.0).
