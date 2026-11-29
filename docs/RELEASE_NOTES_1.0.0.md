# VHS Revive Studio 1.0.0

First public release of VHS Revive Studio, a portable desktop application for restoring digitized
analog video tapes (VHS, S-VHS, Video8) recorded in SECAM, PAL or NTSC.

![VHS Revive Studio](https://raw.githubusercontent.com/<your-account>/vhs-revive-studio/main/docs/images/screenshot_split.png)

## Highlights

- **14 restoration filters** in a reorderable chain: line jitter / TBC, head-switching noise, dropout
  removal, deinterlacing, SECAM chroma restoration, PAL / NTSC chroma cleanup, image stabilizer,
  brightness flicker, temporal and spatial denoise, colour restoration, levels, detail enhance,
  crop and resize.
- **Dedicated SECAM processing**: removal of colour "fire" and sparkles, Db/Dr line-alternation
  smoothing, colour bleed reduction and chroma delay correction.
- **Live comparison viewer** with Restored, Original, Split (draggable wipe), Side by Side and
  Difference modes, zoom and pan.
- **Timeline** with thumbnails, In / Out range, frame stepping and playback.
- **Presets** for SECAM, PAL and NTSC tapes, plus user presets.
- **Parallel rendering** to H.264, H.265, ProRes 422 HQ or lossless FFV1, with a render queue.
- **Audio clean-up** on export: tape hiss reduction, 50 / 60 Hz hum removal, loudness normalization.
- **Projects** (`.vhsr`) with per-clip settings, snapshots to PNG, drag and drop import.

## Download

| File | Description |
|---|---|
| `VHS_Revive_Studio_1.0_Portable_x64.rar` | Portable build for Windows 10 / 11 64-bit (Python, Qt, OpenCV and FFmpeg included) |
| Source code (zip / tar.gz) | Generated automatically by GitHub |

## Installation

1. Download `VHS_Revive_Studio_1.0_Portable_x64.rar`.
2. Extract the archive anywhere (no installation, no administrator rights needed).
3. Start `VHS Revive Studio.exe`.

If the application does not start, run `Launch (debug console).bat` to display the error message,
and open an issue with its output.

## Requirements

- Windows 10 or 11, 64-bit
- 4 CPU cores minimum, 8 or more recommended for faster rendering
- 4 GB RAM minimum, 8 GB recommended

## Known limitations

- Processing runs on the CPU only; GPU acceleration is not available yet.
- The first preview of a frame with many temporal filters enabled can take a few seconds; following
  frames are faster thanks to the per-stage cache.
- Deinterlacing outputs the original frame rate (25p / 29.97p); double-rate output is planned.
- Line Jitter / TBC reduces jagged lines but cannot fully replace a hardware TBC on badly damaged tapes.
- Windows SmartScreen may warn about the unsigned launcher on first start; choose "More info" then
  "Run anyway".

## Checksums

```
SHA-256  VHS_Revive_Studio_1.0_Portable_x64.rar
6bd0e66becd44b39d319c5ec650badc44a02d75543d5608df344a15775428e7f
```

## Third-party software

The portable build bundles CPython 3.12, Qt 6 / PySide6 (LGPL v3), OpenCV (Apache 2.0),
NumPy (BSD) and a GPL build of FFmpeg. See `THIRD_PARTY_NOTICES.md` for details.
