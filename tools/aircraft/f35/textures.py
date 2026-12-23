"""Textures of f35: generated, written as PNG to out/textures/, embedded by export.py.

Three planar paint maps in metres (geom.uv_top / uv_side) with the panel lines read on the three-view
and the lighter edge bands and markings read on the photographs of 3502, and one atlas for the cockpit
displays. Image row 0 is the bottom of the picture (v = 0).
"""

import math

import geom as G
import numpy as np
from lib import relief as rl
from lib import texgen as tg

# sRGB tones, relative to each other as on the photographs of 3501 and 3502 (no paint chart is public)
BODY = (0.365, 0.372, 0.385)  # close to FS 36170
BAND = (0.455, 0.462, 0.472)  # edge bands, saw-tooth panels
NOSE = (0.430, 0.437, 0.448)
FIN = (0.335, 0.342, 0.355)
MARK = (0.690, 0.710, 0.725)  # serial, light fields of the chequerboard
DARK = (0.235, 0.242, 0.255)  # dark fields
LINE = (0.225, 0.232, 0.245)
STENCIL = (0.720, 0.735, 0.745)

CUT = (1.0, 1.0, 1.0)  # full depth in the relief maps (lib/relief.py)
WAVE = 0.5  # unevenness of the skin (lib/relief.py)
ROUGH, METAL = 0.55, 0.15  # of the paint, as in build.py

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
    img = tg.canvas(w, h, (*BODY, 1.0))
    return img, Map(img, rl.Relief(w, h), S0, w / (S1 - S0), (X0, 0.0), h / (X1 - X0))


def finish(img, relief, seed, height_m):
    """Colour, normal and roughness/metalness map of one paint map that shows height_m metres upwards."""
    h, w = img.shape[:2]
    normal, orm = rl.finish(img, relief, (S1 - S0) / w, height_m / h, seed, ROUGH, METAL, wave=WAVE)
    return img, normal, orm


def saw(p, q, tooth, depth):
    """Saw-tooth line from p to q."""
    n = max(1, int(round(math.hypot(q[0] - p[0], q[1] - p[1]) / tooth)))
    ln = math.hypot(q[0] - p[0], q[1] - p[1])
    nx, ny = -(q[1] - p[1]) / ln, (q[0] - p[0]) / ln
    out = []
    for i in range(2 * n + 1):
        t, d = i / (2 * n), depth if i % 2 else 0.0
        out.append((p[0] + (q[0] - p[0]) * t + nx * d, p[1] + (q[1] - p[1]) * t + ny * d))
    return out


def chequer(m, s, y, size, flip_, slant=0.0):
    """Low-visibility Polish chequerboard: light and dark grey, thin light and dark outline
    [photograph of 3502]. The upper field on the nose side is light. slant: shear along s."""
    h = size / 2

    def quad(s0, y0, s1, y1, rgb):
        pts = [(s0, y0), (s1, y0), (s1, y1), (s0, y1)]
        m.fill([[(s + a + slant * b, y + (b if not flip_ else -b)) for a, b in pts]], rgb)

    quad(-h * 1.10, -h * 1.10, h * 1.10, h * 1.10, DARK)
    quad(-h * 1.05, -h * 1.05, h * 1.05, h * 1.05, MARK)
    for a, b, rgb in ((-1, 1, MARK), (0, 1, DARK), (-1, 0, DARK), (0, 0, MARK)):
        sa, ya = a * h, (b - 1) * h
        quad(sa + 0.004, ya + 0.004, sa + h - 0.004, ya + h - 0.004, rgb)


def wing_bands(m, sg):
    """Lighter bands along the edges [photographs from above]."""
    le, te = G.wing_le, G.wing_te
    y = [2.22, 5.335]
    m.fill([[(le(v) - 0.03, sg * v) for v in y] + [(le(v) + 0.17, sg * v) for v in reversed(y)]], BAND)
    y = [1.84, 5.335]
    m.fill([[(te(v) + 0.03, sg * v) for v in y] + [(te(v) - 0.15, sg * v) for v in reversed(y)]], BAND)
    m.fill([[(le(5.21), sg * 5.21), (te(5.21), sg * 5.21), (te(5.34), sg * 5.34), (le(5.34), sg * 5.34)]], BAND)
    # stab
    a0, a1 = G.STAB_LE0, G.STAB_LE_SLOPE
    b0, b1 = G.STAB_TE0, G.STAB_TE_SLOPE
    y = [1.74, 3.64]
    m.fill([[(a0 + a1 * v - 0.03, sg * v) for v in y] + [(a0 + a1 * v + 0.15, sg * v) for v in reversed(y)]], BAND)
    y = [0.98, 3.64]
    m.fill([[(b0 + b1 * v + 0.03, sg * v) for v in y] + [(b0 + b1 * v - 0.17, sg * v) for v in reversed(y)]], BAND)


