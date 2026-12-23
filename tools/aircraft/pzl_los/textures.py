"""Textures of pzl_los: generated, written as PNG to out/textures/, embedded by export.py.

build_all() returns (images, uv, uv_dials): the arrays and the atlas rectangles (u0, v0, u1, v1) that the geometry
modules map onto. Image row 0 is the bottom of the picture (v = 0). The dials follow cockpit.py's scales.
"""

import math

import art
import cockpit as C
from lib import texgen as tg

INK = (0.90, 0.88, 0.80)
CELL = 340
SIZE = (2048, 1024)


def _norm(rects, w, h):
    return {k: (v[0] / w, v[1] / h, v[2] / w, v[3] / h) for k, v in rects.items()}


def _at(cx, cy, r, deg):
    a = math.radians(deg)
    return (cx + r * math.sin(a), cy + r * math.cos(a))


def _tick(img, cx, cy, s, deg, r0, r1, w):
    tg.stroke(img, [_at(cx, cy, s * r0, deg), _at(cx, cy, s * r1, deg)], s * w, INK)


def _engine(img, cx, cy, s):
    """Three gauges in one case; the scales are ENGINE_FACE's."""
    for key, top, marks, label, at in (("oil_temperature", 120, (0, 30, 60, 90, 120), "OLEJ °C", (0.0, 0.10)), ("oil_pressure", 8, (0, 4, 8), "OLEJ", (-0.13, -0.10)),
                                       ("fuel_pressure", 0.5, (0, 0.25, 0.5), "PALIWO", (0.13, -0.10))):
        (_, a0), (v1, a1) = C.ENGINE_FACE[key]
        ang = lambda v: a0 + (a1 - a0) * v / v1
        n = 12 if key == "oil_temperature" else 8 if key == "oil_pressure" else 5
        for k in range(n + 1):
            _tick(img, cx, cy, s, ang(top * k / n), 0.41, 0.45, 0.008)
        for v in marks:
            _tick(img, cx, cy, s, ang(v), 0.38, 0.455, 0.016)
            x, y = _at(cx, cy, s * 0.31, ang(v))
            tg.text(img, str(v).lstrip("0") or "0", x, y, s * 0.062, INK, width=s * 0.010)
        tg.text(img, label.replace("°", ""), cx + at[0] * s, cy + at[1] * s, s * 0.036, INK, width=s * 0.007)
    tg.text(img, "KG/CM", cx, cy - s * 0.24, s * 0.036, INK, width=s * 0.007)


def _horizon(img, cx, cy, s):
    for d in (-90, -60, -30, -20, -10, 0, 10, 20, 30, 60, 90):
        _tick(img, cx, cy, s, d, 0.40, 0.46, 0.014 if d % 30 == 0 else 0.008)


def _turn(img, cx, cy, s):
    for d in (-60, -30, 0, 30, 60):
        _tick(img, cx, cy, s, d, 0.39 if d % 60 == 0 else 0.42, 0.46, 0.026 if d % 60 == 0 else 0.012)
    c, r = cy + 0.375 * s, 0.55 * s  # the ball's tube: cockpit.py turns the ball about the same point
    tg.ring(img, cx, c, r, s * 0.115, (0.62, 0.62, 0.52), 242, 298)
    for d in (-6.5, 6.5):
        a = math.radians(270 + d)
        tg.stroke(img, [(cx + q * math.cos(a), c + q * math.sin(a)) for q in (r - s * 0.055, r + s * 0.055)], s * 0.008, (0.05, 0.05, 0.05))
    tg.text(img, "ZAKRĘT", cx, cy + s * 0.14, s * 0.040, INK, width=s * 0.007)


