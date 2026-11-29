"""Rendering / export: parallel segment rendering + FFmpeg concat and audio mux."""
import multiprocessing as mp
import os
import queue
import shutil
import tempfile
import time
import traceback

from .video_io import VideoSource, FFmpegWriter, ffmpeg_exe, run_quiet, probe_media
from .pipeline import Pipeline

CODECS = {
    "H.264 MP4 (recommended)": {"ext": ".mp4", "audio": ["-c:a", "aac", "-b:a", "192k"]},
    "H.265 / HEVC MP4 (smaller)": {"ext": ".mp4", "audio": ["-c:a", "aac", "-b:a", "192k"]},
    "ProRes 422 HQ MOV (editing)": {"ext": ".mov", "audio": ["-c:a", "pcm_s16le"]},
    "FFV1 MKV (lossless archive)": {"ext": ".mkv", "audio": ["-c:a", "flac"]},
}
SPEEDS = ["ultrafast", "veryfast", "faster", "fast", "medium", "slow", "slower", "veryslow"]


def video_args(codec, crf, speed):
    if codec.startswith("H.264"):
        return ["-c:v", "libx264", "-crf", str(crf), "-preset", speed, "-pix_fmt", "yuv420p"]
    if codec.startswith("H.265"):
        return ["-c:v", "libx265", "-crf", str(crf), "-preset", speed, "-pix_fmt", "yuv420p",
                "-x265-params", "log-level=error"]
    if codec.startswith("ProRes"):
        return ["-c:v", "prores_ks", "-profile:v", "3", "-pix_fmt", "yuv422p10le"]
    return ["-c:v", "ffv1", "-level", "3", "-g", "1", "-slices", "4", "-slicecrc", "1",
            "-pix_fmt", "yuv444p"]


def audio_filter_chain(job):
    f = []
    if job.get("hum"):
        base = 60 if job.get("hum") == "60 Hz" else 50
        for k in (1, 2, 3):
            f.append("bandreject=f=%d:width_type=q:w=12" % (base * k))
    if job.get("hiss"):
        f.append("afftdn=nr=%d:nf=-30" % int(job.get("hiss_amount", 12)))
    if job.get("normalize"):
        f.append("loudnorm=I=-16:TP=-1.5:LRA=11")
    return ",".join(f)


def _render_segment(job, seg_start, seg_end, seg_path, report, cancelled):
    src = VideoSource(job["source"])
    try:
        pipe = Pipeline(src, job["chain"], frame_range=(job["start"], job["end"]))
        w, h = pipe.output_size()
        w -= w % 2
        h -= h % 2
        writer = FFmpegWriter(seg_path, w, h, src.fps, video_args(job["codec"], job["crf"], job["speed"]))
        try:
            pending = 0
            for i in range(seg_start, seg_end + 1):
                if cancelled():
                    writer.kill()
                    return False
                writer.write(pipe.render(i))
                pending += 1
                if pending >= 4:
                    report(pending)
                    pending = 0
            if pending:
                report(pending)
        except Exception:
            writer.kill()
            raise
        writer.close()
        return True
    finally:
        src.close()


def _worker(job, seg_start, seg_end, seg_path, q, cancel_ev, wid):
    try:
        import cv2
        cv2.setNumThreads(2)
        ok = _render_segment(job, seg_start, seg_end, seg_path,
                             lambda n: q.put(("p", wid, n)), cancel_ev.is_set)
        q.put(("done", wid, ok))
    except Exception:
        q.put(("err", wid, traceback.format_exc()))


