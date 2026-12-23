"""The painted markings of 72.114 "M", drawn here from scratch as vector shapes (pzl_los).

Order of the squares, forms of the letters and figures after the decal sheet of the kit and the book plan; no outline is
traced and no pixel of a picture is used. The PZL badge is a simplified drawing. numpy only; row 0 of an image is the bottom.
"""

import math

from lib import texgen as tg

SIZE = (2048, 1024)
RED, WHITE, BLACK = (0.70, 0.085, 0.095), (0.90, 0.895, 0.86), (0.045, 0.045, 0.045)


def _clear(img, r, rgb):
    """Transparent ground in the colour of the picture, so that no fringe shows in the smaller mip levels."""
    x0, y0, x1, y1 = r
    img[y0:y1, x0:x1, :3] = rgb


def _square(img, r, white_edge):
    """Chequer of 2 x 2 fields: the border has the colour opposite to the field it touches; a white line may go round it."""
    x0, y0, x1, y1 = r
    s = x1 - x0
    m = round(s * (0.022 if white_edge else 0.0))
    img[y0:y1, x0:x1, :] = (*WHITE, 1.0)
    b = round(s * 0.042) + m
    c = s // 2
    for i in range(2):  # 0 left, 1 right
        for j in range(2):  # 0 bottom, 1 top
            red = i != j  # red stands top left and bottom right
            xa, xb = (x0 + m, x0 + c) if i == 0 else (x0 + c, x1 - m)
            ya, yb = (y0 + m, y0 + c) if j == 0 else (y0 + c, y1 - m)
            img[ya:yb, xa:xb, :3] = WHITE if red else RED
            xa, xb = (x0 + b, x0 + c) if i == 0 else (x0 + c, x1 - b)
            ya, yb = (y0 + b, y0 + c) if j == 0 else (y0 + c, y1 - b)
            img[ya:yb, xa:xb, :3] = RED if red else WHITE


class Pen:
    """Glyph space: x to the right in heights, y from 0 (line) to 1 (top)."""

    def __init__(self, img, x, y, h, rgb):
        self.img, self.x, self.y, self.h, self.rgb = img, x, y, h, rgb

    def fill(self, pts):
        tg.polygon(self.img, [(self.x + a * self.h, self.y + b * self.h) for a, b in pts], self.rgb)

    def bar(self, a, b, w):
        dx, dy = b[0] - a[0], b[1] - a[1]
        n = math.hypot(dx, dy)
        q = (-dy / n * w / 2, dx / n * w / 2)
        self.fill([(a[0] + q[0], a[1] + q[1]), (b[0] + q[0], b[1] + q[1]), (b[0] - q[0], b[1] - q[1]), (a[0] - q[0], a[1] - q[1])])

    def dot(self, c, r):
        self.fill([(c[0] + r * math.cos(k * math.pi / 14), c[1] + r * math.sin(k * math.pi / 14)) for k in range(28)])

    def curve(self, pts):
        """Swelling stroke through (x, y, width)."""
        out = []
        for i in range(len(pts) - 1):
            p = [pts[max(i - 1, 0)], pts[i], pts[i + 1], pts[min(i + 2, len(pts) - 1)]]
            for k in range(9):
                t = k / 9
                out.append([0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (-a + 3 * b - 3 * c + d) * t ** 3) for a, b, c, d in zip(*p)])
        out.append(list(pts[-1]))
        left, right = [], []
        for i, (x, y, w) in enumerate(out):
            a, b = out[max(i - 1, 0)], out[min(i + 1, len(out) - 1)]
            dx, dy = b[0] - a[0], b[1] - a[1]
            n = math.hypot(dx, dy) or 1.0
            left.append((x - dy / n * w / 2, y + dx / n * w / 2))
            right.append((x + dy / n * w / 2, y - dx / n * w / 2))
        self.fill(left + right[::-1])


def _digit(p, ch):
    """Book figures with thick and thin strokes; returns the width in heights."""
    if ch == "7":
        p.curve([(0.05, 0.74, 0.03), (0.09, 0.90, 0.07), (0.20, 0.93, 0.13), (0.38, 0.88, 0.12), (0.52, 0.97, 0.03)])
        p.curve([(0.52, 0.96, 0.03), (0.37, 0.62, 0.05), (0.27, 0.32, 0.12), (0.25, 0.00, 0.17)])
        p.dot((0.10, 0.80), 0.055)
        return 0.60
    if ch == "2":
        p.dot((0.14, 0.72), 0.075)
        p.curve([(0.08, 0.72, 0.04), (0.14, 0.92, 0.05), (0.30, 0.975, 0.05), (0.45, 0.86, 0.11), (0.46, 0.68, 0.15), (0.33, 0.44, 0.08), (0.07, 0.07, 0.04)])
        p.curve([(0.06, 0.05, 0.05), (0.20, 0.09, 0.14), (0.36, 0.05, 0.13), (0.50, 0.12, 0.05), (0.53, 0.25, 0.03)])
        return 0.62
    if ch == "1":
        p.bar((0.22, 0.02), (0.22, 1.0), 0.145)
        p.bar((0.05, 0.02), (0.39, 0.02), 0.04)
        p.fill([(0.05, 0.86), (0.05, 0.83), (0.17, 0.85), (0.17, 1.0)])
        return 0.45
    if ch == "4":
        p.bar((0.40, 0.02), (0.40, 1.0), 0.135)
        p.bar((0.40, 0.975), (0.04, 0.29), 0.045)
        p.bar((0.02, 0.27), (0.56, 0.27), 0.05)
        p.bar((0.26, 0.02), (0.54, 0.02), 0.04)
        return 0.62
    p.dot((0.12, 0.065), 0.075)
    return 0.26


