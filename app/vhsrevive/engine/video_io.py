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

# Containers OpenCV seeks reliably in; everything else is decoded through FFmpeg directly.
OPENCV_EXTENSIONS = {".avi", ".mp4", ".mov", ".mkv", ".m4v", ".webm", ".wmv", ".asf", ".3gp", ".3g2",
                     ".mxf", ".nut", ".y4m", ".dv", ".flv", ".f4v", ".divx", ".xvid", ".qt"}

VIDEO_FORMAT_GROUPS = {
    "Common video": [".avi", ".mp4", ".m4v", ".mkv", ".mov", ".qt", ".wmv", ".asf", ".flv", ".f4v", ".webm",
                     ".ogv", ".ogg", ".ogm", ".3gp", ".3g2", ".divx", ".xvid", ".rm", ".rmvb", ".nut", ".mxf",
                     ".gxf", ".y4m", ".ivf", ".nsv", ".amv", ".mjpg", ".mjpeg", ".h264", ".264", ".h265",
                     ".265", ".hevc", ".avc", ".m1v", ".m2v", ".m4e", ".mpv", ".vc1", ".yuv", ".dirac", ".drc",
                     ".swf", ".gif", ".apng"],
    "DVD / camcorder / broadcast": [".vob", ".mpg", ".mpeg", ".mpe", ".m2p", ".ps", ".ts", ".m2t", ".m2ts",
                                    ".mts", ".tp", ".trp", ".tod", ".mod", ".dv", ".dif", ".hdv", ".vro",
                                    ".evo", ".dat", ".pva", ".wtv", ".dvr-ms", ".rec", ".r3d", ".cine", ".mve"],
    "Retro game / multimedia": [".san", ".snm", ".nut", ".anim", ".bik", ".bk2", ".smk", ".roq", ".vqa",
                                ".cpk", ".film", ".str", ".xa", ".xmv", ".thp", ".fli", ".flc", ".flx",
                                ".dxa", ".cin", ".mm", ".vmd", ".seq", ".avs", ".anm", ".rpl", ".4xm",
                                ".vid", ".gdv", ".wve", ".vp6", ".uv", ".uv2", ".dct", ".mad", ".mpc",
                                ".vb", ".son", ".hnm", ".bfi", ".c93", ".iff", ".jv", ".lvf", ".mtv", ".mvi",
                                ".rl2", ".tmv", ".txd", ".yop", ".cdxl", ".xl", ".pmp", ".ipu", ".pdv",
                                ".kux", ".viv", ".brp", ".cvg", ".pss", ".sfd", ".usm", ".imx", ".svs",
                                ".mjpg", ".smjpeg", ".cdg", ".nuv", ".wc3", ".alp", ".bnk", ".sdns",
                                ".mjp", ".ivr", ".vqf"],
}
VIDEO_EXTENSIONS = tuple(sorted({e for g in VIDEO_FORMAT_GROUPS.values() for e in g}))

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


class _CVSource:
    """OpenCV random-access reader with a small LRU cache."""
    backend = "OpenCV"
    dar = None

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


def _parse_ffmpeg_info(txt):
    info = {}
    m = re.search(r"Duration:\s*(\d+):(\d+):([\d.]+)", txt)
    if m:
        info["duration"] = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))
    m = re.search(r"Stream #[^\n]*?Video:([^\n]*)", txt)
    if m:
        line = m.group(1)
        mm = re.search(r"[ ,](\d{2,5})x(\d{2,5})", line)
        if mm:
            info["width"], info["height"] = int(mm.group(1)), int(mm.group(2))
        for pat in (r"([\d.]+)\s*fps", r"([\d.]+)\s*tbr"):
            mm = re.search(pat, line)
            if mm:
                try:
                    v = float(mm.group(1))
                    if 1 <= v <= 240:
                        info["fps"] = v
                        break
                except ValueError:
                    pass
        mm = re.search(r"DAR (\d+):(\d+)", line)
        if mm and int(mm.group(2)):
            info["dar"] = int(mm.group(1)) / int(mm.group(2))
    return info


