"""Raster drawing for the MiG-29 (mig29) textures (numpy only; deterministic).

Images are float32 arrays (H, W, 4), sRGB-encoded 0..1, row 0 = bottom (v = 0). Every function
touches only the window it draws in.
"""

import math

import numpy as np

RED = (0.80, 0.07, 0.16)
WHITE = (0.94, 0.94, 0.93)
BLACK = (0.05, 0.05, 0.055)


def canvas(w, h, rgba=(0, 0, 0, 0)):
    a = np.empty((h, w, 4), np.float32)
    a[:] = rgba
    return a


def _window(img, x0, y0, x1, y1):
    h, w = img.shape[:2]
    a, b = int(max(math.floor(x0), 0)), int(min(math.ceil(x1), w))
    c, d = int(max(math.floor(y0), 0)), int(min(math.ceil(y1), h))
    if b <= a or d <= c:
        return None
    ys, xs = np.mgrid[c:d, a:b].astype(np.float32)
    return img[c:d, a:b], xs + 0.5, ys + 0.5


def _blend(img, cov, rgb, alpha=1.0):
    cov = np.clip(cov, 0, 1) * alpha
    for c in range(3):
        img[..., c] = img[..., c] * (1 - cov) + rgb[c] * cov
    img[..., 3] = np.maximum(img[..., 3], cov)


def rect(img, x0, y0, x1, y1, rgb, alpha=1.0):
    w = _window(img, x0 - 1, y0 - 1, x1 + 1, y1 + 1)
    if w:
        sub, xs, ys = w
        d = np.minimum(np.minimum(xs - x0, x1 - xs), np.minimum(ys - y0, y1 - ys))
        _blend(sub, d + 0.5, rgb, alpha)


def circle(img, cx, cy, r, rgb, alpha=1.0):
    w = _window(img, cx - r - 1, cy - r - 1, cx + r + 1, cy + r + 1)
    if w:
        sub, xs, ys = w
        _blend(sub, r - np.hypot(xs - cx, ys - cy) + 0.5, rgb, alpha)


def ring(img, cx, cy, r, width, rgb, alpha=1.0, a0=None, a1=None):
    k = r + width
    w = _window(img, cx - k - 1, cy - k - 1, cx + k + 1, cy + k + 1)
    if w:
        sub, xs, ys = w
        d = width / 2 - np.abs(np.hypot(xs - cx, ys - cy) - r) + 0.5
        if a0 is not None:
            rel = (np.degrees(np.arctan2(ys - cy, xs - cx)) - a0) % 360.0
            d = np.where(rel <= (a1 - a0), d, -1.0)
        _blend(sub, d, rgb, alpha)


def stroke(img, pts, width, rgb, alpha=1.0):
    """Round-capped polyline."""
    pad = width / 2 + 2
    w = _window(img, min(p[0] for p in pts) - pad, min(p[1] for p in pts) - pad,
                max(p[0] for p in pts) + pad, max(p[1] for p in pts) + pad)
    if not w:
        return
    sub, xs, ys = w
    dmin = np.full(xs.shape, 1e9, np.float32)
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        dx, dy = bx - ax, by - ay
        l2 = dx * dx + dy * dy
        t = np.clip(((xs - ax) * dx + (ys - ay) * dy) / l2, 0, 1) if l2 > 1e-12 else 0.0
        dmin = np.minimum(dmin, np.hypot(xs - (ax + t * dx), ys - (ay + t * dy)))
    _blend(sub, width / 2 - dmin + 0.5, rgb, alpha)


