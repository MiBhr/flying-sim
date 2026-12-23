"""Textures of cessna172: generated, written as PNG to out/textures/, embedded by export.py.

build_all() returns (images, uv, uv_dials): the arrays and the atlas rectangles (u0, v0, u1, v1)
that geom*.py / cockpit.py map onto. Image row 0 is the bottom of the picture (v = 0).
"""

import math

import cockpit as C
from lib import texgen as tg

REG = "SP-KWD"  # illustrative Polish-style registration (not checked against the register)
WHITE = (0.93, 0.93, 0.91)


def _norm(rects, w, h):
    return {k: (v[0] / w, v[1] / h, v[2] / w, v[3] / h) for k, v in rects.items()}


def markings():
    w, h = 2048, 1024
    img = tg.canvas(w, h)
    rects = {}
    tg.text(img, REG, 1024, 768, 300, (0.12, 0.12, 0.14), width=44, spacing=1.30)
    rects["reg_fuselage"] = (0, 512, 2048, 1024)
    tg.text(img, "SKYHAWK", 1024, 256, 220, (0.55, 0.07, 0.09), width=34, spacing=1.30)
    rects["skyhawk"] = (0, 0, 2048, 512)
    return img, _norm(rects, w, h)


def _arc(img, cx, cy, r, c0, c1, width, rgb):
    pts = [(cx + r * math.sin(math.radians(c0 + (c1 - c0) * k / 40)),
            cy + r * math.cos(math.radians(c0 + (c1 - c0) * k / 40))) for k in range(41)]
    tg.stroke(img, pts, width, rgb)


