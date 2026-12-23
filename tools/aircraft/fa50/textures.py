"""Textures of fa50: generated, written as PNG to out/textures/, embedded by export.py.

Three planar paint maps in metres (geom.uv_top / uv_side), drawn from the traced outlines in
paint_outlines.py and the panel lines measured on the same drawings, and one atlas for the cockpit
displays. Image row 0 is the bottom of the picture (v = 0).
"""

import math

import geom as G
import numpy as np
import paint_outlines as PO
from lib import relief as rl
from lib import texgen as tg

# FS 595 colours of the kit's colour table, sRGB; contrast between the two greys as on the photograph
# of 5001 (photo_c00), where it is weaker than in the kit's drawing
FS36320 = (0.580, 0.620, 0.658)  # O Dark Ghost Gray: patches
FS36375 = (0.655, 0.695, 0.722)  # P Light Ghost Gray: everything else
RADOME = (0.545, 0.570, 0.595)  # [photo_c00: barely darker than the nose; the kit prints it dark]
FALSE_CANOPY = (0.330, 0.345, 0.370)
BARE_METAL = (0.700, 0.675, 0.645)
LINE = (0.26, 0.29, 0.31)
YELLOW = (0.74, 0.77, 0.64)  # unlit formation strips [photo_c00]

CUT = (1.0, 1.0, 1.0)  # full depth in the relief maps (lib/relief.py)
WAVE = 1.0  # unevenness of the skin (lib/relief.py)
ROUGH, METAL = 0.62, 0.0  # of the paint, as in build.py

S0, S1 = G.MAP_S
X0, X1 = G.MAP_X
Z0, Z1 = G.MAP_Z


class Map:
    """Drawing in metres on one map (or one half of the side map)."""

    def __init__(self, img, relief, ax, sx, ay, sy):
        self.img, self.relief, self.ax, self.sx, self.ay, self.sy = img, relief, ax, sx, ay, sy

    def p(self, s, y):
        return ((s - self.ax) * self.sx, (y - self.ay[0]) * self.sy + self.ay[1])

    def fill(self, polys, rgb, a=1.0):
        tg.fill(self.img, [[self.p(*q) for q in p] for p in polys], rgb, a)

    def rect(self, s0, y0, s1, y1, rgb, a=1.0):
        (xa, ya), (xb, yb) = self.p(s0, y0), self.p(s1, y1)
        tg.rect(self.img, xa, ya, xb, yb, rgb, a)

    def line(self, pts, a=0.55, w=0.006, cut=True):
        """A joint; cut=False: only painted."""
        px, width = [self.p(*q) for q in pts], max(w * self.sx, 1.1)
        tg.stroke(self.img, px, width, LINE, a)
        if cut:
            tg.stroke(self.relief.joint, px, max(width, 2.0), CUT, min(a + 0.25, 1.0))

    def box(self, s0, y0, s1, y1, r=0.04, a=0.45):
        pts = []
        for cx, cy, a0 in ((s1 - r, y1 - r, 0), (s0 + r, y1 - r, 90), (s0 + r, y0 + r, 180), (s1 - r, y0 + r, 270)):
            for k in range(5):
                t = math.radians(a0 + 22.5 * k)
                pts.append((cx + r * math.cos(t), cy + r * math.sin(t)))
        self.line(pts + pts[:1], a, 0.005)

    def ring(self, s, y, r, a=0.5):
        width = max(0.005 * self.sx, 1.0)
        tg.ring(self.img, *self.p(s, y), r * self.sx, width, LINE, a)
        tg.ring(self.relief.joint, *self.p(s, y), r * self.sx, max(width, 2.0), CUT, a + 0.25)

    def disc(self, s, y, r, rgb, a=1.0):
        tg.circle(self.img, *self.p(s, y), r * self.sx, rgb, a)

    def text(self, t, s, y, h, rgb, rot=0.0, w=None, mirror=False, a=1.0, spacing=1.25):
        tg.text(self.img, t, *self.p(s, y), h * self.sy, rgb, None if w is None else w * self.sx, rot,
                spacing, mirror, a)

    def louvre(self, s0, y0, s1, y1, nx, ny, a=0.85):
        for i in range(nx):
            for j in range(ny):
                w, h = (s1 - s0) / nx, (y1 - y0) / ny
                slot = (s0 + (i + 0.12) * w, y0 + (j + 0.12) * h, s0 + (i + 0.88) * w, y0 + (j + 0.88) * h)
                self.rect(*slot, (0.07, 0.07, 0.08), a)
                tg.rect(self.relief.louvre, *self.p(*slot[:2]), *self.p(*slot[2:]), CUT)