def auto_workers(total_frames):
    cpus = os.cpu_count() or 2
    n = max(1, min(cpus - 1, 8))
    return max(1, min(n, total_frames // 120 or 1))


class ExportRunner:
    """Blocking export; call run() from a background thread."""

    def __init__(self, job, progress=None, log=None):
        self.job = job
        self.progress = progress or (lambda done, total, fps, eta: None)
        self.log = log or (lambda msg: None)
        self._cancel = False

    def cancel(self):
        self._cancel = True

    def run(self):
        job = self.job
        ff = ffmpeg_exe()
        if not ff:
            raise RuntimeError("FFmpeg not found - cannot export.")
        total = job["end"] - job["start"] + 1
        workers = job.get("workers") or auto_workers(total)
        workers = max(1, min(workers, total))
        out = job["output"]
        out_dir = os.path.dirname(os.path.abspath(out)) or "."
        os.makedirs(out_dir, exist_ok=True)
        tmp = tempfile.mkdtemp(prefix=".vhsrevive_", dir=out_dir)
        t0 = time.time()
        done = 0
        try:
            bounds = []
            step = total / workers
            for k in range(workers):
                a = job["start"] + int(round(k * step))
                b = job["start"] + int(round((k + 1) * step)) - 1
                if b >= a:
                    bounds.append((a, b, os.path.join(tmp, "seg%03d.mkv" % k)))
            self.log("Rendering %d frames with %d worker(s)..." % (total, len(bounds)))

            def tick(n):
                nonlocal done
                done += n
                el = max(time.time() - t0, 1e-3)
                fps = done / el
                eta = (total - done) / fps if fps > 0 else 0
                self.progress(done, total, fps, eta)

            if len(bounds) == 1:
                a, b, p = bounds[0]
                ok = _render_segment(job, a, b, p, tick, lambda: self._cancel)
                if not ok:
                    return False
            else:
                ctx = mp.get_context("spawn")
                q = ctx.Queue()
                ev = ctx.Event()
                procs = []
                for wid, (a, b, p) in enumerate(bounds):
                    pr = ctx.Process(target=_worker, args=(job, a, b, p, q, ev, wid), daemon=True)
                    pr.start()
                    procs.append(pr)
                finished = 0
                error = None
                while finished < len(procs):
                    if self._cancel:
                        ev.set()
                    try:
                        msg = q.get(timeout=0.25)
                    except queue.Empty:
                        if not any(p.is_alive() for p in procs) and finished < len(procs):
                            # drain remaining messages
                            try:
                                while True:
                                    msg = q.get_nowait()
                                    if msg[0] == "p":
                                        tick(msg[2])
                                    elif msg[0] in ("done", "err"):
                                        finished += 1
                                        if msg[0] == "err":
                                            error = msg[2]
                            except queue.Empty:
                                pass
                            if finished < len(procs):
                                error = error or "A render worker stopped unexpectedly."
                                break
                        continue
                    if msg[0] == "p":
                        tick(msg[2])
                    elif msg[0] == "done":
                        finished += 1
                    elif msg[0] == "err":
                        finished += 1
                        error = msg[2]
                        ev.set()
                for p in procs:
                    p.join(timeout=5)
                    if p.is_alive():
                        p.terminate()
                if error:
                    raise RuntimeError(error.strip().splitlines()[-1] if error else "Render failed")
                if self._cancel:
                    return False

            self.log("Muxing video and audio...")
            lst = os.path.join(tmp, "list.txt")
            with open(lst, "w", encoding="utf-8") as fh:
                for _, _, p in bounds:
                    fh.write("file '%s'\n" % p.replace("\\", "/").replace("'", "'\\''"))
            cmd = [ff, "-hide_banner", "-loglevel", "error", "-y",
                   "-f", "concat", "-safe", "0", "-i", lst]
            fps = job["fps"]
            has_audio = job.get("audio", True) and probe_media(job["source"]).get("audio")
            if has_audio:
                cmd += ["-ss", "%.4f" % (job["start"] / fps), "-t", "%.4f" % (total / fps),
                        "-i", job["source"], "-map", "0:v:0", "-map", "1:a:0"]
                cmd += ["-c:v", "copy"] + CODECS[job["codec"]]["audio"]
                af = audio_filter_chain(job)
                if af:
                    cmd += ["-af", af]
                cmd += ["-shortest"]
            else:
                cmd += ["-map", "0:v:0", "-c:v", "copy"]
            if out.lower().endswith((".mp4", ".mov")):
                cmd += ["-movflags", "+faststart"]
            if job["codec"].startswith("H.265"):
                cmd += ["-tag:v", "hvc1"]
            cmd += [out]
            r = run_quiet(cmd)
            if r.returncode != 0:
                raise RuntimeError("FFmpeg mux failed: " + r.stderr.decode("utf-8", "replace")[-600:])
            self.progress(total, total, done / max(time.time() - t0, 1e-3), 0)
            self.log("Finished in %.1f s -> %s" % (time.time() - t0, out))
            return True
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
