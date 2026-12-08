"""VHS Revive Studio 2.0 test suite (no external test framework needed).

    python tests/test_v2.py            run every test
    python tests/test_v2.py doctor     run the tests whose name contains "doctor"

Synthetic clips are generated in a temporary folder with FFmpeg (bundled with the program); nothing is
downloaded and no source file is modified. Each test prints PASS / FAIL with the measured values.
"""
import json
import os
import subprocess
import sys
import tempfile
import time
import traceback

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "app"))
os.environ.setdefault("VHSREVIVE_USER_DIR", tempfile.mkdtemp(prefix="vrs_test_user_"))

from vhsrevive.engine.video_io import ffmpeg_exe, VideoSource      # noqa: E402
from vhsrevive.engine.filters import chain_from_dicts, chain_to_dicts, FILTER_CLASSES  # noqa: E402
from vhsrevive.engine.pipeline import Pipeline                       # noqa: E402

TMP = tempfile.mkdtemp(prefix="vrs_tests_")
RESULTS = []


def test(fn):
    RESULTS.append(fn)
    return fn


def ff(*args):
    r = subprocess.run([ffmpeg_exe(), "-v", "error", "-y"] + list(args), capture_output=True)
    if r.returncode:
        raise RuntimeError(r.stderr.decode()[-500:])


def clip(name, src="testsrc2=size=720x576:rate=25", seconds=3, audio=True):
    path = os.path.join(TMP, name)
    if not os.path.exists(path):
        args = ["-f", "lavfi", "-t", str(seconds), "-i", src]
        if audio:
            args += ["-f", "lavfi", "-t", str(seconds), "-i", "sine=frequency=440:sample_rate=48000"]
        ff(*args, "-c:v", "ffv1", "-pix_fmt", "yuv420p", *(["-c:a", "pcm_s16le"] if audio else []), path)
    return path


def psnr(a, b):
    return cv2.PSNR(a, b)


class Frames:
    """In-memory frame source for the pipeline."""

    def __init__(self, frames, fps=25.0):
        self.f = frames
        self.fps = fps
        self.height, self.width = frames[0].shape[:2]
        self.frame_count = len(frames)

    def get(self, i):
        return self.f[max(0, min(len(self.f) - 1, i))]


# ================================================================ startup / compatibility
@test
def test_imports_and_filters():
    ids = [c.fid for c in FILTER_CLASSES]
    need = {"tracking", "lumaghost", "chromaghost", "chromadrop", "freeze", "dehalo", "dering", "deblock",
            "deband", "grain", "bw", "vrne"}
    assert need <= set(ids), need - set(ids)
    return "%d filters" % len(ids)


@test
def test_old_project_loads():
    from vhsrevive.engine import project_io
    old = {"app": "VHS Revive Studio", "version": "1.2.3",
           "clips": [{"path": "x.avi", "chain": [{"id": "tdenoise", "enabled": True, "values": {"strength": 0.4}}],
                      "in": 0, "out": 10, "pos": 0}]}
    p = os.path.join(TMP, "old.vhsr")
    json.dump(old, open(p, "w"))
    data, bak = project_io.load(p)
    c = data["clips"][0]
    assert c["scenes"] == [] and c["audio_settings"] == {} and not bak
    ch = chain_from_dicts(c["chain"])
    assert next(f for f in ch if f.fid == "tdenoise")["strength"] == 0.4
    return "1.x project upgraded"


@test
def test_project_backup_recovery():
    from vhsrevive.engine import project_io
    p = os.path.join(TMP, "p.vhsr")
    project_io.atomic_write_json(p, {"clips": [], "n": 1})
    project_io.atomic_write_json(p, {"clips": [], "n": 2})
    open(p, "w").write("{broken")
    data, bak = project_io.load(p)
    assert bak and data["n"] == 1
    return "damaged project -> .bak opened"


@test
def test_undo_redo():
    from vhsrevive.engine.history import History
    h = History()
    h.reset({"v": 0})
    for k in range(1, 4):
        h.push({"v": k}, "step %d" % k)
    assert h.undo()[0] == {"v": 2} and h.undo()[0] == {"v": 1}
    assert h.redo()[0] == {"v": 2}
    h.push({"v": 9})
    assert not h.can_redo()
    return "ok"


