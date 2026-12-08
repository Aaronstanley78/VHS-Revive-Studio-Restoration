"""Regression check: render every built-in preset on a test clip and compare with stored reference frames.

    python tests/regress.py record <clip> <ref.npz>     store the current output as reference
    python tests/regress.py check  <clip> <ref.npz>     compare the current output with the reference

Presets with AI models or NVAI are skipped (too slow on CPU and not part of the classical engine).
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "app"))
from vhsrevive.engine.video_io import VideoSource          # noqa: E402
from vhsrevive.engine.pipeline import Pipeline             # noqa: E402
from vhsrevive.engine import presets                       # noqa: E402

FRAMES = (3, 20, 41)


def renders(clip):
    out = {}
    for name, chain in presets.builtin_presets().items():
        if any(d.get("enabled") and d.get("id") in ("aimodel", "nvai") for d in chain):
            continue
        src = VideoSource(clip)
        pipe = Pipeline(src, chain)
        for i in FRAMES:
            out["%s|%d" % (name, i)] = pipe.render(i)
        src.close()
    return out


def main():
    mode, clip, ref = sys.argv[1], sys.argv[2], sys.argv[3]
    cur = renders(clip)
    if mode == "record":
        np.savez_compressed(ref, **{k.replace("|", "__"): v for k, v in cur.items()})
        print("recorded %d frames" % len(cur))
        return 0
    data = np.load(ref)
    bad = 0
    for k, v in cur.items():
        key = k.replace("|", "__")
        if key not in data:
            print("NEW   %s" % k)
            continue
        r = data[key]
        if r.shape != v.shape:
            print("SHAPE %s %s -> %s" % (k, r.shape, v.shape))
            bad += 1
            continue
        d = np.abs(r.astype(np.int16) - v.astype(np.int16))
        status = "OK   " if d.max() == 0 else ("DIFF " if d.max() > 1 else "~1  ")
        if d.max() > 1:
            bad += 1
        print("%s %-45s max %3d  mean %.4f" % (status, k, d.max(), d.mean()))
    print("%d preset frames differ" % bad)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
