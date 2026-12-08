"""Train a VRNE model.

    python tools/vrne/train.py --data data/vrne/index.json --task denoise --profile medium --out runs/denoise
    tasks: denoise, chroma, detail, halo, dropout, tracking, temporal (5 frames), sr2, sr4
    python tools/vrne/train.py ... --resume runs/denoise/last.pt        (continue an interrupted training)

Profiles (pick the one your graphics card can hold):
    low     4 GB VRAM or CPU: base 24, patch 96,  batch 4
    medium  8 GB VRAM:        base 32, patch 128, batch 8
    high    16+ GB VRAM:      base 48, patch 192, batch 12
Checkpoints: last.pt every epoch, best.pt when the validation PSNR improves, metrics.csv with every epoch.
Loss: Charbonnier (robust L1) + 0.1 x gradient loss (keeps edges, avoids smoothing).
"""
import argparse
import csv
import math
import os
import sys
import time

import torch
import torch.nn.functional as F

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from model import build, count_params         # noqa: E402
from data import VHSDataset                    # noqa: E402
from metrics import psnr, ssim                 # noqa: E402

TASKS = ["denoise", "chroma", "detail", "halo", "dropout", "tracking", "temporal", "sr2", "sr4"]
PROFILES = {"low": dict(base=24, patch=96, batch=4), "medium": dict(base=32, patch=128, batch=8),
            "high": dict(base=48, patch=192, batch=12)}


def charbonnier(a, b, eps=1e-3):
    return torch.sqrt((a - b) ** 2 + eps * eps).mean()


def grad_loss(a, b):
    def g(t):
        return t[..., :, 1:] - t[..., :, :-1], t[..., 1:, :] - t[..., :-1, :]
    ax, ay = g(a)
    bx, by = g(b)
    return (ax - bx).abs().mean() + (ay - by).abs().mean()


def evaluate(model, loader, device, max_batches=None):
    model.eval()
    ps, ss, n = 0.0, 0.0, 0
    with torch.no_grad():
        for k, (x, y) in enumerate(loader):
            if max_batches and k >= max_batches:
                break
            x, y = x.to(device), y.to(device)
            o = model(x).clamp(0, 1)
            ps += psnr(o, y).sum().item()
            ss += ssim(o, y).sum().item()
            n += x.shape[0]
    model.train()
    return ps / max(1, n), ss / max(1, n)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--task", choices=TASKS, default="denoise")
    ap.add_argument("--profile", choices=list(PROFILES), default="medium")
    ap.add_argument("--frames", type=int, choices=[1, 3, 5], default=0,
                    help="input frames (default: 5 for temporal, 1 for super resolution, 3 otherwise)")
    ap.add_argument("--epochs", type=int, default=60)
    ap.add_argument("--steps", type=int, default=0, help="limit steps per epoch (0 = whole set)")
    ap.add_argument("--lr", type=float, default=2e-4)
    ap.add_argument("--out", required=True)
    ap.add_argument("--resume", default="")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--device", default="cuda" if torch.cuda.is_available() else "cpu")
    a = ap.parse_args()
    prof = PROFILES[a.profile]
    if not a.frames:
        a.frames = 5 if a.task == "temporal" else 1 if a.task in ("sr2", "sr4") else 3
    os.makedirs(a.out, exist_ok=True)
    dev = torch.device(a.device)
    model = build(a.task, a.frames, prof["base"]).to(dev)
    print("VRNE %s, %d frames, %.2f M parameters, device %s" % (a.task, a.frames, count_params(model) / 1e6, dev))
    tr = VHSDataset(a.data, "train", prof["patch"], a.task, a.frames)
    va = VHSDataset(a.data, "val", prof["patch"], a.task, a.frames, fixed_seed=1000)
    tl = torch.utils.data.DataLoader(tr, batch_size=prof["batch"], shuffle=True, num_workers=a.workers, drop_last=True)
    vl = torch.utils.data.DataLoader(va, batch_size=prof["batch"], shuffle=False, num_workers=a.workers)
    opt = torch.optim.AdamW(model.parameters(), lr=a.lr, weight_decay=1e-4)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=a.epochs)
    start, best = 0, -1.0
    if a.resume:
        ck = torch.load(a.resume, map_location=dev, weights_only=False)
        model.load_state_dict(ck["model"])
        opt.load_state_dict(ck["opt"])
        sched.load_state_dict(ck["sched"])
        start, best = ck["epoch"] + 1, ck.get("best", -1.0)
        print("resumed at epoch %d (best PSNR %.2f)" % (start, best))
    log = os.path.join(a.out, "metrics.csv")
    new_log = not os.path.exists(log)
    with open(log, "a", newline="") as fh:
        w = csv.writer(fh)
        if new_log:
            w.writerow(["epoch", "loss", "val_psnr", "val_ssim", "seconds"])
        for ep in range(start, a.epochs):
            t0 = time.time()
            tot, nb = 0.0, 0
            for k, (x, y) in enumerate(tl):
                if a.steps and k >= a.steps:
                    break
                x, y = x.to(dev), y.to(dev)
                o = model(x)
                loss = charbonnier(o, y) + 0.1 * grad_loss(o, y)
                opt.zero_grad(set_to_none=True)
                loss.backward()
                torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
                opt.step()
                tot += loss.item()
                nb += 1
            sched.step()
            vp, vs = evaluate(model, vl, dev, max_batches=a.steps or None)
            w.writerow([ep, tot / max(1, nb), vp, vs, round(time.time() - t0, 1)])
            fh.flush()
            ck = {"model": model.state_dict(), "opt": opt.state_dict(), "sched": sched.state_dict(), "epoch": ep,
                  "best": max(best, vp), "args": vars(a), "profile": prof}
            torch.save(ck, os.path.join(a.out, "last.pt"))
            if vp > best:
                best = vp
                torch.save(ck, os.path.join(a.out, "best.pt"))
            print("epoch %d  loss %.4f  val PSNR %.2f dB  SSIM %.4f  (%.0f s)" % (ep, tot / max(1, nb), vp, vs,
                                                                                  time.time() - t0))


if __name__ == "__main__":
    main()
