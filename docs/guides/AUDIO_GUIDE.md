# Audio restoration guide

Open the **AUDIO** section with a clip selected. The settings belong to the clip and are used when it is
exported. When "Restore the sound" is on, the simple audio options of the Export panel are ignored.

## Analyse

- **Waveform and spectrogram** of the whole sound track (quiet recordings are zoomed for display).
- **Measurements** on the first 2 minutes: peak level, noise floor in the hiss band (4 to 16 kHz), clipping,
  DC offset, 50 and 60 Hz hum, channel balance, bandwidth.
- **Level meters**: peak and RMS of each channel over the selected extract.

## Typical settings

| Problem | Setting |
|---|---|
| Tape hiss | Tape hiss reduction 20 to 50 %. Above 60 % the sound may become metallic. |
| Clicks, crackle | Click removal, Crackle removal |
| Distorted peaks | Repair clipping |
| Hum (Europe 50 Hz, America / Japan 60 Hz) | Mains hum + 4 to 8 harmonics |
| Rumble, handling noise | Rumble high-pass 40 to 90 Hz |
| Linear (non hi-fi) VHS track | Low-pass about 10 kHz, Mono (mix both channels) |
| Uneven loudness | Loudness: Balanced (-16 LUFS); YouTube: -14 LUFS |
| Sound out of sync | Audio delay in ms (positive delays the sound) |
| Pitch wobble (music) | Wow & flutter correction |
| Lossy, dull sound | Apollo AI restoration (slow without a graphics card) |

Start from a preset (VHS Hi-Fi stereo, VHS linear mono track, Worn tape, Mains hum, Camcorder voice,
Archive) and adjust.

## Before / after

Choose the start and length of an extract (or click the waveform), press **Prepare A/B**, then **Play**. The
**A / B** button switches between the original and the restored sound at the same position, without a gap;
Loop repeats the extract. Wow & flutter and Apollo are applied at export only.

On Linux the player needs the libportaudio2 package (installed on most desktops); without it, and on a
computer without an audio output, the extracts open in your audio player instead.

## How wow & flutter correction works

The pitch of steady tones is followed over time to measure the speed variation of the tape, then the sound
is resampled to cancel it. Speech and noise give no reliable measurement: the correction is then skipped and
the export log says so.