def _tape(img, x0, y0, w, h):
    """Scale of the directional gyro, once round the drum; north at both ends."""
    for k in range(73):
        x = x0 + w * k / 72
        tg.stroke(img, [(x, y0 + h * 0.04), (x, y0 + h * (0.34 if k % 2 == 0 else 0.22))], w * 0.0024, INK)
        if k % 6 == 0:
            d = 5 * k % 360
            t = {0: "N", 90: "E", 180: "S", 270: "W"}.get(d, str(d // 10))
            tg.text(img, t, x, y0 + h * 0.66, h * 0.42, INK, width=h * 0.065)


def _clino(img, x0, y0, w, h):
    tg.rect(img, x0, y0, x0 + w, y0 + h, (0.80, 0.78, 0.68))
    dark = (0.05, 0.05, 0.05)
    per_deg = h * 0.040 / 0.112 / 20.0  # cockpit.py: 40 mm of the 112 mm plate for 20 degrees
    for v in range(-20, 21, 2):
        y = y0 + h / 2 + v * per_deg
        tg.stroke(img, [(x0 + w * (0.40 if v % 10 == 0 else 0.50), y), (x0 + w * 0.64, y)], h * 0.006, dark)
        if v % 10 == 0:
            tg.text(img, str(abs(v)), x0 + w * 0.20, y, h * 0.040, dark, width=h * 0.007)


def dials_atlas():
    w, h = SIZE
    img = tg.canvas(w, h, (0.03, 0.03, 0.03, 1.0))
    rects = {}
    round_faces = [*C.FACES, "engine", "horizon", "turn", "blank"]
    assert len(round_faces) <= 14
    for i, key in enumerate(round_faces):
        x0, y0 = (i % 6) * CELL, h - CELL * (i // 6 + 1)
        rects[key] = (x0, y0, x0 + CELL, y0 + CELL)
        cx, cy = x0 + CELL / 2, y0 + CELL / 2
        if key in C.FACES:
            scale, majors, step, labels, div = C.FACES[key]
            tg.dial(img, x0, y0, CELL, scale, majors, step, labels=labels, fmt=lambda v, d=div: str(abs(round(v / d))))
            continue
        tg.circle(img, cx, cy, CELL * 0.49, (0.05, 0.05, 0.055))
        if key != "blank":
            {"engine": _engine, "horizon": _horizon, "turn": _turn}[key](img, cx, cy, CELL)
    y1 = h - 2 * CELL  # below: the last row right of its two dials
    x0 = 2 * CELL + 8
    rects["compass_tape"] = (x0, y1 - 160, w - 8, y1 - 10)
    _tape(img, x0, y1 - 160, w - 8 - x0, 150)
    rects["clino"] = (x0, y1 - 336, x0 + 38, y1 - 172)
    _clino(img, x0, y1 - 336, 38, 164)
    x = x0 + 60  # limits known from the tests and the description, own wording and layout
    rects["limits"] = (x, y1 - 336, x + 270, y1 - 174)
    tg.rect(img, x, y1 - 336, x + 270, y1 - 174, (0.62, 0.60, 0.52))
    for k, t in enumerate(("PZL.37B", "NURKOWANIE 520", "KLAPY 60", "CIĘŻAR 9120 KG")):
        tg.text(img, t.replace("Ż", "Z"), x + 135, y1 - 194 - 40 * k, 19, (0.05, 0.05, 0.05), width=3)
    x += 290
    rects["serial"] = (x, y1 - 250, x + 260, y1 - 180)
    tg.rect(img, x, y1 - 250, x + 260, y1 - 180, (0.62, 0.60, 0.52))
    tg.text(img, "72.114", x + 130, y1 - 215, 38, (0.05, 0.05, 0.05), width=6)
    img[..., 3] = 1.0
    return img, _norm(rects, w, h)


def build_all():
    marks, rects = art.markings()
    dials, uv_dials = dials_atlas()
    return {"Tex_Markings": marks, "Tex_Dials": dials}, _norm(rects, *art.SIZE), uv_dials


if __name__ == "__main__":  # quick look: python3 textures.py <folder>
    import sys

    from lib.skinkit import preview

    preview(build_all()[0], sys.argv[1])