class _FFSource:
    """Frame reader that decodes through an FFmpeg process.

    Works with every format FFmpeg can demux (VOB/MPEG-PS, transport streams, LucasArts SAN,
    Bink, Smacker, RoQ, VQA, FLIC, PlayStation STR ...). Sequential reads stream from a running
    process; random access restarts the decoder with an accurate seek.
    """
    backend = "FFmpeg"

    def __init__(self, path, cache_size=48):
        self.path = path
        self.ff = ffmpeg_exe()
        if not self.ff:
            raise IOError("FFmpeg is required to read this format.")
        r = run_quiet([self.ff, "-hide_banner", "-nostdin", "-i", path], timeout=60)
        txt = r.stderr.decode("utf-8", "replace")
        info = _parse_ffmpeg_info(txt)
        if "width" not in info:
            raise IOError("No video stream found in: %s" % os.path.basename(path))
        self.width, self.height = info["width"], info["height"]
        self.fps = info.get("fps", 25.0)
        self.dar = info.get("dar")
        self._lock = threading.RLock()
        self._cache = OrderedDict()
        self._cache_size = cache_size
        self._proc = None
        self._next = -1
        self._last_good = None
        dur = info.get("duration")
        ext = os.path.splitext(path)[1].lower()
        small = os.path.getsize(path) < 400 * 1024 * 1024
        if not dur or (small and ext not in (".vob", ".mpg", ".mpeg", ".ts", ".m2ts", ".mts")):
            n = self._count_frames()
            self.frame_count = n if n > 0 else max(1, int(round((dur or 1) * self.fps)))
        else:
            self.frame_count = max(1, int(dur * self.fps + 0.5))
        first = self.get(0)
        if first is None:
            raise IOError("Cannot decode video: %s" % path)
        self.height, self.width = first.shape[:2]

    def _decode_args(self):
        return ["-map", "0:v:0", "-an", "-sn", "-dn", "-r", fps_fraction(self.fps),
                "-s", "%dx%d" % (self.width, self.height), "-f", "rawvideo", "-pix_fmt", "bgr24", "-"]

    def _count_frames(self):
        try:
            r = run_quiet([self.ff, "-hide_banner", "-nostdin", "-i", self.path, "-map", "0:v:0",
                           "-r", fps_fraction(self.fps), "-f", "null", "-"], timeout=600)
            found = re.findall(r"frame=\s*(\d+)", r.stderr.decode("utf-8", "replace"))
            return int(found[-1]) if found else 0
        except Exception:
            return 0

    def _start(self, i):
        self._stop()
        cmd = [self.ff, "-hide_banner", "-nostdin", "-loglevel", "error"]
        if i > 0:
            cmd += ["-ss", "%.6f" % (i / self.fps)]
        cmd += ["-i", self.path] + self._decode_args()
        fs = self.width * self.height * 3
        self._proc = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                      stderr=subprocess.DEVNULL, bufsize=fs * 2, creationflags=NO_WINDOW)
        self._next = i

    def _stop(self):
        if self._proc is not None:
            try:
                self._proc.kill()
                self._proc.stdout.close()
                self._proc.wait(timeout=2)
            except Exception:
                pass
        self._proc = None
        self._next = -1

    def _read_one(self):
        fs = self.width * self.height * 3
        buf = bytearray()
        while len(buf) < fs:
            chunk = self._proc.stdout.read(fs - len(buf))
            if not chunk:
                break
            buf.extend(chunk)
        if len(buf) < fs:
            return None
        return np.frombuffer(bytes(buf), np.uint8).reshape(self.height, self.width, 3).copy()

    def get(self, i):
        i = max(0, min(int(i), self.frame_count - 1))
        with self._lock:
            if i in self._cache:
                self._cache.move_to_end(i)
                return self._cache[i]
            jump = max(30, int(self.fps * 3))
            if self._proc is None or not (self._next <= i <= self._next + jump):
                self._start(i)
            frame = None
            while self._next <= i:
                frame = self._read_one()
                if frame is None:
                    break
                idx = self._next
                self._next += 1
                self._cache[idx] = frame
                if len(self._cache) > self._cache_size:
                    self._cache.popitem(last=False)
            if frame is None:
                # end of stream reached earlier than the estimated length
                if self._next > 0 and self._next < self.frame_count:
                    self.frame_count = max(1, self._next)
                self._stop()
                return self._last_good
            self._last_good = frame
            return frame

    def close(self):
        with self._lock:
            self._stop()


