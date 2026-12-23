"""Shape of the MiG-29's upper body: one continuous surface through the 26 traced sections.

The body is a half section with fixed landmarks, so every column of the mesh follows one feature
along the aircraft:

    T top of the centreline - S canopy sill - V valley between spine and root extension -
    L1, L2 sides of the upper louvres - E1, E2 upper and lower edge of the root extension (later
    the wing root) - N1, N2 outer and inner junction with the engine nacelle - B bottom centre

Between the landmarks the traced line is resampled evenly by length; along the aircraft each column
is a monotone cubic through the sections. The nacelle (sections 14 to 26) is a body of its own:
nacelle_outline(). Units metres, x half width, z from the fuselage axis, s aft of the nose tip.
"""

import math

from plan_data import SECTIONS


_tangents = {}  # id of a table -> (the table, its tangents)


def tangents(xs, ys):
    """Tangents of the monotone cubic (weighted harmonic mean of the neighbouring slopes)."""
    d = [(y1 - y0) / (x1 - x0) for x0, x1, y0, y1 in zip(xs, xs[1:], ys, ys[1:])]
    out = [d[0]]
    for k in range(1, len(xs) - 1):
        a, b = d[k - 1], d[k]
        if a * b <= 0:
            out.append(0.0)
            continue
        h0, h1 = xs[k] - xs[k - 1], xs[k + 1] - xs[k]
        w1, w2 = 2 * h1 + h0, h1 + 2 * h0
        out.append((w1 + w2) / (w1 / a + w2 / b))
    return out + [d[-1]]


def hermite(x, x0, x1, y0, y1, m0, m1):
    h = x1 - x0
    t = (x - x0) / h
    return ((2 * t ** 3 - 3 * t * t + 1) * y0 + (t ** 3 - 2 * t * t + t) * m0 * h
            + (-2 * t ** 3 + 3 * t * t) * y1 + (t ** 3 - t * t) * m1 * h)


def pchip(x, table):
    """Monotone cubic through [(x, y), ...]; clamps at the ends."""
    if x <= table[0][0]:
        return table[0][1]
    if x >= table[-1][0]:
        return table[-1][1]
    if id(table) not in _tangents:
        _tangents[id(table)] = (table, tangents([t[0] for t in table], [t[1] for t in table]))
    m = _tangents[id(table)][1]
    i = 0
    while table[i + 1][0] < x:
        i += 1
    return hermite(x, table[i][0], table[i + 1][0], table[i][1], table[i + 1][1], m[i], m[i + 1])


def columns_at(s, xs, columns):
    """Points of all columns at station s; columns[k][j] = (x, z) at station xs[k]."""
    if id(columns) not in _tangents:
        n = len(columns[0])
        m = [[tangents(xs, [c[j][a] for c in columns]) for a in (0, 1)] for j in range(n)]
        _tangents[id(columns)] = (columns, m)
    m = _tangents[id(columns)][1]
    i = 0
    while i < len(xs) - 2 and xs[i + 1] < s:
        i += 1
    p, q = columns[i], columns[i + 1]
    return [tuple(hermite(s, xs[i], xs[i + 1], p[j][a], q[j][a], m[j][a][i], m[j][a][i + 1]) for a in (0, 1)) for j in range(len(p))]


def lerp(a, b, t):
    return a + (b - a) * t


def blend(s, a, b):
    t = min(max((s - a) / (b - a), 0.0), 1.0)
    return t * t * (3 - 2 * t)


