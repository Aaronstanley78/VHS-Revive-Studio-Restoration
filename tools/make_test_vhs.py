"""Generate a synthetic 'damaged SECAM VHS' test clip (720x576i, 25 fps, with audio)."""
import subprocess, sys
import numpy as np, cv2

out = sys.argv[1] if len(sys.argv) > 1 else "test_vhs.avi"
N = int(sys.argv[2]) if len(sys.argv) > 2 else 75
W, H = 720, 576
rng = np.random.default_rng(1)

def scene(t):
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    img = np.zeros((H, W, 3), np.float32)
    img[..., 0] = 90 + 60 * np.sin(x / 90 + t * 0.05)
    img[..., 1] = 110 + 50 * np.cos(y / 70)
    img[..., 2] = 140 + 40 * np.sin((x + y) / 120)
    img = img.astype(np.uint8)
    cx = int(W / 2 + 220 * np.sin(t * 0.08))
    cv2.circle(img, (cx, 300), 70, (40, 60, 210), -1)
    cv2.rectangle(img, (80, 80), (260, 200), (230, 230, 230), -1)
    cv2.rectangle(img, (100, 100), (240, 180), (30, 150, 40), -1)
    cv2.putText(img, "VHS TEST %03d" % t, (300, 520), cv2.FONT_HERSHEY_SIMPLEX, 1.6, (255, 255, 255), 3)
    for k in range(0, W, 40):
        cv2.line(img, (k, 380), (k + 20, 470), (20, 20, 20), 2)
    return img

def damage(t, prev):
    a = scene(2 * t); b = scene(2 * t + 1)
    img = a.copy(); img[1::2] = b[1::2]                     # interlace
    f = img.astype(np.float32)
    # chroma blur / bleed + SECAM fire
    ycc = cv2.cvtColor(img, cv2.COLOR_BGR2YCrCb).astype(np.float32)
    ycc[..., 1:] = cv2.GaussianBlur(ycc[..., 1:], (21, 3), 0)
    ycc[..., 1:] = np.roll(ycc[..., 1:], 4, axis=1)
    for _ in range(25):
        yy = rng.integers(0, H); xx = rng.integers(0, W - 40); L = rng.integers(8, 40)
        ycc[yy:yy + 2, xx:xx + L, 2] += rng.choice([-60, 60])
    img = cv2.cvtColor(np.clip(ycc, 0, 255).astype(np.uint8), cv2.COLOR_YCrCb2BGR)
    # line jitter
    sh = (rng.normal(0, 1.5, H) + 3 * np.sin(np.arange(H) / 30 + t)).astype(np.float32)
    mx = np.tile(np.arange(W, dtype=np.float32), (H, 1)) - sh[:, None]
    my = np.repeat(np.arange(H, dtype=np.float32)[:, None], W, 1)
    img = cv2.remap(img, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    # noise + flicker
    f = img.astype(np.float32) * (1 + 0.06 * np.sin(t * 1.7)) + rng.normal(0, 9, img.shape)
    # dropouts
    for _ in range(rng.integers(3, 9)):
        yy = rng.integers(0, H - 2); xx = rng.integers(0, W - 80); L = rng.integers(10, 80)
        f[yy:yy + rng.integers(1, 3), xx:xx + L] = 245
    # head switching
    f[H - 8:] = np.roll(f[H - 8:], 25, axis=1) * 0.7 + 30
    # side borders
    f[:, :6] = 10
    return np.clip(f, 0, 255).astype(np.uint8)

ff = "ffmpeg"
p = subprocess.Popen([ff, "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", "%dx%d" % (W, H),
                      "-r", "25", "-i", "-", "-f", "lavfi", "-i", "sine=frequency=440:duration=%f" % (N / 25),
                      "-shortest", "-c:v", "mjpeg", "-q:v", "3", "-c:a", "pcm_s16le", out], stdin=subprocess.PIPE)
prev = None
for t in range(N):
    p.stdin.write(damage(t, prev).tobytes())
p.stdin.close(); p.wait()
print("wrote", out)
