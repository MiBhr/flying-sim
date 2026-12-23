"""Textures of albatros_b2: generated, written as PNG to out/textures/, embedded by export.py.

build_all() returns (images, uv, uv_dials): the arrays and the atlas rectangles (u0, v0, u1, v1)
that geom.py / cockpit.py map onto. Image row 0 is the bottom of the picture (v = 0).
"""

import math

import numpy as np

import cockpit as C
from lib import texgen as tg

# camouflage palette: the "ZAPAS KOLORU" swatches of colour sheet Ark.5, white-balanced against
# the sheet's paper (README "Livery"); undersides use the fourth swatch
CAMO = [(0.42, 0.33, 0.24),  # brown
        (0.40, 0.26, 0.24),  # dark brown / maroon
        (0.35, 0.37, 0.30)]  # olive green
UNDER_BLUE = (0.62, 0.74, 0.77)
EYE_BLUE = (0.20, 0.36, 0.66)


def _norm(rects, w, h):
    return {k: (v[0] / w, v[1] / h, v[2] / w, v[3] / h) for k, v in rects.items()}


def _eye_panel(img, x0, y0, w, h):
    """Blue panel with the stylised eye (eyelashes above) of colour sheet Ark.2, part 10aL."""
    tg.rect(img, x0 + 4, y0 + 4, x0 + w - 4, y0 + h - 4, EYE_BLUE)
    cx, cy = x0 + w / 2, y0 + h * 0.46
    a, b = w * 0.38, h * 0.20
    upper = [(cx + a * math.cos(t), cy + b * 1.25 * math.sin(t))
             for t in [math.pi * k / 24 for k in range(25)]]
    lower = [(cx - a * math.cos(t), cy - b * math.sin(t)) for t in [math.pi * k / 24 for k in range(1, 24)]]
    tg.polygon(img, upper + lower, tg.WHITE)
    tg.circle(img, cx, cy + b * 0.1, b * 0.95, (0.10, 0.22, 0.48))
    tg.circle(img, cx, cy + b * 0.1, b * 0.45, tg.BLACK)
    tg.circle(img, cx + b * 0.30, cy + b * 0.45, b * 0.16, tg.WHITE)
    tg.stroke(img, upper, h * 0.025, tg.BLACK)
    tg.stroke(img, [lower[0]] + lower + [upper[0]], h * 0.015, tg.BLACK)
    for k in range(1, 8):
        t = math.pi * k / 8
        p = (cx + a * math.cos(t), cy + b * 1.25 * math.sin(t))
        d = (math.cos(t) * 0.6, 1.0)
        n = math.hypot(*d)
        tg.stroke(img, [p, (p[0] + h * 0.12 * d[0] / n, p[1] + h * 0.12 * d[1] / n)], h * 0.022,
                  tg.BLACK)


def _figure(img, x0, y0, s):
    """Small standing figure beside "ADA" on the port side (Ark.2): a simple silhouette."""
    ink = (0.92, 0.88, 0.80)
    cx = x0 + s / 2
    tg.circle(img, cx, y0 + s * 0.80, s * 0.09, ink)
    tg.polygon(img, [(cx - s * 0.16, y0 + s * 0.10), (cx + s * 0.16, y0 + s * 0.10),
                     (cx + s * 0.10, y0 + s * 0.68), (cx - s * 0.10, y0 + s * 0.68)], ink)
    tg.stroke(img, [(cx - s * 0.10, y0 + s * 0.64), (cx - s * 0.24, y0 + s * 0.38)], s * 0.05, ink)
    tg.stroke(img, [(cx + s * 0.10, y0 + s * 0.64), (cx + s * 0.24, y0 + s * 0.38)], s * 0.05, ink)


def _portrait(img, x0, y0, s):
    """Small oval portrait above "ADA" on the starboard side (Ark.2): framed head and shoulders."""
    cx, cy = x0 + s / 2, y0 + s / 2
    tg.circle(img, cx, cy, s * 0.46, (0.85, 0.78, 0.55))
    tg.circle(img, cx, cy, s * 0.42, (0.30, 0.22, 0.16))
    tg.circle(img, cx, cy + s * 0.08, s * 0.14, (0.86, 0.70, 0.58))
    tg.polygon(img, [(cx - s * 0.28, cy - s * 0.32), (cx + s * 0.28, cy - s * 0.32),
                     (cx + s * 0.16, cy - s * 0.08), (cx - s * 0.16, cy - s * 0.08)],
               (0.75, 0.68, 0.60))
    tg.ring(img, cx, cy + s * 0.12, s * 0.15, s * 0.05, (0.45, 0.28, 0.12), 0, 180)


