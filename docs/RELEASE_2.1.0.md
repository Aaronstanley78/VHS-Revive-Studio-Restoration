<p align="center">
  <img src="https://raw.githubusercontent.com/Aaronstanley78/VHS-Revive-Studio-Restoration/main/docs/images/banner.png" alt="VHS Revive Studio" width="100%">
</p>

# VHS Revive Studio 2.1.0

Free, offline restoration software for digitized analog video tapes (VHS, S-VHS, Video8, Hi8, Betamax, DV).
Portable: extract and run, nothing to install. No account, no telemetry, your videos never leave your computer.

This release contains the **Advanced Analog Recovery Update (2.0)** and its completion (2.1).

<p align="center">
  <img src="https://raw.githubusercontent.com/Aaronstanley78/VHS-Revive-Studio-Restoration/main/docs/images/screenshot_split.png" alt="Main window" width="100%">
</p>

## Downloads

| System | File | Size |
|---|---|---|
| Windows 10 / 11 (64-bit) | `VHS-Revive-Studio-2.1.0-Windows-x64.rar` | 257 MB |
| macOS Apple Silicon (M1 to M4) | `VHS-Revive-Studio-2.1.0-macOS-AppleSilicon.rar` | 242 MB |
| macOS Intel | `VHS-Revive-Studio-2.1.0-macOS-Intel.rar` | 330 MB |
| Linux x64 | `VHS-Revive-Studio-2.1.0-Linux-x64.rar` | 374 MB |

**Install:** extract the archive anywhere (internal drive, external drive, USB stick), then run
- Windows: `VHS Revive Studio.exe` (if it does not start: `Launch (debug console).bat` shows why)
- macOS: `VHS Revive Studio.app`; the app is not signed, so the first time right-click it and choose **Open**
- Linux: `vhs-revive-studio` (in-app audio playback uses the `libportaudio2` package if installed)

Projects and presets from 1.x open unchanged.

## Highlights

### Diagnose before restoring
- **VHS Tape Doctor**: 23 measured defects (noise, colour bleeding and shift, dropouts, tracking errors, jitter,
  flicker, frozen frames, ghosts, halos, blocks, banding, audio hiss, clipping, hum...) with level and confidence,
  a quality score, the probable standard and field order, the audio / video offset when it can be measured,
  and a diagnostic report in HTML, PDF, TXT or JSON.
- **Auto Restore** in four modes (Light, Balanced, Heavy, Archive Preservation), previewed in the viewer before
  you apply it.

### Restore
- **11 new filters**: Advanced Tracking Repair, Luma and Chroma Ghost Removal, Chroma Dropout Repair, Freeze Frame
  Repair, VHS Halo Removal, Anti-Ringing, Deblocking, Debanding, Film Grain Preservation, Black & White Recovery.
- **Double-rate deinterlacing** (50p / 59.94p) with automatic field order.
- **Scene detection**: temporal filters never mix two shots.
- **Masks** (rectangle, ellipse, free shape) and **keyframes** for every filter.
- **30 presets** (SECAM, PAL, NTSC, LP / EP, S-VHS, Video8, Hi8, Digital8, MiniDV, Betamax, TV, animation, family
  videos, black & white...), with descriptions, import and export.

### See and hear
- **Video scopes**: waveform, RGB parade, vectorscope, histograms, clipping indicators.
- Split in both directions, **T** for an instant original / restored switch, comparison snapshots.
- **Audio section**: hiss, clicks, crackle, hum with harmonics, EQ, loudness, limiter, delay, wow & flutter,
  Apollo AI, with waveform, spectrogram, meters and **in-app A / B playback**.

### Work faster
- **Ten-category navigation** and an **Advanced Tools** tab (scenes, masks / keyframes overview, history).
- **Undo / redo**, **auto-save and crash recovery**, **batch processing** of whole folders.
- **Restoration report** next to each exported video.
- Render cache sized to the chain: heavy presets up to **5.7x faster**.

### Export
- New **AV1** and **Avid DNxHR** formats; **NVIDIA NVENC, Intel Quick Sync, AMD AMF, Apple VideoToolbox**
  encoders, each test-encoded first with an automatic fallback to the software encoder.
