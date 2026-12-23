"""Textures of mig29: generated, written as PNG to out/textures/, embedded by export.py.

Planar paint maps in metres (geom.uv_top, uv_side, uv_fin) and one atlas for the cockpit. The two
greys' pattern was measured on photographs of 4103: left side on pl4103_chute.jpg (side view on the
runway, 64 px/m) and pl4103_right_a.jpg, right side on pl4103_tail34.jpg, pl4103_side34.jpg and
pl4103_badge.jpg, tailplane on pl4103_rear.jpg. No photograph shows the upper surface of the wings
from above: their patches are ASSUMED (README "Colours"). On the body the top map takes its border
from the side pattern through the height of the surface, so both maps meet. Row 0 is the bottom (v = 0).
"""

import math

import geom as G
import numpy as np
import sections as S
from lib import relief as rl
from lib import texgen as tg
from lib.meshkit import lerp

LIGHT = (0.610, 0.655, 0.672)  # light blue-grey [photos: mean of sunlit and overcast pictures]
DARK = (0.335, 0.385, 0.440)  # dark blue-grey
UNDER = (0.620, 0.660, 0.672)
GLARE = (0.120, 0.120, 0.130)
LINE = (0.24, 0.27, 0.30)
SERIAL_RED = (0.660, 0.085, 0.110)
NOTE_RED = (0.70, 0.12, 0.12)
YELLOW = (0.86, 0.70, 0.12)
CUT = (1.0, 1.0, 1.0)  # full depth in the relief maps (lib/relief.py)
ROUGH, METAL = 0.55, 0.0  # of the paint, as in build.py
BADGE_BLUE = (0.22, 0.62, 0.80)

# border of the dark upper colour, side view (station, z): everything above is dark
LEFT_LOW = [(-0.1, -1.05), (1.75, -0.95), (2.05, -0.52), (2.35, -0.20), (2.75, 0.03), (3.30, 0.10), (3.75, 0.05), (4.20, -0.02), (5.36, -0.02), (5.30, 0.10),
            (5.16, 0.32), (5.34, 0.60), (5.50, 0.86), (5.52, 1.40), (6.02, 1.40), (5.98, 0.98), (6.10, 0.66), (6.45, 0.46), (7.10, 0.40), (8.2, 0.385), (9.4, 0.36),
            (10.6, 0.33), (11.7, 0.32), (12.3, 0.40), (12.3, 1.45)]
RIGHT_LOW = [(-0.1, -1.05), (1.75, -0.95), (2.10, -0.55), (2.55, -0.18), (3.05, 0.06), (3.38, 0.17), (3.62, 0.38), (3.80, 0.63), (3.94, 0.735), (4.06, 0.66),
             (4.22, 0.44), (4.42, 0.26), (4.90, 0.20), (5.6, 0.24), (6.1, 0.36), (6.9, 0.42), (8.2, 0.385), (9.4, 0.36), (10.6, 0.33), (11.7, 0.32), (12.3, 0.40),
             (12.3, 1.45)]
FIN_L = [(13.96, 2.10), (13.45, 1.60), (13.05, 1.34), (12.53, 1.12), (12.29, 0.86), (12.22, 0.60), (12.34, 0.36), (12.60, 0.30), (12.95, 0.52), (13.20, 0.72), (13.45, 0.56),
         (13.70, 0.30), (14.25, 0.10), (14.32, 0.60), (14.12, 1.05), (14.22, 1.46), (14.55, 1.85), (14.9, 2.20), (14.9, 2.32), (14.30, 2.30)]
FIN_R = [(14.9, 2.72), (14.40, 2.80), (14.05, 2.63), (13.68, 2.38), (13.30, 1.95), (12.85, 1.72), (12.15, 1.50), (11.50, 1.20), (10.9, 1.02), (10.9, 0.62), (11.25, 0.72),
         (11.70, 0.90), (12.15, 0.98), (12.55, 1.06), (13.10, 1.20), (13.60, 1.16), (13.92, 1.30), (14.12, 1.47), (14.38, 1.46), (14.58, 1.22), (14.9, 1.05)]
FIN_R2 = [(14.3, 0.0), (13.95, 0.30), (13.65, 0.62), (13.25, 0.84), (12.80, 0.84), (12.48, 0.62), (12.32, 0.30), (12.30, 0.0)]
WING_PATCH = [(10.35, 2.35), (10.70, 2.75), (10.55, 3.30), (10.75, 3.85), (11.30, 4.20), (12.60, 4.45), (12.60, 2.30), (11.60, 2.05), (10.80, 2.05)]  # (s, |x|), ASSUMED
STAB_PATCH = [(12.9, 1.75), (13.6, 2.10), (14.15, 2.55), (14.75, 3.05), (15.35, 3.45), (16.3, 3.10), (16.0, 2.70), (15.2, 2.45), (14.6, 2.10), (13.9, 1.75)]


class Map:
    """Drawing in metres on one map (or one part of it)."""

    def __init__(self, img, relief, ax, sx, ay, sy):
        self.relief = relief
        self.img, self.ax, self.sx, self.ay, self.sy = img, ax, sx, ay, sy

    def p(self, s, y):
        return ((s - self.ax) * self.sx, (y - self.ay[0]) * self.sy + self.ay[1])

    def fill(self, polys, rgb, a=1.0):
        tg.fill(self.img, [[self.p(*q) for q in p] for p in polys], rgb, a)

    def rect(self, s0, y0, s1, y1, rgb, a=1.0):
        (xa, ya), (xb, yb) = self.p(s0, y0), self.p(s1, y1)
        tg.rect(self.img, xa, min(ya, yb), xb, max(ya, yb), rgb, a)

    def line(self, pts, a=0.5, w=0.006, rgb=LINE):
        px, width = [self.p(*q) for q in pts], max(w * self.sx, 1.1)
        tg.stroke(self.img, px, width, rgb, a)
        if rgb is LINE:  # a joint, not a painted mark
            tg.stroke(self.relief.joint, px, max(width, 2.0), CUT, min(a + 0.25, 1.0))

    def slot(self, s0, y0, s1, y1, a=0.8):
        """Opening of a grille."""
        self.rect(s0, y0, s1, y1, (0.07, 0.07, 0.08), a)
        (xa, ya), (xb, yb) = self.p(s0, y0), self.p(s1, y1)
        tg.rect(self.relief.louvre, xa, min(ya, yb), xb, max(ya, yb), CUT)

    def box(self, s0, y0, s1, y1, a=0.4):
        y0, y1 = min(y0, y1), max(y0, y1)
        r = min(0.035, (s1 - s0) / 3, (y1 - y0) / 3)
        pts = []
        for cx, cy, a0 in ((s1 - r, y1 - r, 0), (s0 + r, y1 - r, 90), (s0 + r, y0 + r, 180), (s1 - r, y0 + r, 270)):
            for k in range(4):
                t = math.radians(a0 + 30 * k)
                pts.append((cx + r * math.cos(t), cy + r * math.sin(t)))
        self.line(pts + pts[:1], a, 0.005)

    def disc(self, s, y, r, rgb, a=1.0):
        tg.circle(self.img, *self.p(s, y), r * self.sx, rgb, a)

    def rivets(self, a, b, step=0.045, alpha=0.30):
        n = max(int(math.hypot(b[0] - a[0], b[1] - a[1]) / step), 1)
        for k in range(n + 1):
            self.disc(lerp(a[0], b[0], k / n), lerp(a[1], b[1], k / n), 0.0045, LINE, alpha)

    def text(self, t, s, y, h, rgb, rot=0.0, w=None, mirror=False, a=1.0, spacing=1.25):
        tg.text(self.img, t, *self.p(s, y), h * self.sy, rgb, None if w is None else w * self.sx, rot, spacing, mirror, a)


