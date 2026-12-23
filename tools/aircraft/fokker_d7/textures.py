"""Textures of fokker_d7: generated, written as PNG to out/textures/, embedded by export.py.

build_all() returns (images, uv, uv_dials): the arrays and the atlas rectangles (u0, v0, u1, v1)
that geom.py / cockpit.py map onto. Image row 0 is the bottom of the picture (v = 0).
"""

import math

import numpy as np

import cockpit as C
from lib import texgen as tg

# five-colour lozenge fabric as printed on colour sheets Ark.2 / Ark.3 (README "Livery"):
# upper-surface print and the paler lower-surface print
LOZ_UPPER = [(0.22, 0.20, 0.34),  # dark violet blue
             (0.24, 0.31, 0.22),  # dark green
             (0.42, 0.29, 0.38),  # mauve
             (0.60, 0.50, 0.30),  # ochre
             (0.30, 0.40, 0.47)]  # grey blue
LOZ_LOWER = [(0.78, 0.62, 0.60),  # rose
             (0.60, 0.69, 0.74),  # pale blue
             (0.80, 0.73, 0.50),  # pale ochre
             (0.62, 0.69, 0.55),  # pale green
             (0.67, 0.58, 0.68)]  # pale mauve
OLIVE = (0.33, 0.35, 0.22)


def _norm(rects, w, h):
    return {k: (v[0] / w, v[1] / h, v[2] / w, v[3] / h) for k, v in rects.items()}


def lozenge(size, palette, seed):
    """Tileable five-colour lozenge: irregular hexagons (a skewed, wobbled hex grid), coloured
    (q + 2 r) mod 5 so that no two neighbours share a colour; 5 x 10 cells per tile."""
    rng = np.random.default_rng(seed)
    pal = np.array(palette, np.float32)
    ys, xs = np.mgrid[0:size, 0:size].astype(np.float64) / size
    # periodic wobble of the cell borders (integer frequencies keep the tile seamless)
    wx = np.zeros_like(xs)
    wy = np.zeros_like(xs)
    for k in range(1, 4):
        for arr in (wx, wy):
            fx, fy = rng.integers(1, 3, 2)
            arr += (0.010 / k) * np.sin(2 * math.pi * (k * fx * xs + k * fy * ys) + rng.uniform(0, 6.28))
    # hex grid with q period 5 across and r period 10 down the tile
    px = (xs + wx) * 5.0
    py = (ys + wy) * 10.0 * (2.0 / 3.0) / math.sqrt(3.0) * 1.5
    # pixel -> axial (pointy hexes of size 1/sqrt(3) in this scaled space)
    sz = 1.0 / math.sqrt(3.0)
    qf = (math.sqrt(3) / 3 * px - 1.0 / 3 * py) / sz
    rf = (2.0 / 3 * py) / sz
    # cube rounding
    xf, zf = qf, rf
    yf = -xf - zf
    rx, ry, rz = np.round(xf), np.round(yf), np.round(zf)
    dx, dy, dz = np.abs(rx - xf), np.abs(ry - yf), np.abs(rz - zf)
    m1 = (dx > dy) & (dx > dz)
    m2 = ~m1 & (dy > dz)
    rx = np.where(m1, -ry - rz, rx)
    rz = np.where(~m1 & ~m2, -rx - ry, rz)
    col = ((rx + 2 * rz) % 5).astype(np.int32)
    img = np.ones((size, size, 4), np.float32)
    img[..., :3] = pal[col]
    noise = rng.normal(0.0, 0.008, (size, size, 1)).astype(np.float32)
    img[..., :3] = np.clip(img[..., :3] + noise, 0, 1)
    return img


def markings():
    w, h = 2048, 1024
    img = tg.canvas(w, h)
    img[..., :3] = tg.WHITE
    rects = {}
    tg.chequer(img, 0, 0, 512, True, border=False)
    rects["chequer"] = (0, 0, 512, 512)
    tg.chequer(img, 512, 0, 512, True, border=True)
    rects["chequer_wing"] = (512, 0, 1024, 512)
    # "22.04": white figures; the decal is transparent around them
    num = tg.canvas(1024, 512)
    tg.text(num, "22.04", 512, 256, 300, tg.WHITE, width=44, spacing=1.15)
    img[512:1024, 0:1024] = num
    rects["number"] = (0, 512, 1024, 1024)
    img[0:512, 0:1024, 3] = 1.0
    return img, _norm(rects, w, h)