- Export profiles (archive, mezzanine, editing, YouTube 1080p / 4K, small file), output frame rate, Rec.709 for HD,
  file size estimate, export log.

### AI
- 13 OpenModelDB models bundled (VHS clean-up, de-artefacting, upscaling).
- AI tab: hardware, processing device, measured speed and export time estimate.
- Optional **NVIDIA CUDA pack** (downloaded only if you ask, about 2.5 GB) and optional **OpenCL** acceleration.
- **VRNE (VHS Revive Neural Engine)**: the complete training, validation and export tools for nine modules.
  No VRNE model is included yet: a model only appears in the program once it has been trained and beats the
  classical filters.

<table>
  <tr>
    <td width="50%"><img src="https://raw.githubusercontent.com/Aaronstanley78/VHS-Revive-Studio-Restoration/main/docs/images/screenshot_doctor.png" alt="Tape Doctor"></td>
    <td width="50%"><img src="https://raw.githubusercontent.com/Aaronstanley78/VHS-Revive-Studio-Restoration/main/docs/images/screenshot_audio.png" alt="Audio"></td>
  </tr>
  <tr>
    <td><img src="https://raw.githubusercontent.com/Aaronstanley78/VHS-Revive-Studio-Restoration/main/docs/images/screenshot_scopes.png" alt="Scopes"></td>
    <td><img src="https://raw.githubusercontent.com/Aaronstanley78/VHS-Revive-Studio-Restoration/main/docs/images/screenshot_batch.png" alt="Batch"></td>
  </tr>
</table>

## Tested

On generated test clips (not real tapes):

| Check | Result |
|---|---|
| 1.2.3 presets after the engine changes | 39 / 39 reference frames identical |
| Test suite | 23 / 23 passed (also from the packaged Linux build) |
| Freeze frame rebuild | PSNR 17.1 dB -> 38.2 dB |
| Debanding | PSNR 43.2 dB -> 46.1 dB |
| Mains hum 50 Hz | about 27 dB lower |
| A/V offset, sound 120 ms late | measured 118 ms |
| SECAM VHS - Extreme Damage render speed | 11.8 s -> 2.1 s per frame |

## Known limitations

- No VRNE model is included (see above).
- Hardware encoders, CUDA and OpenCL speed could not be tested on the build machine (no graphics card).
- Graphics card use is measured on NVIDIA cards only.
- The A/V offset needs sudden events seen and heard together; otherwise it is reported as not estimated.
- Wow & flutter correction needs steady tones (music).
- The interface is in English.

## Verify your download (SHA-256)

```
c8fd5d009df9219e8b40e9fab652f953125e754be505c206167541e66993a7ad  VHS-Revive-Studio-2.1.0-Windows-x64.rar
054d551644daf8a5d29440924084d86ea30c7e31a1b885b98552cd47380ef047  VHS-Revive-Studio-2.1.0-macOS-AppleSilicon.rar
cb8b67ec757e199cfedb84c3db5c890415bd5c36622c4805072cd6b418e3a8b4  VHS-Revive-Studio-2.1.0-macOS-Intel.rar
b82f21ede6c30332590975752e22191731e628e0793f71e6d4e8f4866e3c2e1a  VHS-Revive-Studio-2.1.0-Linux-x64.rar
```

Full list of changes: [CHANGELOG.md](https://github.com/Aaronstanley78/VHS-Revive-Studio-Restoration/blob/main/CHANGELOG.md)
· Guides: [VHS restoration](https://github.com/Aaronstanley78/VHS-Revive-Studio-Restoration/blob/main/docs/guides/VHS_RESTORATION_GUIDE.md),
[Audio](https://github.com/Aaronstanley78/VHS-Revive-Studio-Restoration/blob/main/docs/guides/AUDIO_GUIDE.md),
[AI](https://github.com/Aaronstanley78/VHS-Revive-Studio-Restoration/blob/main/docs/guides/AI_GUIDE.md)

VHS Revive Studio is released under the MIT License. Bundled components and AI models keep their own licenses
(see THIRD_PARTY_NOTICES.md); some AI models are for non-commercial use only.