def weather(img, seed, k_=0.02):
    """Slight tone changes and streaks along the airflow. No specific stains are claimed."""
    rng = np.random.default_rng(seed)
    h, w = img.shape[:2]
    rows = np.zeros(h, np.float32)
    for k in range(3, 90):
        rows += rng.normal(0, 1.0 / k ** 0.7) * np.sin(2 * math.pi * k * np.arange(h) / h + rng.uniform(0, 6.28))
    cols = np.zeros(w, np.float32)
    for k in range(2, 14):
        cols += rng.normal(0, 1.0 / k) * np.sin(2 * math.pi * k * np.arange(w) / w + rng.uniform(0, 6.28))
    f = rows[:, None] / np.abs(rows).max() * 0.5 + cols[None, :] / np.abs(cols).max() * 0.5
    img[..., :3] = np.clip(img[..., :3] * (1 + k_ * f[..., None]), 0, 1)


def new_map(w, h, rgb):
    img = tg.canvas(w, h, (*rgb, 1.0))
    s0, s1 = G.MAP_S
    x0, x1 = G.MAP_X
    return img, Map(img, rl.Relief(w, h), s0, w / (s1 - s0), (x0, 0.0), h / (x1 - x0))


def finish(img, relief, seed, length_m, height_m):
    """Colour, normal and roughness/metalness map of one paint map that shows length_m x height_m metres."""
    weather(img, seed)
    h, w = img.shape[:2]
    normal, orm = rl.finish(img, relief, length_m / w, height_m / h, seed, ROUGH, METAL)
    return img, normal, orm


def smooth(poly, closed=True, n=3):
    """Corner cutting: soft edges as sprayed by hand."""
    for _ in range(n):
        out = []
        m = len(poly)
        for k in range(m if closed else m - 1):
            a, b = poly[k], poly[(k + 1) % m]
            out += [(lerp(a[0], b[0], 0.25), lerp(a[1], b[1], 0.25)), (lerp(a[0], b[0], 0.75), lerp(a[1], b[1], 0.75))]
        poly = out if closed else [poly[0]] + out + [poly[-1]]
    return poly


DECK_HALF = [(0.0, 9.0), (6.9, 1.30), (7.4, 0.95), (8.2, 0.62), (9.5, 0.44), (11.0, 0.27), (11.8, 0.13), (12.1, 0.0)]  # the dark back narrows [pl4103_tail34.jpg]


def side_paint(m, right):
    """The body's colours as seen from the side; the top and bottom maps look them up."""
    m.rect(-0.1, -1.1, 14.8, 1.5, LIGHT)
    m.fill([smooth(RIGHT_LOW if right else LEFT_LOW, closed=False) + [(-0.1, 1.5)]], DARK)
    m.fill([[(1.93, 1.2)] + smooth([(1.95, 0.62), (2.02, 0.585), (2.35, 0.55), (2.75, 0.60), (3.02, 0.70)], False) + [(3.02, 1.2)]], GLARE)
    if not right:  # bare plate round the gun port [4122 side view]
        m.fill([[(3.30, -0.02), (4.10, -0.05), (4.10, 0.20), (3.45, 0.22), (3.30, 0.14)]], (0.60, 0.59, 0.56))


def body_colours(img, upper):
    """Paints the body on the top or bottom map: the side pattern looked up at the skin's height."""
    h, w = img.shape[:2]
    res = 0.005
    sw, sh = int(13.4 / res), int(2.6 / res)
    pics = []
    for right in (False, True):
        c = tg.canvas(sw, sh, (*LIGHT, 1.0))
        side_paint(Map(c, None, -0.1, 1 / res, (-1.1, 0.0), 1 / res), right)
        c = c[..., :3]
        c = (np.roll(c, 1, 0) + 2 * c + np.roll(c, -1, 0)) / 4
        pics.append((np.roll(c, 1, 1) + 2 * c + np.roll(c, -1, 1)) / 4)
    s0, s1 = G.MAP_S
    x0, x1 = G.MAP_X
    ss = (np.arange(w) + 0.5) / w * (s1 - s0) + s0
    xs = (np.arange(h) + 0.5) / h * (x1 - x0) + x0
    gx = np.linspace(0.0, 1.66, 84)
    gs = np.arange(0.02, 13.17, 0.04)
    grid = np.empty((len(gx), len(gs)), np.float64)
    for j, s in enumerate(gs):
        half = S.half(float(s))
        line = half[:S.KE1 + 1] if upper else half[:S.KE2 - 1:-1]
        px, pz = [], []
        for x, z in line:
            if not px or x > px[-1] + 1e-6:
                px.append(x)
                pz.append(z)
        grid[:, j] = np.interp(gx, px, pz)
    sel = np.where((ss > -0.02) & (ss < (12.1 if upper else 5.6)))[0]
    si = np.clip((ss[sel] - gs[0]) / 0.04, 0, len(gs) - 1.001)
    i0 = si.astype(int)
    fs = si - i0
    deck = np.array([G.pchip(float(v), DECK_HALF) for v in ss[sel]])
    for r in range(h):
        ax = abs(xs[r])
        if ax > 1.66:
            continue
        col = 0.0
        for off in (-0.375, -0.125, 0.125, 0.375):  # four samples across the pixel: soft edges on steep skin
            gi = min(max(ax + off * (x1 - x0) / h, 0.0) / (gx[1] - gx[0]), len(gx) - 1.001)
            a = int(gi)
            fx = gi - a
            row = grid[a] * (1 - fx) + grid[a + 1] * fx
            z = np.clip((row[i0] * (1 - fs) + row[i0 + 1] * fs + 1.1) / res - 0.5, 0, sh - 1.001)
            zi = z.astype(int)
            fz = (z - zi)[:, None]
            si_ = np.clip(((ss[sel] + 0.1) / res).astype(int), 0, sw - 1)
            pic = pics[1 if xs[r] > 0 else 0]
            col = col + (pic[zi, si_] * (1 - fz) + pic[zi + 1, si_] * fz) / 4
        use = ax < deck if upper else ss[sel] < 2.3  # behind the radome the underside is light grey throughout
        img[r, sel[use], :3] = col[use]