# ================================================================ filters
def natural(seed=0, h=288, w=360):
    rng = np.random.default_rng(seed)
    img = np.zeros((h, w, 3), np.float32)
    for _ in range(40):
        c = tuple(int(x) for x in rng.integers(20, 235, 3))
        cv2.circle(img, (int(rng.integers(0, w)), int(rng.integers(0, h))), int(rng.integers(8, 70)), c, -1)
    img = cv2.GaussianBlur(img, (0, 0), 1.2)
    return np.clip(img, 0, 255).astype(np.uint8)


@test
def test_filters_neutral_at_zero():
    """Every new filter with its strength at 0 leaves the picture unchanged."""
    frames = [natural(k) for k in range(5)]
    bad, n = [], 0
    for fid in ("tracking", "lumaghost", "chromaghost", "chromadrop", "dehalo", "dering", "deblock", "deband"):
        f = chain_from_dicts([{"id": fid, "enabled": True, "values": {}}])
        flt = next(x for x in f if x.fid == fid)
        key = "strength" if flt.param("strength") else None
        if key is None:
            continue
        n += 1
        d = [{"id": fid, "enabled": True, "values": {key: 0.0}}]
        out = Pipeline(Frames(frames), d).render(2)
        if np.abs(out.astype(int) - frames[2]).max() > 1:
            bad.append(fid)
    assert not bad, bad
    return "%d filters checked" % n


@test
def test_deband_improves():
    clean = np.tile(np.linspace(30, 200, 360, dtype=np.float32), (288, 1))
    clean = cv2.merge([clean] * 3)
    banded = (np.round(clean / 6) * 6).astype(np.uint8)
    out = Pipeline(Frames([banded] * 3), [{"id": "deband", "enabled": True, "values": {}}]).render(1)
    a, b = psnr(banded, clean.astype(np.uint8)), psnr(out, clean.astype(np.uint8))
    assert b > a, (a, b)
    return "PSNR %.1f -> %.1f dB" % (a, b)


@test
def test_bw_recovery_no_chroma():
    img = natural(3)
    out = Pipeline(Frames([img] * 3), [{"id": "bw", "enabled": True, "values": {}}]).render(1)
    ycc = cv2.cvtColor(out, cv2.COLOR_BGR2YCrCb).astype(int)
    dev = np.abs(ycc[..., 1:] - 128).max()
    assert dev <= 2, dev
    return "max chroma deviation %d" % dev


@test
def test_freeze_rebuild():
    base = [np.roll(natural(1), 6 * k, axis=1) for k in range(7)]
    damaged = list(base)
    damaged[3] = damaged[2].copy()
    d = [{"id": "freeze", "enabled": True, "values": {"action": "Rebuild by interpolation", "mark": False}}]
    out = Pipeline(Frames(damaged), d).render(3)
    a, b = psnr(damaged[3], base[3]), psnr(out, base[3])
    assert b > a + 3, (a, b)
    return "PSNR %.1f -> %.1f dB" % (a, b)