def dials_atlas():
    w, h = 2048, 1024
    img = tg.canvas(w, h, (0.03, 0.03, 0.03, 1.0))
    rects = {}
    s = 512
    tg.dial(img, 0, 512, s, C.RPM_SCALE, [200 * k for k in range(11)], 50, label="U/MIN",
            fmt=lambda v: str(int(v // 100)))
    rects["rpm"] = (0, 512, 512, 1024)
    tg.dial(img, 512, 512, s, C.ALT_SCALE, [1000 * k for k in range(9)], 200, label="KM",
            fmt=lambda v: str(int(v // 1000)))
    rects["alt"] = (512, 512, 1024, 1024)
    tg.dial(img, 1024, 512, s, C.FUELP_SCALE, [0.1 * k for k in range(6)], 0.02, label="BENZIN",
            fmt=lambda v: str(int(round(v * 10))))
    rects["fuelp"] = (1024, 512, 1536, 1024)
    tg.dial(img, 1536, 512, s, C.AIRP_SCALE, [0.1 * k for k in range(6)], 0.02, label="LUFT",
            fmt=lambda v: str(int(round(v * 10))))
    rects["airp"] = (1536, 512, 2048, 1024)
    tg.dial(img, 0, 0, 256, [(0.0, 0.0), (12.0, 360.0)], [k for k in range(1, 13)], 1,
            fmt=lambda v: str(int(v)))
    rects["clock"] = (0, 0, 256, 256)
    # compass card: N O S W and degree ticks on a light card
    cx, cy = 384, 128
    tg.circle(img, cx, cy, 126, (0.85, 0.82, 0.72))
    for k in range(36):
        a = math.radians(10 * k)
        r0 = 100 if k % 9 else 88
        tg.stroke(img, [(cx + r0 * math.sin(a), cy + r0 * math.cos(a)),
                        (cx + 120 * math.sin(a), cy + 120 * math.cos(a))], 3, tg.BLACK)
    for ang, ch in ((0, "N"), (90, "O"), (180, "S"), (270, "W")):
        a = math.radians(ang)
        tg.text(img, ch, cx + 60 * math.sin(a), cy + 60 * math.cos(a), 34, tg.BLACK, width=5)
    rects["compass"] = (256, 0, 512, 256)

    def plate(x0, y0, labels):
        cx, cy = x0 + 128, y0 + 128
        tg.circle(img, cx, cy, 125, (0.62, 0.52, 0.25))
        tg.ring(img, cx, cy, 118, 3, (0.05, 0.05, 0.05))
        for ang, s_ in labels:
            a = math.radians(ang)
            tg.text(img, s_, cx + 85 * math.sin(a), cy + 85 * math.cos(a), 32, (0.05, 0.05, 0.05), width=5)

    plate(256, 256, [(0, "0"), (45, "M1"), (90, "M2"), (135, "2")])
    rects["plate_magneto"] = (256, 256, 512, 512)
    plate(0, 256, [(0, "ZU"), (90, "AUF"), (180, "RES")])
    rects["plate_fuel"] = (0, 256, 256, 512)
    tg.placard(img, 512, 0, 1024, 512, ["FOKKER D.VII 22.04", "MERCEDES D.IIIa", "160 PS"])
    rects["placard"] = (512, 0, 1536, 512)
    img[..., 3] = 1.0
    return img, _norm(rects, w, h)


def build_all():
    marks, uv = markings()
    dials, uv_dials = dials_atlas()
    out = {
        "Tex_Wood_Prop": tg.streaked(256, (0.50, 0.30, 0.14), (0.10, 0.07, 0.04), 5, stripes=6),
        "Tex_Wood_Ply": tg.streaked(256, (0.64, 0.48, 0.30), (0.06, 0.05, 0.04), 9),
        "Tex_Wood_Strut": np.transpose(tg.streaked(256, (0.46, 0.30, 0.18), (0.08, 0.06, 0.04), 13), (1, 0, 2)),
        "Tex_Markings": marks,
        "Tex_Dials": dials,
    }
    return out, uv, uv_dials