def wing_lines(m, sg, upper):
    def y(v):
        return sg * v
    m.line([(8.15, y(1.68)), (9.72, y(3.59)), (10.80, y(4.88))], 0.6, 0.008)
    m.line([(11.00, y(1.75)), (11.55, y(3.58))], 0.6, 0.008)
    m.line([(11.60, y(3.60)), (12.00, y(4.88))], 0.6, 0.008)
    for f0, f1 in ((0.45, 0.50), (0.60, 0.63)):  # spars
        m.line([(G.wing_le(1.7) + f0 * (G.wing_te(1.7) - G.wing_le(1.7)), y(1.7)), (G.wing_le(4.9) + f1 * (G.wing_te(4.9) - G.wing_le(4.9)), y(4.9))], 0.35)
    for x in (2.05, 2.70, 3.35, 4.05, 4.88):
        m.line([(G.wing_le(x) + 0.55, y(x)), (G.wing_te(x) - 0.55, y(x))], 0.35)
        m.rivets((G.wing_le(x) + 0.6, y(x + 0.04)), (G.wing_te(x) - 0.6, y(x + 0.04)), 0.07)
    if upper:
        for x in (2.05, 2.70, 3.35, 4.05):
            m.text("NO STEP", G.wing_te(x) - 0.62, y(x - 0.14), 0.04, NOTE_RED, 90 if sg > 0 else -90, a=0.75)
    else:
        for x in (2.38, 3.38):
            m.box(9.90, y(x - 0.14), 10.25, y(x + 0.14))


def top_map():
    w, h = 3072, 2172
    img, m = new_map(w, h, LIGHT)
    body_colours(img, True)
    for sg in (1, -1):
        m.fill([smooth([(s, sg * x) for s, x in WING_PATCH])], DARK)
        m.fill([smooth([(s, sg * x) for s, x in STAB_PATCH])], DARK)
    for sg in (1, -1):
        wing_lines(m, sg, True)
        # body: joints, louvre frame, access panels [plan top view]
        m.box(5.84, sg * 0.57, 7.06, sg * 1.11, 0.7)
        m.box(7.08, sg * 0.60, 7.36, sg * 1.06, 0.6)
        for k in range(8):  # bleed grille behind the louvres
            m.slot(7.11 + 0.030 * k, sg * 0.63, 7.126 + 0.030 * k, sg * 1.03)
        for s in (7.55, 8.05, 8.75, 9.37, 9.88, 10.49, 11.42, 12.39):
            m.line([(s, sg * 0.05), (s, sg * 1.56)], 0.45)
            m.rivets((s + 0.03, sg * 0.1), (s + 0.03, sg * 1.5), 0.06)
        m.line([(7.4, sg * 0.42), (9.4, sg * 0.36), (11.4, sg * 0.22), (13.1, sg * 0.20)], 0.45)
        m.line([(7.4, sg * 1.12), (10.6, sg * 1.18), (13.1, sg * 1.36)], 0.40)
        for s0_, s1_, a, b in ((7.65, 7.95, 0.55, 0.85), (8.20, 8.60, 0.62, 0.98), (8.90, 9.25, 0.55, 0.90), (9.98, 10.40, 0.75, 1.05), (10.60, 11.05, 0.45, 0.85),
                               (10.65, 11.10, 0.92, 1.20), (11.55, 11.95, 0.50, 0.95), (12.05, 12.32, 0.60, 1.05)):
            m.box(s0_, sg * a, s1_, sg * b)
        m.line([(G.stab_le(2.0) + 0.12, sg * 2.0), (G.stab_le(3.5) + 0.10, sg * 3.5)], 0.4)
        m.line([(G.stab_te(2.0) - 0.35, sg * 2.0), (G.stab_te(3.5) - 0.20, sg * 3.5)], 0.35)
        for q in ((13.15, 2.0), (15.0, 2.3)):  # red step marks
            c = 0.045
            for e in (1, -1):
                m.line([(q[0] - c, sg * q[1] - e * c), (q[0] + c, sg * q[1] + e * c)], 0.8, 0.010, NOTE_RED)
    for s in (1.963, 2.30, 2.93):
        m.line([(s, -0.6), (s, 0.6)], 0.6)
    return finish(img, m.relief, 5, G.MAP_S[1] - G.MAP_S[0], G.MAP_X[1] - G.MAP_X[0])


def bottom_map():
    img, m = new_map(2048, 1448, UNDER)
    body_colours(img, False)
    for sg in (1, -1):
        wing_lines(m, sg, False)
        for s in (2.93, 3.67, 4.54, 5.11, 7.6, 8.0, 10.4, 10.9, 11.9, 12.4):
            m.line([(s, sg * 0.02), (s, sg * 1.5)], 0.45)
        m.line([(5.73, sg * 0.32), (7.50, sg * 0.32)], 0.5)
        for s0_, s1_, a, b in ((3.15, 3.55, 0.10, 0.34), (4.0, 4.4, 0.12, 0.42), (4.65, 5.0, 0.12, 0.42), (7.7, 8.4, 0.55, 1.0), (8.6, 9.3, 0.55, 1.0), (10.6, 11.3, 0.60, 1.05), (11.4, 12.0, 0.60, 1.05),
                               (7.9, 8.5, 0.08, 0.30), (9.0, 9.8, 0.08, 0.30)):
            m.box(s0_, sg * a, s1_, sg * b)
        # small chequers under the wing tips [photo underside.jpg, sister aircraft]
        c = m.p(11.05, sg * 4.55)
        r = 0.20 * m.sx
        tg.chequer(img, c[0] - r, c[1] - r, c[0] + r, c[1] + r, sg < 0)
    m.line([(2.3, 0.0), (5.7, 0.0)], 0.35)
    return finish(img, m.relief, 11, G.MAP_S[1] - G.MAP_S[0], G.MAP_X[1] - G.MAP_X[0])


