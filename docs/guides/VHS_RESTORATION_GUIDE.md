# VHS restoration guide (VHS Revive Studio 2.0)

## 1. Capture well first

Restoration cannot bring back what the capture lost. Capture in SD, interlaced, lossless (CAPTURE section:
FFV1 in MOV), with the audio peaks around -12 dB. Clean the VCR heads, use the tracking control of the VCR
on damaged tapes, and capture difficult passages twice if needed.

The left rail gives direct access to the ten work categories: Video Restoration, Tape Doctor, Auto Restore,
AI Restoration, Color, Audio, Video Scopes, Advanced Tools, Batch and Export.

## 2. Diagnose: VHS Tape Doctor

1. Import the capture and open the **DOCTOR** tab.
2. Click **Analyse Clip**. 24 extracts spread over the tape are measured (use more for long tapes).
3. Read the score and the defect list. Each defect has a measured value, a level (None, Mild, Moderate,
   Severe) and a confidence. A low confidence means the measurement was unstable across the extracts.
4. **A/V sync**: when the sound has clear events seen in the picture (doors, claps, cuts), the offset between
   sound and picture is measured; if the extracts agree, "Apply audio delay" corrects it.
5. The standard (PAL / SECAM / NTSC) is an estimate from the frame rate, line count and colour pattern.
   Choose the preset for the standard you know your tape uses.

## 3. Restore: Auto Restore or a preset

- **Auto Restore**: choose a mode, click **Preview** to see the result in the viewer, then **Apply** (Ctrl+Z
  undoes it) or **Cancel preview**.
  - Light: gentle, keeps the original look.
  - Balanced: recommended for most tapes, double-rate deinterlacing (50p / 59.94p).
  - Heavy: badly damaged tapes; check faces and fine detail.
  - Archive Preservation: repairs defects only (no sharpening, no colour change, original frame rate).
- **Presets**: 30 presets by medium and situation, each with a description under the drop-down.

## 4. Fine-tune

- The chain list can show one category only (Video Restoration, Color, Detail, AI Restoration, Effects).
- Work from the top of the chain down: geometry (TBC, head switching, tracking), defects (dropouts,
  chroma dropouts, freeze frames), deinterlacing, colour, noise, detail.
- **Scenes**: click Scenes in the viewer bar before using strong temporal filters (denoise, flicker,
  stabilizer): they then never mix two shots.
- **Masks**: under any filter, draw a rectangle, ellipse or free shape on the picture to limit the filter to
  that area (for example, denoise the sky more than the faces).
- **Keyframes**: turn on Animate, move to a frame, change a parameter; repeat at another frame. Values are
  interpolated in between. Diamonds on the timeline mark the keyframes.
- **Scopes**: the waveform shows if blacks are crushed or whites clipped (dashed lines at 16 and 235); the
  vectorscope shows colour casts (the cloud should centre on the middle for neutral scenes).
- **Compare**: Split (H changes the direction), Side by Side, Difference, T for an instant original /
  restored switch. Snapshot > Comparison saves both pictures side by side.

## 5. Common defects and the filter to use

| Defect | Filter |
|---|---|
| Wobbly vertical edges | Line Jitter / TBC |
| Torn band at the bottom | Head-Switching Noise |
| Noisy horizontal bands, torn lines | Advanced Tracking Repair |
| White or black streaks | Dropout Removal |
| Colour flashes or grey patches | Chroma Dropout Repair |
| Coloured sparkles (SECAM) | SECAM Chroma Restoration |
| Colour smearing to the right | Chroma Cleanup, Chroma Ghost Removal |
| Echo of edges to the right | Luma Ghost Removal |
| Bright or dark rims around edges | VHS Halo Removal, Anti-Ringing |
| Blocks (digitised from MPEG / DV) | Deblocking |
| Steps in gradients | Debanding |
| Repeated frames in motion | Freeze Frame Repair |
| Old black and white film with colour noise | Black & White Recovery |
| Plastic look after denoise | Film Grain Preservation |

## 6. Export

Choose a profile in the EXPORT tab (Archive lossless, mezzanine, editing, YouTube...), check the frame
rate and the size estimate, keep the **Restoration report** on, and click Render Now. The report lists the
settings, the Tape Doctor result, the frames rebuilt by freeze frame repair and any warning.

The source file is never modified; outputs never overwrite an existing file.
