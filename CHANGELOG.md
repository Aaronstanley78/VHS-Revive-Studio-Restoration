# Changelog

All notable changes to this project are documented in this file.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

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