# ----------------------------------------------------------------------------------------------
# Landmarks on the traced lines: V, E1, E2, N1, N2 (nearest traced point is taken)
# ----------------------------------------------------------------------------------------------
LANDMARKS = {
    1: ((0.455, 0.15), (0.450, 0.03), (0.430, -0.045), (0.36, -0.165), (0.20, -0.295)),
    2: ((0.464, 0.15), (0.450, 0.01), (0.436, -0.035), (0.37, -0.155), (0.20, -0.290)),
    3: ((0.450, 0.14), (0.434, 0.02), (0.422, -0.060), (0.37, -0.111), (0.20, -0.257)),
    4: ((0.457, 0.10), (0.473, 0.00), (0.488, -0.045), (0.42, -0.110), (0.24, -0.212)),
    5: ((0.469, 0.18), (0.562, 0.00), (0.562, -0.030), (0.48, -0.098), (0.25, -0.200)),
    6: ((0.465, 0.24), (0.636, 0.01), (0.632, -0.036), (0.55, -0.095), (0.27, -0.200)),
    7: ((0.486, 0.33), (0.729, 0.04), (0.724, -0.018), (0.65, -0.060), (0.29, -0.180)),
    8: ((0.495, 0.37), (0.818, 0.05), (0.806, -0.015), (0.72, -0.052), (0.30, -0.175)),
    9: ((0.510, 0.40), (0.916, 0.055), (0.895, 0.004), (0.80, -0.035), (0.30, -0.170)),
    10: ((0.560, 0.427), (1.090, 0.075), (1.070, 0.022), (0.94, -0.022), (0.30, -0.150)),
    11: ((0.560, 0.476), (1.265, 0.125), (1.250, 0.066), (0.99, -0.024), (0.31, -0.112)),
    12: ((0.560, 0.470), (1.380, 0.135), (1.365, 0.080), (0.97, 0.000), (0.31, -0.100)),
    13: ((0.530, 0.482), (1.462, 0.145), (1.447, 0.099), (1.005, 0.005), (0.309, -0.128)),
    14: ((0.500, 0.480), (1.528, 0.160), (1.510, 0.110), (1.110, 0.012), (0.359, -0.189)),
    15: ((0.500, 0.490), (1.608, 0.200), (1.595, 0.135), (1.140, 0.016), (0.336, -0.225)),
    16: ((0.478, 0.494), (1.654, 0.263), (1.650, 0.125), (1.140, 0.012), (0.340, -0.315)),
    17: ((0.402, 0.478), (1.650, 0.300), (1.655, 0.115), (1.180, -0.080), (0.345, -0.345)),
    18: ((0.390, 0.447), (1.664, 0.308), (1.660, 0.107), (1.170, -0.180), (0.345, -0.338)),
    19: ((0.337, 0.416), (1.664, 0.311), (1.665, 0.110), (1.190, -0.175), (0.340, -0.345)),
    20: ((0.312, 0.377), None, (1.668, 0.105), (1.246, -0.150), (0.348, -0.354)),
    21: ((0.314, 0.364), None, (1.700, 0.108), (1.262, -0.108), (0.322, -0.305)),
    22: ((0.306, 0.351), None, (1.725, 0.087), (1.330, -0.085), (0.324, -0.255)),
    23: ((0.275, 0.326), None, (1.735, 0.031), (1.340, 0.018), (0.326, -0.224)),
    24: ((0.218, 0.277), None, (1.754, 0.059), (1.350, 0.002), (0.326, -0.174)),
    25: ((0.200, 0.215), None, (1.728, 0.037), (1.345, 0.006), (0.335, -0.137)),
    26: ((0.231, 0.162), None, (1.714, 0.012), (1.335, -0.034), (0.317, -0.125)),
}
# sections 20 to 26: the fin's stump is cut off between its inner foot and this outer top corner
FIN_FOOT = {20: ((1.633, 0.303), (1.695, 0.300)), 21: ((1.610, 0.295), (1.705, 0.290)),
            22: ((1.596, 0.283), (1.728, 0.275)), 23: ((1.588, 0.261), (1.742, 0.255)),
            24: ((1.576, 0.252), (1.763, 0.240)), 25: ((1.542, 0.234), (1.737, 0.225)),
            26: ((1.539, 0.196), (1.735, 0.190))}

STATIONS = [s for s, _ in SECTIONS]
DENSE = (26, 20, 6, 14, 14, 12)  # samples T-V, V-E1, E1-E2, E2-N1, N1-N2, N2-B
IT, IV, IE1, IE2, IN1, IN2, IB = [sum(DENSE[:k]) for k in range(7)]


def _nearest(p, q, lo=0):
    return min(range(lo, len(p)), key=lambda i: (p[i][0] - q[0]) ** 2 + (p[i][1] - q[1]) ** 2)


