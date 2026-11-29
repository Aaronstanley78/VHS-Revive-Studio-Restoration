"""Video input/output helpers (OpenCV for decoding, FFmpeg for encoding)."""
import os
import re
import sys
import shutil
import subprocess
import threading
from collections import OrderedDict

import cv2
import numpy as np

VIDEO_EXTENSIONS = (".avi", ".mp4", ".mkv", ".mov", ".mpg", ".mpeg", ".m2v", ".vob", ".ts",
                    ".m2ts", ".dv", ".wmv", ".flv", ".webm", ".3gp", ".mts", ".m4v", ".asf")

NO_WINDOW = 0x08000000 if sys.platform == "win32" else 0


def app_root():
    """Root folder of the portable installation (folder containing 'app')."""
    here = os.path.dirname(os.path.abspath(__file__))
    return os.path.abspath(os.path.join(here, "..", "..", ".."))


_FFMPEG = None


def ffmpeg_exe():
    global _FFMPEG
    if _FFMPEG and os.path.exists(_FFMPEG):
        return _FFMPEG
    candidates = []
    exe = "ffmpeg.exe" if sys.platform == "win32" else "ffmpeg"
    candidates.append(os.path.join(app_root(), "bin", exe))
    try:
        import imageio_ffmpeg
        candidates.append(imageio_ffmpeg.get_ffmpeg_exe())
    except Exception:
        pass
    w = shutil.which("ffmpeg")
    if w:
        candidates.append(w)
    for c in candidates:
        if c and os.path.exists(c):
            _FFMPEG = c
            return c
    return None


def run_quiet(cmd, **kw):
    return subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                          creationflags=NO_WINDOW, **kw)


def probe_media(path):
    """Return a dict of extra info parsed from ffmpeg -i (audio, codec, field order)."""
    info = {"audio": None, "codec": None, "interlaced": None}
    ff = ffmpeg_exe()
    if not ff:
        return info
    try:
        r = run_quiet([ff, "-hide_banner", "-i", path], timeout=20)
        txt = r.stderr.decode("utf-8", "replace")
    except Exception:
        return info
    m = re.search(r"Stream #\S+.*?Video: ([^\n]+)", txt)
    if m:
        line = m.group(1)
        info["codec"] = re.sub(r"\s*\(.*", "", line.split(",")[0]).strip()
        if re.search(r"\b(top first|bottom first|tt|bb|tb|bt)\b", line):
            info["interlaced"] = True
        elif "progressive" in line:
            info["interlaced"] = False
    m = re.search(r"Stream #\S+.*?Audio: ([^\n]+)", txt)
    if m:
        parts = [re.sub(r"\s*\(.*?\)", "", p).strip() for p in m.group(1).split(",")]
        info["audio"] = ", ".join(parts[:3])
    return info


def fps_fraction(fps):
    for ref, frac in ((23.976, "24000/1001"), (29.97, "30000/1001"), (59.94, "60000/1001")):
        if abs(fps - ref) < 0.01:
            return frac
    if abs(fps - round(fps)) < 0.01:
        return str(int(round(fps)))
    return "%.5f" % fps


def guess_standard(fps, height):
    if abs(fps - 25) < 0.5 or abs(fps - 50) < 0.5 or height in (576, 288):
        return "PAL / SECAM (625 lines, 25 fps)"
    if abs(fps - 29.97) < 0.5 or abs(fps - 59.94) < 0.5 or height in (480, 486, 240):
        return "NTSC (525 lines, 29.97 fps)"
    return "Unknown"


def open_capture(path):
    """Prefer the FFmpeg backend (handles Unicode paths and nearly every capture format)."""
    cap = cv2.VideoCapture(path, cv2.CAP_FFMPEG)
    if not cap.isOpened():
        cap.release()
        cap = cv2.VideoCapture(path)
    return cap


