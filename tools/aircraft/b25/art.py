"""The painted markings of 43-35972, drawn here from scratch as vector shapes (b25).

The nose picture is an own, simplified drawing in the manner of the one on the aircraft: the same subject,
places and colours, no traced outline and no pixel of a photograph. Corsica comes from the geographical
coordinates of its coast. Everything is numpy only and deterministic; row 0 of an image is the bottom.
"""

import math

import numpy as np

from lib import texgen as tg

NOSE_AREA = (0.62, 3.22, -0.74, 0.64)  # stations and heights that the picture's sheet covers
NOSE_CELLS = (40, 24)
SIZE = (4096, 2048)
NOSE_PX = (2048, 1087)

INK = (0.045, 0.045, 0.05)
SEA = (0.12, 0.62, 0.50)
SKIN, SKIN_DARK, SKIN_LIGHT = (0.88, 0.62, 0.49), (0.73, 0.43, 0.33), (0.95, 0.74, 0.62)
HAIR, HAIR_LIGHT = (0.42, 0.17, 0.08), (0.72, 0.38, 0.16)
BLOUSE, BLOUSE_DARK = (0.10, 0.45, 0.72), (0.05, 0.30, 0.55)
SHORTS, SHORTS_DARK = (0.86, 0.80, 0.62), (0.70, 0.62, 0.44)
BLUE = (0.075, 0.115, 0.30)  # insignia blue
WHITE = (0.93, 0.93, 0.92)


# ------------------------------------------------------------------------------------------------------
# Shapes
# ------------------------------------------------------------------------------------------------------
def spline(pts, closed=True, sub=8):
    n = len(pts)
    out = []
    for i in range(n if closed else n - 1):
        get = (lambda k: pts[k % n]) if closed else (lambda k: pts[min(max(k, 0), n - 1)])
        a, b, c, d = get(i - 1), get(i), get(i + 1), get(i + 2)
        for k in range(sub):
            t = k / sub
            out.append(tuple(0.5 * (2 * q + (r - p) * t + (2 * p - 5 * q + 4 * r - s) * t * t + (-p + 3 * q - 3 * r + s) * t ** 3)
                             for p, q, r, s in zip(a, b, c, d)))
    if not closed:
        out.append(tuple(pts[-1]))
    return out