def badge(m, right):
    """Badge of 41 ELT ahead of the windscreen's arch [photo pl4103_badge.jpg], simplified: blue
    field, white feathered wing at the front edge, knight with a red and white shield."""
    sc, s0, z0 = 0.30 / 330.0, 3.47, 0.60

    def q(px, py):  # photograph's pixels, the nose is to the right there
        return (s0 - (px - 1000) * sc, z0 - (py - 710) * sc)
    m.fill([[q(*p) for p in ((1005, 545), (1090, 545), (1080, 850), (1050, 870), (990, 830), (918, 885), (918, 820), (955, 790), (912, 740), (940, 640))]], BADGE_BLUE)
    m.fill([[q(*p) for p in ((1005, 545), (1075, 540), (1098, 570), (1072, 850), (1035, 815), (1050, 590), (1000, 585))]], (0.92, 0.92, 0.92))
    for k in range(12):
        m.line([q(1040, 610 + 18 * k), q(1088, 603 + 18 * k)], 0.6, 0.003)
    m.line([q(1050, 590), q(1036, 805), q(962, 815)], 0.9, 0.007, (0.05, 0.05, 0.06))
    m.disc(*q(978, 655), 0.017, (0.62, 0.64, 0.66))
    m.fill([[q(*p) for p in ((945, 690), (1000, 680), (985, 790), (935, 770))]], (0.50, 0.52, 0.55))
    m.fill([[q(*p) for p in ((950, 735), (1003, 678), (1035, 745), (1018, 790), (985, 785))]], (0.93, 0.93, 0.93))
    m.fill([[q(*p) for p in ((968, 760), (1035, 735), (1018, 790), (985, 785))]], (0.72, 0.08, 0.10))
    m.line([q(950, 735), q(1003, 678), q(1035, 745), q(1018, 790), q(985, 785), q(950, 735)], 0.9, 0.006, (0.72, 0.08, 0.10))
    m.fill([[q(*p) for p in ((965, 635), (985, 605), (992, 612), (975, 640))]], (0.80, 0.10, 0.10))


def serial(m, s, z, right):
    """4103 in the type's narrow block digits, drawn after pl4103_nacelle_left.jpg."""
    hh, ww, gap, t = 0.48, 0.20, 0.075, 0.074

    def arc(cx, cy, rx, ry, a0, a1, n=14):
        return [(cx + rx * math.cos(math.radians(lerp(a0, a1, k / n))), cy + ry * math.sin(math.radians(lerp(a0, a1, k / n)))) for k in range(n + 1)]
    r = t / 2
    a, b = ww / 2 - r, hh / 2 - r
    digits = [(ww, [[(-0.01, b), (-a - 0.012, -0.10), (a + 0.012, -0.10)], [(a - 0.045, b), (a - 0.045, -b)]]), (t, [[(0.0, b), (0.0, -b)]]),
              (ww, [arc(0, b - a, a, a, 0, 180) + arc(0, a - b, a, a, 180, 360) + [(a, b - a)]]),
              (ww, [arc(0, b - a, a, a, 160, 0) + arc(-0.02, 0.045, a + 0.02, 0.045, 0, -90), [(-0.035, 0.0)] + arc(-0.02, -0.045, a + 0.02, 0.045, 90, 0)
                    + arc(0, a - b, a, a, 0, -160)])]
    total = sum(w for w, _ in digits) + gap * (len(digits) - 1)
    x = -total / 2
    for w, lines in digits:
        for ln in lines:
            m.line([(s + (-1 if right else 1) * (x + w / 2 + px), z + py) for px, py in ln], 1.0, t, SERIAL_RED)
        x += w + gap


def side_half(m, right):
    side_paint(m, right)
    # frames and longitudinal joints [side view]
    for s, a, b in ((1.963, -0.62, 0.62), (2.30, -0.62, 0.30), (2.93, -0.60, 0.62), (3.67, -0.55, 0.86), (4.54, -0.05, 0.95), (5.11, 0.0, 1.0), (5.87, 0.30, 1.25), (6.56, 0.42, 1.10),
                    (7.44, -0.93, 1.0), (8.03, -0.95, 0.90), (9.62, -0.92, -0.10), (10.49, -0.90, -0.10), (11.42, -0.88, 0.0), (12.39, -0.82, 0.0), (12.98, -0.78, 0.1)):
        m.line([(s, a), (s, b)], 0.45)
        m.rivets((s + 0.03, a + 0.03), (s + 0.03, b - 0.03), 0.055, 0.25)
    m.line([(3.05, 0.76), (3.75, 0.83), (4.3, 0.92), (5.4, 0.97)], 0.35)
    m.line([(1.96, 0.10), (3.4, 0.14)], 0.3)
    m.line([(9.6, -0.42), (12.98, -0.36)], 0.4)
    for s0_, s1_, a, b in ((2.35, 2.75, -0.30, -0.05), (3.05, 3.45, -0.35, -0.12), (3.98, 4.38, 0.30, 0.55), (4.70, 5.02, 0.42, 0.70), (6.05, 6.40, 0.62, 0.85), (6.70, 7.05, 0.58, 0.82),
                           (7.50, 7.95, -0.38, -0.12), (9.80, 10.30, -0.70, -0.48), (10.65, 11.20, -0.70, -0.45), (11.60, 12.20, -0.66, -0.44)):
        m.box(s0_, a, s1_, b)
    # serial [photo pl4103_chute.jpg: s 6.77 to 7.78, height 0.48; pl4103_nacelle_left.jpg]
    serial(m, 7.27, -0.465, right)
    m.text("NO STEP", 8.6, 0.30, 0.035, NOTE_RED, mirror=right, a=0.8)
    # radiation sign and small port covers on the nose [photo pl4103_badge.jpg]
    m.disc(2.12, 0.20, 0.034, (0.88, 0.74, 0.12))
    for k in range(3):
        a = math.radians(90 + 120 * k)
        m.fill([[(2.12, 0.20)] + [(2.12 + 0.028 * math.cos(a + b), 0.20 + 0.028 * math.sin(a + b)) for b in (-0.5, 0.0, 0.5)]], (0.08, 0.08, 0.08))
    m.box(2.36, 0.20, 2.46, 0.28, 0.6)
    badge(m, right)
    if not right:  # vents of the gun bay and the bare plate round its port [4122 side view]
        for k in range(4):
            m.slot(4.62 + 0.27 * k, 0.215, 4.72 + 0.27 * k, 0.250, 1.0)
        m.box(3.30, -0.04, 4.12, 0.22, 0.6)
    m.text("2", 7.62, 0.56, 0.07, YELLOW, w=0.010, mirror=right)


