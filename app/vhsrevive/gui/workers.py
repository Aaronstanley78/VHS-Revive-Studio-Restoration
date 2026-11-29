"""Background workers: live preview, timeline thumbnails, render queue."""
import threading
import time
import traceback

import cv2
from PySide6.QtCore import QObject, Signal

from ..engine.video_io import VideoSource
from ..engine.pipeline import Pipeline
from ..engine.export import ExportRunner
from .viewer import to_qimage


class PreviewWorker(QObject):
    frameReady = Signal(int, object, object, float)
    failed = Signal(str)
    busy = Signal(bool)

    def __init__(self):
        super().__init__()
        self._cv = threading.Condition()
        self._req = None
        self._path = None
        self._src = None
        self._pipe = None
        self._chain_ver = None
        self._stop = False
        self._t = threading.Thread(target=self._loop, daemon=True)
        self._t.start()

    def request(self, path, chain_dicts, chain_ver, index, processed=True):
        with self._cv:
            self._req = (path, chain_dicts, chain_ver, index, processed)
            self._cv.notify()

    def idle(self):
        with self._cv:
            return self._req is None and not self._working

    _working = False

    def stop(self):
        with self._cv:
            self._stop = True
            self._cv.notify()

    def _loop(self):
        while True:
            with self._cv:
                while self._req is None and not self._stop:
                    self._cv.wait()
                if self._stop:
                    return
                req, self._req = self._req, None
                self._working = True
            path, chain, ver, idx, processed = req
            try:
                if path != self._path:
                    if self._src:
                        self._src.close()
                    self._src = VideoSource(path)
                    self._pipe = Pipeline(self._src, chain)
                    self._path = path
                    self._chain_ver = ver
                elif ver != self._chain_ver:
                    self._pipe.set_chain(chain)
                    self._chain_ver = ver
                orig = self._pipe.original(idx)
                proc = None
                ms = 0.0
                if processed:
                    self.busy.emit(True)
                    t = time.perf_counter()
                    proc = self._pipe.render(idx)
                    ms = (time.perf_counter() - t) * 1000
                self.frameReady.emit(idx, orig, proc, ms)
            except Exception as e:
                self.failed.emit("%s\n%s" % (e, traceback.format_exc(limit=3)))
            finally:
                with self._cv:
                    self._working = False
                    pending = self._req is not None
                if not pending:
                    self.busy.emit(False)


class ThumbWorker(QObject):
    thumb = Signal(str, int, object)

    def __init__(self):
        super().__init__()
        self._token = None

    def start(self, path, frame_count, n=48):
        self._token = path
        threading.Thread(target=self._run, args=(path, frame_count, n), daemon=True).start()

    def _run(self, path, frame_count, n):
        src = None
        try:
            src = VideoSource(path, cache_size=2)
            n = max(1, min(n, src.frame_count))
            for k in range(n):
                if self._token != path:
                    break
                idx = int(k * (src.frame_count - 1) / max(1, n - 1))
                fr = src.get(idx)
                if fr is None:
                    continue
                h, w = fr.shape[:2]
                th = 72
                fr = cv2.resize(fr, (max(1, int(w * th / h)), th), interpolation=cv2.INTER_AREA)
                self.thumb.emit(path, idx, to_qimage(fr))
        except Exception:
            pass
        finally:
            if src is not None:
                src.close()


class RenderQueue(QObject):
    jobStarted = Signal(int)
    progress = Signal(int, int, int, float, float)     # job id, done, total, fps, eta
    log = Signal(str)
    jobFinished = Signal(int, bool, str)
    queueIdle = Signal()

    def __init__(self):
        super().__init__()
        self.jobs = []            # list of dict(id, job, status)
        self._next_id = 1
        self._runner = None
        self._thread = None
        self._lock = threading.Lock()

    def add(self, job):
        with self._lock:
            jid = self._next_id
            self._next_id += 1
            self.jobs.append({"id": jid, "job": job, "status": "Queued", "progress": 0.0})
        self._kick()
        return jid

    def remove(self, jid):
        with self._lock:
            self.jobs = [j for j in self.jobs if not (j["id"] == jid and j["status"] != "Rendering")]

    def cancel_current(self):
        if self._runner:
            self._runner.cancel()

    def cancel_all(self):
        with self._lock:
            for j in self.jobs:
                if j["status"] == "Queued":
                    j["status"] = "Cancelled"
        self.cancel_current()

    def running(self):
        return self._thread is not None and self._thread.is_alive()

    def _kick(self):
        if self.running():
            return
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def _loop(self):
        while True:
            with self._lock:
                nxt = next((j for j in self.jobs if j["status"] == "Queued"), None)
                if nxt is None:
                    self._runner = None
                    break
                nxt["status"] = "Rendering"
            jid = nxt["id"]
            self.jobStarted.emit(jid)

            def prog(done, total, fps, eta, jid=jid, entry=nxt):
                entry["progress"] = done / max(1, total)
                self.progress.emit(jid, done, total, fps, eta)

            self._runner = ExportRunner(nxt["job"], progress=prog, log=self.log.emit)
            try:
                ok = self._runner.run()
                nxt["status"] = "Done" if ok else "Cancelled"
                self.jobFinished.emit(jid, bool(ok), nxt["job"]["output"] if ok else "Cancelled")
            except Exception as e:
                nxt["status"] = "Failed"
                self.log.emit("ERROR: %s" % e)
                self.jobFinished.emit(jid, False, str(e))
        self.queueIdle.emit()
