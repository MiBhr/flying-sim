"""The skin of bristol_f2b: where every covered surface lies in the atlas, and what is painted there.

Each region is a flat projection of a surface, so ribs, tapes and stitches are drawn in metres at their
place on the aircraft (lib/skinkit.py). Port and starboard share a region, and so do the upper and the
lower wing. Everything is in the authoring datum frame of geom.py (s = -y, metres aft of the propeller
hub).

Taken from the plan (Rozwadowski, reference/Bristol_F2B_Fighter.jpg, 69.3 px/m): the ribs of the wings,
tailplane, elevators, fin and rudder, the riblets of the wing nose (two between each pair of ribs, to 13 %
of the chord), the uprights of the fuselage girder and the lacing along its longerons.
Assumed, as no source shows them (README "Surface"): the sag of the fabric between the ribs, width of
the tapes, pitch of the stitches, drain eyelets, and all fading, dirt, oil and soot.
"""

import math

import numpy as np

import geom as G
from lib.skinkit import MUD, OIL, SAG_M, TAPE_M, Atlas, Paint, band, noise, preview, sag, smooth

# --- structure read off the plan ---------------------------------------------------------------------
WING_RIBS = [(px - 455.0) / G.PX_M for px in
             (471, 501, 531, 557, 583, 609, 634, 660, 686, 712, 737.5, 762.5, 788, 814, 839)]
RIBLET_C = 0.13 * G.CHORD  # length of the nose riblets
STAB_RIBS = (0.57, 0.91, 1.26, 1.62)  # mean of the two sides
ELEV_RIBS = (0.57, 0.91, 1.22, 1.57, 1.87)
FIN_RIBS_S = [G.S(px) for px in (472.6, 494.4, 514.6)]  # vertical
RUDDER_RIBS = [((G.S(540.0), G.Z(103.1)), (G.S(575.0), G.Z(96.0))),
               ((G.S(538.6), G.Z(123.1)), (G.S(581.4), G.Z(118.1)))]
UPRIGHTS_S = [G.S(px) for px in (313.8, 360.0, 404.7, 447.6)]  # girder uprights aft of the observer

OLIVE = np.array((0.29, 0.27, 0.17))
LINEN = np.array((0.80, 0.76, 0.64))
GREY = np.array((0.60, 0.65, 0.68))


A = Atlas(2048, {
    # wings: a = span |x|, b = -distance behind the leading edge
    "wing_top": (1.0, 1.0, -0.02, 6.00, -1.68, 0.02),
    "wing_bottom": (1.0, 1.0, -0.02, 6.00, -1.68, 0.02),
    # fuselage: a = station, b = height (sides) or x (top, belly; half the scale across)
    "fus_side": (1.0, 1.0, 1.22, 6.98, -0.48, 0.77),
    "fus_top": (1.0, 0.5, 1.22, 6.98, -0.47, 0.47),
    "fus_belly": (1.0, 0.5, 1.22, 6.98, -0.47, 0.47),
    # tail: a = span |x| or station, b = station or height
    "tail_top": (0.77, 0.77, -0.02, 2.11, -7.74, -6.33),
    "tail_bottom": (0.77, 0.77, -0.02, 2.11, -7.74, -6.33),
    "fin": (0.77, 0.77, 5.60, 7.76, -0.45, 0.93),
    "cowl_side": (0.9, 0.9, 0.14, 1.26, -0.48, 0.75),
    "cowl_top": (0.9, 0.9, 0.14, 1.26, -0.47, 0.47),
    "cowl_belly": (0.63, 0.63, 0.14, 1.26, -0.47, 0.47),
    "wheel": (0.95, 0.95, -0.36, 0.36, -0.36, 0.36),
    "plain_olive": (0.2, 0.2, 0.0, 1.0, 0.0, 1.0),
    "plain_linen": (0.2, 0.2, 0.0, 1.0, 0.0, 1.0),
    "plain_grey": (0.2, 0.2, 0.0, 1.0, 0.0, 1.0),
})

# painted from the atlas; the markings only take their relief and roughness from it
SKIN_MATERIALS = ("Mat_Olive_Drab", "Mat_Linen", "Mat_Cowl_Grey", "Mat_Wheel_Cover")