def fill(img, polygons, rgb, alpha=1.0, sub_rows=4):
    """Even-odd fill of a set of polygons by scan lines, exact coverage along each line."""
    h, w = img.shape[:2]
    edges = []
    for p in polygons:
        for (x0, y0), (x1, y1) in zip(p, p[1:] + p[:1]):
            if y0 != y1:
                edges.append((x0, y0, x1, y1) if y0 < y1 else (x1, y1, x0, y0))
    e = np.array(edges, np.float64)
    r0, r1 = int(max(math.floor(e[:, 1].min()), 0)), int(min(math.ceil(e[:, 3].max()), h))
    for row in range(r0, r1):
        cov = np.zeros(w + 1, np.float64)
        for k in range(sub_rows):
            y = row + (k + 0.5) / sub_rows
            m = e[(e[:, 1] <= y) & (e[:, 3] > y)]
            if not len(m):
                continue
            xs = np.sort(m[:, 0] + (y - m[:, 1]) * (m[:, 2] - m[:, 0]) / (m[:, 3] - m[:, 1]))
            for a, b in zip(xs[::2], xs[1::2]):
                a, b = min(max(a, 0.0), w), min(max(b, 0.0), w)
                ia, ib = int(a), int(b)
                if ia == ib:
                    cov[ia] += b - a
                else:
                    cov[ia] += ia + 1 - a
                    cov[ia + 1:ib] += 1.0
                    cov[ib] += b - ib
        _blend(img[row], (cov[:w] / sub_rows).astype(np.float32), rgb, alpha)


# --- stroke font; glyph box 1 wide x 2 high -------------------------------------------------
_O = [(0.5 + 0.4 * math.cos(math.radians(a)), 1.0 + 1.0 * math.sin(math.radians(a)))
      for a in range(0, 361, 20)]
_BOX = [(0.1, 0.3), (0.1, 1.7), (0.35, 2.0), (0.65, 2.0), (0.9, 1.7), (0.9, 0.3), (0.65, 0.0),
        (0.35, 0.0), (0.1, 0.3)]
_SIX = [(0.8, 1.9), (0.45, 2.0), (0.15, 1.5), (0.1, 0.5), (0.3, 0.05), (0.65, 0.0), (0.9, 0.35),
        (0.9, 0.8), (0.6, 1.15), (0.15, 0.9)]