class _AVSource:
    """Frame-exact reader built on PyAV (FFmpeg libraries).

    On open, the packets of the video stream are scanned once to build a timestamp index, which
    gives an exact frame count and frame-accurate random access in formats where OpenCV seeking is
    unreliable: DVD VOB / MPEG program streams, transport streams, and retro game video
    (LucasArts SAN, Smacker, RoQ, VQA, FLIC, Sega FILM, PlayStation STR, Interplay MVE ...).
    """
    backend = "FFmpeg (frame-indexed)"

    def __init__(self, path, cache_size=48):
        import av
        self._av = av
        self.path = path
        self._lock = threading.RLock()
        self._cache = OrderedDict()
        self._cache_size = cache_size
        self._last_good = None
        self._open()
        st = self.stream
        self.width = st.codec_context.width
        self.height = st.codec_context.height
        sar = st.sample_aspect_ratio
        self.dar = float(sar * self.width / self.height) if sar and self.height else None
        # ---- timestamp index
        pts, keys = [], []
        for pkt in self.container.demux(st):
            if pkt.size == 0:
                continue
            t = pkt.pts if pkt.pts is not None else pkt.dts
            pts.append(t)
            if pkt.is_keyframe and t is not None:
                keys.append(t)
        self.indexed = len(pts) > 0 and all(t is not None for t in pts)
        if self.indexed:
            self.pts = sorted(set(pts))
            self.pts_index = {t: k for k, t in enumerate(self.pts)}
            self.keys = sorted(set(keys)) or [self.pts[0]]
            self.frame_count = len(self.pts)
        else:
            self.pts, self.pts_index, self.keys = [], {}, []
            self.frame_count = max(1, len(pts))
        # ---- frame rate
        fps = None
        for r in (st.average_rate, st.guessed_rate, st.base_rate):
            try:
                if r and 1 <= float(r) <= 240:
                    fps = float(r)
                    break
            except Exception:
                pass
        if self.indexed and len(self.pts) > 2 and st.time_base:
            d = np.diff(np.array(self.pts[:500], dtype=np.float64)) * float(st.time_base)
            d = d[d > 0]
            if len(d) and fps is None:
                fps = 1.0 / float(np.median(d))
        self.fps = fps if fps and 1 <= fps <= 240 else 25.0
        self._iter = None
        self._next = None
        self._reset_decoder(0)
        first = self.get(0)
        if first is None:
            raise IOError("Cannot decode video: %s" % path)
        self.height, self.width = first.shape[:2]

    def _open(self):
        self.container = self._av.open(self.path, mode="r")
        self.stream = self.container.streams.video[0]
        self.stream.thread_type = "AUTO"

    def _reset_decoder(self, target, back=1):
        """Position the decoder before frame `target`.

        Seeks `back` keyframes before the target (open-GOP safe). Timestamp seeking in program
        streams can land late, so get() retries further back and finally restarts from the start.
        """
        k = 0
        if self.indexed:
            tpts = self.pts[target]
            k = int(np.searchsorted(self.keys, tpts, side="right")) - 1
            k = max(0, k - back)
        if k > 0:
            kp = self.keys[k]
            try:
                self.container.seek(int(kp), stream=self.stream, backward=True, any_frame=False)
                self._min_idx = self.pts_index.get(kp, 0)
            except Exception:
                k = 0
        if k <= 0:
            try:
                self.container.close()
            except Exception:
                pass
            self._open()
            self._min_idx = 0
        self._iter = self.container.decode(self.stream)
        self._seq = -1          # running counter for streams without timestamps
        self._next = None
        self._first = None
        self._from_start = k <= 0

    def _to_bgr(self, frame):
        if frame.width != self.width or frame.height != self.height or frame.format.name != "bgr24":
            frame = frame.reformat(width=self.width, height=self.height, format="bgr24")
        return np.ascontiguousarray(frame.to_ndarray())

    def get(self, i):
        i = max(0, min(int(i), self.frame_count - 1))
        with self._lock:
            hit = self._cache.get(i)
            if hit is not None:
                self._cache.move_to_end(i)
                return hit
            jump = max(30, int(self.fps * 3))
            back = 1
            if self._next is None or not (self._next <= i <= self._next + jump):
                if not (self._next is None and self._iter is not None and i == 0):
                    self._reset_decoder(i, back)
            best = None
            while True:
                try:
                    frame = next(self._iter)
                except StopIteration:
                    if self._next is not None and self._next < self.frame_count and not self.indexed:
                        self.frame_count = max(1, self._next)
                    self._next = None
                    self._iter = None
                    break
                except Exception:
                    continue           # corrupt packet: skip it
                if self.indexed and frame.pts is not None and frame.pts in self.pts_index:
                    idx = self.pts_index[frame.pts]
                else:
                    self._seq += 1
                    idx = self._seq if not self.indexed else (self._next or self._min_idx)
                if self.indexed:
                    self._seq = idx
                if self._first is None:
                    self._first = idx
                    if idx > i and not self._from_start:
                        back *= 3                 # seek landed after the target: go further back
                        self._reset_decoder(i, back)
                        continue
                if idx < self._min_idx:
                    continue
                img = self._to_bgr(frame)
                self._cache[idx] = img
                if len(self._cache) > self._cache_size:
                    self._cache.popitem(last=False)
                self._next = idx + 1
                if idx <= i:
                    best = img
                if idx >= i:
                    break
            out = self._cache.get(i)
            if out is None:
                out = best if best is not None else self._last_good
            if out is not None:
                self._last_good = out
            return out

    def close(self):
        with self._lock:
            try:
                self.container.close()
            except Exception:
                pass