def project(node, material, normal, centre):
    """The region a face lies in and the map from a datum point to its UV.

    `normal`, `centre`: of the face, datum frame. Whole faces go to one region, so none is torn."""
    n = node
    linen = material == "Mat_Linen"
    if n.startswith(("Wing_", "Aileron_")) or n == "Lower_Centre_Section":
        w = "Upper" if "_Upper" in n else "Lower"
        if n.endswith("_Markings"):
            linen = w == "Lower"  # under the lower wings, on top of the upper ones
        le = G.WINGS[w]["le_y"]
        r = A["wing_bottom" if linen else "wing_top"]
        return lambda p: r.uv(abs(p[0]), p[1] - le)
    if n.startswith(("Stab_H", "Elevator_")):
        r = A["tail_bottom" if linen else "tail_top"]
        return lambda p: r.uv(abs(p[0]), p[1])
    if n.startswith(("Stab_V", "Rudder")):
        r = A["fin"]
        return lambda p: r.uv(-p[1], p[2])
    if n == "Fuselage" or n.startswith("Fuselage_Markings"):
        if linen:
            r = A["fus_belly"]
        elif material == "Mat_Cowl_Grey" or normal[2] > 0.7:
            r = A["fus_top"]
        else:
            r = A["fus_side"]
            return lambda p: r.uv(-p[1], p[2])
        return lambda p: r.uv(-p[1], p[0])
    if n.startswith("Cowl_") and not n.startswith("Cowl_Details"):
        if abs(normal[2]) > 0.7:
            r = A["cowl_top" if normal[2] > 0 else "cowl_belly"]
            return lambda p: r.uv(-p[1], p[0])
        r = A["cowl_side"]
        return lambda p: r.uv(-p[1], p[2])
    if material == "Mat_Wheel_Cover":
        r = A["wheel"]
        cy, cz = -G.AXLE_S, G.AXLE_Z
        return lambda p: r.uv(p[1] - cy, p[2] - cz)
    r = A[{"Mat_Olive_Drab": "plain_olive", "Mat_Linen": "plain_linen"}.get(material, "plain_grey")]
    c = r.uv(0.5, 0.5)
    return lambda p: c


def _wing(bottom):
    part = "wing_bottom" if bottom else "wing_top"
    a, b = A[part].grid()
    c = -b  # distance behind the leading edge
    p = Paint(LINEN if bottom else OLIVE, 0.58 if bottom else 0.62, 0.0, a, b, 40 if bottom else 30)
    p.cloth(0.05 if bottom else 0.09)
    p.shade((0.03 if bottom else 0.05) * noise(a, b, 0.06, 1.6, p.seed + 5, 2))

    te = G.CHORD - np.array([G._corner(x, G.HALF, G.TIP_TE_A, G.tip_b()[1]) for x in a[0]])[None, :]
    le = np.array([G._corner(x, G.HALF, G.TIP_LE_A, G.tip_b()[0]) for x in a[0]])[None, :]
    ribs = [-WING_RIBS[0]] + WING_RIBS + [G.HALF]
    riblets = []
    for x0, x1 in zip(ribs, ribs[1:]):
        riblets += [x0, x0 + (x1 - x0) / 3, x0 + 2 * (x1 - x0) / 3]
    riblets.append(ribs[-1])
    nose = 1.0 - smooth(RIBLET_C * 0.8, RIBLET_C * 1.5, c - le)
    ends = smooth(0.0, 0.12, c - le) * smooth(0.0, 0.10, te - c)
    p.h -= SAG_M * ends * (sag(a, ribs) * (1 - nose) + sag(a, riblets) / 6 * nose)

    if bottom:
        # clear-doped linen lets the light through: spars and ribs show dark from below
        spar = sum(band(c - f * G.CHORD, 0.07, 0.05) for f in G.SPAR_C)
        rib = sum(band(a - x, 0.018, 0.022) for x in WING_RIBS)
        p.shade(-0.13 * np.clip(spar, 0, 1) - 0.16 * np.clip(rib, 0, 1))
    inside = smooth(-0.002, 0.004, c - le) * smooth(-0.002, 0.004, te - c)
    for x in WING_RIBS:
        p.tape(a - x, c, inside)
    p.tape(te - c - TAPE_M / 2)
    hinge = G.CHORD - G.AIL_C
    ail = smooth(G.AIL_X0 - 0.01, G.AIL_X0, a)
    p.tape(c - hinge + 0.03, None, ail)
    p.tape(c - hinge - 0.03, None, ail)
    # dirt where the ribs meet the trailing edge, wear along the leading edge
    p.shade(-0.10 * smooth(0.25, 0.0, te - c) * (0.6 + 0.4 * noise(a, b, 0.15, 0.4, p.seed + 7)))
    p.shade((-0.07 if bottom else 0.07) * smooth(0.10, 0.0, c - le) * (0.6 + 0.4 * noise(a, b, 0.08, 0.05, p.seed + 8)))
    if bottom:
        for x0, x1 in zip(WING_RIBS, WING_RIBS[1:]):  # drain eyelets
            d = np.hypot(a - (x0 + x1) / 2, te - c - 0.06)
            p.mix(np.array((0.45, 0.38, 0.22)), band(d, 0.018, 0.004), 0.4)
            p.mix(OIL, band(d, 0.008, 0.003), 0.9)
    else:
        p.mix(MUD, 0.10 * smooth(0.0, 0.8, noise(a, b, 0.7, 0.9, 38, 3)), 0.75)
    return part, p


