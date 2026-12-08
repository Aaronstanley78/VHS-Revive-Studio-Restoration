"""Compare a VRNE model with the classical VHS Revive filters on the held-out TEST set.

denoise -> Temporal Denoise + Spatial Denoise (default settings)
chroma  -> Chroma Cleanup + Chroma Ghost Removal
Metrics: PSNR, SSIM (higher is better), temporal flicker (lower is better).
"""
import os
import sys

import numpy as np
import torch

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "..", "app"))
from data import VHSDataset                      # noqa: E402
from metrics import psnr, ssim                   # noqa: E402

def _c(*ids):
    return [{"id": i, "enabled": True, "values": {}} for i in ids]


CLASSIC = {"denoise": _c("tdenoise", "sdenoise"), "chroma": _c("chroma", "chromaghost"),
           "detail": _c("sharpen"), "halo": _c("dehalo", "lumaghost"), "dropout": _c("dropout", "chromadrop"),
           "tracking": _c("tracking", "tbc"), "temporal": _c("tdenoise", "flicker", "dropout")}
# super resolution: the classical reference is a bicubic upscale


class _Seq:
    def __init__(self, frames):
        self.f = frames
        self.fps = 25.0
        self.height, self.width = frames[0].shape[:2]
        self.frame_count = len(frames)

    def get(self, i):
        return self.f[max(0, min(len(self.f) - 1, i))]


def classic(x_np, task, frames):
    if task in ("sr2", "sr4"):
        import cv2
        k = int(task[2])
        c = frames // 2
        img = x_np[3 * c:3 * c + 3].transpose(1, 2, 0)
        up = cv2.resize(img, (img.shape[1] * k, img.shape[0] * k), interpolation=cv2.INTER_CUBIC)
        return torch.from_numpy(np.clip(up, 0, 1).transpose(2, 0, 1).copy())
    from vhsrevive.engine.pipeline import Pipeline
    seq = [np.ascontiguousarray((x_np[3 * k:3 * k + 3].transpose(1, 2, 0)[..., ::-1] * 255).round().astype(np.uint8))
           for k in range(frames)]
    p = Pipeline(_Seq(seq), CLASSIC[task])
    out = p.render(frames // 2)
    return torch.from_numpy(out[..., ::-1].astype(np.float32).transpose(2, 0, 1).copy() / 255)


def compare(model, index, task, frames, max_items=200, patch=256):
    ds = VHSDataset(index, "test", patch, task, frames, fixed_seed=5000)
    n = min(len(ds), max_items)
    acc = {"input": [0, 0], "classic": [0, 0], "model": [0, 0]}
    model.eval()
    with torch.no_grad():
        for i in range(n):
            x, y = ds[i]
            o = model(x[None]).clamp(0, 1)[0]
            c = classic(x.numpy(), task, frames)
            centre = x[3 * (frames // 2):3 * (frames // 2) + 3]
            if centre.shape[-2:] != y.shape[-2:]:      # super resolution: no same-size input to score
                centre = c
            for k, t in (("input", centre), ("classic", c), ("model", o)):
                acc[k][0] += psnr(t[None], y[None]).item()
                acc[k][1] += ssim(t[None], y[None]).item()
    return {k: {"psnr": round(v[0] / max(1, n), 3), "ssim": round(v[1] / max(1, n), 4)} for k, v in acc.items()} | \
        {"test_items": n}
