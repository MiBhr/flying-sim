"""Textures of pzl_los: generated, written as PNG to out/textures/, embedded by export.py.

build_all() returns (images, uv, uv_dials): the arrays and the atlas rectangles (u0, v0, u1, v1)
that geom.py / cockpit.py map onto. Image row 0 is the bottom of the picture (v = 0).
"""

import math

import cockpit as C
from lib import texgen as tg

# Polish Air Force 1939: khaki upper surfaces, light blue undersides [drawing note; replica photo]
KHAKI = [(0.38, 0.36, 0.24), (0.36, 0.345, 0.225), (0.395, 0.37, 0.25)]
UNDER_BLUE = (0.60, 0.68, 0.70)


def _norm(rects, w, h):
    return {k: (v[0] / w, v[1] / h, v[2] / w, v[3] / h) for k, v in rects.items()}


def markings():
    w, h = 2048, 1024
    img = tg.canvas(w, h)
    rects = {}
    tg.chequer(img, 0, 0, 512, True, border=False)
    rects["chequer"] = (0, 0, 512, 512)
    tg.chequer(img, 512, 0, 512, True, border=True)
    rects["chequer_wing"] = (512, 0, 1024, 512)
    tg.text(img, "PZL 37", 1536, 256, 170, tg.BLACK, width=34, spacing=1.35)
    rects["pzl37"] = (1024, 0, 2048, 512)
    tg.text(img, "72.193", 1024, 768, 300, tg.BLACK, width=34, spacing=1.35)
    rects["serial"] = (0, 512, 2048, 1024)
    return img, _norm(rects, w, h)


def dials_atlas():
    w, h = 2048, 1024
    img = tg.canvas(w, h, (0.03, 0.03, 0.03, 1.0))
    rects = {}
    s = 256
    S = C.SCALES

    def put(key, i, j, majors, minor, label, fmt=lambda v: str(int(v))):
        x0, y0 = i * s, 512 + j * s
        tg.dial(img, x0, y0, s, S[key][0], majors, minor, label=label, fmt=fmt)
        rects[key] = (x0, y0, x0 + s, y0 + s)

    put("asi", 0, 1, [100 * k for k in range(1, 6)], 10, "KM/H", lambda v: str(int(v // 100)))
    put("alt", 1, 1, [1000 * k for k in range(10)], 200, "KM", lambda v: str(int(v // 1000)))
    put("vsi", 2, 1, [-10, -5, 0, 5, 10], 1, "M/S")
    put("turn", 3, 1, [-1, 0, 1], 0.5, None)
    put("rpm", 4, 1, [500 * k for k in range(7)], 100, "OBR", lambda v: str(int(v // 100)))
    put("boost", 5, 1, [300, 500, 700, 900, 1100], 50, "MM", lambda v: str(int(v // 100)))
    put("oilt", 6, 1, [0, 40, 80, 120], 10, "C")
    put("fuel", 7, 1, [0, 400, 800, 1200], 100, "L", lambda v: str(int(v // 100)))
    # compass card: N E S W and degree ticks
    x0, y0 = 0, 512
    cx, cy = x0 + s / 2, y0 + s / 2
    tg.circle(img, cx, cy, s * 0.49, (0.05, 0.05, 0.055))
    for k in range(36):
        a = math.radians(10 * k)
        r0 = s * (0.38 if k % 3 else 0.33)
        tg.stroke(img, [(cx + r0 * math.sin(a), cy + r0 * math.cos(a)),
                        (cx + s * 0.45 * math.sin(a), cy + s * 0.45 * math.cos(a))], 2.0,
                  (0.9, 0.88, 0.8))
    for k, ch in enumerate("NESW"):
        a = math.radians(90 * k)
        tg.text(img, ch, cx + s * 0.24 * math.sin(a), cy + s * 0.24 * math.cos(a), s * 0.12,
                (0.9, 0.88, 0.8), width=3)
    rects["compass"] = (x0, y0, x0 + s, y0 + s)

    def plate(x0, labels, key):
        cx, cy = x0 + 128, 128
        tg.rect(img, x0, 0, x0 + 256, 256, (0.03, 0.03, 0.03))
        tg.circle(img, cx, cy, 124, (0.62, 0.60, 0.55))
        for ang, s_ in labels:
            a = math.radians(ang)
            tg.text(img, s_, cx + 80 * math.sin(a), cy + 80 * math.cos(a), 30, (0.05, 0.05, 0.05),
                    width=4)
        rects[key] = (x0, 0, x0 + 256, 256)

    plate(256, [(0, "0"), (45, "1"), (90, "2"), (135, "12")], "plate_magneto")
    plate(512, [(0, "0"), (90, "1")], "plate_lights")
    tg.placard(img, 1024, 0, 1024, 256, ["PZL 37 B LOS", "PEGASUS XX"])
    rects["placard"] = (1024, 0, 2048, 256)
    img[..., 3] = 1.0
    return img, _norm(rects, w, h)


def build_all():
    marks, uv = markings()
    dials, uv_dials = dials_atlas()
    out = {
        "Tex_Khaki": tg.camouflage(1024, KHAKI, 18, 7),
        "Tex_Markings": marks,
        "Tex_Dials": dials,
    }
    return out, uv, uv_dials