def dials_atlas():
    w, h = 2048, 1024
    img = tg.canvas(w, h, (0.03, 0.03, 0.03, 1.0))
    rects = {}
    s = 256
    S = C.SCALES

    def put(key, i, j, majors, minor, label, fmt=lambda v: str(int(v)), scale=None):
        x0, y0 = i * s, 512 + j * s
        tg.dial(img, x0, y0, s, scale or S[key][0], majors, minor, label=label, fmt=fmt)
        rects[key] = (x0, y0, x0 + s, y0 + s)
        return x0 + s / 2, y0 + s / 2

    def clock(sc, v):
        for (va, ca), (vb, cb) in zip(sc, sc[1:]):
            if v <= vb + 1e-9:
                return ca + (cb - ca) * (v - va) / (vb - va)
        return sc[-1][1]

    # airspeed: arcs white 40-85, green 48-129, yellow 129-163, red line 163 KIAS (POH)
    cx, cy = put("asi", 0, 1, [40, 60, 80, 100, 120, 140, 160, 180, 200], 5, "KNOTS")
    sc = S["asi"][0]
    r = s * 0.475
    _arc(img, cx, cy, r, clock(sc, 40), clock(sc, 85), s * 0.014, (0.92, 0.92, 0.90))
    _arc(img, cx, cy, r - s * 0.022, clock(sc, 48), clock(sc, 129), s * 0.014, (0.10, 0.62, 0.18))
    _arc(img, cx, cy, r - s * 0.022, clock(sc, 129), clock(sc, 163), s * 0.014, (0.92, 0.80, 0.10))
    _arc(img, cx, cy, r, clock(sc, 162.5), clock(sc, 163.5), s * 0.04, (0.85, 0.08, 0.08))
    # altimeter: 0..10 per turn (hundreds of feet drawn as 0-9; the 10 000 ft scale wraps)
    put("alt", 1, 1, [1000 * k for k in range(10)], 100, "ALT", lambda v: str(int(v // 1000)))
    put("vsi", 2, 1, [-2000, -1000, 0, 1000, 2000], 200, "FT/MIN",
        lambda v: str(int(abs(v) // 1000)) if v else "0")
    put("turn", 3, 1, [-1, 0, 1], 0.5, "TURN COORD", lambda v: "L" if v < 0 else ("R" if v > 0 else ""))
    cx, cy = put("rpm", 4, 1, [500 * k for k in range(8)], 100, "RPM X100", lambda v: str(int(v // 100)))
    sc = S["rpm"][0]
    _arc(img, cx, cy, s * 0.475, clock(sc, 500), clock(sc, 2700), s * 0.014, (0.10, 0.62, 0.18))
    _arc(img, cx, cy, s * 0.475, clock(sc, 2699), clock(sc, 2701), s * 0.04, (0.85, 0.08, 0.08))
    put("oilt", 5, 1, [100, 150, 200, 250], 10, "OIL F")
    put("oilp", 6, 1, [0, 30, 60, 90, 120], 10, "OIL PSI")
    put("egt", 7, 1, [1000, 1200, 1400, 1600], 50, "EGT F")
    put("fuel", 1, 0, [0, 14, 28], 2, "FUEL GAL")
    put("suction", 2, 0, [0, 3, 6, 9], 1, "SUCT", scale=[(0.0, -120.0), (9.0, 120.0)])
    # heading card
    x0, y0 = 0, 512
    cx, cy = x0 + s / 2, y0 + s / 2
    tg.circle(img, cx, cy, s * 0.49, (0.05, 0.05, 0.055))
    for k in range(36):
        a = math.radians(10 * k)
        r0 = s * (0.38 if k % 3 else 0.33)
        tg.stroke(img, [(cx + r0 * math.sin(a), cy + r0 * math.cos(a)),
                        (cx + s * 0.45 * math.sin(a), cy + s * 0.45 * math.cos(a))], 2.0,
                  (0.9, 0.88, 0.8))
    for k in range(12):
        a = math.radians(30 * k)
        ch = {0: "N", 3: "E", 6: "S", 9: "W"}.get(k, str(3 * k))
        tg.text(img, ch, cx + s * 0.24 * math.sin(a), cy + s * 0.24 * math.cos(a), s * 0.10,
                (0.9, 0.88, 0.8), width=3)
    rects["compass"] = (x0, y0, x0 + s, y0 + s)
    # attitude indicator (static face: sky, ground, horizon line, aeroplane symbol)
    x0, y0 = 0 * s, 512 + 0 * s
    x0, y0 = 3 * s, 512
    cx, cy = x0 + s / 2, y0 + s / 2
    tg.rect(img, x0, y0, x0 + s, y0 + s, (0.03, 0.03, 0.03))
    tg.circle(img, cx, cy, s * 0.49, (0.20, 0.42, 0.75))
    tg.polygon(img, [(x0 + s * 0.01, cy), (x0 + s * 0.99, cy), (x0 + s * 0.99, y0 + s * 0.01),
                     (x0 + s * 0.01, y0 + s * 0.01)], (0.45, 0.30, 0.15))
    tg.circle(img, cx, cy, s * 0.49 + 0.0, (0.0, 0.0, 0.0), alpha=0.0)
    tg.stroke(img, [(x0 + s * 0.05, cy), (x0 + s * 0.95, cy)], 3.0, (0.95, 0.95, 0.95))
    tg.stroke(img, [(cx - s * 0.22, cy - s * 0.02), (cx - s * 0.06, cy - s * 0.02), (cx, cy - s * 0.07),
                    (cx + s * 0.06, cy - s * 0.02), (cx + s * 0.22, cy - s * 0.02)], 4.0,
              (0.95, 0.75, 0.10))
    # outside the circle the ring stays dark
    rects["ai"] = (x0, y0, x0 + s, y0 + s)

    def plate(x0, labels, key):
        cx, cy = x0 + 128, 128
        tg.rect(img, x0, 0, x0 + 256, 256, (0.03, 0.03, 0.03))
        tg.circle(img, cx, cy, 124, (0.62, 0.60, 0.55))
        for ang, s_ in labels:
            a = math.radians(ang)
            tg.text(img, s_, cx + 80 * math.sin(a), cy + 80 * math.cos(a), 30, (0.05, 0.05, 0.05),
                    width=4)
        rects[key] = (x0, 0, x0 + 256, 256)

    plate(0, [(0, "OFF"), (45, "R"), (90, "L"), (135, "BOTH"), (180, "ST")], "plate_magneto")
    tg.placard(img, 512, 0, 1024, 256, ["CESSNA 172S", "IO-360-L2A 180 HP"])
    rects["placard"] = (512, 0, 1536, 256)
    img[..., 3] = 1.0
    return img, _norm(rects, w, h)


def screens():
    w, h = 128, 64
    img = tg.canvas(w, h, (0.02, 0.05, 0.07, 1.0))
    tg.stroke(img, [(8, 40), (50, 40)], 2.0, (0.2, 0.8, 0.9))
    tg.text(img, "118.000", 40, 24, 20, (0.2, 0.85, 0.95), width=2)
    tg.text(img, "121.500", 100, 24, 20, (0.9, 0.9, 0.4), width=2)
    return img


def build_all():
    marks, uv = markings()
    dials, uv_dials = dials_atlas()
    out = {"Tex_Markings": marks, "Tex_Dials": dials, "Tex_Screen": screens()}
    return out, uv, uv_dials
