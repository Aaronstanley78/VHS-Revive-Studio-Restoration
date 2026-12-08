# VRNE 1.0 - training guide

VHS Revive Neural Engine: *Preserve the past. Restore with intelligence.*

VRNE models are trained on clean video degraded by the VHS degradation generator
(`app/vhsrevive/vrne/degrade.py`), then exported to ONNX and run by the program with ONNX Runtime.
No VRNE model is shipped until one has been trained and validated as described below: the program runs
normally without them and only shows validated models.

## 1. Requirements

- A computer with an NVIDIA graphics card (8 GB recommended; 4 GB works with the `low` profile). Training on
  the processor works but is 20 to 50 times slower.
- Python 3.10+ with `torch`, `numpy`, `opencv-python`, `onnx`, `onnxruntime`; FFmpeg in the PATH.

```
pip install torch --index-url https://download.pytorch.org/whl/cu124
pip install numpy opencv-python onnx onnxruntime
```

## 2. Training data (licences)

Use only clean, high-quality video that you are allowed to use for training and for distributing the model:
your own recordings, public-domain films, CC0 / CC-BY / CC-BY-SA material (credit the authors in the model
card). List every file in `manifest.csv`:

```
file,licence,source_url,note
my_garden_4k.mp4,OWN,,shot by me
prelinger_1956_film.mp4,PD,https://archive.org/details/...,public domain
```

Files with any other licence value are skipped. Aim for 30+ different videos with varied content (faces,
landscapes, interiors, text, animation, low light).

## 3. Prepare

```
python tools/vrne/data.py   # used as a library; run:
python -c "import sys; sys.path.insert(0,'tools/vrne'); import data; data.prepare('manifest.csv', 'videos', 'data/vrne', 200, (720, 576))"
```

Each sample is a run of 5 consecutive frames. The split is made **by video**: frames of one video are only in one of train / validation / test.

## 4. Train

Nine modules can be trained, each on its own focused degradation:

| Task | Module | Frames | Classical reference used for validation |
|---|---|---|---|
| denoise | AI Denoise | 3 | Temporal + Spatial Denoise |
| chroma | AI Chroma Restoration | 3 | Chroma Cleanup + Chroma Ghost Removal |
| detail | AI Detail Recovery | 3 | Detail Enhance |
| halo | AI Halo Removal | 3 | VHS Halo Removal + Luma Ghost Removal |
| dropout | AI Dropout Repair | 3 | Dropout Removal + Chroma Dropout Repair |
| tracking | AI Tracking Repair | 3 | Advanced Tracking Repair + Line Jitter / TBC |
| temporal | AI Temporal Restoration | 5 | Temporal Denoise + Flicker + Dropout Removal |
| sr2 / sr4 | AI Super Resolution x2 / x4 | 1 | bicubic upscale |

Super-resolution models must also beat the 13 OpenModelDB upscalers you already have to be worth using.

```
python tools/vrne/train.py --data data/vrne/index.json --task denoise --profile medium --out runs/denoise
python tools/vrne/train.py --data data/vrne/index.json --task chroma  --profile medium --out runs/chroma
python tools/vrne/train.py --data data/vrne/index.json --task temporal --profile medium --out runs/temporal
python tools/vrne/train.py --data data/vrne/index.json --task sr2 --profile medium --out runs/sr2
```

Interrupted? Add `--resume runs/denoise/last.pt`. Progress is written to `runs/<task>/metrics.csv`.
60 epochs of the `medium` profile take about 10 to 20 hours on an RTX 3060.

## 5. Validate and export

```
python tools/vrne/export_onnx.py --ckpt runs/denoise/best.pt --data data/vrne/index.json \
    --name "VRNE Denoise 1.0" --out models/vrne/vrne_denoise_1_0 --trained-on "34 videos, see manifest"
```

The script compares the model with the classical filters on the **test** set (PSNR, SSIM). Then check the
model on real VHS captures in the program (copy the two files to `models/vrne`, temporarily set
`"validated": true` in the card, compare before/after on several tapes: faces must not change, no invented
texture, no flicker). If it is better, export again with `--visual-ok`: the card gets `"validated": true`.

## 6. Install

Copy `name.onnx` and `name.json` to the `models/vrne` folder of the program (or `user/models/vrne`). The model
then appears in AI Restoration and in the VRNE Neural Engine filter.
