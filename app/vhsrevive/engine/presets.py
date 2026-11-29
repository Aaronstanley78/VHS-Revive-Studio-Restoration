"""Built-in and user restoration presets."""
import json
import os

from .filters import default_chain, chain_to_dicts, chain_from_dicts, FILTER_CLASSES


def _make(settings):
    """settings: {fid: {"enabled": bool, **values}}"""
    chain = default_chain()
    for f in chain:
        s = settings.get(f.fid)
        if s is None:
            f.enabled = False
            continue
        s = dict(s)
        f.enabled = s.pop("enabled", True)
        f.load_dict({"enabled": f.enabled, "values": s})
    return chain_to_dicts(chain)


BUILTIN = {
    "SECAM VHS - Standard": {
        "tbc": {"max_shift": 6},
        "headswitch": {"lines": 8, "mode": "Black mask"},
        "dropout": {"threshold": 0.14},
        "deinterlace": {"mode": "Motion-adaptive"},
        "secam": {"fire": 0.8, "vertical": 1.0, "bleed": 0.6},
        "tdenoise": {"strength": 0.5, "frames": 2},
        "flicker": {"strength": 0.7, "window": 4},
        "color": {"wb_mode": "Gray world", "wb_strength": 0.4, "fade": 0.3, "smooth": 4},
        "sharpen": {"amount": 0.7},
        "crop": {"left": 8, "right": 8, "mode": "Mask (black borders)"},
    },
    "SECAM VHS - Heavy damage": {
        "tbc": {"max_shift": 12, "smoothing": 5},
        "headswitch": {"lines": 12, "mode": "Black mask"},
        "dropout": {"threshold": 0.10, "min_length": 4, "grow": 3},
        "deinterlace": {"mode": "QTGMC-style (motion compensated)", "qtgmc_preset": "Slow"},
        "secam": {"fire": 1.0, "fire_threshold": 0.045, "vertical": 1.0, "bleed": 0.8},
        "tdenoise": {"strength": 0.75, "frames": 3},
        "sdenoise": {"method": "Non-local means", "strength": 0.3},
        "stabilize": {"window": 10},
        "flicker": {"strength": 0.9, "window": 6, "regional": True},
        "color": {"wb_mode": "Gray world", "wb_strength": 0.6, "fade": 0.5, "smooth": 6},
        "sharpen": {"amount": 0.9},
        "crop": {"left": 12, "right": 12, "mode": "Mask (black borders)"},
    },
    "PAL VHS - Standard": {
        "tbc": {"max_shift": 6},
        "headswitch": {"lines": 8, "mode": "Black mask"},
        "dropout": {"threshold": 0.14},
        "deinterlace": {"mode": "Motion-adaptive"},
        "chroma": {"denoise": 0.6},
        "tdenoise": {"strength": 0.5, "frames": 2},
        "flicker": {"strength": 0.6, "window": 4},
        "color": {"wb_mode": "Gray world", "wb_strength": 0.35, "fade": 0.25, "smooth": 4},
        "sharpen": {"amount": 0.7},
        "crop": {"left": 8, "right": 8, "mode": "Mask (black borders)"},
    },
    "NTSC VHS - Standard": {
        "tbc": {"max_shift": 6},
        "headswitch": {"lines": 6, "mode": "Black mask"},
        "dropout": {"threshold": 0.14},
        "deinterlace": {"mode": "Motion-adaptive"},
        "chroma": {"denoise": 0.6, "rainbow": 0.6},
        "tdenoise": {"strength": 0.5, "frames": 2},
        "flicker": {"strength": 0.6, "window": 4},
        "color": {"wb_mode": "Gray world", "wb_strength": 0.35, "fade": 0.25, "smooth": 4},
        "sharpen": {"amount": 0.7},
        "crop": {"left": 8, "right": 8, "mode": "Mask (black borders)"},
    },
    "SECAM VHS - Best quality (QTGMC)": {
        "tbc": {"max_shift": 6, "iterations": 3},
        "headswitch": {"lines": 8, "mode": "Black mask"},
        "dropout": {"threshold": 0.14},
        "deinterlace": {"mode": "QTGMC-style (motion compensated)", "qtgmc_preset": "Slower"},
        "secam": {"fire": 0.8, "vertical": 1.0, "bleed": 0.6},
        "tdenoise": {"strength": 0.45, "frames": 2},
        "flicker": {"strength": 0.7, "window": 4},
        "color": {"wb_mode": "Gray world", "wb_strength": 0.4, "fade": 0.3, "smooth": 4},
        "sharpen": {"amount": 0.6},
        "crop": {"left": 8, "right": 8, "mode": "Mask (black borders)"},
    },
    "Light clean (good tape)": {
        "headswitch": {"lines": 8, "mode": "Black mask"},
        "deinterlace": {"mode": "Motion-adaptive"},
        "tdenoise": {"strength": 0.3, "frames": 1},
        "sharpen": {"amount": 0.4},
    },
    "Archive master (no deinterlace)": {
        "tbc": {"max_shift": 6},
        "dropout": {"threshold": 0.14},
        "tdenoise": {"strength": 0.3, "frames": 1, "chroma_boost": 0.3},
    },
    "Retro game video (FMV)": {
        "tdenoise": {"strength": 0.3, "frames": 1, "chroma_boost": 0.3},
        "sdenoise": {"method": "Bilateral", "strength": 0.25, "chroma": 0.4},
        "sharpen": {"amount": 0.5, "radius_px": 1.0, "horizontal": 0.0},
    },
    "Bypass (no processing)": {},
}

DEFAULT_PRESET = "SECAM VHS - Standard"


def builtin_presets():
    return {name: _make(s) for name, s in BUILTIN.items()}


def user_preset_dir():
    from .video_io import app_root
    d = os.path.join(app_root(), "user", "presets")
    try:
        os.makedirs(d, exist_ok=True)
    except OSError:
        d = os.path.join(os.path.expanduser("~"), ".vhsrevive", "presets")
        os.makedirs(d, exist_ok=True)
    return d


def load_user_presets():
    out = {}
    d = user_preset_dir()
    for fn in sorted(os.listdir(d)):
        if fn.lower().endswith(".json"):
            try:
                with open(os.path.join(d, fn), "r", encoding="utf-8") as fh:
                    data = json.load(fh)
                out[data.get("name", fn[:-5])] = chain_to_dicts(chain_from_dicts(data["chain"]))
            except Exception:
                pass
    return out


def save_user_preset(name, chain_dicts):
    safe = "".join(c if c.isalnum() or c in " -_()" else "_" for c in name).strip() or "preset"
    path = os.path.join(user_preset_dir(), safe + ".json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump({"name": name, "chain": chain_dicts}, fh, indent=2)
    return path
