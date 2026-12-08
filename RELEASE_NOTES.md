# VHS Revive Studio 2.1.0

2.1.0 completes the Advanced Analog Recovery Update (2.0.0) with the items that were partial or postponed:

- **Ten-category navigation** and an **Advanced Tools** tab (scenes, masks / keyframes overview, comparison,
  undo history).
- **In-app A / B audio playback**, switching between original and restored sound without interruption.
- **Audio / video sync estimation** in the Tape Doctor, with a one-click correction.
- **VRNE modules** Detail Recovery, Halo, Dropout, Tracking, Temporal and Super Resolution x2 / x4 (code,
  training and validation tools; no trained model shipped).
- **Optional NVIDIA CUDA pack** (downloaded on request) and **optional OpenCL** acceleration of Spatial Denoise.
- **Faster heavy chains**: the render cache follows the chain (SECAM VHS - Extreme Damage 5.7x faster).

| Check (2.1.0) | Result |
|---|---|
| A/V offset, test clip with sound 120 ms late | measured +118 ms; random sound: not estimated |
| Extreme Damage preset, seconds per frame | 11.8 -> 2.1 |
| CUDA pack on Linux | installs, CUDA provider loads, falls back to the processor without an NVIDIA card |
| OpenCL non-local means (CPU OpenCL driver, no graphics card) | 0.75 s -> 0.50 s, identical result |

Not tested here (no graphics card, no sound card on the build machine): real CUDA and OpenCL speed on a
graphics card, actual sound output of the in-app player (its mixing and A/B logic is tested).

---

# VHS Revive Studio 2.0.0 - Advanced Analog Recovery Update

VHS Revive Studio 2.0 diagnoses a tape before restoring it, adds eleven filters for analog defects, a full
audio restoration section, professional tools (scopes, masks, keyframes, undo, batch processing, reports)
and the code of its own neural engine, VRNE.

## Highlights

- **VHS Tape Doctor**: 23 measured defects with severity and confidence, quality score, probable standard,
  field order and a recommended restoration. Reports in HTML, PDF, TXT and JSON.
- **Auto Restore**: Light, Balanced, Heavy and Archive Preservation, previewed before they are applied.
- **Double-rate deinterlacing** (50p / 59.94p) with automatic field order.
- **New filters**: tracking repair, luma and chroma ghost removal, chroma dropout repair, freeze frame repair,
  halo removal, anti-ringing, deblocking, debanding, film grain preservation, black & white recovery.
- **Scene detection** protects temporal filters at cuts.
- **Audio section**: hiss, clicks, crackle, hum harmonics, EQ, loudness, limiter, sync, wow & flutter, Apollo AI,
  waveform, spectrogram, meters and before / after extracts.
- **Scopes, masks and keyframes**, split direction, A/B toggle, comparison snapshots.
- **Undo / redo, auto-save and recovery, batch folders, restoration reports**.
- **Export**: AV1, DNxHR, hardware encoders with automatic fallback, profiles, frame rate, size estimate.
- **30 presets** with descriptions; import and export.

## Measured results (synthetic test clips)

| Check | Result |
|---|---|
| 1.2.3 presets after the engine changes | 39 / 39 reference frames identical |
| Freeze frame rebuild (moving picture) | PSNR 17.1 dB -> 38.2 dB |
| Debanding (8-bit gradient, 6-level steps) | PSNR 43.2 dB -> 46.1 dB |
| Mains hum 50 Hz, notch filters | 38.6 dB -> 12.5 dB above the background |
| Tape Doctor, clean vs damaged clip | score 83 vs 69 |
| Scene detection, 3 joined clips | cuts found at frames 40 and 80 (exact) |

These are measurements on generated test clips, not on real tapes; results on real captures vary.

## Known limitations

- **No VRNE model is included.** The training tools are ready (tools/vrne); a model appears in the program
  only after it has been trained on licensed footage and beats the classical filters on test data.
- Hardware encoders (NVENC, Quick Sync, AMF, VideoToolbox) could not be tested on the build machine (no
  graphics card). The program test-encodes before using one and falls back to the software encoder.
- The graphics card use shown by the performance estimate is only measured on NVIDIA cards (nvidia-smi).
- Wow & flutter correction needs steady tones (music) to measure the speed variation.
- The macOS builds are not signed: right-click > Open the first time.

## Downloads

| Platform | Archive |
|---|---|
| Windows 10 / 11 x64 | VHS-Revive-Studio-2.1.0-Windows-x64.rar |
| macOS Apple Silicon | VHS-Revive-Studio-2.1.0-macOS-AppleSilicon.rar |
| macOS Intel | VHS-Revive-Studio-2.1.0-macOS-Intel.rar |
| Linux x64 | VHS-Revive-Studio-2.1.0-Linux-x64.rar |

Projects and presets from 1.x open unchanged.