def weather(img, seed):
    """Slight tone changes and streaks along the airflow, so that the large grey areas do not look
    like plastic. No specific stains are claimed."""
    rng = np.random.default_rng(seed)
    h, w = img.shape[:2]
    rows = np.zeros(h, np.float32)
    for k in range(3, 90):
        rows += rng.normal(0, 1.0 / k ** 0.7) * np.sin(2 * math.pi * k * np.arange(h) / h + rng.uniform(0, 6.28))
    cols = np.zeros(w, np.float32)
    for k in range(2, 14):
        cols += rng.normal(0, 1.0 / k) * np.sin(2 * math.pi * k * np.arange(w) / w + rng.uniform(0, 6.28))
    f = rows[:, None] / np.abs(rows).max() * 0.5 + cols[None, :] / np.abs(cols).max() * 0.5
    img[..., :3] = np.clip(img[..., :3] * (1 + 0.022 * f[..., None]), 0, 1)


def new_map(w, h):
    img = tg.canvas(w, h, (*FS36375, 1.0))
    return img, Map(img, rl.Relief(w, h), S0, w / (S1 - S0), (X0, 0.0), h / (X1 - X0))


def finish(img, relief, seed, height_m):
    """Colour, normal and roughness/metalness map of one paint map that shows height_m metres upwards."""
    h, w = img.shape[:2]
    normal, orm = rl.finish(img, relief, (S1 - S0) / w, height_m / h, seed, ROUGH, METAL, wave=WAVE)
    return img, normal, orm


def wing_lines(m, sg, upper):
    """Panel lines of one wing [top and bottom views]."""
    def y(v):
        return sg * v
    m.line([(6.94, y(1.27)), (8.985, y(4.53))], 0.7, 0.010)
    m.line([(6.73, y(1.30)), (8.78, y(4.53))], 0.4)
    m.line([(8.67, y(0.93)), (9.33, y(4.53))], 0.6)  # rear spar cover
    m.line([(6.44, y(1.32)), (9.59, y(1.32))], 0.45)
    m.line([(6.40, y(1.36)), (8.66, y(4.55))], 0.35)
    for x in (1.95, 2.60, 3.25, 3.90):
        a, b = G.wing_le(x), 6.91 + (x - 1.27) * 0.635
        m.line([(lerp(a, b, 0.62), y(x + 0.06)), (b, y(x))], 0.35)
    if upper:
        for s, x, r in ((7.45, 1.61, 0.05), (8.31, 1.40, 0.06), (8.51, 1.40, 0.05), (8.24, 2.27, 0.055)):
            m.ring(s, y(x), r)
        for s, x in ((7.65, 1.51), (8.10, 1.53)):
            m.box(s - 0.09, min(y(x - 0.13), y(x + 0.13)), s + 0.09, max(y(x - 0.13), y(x + 0.13)), 0.07)
        m.text("NO STEP", 9.12, y(1.95), 0.045, LINE, 78 * sg if sg < 0 else 102, a=0.8)
    else:
        for x in (2.05, 3.05):
            m.box(8.10, min(y(x - 0.05), y(x + 0.05)), 8.22, max(y(x - 0.05), y(x + 0.05)), 0.02)
            m.disc(8.16, y(x), 0.022, (0.12, 0.12, 0.12))
            for ds in (-0.18, 0.40):
                m.disc(8.10 + ds, y(x + 0.15), 0.012, (0.15, 0.15, 0.15))
        m.box(8.32, min(y(1.98), y(2.12)), 8.48, max(y(1.98), y(2.12)), 0.05)