def wing_lines(m, sg, upper):
    (xa, sa), (xb, sb) = G.LEF_H
    m.line([(sa, sg * xa), (sb + 0.02, sg * 5.34)], 0.75, 0.011)
    m.line([(G.wing_le(xa), sg * xa), (sa, sg * xa)], 0.7, 0.010)
    (xa, sa), (xb, sb) = G.FLAP_H
    m.line([(sa, sg * xa), (sb, sg * xb)], 0.75, 0.011)
    m.line([(sb, sg * xb), (G.wing_te(xb), sg * xb)], 0.7, 0.010)
    # access panels, hexagonal [belly photograph; top view: few]
    spots = ((9.75, 3.35), (10.35, 4.25)) if upper else ((9.15, 2.75), (9.65, 3.35), (10.05, 2.70), (10.45, 3.95), (10.85, 3.30), (10.75, 4.65))
    for s, x in spots:
        r = 0.13
        m.line([(s + 1.6 * r * math.cos(math.radians(60 * k)), sg * x + r * math.sin(math.radians(60 * k))) for k in range(7)], 0.35, 0.006)


def top_map():
    img, m = new_map(3072, 2132)
    m.rect(S0, -0.80, 1.25, 0.80, NOSE)
    m.line([(1.25, -0.80), (1.25, 0.80)], 0.5)
    for sg in (1, -1):
        wing_bands(m, sg)
        wing_lines(m, sg, True)
        # saw-tooth panel fields on the back [Lockheed Martin graphic, photographs from above]
        for s0, s1, x0, x1 in ((9.35, 10.05, 0.10, 0.62), (10.15, 10.95, 0.10, 0.62), (11.05, 11.75, 0.10, 0.62)):
            p = saw((s0, sg * x0), (s1, sg * x0), 0.14, 0.03) + saw((s1, sg * x0), (s1, sg * x1), 0.14, 0.03)
            p += saw((s1, sg * x1), (s0, sg * x1), 0.14, 0.03) + saw((s0, sg * x1), (s0, sg * x0), 0.14, 0.03)
            m.fill([p], BAND)
            q = 0.075
            m.fill([[(s0 + q, sg * (x0 + q)), (s1 - q, sg * (x0 + q)), (s1 - q, sg * (x1 - q)), (s0 + q, sg * (x1 - q))]], BODY)
        # shoulder: louvres and panels beside the ridge [top view]
        m.box(7.15, min(sg * 1.33, sg * 1.58), 7.95, max(sg * 1.33, sg * 1.58), 0.03)
        m.line([(4.95, sg * 1.55), (5.6, sg * 1.40), (9.3, sg * 1.43), (10.6, sg * 1.35)], 0.35)
        m.line([(6.2, sg * 0.86), (9.0, sg * 0.86), (12.0, sg * 0.76), (13.3, sg * 0.70)], 0.35)
        m.line([(8.55, sg * 0.05), (8.55, sg * 0.86)], 0.35)
        m.line([(11.9, sg * 0.05), (11.9, sg * 0.70)], 0.35)
        m.line([(12.45, sg * 0.75), (12.45, sg * 1.75)], 0.4)
        # band behind the canopy frame and around it
        sill = [(s, sg * (x + 0.075)) for s, x in G.SILL_X[1:-1]]
        m.fill([[(1.85, 0.0)] + sill + [(4.97, 0.0)]], BAND)
        m.line([(1.85, 0.0)] + sill + [(4.97, 0.0)], 0.4)
        chequer(m, 10.42, sg * 4.05, 0.40, sg > 0)
        m.text("NO STEP", 12.05, sg * 2.6, 0.045, STENCIL, 90, a=0.5)
    for s0, s1, a, b in ((6.95, 7.75, 0.02, 0.27), (6.95, 7.75, -0.27, -0.02)):
        m.box(s0, a, s1, b, 0.03, 0.55)
    # refuelling receptacle: slipway behind the canopy with light guide marks [top view, graphic]
    m.fill([[(6.05, -0.36), (6.90, -0.25), (6.90, 0.25), (6.05, 0.36)]], DARK)
    for sg in (1, -1):
        m.fill([[(5.98, sg * 0.37), (6.92, sg * 0.24), (6.92, sg * 0.20), (6.05, sg * 0.29)]], STENCIL)
    for s in (6.30, 6.62):
        m.rect(s - 0.018, -0.23, s + 0.018, 0.23, STENCIL, 0.8)
    for y0 in (-1.58, 1.33):
        m.louvre(7.3, y0 + 0.03, 7.9, y0 + 0.22, 9, 1, 0.7)
    m.louvre(5.95, 1.36, 6.5, 1.55, 7, 2, 0.6)  # right side only [top view]
    weather(img, 5)
    return finish(img, m.relief, 50, X1 - X0)


