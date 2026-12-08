# Changelog

All notable changes to this project are documented in this file.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## [2.1.0] - 2026-12-08

### Added
- **Navigation in ten categories** (left rail): Video Restoration, Tape Doctor, Auto Restore, AI Restoration,
  Color, Audio, Video Scopes, Advanced Tools, Batch, Export, plus Capture.
- **Advanced Tools** tab: scene list with jump, overview of the filters using masks or keyframes, comparison
  settings and snapshots, undo history (double-click to go back).
- **In-app audio playback** with seamless A / B switching between the original and the restored extract,
  loop, position (PortAudio, bundled on Windows and macOS; on Linux it uses the system libportaudio2 and falls
  back to the system audio player when it is missing).
- **Audio / video sync estimation** in the Tape Doctor: picture changes and sound onsets are cross-correlated
  on several extracts; an offset is reported only when the extracts agree, with a one-click Audio delay fix.
- **VRNE modules**: AI Detail Recovery, AI Halo Removal, AI Dropout Repair, AI Tracking Repair, AI Temporal
  Restoration (5 frames) and AI Super Resolution x2 / x4: degradation stages, networks, training, validation
  against the classical filters (bicubic for super resolution) and ONNX export; the engine runs 1, 3 or 5-frame
  and upscaling models. Still no trained model is shipped.
- **NVIDIA CUDA pack**, downloaded only on request from the AI tab (about 2.5 GB from PyPI) and used instead of
  the bundled ONNX Runtime after a restart; can be disabled or removed.
- **OpenCL acceleration** (optional, off by default) of non-local means, bilateral and median filtering in
  Spatial Denoise, with a processor / OpenCL measurement button.

### Changed
- **Render cache sized to the chain** instead of a fixed 40 frames. Heavy chains no longer recompute frames:
  SECAM VHS - Extreme Damage renders 5.7x faster (11.8 s -> 2.1 s per frame on the test machine) for 40 MB
  more memory per process; light chains keep the small cache.
- The automatic number of render processes is limited by the available memory.

### Fixed
- Closing the program while thumbnails, a preview frame or a Tape Doctor analysis were being computed could
  end with "terminate called without an active exception" (abnormal exit) on Linux and macOS: the program now
  stops and waits for these threads.

### Measured, not added
- A frame cache shared between render processes: each process renders a different part of the video, so
  the only frames they could share are the few at segment borders; measured memory per process is the
  interpreter (67 MB) plus its own frames, so sharing would not reduce it. The chain-sized cache above was
  the real gain.

## [2.0.0] - 2026-12-07 - Advanced Analog Recovery Update

### Added
- **VHS Tape Doctor**: measures 23 defects (luminance / chrominance noise, colour instability, bleeding and
  shift, dropouts, tracking errors, noise bands, horizontal jitter, vertical instability, flicker, duplicated
  and frozen frames, ghosts, blur, halos, compression artefacts, banding, levels, saturation, audio noise,
  clipping and hum) on extracts spread over the whole clip, with value, severity, confidence and note;
  probable standard (PAL / SECAM / NTSC, marked as an estimate), field order, quality score, content type,
  recommended preset. Diagnostic report in HTML, PDF, TXT and JSON.
- **Auto Restore** with four modes (Light, Balanced, Heavy, Archive Preservation), previewed in the viewer
  before it is applied.
- Automatic field order detection and **double-rate deinterlacing** (50p / 59.94p) with Bob,
  motion-adaptive and QTGMC-style methods.
- **Scene detection**: temporal filters never mix frames of two scenes; cuts are shown on the timeline.
- New filters: Advanced Tracking Repair, Luma Ghost Removal, Chroma Ghost Removal, Chroma Dropout Repair,
  Freeze Frame Repair (detection or interpolation, listed in the report), VHS Halo Removal, Anti-Ringing,
  Deblocking, Debanding, Film Grain Preservation (3 modes), Black & White Recovery.
- **Video scopes**: luma waveform, RGB parade, vectorscope with colour targets, luma and RGB histograms,
  crushed / clipped indicators, on the original or the restored picture.
- **Selective restoration**: rectangle, ellipse and free-shape masks drawn on the viewer for any filter, with
  edge softness, opacity and inversion.
- **Keyframes** for any filter parameter, interpolated between frames, shown on the timeline.
- **Advanced audio restoration** (AUDIO section): hiss, clicks, crackle, clipping repair, 50 / 60 Hz hum
  with harmonics, DC offset, rumble and low-pass filters, 10-band equaliser, balance, channel modes, EBU R128
  loudness, limiter, audio delay, wow & flutter correction, Apollo AI; waveform, spectrogram, measurements,
  level meters, before / after listening extracts; 7 audio presets.
- 15 new presets (SECAM extreme damage / natural colours, LP and EP/SLP recovery, TV broadcast, animation,
  family memories, authentic look, black & white, S-VHS, Video8, Hi8, Digital8, MiniDV, Betamax), preset
  descriptions, preset import and export.
- Comparison: vertical or horizontal split, instant original / restored toggle (T), comparison snapshots.
- **Undo / redo** (Ctrl+Z, Ctrl+Y) of filter settings, order, masks, keyframes, presets and audio settings.
- **Auto-save and crash recovery**; projects are written atomically with a .bak copy.
- **Batch processing** of folders with a preset or Auto Restore per file, pause, cancel, per-file errors and
  a report. Sources are never overwritten.
- **Restoration report** next to each export (HTML, PDF, TXT or JSON).
- Export: AV1 (MKV) and Avid DNxHR (5 profiles), NVENC / Quick Sync / AMF / VideoToolbox / VAAPI variants
  with an automatic software fallback after a real test encode, export profiles (archive, mezzanine,
  editing, YouTube 1080p / 4K, small file), output frame rate, Rec.709 conversion for HD, size estimate,
  export log.
- AI tab: hardware detection, processing device, model list, measured performance estimate per chain and
  per filter (processor, memory and NVIDIA GPU use).
- **VRNE 1.0** (VHS Revive Neural Engine): degradation generator, network, training, validation and ONNX
  export tools (tools/vrne), CPU / GPU inference with tiling and archive mode. No VRNE model is shipped: the
  filter stays hidden until a trained model that beats the classical filters is installed.
- Automatic retry with smaller tiles, then the processor, when the graphics card runs out of memory.
- Test suite (tests/test_v2.py) and preset regression check (tests/regress.py).

### Changed
- The pipeline supports a different output frame rate, scene-limited temporal windows, per-filter masks and
  keyframes. The 1.2.3 presets render identically (39 reference frames compared).
- Filter list grouped by category (Video Restoration, Color, Detail, AI Restoration, Effects).
- Lighter render workers (smaller cache per process).

### Compatibility
- Projects and presets from 1.x open unchanged; missing 2.0 settings get their defaults.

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