def _has_pyav():
    try:
        import av  # noqa: F401
        return True
    except Exception:
        return False


def VideoSource(path, cache_size=48):
    """Open a video with the most reliable backend for its format."""
    ext = os.path.splitext(path)[1].lower()
    if ext in OPENCV_EXTENSIONS:
        try:
            src = _CVSource(path, cache_size)
            if src.frame_count > 2:
                mid = src.frame_count // 2
                if src.get(mid) is None or src.get(0) is None:
                    raise IOError("seek test failed")
            return src
        except Exception:
            pass
    errors = []
    if _has_pyav():
        try:
            return _AVSource(path, cache_size)
        except Exception as e:
            errors.append(str(e))
    if ffmpeg_exe():
        try:
            return _FFSource(path, cache_size)
        except Exception as e:
            errors.append(str(e))
    try:
        return _CVSource(path, cache_size)
    except Exception as e:
        errors.append(str(e))
    raise IOError(errors[0] if errors else "Unsupported file")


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
        try:
            self.proc.stdin.write(np.ascontiguousarray(frame).tobytes())
        except (BrokenPipeError, OSError):
            err = ""
            try:
                err = self.proc.stderr.read().decode("utf-8", "replace").strip()
            except Exception:
                pass
            lines = [l for l in err.splitlines() if l.strip()]
            raise RuntimeError("FFmpeg encoder stopped: " + (lines[0] if lines else "unknown error"))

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