def bottom_map():
    img, m = new_map(2560, 1776)
    m.rect(S0, -0.80, 1.25, 0.80, NOSE)
    m.line([(1.25, -0.80), (1.25, 0.80)], 0.5)
    b0, b1 = G.WEAPON_BAY
    for sg in (1, -1):
        wing_bands(m, sg)
        wing_lines(m, sg, False)
        for x in (G.BAY_X[0], G.BAY_X[1], 1.36):
            m.line([(b0, sg * x), (b1, sg * x)], 0.75, 0.012)
        for s, d in ((b0, -0.09), (b1, 0.09)):  # saw-tooth ends of the bay doors
            p = saw((s, sg * G.BAY_X[0]), (s, sg * 1.36), 0.27, d * (1 if s == b0 else -1) * -sg)
            m.line(p, 0.7, 0.010)
            m.fill([p + [(s, sg * 1.36), (s, sg * G.BAY_X[0])]], BAND, 0.6)
        n0, n1 = G.NOSE_BAY
        m.line([(n0, sg * G.NOSE_DOOR_X), (n1, sg * G.NOSE_DOOR_X)], 0.7, 0.010)
        m.line(saw((n0, 0.0), (n0, sg * G.NOSE_DOOR_X), 0.14, 0.05 * sg), 0.7, 0.009)
        m.line(saw((n1, 0.0), (n1, sg * G.NOSE_DOOR_X), 0.14, 0.05 * sg), 0.7, 0.009)
        g0, g1 = G.MAIN_BAY
        m.line([(g0, sg * 1.45), (g1, sg * 1.45)], 0.55)
        m.line([(g0, sg * 1.40), (g0, sg * 2.30)], 0.7, 0.010)
        m.line([(g1, sg * 1.40), (g1, sg * 2.30)], 0.7, 0.010)
        m.box(10.75, min(sg * 0.55, sg * 1.0), 11.12, max(sg * 0.55, sg * 1.0), 0.03, 0.6)
        m.box(5.40, min(sg * 0.75, sg * 1.12), 5.85, max(sg * 0.75, sg * 1.12), 0.12, 0.4)
        for s in (11.45, 12.35):
            m.line([(s, sg * 0.35), (s, sg * 1.7)], 0.4)
        m.fill([[(12.2, sg * 1.22), (12.34, sg * 1.16), (12.34, sg * 1.28)]], STENCIL, 0.8)
    m.line([(6.3, 0.0), (10.7, 0.0)], 0.3)
    weather(img, 11)
    return finish(img, m.relief, 60, X1 - X0)


def fin_s(z, share):
    a = G.FIN_LE[0] + (z - G.FIN_Z0) * G.FIN_LE[1]
    b = G.FIN_TE[0] + (z - G.FIN_Z0) * G.FIN_TE[1]
    return a + (b - a) * share


def stencil_digits(m, text, s, z, h, right, slope):
    """Serial in stencil digits; the line of digits falls towards the tail [photograph of 3502]."""
    adv = 0.27
    n = len(text)
    order = text if not right else text[::-1]
    for i, ch in enumerate(order):
        ss = s + (i - (n - 1) / 2) * adv
        zz = z - (i - (n - 1) / 2) * adv * slope
        m.text(ch, ss, zz, h, MARK, w=0.052, mirror=right)
        if ch != "2":  # bridge of the stencil
            m.rect(ss - 0.013, zz - h * 0.56, ss + 0.013, zz - h * 0.34, FIN)
            m.rect(ss - 0.013, zz + h * 0.34, ss + 0.013, zz + h * 0.56, FIN)