def lerp(a, b, t):
    return a + (b - a) * t


def stab_lines(m, sg):
    m.line([(10.98, sg * 0.97), (12.60, sg * 2.60)], 0.4)
    m.line([(12.93, sg * 0.97), (12.90, sg * 2.50)], 0.4)


BARE_PANEL = [(10.52, 0.50), (11.05, 0.55), (12.02, 0.50), (12.02, 0.84), (11.45, 0.925), (10.52, 0.925)]


def top_map():
    img, m = new_map(3072, 2304)
    m.fill(PO.TOP, FS36320)
    m.rect(S0, -0.6, 0.885, 0.6, RADOME)
    # glare shield in front of the windscreen and under it
    m.fill([[(2.22, 0.0), (2.5, 0.24), (2.95, 0.38), (2.95, -0.38), (2.5, -0.24)]], (0.09, 0.09, 0.10))
    for s in (0.885, 1.74, 2.05):
        m.line([(s, -0.6), (s, 0.6)], 0.7)
    for sg in (1, -1):
        wing_lines(m, sg, True)
        stab_lines(m, sg)
        m.line([(3.40, sg * 0.53), (4.12, sg * 0.58), (5.0, sg * 0.95), (5.92, sg * 1.22), (6.90, sg * 1.27)], 0.35)
        m.line([(5.40, sg * 0.57), (5.40, sg * 1.12)], 0.4)
        m.line([(5.97, sg * 0.56), (5.97, sg * 1.25)], 0.4)
        m.line([(6.47, sg * 0.50), (6.47, sg * 1.30)], 0.55)
        m.line([(5.40, sg * 0.87), (5.97, sg * 0.95), (6.47, sg * 0.95)], 0.35)
        m.line([(4.0, sg * 0.50), (5.97, sg * 0.50), (7.0, sg * 0.50)], 0.35)
        m.line([(5.9, sg * 0.42), (6.50, sg * 0.32), (7.60, sg * 0.24), (9.0, sg * 0.14), (12.2, sg * 0.13)], 0.55)
        # louvre and vent beside the spine
        m.louvre(5.64, min(sg * 0.60, sg * 0.79), 5.93, max(sg * 0.60, sg * 0.79), 5, 3)
        # access panels over the centre fuselage
        for s0, s1 in ((7.18, 7.42), (7.52, 7.85), (7.95, 8.29), (8.39, 8.60)):
            m.box(s0, min(sg * 0.50, sg * 0.87), s1, max(sg * 0.50, sg * 0.87))
        for s0, s1 in ((7.08, 7.42), (7.51, 7.85), (7.95, 8.29), (8.38, 8.60)):
            m.box(s0, min(sg * 0.27, sg * 0.46), s1, max(sg * 0.27, sg * 0.46))
        for s0, s1, a, b in ((8.72, 9.03, 0.27, 0.47), (9.16, 9.38, 0.17, 0.47), (9.50, 9.71, 0.14, 0.46),
                             (10.08, 10.45, 0.25, 0.40), (10.70, 10.94, 0.18, 0.36), (11.18, 11.45, 0.21, 0.39)):
            m.box(s0, min(sg * a, sg * b), s1, max(sg * a, sg * b), 0.03)
        for s in (7.03, 8.67, 9.44, 9.77, 11.10):
            m.line([(s, sg * 0.12), (s, sg * (0.92 if s < 9.5 else 0.50))], 0.5)
        m.line([(8.67, sg * 0.65), (9.44, sg * 0.65)], 0.35)
        m.line([(9.44, sg * 0.50), (10.52, sg * 0.50), (12.2, sg * 0.42)], 0.4)
        m.line([(10.52, sg * 0.50), (10.52, sg * 0.93)], 0.45)
        m.rect(10.63, min(sg * 0.385, sg * 0.445), 11.0, max(sg * 0.385, sg * 0.445), (0.06, 0.06, 0.06))
        m.rect(10.65, min(sg * 0.405, sg * 0.440), 10.98, max(sg * 0.405, sg * 0.440), YELLOW)
        m.ring(11.87, sg * 0.30, 0.075)
        m.disc(11.87, sg * 0.30, 0.035, (0.5, 0.5, 0.5))
        m.text("DANGER", 6.16, sg * 0.66, 0.035, LINE, 90, a=0.8)
        m.text("NO STEP", 12.92, sg * 0.75, 0.035, LINE, 90, a=0.8)
    # heat exchanger outlets and the bare metal panel on the right-hand side
    m.fill([BARE_PANEL], BARE_METAL)
    tg.fill(m.relief.metal, [[m.p(*q) for q in BARE_PANEL]], CUT)
    for s in (10.95, 11.17, 11.44, 11.77):
        m.line([(s, 0.51), (s, 0.92)], 0.5)
    for s, x, r in ((10.02, 0.715, 0.155), (10.75, 0.765, 0.135)):
        m.disc(s, x, r, (0.25, 0.24, 0.23))
        for k in range(-5, 6):
            t = k / 6
            hw = r * math.sqrt(1 - t * t)
            m.line([(s + t * r, x - hw), (s + t * r, x + hw)], 0.8, 0.008)
    m.rect(6.16, 1.0, 6.31, 1.20, (0.80, 0.80, 0.78))
    m.ring(6.72, 0.0, 0.115)
    for sg in (1, -1):
        a, b = sorted((sg * 3.24, sg * 3.55))
        (xa, ya), (xb, yb) = m.p(8.565, a), m.p(8.875, b)
        # white field forward and to the left when seen with the nose up
        tg.chequer(img, xa, ya, xb, yb, False)
    weather(img, 5)
    return finish(img, m.relief, 50, X1 - X0)


