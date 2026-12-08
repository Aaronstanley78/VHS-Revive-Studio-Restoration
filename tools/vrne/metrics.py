"""PSNR, SSIM and temporal stability metrics (torch, per image in a batch)."""
import torch
import torch.nn.functional as F


def psnr(a, b):
    mse = ((a - b) ** 2).flatten(1).mean(1).clamp_min(1e-10)
    return 10 * torch.log10(1.0 / mse)


def _gauss(ws=11, sigma=1.5, ch=3, device="cpu"):
    g = torch.exp(-((torch.arange(ws, device=device) - ws // 2) ** 2) / (2 * sigma ** 2))
    g = (g / g.sum())[:, None] @ (g / g.sum())[None, :]
    return g.expand(ch, 1, ws, ws).contiguous()


def ssim(a, b):
    ch = a.shape[1]
    w = _gauss(ch=ch, device=a.device)
    mu_a = F.conv2d(a, w, padding=5, groups=ch)
    mu_b = F.conv2d(b, w, padding=5, groups=ch)
    saa = F.conv2d(a * a, w, padding=5, groups=ch) - mu_a ** 2
    sbb = F.conv2d(b * b, w, padding=5, groups=ch) - mu_b ** 2
    sab = F.conv2d(a * b, w, padding=5, groups=ch) - mu_a * mu_b
    c1, c2 = 0.01 ** 2, 0.03 ** 2
    m = ((2 * mu_a * mu_b + c1) * (2 * sab + c2)) / ((mu_a ** 2 + mu_b ** 2 + c1) * (saa + sbb + c2))
    return m.flatten(1).mean(1)


def temporal_flicker(outputs, targets):
    """Temporal stability: mean |(o_t - o_t-1) - (y_t - y_t-1)| over a sequence (lower is steadier).
    outputs / targets: tensors (T, 3, H, W)."""
    do = outputs[1:] - outputs[:-1]
    dy = targets[1:] - targets[:-1]
    return (do - dy).abs().mean().item()