def _finer(p, step=0.004):
    out = [p[0]]
    for a, b in zip(p, p[1:]):
        n = max(1, int(math.hypot(b[0] - a[0], b[1] - a[1]) / step))
        out += [(lerp(a[0], b[0], k / n), lerp(a[1], b[1], k / n)) for k in range(1, n + 1)]
    return out


def _even(p, n, smooth):
    """n + 1 points evenly spaced along the line p; the tracing's steps smoothed out between them."""
    d = [0.0]
    for a, b in zip(p, p[1:]):
        d.append(d[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    out = []
    j = 0
    m = 4 * n
    for k in range(m + 1):
        t = d[-1] * k / m
        while j < len(d) - 2 and d[j + 1] < t:
            j += 1
        w = (t - d[j]) / ((d[j + 1] - d[j]) or 1.0)
        out.append((lerp(p[j][0], p[j + 1][0], w), lerp(p[j][1], p[j + 1][1], w)))
    for _ in range(smooth):
        out = [out[0]] + [tuple((a[c] + 2 * b[c] + e[c]) / 4 for c in (0, 1))
                          for a, b, e in zip(out, out[1:], out[2:])] + [out[-1]]
    return out[::4]


def _columns(k, line):
    p = _finer(line)
    v, e1, e2, n1, n2 = LANDMARKS[k]
    iv = _nearest(p, v)
    if k in FIN_FOOT:
        foot, corner = FIN_FOOT[k]
        i2 = _nearest(p, e2, iv)
        i_foot = _nearest(p[:i2], foot, iv)
        up = p[iv:i_foot + 1] + [corner]
        side = [corner, p[i2]]
    else:
        i1 = _nearest(p, e1, iv)
        i2 = _nearest(p, e2, i1)
        up, side = p[iv:i1 + 1], p[i1:i2 + 1]
    j1 = _nearest(p, n1, i2)
    j2 = _nearest(p, n2, j1)
    # under the body the root extension's flat underside continues over the intake (13) and across
    # the inside of the nacelle (14 to 26): a straight bridge
    bridge = [p[j1], p[j2]] if k >= 13 else p[j1:j2 + 1]
    out = []
    for q, n, sm in ((p[:iv + 1], DENSE[0], 6), (up, DENSE[1], 6), (side, DENSE[2], 1),
                     (p[i2:j1 + 1], DENSE[3], 6), (bridge, DENSE[4], 0), (p[j2:], DENSE[5], 4)):
        out += _even(_finer(q), n, sm)[:-1]
    b = p[-1]
    return out + [(0.0, b[1])]


COLUMNS = [_columns(k, line) for k, (_, line) in enumerate(SECTIONS, 1)]

# ----------------------------------------------------------------------------------------------
# Side view: top and bottom of the centreline, denser than the sections
# ----------------------------------------------------------------------------------------------
ZT = [(0.0, -0.130), (0.03, -0.085), (0.08, -0.045), (0.16, 0.005), (0.30, 0.072), (0.42, 0.120), (0.56, 0.168),
      (0.75, 0.249), (0.95, 0.320), (1.14, 0.376), (1.33, 0.426), (1.53, 0.476), (1.72, 0.522), (1.92, 0.569),
      (2.18, 0.631), (2.50, 0.706), (2.83, 0.790), (2.95, 0.828), (3.15, 0.945), (3.48, 1.130), (3.80, 1.290),
      (4.12, 1.365), (4.45, 1.385), (4.93, 1.356), (5.42, 1.280), (5.90, 1.196), (6.71, 1.060), (7.36, 0.950),
      (8.00, 0.850), (8.97, 0.728), (9.94, 0.605), (10.59, 0.532), (11.42, 0.466), (11.86, 0.413), (12.39, 0.323),
      (12.86, 0.225), (13.17, 0.177)]
ZB = [(0.0, -0.130), (0.03, -0.165), (0.08, -0.185), (0.27, -0.219), (0.56, -0.280), (0.85, -0.329), (1.14, -0.352),
      (1.43, -0.360), (1.80, -0.352), (1.963, -0.336)]
# canopy sill: half width over station; zero where the windscreen meets the nose
SILL = [(1.963, 0.150), (2.50, 0.110), (2.80, 0.060), (2.93, 0.0), (2.96, 0.100), (3.00, 0.165), (3.077, 0.245),
        (3.20, 0.290), (3.392, 0.322), (3.674, 0.353), (3.954, 0.384), (4.245, 0.386), (4.54, 0.382), (5.112, 0.354),
        (5.752, 0.262), (5.87, 0.246), (6.122, 0.228), (6.565, 0.195), (8.0, 0.150), (13.171, 0.090)]
S_NOSE, S_END = STATIONS[0], STATIONS[-1]
LOUVRE_S = (5.88, 7.02)
LOUVRE_X = (0.60, 1.08)


def _dense(s):
    """All dense columns at a station, the top line on the side view's."""
    if s >= S_NOSE:
        s = min(s, S_END)
        pts = columns_at(s, STATIONS, COLUMNS)
        zt = pchip(s, ZT)
    else:
        # the radome is round: the first section's landmarks keep their angles
        zt, zb = pchip(s, ZT), pchip(s, ZB)
        zc, r = (zt + zb) / 2, (zt - zb) / 2
        p1 = COLUMNS[0]
        z1, r1 = (p1[0][1] + p1[-1][1]) / 2, (p1[0][1] - p1[-1][1]) / 2
        w = blend(s, 1.2, S_NOSE)
        pts = []
        for x, z in p1:
            d = math.hypot(x, z - z1)
            k = lerp(1.0, d / r1, w)
            pts.append((x / d * r * k, zc + (z - z1) / d * r * k))
        zt = pts[0][1]
    dz = zt - pts[0][1]
    if abs(dz) > 1e-6:
        pts = [(x, z + dz * (1 - blend(j, 0, IV)) if j < IV else z) for j, (x, z) in enumerate(pts)]
    return pts


def _split(seg, xs):
    """Length fraction at which the (outward running) line first reaches the half width xs."""
    d = [0.0]
    for a, b in zip(seg, seg[1:]):
        d.append(d[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    for i, (a, b) in enumerate(zip(seg, seg[1:])):
        if b[0] >= xs > a[0] or (i == 0 and xs <= a[0]):
            t = 0.0 if b[0] == a[0] else min(max((xs - a[0]) / (b[0] - a[0]), 0.0), 1.0)
            return (d[i] + t * (d[i + 1] - d[i])) / d[-1]
    return 1.0


def _between(seg, f0, f1, n):
    """n + 1 points of the line between two length fractions."""
    d = [0.0]
    for a, b in zip(seg, seg[1:]):
        d.append(d[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    out, j = [], 0
    for k in range(n + 1):
        t = d[-1] * lerp(f0, f1, k / n)
        while j < len(d) - 2 and d[j + 1] < t:
            j += 1
        w = (t - d[j]) / ((d[j + 1] - d[j]) or 1.0)
        out.append((lerp(seg[j][0], seg[j + 1][0], w), lerp(seg[j][1], seg[j + 1][1], w)))
    return out


COUNTS = (9, 11, 3, 5, 6, 4, 8, 8, 6)  # T-S, S-V, V-L1, L1-L2, L2-E1, E1-E2, E2-N1, N1-N2, N2-B
KT, KS, KV, KL1, KL2, KE1, KE2, KN1, KN2, KB = [sum(COUNTS[:k]) for k in range(10)]


def half_section(s):
    """The body's half section at a station: KB + 1 points from the top to the bottom centre."""
    p = _dense(s)
    top, le = p[:IV + 1], p[IV:IE1 + 1]
    fs = _split(top, pchip(s, SILL))
    if abs(s - 2.93) < 1e-6:
        fs = 0.0
    sa = min(max(s, LOUVRE_S[0]), LOUVRE_S[1] + 0.3)
    q = le if sa == s else _dense(sa)[IV:IE1 + 1]
    f1, f2 = max(_split(q, LOUVRE_X[0]), 0.04), _split(q, LOUVRE_X[1])
    out = _between(top, 0.0, fs, COUNTS[0])[:-1] + _between(top, fs, 1.0, COUNTS[1])[:-1]
    out += _between(le, 0.0, f1, COUNTS[2])[:-1] + _between(le, f1, f2, COUNTS[3])[:-1]
    out += _between(le, f2, 1.0, COUNTS[4])[:-1]
    for a, b, n in ((IE1, IE2, COUNTS[5]), (IE2, IN1, COUNTS[6]), (IN1, IN2, COUNTS[7]), (IN2, IB, COUNTS[8])):
        out += _between(p[a:b + 1], 0.0, 1.0, n)[:-1]
    return out + [p[-1]]


_cache = {}


def half(s):
    k = round(s, 5)
    if k not in _cache:
        _cache[k] = half_section(s)
    return _cache[k]


def body_pt(s, j, side=1.0):
    x, z = half(s)[j]
    return (side * x, -s, z)


def body_x(s, z, jmax=None):
    """Largest half width of the body at a station and height."""
    h = half(s)
    best = 0.0
    for (x0, z0), (x1, z1) in zip(h, h[1:]):
        if min(z0, z1) <= z <= max(z0, z1) and abs(z1 - z0) > 1e-9:
            best = max(best, lerp(x0, x1, (z - z0) / (z1 - z0)))
    return best


def body_z(s, x, top=True):
    """Height of the body's skin at a station and half width."""
    h = half(s)
    x = abs(x)
    zs = [lerp(z0, z1, (x - x0) / (x1 - x0)) for (x0, z0), (x1, z1) in zip(h, h[1:])
          if min(x0, x1) - 1e-9 <= x <= max(x0, x1) + 1e-9 and abs(x1 - x0) > 1e-9]
    if not zs:
        return h[KE1][1] if top else h[KE2][1]
    return max(zs) if top else min(zs)


# ----------------------------------------------------------------------------------------------
# Nacelle: outer junction N1 - outer side - lowest point - inner side - inner junction N2
# ----------------------------------------------------------------------------------------------
NAC_FROM = 14
NAC_STATIONS = STATIONS[NAC_FROM - 1:]
NAC_N = 20  # segments on each side of the lowest point
# lowest point of the nacelle [side view]
ZN = [(6.71, -0.849), (6.87, -0.905), (7.0, -0.935), (7.2, -0.965), (7.5, -0.985), (8.0, -0.970), (9.0, -0.920),
      (10.1, -0.878), (11.0, -0.840), (12.05, -0.800), (12.5, -0.772), (13.0, -0.745), (13.171, -0.744)]


def _nacelle_columns(k, line):
    p = _finer(line)
    n1, n2 = LANDMARKS[k][3:]
    j1 = _nearest(p, n1, _nearest(p, LANDMARKS[k][2], _nearest(p, LANDMARKS[k][0])))
    j2 = _nearest(p, n2, j1)
    # the box of the intake (14 to 16) has a flat bottom: its middle is the landmark
    xm = {14: 0.80, 15: 0.785, 16: 0.77, 17: 0.76, 18: 0.77, 19: 0.77}.get(k)
    lo = min(range(j1, j2 + 1), key=lambda i: p[i][1])
    if xm is not None:
        lo = min((i for i in range(j1, j2 + 1) if p[i][1] < -0.6), key=lambda i: abs(p[i][0] - xm))
    return _even(p[j1:lo + 1], NAC_N, 8)[:-1] + _even(p[lo:j2 + 1], NAC_N, 8)


NAC_COLUMNS = [_nacelle_columns(k, line) for k, (_, line) in enumerate(SECTIONS, 1) if k >= NAC_FROM]


def nacelle_outline(s):
    """2 * NAC_N + 1 points from N1 round the bottom to N2; ahead of section 14 that section's shape."""
    q = min(max(s, NAC_STATIONS[0]), NAC_STATIONS[-1])
    pts = columns_at(q, NAC_STATIONS, NAC_COLUMNS)
    zmin = min(z for _, z in pts)
    want = pchip(s, ZN)
    return [(x, z + (want - zmin) * blend(-z, 0.25, -zmin)) for x, z in pts]
