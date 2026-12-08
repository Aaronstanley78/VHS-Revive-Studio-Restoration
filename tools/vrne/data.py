"""VRNE training data.

prepare(): reads a folder of CLEAN source videos listed in a licence manifest, splits them BY VIDEO into
train / validation / test (frames of one video never appear in two sets), and stores frame triplets as PNG.

VHSDataset: random crops of clean triplets, degraded on the fly with the VHS degradation generator
(vhsrevive.vrne.degrade). The same degradation recipe is applied to the three frames of a triplet, with its own
random noise per frame, like a real tape. Validation / test samples use fixed seeds so metrics are comparable
between runs.
"""
import csv
import json
import os
import random
import subprocess
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "app"))
from vhsrevive.vrne import degrade as D        # noqa: E402

ALLOWED_LICENCES = {"CC0", "CC-BY", "CC-BY-SA", "PD", "OWN", "PERMISSION"}


def read_manifest(path):
    """CSV with columns: file, licence, source_url, note. Only licences that allow training are accepted."""
    rows = []
    with open(path, newline="", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            lic = (r.get("licence") or "").strip().upper()
            if lic not in ALLOWED_LICENCES:
                print("skipped (licence %r does not allow training): %s" % (lic, r.get("file")))
                continue
            rows.append(r)
    return rows


def prepare(manifest, video_dir, out_dir, triplets_per_video=200, size=None, seed=1, split=(0.8, 0.1, 0.1)):
    rows = read_manifest(manifest)
    rng = random.Random(seed)
    rng.shuffle(rows)
    n = len(rows)
    if n < 3:
        raise SystemExit("at least 3 licensed videos are needed (train / validation / test are split by video)")
    n_va = max(1, int(round(n * split[1])))
    n_te = max(1, int(round(n * split[2])))
    n_tr = n - n_va - n_te
    sets = {"train": rows[:n_tr], "val": rows[n_tr:n_tr + n_va], "test": rows[n_tr + n_va:]}
    index = {}
    for name, items in sets.items():
        index[name] = []
        for r in items:
            vid = os.path.join(video_dir, r["file"])
            dst = os.path.join(os.path.abspath(out_dir), name, os.path.splitext(os.path.basename(r["file"]))[0])
            os.makedirs(dst, exist_ok=True)
            n_frames = _extract(vid, dst, triplets_per_video * 5, size)
            for k in range(0, n_frames - 4, 5):
                index[name].append([os.path.join(dst, "%06d.png" % (k + j)) for j in range(5)])
    with open(os.path.join(out_dir, "index.json"), "w") as fh:
        json.dump({"sets": index, "videos": {k: [r["file"] for r in v] for k, v in sets.items()}}, fh, indent=1)
    print("train %d / val %d / test %d sequences of 5 frames" % tuple(len(index[k]) for k in ("train", "val", "test")))


def _extract(video, dst, max_frames, size):
    # runs of 5 consecutive frames (the temporal module uses 5, the others the middle 3 or 1)
    vf = "select='lt(mod(n\\,11)\\,5)'"
    if size:
        vf += ",scale=%d:%d" % size
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", video, "-vf", vf, "-vsync", "0", "-start_number", "0",
                    "-frames:v", str(max_frames), os.path.join(dst, "%06d.png")], check=True)
    return len([f for f in os.listdir(dst) if f.endswith(".png")])


class VHSDataset:
    def __init__(self, index_path, split="train", patch=128, task="denoise", frames=3, fixed_seed=None):
        import torch  # noqa: F401
        with open(index_path) as fh:
            self.items = json.load(fh)["sets"][split]
        self.patch = patch
        self.task = task
        self.frames = frames
        self.fixed = fixed_seed

    def __len__(self):
        return len(self.items)

    def _ranges(self):
        t = self.task
        if t == "denoise":
            return {"luma_noise": (1.0, 12.0), "chroma_noise": (1.0, 12.0)}, "noise"
        if t == "chroma":
            return {"chroma_bw": (0, 8), "chroma_shift": (-3.0, 3.0), "chroma_ghost": (0.0, 0.35),
                    "chroma_dropouts": (0, 3), "standard_amount": (0.0, 1.0)}, "chroma"
        if t == "detail":
            return {"hblur": (0.8, 3.0), "luma_noise": (0.0, 4.0), "jpeg": (70, 100)}, "detail"
        if t == "halo":
            return {"halo": (0.15, 0.8), "halo_radius": (1.0, 3.5), "ghost": (0.0, 0.25)}, "halo"
        if t == "dropout":
            return {"dropouts": (1, 12), "chroma_dropouts": (0, 3)}, "dropout"
        if t == "tracking":
            return {"tracking": (0.2, 1.0), "jitter": (0.0, 2.5)}, "tracking"
        if t == "temporal":
            return {"luma_noise": (2.0, 10.0), "chroma_noise": (2.0, 10.0), "dropouts": (0, 3)}, "temporal"
        if t in ("sr2", "sr4"):
            return {}, "sr"
        return None, "all"

    def __getitem__(self, i):
        import torch
        seed = (self.fixed + i) if self.fixed is not None else random.randrange(1 << 30)
        rng = np.random.default_rng(seed)
        paths = self.items[i]
        c = len(paths) // 2
        h_ = self.frames // 2
        paths = paths[c - h_:c + h_ + 1]
        clean = [cv2.imread(p) for p in paths]
        h, w = clean[0].shape[:2]
        p = min(self.patch, h, w)
        scale = int(self.task[2]) if self.task in ("sr2", "sr4") else 1
        p -= p % (4 * scale)
        y, x = int(rng.integers(0, h - p + 1)), int(rng.integers(0, w - p + 1))
        clean = [c[y:y + p, x:x + p] for c in clean]
        if rng.random() < 0.5 and self.fixed is None:
            clean = [c[:, ::-1] for c in clean]
        ranges, stage = self._ranges()
        params = D.random_params(rng, ranges)
        if stage == "sr":
            deg = [D.downscale(np.ascontiguousarray(c), scale, rng) for c in clean]
        else:
            # same recipe for every frame of the sequence, own random noise per frame (like a real tape);
            # the temporal module also varies flicker per frame
            deg = [D.degrade(np.ascontiguousarray(c), params, seed=seed * 7 + k, stage=stage)
                   for k, c in enumerate(clean)]
        x_in = np.concatenate([d[..., ::-1].astype(np.float32) / 255 for d in deg], 2).transpose(2, 0, 1)
        target = clean[len(clean) // 2][..., ::-1].astype(np.float32).transpose(2, 0, 1) / 255
        return torch.from_numpy(np.ascontiguousarray(x_in)), torch.from_numpy(np.ascontiguousarray(target))