def side_map():
    w, h = 3072, 1044
    img, relief = tg.canvas(w, h, (*LIGHT, 1.0)), rl.Relief(w, h)
    s0, s1 = G.SIDE_S
    z0, z1 = G.SIDE_Z
    for right in (False, True):
        full = tg.canvas(w, h // 2, (*LIGHT, 1.0))
        m = Map(full, rl.Relief(w, h // 2), s0, w / (s1 - s0), (z0, 0.0), (h / 2) / (z1 - z0))
        side_half(m, right)
        rows = slice(h // 2, h) if right else slice(0, h // 2)
        img[rows] = full
        for k in ("joint", "louvre", "metal"):
            getattr(relief, k)[rows] = getattr(m.relief, k)
    return finish(img, relief, 17, s1 - s0, 2 * (z1 - z0))


def fin_part(m, right, inner):
    m.rect(10.4, -0.1, 15.0, 3.3, LIGHT)
    if inner:
        m.fill([[(10.4, 0.55), (11.2, 0.45), (15.0, 0.12), (15.0, 3.2), (10.4, 3.2)]], DARK)  # [photos: inner faces dark throughout]
    elif right:
        m.fill([smooth(FIN_R)], DARK)
        m.fill([smooth(FIN_R2)], DARK)
    else:
        m.fill([smooth(FIN_L)], DARK)

    def le(z):
        return G.pchip(z, G.FIN_LE)
    m.fill([[(le(z) - 0.02, z) for z in (2.32, 2.6, 2.9, 2.98)] + [(14.33, 3.02), (14.30, 2.93), (le(2.9) + 0.09, 2.88), (le(2.6) + 0.07, 2.6), (le(2.32) + 0.05, 2.32)]], (0.05, 0.05, 0.06))
    m.line([(10.9, 0.665), (14.6, 0.665)], 0.5)
    m.rivets((11.9, 0.99), (13.9, 0.99), 0.05, 0.5)
    m.line([(11.9, 1.03), (13.98, 1.03)], 0.45)
    m.line([(le(0.85) + 0.12, 0.85), (le(2.9) + 0.10, 2.9)], 0.45)
    m.line([(12.9, 0.67), (14.05, 2.75)], 0.35)
    m.line([(13.94, 0.665), (14.23, 1.90), (14.72, 1.90)], 0.8, 0.010, (0.08, 0.09, 0.10))
    m.line([(14.05, 2.02), (14.55, 2.75)], 0.35)
    for s, z in ((13.4, 2.25), (14.38, 1.45), (14.38, 0.42)):
        for e in (1, -1):
            m.line([(s - 0.03, z - e * 0.03), (s + 0.03, z + e * 0.03)], 0.8, 0.008, NOTE_RED)
    m.rect(13.62, 1.50, 13.78, 1.525, NOTE_RED)
    if not inner:
        m.text("2", 13.80, 1.68, 0.085, YELLOW, w=0.012, mirror=right)
        c = (13.22, 1.45)
        a, b = m.p(c[0] - 0.255, c[1] - 0.255), m.p(c[0] + 0.255, c[1] + 0.255)
        tg.chequer(m.img, a[0], a[1], b[0], b[1], not right)
        m.fill([[(12.42, 0.50), (12.60, 0.56), (12.66, 0.50), (12.58, 0.44), (12.50, 0.46)]], (0.16, 0.30, 0.52))  # small bird mark by the foot


def fin_map():
    w, h = 2048, 1476
    img, relief = tg.canvas(w, h, (*LIGHT, 1.0)), rl.Relief(w, h)
    s0, s1 = G.FIN_S
    z0, z1 = G.FIN_MZ
    for right in (False, True):
        for inner in (False, True):
            part = tg.canvas(w // 2, h // 2, (*LIGHT, 1.0))
            m = Map(part, rl.Relief(w // 2, h // 2), s0, (w / 2) / (s1 - s0), (z0, 0.0), (h / 2) / (z1 - z0))
            fin_part(m, right, inner)
            r0, c0 = (h // 2 if right else 0), (w // 2 if inner else 0)
            quarter = (slice(r0, r0 + h // 2), slice(c0, c0 + w // 2))
            img[quarter] = part
            for k in ("joint", "louvre", "metal"):
                getattr(relief, k)[quarter] = getattr(m.relief, k)
    return finish(img, relief, 23, 2 * (s1 - s0), 2 * (z1 - z0))


# ----------------------------------------------------------------------------------------------
# Cockpit atlas
# ----------------------------------------------------------------------------------------------
INK = (0.93, 0.93, 0.90)
FACE = (0.045, 0.045, 0.050)


def angle_of(scale, v):
    for (v0, a0), (v1, a1) in zip(scale, scale[1:]):
        if v <= v1 + 1e-9:
            return a0 + (a1 - a0) * (v - v0) / (v1 - v0)
    return scale[-1][1]


def dial(img, x, y, s, scale, majors, minors, labels=(), size=0.085, fmt=lambda v: str(int(round(v))), rad=0.275):
    cx, cy = x + s / 2, y + s / 2
    tg.circle(img, cx, cy, s * 0.495, FACE)

    def pt(v, r):
        a = math.radians(angle_of(scale, v))
        return cx + r * s * math.sin(a), cy + r * s * math.cos(a)
    for v in minors:
        tg.stroke(img, [pt(v, 0.41), pt(v, 0.455)], s * 0.008, INK)
    for v in majors:
        tg.stroke(img, [pt(v, 0.385), pt(v, 0.46)], s * 0.017, INK)
        tg.text(img, fmt(v), *pt(v, rad + 0.02), s * size, INK, width=s * 0.012)
    for t, dx, dy, hh in labels:
        tg.text(img, t, cx + dx * s, cy + dy * s, s * hh, INK, width=max(s * 0.008, 1.2))
    return cx, cy, pt


def displays():
    """Dials, tapes and switch panels. Legends follow cockpit_pl.jpg where it shows them."""
    import cockpit as C

    w, h = 2048, 2048
    img = tg.canvas(w, h, (0.02, 0.02, 0.022, 1.0))
    r = {}
    q = 256

    def slot(key, cx, cy, cw=1, ch=1):
        x0, y0 = cx * q, cy * q
        r[key] = ((x0 + 1) / w, (y0 + 1) / h, (x0 + cw * q - 1) / w, (y0 + ch * q - 1) / h)
        return x0, y0

    def panel(key, cx, cy, cw, ch, rgb=(0.045, 0.045, 0.05)):
        x, y = slot(key, cx, cy, cw, ch)
        tg.rect(img, x, y, x + cw * q, y + ch * q, rgb)
        return x, y

    SC = C.SCALES
    x, y = slot("asi", 0, 0)
    dial(img, x, y, q, SC["airspeed_kt"], [100 * k for k in range(1, 10)], [20 * k for k in range(3, 46)], (("KT", 0, 0.10, 0.06), ("X100", 0, -0.12, 0.05)), fmt=lambda v: str(int(v / 100)))
    x, y = slot("alt", 1, 0)
    dial(img, x, y, q, SC["altitude_ft_1000"], [100 * k for k in range(10)], [20 * k for k in range(50)], (("ALT", 0, 0.12, 0.05), ("FT", 0, -0.13, 0.05)), fmt=lambda v: str(int(v / 100)))
    x, y = slot("vsi", 2, 0)
    cx, cy, pt = dial(img, x, y, q, SC["vertical_speed_fpm"], [-40000, -20000, -10000, -4000, 0, 4000, 10000, 20000, 40000], [1000 * k for k in range(-9, 10)],
                      (("FPM", 0.12, -0.14, 0.045), ("X1000", 0.12, -0.20, 0.04)), 0.07, lambda v: str(abs(int(v / 1000))))
    for k in range(-3, 4):  # turn scale [photo: yellow arc]
        a = math.radians(14 * k)
        tg.stroke(img, [(cx + 62 * math.sin(a), cy + 62 * math.cos(a)), (cx + 72 * math.sin(a), cy + 72 * math.cos(a))], 3, YELLOW)
    tg.ring(img, cx, cy, 62, 3, YELLOW, a0=48, a1=132)
    tg.rect(img, cx - 42, cy - 42, cx + 42, cy - 28, (0.80, 0.80, 0.78))
    x, y = slot("mach", 3, 0)
    dial(img, x, y, q, SC["mach"], [0.4, 0.6, 0.8, 1.0, 1.2, 1.4, 1.6, 1.8, 2.0, 2.2, 2.4], [0.3 + 0.05 * k for k in range(43)], (("MACH", 0, -0.12, 0.075),), 0.07,
         lambda v: f"{v:.1f}")
    x, y = slot("clock", 4, 0)
    cx, cy, pt = dial(img, x, y, q, SC["minute"], [5 * k for k in range(12)], list(range(60)), (), 0.08, lambda v: str(int(v / 5) or 12))
    tg.ring(img, cx, cy - 42, 30, 2, INK)
    tg.ring(img, cx, cy + 42, 24, 2, INK)
    x, y = slot("tacho", 5, 0)
    cx, cy, pt = dial(img, x, y, q, SC["rpm_percent"], [20, 40, 60, 70, 80, 90, 100, 110], [5 * k for k in range(23)], (("RPM", 0, -0.12, 0.055), ("PCT", 0, 0.12, 0.045)), 0.065)
    for v0 in range(101, 110):
        tg.stroke(img, [pt(v0, 0.47), pt(v0 + 1, 0.47)], 9, (0.85, 0.12, 0.08))
    x, y = slot("radalt", 6, 0)
    dial(img, x, y, q, SC["radio_altitude_ft"], [0, 100, 200, 300, 400, 500, 1000, 2000, 5000], [20 * k for k in range(25)], (("RADAR", 0, 0.12, 0.05), ("FT", 0, -0.13, 0.05)), 0.055,
         lambda v: str(int(v / 100)) if v < 1000 else f"{int(v / 1000)}K")
    x, y = slot("egt", 7, 0)
    cx, cy, pt = dial(img, x, y, q, SC["egt_c"], [200 * k for k in range(1, 6)], [50 * k for k in range(4, 21)], (("EGT", 0, 0.10, 0.07), ("C X100", 0, -0.14, 0.05)), 0.11, lambda v: str(int(v / 100)))
    tg.stroke(img, [pt(870, 0.47), pt(900, 0.47)], 9, (0.85, 0.12, 0.08))
    x, y = slot("alphag", 0, 1)
    cx, cy = x + q / 2, y + q / 2
    tg.circle(img, cx, cy, q * 0.495, FACE)
    for key, vals, fm in (("alpha_deg", range(-5, 31, 5), 1), ("load_factor", range(-4, 11, 1), 2)):
        for v in vals:
            a = math.radians(angle_of(SC[key], v))
            big = v % 10 == 0 if key == "alpha_deg" else v % 2 == 0
            tg.stroke(img, [(cx + q * (0.38 if big else 0.41) * math.sin(a), cy + q * (0.38 if big else 0.41) * math.cos(a)), (cx + q * 0.46 * math.sin(a), cy + q * 0.46 * math.cos(a))], 4 if big else 2, INK)
            if big:
                tg.text(img, str(abs(v)), cx + q * 0.30 * math.sin(a), cy + q * 0.30 * math.cos(a), 17, INK, width=2.6)
    tg.text(img, "A", cx - 26, cy + 4, 24, INK, width=3)
    tg.text(img, "NY", cx + 26, cy + 4, 24, INK, width=3)
    for v0 in range(15, 20):  # limits: 26 deg, 9 g
        a, b = (math.radians(angle_of(SC["alpha_deg"], u + 11)) for u in (v0, v0 + 1))
        tg.stroke(img, [(cx + 121 * math.sin(a), cy + 121 * math.cos(a)), (cx + 121 * math.sin(b), cy + 121 * math.cos(b))], 6, (0.90, 0.35, 0.10))
    # compass card and its housing
    x, y = slot("hsi_card", 0, 2, 2, 2)
    s = 2 * q
    cx, cy = x + s / 2, y + s / 2
    tg.circle(img, cx, cy, s * 0.499, FACE)
    for v in range(0, 360, 5):
        a = math.radians(v)
        tg.stroke(img, [(cx + s * (0.40 if v % 10 == 0 else 0.43) * math.sin(a), cy + s * (0.40 if v % 10 == 0 else 0.43) * math.cos(a)), (cx + s * 0.47 * math.sin(a), cy + s * 0.47 * math.cos(a))], 5, INK)
        if v % 30 == 0:
            tg.text(img, "N" if v == 0 else str(v // 10), cx + s * 0.33 * math.sin(a), cy + s * 0.33 * math.cos(a), 36, (0.95, 0.40, 0.12) if v == 0 else INK, width=5, rot_deg=-v)
    for a in (75, 255):
        t = math.radians(a)
        tg.stroke(img, [(cx + 95 * math.sin(t), cy + 95 * math.cos(t)), (cx + 145 * math.sin(t), cy + 145 * math.cos(t))], 9, (0.75, 0.90, 0.20))
    x, y = panel("hsi_face", 2, 2, 2, 2)
    s = 2 * q
    for v in range(0, 360, 30):
        a = math.radians(v)
        tg.stroke(img, [(x + s / 2 + 205 * math.sin(a), y + s / 2 + 205 * math.cos(a)), (x + s / 2 + 222 * math.sin(a), y + s / 2 + 222 * math.cos(a))], 6, (0.75, 0.90, 0.20))
    tg.rect(img, x + s / 2 - 60, y + s - 26, x + s / 2 + 60, y + s - 14, (0.92, 0.30, 0.10))
    tg.fill(img, [[(x + s / 2 - 12, y + s - 40), (x + s / 2 + 12, y + s - 40), (x + s / 2, y + s - 62)]], INK)
    tg.text(img, "NM", x + 60, y + s - 46, 24, INK)
    tg.text(img, "COURSE", x + s - 78, y + s - 46, 22, INK)
    tg.text(img, "TCN", x + 52, y + 36, 24, INK)
    # attitude indicator
    x, y = slot("adi_face", 1, 1)
    cx, cy = x + q / 2, y + q / 2
    tg.rect(img, x, y, x + q, y + q, FACE)
    for v in (0, 15, 30, 45, 60):
        for sg in (-1, 1):
            a = math.radians(180 - sg * (90 - v))
            tg.stroke(img, [(cx + 98 * math.sin(a), cy + 98 * math.cos(a)), (cx + 122 * math.sin(a), cy + 122 * math.cos(a))], 6, INK)
    x, y = slot("adi_drum", 4, 2, 1, 4)
    hh = 4 * q

    def yy(p):
        return y + (p + 180) / 360 * hh
    tg.rect(img, x, y, x + q, y + hh, (0.33, 0.24, 0.15))
    tg.rect(img, x, yy(0), x + q, yy(180), (0.36, 0.50, 0.62))
    tg.rect(img, x, yy(-1), x + q, yy(1), INK)
    for v in range(-170, 171, 5):
        if v == 0:
            continue
        hw = 46 if v % 10 == 0 else 22
        c = (0.05, 0.06, 0.08) if v > 0 else INK
        tg.stroke(img, [(x + q / 2 - hw, yy(v)), (x + q / 2 + hw, yy(v))], 3, c)
        if v % 10 == 0:
            t = str(abs(v) if abs(v) <= 90 else 180 - abs(v))
            for sg in (-1, 1):
                tg.text(img, t, x + q / 2 + sg * 78, yy(v), 17, c, width=2.6)
    # fuel: tape scale 0 to 5.5 t
    x, y = panel("fuel", 5, 2, 1, 3)
    H = 3 * q
    y0, y1 = y + H * (0.067 - 0.055) / 0.134, y + H * (0.067 + 0.055) / 0.134
    for k in range(0, 12):
        v = 0.5 * k
        yk = lerp(y0, y1, v / 5.5)
        tg.stroke(img, [(x + 96, yk), (x + (150 if k % 2 == 0 else 125), yk)], 5, INK)
        if k % 2 == 0:
            tg.text(img, str(int(v)), x + 58, yk, 34, INK, width=5)
    tg.rect(img, x + 96, y0, x + 102, y1, INK)
    tg.rect(img, x + 170, y0, x + 190, lerp(y0, y1, 0.55 / 5.5), (0.85, 0.12, 0.08))
    tg.text(img, "FUEL T", x + 160, y + H - 30, 26, INK)
    # tape gauges [photo: yellow and blue bands; red and yellow bands]
    x, y = panel("hydraulic", 6, 1, 1, 1)
    for i, c in enumerate(((0.80, 0.70, 0.15), (0.15, 0.50, 0.75), (0.15, 0.50, 0.75), (0.80, 0.70, 0.15))):
        x0 = x + 18 + 58 * i
        tg.rect(img, x0, y + 40, x0 + 44, y + 215, (0.10, 0.10, 0.11))
        tg.rect(img, x0 + 4, y + 40, x0 + 30, y + 175, c)
        for k in range(6):
            tg.stroke(img, [(x0 + 30, y + 45 + 32 * k), (x0 + 42, y + 45 + 32 * k)], 3, INK)
    tg.text(img, "HYD PRESS", x + 128, y + 20, 18, INK)
    x, y = panel("ramps", 7, 1, 1, 1)
    for i in range(4):
        x0 = x + 18 + 58 * i
        tg.rect(img, x0, y + 40, x0 + 44, y + 215, (0.10, 0.10, 0.11))
        tg.rect(img, x0 + 4, y + 40, x0 + 12, y + 215, (0.80, 0.70, 0.15))
        tg.rect(img, x0 + 12, y + 175, x0 + 22, y + 215, (0.80, 0.15, 0.10))
        tg.rect(img, x0 + 24, y + 60, x0 + 42, y + 72, INK)
    tg.text(img, "INTAKE RAMP", x + 128, y + 20, 17, INK)
    x, y = panel("annunciator", 6, 2, 1, 1)
    for i in range(3):
        for j in range(5):
            tg.rect(img, x + 14 + 80 * i, y + 14 + 48 * j, x + 82 + 80 * i, y + 50 + 48 * j, (0.62, 0.64, 0.63))
    x, y = panel("flapgear", 7, 2, 1, 1)
    tg.stroke(img, [(x + 128, y + 220), (x + 128, y + 60)], 14, (0.60, 0.62, 0.63))
    for sg in (-1, 1):
        tg.fill(img, [[(x + 128, y + 170), (x + 128 + sg * 100, y + 125), (x + 128 + sg * 100, y + 108), (x + 128, y + 130)]], (0.60, 0.62, 0.63))
        tg.rect(img, x + 128 + sg * 70 - 26, y + 84, x + 128 + sg * 70 + 26, y + 96, (0.15, 0.55, 0.22))
        tg.circle(img, x + 128 + sg * 45, y + 45, 15, (0.10, 0.38, 0.16))
    tg.circle(img, x + 128, y + 45, 15, (0.10, 0.38, 0.16))
    # EKRAN message window, SPO-15 warning receiver, caution lights: unlit
    x, y = panel("ekran", 6, 3, 1, 2)
    tg.rect(img, x + 26, y + 150, x + 230, y + 470, (0.015, 0.02, 0.018))
    tg.rect(img, x + 26, y + 100, x + 230, y + 132, (0.16, 0.16, 0.17))
    tg.text(img, "EKRAN", x + 128, y + 50, 30, INK)
    x, y = panel("rwr", 7, 3, 1, 2)
    tg.fill(img, [[(x + 128, y + 400), (x + 142, y + 340), (x + 178, y + 290), (x + 142, y + 292), (x + 140, y + 262), (x + 116, y + 262), (x + 114, y + 292), (x + 78, y + 290), (x + 114, y + 340)]],
            (0.55, 0.16, 0.12))
    for k in range(-5, 6):
        a = math.radians(27 * k)
        tg.circle(img, x + 128 + 100 * math.sin(a), y + 325 + 110 * math.cos(a), 9, (0.50, 0.38, 0.08))
    for k in range(9):
        tg.rect(img, x + 24 + 24 * k, y + 150, x + 40 + 24 * k, y + 162, (0.50, 0.38, 0.08))
    for k, t in enumerate("PXHFNC"):
        tg.rect(img, x + 20 + 37 * k, y + 80, x + 50 + 37 * k, y + 110, (0.16, 0.16, 0.10))
        tg.text(img, t, x + 35 + 37 * k, y + 95, 18, (0.60, 0.50, 0.20))
    x, y = panel("caution", 2, 4, 1, 3)
    for i in range(2):
        for j in range(11):
            tg.rect(img, x + 14 + 118 * i, y + 14 + 68 * j, x + 122 + 118 * i, y + 70 + 68 * j, (0.40, 0.41, 0.41))
            tg.rect(img, x + 20 + 118 * i, y + 20 + 68 * j, x + 116 + 118 * i, y + 64 + 68 * j, (0.52, 0.53, 0.52))
    # weapon control panel [photo: legends]
    x, y = panel("wcs", 0, 4, 2, 1)
    for t, a, b in (("ALL", 175, 225), ("SINGLE", 175, 130), ("MED SPAN", 340, 238), ("SMALL", 270, 150), ("LARGE", 400, 150), ("RADAR", 440, 100), ("NAV", 440, 74),
                    ("TOSS", 440, 48), ("WCS MODES", 350, 16), ("IR GAIN", 70, 215), ("ZONE", 100, 16), ("PREPARE", 215, 40)):
        tg.text(img, t, x + a, y + b, 15, INK, width=2)
    tg.rect(img, x + 14, y + 80, x + 62, y + 112, (0.85, 0.45, 0.08))
    tg.text(img, "ARM", x + 38, y + 96, 16, (0.05, 0.05, 0.05), width=2.4)
    x, y = panel("hudpanel", 0, 5, 2, 1, (0.46, 0.50, 0.52))
    for t, a, b in (("NIGHT", 120, 40), ("DAY", 250, 210), ("TEST", 250, 70), ("RETICLE", 400, 215), ("BRIGHT", 120, 215)):
        tg.text(img, t, x + a, y + b, 20, (0.06, 0.06, 0.06), width=3)
    tg.circle(img, x + 270, y + 140, 14, (0.70, 0.20, 0.10))
    x, y = panel("pedestal", 3, 4, 1, 2, (0.46, 0.50, 0.52))
    for a, b, rr in ((70, 440, 40), (180, 400, 34), (70, 300, 30), (180, 270, 44)):
        tg.circle(img, x + a, y + b, rr, FACE)
        for k in range(12):
            t = math.radians(30 * k)
            tg.stroke(img, [(x + a + rr * 0.72 * math.sin(t), y + b + rr * 0.72 * math.cos(t)), (x + a + rr * 0.92 * math.sin(t), y + b + rr * 0.92 * math.cos(t))], 2, INK)
        tg.stroke(img, [(x + a, y + b), (x + a - rr * 0.5, y + b + rr * 0.4)], 3, INK)
    tg.rect(img, x + 20, y + 40, x + 236, y + 170, FACE)
    for k in range(3):
        tg.rect(img, x + 34 + 68 * k, y + 100, x + 88 + 68 * k, y + 150, ((0.75, 0.76, 0.75), (0.75, 0.76, 0.75), (0.10, 0.45, 0.25))[k])
    # console and wall panels: groups of switches, layout after the photographs' general look
    rng = np.random.default_rng(29)
    for key, a0, b0, tt in (("console_L1", 0, 6, ("RADAR", "TRIM")), ("console_L2", 1, 6, ("SAU", "ARU")), ("console_L3", 0, 7, ("OXYGEN", "SUIT")),
                            ("console_R1", 1, 7, ("RADIO", "COMPASS")), ("console_R2", 3, 6, ("NAV", "IFF")), ("console_R3", 5, 5, ("ELEC", "ENGINE"))):
        x, y = panel(key, a0, b0, 1, 1, (0.46, 0.50, 0.52))
        for k, t in enumerate(tt):
            x0 = x + 10 + 122 * k
            tg.rect(img, x0, y + 14, x0 + 114, y + 242, FACE)
            tg.text(img, t, x0 + 57, y + 226, 14, INK, width=2)
            for j in range(6):
                a, b = x0 + 30 + 54 * (j % 2), y + 46 + 58 * (j // 2)
                c = rng.uniform()
                if c < 0.4:
                    tg.circle(img, a, b, 17, (0.30, 0.31, 0.32))
                    tg.stroke(img, [(a, b), (a + 9, b + 11)], 3, INK)
                elif c < 0.55:
                    tg.circle(img, a, b, 11, (0.60, 0.14, 0.10))
                else:
                    tg.rect(img, a - 5, b - 15, a + 5, b + 15, (0.78, 0.79, 0.80))
                tg.stroke(img, [(a - 18, b + 25), (a + 18, b + 25)], 2.5, (0.7, 0.7, 0.7))
    for key, a0, b0 in (("wall_L", 6, 5), ("wall_R", 6, 6)):
        x, y = panel(key, a0, b0, 2, 1, (0.50, 0.545, 0.565))
        for k in range(4):
            x0 = x + 14 + 124 * k
            tg.rect(img, x0, y + 40, x0 + 104, y + 216, FACE if k % 2 else (0.42, 0.46, 0.48))
            for j in range(4):
                a, b = x0 + 28 + 48 * (j % 2), y + 84 + 76 * (j // 2)
                tg.circle(img, a, b, 15, (0.24, 0.25, 0.26))
                tg.stroke(img, [(a, b), (a - 8, b + 10)], 3, INK)
                tg.stroke(img, [(a - 18, b + 24), (a + 18, b + 24)], 2.5, INK)
    img[..., 3] = 1.0
    return img, r


def build_all():
    disp, uv = displays()
    out = {"Tex_Displays": disp}
    for name, maps in (("Top", top_map()), ("Bottom", bottom_map()), ("Side", side_map()), ("Fin", fin_map())):
        for kind, image in zip(("", "_Normal", "_ORM"), maps):
            out[f"Tex_Paint_{name}{kind}"] = image
    return out, {}, uv
