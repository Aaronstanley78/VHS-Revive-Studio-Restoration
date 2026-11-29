"""Rendering / export: parallel segment rendering + FFmpeg concat and audio mux."""
import multiprocessing as mp
import os
import queue
import shutil
import tempfile
import time
import traceback

import cv2
import numpy as np

from .video_io import VideoSource, FFmpegWriter, ffmpeg_exe, run_quiet, probe_media
from .pipeline import Pipeline

PCM = ["-c:a", "pcm_s16le"]
AAC = ["-c:a", "aac", "-b:a", "192k"]

# Every export format, with an optional list of codec variants (shown in a second drop-down)
# and an optional list of prediction methods for lossless intra codecs.
CODECS = {
    "H.264 MP4 (recommended)": {"ext": ".mp4", "audio": AAC, "lossy": True},
    "H.265 / HEVC MP4 (smaller)": {"ext": ".mp4", "audio": AAC, "lossy": True},
    "Apple ProRes MOV (editing)": {
        "ext": ".mov", "audio": PCM, "lossy": False, "default": "ProRes 422 HQ",
        "variants": {
            "ProRes 422 Proxy": ["-c:v", "prores_ks", "-profile:v", "0", "-pix_fmt", "yuv422p10le"],
            "ProRes 422 LT": ["-c:v", "prores_ks", "-profile:v", "1", "-pix_fmt", "yuv422p10le"],
            "ProRes 422": ["-c:v", "prores_ks", "-profile:v", "2", "-pix_fmt", "yuv422p10le"],
            "ProRes 422 HQ": ["-c:v", "prores_ks", "-profile:v", "3", "-pix_fmt", "yuv422p10le"],
            "ProRes 4444": ["-c:v", "prores_ks", "-profile:v", "4", "-pix_fmt", "yuv444p10le"],
            "ProRes 4444 XQ": ["-c:v", "prores_ks", "-profile:v", "5", "-pix_fmt", "yuv444p10le"],
        },
        "extra": ["-vendor", "apl0"],
    },
    "HuffYUV AVI (lossless)": {
        "ext": ".avi", "audio": PCM, "lossy": False, "default": "HuffYUV - YUV 4:2:2 (classic)",
        "variants": {
            "HuffYUV - YUV 4:2:2 (classic)": ["-c:v", "huffyuv", "-pix_fmt", "yuv422p"],
            "HuffYUV - RGB 24-bit": ["-c:v", "huffyuv", "-pix_fmt", "rgb24"],
            "HuffYUV - RGBA 32-bit": ["-c:v", "huffyuv", "-pix_fmt", "bgra"],
            "FFVHuff - YUV 4:2:0": ["-c:v", "ffvhuff", "-pix_fmt", "yuv420p"],
            "FFVHuff - YUV 4:2:2": ["-c:v", "ffvhuff", "-pix_fmt", "yuv422p"],
            "FFVHuff - YUV 4:4:4": ["-c:v", "ffvhuff", "-pix_fmt", "yuv444p"],
            "FFVHuff - RGB (planar)": ["-c:v", "ffvhuff", "-pix_fmt", "gbrp"],
        },
        "predictions": {"Median (smallest files)": "median", "Plane": "plane", "Left (fastest)": "left"},
    },
    "MagicYUV AVI (lossless)": {
        "ext": ".avi", "audio": PCM, "lossy": False, "default": "YUV 4:2:2 (M8Y2)",
        "variants": {
            "YUV 4:2:2 (M8Y2)": ["-c:v", "magicyuv", "-pix_fmt", "yuv422p"],
            "YUV 4:2:0 (M8Y0)": ["-c:v", "magicyuv", "-pix_fmt", "yuv420p"],
            "YUV 4:4:4 (M8Y4)": ["-c:v", "magicyuv", "-pix_fmt", "yuv444p"],
            "YUVA 4:4:4:4 (M8YA)": ["-c:v", "magicyuv", "-pix_fmt", "yuva444p"],
            "RGB (M8RG)": ["-c:v", "magicyuv", "-pix_fmt", "gbrp"],
            "RGBA (M8RA)": ["-c:v", "magicyuv", "-pix_fmt", "gbrap"],
            "Grayscale (M8G0)": ["-c:v", "magicyuv", "-pix_fmt", "gray"],
        },
        "predictions": {"Median (smallest files)": "median", "Gradient": "gradient", "Left (fastest)": "left"},
    },
    "FFV1 MKV (lossless archive)": {"ext": ".mkv", "audio": ["-c:a", "flac"], "lossy": False},
}

# Export resolutions offered in the GUI (None = keep the size produced by the restoration chain)
RESOLUTIONS = {
    "Source (chain output)": None,
    "720x576 (SD / DVD PAL)": (720, 576),
    "1280x720 (HD 720p)": (1280, 720),
    "1920x1080 (Full HD 1080p)": (1920, 1080),
    "3840x2160 (4K UHD)": (3840, 2160),
}
SOURCE_ASPECTS = {
    "4:3 (standard VHS)": 4 / 3,
    "16:9 (anamorphic widescreen)": 16 / 9,
    "Square pixels (use pixel size)": None,
}
FIT_MODES = ["Fit (black bars)", "Crop to fill", "Stretch"]

SPEEDS = ["ultrafast", "veryfast", "faster", "fast", "medium", "slow", "slower", "veryslow"]


