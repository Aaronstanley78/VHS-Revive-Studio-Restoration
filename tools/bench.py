import sys, time
sys.path.insert(0, "/home/claude/vhsrevive/app")
import cv2
from vhsrevive.engine.video_io import VideoSource
from vhsrevive.engine.pipeline import Pipeline
from vhsrevive.engine.presets import builtin_presets
from vhsrevive.engine.filters import chain_from_dicts
src = VideoSource(sys.argv[1]); print(src.width, src.height, src.fps, src.frame_count)
pre = builtin_presets()
chain = pre[sys.argv[2] if len(sys.argv)>2 else "SECAM VHS - Standard"]
# per-filter timing
from vhsrevive.engine.filters import FrameContext
import numpy as np
for f in chain_from_dicts(chain):
    if not f.enabled: continue
    r=f.radius(); fr={o:src.get(30+o) for o in range(-r,r+1)}
    memo=lambda n,j,fn: fn()
    t=time.time(); out=f.process(FrameContext(fr,30,memo,25)); print("%-30s %6.1f ms"%(f.name,(time.time()-t)*1000))
p = Pipeline(src, chain)
t=time.time(); a=p.render(30); print("first render %.2fs"%(time.time()-t))
t=time.time()
for i in range(31,41): p.render(i)
print("sequential %.0f ms/frame"%((time.time()-t)*100))
cv2.imwrite("/home/claude/work/orig30.png", src.get(30)); cv2.imwrite("/home/claude/work/proc30.png", a)
