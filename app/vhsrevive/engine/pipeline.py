"""Frame-accurate, random-access restoration pipeline with per-stage caching."""
import threading
from collections import OrderedDict

from .filters import chain_from_dicts, FrameContext


class Pipeline:
    def __init__(self, source, chain_dicts=None, cache_frames=160, frame_range=None):
        self.source = source
        self.fps = source.fps
        self.lock = threading.RLock()
        self.cache = OrderedDict()
        self.memo_cache = OrderedDict()
        fb = max(1, source.width * source.height * 3)
        self.cache_frames = max(60, min(cache_frames, int(450e6 / fb)))
        self.range = frame_range or (0, source.frame_count - 1)
        self.active = []
        self.sigs = [()]
        self.set_chain(chain_dicts or [])

    # ------------------------------------------------------------------ config
    def set_chain(self, chain_dicts):
        with self.lock:
            chain = chain_from_dicts(chain_dicts)
            self.active = [f for f in chain if f.enabled]
            sigs = [hash(())]
            acc = ()
            for f in self.active:
                acc = acc + (f.signature(),)
                sigs.append(hash(acc))
            self.sigs = sigs

    def clamp(self, i):
        a, b = self.range
        return max(a, min(b, i))

    # ------------------------------------------------------------------ memo
    def _memo(self, stage):
        sig = self.sigs[stage - 1]

        def memo(name, j, fn):
            key = (sig, name, self.clamp(j))
            if key in self.memo_cache:
                self.memo_cache.move_to_end(key)
                return self.memo_cache[key]
            val = fn()
            self.memo_cache[key] = val
            if len(self.memo_cache) > 4000:
                self.memo_cache.popitem(last=False)
            return val
        return memo

    def _raw(self, j):
        return self.source.get(self.clamp(j))

    def _raw_memo(self, name, j, fn):
        key = ("raw", name, self.clamp(j))
        if key in self.memo_cache:
            self.memo_cache.move_to_end(key)
            return self.memo_cache[key]
        val = fn()
        self.memo_cache[key] = val
        if len(self.memo_cache) > 4000:
            self.memo_cache.popitem(last=False)
        return val

    # ------------------------------------------------------------------ frames
    def stage_frame(self, k, i):
        i = self.clamp(i)
        if k == 0:
            return self.source.get(i)
        key = (self.sigs[k], i)
        hit = self.cache.get(key)
        if hit is not None:
            self.cache.move_to_end(key)
            return hit
        f = self.active[k - 1]
        r = f.radius()
        frames = {o: self.stage_frame(k - 1, i + o) for o in range(-r, r + 1)}
        ctx = FrameContext(frames, i, self._memo(k), self.fps, raw=self._raw, raw_memo=self._raw_memo)
        out = f.process(ctx)
        self.cache[key] = out
        if len(self.cache) > self.cache_frames:
            self.cache.popitem(last=False)
        return out

    def render(self, i):
        with self.lock:
            return self.stage_frame(len(self.active), i)

    def original(self, i):
        with self.lock:
            return self.source.get(self.clamp(i))

    def output_size(self):
        fr = self.render(self.range[0])
        return fr.shape[1], fr.shape[0]