def bottom_map():
    img, m = new_map(2048, 1536)
    m.rect(S0, -0.6, 0.885, 0.6, RADOME)
    # false canopy [bottom view 2.28..5.93 m, half width 0.47]
    oval = [(2.28, 0.0), (2.36, 0.16), (2.55, 0.29), (2.85, 0.39), (3.25, 0.455), (3.8, 0.475), (4.6, 0.455), (5.3, 0.40),
            (5.86, 0.33), (5.92, 0.22)]
    m.fill([oval + [(s, -x) for s, x in reversed(oval)]], FALSE_CANOPY)
    for s in (0.885, 1.74, 2.41, 3.42, 4.15, 4.92):
        m.line([(s, -0.62), (s, 0.62)], 0.6)
    for sg in (1, -1):
        wing_lines(m, sg, False)
        stab_lines(m, sg)
        m.line([(5.2, sg * 0.50), (6.5, sg * 0.56), (7.2, sg * 0.62), (8.8, sg * 0.88), (9.6, sg * 0.80), (12.2, sg * 0.40)], 0.4)
        m.line([(6.52, 0.0), (6.52, sg * 1.30)], 0.5)
        m.line([(8.46, 0.0), (8.46, sg * 0.9)], 0.5)
        m.line([(9.13, 0.0), (9.13, sg * 0.9)], 0.45)
        m.line([(9.62, 0.0), (9.62, sg * 0.9)], 0.5)
        m.line([(10.6, 0.0), (10.6, sg * 0.75)], 0.4)
        m.louvre(10.92, min(sg * 0.68, sg * 0.86), 11.08, max(sg * 0.68, sg * 0.86), 4, 3)
        m.rect(9.30, min(sg * 0.23, sg * 0.36), 9.47, max(sg * 0.23, sg * 0.36), (0.12, 0.12, 0.12))
        m.box(9.27, min(sg * 0.17, sg * 0.42), 9.50, max(sg * 0.17, sg * 0.42), 0.02)
        for s, x in ((8.98, 0.27), (8.98, 0.48), (9.58, 0.30), (9.95, 0.36), (10.3, 0.36), (10.82, 0.28)):
            m.box(s - 0.06, min(sg * (x - 0.07), sg * (x + 0.07)), s + 0.06, max(sg * (x - 0.07), sg * (x + 0.07)), 0.03)
        m.louvre(7.96, min(sg * 0.33, sg * 0.45), 8.12, max(sg * 0.33, sg * 0.45), 4, 2, 0.6)
        a, b = sorted((sg * 3.20, sg * 3.51))
        (xa, ya), (xb, yb) = m.p(8.51, a), m.p(8.82, b)
        tg.chequer(img, xa, ya, xb, yb, True)
    m.line([(0.9, 0.0), (6.5, 0.0)], 0.3)
    weather(img, 11)
    return finish(img, m.relief, 60, X1 - X0)


