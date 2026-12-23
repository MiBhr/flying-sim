"""Textures of bristol_f2b: generated, written as PNG to out/textures/, embedded by export.py.

build_all() returns (images, uv, uv_dials): the arrays and the atlas rectangles (u0, v0, u1, v1)
that geom.py / cockpit.py map onto. Image row 0 is the bottom of the picture (v = 0).

Markings follow the booklet colour sheet 724105fa (README "Livery"). Dial faces carry graduations only:
no dial on the cockpit photo is legible, so no numerals or labels are drawn (owner's rule: do not guess).
"""

import math

import numpy as np

from lib import texgen as tg

YELLOW = (0.93, 0.78, 0.16)


def _norm(rects, w, h):
    return {k: (v[0] / w, v[1] / h, v[2] / w, v[3] / h) for k, v in rects.items()}


def _text_dot(img, s, cx, cy, height, rgb, width, spacing=1.25):
    """text() with "·" (middle dot) drawn as a round dot at mid height."""
    plain = s.replace("·", " ")
    tg.text(img, plain, cx, cy, height, rgb, width=width, spacing=spacing)
    unit = height / 2.0
    total = (len(s) - 1) * spacing * unit + unit
    for i, ch in enumerate(s):
        if ch == "·":
            tg.circle(img, cx - total / 2 + i * spacing * unit + 0.5 * unit, cy, width * 0.9, rgb)


def chequer_framed(img, x0, y0, s, red_top_left=True, frame=0.075):
    """Polish 2 x 2 chequerboard of 1920 as printed in the booklet (sheets 724105fa, ccdaf57f, c9050218):
    every square carries a narrow frame in the opposite colour (red round white, white round red)."""
    h = s / 2
    f = h * frame
    for i in range(2):
        for j in range(2):
            top = j == 1
            red = (i == 0) == top if red_top_left else (i == 0) != top
            main, edge = (tg.RED, tg.WHITE) if red else (tg.WHITE, tg.RED)
            xa, ya = x0 + i * h, y0 + j * h
            tg.rect(img, xa, ya, xa + h, ya + h, edge)
            tg.rect(img, xa + f, ya + f, xa + h - f, ya + h - f, main)


def markings():
    w, h = 2048, 1024
    img = tg.canvas(w, h, (1.0, 1.0, 1.0, 0.0))
    rects = {}
    # Polish chequerboard 2 x 2 with framed squares, red top left [booklet 724105fa]
    chequer_framed(img, 0, 0, 512, True)
    img[0:512, 0:512, 3] = 1.0
    rects["chequer"] = (0, 0, 512, 512)
    # wing chequerboards: same framed 2 x 2 pattern [booklet ccdaf57f, panels 49aP and 51aP]
    chequer_framed(img, 512, 0, 512, True)
    img[0:512, 512:1024, 3] = 1.0
    rects["chequer_wing"] = (512, 0, 1024, 512)
    # white "8" on a red patch near the tail [cover 86e97c93, whole-aircraft photo]
    tg.rect(img, 1024, 0, 1536, 512, tg.RED)
    tg.text(img, "8", 1280, 256, 380, tg.WHITE, width=56)
    img[0:512, 1024:1536, 3] = 1.0
    rects["eight"] = (1024, 0, 1536, 512)
    # "20·48" small yellow lettering by the chequerboard [booklet 724105fa]
    _text_dot(img, "20·48", 1792, 64, 92, YELLOW, width=13)
    rects["serial_small"] = (1536, 0, 2048, 128)
    # "H·1279" white on both fuselage sides [booklet 724105fa; photo eedaeb0d "H1279"]
    _text_dot(img, "H·1279", 1024, 768, 380, tg.WHITE, width=52)
    rects["serial"] = (0, 512, 2048, 1024)
    return img, _norm(rects, w, h)