GLYPHS = {
    "0": [_BOX],
    "1": [[(0.5, 2.0), (0.5, 0.0)]],
    "2": [[(0.1, 1.6), (0.3, 1.95), (0.7, 1.95), (0.9, 1.6), (0.85, 1.2), (0.1, 0.0), (0.9, 0.0)]],
    "3": [[(0.1, 1.8), (0.5, 2.0), (0.85, 1.75), (0.85, 1.3), (0.5, 1.05), (0.85, 0.8), (0.9, 0.35),
           (0.5, 0.0), (0.1, 0.2)]],
    "4": [[(0.7, 0.0), (0.7, 2.0), (0.05, 0.6), (0.95, 0.6)]],
    "5": [[(0.85, 2.0), (0.12, 2.0), (0.12, 1.15), (0.6, 1.15), (0.9, 0.9), (0.9, 0.3), (0.65, 0.0),
           (0.3, 0.0), (0.1, 0.25)]],
    "6": [_SIX],
    "7": [[(0.1, 2.0), (0.9, 2.0), (0.4, 0.0)]],
    "8": [[(0.5, 1.05), (0.15, 1.35), (0.15, 1.7), (0.5, 2.0), (0.85, 1.7), (0.85, 1.35), (0.5, 1.05),
           (0.1, 0.7), (0.1, 0.3), (0.5, 0.0), (0.9, 0.3), (0.9, 0.7), (0.5, 1.05)]],
    "9": [[(1.0 - x, 2.0 - y) for x, y in _SIX]],
    "A": [[(0.05, 0.0), (0.5, 2.0), (0.95, 0.0)], [(0.25, 0.7), (0.75, 0.7)]],
    "B": [[(0.1, 0.0), (0.1, 2.0), (0.65, 2.0), (0.85, 1.8), (0.85, 1.3), (0.6, 1.05), (0.1, 1.05)],
          [(0.6, 1.05), (0.9, 0.8), (0.9, 0.25), (0.65, 0.0), (0.1, 0.0)]],
    "C": [[(0.9, 1.7), (0.6, 2.0), (0.35, 2.0), (0.1, 1.5), (0.1, 0.5), (0.35, 0.0), (0.6, 0.0),
           (0.9, 0.3)]],
    "D": [[(0.1, 0.0), (0.1, 2.0), (0.5, 2.0), (0.85, 1.6), (0.9, 1.0), (0.85, 0.4), (0.5, 0.0),
           (0.1, 0.0)]],
    "E": [[(0.9, 2.0), (0.1, 2.0), (0.1, 0.0), (0.9, 0.0)], [(0.1, 1.05), (0.7, 1.05)]],
    "F": [[(0.9, 2.0), (0.1, 2.0), (0.1, 0.0)], [(0.1, 1.05), (0.7, 1.05)]],
    "G": [[(0.9, 1.7), (0.6, 2.0), (0.35, 2.0), (0.1, 1.5), (0.1, 0.5), (0.35, 0.0), (0.7, 0.0),
           (0.9, 0.3), (0.9, 0.9), (0.55, 0.9)]],
    "H": [[(0.1, 0.0), (0.1, 2.0)], [(0.9, 0.0), (0.9, 2.0)], [(0.1, 1.05), (0.9, 1.05)]],
    "I": [[(0.5, 0.0), (0.5, 2.0)]],
    "J": [[(0.8, 2.0), (0.8, 0.4), (0.55, 0.0), (0.3, 0.0), (0.1, 0.4)]],
    "K": [[(0.1, 0.0), (0.1, 2.0)], [(0.9, 2.0), (0.1, 0.9), (0.9, 0.0)]],
    "L": [[(0.1, 2.0), (0.1, 0.0), (0.85, 0.0)]],
    "M": [[(0.05, 0.0), (0.05, 2.0), (0.5, 0.8), (0.95, 2.0), (0.95, 0.0)]],
    "N": [[(0.1, 0.0), (0.1, 2.0), (0.9, 0.0), (0.9, 2.0)]],
    "O": [_O],
    "P": [[(0.1, 0.0), (0.1, 2.0), (0.7, 2.0), (0.9, 1.7), (0.9, 1.3), (0.7, 1.0), (0.1, 1.0)]],
    "Q": [_O, [(0.6, 0.5), (0.95, 0.0)]],
    "R": [[(0.1, 0.0), (0.1, 2.0), (0.7, 2.0), (0.9, 1.7), (0.9, 1.3), (0.7, 1.0), (0.1, 1.0)],
          [(0.5, 1.0), (0.9, 0.0)]],
    "S": [[(0.85, 1.7), (0.5, 2.0), (0.15, 1.7), (0.15, 1.3), (0.85, 0.7), (0.85, 0.3), (0.5, 0.0),
           (0.15, 0.3)]],
    "T": [[(0.0, 2.0), (1.0, 2.0)], [(0.5, 2.0), (0.5, 0.0)]],
    "U": [[(0.1, 2.0), (0.1, 0.4), (0.3, 0.0), (0.7, 0.0), (0.9, 0.4), (0.9, 2.0)]],
    "V": [[(0.05, 2.0), (0.5, 0.0), (0.95, 2.0)]],
    "W": [[(0.0, 2.0), (0.25, 0.0), (0.5, 1.3), (0.75, 0.0), (1.0, 2.0)]],
    "X": [[(0.1, 0.0), (0.9, 2.0)], [(0.1, 2.0), (0.9, 0.0)]],
    "Y": [[(0.05, 2.0), (0.5, 1.0), (0.95, 2.0)], [(0.5, 1.0), (0.5, 0.0)]],
    "Z": [[(0.1, 2.0), (0.9, 2.0), (0.1, 0.0), (0.9, 0.0)]],
    ".": [[(0.42, 0.0), (0.58, 0.0)]],
    "+": [[(0.1, 0.9), (0.9, 0.9)], [(0.5, 0.45), (0.5, 1.35)]],
    ":": [[(0.42, 0.5), (0.58, 0.5)], [(0.42, 1.4), (0.58, 1.4)]],
    "/": [[(0.1, 0.0), (0.9, 2.0)]],
    "-": [[(0.2, 1.0), (0.8, 1.0)]],
    " ": [],
}