def video_args(codec, crf, speed, variant=None, prediction=None):
    spec = CODECS.get(codec, {})
    if codec.startswith("H.264"):
        return ["-c:v", "libx264", "-crf", str(crf), "-preset", speed, "-pix_fmt", "yuv420p"]
    if codec.startswith("H.265"):
        return ["-c:v", "libx265", "-crf", str(crf), "-preset", speed, "-pix_fmt", "yuv420p",
                "-x265-params", "log-level=error"]
    variants = spec.get("variants")
    if variants:
        args = list(variants.get(variant) or variants[spec["default"]])
        preds = spec.get("predictions")
        if preds:
            pred = preds.get(prediction) or list(preds.values())[0]
            # classic HuffYUV cannot combine RGB with the median predictor
            if "huffyuv" in args and pred == "median" and ("rgb24" in args or "bgra" in args):
                pred = "plane"
            if pred == "plane" and "huffyuv" not in args:
                pred = "median"
            args += ["-pred", pred]
        return args + list(spec.get("extra", []))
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


def target_display_aspect(size):
    """720x576 is stored with non-square pixels and displayed as 4:3; other targets are square-pixel."""
    tw, th = size
    if (tw, th) in ((720, 576), (720, 480)):
        return 4 / 3
    return tw / th


def aspect_flag(dar):
    for name, val in (("4:3", 4 / 3), ("16:9", 16 / 9)):
        if abs(dar - val) < 0.01:
            return name
    return "%.4f" % dar


def source_display_aspect(job, w, h):
    """Display aspect ratio of the frames produced by the restoration chain."""
    sa = SOURCE_ASPECTS.get(job.get("src_aspect") or "", 4 / 3)
    if sa is None:
        return w / h
    if h <= 600 and w <= 1024:      # standard-definition storage (720x576, 704x480, 768x576 ...)
        return sa
    return w / h                     # the chain already produced a square-pixel HD frame


def _even(v):
    v = int(round(v))
    return max(2, v - (v % 2))


def scale_to_output(frame, size, sda, mode):
    """Scale a frame to the export resolution, respecting the picture aspect ratio."""
    tw, th = size
    h, w = frame.shape[:2]
    if (w, h) == (tw, th) and mode != "Stretch" and abs(sda - target_display_aspect(size)) < 0.01:
        return frame
    up = tw * th > w * h
    interp = cv2.INTER_LANCZOS4 if up else cv2.INTER_AREA
    if mode == "Stretch":
        return cv2.resize(frame, (tw, th), interpolation=interp)
    tda = target_display_aspect(size)
    if mode == "Crop to fill":
        pw, ph = _even(tw * max(1.0, sda / tda)), _even(th * max(1.0, tda / sda))
        pic = cv2.resize(frame, (pw, ph), interpolation=interp)
        x0, y0 = (pw - tw) // 2, (ph - th) // 2
        return np.ascontiguousarray(pic[y0:y0 + th, x0:x0 + tw])
    pw, ph = _even(tw * min(1.0, sda / tda)), _even(th * min(1.0, tda / sda))
    pic = cv2.resize(frame, (pw, ph), interpolation=interp)
    if (pw, ph) == (tw, th):
        return pic
    canvas = np.zeros((th, tw, 3), np.uint8)
    x0, y0 = (tw - pw) // 2, (th - ph) // 2
    canvas[y0:y0 + ph, x0:x0 + pw] = pic
    return canvas


def output_geometry(job, chain_w, chain_h):
    """Return (width, height, display aspect) of the exported video."""
    size = RESOLUTIONS.get(job.get("resolution")) if job.get("resolution") else None
    if size is None:
        return _even(chain_w), _even(chain_h), None
    return size[0], size[1], target_display_aspect(size)


def _render_segment(job, seg_start, seg_end, seg_path, report, cancelled):
    src = VideoSource(job["source"])
    try:
        pipe = Pipeline(src, job["chain"], frame_range=(job["start"], job["end"]))
        cw, ch = pipe.output_size()
        w, h, dar = output_geometry(job, cw, ch)
        size = (w, h)
        sda = source_display_aspect(job, cw, ch)
        mode = job.get("fit_mode") or FIT_MODES[0]
        vargs = video_args(job["codec"], job["crf"], job["speed"], job.get("variant"), job.get("prediction"))
        if dar is not None:
            vargs = vargs + ["-aspect", aspect_flag(dar)]
        writer = FFmpegWriter(seg_path, w, h, src.fps, vargs)
        scale = dar is not None
        try:
            pending = 0
            for i in range(seg_start, seg_end + 1):
                if cancelled():
                    writer.kill()
                    return False
                fr = pipe.render(i)
                if scale:
                    fr = scale_to_output(fr, size, sda, mode)
                writer.write(fr)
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
            # intra-frame codecs are written straight into the final container type so the
            # segments can be joined with stream copy without timestamp conversion
            seg_ext = ".avi" if out.lower().endswith(".avi") else ".mkv"
            step = total / workers
            for k in range(workers):
                a = job["start"] + int(round(k * step))
                b = job["start"] + int(round((k + 1) * step)) - 1
                if b >= a:
                    bounds.append((a, b, os.path.join(tmp, "seg%03d%s" % (k, seg_ext))))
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
