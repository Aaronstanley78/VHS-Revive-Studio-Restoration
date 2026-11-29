# Changelog

All notable changes to this project are documented in this file.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## [1.2.0] - 2026-11-29

### Added
- QTGMC-style motion-compensated deinterlacing with the 11 QTGMC speed presets (Placebo to Draft),
  sharpness control and source-match option.
- "SECAM VHS - Best quality (QTGMC)" preset; the Heavy damage preset now uses QTGMC-style deinterlacing.
- Apple ProRes export with all profiles: 422 Proxy, 422 LT, 422, 422 HQ, 4444 and 4444 XQ.
- HuffYUV AVI export: HuffYUV YUV 4:2:2 / RGB / RGBA and FFVHuff YUV 4:2:0 / 4:2:2 / 4:4:4 / RGB.
- MagicYUV AVI export: YUV 4:2:2, 4:2:0, 4:4:4, YUVA 4:4:4:4, RGB, RGBA and Grayscale.
- Codec and prediction drop-downs in the Export tab, shown for the formats that have variants.

### Changed
- AVI exports are rendered in AVI segments so they are joined without timestamp conversion.
- Encoder errors now show the FFmpeg message instead of a broken pipe error.
- The codec variant is shown for each job in the render queue.

## [1.1.0] - 2026-11-29

### Added
- Export resolution drop-down: Source (chain output), 720x576, 1280x720, 1920x1080 and 3840x2160.
- Picture aspect selector (4:3, 16:9 anamorphic, square pixels) and scaling modes
  (Fit with black bars, Crop to fill, Stretch).
- Live description of the resulting picture size under the scaling options.
- Correct display aspect ratio flag written to exported files (4:3 for 720x576, 16:9 for HD and UHD).
- Resolution shown for each job in the render queue.
- Frame-indexed FFmpeg decoder (PyAV) with exact frame count and frame-accurate seeking.
- Support for 100+ video formats, including retro game video: LucasArts SAN / SNM, Bink, Smacker,
  RoQ, VQA, Sega FILM / CPK, PlayStation STR, Interplay MVE, FLIC, DXA, EA, XMV, THP and more.
- Import dialog with format groups (common, DVD / broadcast, retro game) and drag and drop of files
  with any extension.
- "Retro game video (FMV)" preset.
- Decoder shown in the Clip Information panel.

### Fixed
- DVD VOB, MPEG program stream and transport stream files showed no picture or wrong frames
  after seeking; they are now decoded with the frame-indexed decoder.
- Files that could not be opened are listed in a single message instead of one dialog per file.

### Changed
- Upscaling to HD and UHD uses Lanczos resampling after the restoration chain.

## [1.0.0] - 2026-11-29

### Added
- Restoration pipeline with per-stage caching and random frame access.
- Filters: Line Jitter / TBC, Head-Switching Noise, Dropout Removal, Deinterlace, SECAM Chroma
  Restoration, Chroma Cleanup (PAL / NTSC), Image Stabilizer, Brightness Flicker, Temporal Denoise,
  Spatial Denoise, Colour Restoration, Levels & Tone, Detail Enhance, Crop & Resize.
- Built-in presets for SECAM, PAL and NTSC tapes; user presets.
- Comparison viewer with five modes, zoom and pan.
- Timeline with thumbnails, In / Out range and playback.
- Parallel export to H.264, H.265, ProRes 422 HQ and FFV1 with audio hiss, hum and loudness processing.
- Render queue, projects (`.vhsr`), PNG snapshots, drag and drop import.
- Windows portable build with native launcher.
