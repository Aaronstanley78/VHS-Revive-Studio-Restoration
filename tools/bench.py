"""Benchmark every filter of a preset on one clip.

Usage: python tools/bench.py <video> ["Preset name"]
"""
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "app"))

from vhsrevive.engine.video_io import VideoSource
from vhsrevive.engine.pipeline import Pipeline
from vhsrevive.engine.presets import builtin_presets
from vhsrevive.engine.filters import chain_from_dicts, FrameContext

src = VideoSource(sys.argv[1])
print("%dx%d  %.3f fps  %d frames" % (src.width, src.height, src.fps, src.frame_count))
chain = builtin_presets()[sys.argv[2] if len(sys.argv) > 2 else "SECAM VHS - Standard"]
mid = src.frame_count // 2
for f in chain_from_dicts(chain):
    if not f.enabled:
        continue
    r = f.radius()
    frames = {o: src.get(mid + o) for o in range(-r, r + 1)}
    t = time.time()
    f.process(FrameContext(frames, mid, lambda n, j, fn: fn(), src.fps))
    print("%-30s %7.1f ms" % (f.name, (time.time() - t) * 1000))
p = Pipeline(src, chain)
t = time.time()
p.render(mid)
print("first frame (cold cache)  %.2f s" % (time.time() - t))
t = time.time()
for i in range(mid + 1, mid + 11):
    p.render(i)
print("sequential               %.0f ms/frame" % ((time.time() - t) * 100))
