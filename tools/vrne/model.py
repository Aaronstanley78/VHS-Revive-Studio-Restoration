"""VRNE 1.0 network: a light residual U-Net with temporal input.

Input  : 1, 3 or 5 consecutive frames (RGB, 3 x frames channels) in 0..1.
Output : the restored centre frame (RGB). The network predicts a correction added to the centre frame, so an
         untrained or uncertain network stays close to the input (no invented content).
Size   : about 1.9 M parameters with base=32 (fast enough for SD video on a mid-range graphics card).
Why this design: a U-Net sees both fine noise and wide defects (chroma bleeding spans 10+ px); the residual
output and the limited depth keep it conservative, which suits archive restoration better than generative
models that hallucinate texture.
"""
import torch
import torch.nn as nn
import torch.nn.functional as F


class ResBlock(nn.Module):
    def __init__(self, c):
        super().__init__()
        self.c1 = nn.Conv2d(c, c, 3, padding=1)
        self.c2 = nn.Conv2d(c, c, 3, padding=1)

    def forward(self, x):
        return x + self.c2(F.leaky_relu(self.c1(x), 0.1))


class Down(nn.Module):
    def __init__(self, cin, cout):
        super().__init__()
        self.conv = nn.Conv2d(cin, cout, 3, stride=2, padding=1)
        self.res = ResBlock(cout)

    def forward(self, x):
        return self.res(F.leaky_relu(self.conv(x), 0.1))


class Up(nn.Module):
    def __init__(self, cin, cskip, cout):
        super().__init__()
        self.conv = nn.Conv2d(cin + cskip, cout, 3, padding=1)
        self.res = ResBlock(cout)

    def forward(self, x, skip):
        x = F.interpolate(x, size=skip.shape[-2:], mode="bilinear", align_corners=False)
        return self.res(F.leaky_relu(self.conv(torch.cat([x, skip], 1)), 0.1))


class VRNE(nn.Module):
    def __init__(self, frames=3, base=32):
        super().__init__()
        self.frames = frames
        cin = 3 * frames
        self.head = nn.Conv2d(cin, base, 3, padding=1)
        self.r0 = ResBlock(base)
        self.d1 = Down(base, base * 2)
        self.d2 = Down(base * 2, base * 4)
        self.mid = nn.Sequential(ResBlock(base * 4), ResBlock(base * 4))
        self.u2 = Up(base * 4, base * 2, base * 2)
        self.u1 = Up(base * 2, base, base)
        self.tail = nn.Conv2d(base, 3, 3, padding=1)
        nn.init.zeros_(self.tail.weight)       # starts as the identity: output = centre frame
        nn.init.zeros_(self.tail.bias)

    def forward(self, x):
        c = self.frames // 2
        centre = x[:, 3 * c:3 * c + 3]
        h0 = self.r0(F.leaky_relu(self.head(x), 0.1))
        h1 = self.d1(h0)
        h2 = self.mid(self.d2(h1))
        y = self.u1(self.u2(h2, h1), h0)
        return centre + self.tail(y)


def count_params(m):
    return sum(p.numel() for p in m.parameters())


class VRNESR(nn.Module):
    """Super-resolution x2 / x4: the U-Net body works at the input resolution, a pixel-shuffle head adds the
    detail to a bicubic upscale of the centre frame (so an untrained head returns plain bicubic)."""

    def __init__(self, frames=1, base=32, scale=2):
        super().__init__()
        self.scale = scale
        self.body = VRNE(frames=frames, base=base)
        self.body.tail = nn.Conv2d(base, base, 3, padding=1)
        nn.init.kaiming_normal_(self.body.tail.weight, a=0.1)
        ups = []
        for _ in range({2: 1, 4: 2}[scale]):
            ups += [nn.Conv2d(base, base * 4, 3, padding=1), nn.PixelShuffle(2), nn.LeakyReLU(0.1)]
        self.up = nn.Sequential(*ups)
        self.out = nn.Conv2d(base, 3, 3, padding=1)
        nn.init.zeros_(self.out.weight)
        nn.init.zeros_(self.out.bias)

    def forward(self, x):
        f = self.body.frames
        c = f // 2
        centre = x[:, 3 * c:3 * c + 3]
        b = self.body
        h0 = b.r0(F.leaky_relu(b.head(x), 0.1))
        h1 = b.d1(h0)
        h2 = b.mid(b.d2(h1))
        y = b.u1(b.u2(h2, h1), h0)
        y = F.leaky_relu(b.tail(y), 0.1)
        base_up = F.interpolate(centre, scale_factor=self.scale, mode="bicubic", align_corners=False)
        return base_up + self.out(self.up(y))


def build(task, frames, base):
    if task in ("sr2", "sr4"):
        return VRNESR(frames=frames, base=base, scale=int(task[2]))
    return VRNE(frames=frames, base=base)