def side_half(img, relief, right, w, h):
    """One side of the aircraft; `right` is drawn so that its lettering reads from outside."""
    m = Map(img, relief, S0, w / (S1 - S0), (Z0, h / 2 if right else 0.0), (h / 2) / (Z1 - Z0))
    m.rect(S0, Z0, 1.25, 0.8, NOSE)
    m.line([(1.25, Z0), (1.25, 0.8)], 0.5)
    # fins: everything above their root line
    lo, hi = 0.36, 2.62
    m.fill([[(fin_s(lo, 0) - 0.05, lo), (fin_s(lo, 1) + 0.05, lo), (fin_s(hi, 1) + 0.05, hi), (fin_s(hi, 0) - 0.05, hi)]], FIN)
    m.fill([[(fin_s(lo, 0) - 0.05, lo), (fin_s(hi, 0) - 0.05, hi), (fin_s(hi, 0) + 0.13, hi), (fin_s(lo, 0) + 0.13, lo)]], BAND)
    m.fill([[(fin_s(lo, 1) + 0.05, lo), (fin_s(hi, 1) + 0.05, hi), (fin_s(hi, 1) - 0.12, hi), (fin_s(lo, 1) - 0.12, lo)]], BAND, 0.55)
    m.rect(13.55, 2.47, 15.1, 2.70, BAND, 0.7)
    (ra, za), (rb, zb) = G.RUD_H
    m.line([(ra, za), (rb, zb)], 0.8, 0.012)
    chequer(m, 13.30, 1.72, 0.30, False, slant=0.0)
    stencil_digits(m, "3502", 12.72, 0.76, 0.235, right, 0.12)
    # canopy edge band
    sill = [(s, z - 0.085) for s, z in G.SILL_Z[:-2]]
    m.fill([[(1.84, 0.665)] + sill + [(4.86, 1.02), (4.97, 1.285), (4.80, 1.33), (1.95, 0.70)]], BAND)
    m.line([(1.84, 0.665)] + sill + [(4.86, 1.02), (4.97, 1.285)], 0.5)
    # panels of the forward body [side view]
    for pts in ([(3.42, 0.19), (3.62, 0.19), (3.74, 0.04), (3.64, -0.05), (3.74, -0.14), (3.62, -0.34), (3.42, -0.34), (3.30, -0.22),
                 (3.40, -0.08), (3.28, 0.08), (3.42, 0.19)],
                [(5.62, 0.02), (5.95, 0.02), (6.07, -0.10), (6.00, -0.30), (5.66, -0.30), (5.53, -0.12), (5.62, 0.02)]):
        m.line(pts, 0.45)
    m.line([(6.13, 0.08), (7.20, 0.08), (7.45, -0.02), (7.95, -0.20), (7.6, -0.28), (6.8, -0.28), (6.05, -0.30)], 0.4)
    m.line([(2.10, -0.36), (3.4, -0.46), (4.9, -0.56)], 0.45)
    m.line(saw((6.30, -0.62), (10.4, -0.60), 0.6, 0.03), 0.4)
    m.line([(12.45, 0.30), (12.45, -0.60)], 0.35)
    m.line(saw((11.9, -0.62), (11.9, 0.2), 0.2, 0.06), 0.35)
    m.box(7.02, 0.60, 7.75, 0.68, 0.01, 0.6)
    m.louvre(7.02, 0.605, 7.75, 0.675, 14, 1, 0.7)
    for ds in (0.02, 0.16, 0.30):  # quick-release fasteners [photograph of 3502: white dots]
        for z in (-0.17, -0.30):
            m.disc(5.66 + ds, z, 0.012, STENCIL)
    # stencils
    k = dict(mirror=right)
    for i, t in enumerate(("WARNING - DO NOT CUT CANOPY", "WITHIN 3 INCHES OF CANOPY FRAME")):
        m.text(t, 2.40, 0.42 - 0.04 * i, 0.022, STENCIL, 0, a=0.95, spacing=1.35, **k)
    m.rect(3.03, 0.23, 3.055, 0.41, STENCIL)
    for s, z, r in ((3.27, 0.33, 0.085), (4.47, -0.12, 0.075)):
        m.fill([[(s - r, z + r * 0.6), (s + r, z + r * 0.6), (s, z - r)]], STENCIL)
        m.text("DANGER", s, z + r * 0.85, 0.018, STENCIL, a=0.9, **k)
    m.line([(3.30, 0.13), (3.40, 0.18), (3.40, 0.155), (3.78, 0.155), (3.78, 0.09), (3.40, 0.09), (3.40, 0.065), (3.30, 0.13)], 0.8, 0.007, cut=False)
    m.text("RESCUE", 3.58, 0.122, 0.036, STENCIL, a=0.85, **k)
    m.fill([[(12.20, -0.07), (12.44, -0.07), (12.32, -0.24)]], STENCIL, 0.7)