def side_half(img, relief, right, w, h):
    """One side of the aircraft; `right` is drawn so that its lettering reads from outside."""
    m = Map(img, relief, S0, w / (S1 - S0), (Z0, h / 2 if right else 0.0), (h / 2) / (Z1 - Z0))
    m.fill(PO.SIDE, FS36320)
    m.rect(S0, Z0, 0.893, 0.0, RADOME)
    # longitudinal joints and frames [side view]
    m.line([(0.893, -0.63), (4.90, -0.64)], 0.5)
    m.line([(1.74, -0.15), (3.40, -0.154), (4.0, -0.155)], 0.35)
    for s, a, b in ((0.895, -0.86, -0.28), (1.74, -0.90, -0.05), (2.385, -0.92, 0.10), (3.42, -0.92, 0.10), (4.15, -0.92, -0.17),
                    (5.80, -0.85, -0.17), (6.00, -0.85, -0.17), (6.50, -0.84, 0.88), (7.04, -0.52, 0.84),
                    (7.95, 0.55, 0.72), (8.70, -0.80, 0.70), (9.465, -0.82, 0.60), (9.79, -0.82, 0.90), (10.54, -0.80, 0.98),
                    (11.12, -0.72, 0.53), (11.57, -0.20, 0.50), (12.22, -0.48, 0.48)):
        m.line([(s, a), (s, b)], 0.55)
    m.line([(6.02, 0.55), (7.3, 0.56), (9.0, 0.555), (11.2, 0.545), (12.2, 0.46)], 0.5)
    m.line([(6.50, 0.17), (8.6, 0.145), (12.2, 0.135)], 0.4)
    m.line([(8.7, -0.23), (12.2, -0.26)], 0.4)
    m.line([(5.80, -0.55), (6.6, -0.51), (8.70, -0.50)], 0.5)
    for s0, s1, z0, z1 in ((7.08, 7.42, 0.45, 0.58), (7.53, 7.87, 0.44, 0.57), (7.97, 8.31, 0.44, 0.56), (8.41, 8.62, 0.44, 0.55),
                           (7.20, 7.43, 0.20, 0.41), (7.51, 7.86, 0.20, 0.41), (7.96, 8.31, 0.20, 0.40), (8.41, 8.62, 0.20, 0.40),
                           (8.75, 9.05, 0.42, 0.54), (9.19, 9.40, 0.42, 0.53), (9.52, 9.73, 0.43, 0.53),
                           (9.86, 10.48, 0.44, 0.50), (11.21, 11.47, 0.43, 0.53), (11.20, 11.40, 0.11, 0.15)):
        m.box(s0, z0, s1, z1, 0.025, 0.4)
    # fin [side view]: leading edge strip, spar line, tip and rudder joints
    def fz(z):
        return G.FIN_LE[0] + (z - G.FIN_LE[1]) * G.FIN_LE[2]
    m.line([(fz(0.97) + 0.10, 0.97), (fz(3.10) + 0.10, 3.10)], 0.5)
    m.line([(10.10, 0.972), (12.7, 0.972)], 0.6)
    m.line([(12.15, 2.93), (13.14, 2.93)], 0.55)
    m.line([(12.98, 2.93), (12.98, 3.12)], 0.6)
    m.line([(12.72, 2.93), (11.94, 0.98)], 0.6)
    for z in (1.35, 1.85, 2.35, 2.75):
        m.line([(fz(z) + 0.10, z), (11.94 + (z - 0.98) * 0.40, z - 0.16)], 0.3)
    m.line([(12.00, 1.86), (12.33, 2.70), (12.52, 2.70)], 0.45)
    # vents, ports, small markings
    m.louvre(6.60, 0.14, 6.85, 0.31, 6, 5)
    m.louvre(10.37, -0.10, 10.47, 0.01, 4, 1, 0.95)
    m.rect(5.99, -0.72, 6.33, -0.47, (0.13, 0.14, 0.15), 0.9)
    m.rect(6.02, -0.69, 6.30, -0.50, FS36375, 0.9)
    m.disc(1.85, -0.38, 0.018, (0.05, 0.05, 0.05))
    m.rect(9.23, -0.86, 9.40, -0.79, (0.1, 0.1, 0.1))
    m.rect(2.40, -0.44, 2.68, -0.32, (0.06, 0.06, 0.06))
    m.box(2.38, -0.46, 2.70, -0.30, 0.01)
    m.rect(10.68, 0.40, 11.05, 0.46, (0.06, 0.06, 0.06))
    m.rect(10.69, 0.42, 11.04, 0.45, YELLOW)
    m.ring(11.90, 0.42, 0.075)
    m.disc(11.90, 0.42, 0.030, (0.75, 0.75, 0.75))
    m.ring(11.90, -0.05, 0.085)
    for s, z in ((2.05, -0.36), (2.06, -0.50), (3.02, -0.42), (9.98, -0.68), (10.37, -0.64), (10.95, -0.60)):
        m.box(s - 0.07, z - 0.04, s + 0.07, z + 0.05, 0.02)
    # lettering
    k = dict(mirror=right)
    dk = (0.20, 0.22, 0.24)
    m.text("RESCUE", 2.58, -0.54, 0.075, dk, -20 if right else 20, a=0.9, **k)
    m.line([(2.86, -0.42), (2.93, -0.42), (2.90, -0.34), (3.04, -0.42), (2.92, -0.52), (2.93, -0.46), (2.86, -0.46)], 0.7, 0.008, cut=False)
    m.rect(3.06, -0.575, 3.70, -0.46, (0.12, 0.12, 0.13), 0.85)
    for z in (-0.29, -0.33, -0.37, -0.41):
        m.text("FA-50GF KAI POLISH AF", 3.32, z, 0.022, dk, a=0.85, **k)
    for z in (-0.27, -0.30, -0.33):
        m.text("WARNING CANOPY JETTISON", 4.08, z, 0.020, dk, a=0.85, **k)
    for s, z in ((4.26, 0.02), (6.19, 0.26)):
        m.fill([[(s - 0.11, z + 0.05), (s + 0.11, z + 0.05), (s, z - 0.08)]], (0.24, 0.20, 0.20), 0.9)
        m.text("DANGER", s, z + 0.075, 0.025, dk, a=0.9, **k)
    m.fill([[(5.09, -0.30), (5.40, -0.50), (5.40, -0.54), (5.09, -0.72), (5.09, -0.62), (5.28, -0.52), (5.09, -0.40)]],
           (0.17, 0.17, 0.19), 0.9)
    m.text("INTAKE", 5.22, -0.44, 0.045, FS36375, 33 if right else -33, a=0.95, **k)
    m.text("JET", 5.20, -0.60, 0.045, FS36375, -33 if right else 33, a=0.95, **k)
    m.text("ARMAMENT", 6.16, -0.535, 0.028, dk, a=0.9, **k)
    m.text("NO STEP", 7.02, 0.60, 0.022, dk, a=0.8, **k)
    # serial and chequerboard on the fin [side view]
    m.text("5001", 11.35, 1.208, 0.215, tg.BLACK, w=0.032, mirror=right, spacing=1.62)
    (xa, ya), (xb, yb) = m.p(11.54, 1.812), m.p(11.85, 2.118)
    tg.chequer(img, xa, ya, xb, yb, not right)