def _fuselage(part):
    s, q = A[part].grid()
    belly, top = part == "fus_belly", part == "fus_top"
    p = Paint(LINEN if belly else OLIVE, 0.6, 0.0, s, q, {"fus_side": 50, "fus_top": 60, "fus_belly": 70}[part])
    p.cloth(0.08)
    if top:  # painted metal decking round the pilot; the observer's part and aft of it is fabric
        deck = 1.0 - smooth(2.695, 2.705, s)
        p.mix(GREY, deck, 0.45)
    fabric = smooth(G.COWL_S1, G.COWL_S1 + 0.06, s)
    if top:
        fabric = smooth(2.70, 2.76, s)

    st = s[0]
    zs = np.array([G.fus_zs(v) for v in st])[None, :]
    zb = np.array([G.fus_zb(v) + G.fus_bc(v) for v in st])[None, :]
    hw = np.array([G.fus_hw(v) for v in st])[None, :]
    frames = [G.COWL_S1, 1.80, 2.70, 3.20] + UPRIGHTS_S + [G.FUS_S1]
    lo, hi = (zb, zs) if part == "fus_side" else (-hw, hw)
    t = np.clip((q - lo) / (hi - lo), 0, 1)
    p.h -= SAG_M * fabric * np.minimum(sag(s, frames), 1.0) * 4 * t * (1 - t)
    # the girder shows through as soft lines
    for f in frames[1:-1]:
        p.shade((-0.06 if not belly else -0.12) * band(s - f, 0.03, 0.03) * fabric)

    if part == "fus_side":
        # lacing of the fabric along both longerons, aft of the observer [plan side view, serrated edges]
        for line, sign in ((zs - 0.035, 1.0), (zb + 0.035, -1.0)):
            w = smooth(3.30, 3.36, s) * (1.0 - smooth(6.70, 6.76, s))
            d = q - line
            p.lacing(d, s + sign * d * 0.5, w)
        p.tape(s - G.COWL_S1 - 0.03)
        # soot of the exhaust stubs and oil of the engine, carried aft
        back = np.clip(s - 1.1, 0, None)
        run = noise(s, q, 0.8, 0.03, 55, 3)
        soot = np.exp(-((q - 0.36 + 0.10 * back) / (0.05 + 0.05 * back)) ** 2) * np.exp(-back / 1.1)
        p.mix(OIL, 0.75 * soot * (0.7 + 0.5 * run), 0.75)
        oil = np.exp(-back / 1.6) * smooth(0.15, -0.35, q) * smooth(-0.1, 0.6, run)
        p.mix(OIL, 0.45 * oil, 0.32)
        p.specks(0.4 * smooth(-0.05, -0.40, q) * smooth(1.3, 1.9, s) * np.exp(-np.clip(s - 2.2, 0, None) / 1.8), 57)
        p.shade(-0.10 * smooth(0.05, 0.0, q - zb))
    if belly:
        run = noise(s, q, 1.0, 0.04, 75, 3)
        back = np.clip(s - 1.2, 0, None)
        p.mix(OIL, 0.75 * np.exp(-back / 1.8) * smooth(-0.35, 0.6, run) * smooth(0.45, 0.1, np.abs(q)), 0.35)
        p.specks(0.35 * np.exp(-np.clip(s - 2.0, 0, None) / 2.2), 77)
    if top:
        p.shade(-0.08 * smooth(0.1, 0.0, np.abs(s - 2.70)))
        p.mix(OIL, 0.35 * (1.0 - smooth(1.24, 1.9, s)) * smooth(0.0, 0.7, noise(s, q, 0.6, 0.04, 65)), 0.35)
    return part, p


def _tail(bottom):
    part = "tail_bottom" if bottom else "tail_top"
    a, b = A[part].grid()
    p = Paint(LINEN if bottom else OLIVE, 0.6, 0.0, a, b, 90 if bottom else 80)
    p.cloth(0.08)
    s = -b
    fixed = s < G.ELEV_HINGE_S
    half = G.STAB_HALF
    ss, se = [0.0, *STAB_RIBS, half], [0.0, *ELEV_RIBS, half]
    t = np.where(fixed, (s - G.STAB_ROOT_LE_S) / (G.ELEV_HINGE_S - G.STAB_ROOT_LE_S),
                 (s - G.ELEV_HINGE_S) / G.ELEV_CHORD)
    p.h -= SAG_M * np.where(fixed, sag(a, ss), sag(a, se)) * np.clip(4 * t * (1 - t), 0, 1) ** 0.5
    for ribs, side in ((STAB_RIBS, fixed), (ELEV_RIBS, ~fixed)):
        for x in ribs:
            if bottom:
                p.shade(-0.16 * band(a - x, 0.018, 0.022) * side)
            p.tape(a - x, s, side.astype(float))
    for d in (-0.03, 0.03):
        p.tape(s - G.ELEV_HINGE_S + d)
    return part, p


