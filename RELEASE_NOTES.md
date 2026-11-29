# VHS Revive Studio 1.2.0

This release adds QTGMC-style motion-compensated deinterlacing and professional lossless and
intermediate export formats: Apple ProRes up to 4444 XQ, HuffYUV and MagicYUV with all their variants.

![Deinterlacing comparison](https://raw.githubusercontent.com/<your-account>/vhs-revive-studio/main/docs/images/deinterlace_comparison.png)

## New in 1.2

### QTGMC-style deinterlacing

- New **"QTGMC-style (motion compensated)"** method in the Deinterlace filter.
- Every field is bobbed with edge-directed interpolation, the neighbouring fields are
  motion-compensated with dense optical flow and blended with per-pixel confidence weights, then a
  halo-limited sharpening step restores detail.
- The **11 QTGMC presets**: Placebo, Very Slow, Slower, Slow, Medium, Fast, Faster, Very Fast,
  Super Fast, Ultra Fast and Draft.
- **Sharpness** control and **source match** option (keeps the original lines of the displayed field).
- New preset **"SECAM VHS - Best quality (QTGMC)"**; "SECAM VHS - Heavy damage" now uses it as well.

This is an independent implementation built into VHS Revive Studio, inspired by QTGMC. It does not
require AviSynth, VapourSynth or any plugin.

### New export formats

| Format | Codec variants |
|---|---|
| Apple ProRes MOV | 422 Proxy, 422 LT, 422, 422 HQ, 4444, **4444 XQ** |
| HuffYUV AVI | HuffYUV YUV 4:2:2 (classic), HuffYUV RGB 24-bit, HuffYUV RGBA 32-bit, FFVHuff YUV 4:2:0, FFVHuff YUV 4:2:2, FFVHuff YUV 4:4:4, FFVHuff RGB |
| MagicYUV AVI | YUV 4:2:2 (M8Y2), YUV 4:2:0 (M8Y0), YUV 4:4:4 (M8Y4), YUVA 4:4:4:4 (M8YA), RGB (M8RG), RGBA (M8RA), Grayscale (M8G0) |

- A **Codec** drop-down lists the variants of the selected format, and a **Prediction** drop-down
  (median, gradient, plane or left, depending on the codec) is shown for HuffYUV and MagicYUV.
- AVI exports use PCM audio and are compatible with the classic HuffYUV and MagicYUV codecs.
- Every format works with the export resolutions added in 1.1 (up to 3840x2160).

### Improvements

- AVI exports are rendered in AVI segments and joined without timestamp conversion.
- Encoder errors now show the FFmpeg message.
- The render queue shows the codec variant of each job.

## Download

| File | Description |
|---|---|
| `VHS_Revive_Studio_1.2_Portable_x64.rar` | Portable build for Windows 10 / 11 64-bit (Python, Qt, OpenCV and FFmpeg included) |
| Source code (zip / tar.gz) | Generated automatically by GitHub |

## Upgrading from 1.1

Extract the new archive and start `VHS Revive Studio.exe`. To keep your custom presets, copy the
`user\presets` folder from the previous version into the new one. Projects (`.vhsr`) open unchanged.

## Notes

- QTGMC-style deinterlacing is the slowest method (about 3 to 5 times slower than motion-adaptive);
  use the Fast or Faster presets for previews and Slower or Placebo for the final render.
- Lossless formats produce large files: about 25 to 60 GB per hour for standard-definition HuffYUV or
  MagicYUV, and much more at HD and UHD resolutions.
- Output is single-rate (25p / 29.97p); double-rate deinterlacing is planned.

## Checksums

```
SHA-256  VHS_Revive_Studio_1.2_Portable_x64.rar
32f5666ebd74e898497a091e17b11116f2dfc17b01f2384776129a23fb3e3b1d
```

Full history: [CHANGELOG.md](CHANGELOG.md)