@test
def test_mask_limits_filter():
    img = natural(2)
    d = [{"id": "bw", "enabled": True, "values": {},
          "mask": {"enabled": True, "shapes": [{"type": "rect", "x": 0, "y": 0, "w": 0.5, "h": 1}],
                   "feather": 0, "opacity": 1.0, "invert": False}}]
    out = Pipeline(Frames([img] * 3), d).render(1)
    w = img.shape[1]
    right_same = np.abs(out[:, w // 2 + 4:].astype(int) - img[:, w // 2 + 4:]).max()
    left = cv2.cvtColor(out[:, :w // 2 - 4], cv2.COLOR_BGR2YCrCb).astype(int)
    assert right_same <= 1 and np.abs(left[..., 1:] - 128).max() <= 2
    return "outside the mask unchanged"


@test
def test_keyframes_interpolate():
    ch = chain_from_dicts([{"id": "levels", "enabled": True, "values": {},
                            "keys": {"brightness": [[0, 0.0], [10, 0.2]]}}])
    f = next(x for x in ch if x.fid == "levels")
    v = f.values_at(5)["brightness"]
    assert abs(v - 0.1) < 1e-6, v
    d = chain_to_dicts(ch)
    assert next(x for x in d if x["id"] == "levels")["keys"]["brightness"] == [[0, 0.0], [10, 0.2]]
    return "value at frame 5 = %.2f" % v


# ================================================================ deinterlacing / scenes
@test
def test_double_rate_deinterlace():
    path = clip("inter.mkv", "testsrc2=size=720x576:rate=50,tinterlace=interleave_top,fieldorder=tff", 2, False)
    src = VideoSource(path)
    d = [{"id": "deinterlace", "enabled": True, "values": {"mode": "Bob (field doubling)",
                                                          "rate": "Double rate (50p / 59.94p)",
                                                          "field_order": "Auto (detect)"}}]
    p = Pipeline(src, d)
    n = src.frame_count
    assert p.rate == 2 and abs(p.fps - 2 * src.fps) < 1e-6
    fr = [p.render(i) for i in range(0, 6)]
    src.close()
    assert all(f is not None for f in fr)
    return "%d source frames -> %d output frames at %.0f fps" % (n, n * p.rate, p.fps)


@test
def test_scene_detection():
    from vhsrevive.engine import scenes
    parts = []
    for k, s in enumerate(("testsrc2", "smptebars", "testsrc=size=320x240,hue=h=90")):
        p = os.path.join(TMP, "sc%d.mkv" % k)
        src = s if "=" in s else "%s=size=320x240" % s
        ff("-f", "lavfi", "-t", "1.6", "-i", src + (",fps=25" if "=" in s else ":rate=25"), "-c:v", "ffv1",
           "-pix_fmt", "yuv420p", p)
        parts.append(p)
    lst = os.path.join(TMP, "scl.txt")
    open(lst, "w").write("".join("file '%s'\n" % p for p in parts))
    out = os.path.join(TMP, "scenes.mkv")
    ff("-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", out)
    cuts = scenes.detect(out)
    assert len(cuts) == 2 and abs(cuts[0] - 40) <= 1 and abs(cuts[1] - 80) <= 1, cuts
    return "cuts %s" % cuts


# ================================================================ Tape Doctor / Auto Restore
@test
def test_doctor_clean_vs_damaged():
    from vhsrevive.engine import doctor, autorestore
    from vhsrevive.engine.video_io import FFmpegWriter
    from vhsrevive.vrne import degrade as D
    big = cv2.resize(natural(7, 380, 500), (1000, 760))
    rng = np.random.default_rng(3)
    clean, dmg = os.path.join(TMP, "dclean.mkv"), os.path.join(TMP, "ddamaged.mkv")
    wc = FFmpegWriter(clean, 720, 576, 25.0, ["-c:v", "ffv1", "-pix_fmt", "yuv420p"])
    wd = FFmpegWriter(dmg, 720, 576, 25.0, ["-c:v", "ffv1", "-pix_fmt", "yuv420p"])
    for t in range(100):
        x, y = int(130 + 120 * np.sin(t * 0.07)), int(90 + 40 * np.cos(t * 0.05))
        f = np.ascontiguousarray(big[y:y + 576, x:x + 720])
        wc.write(f)
        g = D.luma_noise(f, 6, rng)
        g = D.chroma_noise(g, 7, rng)
        g = D.jitter(g, 1.8, rng)
        g = D.dropouts(g, 8, rng)
        wd.write(g)
    wc.close()
    wd.close()
    a = doctor.analyze(clean, samples=8, audio=False)
    b = doctor.analyze(dmg, samples=8, audio=False)
    assert a["score"] > b["score"] + 10, (a["score"], b["score"])
    chain, recs = autorestore.build_chain(b, "Balanced Restoration")
    assert recs and any(r["fid"] in ("tdenoise", "sdenoise") for r in recs)
    arch, _ = autorestore.build_chain(b, "Archive Preservation")
    assert all(d["id"] in autorestore.ARCHIVE_ALLOWED for d in arch if d["enabled"])
    return "score clean %d, damaged %d, %d recommendations" % (a["score"], b["score"], len(recs))


# ================================================================ audio
@test
def test_audio_hum_removal():
    from vhsrevive.engine import audio as A
    from vhsrevive.engine.analysis import read_audio, audio_stats
    src = os.path.join(TMP, "hum.wav")
    ff("-f", "lavfi", "-i", "sine=frequency=50:sample_rate=48000:duration=4", "-f", "lavfi", "-i",
       "anoisesrc=color=pink:amplitude=0.05:sample_rate=48000:duration=4", "-filter_complex",
       "[0]volume=0.3[a];[a][1]amix=inputs=2:normalize=0", "-ac", "2", src)
    out = os.path.join(TMP, "hum_out.wav")
    A.render_preview(src, dict(A.DEFAULTS, enabled=True, hum="50 Hz"), 0, 4, out)
    h0 = audio_stats(read_audio(src), 48000)["hum50_db"]
    h1 = audio_stats(read_audio(out), 48000)["hum50_db"]
    assert h1 < h0 - 15, (h0, h1)
    return "50 Hz hum %.1f -> %.1f dB" % (h0, h1)


# ================================================================ export / batch / reports
@test
def test_export_and_report():
    from vhsrevive.engine.export import ExportRunner
    from vhsrevive.engine import report
    src = clip("exp.mkv", seconds=2)
    out = os.path.join(TMP, "exp_out.mp4")
    job = {"source": src, "output": out, "chain": [{"id": "tdenoise", "enabled": True, "values": {}}],
           "start": 0, "end": 49, "fps": 25.0, "codec": "H.264 MP4 (recommended)", "crf": 20, "speed": "veryfast",
           "audio": True, "workers": 1, "out_rate": "50p"}
    assert ExportRunner(job).run()
    r = subprocess.run([ffmpeg_exe(), "-i", out], capture_output=True, text=True).stderr
    assert "50 fps" in r and "Audio" in r, r[-400:]
    rep = report.build_restoration_report(job, stats={"seconds": 1, "frames": 50, "fps": 50})
    for ext in (".txt", ".json", ".html", ".pdf"):
        p = report.write(rep, os.path.join(TMP, "rep" + ext))
        assert os.path.getsize(p) > 200
    assert os.path.exists(src)
    return "50p export with audio, 4 report formats"


@test
def test_batch_errors_and_no_overwrite():
    from vhsrevive.engine import batch
    good = clip("b1.mkv", seconds=1)
    bad = os.path.join(TMP, "b2.mkv")
    open(bad, "wb").write(b"not a video")
    existing = os.path.join(TMP, "bout", "b1_restored.mp4")
    os.makedirs(os.path.dirname(existing), exist_ok=True)
    open(existing, "wb").write(b"keep me")
    items = [batch.BatchItem(good), batch.BatchItem(bad)]
    settings = {"codec": "H.264 MP4 (recommended)", "crf": 22, "speed": "veryfast", "audio": True, "workers": 1,
                "out_dir": os.path.dirname(existing), "suffix": "_restored", "preset": "Bypass (no processing)"}
    rep = batch.BatchRunner(items, settings).run()
    assert rep["done"] == 1 and rep["failed"] == 1
    assert open(existing, "rb").read() == b"keep me" and items[0].output != existing
    return "1 done, 1 failed reported, existing file kept"


@test
def test_presets_import_export():
    from vhsrevive.engine import presets
    assert len(presets.builtin_presets()) >= 30
    p = os.path.join(TMP, "preset.json")
    presets.export_preset(p, "My tape", presets.builtin_presets()["VHS - Family Memories"], "test")
    name = presets.import_preset(p)
    name2 = presets.import_preset(p)
    assert name == "My tape" and name2 == "My tape (2)"
    return "%d built-in presets, import / export ok" % len(presets.builtin_presets())


@test
def test_vrne_hidden_without_model():
    from vhsrevive.vrne import engine as vrne
    from vhsrevive.engine.filters_v2 import VRNEFilter
    assert vrne.list_models() == [] or all(m["validated"] for m in vrne.list_models())
    if not vrne.list_models():
        assert not VRNEFilter.available()
    return "%d validated VRNE model(s)" % len(vrne.list_models())


@test
def test_av_sync_estimate():
    from vhsrevive.engine import avsync
    from vhsrevive.engine.video_io import FFmpegWriter
    rng = np.random.default_rng(5)
    fps, secs, sr, delay = 25.0, 60, 48000, 0.12
    ev = np.arange(20, int(secs * fps) - 20, 31) + rng.integers(-6, 6, size=len(np.arange(20, int(secs * fps) - 20, 31)))
    vid, wav, out = (os.path.join(TMP, n) for n in ("av.mkv", "av.wav", "av_mux.mkv"))
    w = FFmpegWriter(vid, 160, 120, fps, ["-c:v", "ffv1", "-pix_fmt", "yuv420p"])
    lvl, evs = 100, set(ev.tolist())
    for i in range(int(secs * fps)):
        if i in evs:
            lvl = int(rng.integers(30, 220))
        w.write(np.full((120, 160, 3), lvl, np.uint8))
    w.close()
    a = rng.normal(0, 0.01, secs * sr).astype(np.float32)
    L = int(0.15 * sr)
    for e in ev:
        k = int((e / fps + delay) * sr)
        a[k:k + L] += (0.5 * np.sin(2 * np.pi * 440 * np.arange(L) / sr) * np.exp(-np.arange(L) / (0.04 * sr)))
    a.astype("<f4").tofile(wav + ".raw")
    ff("-f", "f32le", "-ar", str(sr), "-ac", "1", "-i", wav + ".raw", wav)
    ff("-i", vid, "-i", wav, "-c:v", "copy", "-c:a", "pcm_s16le", out)
    r = avsync.estimate(out, fps, float(secs))
    assert r["value"] is not None and abs(r["value"] - 120) <= 20, r
    silent = avsync.estimate(clip("exp.mkv", seconds=2), 25.0, 2.0)
    assert silent["value"] is None
    return "true offset +120 ms, measured %+.0f ms (confidence %.2f)" % (r["value"], r["confidence"])


@test
def test_cache_fits_chain():
    """The render cache follows the chain: no frame is computed twice by sequential rendering."""
    frames = [natural(k, 144, 180) for k in range(40)]
    chain = [{"id": i, "enabled": True, "values": {}} for i in
             ("dropout", "chromadrop", "freeze", "tdenoise", "flicker", "levels", "sharpen")]
    p = Pipeline(Frames(frames), chain, cache_frames=16)
    size = p.fit_cache(16)
    calls = [0]
    for f in p.active:
        o = f.process
        f.process = (lambda ctx, o=o: (calls.__setitem__(0, calls[0] + 1), o(ctx))[1])
    for i in range(30):
        p.render(i)
    per = calls[0] / 30.0 / len(p.active)
    assert per < 1.25, per
    return "cache %d frames, %.2f filter runs per frame per filter" % (size, per)


@test
def test_opencl_helpers_match_cpu():
    from vhsrevive.engine import ocl
    img = natural(4)
    a = ocl.nlmeans_colored(img, 6, 6, 5, 15)
    b = cv2.fastNlMeansDenoisingColored(img, None, 6, 6, 5, 15)
    diff = np.abs(a.astype(int) - b).mean()
    assert diff < 1.0, diff
    return "OpenCL device: %s, enabled: %s, mean difference %.2f" % (ocl.available(), ocl.enabled(), diff)


@test
def test_gpu_pack_inactive_by_default():
    from vhsrevive.engine import gpu_pack
    assert not gpu_pack.settings().get("enabled")
    assert gpu_pack.activate() is False
    return gpu_pack.status_text()


@test
def test_ab_player_logic():
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtCore import QCoreApplication
    app = QCoreApplication.instance() or QCoreApplication([])  # noqa: F841
    from vhsrevive.gui.audio_player import ABPlayer
    p = ABPlayer()
    p.load(np.zeros((1000, 2), np.float32), np.ones((1000, 2), np.float32), 48000)
    p.set_active("A")
    a, _ = p.mix(300)
    p.toggle()
    b, _ = p.mix(300)
    assert a.max() == 0 and b.min() == 1 and p.pos == 600
    p.loop = False
    c, done = p.mix(600)
    assert done and c[400:].max() == 0
    return "A/B switch at the same position, end of extract detected"


def main():
    sel = sys.argv[1] if len(sys.argv) > 1 else ""
    ok = fail = 0
    for fn in RESULTS:
        if sel and sel not in fn.__name__:
            continue
        t0 = time.time()
        try:
            msg = fn()
            ok += 1
            print("PASS  %-34s %6.1f s  %s" % (fn.__name__, time.time() - t0, msg or ""))
        except Exception as e:
            fail += 1
            print("FAIL  %-34s %6.1f s  %s" % (fn.__name__, time.time() - t0, e))
            traceback.print_exc(limit=2)
        sys.stdout.flush()
    print("\n%d passed, %d failed" % (ok, fail))
    return 1 if fail else 0


if __name__ == "__main__":
    sys.exit(main())