def side_map():
    w, h = 3072, 2048
    img, relief = tg.canvas(w, h, (*FS36375, 1.0)), rl.Relief(w, h)
    for right in (False, True):
        # drawn on a full picture of its own: nothing of one side may reach into the other
        rows = slice(h // 2, h) if right else slice(0, h // 2)
        full, cuts = tg.canvas(w, h, (*FS36375, 1.0)), rl.Relief(w, h)
        side_half(full, cuts, right, w, h)
        img[rows] = full[rows]
        for name in ("joint", "louvre", "metal"):
            getattr(relief, name)[rows] = getattr(cuts, name)[rows]
    weather(img, 17)
    return finish(img, relief, 70, 2 * (Z1 - Z0))


def displays():
    """Cockpit atlas: display bezels' key legends, the unlit pages shown before the application
    draws live pages over them, switch panels, standby dials. Page content follows no manual."""
    import cockpit as C

    w, h = 2048, 1024
    img = tg.canvas(w, h, (0.02, 0.02, 0.022, 1.0))
    r = {}
    green, cyan, amber = (0.25, 0.85, 0.35), (0.35, 0.80, 0.90), (0.95, 0.70, 0.15)

    def slot(key, x0, y0, ww, hh):
        r[key] = (x0 / w, y0 / h, (x0 + ww) / w, (y0 + hh) / h)
        return x0, y0

    x, y = slot("mfd_flight", 0, 512, 512, 512)
    tg.rect(img, x, y + 230, x + 512, y + 512, (0.05, 0.22, 0.42))
    tg.rect(img, x, y, x + 512, y + 230, (0.28, 0.18, 0.08))
    tg.stroke(img, [(x, y + 230), (x + 512, y + 230)], 3, tg.WHITE)
    for k in (-2, -1, 1, 2):
        tg.stroke(img, [(x + 206, y + 230 + 45 * k), (x + 306, y + 230 + 45 * k)], 2, tg.WHITE)
    tg.stroke(img, [(x + 170, y + 230), (x + 225, y + 230), (x + 256, y + 205), (x + 287, y + 230), (x + 342, y + 230)], 5, amber)
    tg.ring(img, x + 256, y + 30, 120, 3, tg.WHITE, a0=20, a1=160)
    x, y = slot("mfd_engine", 512, 512, 512, 512)
    for i, t in enumerate(("RPM", "EGT", "FUEL FLOW", "OIL")):
        cx, cy = x + 140 + 235 * (i % 2), y + 370 - 230 * (i // 2)
        tg.ring(img, cx, cy, 82, 4, green, a0=-40, a1=220)
        tg.text(img, t, cx, cy - 40, 20, tg.WHITE)
    x, y = slot("icp", 1024, 768, 512, 256)
    tg.rect(img, x + 20, y + 170, x + 492, y + 240, (0.03, 0.10, 0.05))
    tg.text(img, "UHF 305 00  STPT 1", x + 256, y + 205, 22, green)
    for i in range(10):
        cx, cy = x + 60 + 98 * (i % 5), y + 115 - 70 * (i // 5)
        tg.rect(img, cx - 34, cy - 24, cx + 34, cy + 24, (0.15, 0.16, 0.17))
        tg.text(img, str((i + 1) % 10), cx, cy, 24, tg.WHITE)
    x, y = slot("console", 1024, 512, 512, 256)
    rng = np.random.default_rng(3)
    for i in range(4):
        x0 = x + 8 + i * 126
        tg.rect(img, x0, y + 8, x0 + 118, y + 248, (0.33, 0.35, 0.37))
        tg.rect(img, x0 + 3, y + 11, x0 + 115, y + 245, (0.10, 0.10, 0.11))
        tg.text(img, ("FUEL", "ELEC", "ECS", "LIGHT")[i], x0 + 59, y + 230, 13, tg.WHITE)
        for j in range(6):
            cx, cy = x0 + 32 + 54 * (j % 2), y + 50 + 62 * (j // 2)
            if rng.uniform() < 0.5:
                tg.circle(img, cx, cy, 15, (0.35, 0.36, 0.37))
                tg.stroke(img, [(cx, cy), (cx + 8, cy + 10)], 3, tg.WHITE)
            else:
                tg.rect(img, cx - 5, cy - 14, cx + 5, cy + 14, (0.75, 0.76, 0.77))
            tg.stroke(img, [(cx - 16, cy + 24), (cx + 16, cy + 24)], 3, (0.7, 0.7, 0.7))
    x, y = slot("caution", 1536, 768, 256, 256)
    for i, t in enumerate(("ENG FIRE", "HYD", "FLCS", "GEN", "OIL", "CANOPY", "FUEL LO", "ANTI ICE")):
        cx, cy = x + 66 + 124 * (i % 2), y + 220 - 60 * (i // 2)
        tg.rect(img, cx - 56, cy - 22, cx + 56, cy + 22, (0.12, 0.10, 0.06))
        tg.text(img, t, cx, cy, 15, (0.45, 0.36, 0.16))
    s = 256
    for i, (key, majors, minor, label) in enumerate((
            ("asi", [100 * k for k in range(0, 9)], 50, "KTS"),
            ("alt", [k for k in range(10)], 0.2, "ALT"))):
        x, y = slot(key, i * s, 256, s, s)
        tg.dial(img, x, y, s, C.SCALES[key][0], majors, minor, label,
                (lambda v: str(int(v // 100))) if key == "asi" else (lambda v: str(int(v))))
    x, y = slot("horizon", 512, 256, s, s)
    tg.circle(img, x + 128, y + 128, 125, (0.12, 0.35, 0.60))
    tg.fill(img, [[(x + 128 + 125 * math.cos(math.radians(a)), y + 128 + 125 * math.sin(math.radians(a))) for a in range(180, 361, 6)]],
            (0.30, 0.19, 0.10))
    tg.stroke(img, [(x + 3, y + 128), (x + 253, y + 128)], 3, tg.WHITE)
    for k in (-2, -1, 1, 2):
        tg.stroke(img, [(x + 98, y + 128 + 26 * k), (x + 158, y + 128 + 26 * k)], 2, tg.WHITE)
    x, y = slot("handle", 0, 0, 256, 256)
    for k in range(-8, 9):
        tg.fill(img, [[(x + 32 * k, y), (x + 32 * k + 16, y), (x + 32 * k + 272, y + 256), (x + 32 * k + 256, y + 256)]], (0.92, 0.75, 0.08))
    tg.rect(img, 256, 0, 2048, 256, (0.02, 0.02, 0.022))
    img[..., 3] = 1.0
    return img, r


def build_all():
    disp, uv = displays()
    out = {"Tex_Displays": disp}
    for name, maps in (("Top", top_map()), ("Bottom", bottom_map()), ("Side", side_map())):
        for kind, image in zip(("", "_Normal", "_ORM"), maps):
            out[f"Tex_Paint_{name}{kind}"] = image
    return out, {}, uv
