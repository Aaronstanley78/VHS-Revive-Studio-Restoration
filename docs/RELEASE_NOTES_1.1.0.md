# VHS Revive Studio 1.1.0

An update that adds a choice of export resolutions, from DVD quality up to 4K UHD, opens 100+ video
formats including retro game video, and fixes DVD VOB files that showed no picture.

![Export resolution](https://raw.githubusercontent.com/<your-account>/vhs-revive-studio/main/docs/images/screenshot_side_by_side_export.png)

## New in 1.1

### Export resolutions

- **Export resolution drop-down** in the Export tab:

  | Resolution | Use |
  |---|---|
  | Source (chain output) | Keeps the size produced by the restoration chain (previous behaviour) |
  | 720x576 | SD / DVD PAL, flagged as 4:3 |
  | 1280x720 | HD 720p |
  | 1920x1080 | Full HD 1080p |
  | 3840x2160 | 4K UHD |

- **Picture aspect** selector: 4:3 (standard VHS), 16:9 (anamorphic widescreen) or square pixels.
- **Scaling modes**:
  - *Fit (black bars)*: keeps the whole picture, adds side bars for 4:3 tapes in a 16:9 frame
  - *Crop to fill*: fills the frame by trimming the top and bottom
  - *Stretch*: fills the frame without preserving the picture shape
- A live hint under the options shows the resulting picture size, for example
  "Picture 1440x1080 centred with black side bars".
- The correct display aspect ratio is written to the exported file (4:3 for 720x576, 16:9 for HD and UHD).
- The render queue now shows the resolution of each job.

### Video formats

- **New frame-indexed decoder** (FFmpeg through PyAV). The file is scanned once on import, which gives
  an exact frame count and frame-accurate seeking.
- **100+ formats** can now be imported:

  | Group | Examples |
  |---|---|
  | Common video | AVI, MP4, MKV, MOV, WMV, FLV, WebM, OGV, RM / RMVB, MXF, GIF, raw H.264 / HEVC / MPEG-2 |
  | DVD, camcorder, broadcast | VOB, MPG, M2V, TS, M2TS, MTS, TOD, MOD, DV, HDV, VRO, DAT (VCD), WTV |
  | Retro game video | LucasArts SAN / SNM, Bink, Smacker, RoQ, Westwood VQA, Sega FILM / CPK, PlayStation STR, Interplay MVE, FLIC, DXA, id CIN, Sierra VMD, EA, Xbox XMV, Nintendo THP and more |

- The import dialog groups formats (common, DVD / broadcast, retro game) and files with any extension
  can be dropped onto the window.
- New **"Retro game video (FMV)"** preset for low-resolution game cutscenes.
- The decoder used for each clip is shown in the Clip Information panel.

### Fixes

- **DVD VOB files showed no picture** or the wrong frames after seeking. VOB, MPEG program streams and
  transport streams now use the frame-indexed decoder.
- Files that cannot be opened are listed in a single message.

### Export scaling

Scaling is applied after the restoration chain with Lanczos resampling, so all filters still work at
the original tape resolution.

## Download

| File | Description |
|---|---|
| `VHS_Revive_Studio_1.1_Portable_x64.rar` | Portable build for Windows 10 / 11 64-bit (Python, Qt, OpenCV and FFmpeg included) |
| Source code (zip / tar.gz) | Generated automatically by GitHub |

## Upgrading from 1.0

Extract the new archive and start `VHS Revive Studio.exe`. To keep your custom presets, copy the
`user\presets` folder from the 1.0 folder into the new one. Projects (`.vhsr`) from 1.0 open
unchanged.

## Notes

- Large VOB files are indexed on import; this takes a few seconds per gigabyte.

- 4K UHD renders take much longer and produce large files; H.265 or a higher CRF value is recommended
  for 4K delivery.
- Upscaling enlarges the restored picture but does not add real detail beyond what the tape contains.

## Checksums

```
SHA-256  VHS_Revive_Studio_1.1_Portable_x64.rar
f1f7101e94e602bea4e9c9469c5820380c1ea1ff7a21229b57fdbc9889e21032
```

Full history: [CHANGELOG.md](CHANGELOG.md)
