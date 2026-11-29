"""Restoration filters for analog (VHS / SECAM / PAL / NTSC) video.

Every filter receives a FrameContext holding the current frame and, for temporal
filters, its neighbours (already processed by every filter placed before it in
the chain). Frames are BGR uint8 numpy arrays.
"""
import math
from dataclasses import dataclass, field

import cv2
import numpy as np


# --------------------------------------------------------------------------- params
@dataclass
class Param:
    key: str
    label: str
    kind: str              # "float" | "int" | "bool" | "choice"
    default: object
    min: float = 0.0
    max: float = 1.0
    step: float = 0.01
    choices: list = field(default_factory=list)
    tip: str = ""


class FrameContext:
    def __init__(self, frames, index, memo, fps, raw=None, raw_memo=None):
        self.frames = frames          # {offset: frame}
        self.index = index
        self._memo = memo             # callable(name, j, fn) -> cached value
        self.fps = fps
        self._raw = raw               # callable(j) -> unprocessed source frame
        self._raw_memo = raw_memo

    def raw_stat(self, name, offset, fn):
        """Cached statistic computed on the *unprocessed* source frame at index+offset.
        Lets long temporal windows (flicker, colour, stabilizer) stay cheap."""
        j = self.index + offset
        if self._raw is None:
            return fn(self.frames.get(offset, self.cur))
        return self._raw_memo(name, j, lambda: fn(self._raw(j)))

    @property
    def cur(self):
        return self.frames[0]

    def memo(self, name, offset, fn):
        return self._memo(name, self.index + offset, lambda: fn(self.frames[offset]))


# --------------------------------------------------------------------------- helpers
def f32(img):
    return img.astype(np.float32) * (1.0 / 255.0)


def u8(img):
    return np.clip(img * 255.0 + 0.5, 0, 255).astype(np.uint8)


def gray_f(img):
    return cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(np.float32) * (1.0 / 255.0)


def med3(a, b, c):
    return np.maximum(np.minimum(a, b), np.minimum(np.maximum(a, b), c))


def shift_rows(a, n):
    """Shift array vertically by n rows with edge replication (n>0 moves content down)."""
    if n == 0:
        return a
    out = np.empty_like(a)
    if n > 0:
        out[n:] = a[:-n]
        out[:n] = a[:1]
    else:
        out[:n] = a[-n:]
        out[n:] = a[-1:]
    return out


def guided_filter(I, p, r, eps):
    k = (2 * r + 1, 2 * r + 1)
    mI = cv2.boxFilter(I, -1, k)
    mp = cv2.boxFilter(p, -1, k)
    cov = cv2.boxFilter(I * p, -1, k) - mI * mp
    var = cv2.boxFilter(I * I, -1, k) - mI * mI
    a = cov / (var + eps)
    b = mp - a * mI
    return cv2.boxFilter(a, -1, k) * I + cv2.boxFilter(b, -1, k)


def median_1d(x, k):
    if k <= 1:
        return x
    pad = k // 2
    xp = np.pad(x, pad, mode="edge")
    win = np.lib.stride_tricks.sliding_window_view(xp, k)
    return np.median(win, axis=1)


def translate(img, dx, dy, border=cv2.BORDER_REPLICATE):
    if abs(dx) < 1e-3 and abs(dy) < 1e-3:
        return img
    h, w = img.shape[:2]
    M = np.float32([[1, 0, dx], [0, 1, dy]])
    return cv2.warpAffine(img, M, (w, h), flags=cv2.INTER_LINEAR, borderMode=border)


# --------------------------------------------------------------------------- base
class Filter:
    fid = "base"
    name = "Filter"
    category = "General"
    description = ""
    params = []

    def __init__(self):
        self.enabled = False
        self.values = {p.key: p.default for p in self.params}

    def __getitem__(self, k):
        return self.values[k]

    def param(self, key):
        for p in self.params:
            if p.key == key:
                return p
        return None

    def radius(self):
        return 0

    def signature(self):
        return (self.fid, tuple(sorted((k, v) for k, v in self.values.items())))

    def reset(self):
        self.values = {p.key: p.default for p in self.params}

    def to_dict(self):
        return {"id": self.fid, "enabled": self.enabled, "values": dict(self.values)}

    def load_dict(self, d):
        self.enabled = bool(d.get("enabled", self.enabled))
        for k, v in d.get("values", {}).items():
            p = self.param(k)
            if p is None:
                continue
            if p.kind == "int":
                v = int(v)
            elif p.kind == "float":
                v = float(v)
            elif p.kind == "bool":
                v = bool(v)
            elif p.kind == "choice" and v not in p.choices:
                continue
            self.values[k] = v

    def process(self, ctx):
        return ctx.cur