def timecode(frame, fps):
    fps = fps or 25.0
    total = frame / fps
    h = int(total // 3600)
    m = int((total % 3600) // 60)
    s = int(total % 60)
    f = int(round(frame - int(total) * fps)) if fps else 0
    f = max(0, min(f, int(round(fps)) - 1))
    return "%02d:%02d:%02d:%02d" % (h, m, s, f)


class VideoSource:
    """Random-access frame reader with a small LRU cache."""

    def __init__(self, path, cache_size=48):
        self.path = path
        self.cap = open_capture(path)
        if not self.cap.isOpened():
            raise IOError("Cannot open video: %s" % path)
        self.width = int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        self.height = int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        self.fps = float(self.cap.get(cv2.CAP_PROP_FPS)) or 25.0
        if self.fps > 200 or self.fps < 1:
            self.fps = 25.0
        self.frame_count = int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT))
        self._next = 0
        self._lock = threading.RLock()
        self._cache = OrderedDict()
        self._cache_size = cache_size
        self._last_good = None
        if self.frame_count <= 0:
            self.frame_count = self._count_frames()
        else:
            self._validate_count()
        first = self.get(0)
        if first is None:
            raise IOError("Cannot decode video: %s" % path)
        self.height, self.width = first.shape[:2]

    def _count_frames(self):
        n = 0
        while self.cap.grab():
            n += 1
        self.cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
        self._next = 0
        return max(n, 1)

    def _validate_count(self):
        # Container frame counts are sometimes too high: back off until a frame decodes.
        n = self.frame_count
        for _ in range(12):
            if n <= 1:
                break
            self.cap.set(cv2.CAP_PROP_POS_FRAMES, n - 1)
            ok, _ = self.cap.read()
            if ok:
                break
            n = max(1, n - max(1, int(self.fps)))
        self.frame_count = max(1, n)
        self.cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
        self._next = 0

    def get(self, i):
        i = max(0, min(int(i), self.frame_count - 1))
        with self._lock:
            if i in self._cache:
                self._cache.move_to_end(i)
                return self._cache[i]
            if i != self._next:
                self.cap.set(cv2.CAP_PROP_POS_FRAMES, i)
            ok, frame = self.cap.read()
            if not ok or frame is None:
                self._next = -1
                if self._last_good is not None:
                    return self._last_good
                return None
            self._next = i + 1
            frame = np.ascontiguousarray(frame)
            self._last_good = frame
            self._cache[i] = frame
            if len(self._cache) > self._cache_size:
                self._cache.popitem(last=False)
            return frame

    def close(self):
        with self._lock:
            try:
                self.cap.release()
            except Exception:
                pass


class FFmpegWriter:
    """Pipe raw BGR frames into an ffmpeg encoder process."""

    def __init__(self, path, width, height, fps, codec_args):
        ff = ffmpeg_exe()
        if not ff:
            raise RuntimeError("FFmpeg was not found.")
        cmd = [ff, "-hide_banner", "-loglevel", "error", "-y",
               "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", "%dx%d" % (width, height),
               "-r", fps_fraction(fps), "-i", "-", "-an"] + list(codec_args) + [path]
        self.size = (width, height)
        self.proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL,
                                     stderr=subprocess.PIPE, creationflags=NO_WINDOW)

    def write(self, frame):
        h, w = frame.shape[:2]
        if (w, h) != self.size:
            frame = cv2.resize(frame, self.size, interpolation=cv2.INTER_AREA)
        self.proc.stdin.write(np.ascontiguousarray(frame).tobytes())

    def close(self):
        try:
            self.proc.stdin.close()
        except Exception:
            pass
        err = self.proc.stderr.read().decode("utf-8", "replace")
        code = self.proc.wait()
        if code != 0:
            raise RuntimeError("FFmpeg encoder failed: %s" % err.strip()[-600:])

    def kill(self):
        try:
            self.proc.kill()
        except Exception:
            pass
