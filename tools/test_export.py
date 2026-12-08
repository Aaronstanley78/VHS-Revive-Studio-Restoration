import sys, time
sys.path.insert(0, "/home/claude/vhsrevive/app")
from vhsrevive.engine.export import ExportRunner
from vhsrevive.engine.presets import builtin_presets
if __name__ == "__main__":
    codec = sys.argv[3] if len(sys.argv)>3 else "H.264 MP4 (recommended)"
    job = dict(source=sys.argv[1], output=sys.argv[2], chain=builtin_presets()["SECAM VHS - Standard"],
               start=0, end=int(sys.argv[5]) if len(sys.argv)>5 else 74, fps=25.0, codec=codec, crf=18, speed="veryfast",
               audio=True, hiss=True, hum="50 Hz", normalize=True, workers=int(sys.argv[4]) if len(sys.argv)>4 else 2)
    r = ExportRunner(job, progress=lambda d,t,f,e: print("\r%d/%d %.1ffps" % (d,t,f), end=""), log=print)
    print(r.run())