def limb(pts):
    """Outline round a smooth centre line of (x, y, half width)."""
    c = spline(pts, False, 6)
    left, right = [], []
    for i, (x, y, w) in enumerate(c):
        a, b = c[max(i - 1, 0)], c[min(i + 1, len(c) - 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        n = math.hypot(dx, dy) or 1.0
        left.append((x - dy / n * w, y + dx / n * w))
        right.append((x + dy / n * w, y - dx / n * w))
    return left + right[::-1]


class Sheet:
    """A picture drawn in the units of its designer: x to the right, y down, scaled into a texture."""

    def __init__(self, img, x0, y0, scale, height, mirror=None):
        self.img, self.x0, self.y0, self.k, self.h, self.mirror = img, x0, y0, scale, height, mirror

    def at(self, p):
        x = p[0] if self.mirror is None else self.mirror - p[0]
        return (self.x0 + x * self.k, self.y0 + self.h - p[1] * self.k)

    def fill(self, pts, rgb):
        tg.polygon(self.img, [self.at(p) for p in pts], rgb)

    def blob(self, pts, rgb, sub=8):
        self.fill(spline(pts, True, sub), rgb)

    def line(self, pts, w, rgb):
        tg.stroke(self.img, [self.at(p) for p in pts], w * self.k, rgb)

    def curve(self, pts, w, rgb):
        self.line(spline(pts, False, 8), w, rgb)

    def oval(self, x, y, rx, ry, rgb, rot=0.0):
        c, s = math.cos(rot), math.sin(rot)
        self.fill([(x + rx * math.cos(a) * c - ry * math.sin(a) * s, y + rx * math.cos(a) * s + ry * math.sin(a) * c)
                   for a in (2 * math.pi * k / 40 for k in range(40))], rgb)


# ------------------------------------------------------------------------------------------------------
# Lettering: glyphs one unit wide and two high, written with a broad pen
# ------------------------------------------------------------------------------------------------------
def _arc(cx, cy, rx, ry, a0, a1, n=14):
    return [(cx + rx * math.cos(math.radians(a0 + (a1 - a0) * k / n)), cy + ry * math.sin(math.radians(a0 + (a1 - a0) * k / n))) for k in range(n + 1)]


G = {
    "M": (1.35, [[(0.08, 0), (0.18, 2)], [(0.18, 2), (0.68, 0.45)], [(0.68, 0.45), (1.18, 2)], [(1.18, 2), (1.28, 0)]]),
    "A": (1.15, [[(0.03, 0), (0.55, 2)], [(0.55, 2), (1.1, 0)], [(0.25, 0.68), (0.88, 0.68)]]),
    "I": (0.4, [[(0.2, 0), (0.2, 2)]]),
    "D": (1.2, [[(0.18, 0), (0.18, 2)], [(0.18, 2), *_arc(0.35, 1.0, 0.78, 1.0, 90, -90, 20), (0.18, 0)]]),
    "S": (0.9, [[*_arc(0.47, 1.48, 0.33, 0.5, 40, 250, 16), *_arc(0.42, 0.52, 0.38, 0.52, 80, -145, 18)]]),
    "H": (1.2, [[(0.18, 0), (0.18, 2)], [(1.02, 0), (1.02, 2)], [(0.18, 1.05), (1.02, 1.05)]]),
    "E": (0.95, [[(0.18, 0), (0.18, 2)], [(0.18, 2), (0.85, 2)], [(0.18, 1.05), (0.75, 1.05)], [(0.18, 0), (0.88, 0)]]),
    "C": (1.1, [_arc(0.62, 1.0, 0.52, 1.0, 48, 312, 26)]),
    "O": (1.3, [_arc(0.65, 1.0, 0.55, 1.0, 0, 360, 34)]),
    "R": (1.05, [[(0.18, 0), (0.18, 2)], [(0.18, 2), *_arc(0.5, 1.5, 0.38, 0.5, 90, -90, 14), (0.18, 1.0)], [(0.5, 1.0), (1.0, 0)]]),
    "N": (1.25, [[(0.18, 0), (0.18, 2)], [(0.18, 2), (1.05, 0)], [(1.05, 0), (1.05, 2)]]),
    "G": (1.2, [_arc(0.62, 1.0, 0.52, 1.0, 48, 345, 26), [(1.12, 0.1), (1.12, 0.85)], [(0.72, 0.85), (1.12, 0.85)]]),
    "F": (0.9, [[(0.18, 0), (0.18, 2)], [(0.18, 2), (0.85, 2)], [(0.18, 1.05), (0.75, 1.05)]]),
    "V": (1.1, [[(0.05, 2), (0.55, 0)], [(0.55, 0), (1.05, 2)]]),
    "T": (1.0, [[(0.5, 0), (0.5, 2)], [(0.02, 2), (0.98, 2)]]),
    "W": (1.6, [[(0.05, 2), (0.45, 0)], [(0.45, 0), (0.8, 1.8)], [(0.8, 1.8), (1.15, 0)], [(1.15, 0), (1.55, 2)]]),
    "Z": (1.0, [[(0.1, 2), (0.9, 2)], [(0.9, 2), (0.08, 0)], [(0.08, 0), (0.92, 0)]]),
    "B": (1.05, [[(0.18, 0), (0.18, 2)], [(0.18, 2), *_arc(0.5, 1.53, 0.35, 0.47, 90, -90, 14), (0.18, 1.06)],
                 [(0.5, 1.06), *_arc(0.52, 0.53, 0.42, 0.53, 90, -90, 14), (0.18, 0)]]),
    "P": (0.95, [[(0.18, 0), (0.18, 2)], [(0.18, 2), *_arc(0.48, 1.47, 0.38, 0.53, 90, -90, 14), (0.18, 0.94)]]),
    "U": (1.15, [[(0.18, 2), *_arc(0.58, 0.42, 0.40, 0.42, 180, 360, 14), (0.98, 2)]]),
    "J": (0.7, [[(0.5, 2), *_arc(0.22, 0.3, 0.28, 0.4, 0, -120, 10)]]),
    "h": (0.95, [[(0.16, 0), (0.16, 2.1)], [(0.16, 0.95), *_arc(0.48, 0.85, 0.30, 0.45, 150, 0, 12), (0.78, 0)]]),
    "n": (0.95, [[(0.16, 0), (0.16, 1.3)], [(0.16, 0.95), *_arc(0.48, 0.85, 0.30, 0.45, 150, 0, 12), (0.78, 0)]]),
    "i": (0.36, [[(0.18, 0), (0.18, 1.3)], [(0.18, 1.72), (0.18, 1.78)]]),
    "t": (0.62, [[(0.24, 1.75), (0.24, 0.3), *_arc(0.44, 0.28, 0.2, 0.28, 180, 290, 8)], [(0.03, 1.28), (0.55, 1.28)]]),
    "e": (0.9, [[(0.12, 0.72), (0.78, 0.72), *_arc(0.45, 0.67, 0.34, 0.65, 5, 315, 26)]]),
    "r": (0.65, [[(0.16, 0), (0.16, 1.3)], [(0.16, 0.9), *_arc(0.45, 0.9, 0.29, 0.4, 170, 70, 8)]]),
    "a": (0.85, [[*_arc(0.40, 0.98, 0.28, 0.34, 150, 0, 10), (0.68, 0)], _arc(0.40, 0.38, 0.28, 0.38, 0, 360, 22)]),
    "g": (0.88, [_arc(0.42, 0.66, 0.30, 0.62, 0, 360, 24), [(0.72, 1.3), (0.72, -0.2), *_arc(0.42, -0.25, 0.30, 0.38, 0, -150, 12)]]),
    ",": (0.35, [[(0.2, 0.12), (0.08, -0.32)]]),
    ".": (0.35, [[(0.15, 0.03), (0.15, 0.10)]]),
    "-": (0.7, [[(0.12, 0.8), (0.58, 0.8)]]),
    "'": (0.3, [[(0.15, 2.0), (0.12, 1.55)]]),
    "o": (0.5, [_arc(0.25, 1.72, 0.17, 0.24, 0, 360, 16)]),  # the ring of "degrees"
    " ": (0.55, []),
    "0": (1.05, [_arc(0.52, 1.0, 0.42, 1.0, 0, 360, 30)]),
    "1": (0.7, [[(0.12, 1.62), (0.42, 2)], [(0.42, 2), (0.42, 0)], [(0.12, 0), (0.70, 0)]]),
    "2": (0.95, [[*_arc(0.45, 1.5, 0.36, 0.5, 160, -30, 14), (0.08, 0)], [(0.08, 0), (0.88, 0)]]),
    "3": (0.95, [[*_arc(0.42, 1.52, 0.34, 0.48, 150, -80, 14)], [*_arc(0.42, 0.54, 0.42, 0.54, 80, -150, 16)]]),
    "4": (1.05, [[(0.75, 0), (0.75, 2)], [(0.75, 2), (0.06, 0.62)], [(0.06, 0.62), (1.02, 0.62)]]),
    "5": (0.95, [[(0.82, 2), (0.24, 2)], [(0.24, 2), (0.18, 1.12)], [(0.18, 1.12), *_arc(0.42, 0.62, 0.42, 0.62, 100, -145, 16)]]),
    "7": (0.95, [[(0.08, 2), (0.88, 2)], [(0.88, 2), (0.35, 0)]]),
    "9": (1.0, [_arc(0.48, 1.38, 0.38, 0.62, 0, 360, 24), [(0.86, 1.38), *_arc(0.35, 1.2, 0.51, 1.2, 0, -80, 14)]]),
}


def text_width(s, unit, gap=0.12):
    return sum(G[c][0] + gap for c in s) * unit - gap * unit


def write(sh, s, x, y, height, rgb=INK, weight=0.26, thin=0.42, gap=0.12, anchor="left", squeeze=1.0):
    """Letters standing on the line y; a broad pen makes upright strokes heavier than level ones."""
    unit = height / 2
    ux = unit * squeeze
    total = text_width(s, ux, gap)
    x -= {"left": 0.0, "right": total, "middle": total / 2}[anchor]
    for c in s:
        adv, strokes = G[c]
        for st in strokes:
            for (ax, ay), (bx, by) in zip(st, st[1:]):
                dx, dy = (bx - ax) * squeeze, by - ay
                n = math.hypot(dx, dy) or 1.0
                w = weight * (thin + (1 - thin) * abs(dy) / n) * unit
                sh.line([(x + ax * ux, y - ay * unit), (x + bx * ux, y - by * unit)], w, rgb)
        x += (adv + gap) * ux


# ------------------------------------------------------------------------------------------------------
# The nose
# ------------------------------------------------------------------------------------------------------
COAST = [  # Corsica clockwise from the northern cape: longitude east, latitude north
    (9.35, 43.01), (9.43, 43.00), (9.46, 42.96), (9.49, 42.85), (9.47, 42.76), (9.45, 42.68), (9.49, 42.62), (9.53, 42.56), (9.54, 42.42), (9.56, 42.28),
    (9.55, 42.12), (9.51, 42.05), (9.42, 41.98), (9.40, 41.88), (9.40, 41.78), (9.34, 41.70), (9.37, 41.64), (9.29, 41.61), (9.27, 41.53), (9.23, 41.45),
    (9.25, 41.40), (9.17, 41.37), (9.10, 41.40), (9.08, 41.46), (8.98, 41.47), (8.92, 41.50), (8.85, 41.51), (8.79, 41.55), (8.80, 41.61), (8.91, 41.68),
    (8.80, 41.70), (8.70, 41.72), (8.66, 41.75), (8.76, 41.80), (8.79, 41.87), (8.74, 41.92), (8.61, 41.89), (8.60, 41.95), (8.67, 42.00), (8.72, 42.08),
    (8.65, 42.11), (8.56, 42.14), (8.58, 42.20), (8.68, 42.25), (8.62, 42.28), (8.55, 42.33), (8.55, 42.38), (8.63, 42.41), (8.66, 42.47), (8.68, 42.53),
    (8.73, 42.57), (8.80, 42.57), (8.83, 42.60), (8.93, 42.64), (9.03, 42.65), (9.10, 42.70), (9.16, 42.73), (9.24, 42.72), (9.30, 42.68), (9.33, 42.72),
    (9.32, 42.80), (9.34, 42.88), (9.33, 42.96)]


def _coast(seed=5):
    """The coast line with small bays between the surveyed points, in degrees."""
    rng = np.random.default_rng(seed)
    out = []
    for i, (a, b) in enumerate(zip(COAST, COAST[1:] + COAST[:1])):
        west = a[0] < 9.2
        n = 4
        for k in range(n):
            t = k / n
            j = 0.0 if k == 0 else (0.022 if west else 0.007)
            out.append((a[0] + (b[0] - a[0]) * t + j * rng.uniform(-1, 1), a[1] + (b[1] - a[1]) * t + 0.6 * j * rng.uniform(-1, 1)))
    return out


def nose_picture(img, x0, y0, mirror):
    """Drawn in centimetres on the skin: x forward from the rear edge of the sheet, y down from its top.

    `mirror`: the port side; the picture is turned round, the lettering is not."""
    s0, s1, z0, z1 = NOSE_AREA
    w = (s1 - s0) * 100
    k = NOSE_PX[0] / w
    h = NOSE_PX[1]
    pic = Sheet(img, x0, y0, k, h, w if mirror else None)
    lett = Sheet(img, x0, y0, k, h)

    def X(s):
        return (s1 - s) * 100

    def Y(z):
        return (z1 - z) * 100

    def words(s, x, y, height, side="left", **kw):
        """x as on the starboard side; mirrored, the text ends where it began."""
        if mirror:
            x = w - x
            side = {"left": "right", "right": "left", "middle": "middle"}[side]
        write(lett, s, x, y, height, anchor=side, **kw)

    lon0, lat0 = X(2.51), Y(-0.272)  # 9 E, 42 N
    per_lat = 0.715 * 100  # cm a degree
    per_lon = per_lat * math.cos(math.radians(42.2))
    coast = [(lon0 + (a - 9.0) * per_lon, lat0 - (b - 42.0) * per_lat) for a, b in _coast()]
    top, foot = min(p[1] for p in coast), max(p[1] for p in coast)
    # the meridian and the parallel stop at the coast
    pic.fill([(lon0 - 0.3, top - 1), (lon0 + 0.3, top - 1), (lon0 + 0.3, foot + 9), (lon0 - 0.3, foot + 9)], INK)
    pic.fill([(X(3.10), lat0 - 0.3), (X(0.82), lat0 - 0.3), (X(0.82), lat0 + 0.3), (X(3.10), lat0 + 0.3)], INK)
    pic.fill(coast, SEA)

    _shore(pic, X, Y)
    _maid(pic, X(2.19), Y(-0.205))
    words("9oE", lon0 - 1.4, Y(0.43), 4.2, "right", weight=0.24, squeeze=1.2)
    words("42oN", X(0.82), Y(-0.245), 4.2, "right", weight=0.24, squeeze=1.2)
    words("1944", X(2.975), Y(0.165), 9.0, "middle", weight=0.36, squeeze=1.35)
    words("Serraggia,", X(2.975), Y(0.10), 5.2, "middle", weight=0.26, squeeze=1.2)
    words("CORSICA", X(2.975), Y(0.033), 4.8, "middle", weight=0.26, squeeze=1.25)
    words("MAID in the SHADE", X(1.19), Y(-0.072), 7.4, "middle", weight=0.32, thin=0.35, squeeze=1.42)
    # campaign ribbon under the windscreen
    x, y = X(2.92), Y(0.61)
    pic.fill([(x, y), (x + 16, y), (x + 16, y + 5), (x, y + 5)], (0.70, 0.10, 0.15))
    for i in range(3):
        pic.fill([(x + 5.6 + 1.9 * i, y), (x + 6.6 + 1.9 * i, y), (x + 6.6 + 1.9 * i, y + 5), (x + 5.6 + 1.9 * i, y + 5)], (0.12, 0.35, 0.18))
    _shield(pic, lett, X(3.03), Y(-0.55), mirror, w)


def _shore(sh, X, Y):
    """The strip of coast behind the figure: trees, hills, sand and the edge of the water."""
    pale, blue = (0.46, 0.72, 0.82), (0.33, 0.62, 0.78)
    x, y = X(2.22), Y(-0.10)
    sh.fill(spline([(x + 2, y + 1), (x + 12, y - 6), (x + 24, y - 4), (x + 38, y - 1), (x + 48, y + 3), (x + 30, y + 6), (x + 4, y + 6)], True), pale)
    for cx, cy, r in ((3, -14, 9), (12, -19, 10), (21, -13, 9), (12, -11, 9), (-1, -8, 6), (24, -8, 5)):
        sh.oval(x + cx, y + cy, r, r * 0.78, blue)
    for cx, cy, r in ((6, -17, 5), (15, -21, 5), (21, -15, 4)):
        sh.oval(x + cx, y + cy, r, r * 0.6, pale)
    for a, b in (((8, -5), (10, 3)), ((15, -6), (11, 3)), ((20, -4), (19, 4))):
        sh.line([(x + a[0], y + a[1]), (x + b[0], y + b[1])], 0.8, (0.78, 0.76, 0.70))
    sh.blob([(x + 4, y + 6), (x + 28, y + 1), (x + 55, y + 3), (x + 74, y + 6), (x + 58, y + 8), (x + 20, y + 10)], (0.10, 0.45, 0.28))
    sh.blob([(x + 22, y + 9), (x + 45, y + 6), (x + 74, y + 5.5), (x + 88, y + 8), (x + 100, y + 8.6), (x + 70, y + 10), (x + 36, y + 13)], (0.86, 0.56, 0.40))
    sh.blob([(x + 34, y + 11), (x + 60, y + 9.2), (x + 78, y + 9), (x + 62, y + 12), (x + 58, y + 18), (x + 40, y + 16)], (0.93, 0.90, 0.80))
    sh.blob([(x + 104, y + 8.4), (x + 76, y + 9.4), (x + 63, y + 12.5), (x + 58, y + 19), (x + 66, y + 14.5), (x + 80, y + 11.2)], blue)
    for cx, r in ((55, 5), (69, 3.4)):
        sh.oval(x + cx, y - 0.5, r, r * 0.62, (0.30, 0.66, 0.62))
        sh.line([(x + cx, y + 1), (x + cx, y + 4)], 0.7, (0.35, 0.25, 0.18))


def _maid(sh, x, y, k=0.94):
    """A woman in a sleeveless blouse and shorts, lying on her side and leaning on an elbow.

    (x, y) is the middle of her waist, centimetres; k scales the drawing."""
    sh = Sheet(sh.img, sh.x0 + (x if sh.mirror is None else sh.mirror - x) * sh.k, sh.y0 - y * sh.k, sh.k * k, sh.h, None if sh.mirror is None else 0.0)
    x = y = 0.0
    def at(pts):
        return [(x + p[0], y + p[1], *p[2:]) for p in pts]

    far_leg = [(12, -1, 8.5), (28, 1, 8.0), (44, 1.5, 6.0), (54, 4, 5.4), (68, 8, 5.2), (80, 11.5, 3.0), (90, 13.5, 2.6), (99, 14.5, 1.6)]
    near_leg = [(8, 12, 9.5), (24, 11, 9.0), (38, 5.5, 6.6), (46, 7, 6.2), (58, 13, 5.6), (70, 16.5, 3.4), (79, 18, 2.7), (87, 20, 1.6)]
    body = [(-33, -11), (-22, -17), (-10, -13), (-3, -6), (6, -10), (17, -9), (20, 2), (17, 15), (9, 21), (-2, 14), (-14, 9), (-27, 7), (-36, -1)]
    under = [(-60, 7, 3.4), (-47, 5.5, 4.2), (-34, 0, 5.4)]
    fore = [(-60, 6, 3.4), (-53, -7, 3.2), (-48.5, -20, 2.4), (-45.5, -26, 2.5)]
    over = [(-19, -13, 4.6), (-6, -9, 3.8), (8, -7, 3.1), (20, -4.5, 2.5), (30, 0, 2.2), (35, 3, 1.3)]
    shapes = [limb(at(p)) for p in (far_leg, near_leg, under)] + [spline(at(body))]
    for pts in shapes:  # the shadow painted under the figure
        sh.fill([(a - 0.5, b + 2.6) for a, b in (p[:2] for p in pts)], (0.40, 0.47, 0.56))

    def shaded(pts, d=1.6):
        p = limb(at(pts))
        sh.fill(p, SKIN_DARK)
        sh.fill(limb(at([(a, b - d * 0.5, max(r - d * 0.6, 0.6)) for a, b, r in pts])), SKIN)
        for (a, b, r), dr in ((pts[0], d), (pts[-1], d)):
            sh.oval(x + a, y + b - dr * 0.4, r - dr * 0.4, r - dr * 0.4, SKIN)
        sh.fill(limb(at([(a, b - r * 0.42, r * 0.26) for a, b, r in pts[1:-1]])), SKIN_LIGHT)

    shaded(far_leg)
    shaded(near_leg)
    for foot, n in ((far_leg[-1], 4), (near_leg[-1], 4)):  # toes
        for i in range(n):
            sh.oval(x + foot[0] + 1.2 - 0.5 * i, y + foot[1] - 1.4 + 1.1 * i, 1.0, 0.75, SKIN)
    # hair behind the shoulders
    sh.blob(at([(-47, -34), (-38, -40), (-28, -38), (-20, -28), (-17, -18), (-24, -12), (-31, -16), (-38, -8), (-46, -6), (-49, -14), (-45, -22)]), HAIR)
    for dx in (0, 3, 6):
        sh.curve(at([(-44 + dx, -26), (-46.5 + dx, -18), (-44 + dx, -11)]), 1.0, HAIR_LIGHT)
    shaded(under)
    sh.blob(at([(-31, -21), (-25.5, -20), (-24, -13), (-28, -7), (-33, -12)]), SKIN_DARK)  # neck
    sh.blob(at([(-31.5, -21), (-26.5, -20), (-25.5, -14), (-29, -9), (-33, -13)]), SKIN)
    sh.blob(at(body), BLOUSE_DARK)
    sh.blob(at([(-33, -10.5), (-23, -16), (-11, -12.4), (-4, -6), (1, 0), (-2, 11), (-14, 7), (-27, 5), (-35, -2)]), BLOUSE)
    # collar and the knot at the waist
    sh.blob(at([(-33, -12), (-29, -8), (-24, -13.5), (-19, -15.5), (-23, -8.5), (-28, -4), (-33, -6)]), (0.20, 0.58, 0.82), 5)
    sh.curve(at([(-28, -4), (-20, -1), (-10, 1), (-3, 3)]), 0.6, BLOUSE_DARK)
    for a in ([(-26, 4), (-17, 1), (-9, 2)], [(-9, -8), (-7, -3), (-4, 2)], [(-20, 6), (-12, 5), (-5, 4)]):
        sh.curve(at(a), 0.5, BLOUSE_DARK)
    # shorts over the hips
    sh.blob(at([(-1, -7), (7, -10.5), (18, -10), (25, -8), (26, 4), (26, 14), (20, 21), (9, 22), (-3, 14), (-4, 3)]), SHORTS_DARK)
    sh.blob(at([(0, -6.5), (8, -9.8), (18, -9.2), (24, -7.4), (25, 3), (24.4, 12), (18.5, 19), (9.5, 19.5), (-1, 11.5), (-2.4, 3)]), SHORTS)
    sh.fill(at([(-3.6, -6), (-0.6, -7.5), (0.4, 1), (0.8, 12), (-2.6, 13), (-4.2, 3)]), (0.55, 0.36, 0.20))  # belt
    for a in ([(6, -6), (9, 0), (15, 3)], [(5, 14), (12, 11), (21, 9)], [(12, -8), (13, -2)]):
        sh.curve(at(a), 0.5, SHORTS_DARK)
    sh.fill(at([(-6, 1), (-2, 0), (1, 6), (-1, 9), (-4, 6), (-8, 8), (-9, 5)]), BLOUSE)  # the knot
    shaded(over, 1.0)
    for i in range(4):  # fingers
        sh.line(at([(33, 1.5 + 0.9 * i), (38 - 0.7 * i, 3.4 + 1.1 * i)]), 1.0, SKIN)
    # head
    sh.blob(at([(-44, -31), (-41, -37), (-34, -38.5), (-28, -34.5), (-26.5, -27), (-29.5, -19.5), (-34.5, -16.5), (-39.5, -19), (-43, -25)]), SKIN_DARK)
    sh.blob(at([(-43.2, -31), (-40.5, -36.5), (-34, -37.8), (-28.8, -34), (-27.6, -27), (-30.4, -20.2), (-34.8, -17.6), (-39, -20), (-42.2, -25)]), SKIN)
    sh.oval(x - 39.5, y - 25.2, 1.9, 1.3, (0.93, 0.60, 0.50))
    sh.oval(x - 30.6, y - 25.2, 1.7, 1.3, (0.93, 0.60, 0.50))
    for ex in (-38.4, -31.8):
        sh.oval(x + ex, y - 29, 1.75, 1.0, WHITE)
        sh.oval(x + ex + 0.2, y - 28.9, 0.85, 0.95, (0.16, 0.30, 0.24))
        sh.curve(at([(ex - 2, -29.2), (ex, -30.3), (ex + 2, -29.4)]), 0.55, (0.15, 0.07, 0.05))
        sh.curve(at([(ex - 2.1, -31.6), (ex, -32.6), (ex + 2.1, -31.9)]), 0.6, HAIR)
    sh.curve(at([(-35.2, -28.5), (-34.4, -25.6), (-35.6, -25)]), 0.45, SKIN_DARK)
    sh.blob(at([(-38, -22.6), (-35.2, -23.2), (-32, -22.7), (-33.2, -20.6), (-35.4, -20), (-37, -20.8)]), (0.75, 0.13, 0.16), 5)
    sh.blob(at([(-37, -22.2), (-35.2, -22.4), (-33, -22.2), (-34, -21.3), (-36.2, -21.3)]), WHITE, 5)
    # fringe, and a flower behind the ear
    sh.blob(at([(-45, -28), (-44, -36), (-38, -41.5), (-30, -40), (-25.5, -33), (-25, -25), (-28, -30), (-32, -35), (-37, -36), (-41.5, -32.5)]), HAIR)
    for a in ([(-43, -31), (-39, -37.5), (-32, -38)], [(-40, -39.5), (-33, -40), (-28, -35)]):
        sh.curve(at(a), 1.0, HAIR_LIGHT)
    shaded(fore, 1.0)
    for i in range(4):
        sh.line(at([(-47.5 + i, -26 - 0.6 * i), (-46.5 + 1.2 * i, -31.5 + 0.4 * i)]), 1.2, SKIN)
    for i in range(5):
        a = 2 * math.pi * i / 5
        sh.oval(x - 45 + 2.6 * math.cos(a), y - 36 + 2.6 * math.sin(a), 2.2, 1.6, (0.90, 0.42, 0.58), a)
    sh.oval(x - 45, y - 36, 1.2, 1.2, (0.95, 0.80, 0.25))


def _shield(sh, lett, x, y, mirror, w):
    """Shield of the 319th Bombardment Group on its scrolls; the four fields are only hinted at."""
    cream, red = (0.88, 0.80, 0.62), (0.70, 0.18, 0.13)
    out = [(-10, -12), (0, -15), (10, -12), (11, 0), (9, 10), (0, 16), (-9, 10), (-11, 0)]
    for k, c in ((1.10, red), (1.03, cream), (0.70, INK)):
        sh.blob([(x + a * k, y + b * k) for a, b in out], c, 6)
    for a, b in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        sh.oval(x + a * 3.6, y + b * 4.2, 2.5, 2.9, red if a * b < 0 else (0.80, 0.45, 0.25))
        sh.oval(x + a * 3.6, y + b * 4.2, 1.2, 1.4, cream)
    sh.line([(x, y - 9), (x, y + 10)], 0.5, cream)
    sh.line([(x - 7.4, y), (x + 7.4, y)], 0.5, cream)
    for t, yy in (("319", y - 12.6), ("BG", y + 13.2)):
        write(lett, t, w - x if mirror else x, yy + 1.3, 2.4, INK, 0.3, squeeze=1.3, anchor="middle")


# ------------------------------------------------------------------------------------------------------
# National insignia, numbers, badge
# ------------------------------------------------------------------------------------------------------
def star(img, x0, y0, w, h):
    """Star and bar of 1943 to 1947: blue disc and border, white star and bars; R = w / 4.25."""
    r = w / 4.25
    cx, cy = x0 + w / 2, y0 + h / 2
    b = r / 8
    tg.rect(img, cx - 2 * r - b, cy - b + 0.0 - r / 4 + r * 0.309 - r / 4, cx + 2 * r + b, cy + b + r * 0.309, BLUE)
    tg.rect(img, cx - 2 * r, cy + r * 0.309 - r / 2, cx + 2 * r, cy + r * 0.309, WHITE)
    tg.circle(img, cx, cy, r + b * 0.6, BLUE)
    pts = []
    for k in range(10):
        a, q = math.pi / 2 + math.pi * k / 5, r if k % 2 == 0 else r * 0.382
        pts.append((cx + q * math.cos(a), cy + q * math.sin(a)))
    tg.polygon(img, pts, WHITE)


def _block(img, x0, y0, w, h, t, key, rgb):
    """Block numerals with cut corners, stroke t."""
    c = t * 0.75

    def poly(pts):
        tg.polygon(img, [(x0 + a, y0 + b) for a, b in pts], rgb)

    def cutrect(x, y, a, b, cc):
        return [(x + cc, y), (x + a - cc, y), (x + a, y + cc), (x + a, y + b - cc), (x + a - cc, y + b), (x + cc, y + b), (x, y + b - cc), (x, y + cc)]
    m = h / 2
    if key == "1":
        poly([(w / 2 - t / 2, t * 0.8), (w / 2 + t / 2, t * 0.8), (w / 2 + t / 2, h), (w / 2 - t * 0.1, h), (w * 0.12, h - t * 1.3), (w * 0.12, h - t * 2.2), (w / 2 - t / 2, h - t * 1.5)])
        poly([(w * 0.08, 0), (w * 0.92, 0), (w * 0.92, t * 0.85), (w * 0.08, t * 0.85)])
        return
    segs = {"8": "abcdefg", "3": "abcdg", "5": "acdfg", "9": "abcdfg", "7": "abc", "2": "abdeg"}[key]
    v = lambda x, a, b: poly([(x, a), (x + t, a), (x + t, b), (x, b)])
    if "a" in segs:
        poly([(c if key not in "7" else 0, h - t), (w - c, h - t), (w, h - t - 0), (w - 0, h - c), (w - c, h), (c, h), (0, h - c), (0, h - t)])
    if "d" in segs:
        poly([(0, t), (0, c), (c, 0), (w - c, 0), (w, c), (w, t)])
    if "g" in segs:
        poly([(t * 0.6, m - t / 2), (w - t * 0.6, m - t / 2), (w - t * 0.6, m + t / 2), (t * 0.6, m + t / 2)])
    if key == "7":
        poly([(w - t, h - t * 0.5), (w, h - t * 0.5), (w, h * 0.62), (w * 0.58, 0), (w * 0.58 - t * 1.05, 0), (w - t, h * 0.58)])
        return
    if "b" in segs:
        v(w - t, m + t * 0.35, h - t * 0.9)
    if "c" in segs:
        v(w - t, t * 0.9, m - t * 0.35)
    if "e" in segs:
        v(0, t * 0.9, m - t * 0.35)
    if "f" in segs:
        v(0, m + t * 0.35 if key != "5" else m - t / 2, h - t * 0.9)
    if key in "359":  # the open ends of the lower and upper bowls
        v(0, t * 0.9, t * 1.7)
        if key == "3":
            v(0, h - t * 1.7, h - t * 0.9)


def serial(img, x0, y0, w, h, digits):
    """Black figures on a white panel."""
    tg.rect(img, x0, y0, x0 + w, y0 + h, WHITE)
    dw, gap = w * 0.265, w * 0.05
    x = x0 + (w - 3 * dw - 2 * gap) / 2
    for d in digits:
        _block(img, x, y0 + h * 0.12, dw, h * 0.76, h * 0.135, d, INK)
        x += dw + gap


def caf_badge(img, x0, y0, w, h):
    """Winged shield with the initials and the owner's name below it; simplified."""
    sh = Sheet(img, x0, y0, w / 86.0, h)
    cx, cy = 43, 13
    for sx in (-1, 1):
        for i in range(6):  # feathers
            a = 6 + 1.0 * i
            sh.fill([(cx + sx * a, cy - 4 + 2.1 * i), (cx + sx * (31 - 3.6 * i), cy - 8 + 2.4 * i), (cx + sx * (30 - 3.6 * i), cy - 6.4 + 2.4 * i), (cx + sx * a, cy - 2.3 + 2.1 * i)], INK)
        sh.fill([(cx + sx * 4, cy - 10), (cx + sx * 9, cy - 8), (cx + sx * 8, cy + 5), (cx + sx * 4, cy + 4)], INK)
    sh.blob([(cx - 8, cy - 6), (cx, cy - 8), (cx + 8, cy - 6), (cx + 7, cy + 5), (cx, cy + 12), (cx - 7, cy + 5)], INK, 5)
    sh.blob([(cx - 6.6, cy - 4.8), (cx, cy - 6.4), (cx + 6.6, cy - 4.8), (cx + 5.8, cy + 4.4), (cx, cy + 10), (cx - 5.8, cy + 4.4)], WHITE, 5)
    write(sh, "CAF", cx, cy + 1.6, 4.6, INK, 0.36, anchor="middle")
    write(sh, "COMMEMORATIVE", cx, 34, 4.4, INK, 0.20, 0.8, 0.45, "middle", 1.2)
    write(sh, "AIR FORCE", cx, 41, 4.4, INK, 0.20, 0.8, 0.45, "middle", 1.2)


def owner(img, x0, y0, w, h):
    sh = Sheet(img, x0, y0, w / 150.0, h)
    for t, x, y, z in (("COMMEMORATIVE AIR FORCE", 75, 7, 5.6), ("ARIZONA WING", 75, 14.5, 5.6), ("MESA, AZ.", 75, 22, 5.6), ("N125AZ", 38, 30, 6.4), ("B-25J", 112, 30, 6.4)):
        write(sh, t, x, y, z, INK, 0.24, 0.85, 0.22, "middle", 1.15)


def markings():
    """Tex_Markings and the rectangles of its pictures (pixels)."""
    w, h = SIZE
    img = tg.canvas(w, h, (0.5, 0.5, 0.5, 0.0))
    nw, nh = NOSE_PX
    rects = {}
    for key, x in (("nose_R", 0), ("nose_L", nw)):
        nose_picture(img[:nh, x:x + nw], 0, 0, key == "nose_L")
        rects[key] = (x, 0, x + nw, nh)
    y = nh + 12

    def put(key, x, y, a, b, fn, *args):
        fn(img[y:y + b, x:x + a], 0, 0, a, b, *args)
        rects[key] = (x, y, x + a, y + b)
    put("star", 0, y, 1536, 800, star)
    put("one", 1560, y, 420, 600, _block, 115, "1", WHITE)
    put("eight", 2000, y, 432, 600, _block, 115, "8", WHITE)
    put("s335", 2450, y, 512, 260, serial, "335")
    put("s972", 2980, y, 512, 260, serial, "972")
    put("caf", 2450, y + 280, 860, 430, caf_badge)
    put("owner", 2450, y + 730, 860, 251 - 74, owner)
    # colour runs a little past the edges, so that the filtered border does not turn grey
    solid = img[..., 3] > 0.02
    rgb = img[..., :3]
    for _ in range(4):
        for ax, d in ((0, 1), (0, -1), (1, 1), (1, -1)):
            moved = np.roll(solid, d, ax) & ~solid
            rgb[moved] = np.roll(rgb, d, ax)[moved]
            solid |= moved
    return img, rects


if __name__ == "__main__":  # quick look: python3 art.py <file.png>
    import sys

    from PIL import Image

    a, _ = markings()
    back = np.array((0.62, 0.63, 0.64))
    out = a[..., :3] * a[..., 3:] + back * (1 - a[..., 3:])
    Image.fromarray((np.clip(out[::-1], 0, 1) * 255).astype(np.uint8)).save(sys.argv[1])
