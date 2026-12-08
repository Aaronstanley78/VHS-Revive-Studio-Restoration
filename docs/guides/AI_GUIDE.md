# AI guide

VHS Revive Studio uses three kinds of AI, all running on your computer (no internet connection needed
after installation, no data sent anywhere).

## 1. AI Model filter (13 OpenModelDB models, included)

Add **AI Model** to the chain (category AI Restoration) and choose a model: VHS clean-up, compression
artefact removal, colour bleeding, sharpening, upscaling x2 / x4. The models run with ONNX Runtime:
DirectML on Windows (any recent graphics card), CoreML on macOS, the processor on Linux. If the graphics
card runs out of memory the tile size is halved automatically, then the processor is used.

Some models are licensed for **non-commercial use only** (CC BY-NC-SA 4.0): see models/MODEL_LICENSES.txt.

## 2. NVAI-open (optional download)

The Export tab's AI stage installs NVAI-open on demand for SeedVR2 restoration and RelayVSR x2 upscaling
(NVIDIA graphics card with 8 GB or more).

## 3. VRNE - VHS Revive Neural Engine

VRNE models are trained specifically on VHS degradations. **Version 2.0.0 ships without a VRNE model**: the
training, validation and export tools are in `tools/vrne` (see its README). A VRNE model appears in the
program only if its card says `"validated": true`, which the export script writes only when the model beats
the classical filters on held-out test footage and you confirmed a visual check on real tapes.

Install a model with **AI tab > Install VRNE Model** (the .onnx file and its .json card), then restart.
Archive preservation mode limits every pixel change to three times the measured noise level, so the model
can clean but cannot invent detail.

### VRNE modules

AI Denoise, AI Chroma Restoration, AI Detail Recovery, AI Halo Removal, AI Dropout Repair, AI Tracking Repair,
AI Temporal Restoration (uses 5 frames) and AI Super Resolution x2 / x4. Each is trained separately with
`tools/vrne/train.py --task ...` and must beat its classical counterpart (bicubic for super resolution) on the
test set before it can be validated.

## Faster AI and filters (optional)

- **NVIDIA CUDA pack** (Windows and Linux): AI tab > Download & Install (about 2.5 GB from PyPI, only when you
  click), then "Use it" and restart. Every AI model then runs with CUDA. Untick or Remove to go back.
- **OpenCL**: AI tab > "Use OpenCL for Spatial Denoise". Click Measure first: the gain depends on the graphics
  card and its driver; the result can differ from the processor by a few code values.

## AI tab

- **Hardware**: processor, memory, graphics adapters, AI acceleration available, FFmpeg encoders.
- **Test Hardware Encoders**: real 1-second test encode with each hardware encoder.
- **Processing device**: Auto, GPU or CPU for every AI filter of the clip.
- **Performance estimate**: renders frames of the current clip with the current chain and reports the
  speed, processor and memory use (and NVIDIA GPU use), plus the estimated time for the In/Out range.
  "Measure Each Filter" shows which filter is slow.