def _face(img, x0, y0, s, face, ink, n_major=10, n_minor=5):
    """Unlabelled graduated face: 270 deg arc of major and minor ticks, no numerals."""
    cx, cy = x0 + s / 2, y0 + s / 2
    tg.rect(img, x0, y0, x0 + s, y0 + s, (0.03, 0.03, 0.03))
    tg.circle(img, cx, cy, s * 0.49, face)
    for k in range(n_major * n_minor + 1):
        c = math.radians(-135.0 + 270.0 * k / (n_major * n_minor))
        major = k % n_minor == 0
        r0 = s * (0.35 if major else 0.40)
        tg.stroke(img, [(cx + r0 * math.sin(c), cy + r0 * math.cos(c)),
                        (cx + s * 0.455 * math.sin(c), cy + s * 0.455 * math.cos(c))],
                  s * (0.018 if major else 0.008), ink)


def dials_atlas():
    w, h = 2048, 512
    img = tg.canvas(w, h, (0.03, 0.03, 0.03, 1.0))
    rects = {}
    # black faces with white graduations [photo: dials 2, 3, 4, 6, 8]
    _face(img, 0, 0, 512, (0.05, 0.05, 0.055), (0.90, 0.88, 0.80))
    rects["face_black"] = (0, 0, 512, 512)
    # white face with black graduations [photo: lower right dial]
    _face(img, 512, 0, 512, (0.88, 0.86, 0.80), (0.05, 0.05, 0.05))
    rects["face_white"] = (512, 0, 1024, 512)
    # compass card: degree ticks and a north triangle, no letters (card not visible)
    cx, cy = 1280, 256
    tg.circle(img, cx, cy, 252, (0.85, 0.82, 0.72))
    for k in range(72):
        a = math.radians(5 * k)
        r0 = 220 if k % 2 else (190 if k % 18 else 160)
        tg.stroke(img, [(cx + r0 * math.sin(a), cy + r0 * math.cos(a)),
                        (cx + 240 * math.sin(a), cy + 240 * math.cos(a))], 5 if k % 2 == 0 else 3, tg.BLACK)
    tg.polygon(img, [(cx - 30, cy + 110), (cx + 30, cy + 110), (cx, cy + 180)], tg.BLACK)
    rects["compass"] = (1024, 0, 1536, 512)
    # placard: brass plate with illegible engraved lines (photo: text not readable)
    x0, y0, x1, y1 = 1536, 0, 2048, 218
    tg.rect(img, x0, y0, x1, y1, (0.03, 0.03, 0.03))
    tg.rect(img, x0 + 6, y0 + 6, x1 - 6, y1 - 6, (0.70, 0.62, 0.40))
    for k in range(4):
        yy = y1 - 40 - k * 45
        tg.rect(img, x0 + 40, yy - 5, x1 - 40 - 60 * (k % 2), yy + 5, (0.35, 0.30, 0.20))
    rects["placard"] = (x0, y0, x1, y1)
    img[..., 3] = 1.0
    return img, _norm(rects, w, h)


def build_all():
    marks, uv = markings()
    dials, uv_dials = dials_atlas()
    out = {
        "Tex_Wood_Prop": tg.streaked(256, (0.50, 0.30, 0.14), (0.10, 0.07, 0.04), 5, stripes=6),
        "Tex_Wood_Ply": tg.streaked(256, (0.74, 0.60, 0.40), (0.06, 0.05, 0.04), 9),
        "Tex_Wood_Strut": np.transpose(tg.streaked(256, (0.52, 0.34, 0.18), (0.09, 0.07, 0.04), 13), (1, 0, 2)),
        "Tex_Markings": marks,
        "Tex_Dials": dials,
    }
    return out, uv, uv_dials


if __name__ == "__main__":  # quick look: python3 textures.py <out_dir>
    import sys

    from PIL import Image

    imgs, _, _ = build_all()
    for k, a in imgs.items():
        Image.fromarray((np.clip(a[::-1], 0, 1) * 255).astype(np.uint8), "RGBA").save(f"{sys.argv[1]}/{k}.png")