# --------------------------------------------------------------------------- 1. TBC
class LineTBC(Filter):
    fid = "tbc"
    name = "Line Jitter / TBC"
    category = "Geometry"
    description = ("Software time-base correction. Measures the horizontal offset of every "
                   "scan line against its neighbours and re-aligns wobbly, jagged lines "
                   "typical of worn VHS tapes and VCRs without a hardware TBC.")
    params = [
        Param("max_shift", "Max. line shift (px)", "int", 6, 1, 24, 1, "Largest correction searched per line."),
        Param("reference", "Reference reach (lines)", "int", 3, 1, 8, 1, "Neighbouring lines used as reference on each side."),
        Param("iterations", "Iterations", "int", 2, 1, 4, 1),
        Param("smoothing", "Shift smoothing", "int", 1, 1, 9, 2, "Median smoothing of the measured shifts."),
        Param("strength", "Strength", "float", 1.0, 0.0, 1.0, 0.05),
        Param("per_field", "Process fields separately", "bool", True, tip="Recommended for interlaced tapes."),
        Param("edge_lock", "Lock to left picture edge", "bool", False,
              tip="Also aligns lines on the left black border edge (corrects slow 'flagging' bends)."),
    ]

    def _edge_shifts(self, g):
        h, w = g.shape
        zone = g[:, :min(96, w // 4)]
        lvl = 0.5 * (np.percentile(zone, 5) + np.percentile(zone, 70))
        above = zone > max(lvl, 0.08)
        pos = np.where(above.any(1), above.argmax(1), np.nan).astype(np.float32)
        if np.isnan(pos).all():
            return np.zeros(h, np.float32)
        med = np.nanmedian(pos)
        pos = np.where(np.isnan(pos), med, pos)
        S = int(self["max_shift"])
        return -np.clip(pos - med, -S, S).astype(np.float32)

    def _shifts(self, g):
        S = int(self["max_shift"])
        h, w = g.shape
        k = int(self["reference"])
        total = np.zeros(h, np.float32)
        X = np.tile(np.arange(w, dtype=np.float32), (h, 1))
        Y = np.repeat(np.arange(h, dtype=np.float32)[:, None], w, axis=1)
        cur = g
        if self["edge_lock"]:
            total += self._edge_shifts(g)
            cur = cv2.remap(g, X - total[:, None], Y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        kern = np.array([[-0.5, 0.0, 0.5]], np.float32)
        a, b = S, w - S
        rows = np.arange(h)
        for _ in range(int(self["iterations"])):
            gx = cv2.filter2D(cur, cv2.CV_32F, kern)
            ref = np.partition(np.stack([shift_rows(gx, o) for o in range(-k, k + 1)]), k, axis=0)[k]
            refc = ref[:, a:b]
            errs = np.empty((2 * S + 1, h), np.float32)
            for s in range(-S, S + 1):
                errs[s + S] = np.abs(gx[:, a - s:b - s] - refc).mean(1)
            best = np.argmin(errs, axis=0)
            idx = np.clip(best, 1, 2 * S - 1)
            e0, e1, e2 = errs[idx - 1, rows], errs[idx, rows], errs[idx + 1, rows]
            den = e0 - 2 * e1 + e2
            safe = np.where(np.abs(den) > 1e-9, den, 1.0)
            sub = np.where(np.abs(den) > 1e-9, 0.5 * (e0 - e2) / safe, 0.0)
            sh = (idx - S + np.clip(sub, -0.5, 0.5)).astype(np.float32)
            contrast = errs.max(0) - errs.min(0)
            sh[contrast < np.percentile(contrast, 20) * 0.5 + 1e-6] = 0.0
            sh -= np.median(sh)
            total += sh
            cur = cv2.remap(g, X - total[:, None], Y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        total = median_1d(total, int(self["smoothing"]) | 1)
        return np.clip(total, -S, S) * float(self["strength"])

    def process(self, ctx):
        img = ctx.cur
        g = gray_f(img)
        h, w = g.shape
        shifts = np.zeros(h, np.float32)
        if self["per_field"] and h >= 8:
            shifts[0::2] = self._shifts(np.ascontiguousarray(g[0::2]))
            shifts[1::2] = self._shifts(np.ascontiguousarray(g[1::2]))
        else:
            shifts = self._shifts(g)
        if np.abs(shifts).max() < 0.05:
            return img
        map_x = np.tile(np.arange(w, dtype=np.float32), (h, 1)) - shifts[:, None]
        map_y = np.repeat(np.arange(h, dtype=np.float32)[:, None], w, axis=1)
        return cv2.remap(img, map_x, map_y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


# --------------------------------------------------------------------------- 2. head switching
class HeadSwitch(Filter):
    fid = "headswitch"
    name = "Head-Switching Noise"
    category = "Geometry"
    description = ("Removes the torn, distorted band at the bottom of the picture caused by "
                   "the VCR's video-head switching point.")
    params = [
        Param("lines", "Affected lines", "int", 8, 0, 48, 1),
        Param("mode", "Repair mode", "choice", "Black mask",
              choices=["Black mask", "Mirror repair", "Crop & stretch"]),
    ]

    def process(self, ctx):
        n = int(self["lines"])
        img = ctx.cur
        h = img.shape[0]
        if n <= 0 or n >= h // 3:
            return img
        out = img.copy()
        mode = self["mode"]
        if mode == "Black mask":
            out[h - n:] = 0
        elif mode == "Mirror repair":
            src = img[h - 2 * n:h - n][::-1]
            out[h - n:] = cv2.GaussianBlur(src, (1, 3), 0)
        else:
            out = cv2.resize(img[:h - n], (img.shape[1], h), interpolation=cv2.INTER_LANCZOS4)
        return out


# --------------------------------------------------------------------------- 3. dropouts
class DropoutRemoval(Filter):
    fid = "dropout"
    name = "Dropout Removal"
    category = "Defects"
    description = ("Detects tape dropouts (short white or black horizontal streaks caused by "
                   "oxide loss) with a temporal/spatial test and repairs them from the "
                   "neighbouring frames, or by inpainting where there is motion.")
    params = [
        Param("threshold", "Detection threshold", "float", 0.14, 0.03, 0.5, 0.01),
        Param("min_length", "Min. streak length (px)", "int", 5, 1, 60, 1),
        Param("grow", "Mask growth (px)", "int", 2, 0, 8, 1),
        Param("motion_protect", "Motion protection", "bool", True,
              tip="Uses spatial inpainting instead of temporal repair in moving areas."),
        Param("show_mask", "Show detection mask", "bool", False),
    ]

    def radius(self):
        return 1

    def process(self, ctx):
        prev, cur, nxt = ctx.frames[-1], ctx.cur, ctx.frames[1]
        gp, gc, gn = gray_f(prev), gray_f(cur), gray_f(nxt)
        thr = float(self["threshold"])
        tmed = med3(gp, gc, gn)
        dt = np.abs(gc - tmed)
        vmed = med3(shift_rows(gc, 2), gc, shift_rows(gc, -2))
        ds = np.abs(gc - vmed)
        m = ((dt > thr) & (ds > thr * 0.7)).astype(np.uint8)
        L = int(self["min_length"])
        if L > 1:
            m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((1, L), np.uint8))
        if not m.any():
            return cur
        g = int(self["grow"])
        if g > 0:
            m = cv2.dilate(m, np.ones((2 * g + 1, 2 * g + 3), np.uint8))
        if self["show_mask"]:
            out = cur.copy()
            out[m > 0] = (255, 0, 255)
            return out
        temporal = med3(prev.astype(np.int16), cur.astype(np.int16), nxt.astype(np.int16)).astype(np.uint8)
        repair = temporal
        if self["motion_protect"]:
            motion = cv2.GaussianBlur(np.abs(gp - gn), (9, 9), 0) > thr * 0.6
            mm = (m > 0) & motion
            if mm.any():
                spatial = cv2.inpaint(cur, mm.astype(np.uint8) * 255, 3, cv2.INPAINT_TELEA)
                repair = np.where(motion[..., None], spatial, temporal)
        alpha = cv2.GaussianBlur(m.astype(np.float32), (3, 3), 0)[..., None]
        out = cur.astype(np.float32) * (1 - alpha) + repair.astype(np.float32) * alpha
        return np.clip(out + 0.5, 0, 255).astype(np.uint8)


# --------------------------------------------------------------------------- 4. deinterlace
class Deinterlace(Filter):
    fid = "deinterlace"
    name = "Deinterlace"
    category = "Geometry"
    description = ("Converts interlaced tape captures to progressive frames. QTGMC-style mode "
                   "bobs every field, motion-compensates the neighbouring fields with optical "
                   "flow and blends them for smooth, shimmer-free edges (best quality, slower). "
                   "Motion-adaptive mode keeps full detail in static areas and interpolates "
                   "only where the two fields differ.")
    QTGMC_PRESETS = {
        # name: (temporal radius, DIS optical-flow preset or None, default sharpness factor)
        "Placebo": (2, "MEDIUM", 1.0),
        "Very Slow": (2, "MEDIUM", 1.0),
        "Slower": (2, "FAST", 1.0),
        "Slow": (2, "FAST", 1.0),
        "Medium": (1, "FAST", 1.0),
        "Fast": (1, "FAST", 0.9),
        "Faster": (1, "ULTRAFAST", 0.9),
        "Very Fast": (1, "ULTRAFAST", 0.8),
        "Super Fast": (1, "ULTRAFAST", 0.7),
        "Ultra Fast": (1, "ULTRAFAST", 0.6),
        "Draft": (0, None, 0.0),
    }
    params = [
        Param("mode", "Method", "choice", "Motion-adaptive",
              choices=["QTGMC-style (motion compensated)", "Motion-adaptive", "Edge-adaptive (ELA)",
                       "Blend fields", "Line double"]),
        Param("field_order", "Field order", "choice", "Top field first",
              choices=["Top field first", "Bottom field first"]),
        Param("sensitivity", "Motion sensitivity", "float", 0.5, 0.0, 1.0, 0.05,
              "Motion-adaptive mode only."),
        Param("qtgmc_preset", "QTGMC preset", "choice", "Slower",
              choices=["Placebo", "Very Slow", "Slower", "Slow", "Medium", "Fast", "Faster",
                       "Very Fast", "Super Fast", "Ultra Fast", "Draft"],
              tip="Speed / quality trade-off of the QTGMC-style mode (same names as QTGMC)."),
        Param("qtgmc_sharpness", "QTGMC sharpness", "float", 1.0, 0.0, 2.0, 0.05,
              "Restores detail softened by the temporal blending (halo-limited)."),
        Param("qtgmc_match", "QTGMC source match", "bool", False,
              tip="Keeps the original lines of the displayed field untouched (lossless field)."),
    ]

    def radius(self):
        m = self["mode"]
        if m == "Motion-adaptive":
            return 1
        if m.startswith("QTGMC"):
            return 1 if self.QTGMC_PRESETS[self["qtgmc_preset"]][0] > 0 else 0
        return 0

    @staticmethod
    def _ela(img, keep):
        """Rebuild the rows of the other field with edge-line-average interpolation."""
        f = img.astype(np.float32)
        h, w = f.shape[:2]
        up = shift_rows(f, 1)     # row y-1
        dn = shift_rows(f, -1)    # row y+1
        lum_up = up.mean(2)
        lum_dn = dn.mean(2)
        best_cost = None
        best_val = None
        for d in (-2, -1, 0, 1, 2):
            a = np.roll(lum_up, -d, axis=1)
            b = np.roll(lum_dn, d, axis=1)
            cost = np.abs(a - b) + (0.02 * 255 * abs(d))
            val = 0.5 * (np.roll(up, -d, axis=1) + np.roll(dn, d, axis=1))
            if best_cost is None:
                best_cost, best_val = cost, val
            else:
                sel = cost < best_cost
                best_cost = np.where(sel, cost, best_cost)
                best_val = np.where(sel[..., None], val, best_val)
        out = f.copy()
        rows = slice(1 - keep, None, 2)
        out[rows] = best_val[rows]
        return out

    # ------------------------------------------------------------------ QTGMC-style
    def _flow(self, preset):
        cache = getattr(self, "_dis", None)
        if cache is None or cache[0] != preset:
            p = {"ULTRAFAST": cv2.DISOPTICAL_FLOW_PRESET_ULTRAFAST, "FAST": cv2.DISOPTICAL_FLOW_PRESET_FAST,
                 "MEDIUM": cv2.DISOPTICAL_FLOW_PRESET_MEDIUM}[preset]
            self._dis = (preset, cv2.DISOpticalFlow_create(p))
        return self._dis[1]

    def _qtgmc(self, ctx, keep):
        """QTGMC-style deinterlacing.

        1. Bob every field to full height with edge-directed interpolation.
        2. Motion-compensate the neighbouring fields (dense optical flow) onto the current one.
        3. Blend them with per-pixel confidence weights: removes bob shimmer and noise, recovers
           vertical detail from the other field.
        4. Re-sharpen, limited to the local range of the bobbed field (no halos).
        5. Optionally put the original lines of the displayed field back (source match).
        """
        tr, flow_preset, sh_def = self.QTGMC_PRESETS[self["qtgmc_preset"]]

        def bob(field):
            return lambda fr: np.clip(self._ela(fr, field), 0, 255).astype(np.float32)

        B = ctx.memo("qbob%d" % keep, 0, bob(keep))
        if tr == 0:
            out = B
        else:
            other = 1 - keep
            neigh = [(0, other, 1.0), (-1, other, 1.0)]
            if tr >= 2:
                neigh += [(-1, keep, 0.6), (1, keep, 0.6)]
            dis = self._flow(flow_preset)
            gB = cv2.cvtColor(np.clip(B, 0, 255).astype(np.uint8), cv2.COLOR_BGR2GRAY)
            h, w = gB.shape
            X = np.tile(np.arange(w, dtype=np.float32), (h, 1))
            Y = np.repeat(np.arange(h, dtype=np.float32)[:, None], w, axis=1)
            acc = B.copy()
            wsum = np.ones((h, w), np.float32)
            for off, field, base_w in neigh:
                N = ctx.memo("qbob%d" % field, off, bob(field))
                gN = cv2.cvtColor(np.clip(N, 0, 255).astype(np.uint8), cv2.COLOR_BGR2GRAY)
                flow = dis.calc(gB, gN, None)
                Wp = cv2.remap(N, X + flow[..., 0], Y + flow[..., 1], cv2.INTER_LINEAR,
                               borderMode=cv2.BORDER_REPLICATE)
                err = cv2.GaussianBlur(np.abs(Wp - B).mean(2), (5, 5), 0)
                wgt = base_w * np.exp(-(err / 10.0) ** 2)
                acc += Wp * wgt[..., None]
                wsum += wgt
            out = acc / wsum[..., None]
        sharp = float(self["qtgmc_sharpness"]) * sh_def
        if sharp > 0:
            detail = out - cv2.GaussianBlur(out, (0, 0), 1.0)
            out = out + detail * sharp
            k = np.ones((3, 3), np.uint8)
            lo = cv2.erode(B, k) - 3.0
            hi = cv2.dilate(B, k) + 3.0
            out = np.clip(out, lo, hi)
        if self["qtgmc_match"]:
            out[keep::2] = ctx.cur[keep::2]
        return np.clip(out + 0.5, 0, 255).astype(np.uint8)

    def process(self, ctx):
        img = ctx.cur
        mode = self["mode"]
        keep = 0 if self["field_order"] == "Top field first" else 1
        if mode.startswith("QTGMC"):
            return self._qtgmc(ctx, keep)
        if mode == "Blend fields":
            k = np.array([[0.25], [0.5], [0.25]], np.float32)
            return cv2.filter2D(img, -1, k, borderType=cv2.BORDER_REPLICATE)
        if mode == "Line double":
            f = img.astype(np.float32)
            interp = 0.5 * (shift_rows(f, 1) + shift_rows(f, -1))
            out = f.copy()
            out[1 - keep::2] = interp[1 - keep::2]
            return np.clip(out + 0.5, 0, 255).astype(np.uint8)
        ela = self._ela(img, keep)
        if mode == "Edge-adaptive (ELA)":
            return np.clip(ela + 0.5, 0, 255).astype(np.uint8)
        # motion adaptive
        f = img.astype(np.float32)
        prev = ctx.frames[-1].astype(np.float32)
        nxt = ctx.frames[1].astype(np.float32)
        sens = float(self["sensitivity"])
        t = 4.0 + (1.0 - sens) * 28.0
        comb = np.abs(f - ela).mean(2)
        temporal = 0.5 * (np.abs(f - prev).mean(2) + np.abs(f - nxt).mean(2))
        motion = np.maximum(comb * 0.6, temporal)
        motion = cv2.dilate(motion, np.ones((3, 3), np.uint8))
        motion = cv2.GaussianBlur(motion, (5, 5), 0)
        alpha = np.clip((motion - t * 0.5) / t, 0, 1)[..., None]
        out = f * (1 - alpha) + ela * alpha
        out[keep::2] = f[keep::2]
        return np.clip(out + 0.5, 0, 255).astype(np.uint8)


# --------------------------------------------------------------------------- 5. SECAM
def _chroma_planes(img_f):
    ycc = cv2.cvtColor(img_f, cv2.COLOR_BGR2YCrCb)
    return ycc[..., 0].copy(), ycc[..., 1:] - 0.5


def _merge_planes(Y, C):
    ycc = np.dstack([Y, C[..., 0] + 0.5, C[..., 1] + 0.5]).astype(np.float32)
    return cv2.cvtColor(ycc, cv2.COLOR_YCrCb2BGR)


def _spatial_chroma_median(C):
    h, w = C.shape[:2]
    small = cv2.resize(C, (max(8, w // 2), h), interpolation=cv2.INTER_AREA)
    med = np.dstack([cv2.medianBlur(np.ascontiguousarray(small[..., i]), 5) for i in range(2)])
    return cv2.resize(med, (w, h), interpolation=cv2.INTER_LINEAR)


class SecamFix(Filter):
    fid = "secam"
    name = "SECAM Chroma Restoration"
    category = "Color"
    description = ("Repairs typical SECAM tape colour faults: 'fire' (coloured horizontal "
                   "flashes and sparkles), line-alternating Db/Dr chroma structure, colour "
                   "bleeding and chroma delay. Essential for French SECAM VHS captures.")
    params = [
        Param("fire", "Fire / sparkle removal", "float", 0.8, 0.0, 1.0, 0.05),
        Param("fire_threshold", "Fire threshold", "float", 0.06, 0.01, 0.3, 0.005),
        Param("temporal", "Temporal fire detection", "bool", True),
        Param("vertical", "Line-alternation smoothing", "float", 1.0, 0.0, 1.0, 0.05,
              "SECAM transmits Db and Dr on alternate lines; this rebuilds smooth chroma."),
        Param("bleed", "Colour bleed reduction", "float", 0.6, 0.0, 1.0, 0.05),
        Param("delay_x", "Chroma delay X (px)", "float", 0.0, -10.0, 10.0, 0.25),
        Param("delay_y", "Chroma delay Y (lines)", "float", 0.0, -4.0, 4.0, 0.25),
        Param("saturation", "Saturation", "float", 1.05, 0.0, 2.0, 0.05),
    ]

    def radius(self):
        return 1 if self["temporal"] and self["fire"] > 0 else 0

    def _prep(self, img):
        Y, C = _chroma_planes(f32(img))
        dx, dy = float(self["delay_x"]), float(self["delay_y"])
        if dx or dy:
            C = translate(C, dx, dy)
        v = float(self["vertical"])
        if v > 0:
            k = np.array([[0.25], [0.5], [0.25]], np.float32)
            Cv = cv2.filter2D(C, -1, k, borderType=cv2.BORDER_REPLICATE)
            C = C + (Cv - C) * v
        return Y, C

    def process(self, ctx):
        Y, C = self._prep(ctx.cur)
        fire = float(self["fire"])
        if fire > 0:
            thr = float(self["fire_threshold"])
            ref = _spatial_chroma_median(C)
            if self.radius():
                Yp, Cp = self._prep(ctx.frames[-1])
                Yn, Cn = self._prep(ctx.frames[1])
                tref = med3(Cp, C, Cn)
                static = cv2.GaussianBlur(np.abs(Yp - Yn), (7, 7), 0) < 0.04
                ref = np.where(static[..., None], tref, ref)
            dev = np.sqrt(((C - ref) ** 2).sum(2))
            w = np.clip((dev - thr) / thr, 0, 1)
            w = cv2.dilate(w, np.ones((3, 5), np.uint8))
            w = cv2.GaussianBlur(w, (5, 3), 0) * fire
            C = C * (1 - w[..., None]) + ref * w[..., None]
        bleed = float(self["bleed"])
        if bleed > 0:
            eps = 1e-4 + (1 - bleed) * 4e-3
            Cg = np.dstack([guided_filter(Y, np.ascontiguousarray(C[..., i]), 4, eps) for i in range(2)])
            C = C + (Cg - C) * bleed
        C = C * float(self["saturation"])
        return u8(_merge_planes(Y, C))


# --------------------------------------------------------------------------- 6. chroma cleanup
class ChromaCleanup(Filter):
    fid = "chroma"
    name = "Chroma Cleanup (PAL / NTSC)"
    category = "Color"
    description = ("General colour-noise reduction for PAL and NTSC tapes: luma-guided "
                   "chroma denoising, chroma shift alignment and temporal rainbow / "
                   "dot-crawl suppression.")
    params = [
        Param("denoise", "Chroma denoise", "float", 0.5, 0.0, 1.0, 0.05),
        Param("radius_px", "Denoise radius", "int", 4, 1, 12, 1),
        Param("shift_x", "Chroma shift X (px)", "float", 0.0, -10.0, 10.0, 0.25),
        Param("shift_y", "Chroma shift Y (lines)", "float", 0.0, -4.0, 4.0, 0.25),
        Param("rainbow", "Rainbow / dot-crawl reduction", "float", 0.0, 0.0, 1.0, 0.05),
        Param("saturation", "Saturation", "float", 1.0, 0.0, 2.0, 0.05),
    ]

    def radius(self):
        return 1 if self["rainbow"] > 0 else 0

    def _planes(self, img):
        Y, C = _chroma_planes(f32(img))
        dx, dy = float(self["shift_x"]), float(self["shift_y"])
        if dx or dy:
            C = translate(C, dx, dy)
        return Y, C

    def process(self, ctx):
        Y, C = self._planes(ctx.cur)
        rb = float(self["rainbow"])
        if rb > 0:
            Yp, Cp = self._planes(ctx.frames[-1])
            Yn, Cn = self._planes(ctx.frames[1])
            static = cv2.GaussianBlur(np.abs(Yp - Yn) + np.abs(Yp - Y), (7, 7), 0) < 0.035
            avg = (Cp + 2 * C + Cn) * 0.25
            w = static[..., None] * rb
            C = C * (1 - w) + avg * w
        dn = float(self["denoise"])
        if dn > 0:
            r = int(self["radius_px"])
            eps = 2e-4 + dn * 3e-3
            Cg = np.dstack([guided_filter(Y, np.ascontiguousarray(C[..., i]), r, eps) for i in range(2)])
            C = C + (Cg - C) * dn
        C = C * float(self["saturation"])
        return u8(_merge_planes(Y, C))


# --------------------------------------------------------------------------- 7. temporal denoise
class TemporalDenoise(Filter):
    fid = "tdenoise"
    name = "Temporal Denoise"
    category = "Noise"
    description = ("Motion-adaptive multi-frame noise reduction. Averages each pixel with the "
                   "same pixel in neighbouring frames only where the picture is static, so "
                   "tape grain and snow disappear without ghosting.")
    params = [
        Param("strength", "Strength", "float", 0.5, 0.0, 1.0, 0.05),
        Param("frames", "Frame radius", "int", 2, 1, 3, 1),
        Param("chroma_boost", "Extra chroma smoothing", "float", 0.5, 0.0, 1.0, 0.05),
    ]

    def radius(self):
        return int(self["frames"])

    def process(self, ctx):
        s = float(self["strength"])
        if s <= 0:
            return ctx.cur
        cur = ctx.cur.astype(np.float32)
        sigma = 3.0 + s * 22.0
        acc = cur.copy()
        wsum = np.ones(cur.shape[:2], np.float32)
        r = self.radius()
        for o in range(-r, r + 1):
            if o == 0:
                continue
            n = ctx.frames[o].astype(np.float32)
            d = cv2.GaussianBlur(np.abs(n - cur).mean(2), (5, 5), 0)
            w = np.exp(-(d / sigma) ** 2) * (0.85 ** (abs(o) - 1))
            acc += n * w[..., None]
            wsum += w
        out = acc / wsum[..., None]
        cb = float(self["chroma_boost"])
        if cb > 0:
            o8 = np.clip(out, 0, 255).astype(np.uint8)
            ycc = cv2.cvtColor(o8, cv2.COLOR_BGR2YCrCb)
            blurred = cv2.GaussianBlur(ycc, (5, 5), 0)
            ycc[..., 1:] = (ycc[..., 1:] * (1 - cb) + blurred[..., 1:] * cb).astype(np.uint8)
            return cv2.cvtColor(ycc, cv2.COLOR_YCrCb2BGR)
        return np.clip(out + 0.5, 0, 255).astype(np.uint8)


# --------------------------------------------------------------------------- 8. spatial denoise
class SpatialDenoise(Filter):
    fid = "sdenoise"
    name = "Spatial Denoise"
    category = "Noise"
    description = "Single-frame noise reduction. Non-local means gives the best quality but is slower."
    params = [
        Param("method", "Method", "choice", "Non-local means",
              choices=["Non-local means", "Bilateral", "Median"]),
        Param("strength", "Strength", "float", 0.35, 0.0, 1.0, 0.05),
        Param("chroma", "Chroma strength", "float", 0.6, 0.0, 1.0, 0.05),
    ]

    def process(self, ctx):
        img = ctx.cur
        s = float(self["strength"])
        if s <= 0:
            return img
        m = self["method"]
        if m == "Non-local means":
            h = 1 + s * 14
            hc = 1 + float(self["chroma"]) * 20
            return cv2.fastNlMeansDenoisingColored(img, None, h, hc, 5, 15)
        if m == "Bilateral":
            out = cv2.bilateralFilter(img, 7, 10 + s * 60, 3 + s * 4)
            return out
        k = 3 if s < 0.6 else 5
        med = cv2.medianBlur(img, k)
        return cv2.addWeighted(img, 1 - s, med, s, 0)


# --------------------------------------------------------------------------- 9. flicker
class FlickerStabilizer(Filter):
    fid = "flicker"
    name = "Brightness Flicker"
    category = "Tone"
    description = ("Evens out brightness pumping and AGC flicker by matching each frame's "
                   "luminance to a temporal average. Regional mode also handles uneven, "
                   "partial-frame flicker.")
    params = [
        Param("strength", "Strength", "float", 0.8, 0.0, 1.0, 0.05),
        Param("window", "Temporal window (frames)", "int", 6, 1, 15, 1),
        Param("regional", "Regional (4x4 grid)", "bool", False),
    ]

    def process(self, ctx):
        n = 4 if self["regional"] else 1

        def stats(fr):
            g = cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY).astype(np.float32)
            return cv2.resize(g, (n, n), interpolation=cv2.INTER_AREA) + 1.0

        r = int(self["window"])
        all_stats = [ctx.raw_stat("flk%d" % n, o, stats) for o in range(-r, r + 1)]
        cur = all_stats[r]
        target = np.median(np.stack(all_stats), axis=0)
        gain = target / cur
        gain = 1 + (gain - 1) * float(self["strength"])
        gain = np.clip(gain, 0.6, 1.6)
        h, w = ctx.cur.shape[:2]
        gmap = cv2.resize(gain.astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC) if n > 1 \
            else np.full((h, w), float(gain[0, 0]), np.float32)
        out = ctx.cur.astype(np.float32) * gmap[..., None]
        return np.clip(out + 0.5, 0, 255).astype(np.uint8)


# --------------------------------------------------------------------------- 10. stabilizer
class Stabilizer(Filter):
    fid = "stabilize"
    name = "Image Stabilizer"
    category = "Geometry"
    description = ("Removes picture bounce and weave (vertical jumping, horizontal drift) by "
                   "measuring global frame motion and smoothing the camera path.")
    params = [
        Param("window", "Smoothing window (frames)", "int", 10, 2, 30, 1),
        Param("strength", "Strength", "float", 1.0, 0.0, 1.0, 0.05),
        Param("max_corr", "Max. correction (px)", "int", 20, 2, 80, 1),
        Param("border", "Borders", "choice", "Zoom to fill",
              choices=["Zoom to fill", "Mirror", "Black"]),
        Param("zoom", "Zoom (%)", "float", 3.0, 0.0, 15.0, 0.5),
    ]

    def process(self, ctx):
        r = int(self["window"])

        def small(fr):
            g = cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY).astype(np.float32)
            h, w = g.shape
            sc = 320.0 / max(w, 1)
            if sc < 1:
                g = cv2.resize(g, (int(w * sc), int(h * sc)), interpolation=cv2.INTER_AREA)
            return g, sc

        win = None
        motions = {}
        for j in range(-r + 1, r + 1):
            a, sc = ctx.raw_stat("stb_small", j - 1, small)
            b, _ = ctx.raw_stat("stb_small", j, small)
            if win is None:
                win = cv2.createHanningWindow((a.shape[1], a.shape[0]), cv2.CV_32F)
            key = "stb_mot"
            def mot(_fr, a=a, b=b, sc=sc):
                (dx, dy), resp = cv2.phaseCorrelate(a, b, win)
                if resp < 0.03:
                    return (0.0, 0.0)
                return (dx / sc, dy / sc)
            motions[j] = ctx.raw_stat(key, j, mot)
        pos = {0: (0.0, 0.0)}
        for j in range(1, r + 1):
            px, py = pos[j - 1]
            mx, my = motions[j]
            pos[j] = (px + mx, py + my)
        for j in range(-1, -r - 1, -1):
            px, py = pos[j + 1]
            mx, my = motions[j + 1]
            pos[j] = (px - mx, py - my)
        sig = max(r / 2.0, 1.0)
        ws = np.array([math.exp(-0.5 * (j / sig) ** 2) for j in range(-r, r + 1)])
        xs = np.array([pos[j][0] for j in range(-r, r + 1)])
        ys = np.array([pos[j][1] for j in range(-r, r + 1)])
        tx = float((xs * ws).sum() / ws.sum())
        ty = float((ys * ws).sum() / ws.sum())
        st = float(self["strength"])
        mc = float(self["max_corr"])
        dx = float(np.clip(-tx * st, -mc, mc)) * -1
        dy = float(np.clip(-ty * st, -mc, mc)) * -1
        img = ctx.cur
        h, w = img.shape[:2]
        mode = self["border"]
        border = {"Mirror": cv2.BORDER_REFLECT, "Black": cv2.BORDER_CONSTANT}.get(mode, cv2.BORDER_REPLICATE)
        z = 1.0 + (float(self["zoom"]) / 100.0 if mode == "Zoom to fill" else 0.0)
        M = np.float32([[z, 0, dx * z + (1 - z) * w / 2], [0, z, dy * z + (1 - z) * h / 2]])
        return cv2.warpAffine(img, M, (w, h), flags=cv2.INTER_LINEAR, borderMode=border)


# --------------------------------------------------------------------------- 11. colour
class ColorRestore(Filter):
    fid = "color"
    name = "Colour Restoration"
    category = "Color"
    description = ("Corrects colour casts and faded dyes: automatic white balance, per-channel "
                   "fade correction, temperature, tint and saturation. Statistics are "
                   "smoothed over time to avoid colour pumping.")
    params = [
        Param("wb_mode", "Auto white balance", "choice", "Gray world",
              choices=["Off", "Gray world", "White patch"]),
        Param("wb_strength", "White balance strength", "float", 0.5, 0.0, 1.0, 0.05),
        Param("fade", "Fade correction", "float", 0.3, 0.0, 1.0, 0.05),
        Param("smooth", "Temporal smoothing (frames)", "int", 6, 0, 15, 1),
        Param("temperature", "Temperature", "float", 0.0, -1.0, 1.0, 0.02),
        Param("tint", "Tint", "float", 0.0, -1.0, 1.0, 0.02),
        Param("saturation", "Saturation", "float", 1.1, 0.0, 2.0, 0.05),
    ]

    @staticmethod
    def _stats(fr):
        sm = cv2.resize(fr, (160, 120), interpolation=cv2.INTER_AREA).reshape(-1, 3).astype(np.float32)
        mean = sm.mean(0)
        lo = np.percentile(sm, 0.7, axis=0)
        hi = np.percentile(sm, 99.3, axis=0)
        lum = sm.mean(1)
        bright = sm[lum >= np.percentile(lum, 97)].mean(0)
        return np.concatenate([mean, lo, hi, bright])

    def process(self, ctx):
        img = ctx.cur.astype(np.float32)
        r = int(self["smooth"])
        if self["wb_mode"] != "Off" or self["fade"] > 0:
            # statistics of the processed frame, temporally smoothed using the drift of the raw source
            st = self._stats(ctx.cur)
            if r > 0:
                raw = [ctx.raw_stat("colstats", o, self._stats) for o in range(-r, r + 1)]
                st = st + (np.mean(raw, axis=0) - raw[r])
            mean, lo, hi, bright = st[0:3], st[3:6], st[6:9], st[9:12]
            fade = float(self["fade"])
            if fade > 0:
                lo_t = lo * (1 - fade) + lo.min() * fade
                hi_t = hi * (1 - fade) + hi.max() * fade
                scale = (hi_t - lo_t) / np.maximum(hi - lo, 1.0)
                img = (img - lo) * scale + lo_t
                mean = (mean - lo) * scale + lo_t
                bright = (bright - lo) * scale + lo_t
            wbs = float(self["wb_strength"])
            if self["wb_mode"] != "Off" and wbs > 0:
                ref = mean if self["wb_mode"] == "Gray world" else bright
                g = ref.mean() / np.maximum(ref, 1.0)
                g = 1 + (g - 1) * wbs
                img = img * np.clip(g, 0.5, 2.0)
        t, tn = float(self["temperature"]), float(self["tint"])
        if t or tn:
            img = img * np.array([1 - 0.15 * t, 1 - 0.12 * tn, 1 + 0.15 * t], np.float32)
        s = float(self["saturation"])
        if abs(s - 1) > 1e-3:
            lum = (img * np.array([0.114, 0.587, 0.299], np.float32)).sum(2, keepdims=True)
            img = lum + (img - lum) * s
        return np.clip(img + 0.5, 0, 255).astype(np.uint8)


# --------------------------------------------------------------------------- 12. levels
class Levels(Filter):
    fid = "levels"
    name = "Levels & Tone"
    category = "Tone"
    description = "Black/white point, gamma, brightness and contrast. Optional video-range (16-235) expansion."
    params = [
        Param("legal", "Expand video range 16-235", "bool", False),
        Param("black", "Black point", "float", 0.0, 0.0, 0.4, 0.005),
        Param("white", "White point", "float", 1.0, 0.6, 1.0, 0.005),
        Param("gamma", "Gamma", "float", 1.0, 0.4, 2.5, 0.01),
        Param("brightness", "Brightness", "float", 0.0, -0.3, 0.3, 0.005),
        Param("contrast", "Contrast", "float", 1.0, 0.5, 1.8, 0.01),
    ]

    def process(self, ctx):
        lut = np.arange(256, dtype=np.float32) / 255.0
        if self["legal"]:
            lut = (lut - 16 / 255) / (219 / 255)
        b, w = float(self["black"]), float(self["white"])
        lut = (lut - b) / max(w - b, 1e-3)
        lut = np.clip(lut, 0, 1) ** (1.0 / float(self["gamma"]))
        lut = (lut - 0.5) * float(self["contrast"]) + 0.5 + float(self["brightness"])
        lut = np.clip(lut * 255 + 0.5, 0, 255).astype(np.uint8)
        return cv2.LUT(ctx.cur, lut)


# --------------------------------------------------------------------------- 13. sharpen
class Sharpen(Filter):
    fid = "sharpen"
    name = "Detail Enhance"
    category = "Detail"
    description = ("Restores softness typical of VHS (≈3 MHz luma bandwidth) with a luma-only "
                   "unsharp mask and noise threshold, avoiding colour halos.")
    params = [
        Param("amount", "Amount", "float", 0.7, 0.0, 3.0, 0.05),
        Param("radius_px", "Radius", "float", 1.4, 0.3, 5.0, 0.1),
        Param("threshold", "Noise threshold", "float", 0.015, 0.0, 0.1, 0.002),
        Param("horizontal", "Horizontal emphasis", "float", 0.5, 0.0, 1.0, 0.05,
              "VHS loses mostly horizontal detail; boost it more than vertical."),
    ]

    def process(self, ctx):
        a = float(self["amount"])
        if a <= 0:
            return ctx.cur
        ycc = cv2.cvtColor(ctx.cur, cv2.COLOR_BGR2YCrCb)
        Y = ycc[..., 0].astype(np.float32) / 255.0
        r = float(self["radius_px"])
        hz = float(self["horizontal"])
        blur = cv2.GaussianBlur(Y, (0, 0), sigmaX=r * (1 + hz), sigmaY=max(r * (1 - hz * 0.6), 0.3))
        detail = Y - blur
        t = float(self["threshold"])
        if t > 0:
            detail = np.sign(detail) * np.maximum(np.abs(detail) - t, 0)
        Y = np.clip(Y + detail * a, 0, 1)
        ycc[..., 0] = (Y * 255 + 0.5).astype(np.uint8)
        return cv2.cvtColor(ycc, cv2.COLOR_YCrCb2BGR)


# --------------------------------------------------------------------------- 14. crop / resize
OUTPUT_SIZES = {
    "Source size": None,
    "720x576 (PAL/SECAM DVD)": (720, 576),
    "768x576 (4:3 square pixels)": (768, 576),
    "720x480 (NTSC DVD)": (720, 480),
    "640x480 (4:3 square pixels)": (640, 480),
    "960x720 (4:3 HD)": (960, 720),
    "1440x1080 (4:3 Full HD)": (1440, 1080),
    "1920x1080 (4:3 pillarbox)": (1920, 1080),
}


class CropResize(Filter):
    fid = "crop"
    name = "Crop & Resize"
    category = "Output"
    description = ("Masks or crops the ragged tape borders and scales to a delivery format. "
                   "Pillarbox keeps the 4:3 picture inside a 16:9 HD frame.")
    params = [
        Param("left", "Left (px)", "int", 8, 0, 200, 1),
        Param("right", "Right (px)", "int", 8, 0, 200, 1),
        Param("top", "Top (px)", "int", 0, 0, 200, 1),
        Param("bottom", "Bottom (px)", "int", 0, 0, 200, 1),
        Param("mode", "Border handling", "choice", "Mask (black borders)",
              choices=["Mask (black borders)", "Crop & scale to output"]),
        Param("size", "Output size", "choice", "Source size", choices=list(OUTPUT_SIZES.keys())),
    ]

    def process(self, ctx):
        img = ctx.cur
        h, w = img.shape[:2]
        l, r, t, b = (int(self[k]) for k in ("left", "right", "top", "bottom"))
        l, r = min(l, w // 3), min(r, w // 3)
        t, b = min(t, h // 3), min(b, h // 3)
        target = OUTPUT_SIZES.get(self["size"])
        if self["mode"] == "Mask (black borders)":
            out = img.copy()
            if l: out[:, :l] = 0
            if r: out[:, w - r:] = 0
            if t: out[:t] = 0
            if b: out[h - b:] = 0
            src = out
        else:
            src = img[t:h - b, l:w - r]
        if target is None:
            if src.shape[:2] != (h, w) and self["mode"] != "Mask (black borders)":
                return cv2.resize(src, (w, h), interpolation=cv2.INTER_LANCZOS4)
            return src
        tw, th = target
        if self["size"].startswith("1920x1080"):
            pw = int(round(th * 4 / 3))
            pic = cv2.resize(src, (pw, th), interpolation=cv2.INTER_LANCZOS4)
            canvas = np.zeros((th, tw, 3), np.uint8)
            x0 = (tw - pw) // 2
            canvas[:, x0:x0 + pw] = pic
            return canvas
        interp = cv2.INTER_LANCZOS4 if tw * th > src.shape[0] * src.shape[1] else cv2.INTER_AREA
        return cv2.resize(src, (tw, th), interpolation=interp)


# --------------------------------------------------------------------------- registry
FILTER_CLASSES = [LineTBC, HeadSwitch, DropoutRemoval, Deinterlace, SecamFix, ChromaCleanup,
                  Stabilizer, FlickerStabilizer, TemporalDenoise, SpatialDenoise,
                  ColorRestore, Levels, Sharpen, CropResize]
FILTERS_BY_ID = {c.fid: c for c in FILTER_CLASSES}

CATEGORY_COLORS = {
    "Geometry": "#5aa9ff",
    "Defects": "#ff5f7e",
    "Color": "#c084fc",
    "Noise": "#3dd6c6",
    "Tone": "#ffc14d",
    "Detail": "#8be37a",
    "Output": "#9aa3b2",
}


def default_chain():
    return [c() for c in FILTER_CLASSES]


def chain_to_dicts(chain):
    return [f.to_dict() for f in chain]


def chain_from_dicts(dicts):
    chain = []
    seen = set()
    for d in dicts:
        cls = FILTERS_BY_ID.get(d.get("id"))
        if cls is None or cls.fid in seen:
            continue
        f = cls()
        f.load_dict(d)
        chain.append(f)
        seen.add(cls.fid)
    for cls in FILTER_CLASSES:          # make sure every filter is present
        if cls.fid not in seen:
            chain.append(cls())
    return chain