def _serial(img, r):
    x0, y0, x1, y1 = r
    _clear(img, r, BLACK)
    h = (y1 - y0) * 0.92
    widths = {"7": 0.60, "2": 0.62, ".": 0.26, "1": 0.45, "4": 0.62}
    gap = 0.05
    total = sum(widths[c] + gap for c in "72.114") - gap
    k = min(h, (x1 - x0) * 0.98 / total)
    x = x0 + ((x1 - x0) - total * k) / 2
    for ch in "72.114":
        x += (_digit(Pen(img, x, y0 + (y1 - y0 - k) / 2, k, BLACK), ch) + gap) * k


def _letter(img, r):
    x0, y0, x1, y1 = r
    _clear(img, r, WHITE)
    p = Pen(img, x0, y0 + 3, y1 - y0 - 6, WHITE)
    w, t = (x1 - x0) / (y1 - y0 - 6), 0.125
    a, b = 0.02, w - 0.02
    p.fill([(a, 0), (a + t, 0), (a + t, 1), (a, 1)])
    p.fill([(b - t, 0), (b, 0), (b, 1), (b - t, 1)])
    m = (a + b) / 2
    p.fill([(a, 1), (a + t * 1.05, 1), (m + 0.045, 0.30), (m - 0.045, 0.30)])
    p.fill([(b - t * 1.05, 1), (b, 1), (m + 0.045, 0.30), (m - 0.045, 0.30)])


def _name(img, r):
    """Narrow block letters ŁOŚ."""
    x0, y0, x1, y1 = r
    _clear(img, r, BLACK)
    h = (y1 - y0) * 0.74
    y, t = y0 + 4, 0.15
    w = (x1 - x0) / h
    p = Pen(img, x0, y, h, BLACK)
    a = 0.10
    p.bar((a + t / 2, 0), (a + t / 2, 1), t)
    p.bar((a, t / 2), (a + 0.52, t / 2), t)
    p.bar((a - 0.08, 0.42), (a + 0.36, 0.64), 0.10)
    c = w / 2
    p.curve([(c - 0.20, 0.5, t), (c - 0.19, 0.80, t), (c, 0.925, t), (c + 0.19, 0.80, t), (c + 0.20, 0.5, t), (c + 0.19, 0.20, t), (c, 0.075, t), (c - 0.19, 0.20, t), (c - 0.20, 0.5, t)])
    s = w - 0.36
    p.curve([(s + 0.20, 0.76, t), (s + 0.13, 0.90, t), (s - 0.05, 0.925, t), (s - 0.20, 0.80, t), (s - 0.12, 0.60, t), (s + 0.12, 0.42, t), (s + 0.20, 0.22, t), (s + 0.05, 0.075, t), (s - 0.13, 0.10, t), (s - 0.21, 0.25, t)])
    p.bar((s + 0.00, 1.08), (s + 0.14, 1.30), 0.10)


def _badge(img, r):
    """Mark of the works: a rising bird in a ring of teeth [simplified]."""
    x0, y0, x1, y1 = r
    _clear(img, r, BLACK)
    c, s = ((x0 + x1) / 2, (y0 + y1) / 2), x1 - x0
    q = lambda a, b: (c[0] + a * s, c[1] + b * s)
    n = 28
    for k in range(n):
        a = 2 * math.pi * k / n
        tg.stroke(img, [q(0.40 * math.cos(a), 0.40 * math.sin(a)), q(0.46 * math.cos(a), 0.46 * math.sin(a))], s * 0.040, BLACK)
    tg.ring(img, *c, s * 0.385, s * 0.045, BLACK)
    wing = [(-0.04, -0.27), (0.03, -0.12), (0.14, 0.02), (0.18, 0.20), (0.14, 0.33), (0.10, 0.16), (0.02, 0.06), (-0.02, 0.18), (-0.10, 0.34), (-0.10, 0.14), (-0.13, -0.02), (-0.08, -0.12)]
    tg.polygon(img, [q(*v) for v in wing], BLACK)


def markings():
    img = tg.canvas(*SIZE)
    r = {"square_wing": (8, 8, 728, 728), "square_tail": (744, 8, 1128, 392), "serial": (744, 408, 1768, 632), "letter": (1144, 8, 1384, 353),
         "name": (744, 648, 1284, 905), "badge": (1400, 8, 1656, 264)}
    _square(img, r["square_wing"], False)
    _square(img, r["square_tail"], True)
    _serial(img, r["serial"])
    _letter(img, r["letter"])
    _name(img, r["name"])
    _badge(img, r["badge"])
    return img, r