def markings():
    w, h = 2048, 1024
    img = tg.canvas(w, h)
    img[..., :3] = tg.WHITE
    rects = {}
    tg.chequer(img, 0, 0, 512, True, border=False)
    rects["chequer"] = (0, 0, 512, 512)
    tg.chequer(img, 512, 0, 512, True, border=True)
    rects["chequer_wing"] = (512, 0, 1024, 512)
    _eye_panel(img, 1024, 0, 512, 512)
    rects["eye"] = (1024, 0, 1536, 512)
    tg.text(img, "ADA", 1792, 128, 170, tg.WHITE, width=26, spacing=1.45)
    rects["ada"] = (1536, 0, 2048, 256)
    _figure(img, 1536, 256, 256)
    rects["figure"] = (1536, 256, 1792, 512)
    _portrait(img, 1792, 256, 256)
    rects["portrait"] = (1792, 256, 2048, 512)
    tg.text(img, "Alb. B.II 1302/15", 1024, 768, 210, tg.BLACK, width=26, spacing=1.1)
    rects["lettering"] = (0, 512, 2048, 1024)
    return img, _norm(rects, w, h)


def dials_atlas():
    w, h = 2048, 1024
    img = tg.canvas(w, h, (0.03, 0.03, 0.03, 1.0))
    rects = {}
    s = 512
    tg.dial(img, 0, 512, s, C.RPM_SCALE, [200 * k for k in range(9)], 50, label="U/MIN",
            fmt=lambda v: str(int(v // 100)))
    rects["rpm"] = (0, 512, 512, 1024)
    tg.dial(img, 512, 512, s, C.ALT_SCALE, [1000 * k for k in range(6)], 100, label="KM",
            fmt=lambda v: str(int(v // 1000)))
    rects["alt"] = (512, 512, 1024, 1024)
    tg.dial(img, 1024, 512, s, C.FUELP_SCALE, [0.1 * k for k in range(6)], 0.02, label="ATM",
            fmt=lambda v: str(int(round(v * 10))))
    rects["fuelp"] = (1024, 512, 1536, 1024)

    def plate(x0, labels):
        cx, cy = x0 + 256, 256
        tg.rect(img, x0, 0, x0 + 512, 512, (0.03, 0.03, 0.03))
        tg.circle(img, cx, cy, 250, (0.62, 0.52, 0.25))
        tg.ring(img, cx, cy, 236, 6, (0.05, 0.05, 0.05))
        for ang, s_ in labels:
            a = math.radians(ang)
            tg.text(img, s_, cx + 170 * math.sin(a), cy + 170 * math.cos(a), 64, (0.05, 0.05, 0.05),
                    width=9)

    plate(0, [(0, "0"), (45, "M1"), (90, "M2"), (135, "2")])
    rects["plate_magneto"] = (0, 0, 512, 512)
    plate(512, [(0, "ZU"), (90, "AUF")])
    rects["plate_fuel"] = (512, 0, 1024, 512)
    tg.placard(img, 1024, 0, 1024, 512, ["ALB. B.II 1302/15", "MERCEDES D.II", "120 PS"])
    rects["placard"] = (1024, 0, 2048, 512)
    img[..., 3] = 1.0
    return img, _norm(rects, w, h)


def build_all():
    marks, uv = markings()
    dials, uv_dials = dials_atlas()
    out = {
        "Tex_Wood_Prop": tg.streaked(256, (0.42, 0.25, 0.12), (0.10, 0.07, 0.04), 5, stripes=6),
        "Tex_Wood_Ply": tg.streaked(256, (0.64, 0.48, 0.30), (0.06, 0.05, 0.04), 9),
        "Tex_Wood_Strut": np.transpose(tg.streaked(256, (0.46, 0.30, 0.18), (0.08, 0.06, 0.04), 13), (1, 0, 2)),
        "Tex_Markings": marks,
        "Tex_Dials": dials,
    }
    return out, uv, uv_dials
