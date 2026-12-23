"""Textures of b25: generated, written as PNG to out/textures/, embedded by export.py.

build_all() returns (images, uv, uv_dials): the arrays and the atlas rectangles (u0, v0, u1, v1) that the
geometry modules map onto. Image row 0 is the bottom of the picture (v = 0).
"""

import math

import art
import cockpit as C
from lib import texgen as tg

INK = (0.90, 0.88, 0.80)
CELL = 256


def _norm(rects, w, h):
    return {k: (v[0] / w, v[1] / h, v[2] / w, v[3] / h) for k, v in rects.items()}


def _compass(img, x0, y0, s):
    cx, cy = x0 + s / 2, y0 + s / 2
    for k in range(72):
        a = math.radians(5 * k)
        r0 = s * (0.40 if k % 2 else 0.37)
        tg.stroke(img, [(cx + r0 * math.sin(a), cy + r0 * math.cos(a)), (cx + s * 0.46 * math.sin(a), cy + s * 0.46 * math.cos(a))], 2.0, INK)
    for k in range(12):
        a = math.radians(30 * k)
        t = {0: "N", 3: "E", 6: "S", 9: "W"}.get(k, str(3 * k))
        tg.text(img, t, cx + s * 0.29 * math.sin(a), cy + s * 0.29 * math.cos(a), s * 0.09, INK, width=3, rot_deg=-30 * k)


def _horizon(img, x0, y0, s):
    cx, cy = x0 + s / 2, y0 + s / 2
    tg.ring(img, cx, cy, s * 0.42, s * 0.012, INK, 0, 180)
    for d in (0, 30, 60, 90, 120, 150, 180):
        a = math.radians(d)
        tg.stroke(img, [(cx + s * 0.38 * math.cos(a), cy + s * 0.38 * math.sin(a)), (cx + s * 0.45 * math.cos(a), cy + s * 0.45 * math.sin(a))], s * 0.014, INK)


def _turn(img, x0, y0, s):
    cx, cy = x0 + s / 2, y0 + s / 2
    for k in (-1, 0, 1):
        a = math.radians(40 * k)
        tg.stroke(img, [(cx + s * 0.36 * math.sin(a), cy + s * 0.36 * math.cos(a)), (cx + s * 0.45 * math.sin(a), cy + s * 0.45 * math.cos(a))], s * 0.04, INK)
    tg.ring(img, cx, cy + s * 0.02, s * 0.27, s * 0.075, (0.55, 0.55, 0.45), 235, 305)  # the ball's tube
    tg.circle(img, cx, cy - s * 0.25, s * 0.034, (0.02, 0.02, 0.02))


def dials_atlas():
    w, h = 2048, 1024
    img = tg.canvas(w, h, (0.03, 0.03, 0.03, 1.0))
    rects = {}
    keys = [*C.FACES, "compass", "horizon", "blank"]
    for i, key in enumerate(keys):
        x0, y0 = (i % 8) * CELL, h - CELL * (i // 8 + 1)
        rects[key] = (x0, y0, x0 + CELL, y0 + CELL)
        if key not in C.FACES:
            tg.circle(img, x0 + CELL / 2, y0 + CELL / 2, CELL * 0.49, (0.05, 0.05, 0.055))
            {"compass": _compass, "horizon": _horizon, "blank": lambda *a: None}[key](img, x0, y0, CELL)
            continue
        scale, majors, step, label, div = C.FACES[key]
        tg.dial(img, x0, y0, CELL, scale, majors, step, label=label, fmt=lambda v, d=div: str(abs(round(v / d))))
        if key == "turn":
            _turn(img, x0, y0, CELL)
    assert len(keys) <= 24
    # operating limits and the serial number, own wording and layout
    tg.rect(img, 0, 0, 480, 250, (0.62, 0.60, 0.52))
    for k, t in enumerate(("B-25J", "FLAPS 170 MPH", "GEAR 170 MPH", "DIVE 340 MPH")):
        tg.text(img, t, 240, 215 - 60 * k, 34, (0.05, 0.05, 0.05), width=5)
    rects["limits"] = (0, 0, 480, 250)
    tg.rect(img, 512, 0, 1024, 124, (0.62, 0.60, 0.52))
    tg.text(img, "43-35972", 768, 62, 62, (0.05, 0.05, 0.05), width=9)
    rects["serial"] = (512, 0, 1024, 124)
    img[..., 3] = 1.0
    return img, _norm(rects, w, h)


def build_all():
    marks, rects = art.markings()
    dials, uv_dials = dials_atlas()
    return {"Tex_Markings": marks, "Tex_Dials": dials}, _norm(rects, *art.SIZE), uv_dials