def text(img, s, cx, cy, height, rgb, width=None, rot_deg=0.0, spacing=1.25, mirror=False, alpha=1.0):
    """Text centred at (cx, cy); glyph height in pixels; rotated counter-clockwise. mirror: drawn
    reversed along x, for a map that is seen from its other side."""
    unit = height / 2.0
    width = width or max(height * 0.13, 1.2)
    total = (len(s) - 1) * spacing * unit + unit
    c, sn = math.cos(math.radians(rot_deg)), math.sin(math.radians(rot_deg))
    for i, ch in enumerate(s):
        if ch not in GLYPHS:
            raise KeyError(f"texgen.text: no glyph for {ch!r}")
        ox = -total / 2 + i * spacing * unit
        for poly in GLYPHS[ch]:
            pts = []
            for gx, gy in poly:
                lx, ly = ox + gx * unit, (gy - 1.0) * unit
                px, py = lx * c - ly * sn, lx * sn + ly * c
                pts.append((cx - px if mirror else cx + px, cy + py))
            stroke(img, pts, width, rgb, alpha)


def chequer(img, x0, y0, x1, y1, white_at_x0):
    """Polish chequerboard: 2 x 2 fields, each edged with the other colour. The upper field at x0
    is white if white_at_x0."""
    xm, ym = (x0 + x1) / 2, (y0 + y1) / 2
    b = abs(x1 - x0) * 0.055
    for i, (xa, xb) in enumerate(((x0, xm), (xm, x1))):
        for j, (ya, yb) in enumerate(((ym, y1), (y0, ym))):
            white = ((i + j) % 2 == 0) == white_at_x0
            rect(img, xa, ya, xb, yb, RED if white else WHITE)
            ia = b if i == 0 else 0
            ib = 0 if i == 0 else b
            ja = 0 if j == 0 else b
            jb = b if j == 0 else 0
            rect(img, xa + ia, ya + ja, xb - ib, yb - jb, WHITE if white else RED)


def dial(img, x0, y0, s, scale, majors, minor_step, label=None, fmt=lambda v: str(int(v))):
    """Round dial. scale: [(value, clock_deg)] piecewise linear, clockwise from 12 o'clock."""
    cx, cy = x0 + s / 2, y0 + s / 2
    rect(img, x0, y0, x0 + s, y0 + s, (0.03, 0.03, 0.03))
    circle(img, cx, cy, s * 0.49, (0.05, 0.05, 0.055))
    ink = (0.92, 0.92, 0.90)

    def pt(v, rad):
        a = scale[-1][1]
        for (v0, a0), (v1, a1) in zip(scale, scale[1:]):
            if v <= v1 + 1e-9:
                a = a0 + (a1 - a0) * (v - v0) / (v1 - v0)
                break
        a = math.radians(a)
        return (cx + rad * math.sin(a), cy + rad * math.cos(a))

    v = scale[0][0]
    while v <= scale[-1][0] + 1e-9:
        stroke(img, [pt(v, s * 0.40), pt(v, s * 0.45)], s * 0.008, ink)
        v += minor_step
    for mv in majors:
        stroke(img, [pt(mv, s * 0.36), pt(mv, s * 0.455)], s * 0.018, ink)
        text(img, fmt(mv), *pt(mv, s * 0.275), s * 0.085, ink, width=s * 0.012)
    if label:
        text(img, label, cx, cy - s * 0.17, s * 0.05, ink, width=s * 0.008)