def side_map():
    w, h = 3072, 1536
    img, relief = tg.canvas(w, h, (*BODY, 1.0)), rl.Relief(w, h)
    for right in (False, True):
        # drawn on a full picture of its own: nothing of one side may reach into the other
        rows = slice(h // 2, h) if right else slice(0, h // 2)
        full, cuts = tg.canvas(w, h, (*BODY, 1.0)), rl.Relief(w, h)
        side_half(full, cuts, right, w, h)
        img[rows] = full[rows]
        for name in ("joint", "louvre", "metal"):
            getattr(relief, name)[rows] = getattr(cuts, name)[rows]
    weather(img, 17)
    return finish(img, relief, 70, 2 * (Z1 - Z0))


def displays():
    """Cockpit atlas: the unlit panoramic and standby pages shown before the application draws live
    pages over them, keypad, switch panels, firing-handle stripes. Content follows no manual."""
    w, h = 2048, 1024
    img = tg.canvas(w, h, (0.02, 0.02, 0.022, 1.0))
    r = {}
    green, cyan = (0.25, 0.85, 0.35), (0.35, 0.80, 0.90)

    def slot(key, x0, y0, ww, hh):
        r[key] = (x0 / w, y0 / h, (x0 + ww) / w, (y0 + hh) / h)
        return x0, y0

    x, y = slot("panorama", 0, 512, 1280, 512)
    for i in range(4):
        x0 = x + 320 * i
        tg.rect(img, x0 + 4, y + 130, x0 + 316, y + 470, (0.03, 0.05, 0.07))
        tg.rect(img, x0 + 4, y + 4, x0 + 156, y + 124, (0.03, 0.05, 0.07))
        tg.rect(img, x0 + 164, y + 4, x0 + 316, y + 124, (0.03, 0.05, 0.07))
        tg.ring(img, x0 + 160, y + 290, 110, 2, cyan if i % 2 else green)
    tg.rect(img, x, y + 474, x + 1280, y + 512, (0.05, 0.07, 0.09))
    x, y = slot("standby", 1280, 768, 256, 256)
    tg.rect(img, x + 6, y + 128, x + 250, y + 250, (0.06, 0.25, 0.50))
    tg.rect(img, x + 6, y + 6, x + 250, y + 128, (0.28, 0.18, 0.08))
    tg.stroke(img, [(x + 60, y + 128), (x + 196, y + 128)], 4, tg.WHITE)
    x, y = slot("keypad", 1536, 768, 256, 256)
    for i in range(20):
        cx, cy = x + 34 + 63 * (i % 4), y + 228 - 50 * (i // 4)
        tg.rect(img, cx - 25, cy - 19, cx + 25, cy + 19, (0.15, 0.16, 0.17))
        tg.text(img, "123A456B789C-0/DEFGH"[i], cx, cy, 20, tg.WHITE)
    x, y = slot("console", 1280, 512, 768, 256)
    rng = np.random.default_rng(3)
    for i, t in enumerate(("LIGHT", "FUEL", "ENGINE", "OXYGEN", "ELEC", "SEAT")):
        x0 = x + 5 + i * 128
        tg.rect(img, x0, y + 8, x0 + 118, y + 248, (0.24, 0.25, 0.26))
        tg.rect(img, x0 + 3, y + 11, x0 + 115, y + 245, (0.07, 0.07, 0.075))
        tg.text(img, t, x0 + 59, y + 230, 13, tg.WHITE)
        for j in range(6):
            cx, cy = x0 + 32 + 54 * (j % 2), y + 50 + 62 * (j // 2)
            if rng.uniform() < 0.4:
                tg.circle(img, cx, cy, 15, (0.25, 0.26, 0.27))
                tg.stroke(img, [(cx, cy), (cx + 8, cy + 10)], 3, tg.WHITE)
            else:
                tg.rect(img, cx - 18, cy - 13, cx + 18, cy + 13, (0.17, 0.18, 0.19))
                tg.stroke(img, [(cx - 9, cy), (cx + 9, cy)], 3, (0.7, 0.7, 0.7))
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