def _fin():
    s, z = A["fin"].grid()
    p = Paint(OLIVE, 0.6, 0.0, s, z, 100)
    p.cloth(0.08)
    fin = s < G.RUD_HINGE_S
    p.h -= SAG_M * fin * np.minimum(sag(s, [5.7, *FIN_RIBS_S, G.RUD_HINGE_S]), 1.0) * smooth(0.95, 0.6, z)
    for f in FIN_RIBS_S:
        p.tape(s - f, z, fin.astype(float))
    lines = []
    for (s0, z0), (s1, z1) in RUDDER_RIBS:
        k = (z1 - z0) / (s1 - s0)
        lines.append(z0 + k * (s - s0))
        p.tape((z - lines[-1]) / math.hypot(1, k), s, (~fin).astype(float))
    levels = [np.full(s.shape, 0.92), *lines, np.full(s.shape, -0.42)]
    for hi, lo in zip(levels, levels[1:]):
        t = np.clip((z - lo) / (hi - lo), 0, 1)
        p.h -= SAG_M * 4 * t * (1 - t) * (~fin) * smooth(0.0, 0.1, s - G.RUD_HINGE_S)
    for d in (-0.03, 0.03):
        p.tape(s - G.RUD_HINGE_S + d)
    return "fin", p


def _cowl(part):
    s, q = A[part].grid()
    p = Paint(GREY, 0.42, 0.0, s, q, {"cowl_side": 110, "cowl_top": 120, "cowl_belly": 130}[part])
    p.shade(0.05 * noise(s, q, 0.3, 0.3, p.seed, 4))
    p.h += 0.0007 * noise(s, q, 0.16, 0.16, p.seed + 1, 2)  # hand-beaten sheet
    p.rough += 0.10 * noise(s, q, 0.10, 0.10, p.seed + 2, 3)
    for f in (G.NOSE_S1, G.COWL_S1):
        p.shade(-0.22 * band(s - f, 0.010, 0.025))
    if part == "cowl_side":
        run = noise(s, q, 0.05, 0.5, p.seed + 3, 3)  # oil runs down from the cylinder banks
        p.mix(OIL, 0.5 * smooth(0.45, 0.62, s) * smooth(-0.35, 0.35, q) * smooth(0.1, 0.7, run), 0.3)
        p.mix(OIL, 0.35 * smooth(0.0, -0.45, q) * smooth(-0.1, 0.7, noise(s, q, 0.5, 0.05, p.seed + 4)), 0.35)
    elif part == "cowl_belly":
        p.mix(OIL, 0.45 * smooth(-0.3, 0.7, noise(s, q, 0.6, 0.05, p.seed + 4)), 0.35)
    else:
        p.mix(OIL, 0.3 * smooth(0.5, 0.9, s) * smooth(0.0, 0.7, noise(s, q, 0.4, 0.05, p.seed + 4)), 0.35)
    return part, p


def _wheel():
    y, z = A["wheel"].grid()
    d = np.hypot(y, z)
    p = Paint(OLIVE, 0.75, 0.0, y, z, 140)
    p.cloth(0.08)
    ang = np.arctan2(z, y)
    spokes = np.abs(np.sin(ang * 20))
    p.h -= 0.0012 * spokes * smooth(0.06, 0.14, d) * smooth(0.33, 0.28, d)  # fabric over the spokes
    p.shade(-0.12 * band(d - 0.31, 0.01, 0.02))
    p.mix(MUD, (0.25 + 0.75 * smooth(0.12, 0.34, d)) * smooth(-0.4, 0.7, noise(y, z, 0.12, 0.12, 143, 4)) * 0.8, 0.9)
    return "wheel", p


def _plain(part, base, rough):
    a, b = A[part].grid()
    return part, Paint(base, rough, 0.0, a, b, 1)


def build():
    """The three textures by name."""
    return A.assemble([
        _wing(False), _wing(True), _fuselage("fus_side"), _fuselage("fus_top"), _fuselage("fus_belly"),
        _tail(False), _tail(True), _fin(), _cowl("cowl_side"), _cowl("cowl_top"), _cowl("cowl_belly"),
        _wheel(), _plain("plain_olive", OLIVE, 0.62), _plain("plain_linen", LINEN, 0.6),
        _plain("plain_grey", GREY, 0.45)])


if __name__ == "__main__":  # quick look: python3 skin.py <folder>
    import sys

    preview(build(), sys.argv[1])
