"""The skin of fokker_ev_stec: where every covered surface lies in the atlas, and what is painted there.

Each region is a flat projection of a surface, so ribs, tapes and joints are drawn in metres at their
place on the aircraft (lib/skinkit.py). Port and starboard share a region. Everything is in the
authoring datum frame of geom.py (nose +Y, metres).

Taken from the plan (Luranc 1972, reference/plan_3view_luranc_1972.webp, 96 px/m): the ribs of the
tailplane and the elevators, and the joints of the wing's plywood skin at 1.02 m and 2.47 m of span.
Assumed, as no source shows them (README "Surface"): the uprights of the fuselage girder, the sag of the
fabric between them and between the ribs, width of the tapes, pitch of the stitches and nails, and all
fading, dirt, castor oil and soot.
"""

import math

import numpy as np

import geom as G
from lib import texgen as tg
from lib.skinkit import MUD, OIL, SAG_M, TAPE_M, Atlas, Paint, along, band, noise, preview, sag, smooth, tiled

# --- structure read off the plan ---------------------------------------------------------------------
PLY_JOINTS_X = (G.WING_CS_X, 2.47)
STAB_RIBS = (0.27, 0.55, 0.82)
ELEV_RIBS = (0.27, 0.55, 0.82, 1.11)
# --- assumed -----------------------------------------------------------------------------------------
UPRIGHTS_S = (2.75, 3.35, 3.95, 4.50, 4.95)

GREEN = np.array((0.27, 0.32, 0.23))
UNDER = np.array((0.62, 0.72, 0.78))
WHITE = np.array((0.90, 0.89, 0.84))
RED = np.array((0.78, 0.09, 0.12))
RUDDER_SPLIT_Z = 0.60  # red above, white below (geom.py)

A = Atlas(2048, {
    # wing: a = span |x|, b = -distance behind the leading edge of the centre section
    "wing_top": (1.0, 1.0, -0.02, 4.22, -1.53, 0.02),
    "wing_bottom": (1.0, 1.0, -0.02, 4.22, -1.53, 0.02),
    # fuselage: a = station, b = height (sides) or x (top, belly)
    "fus_side": (1.2, 1.2, 0.60, 5.35, -0.52, 0.72),
    "fus_top": (1.0, 1.0, 0.60, 5.35, -0.42, 0.42),
    "fus_belly": (1.0, 0.7, 0.60, 5.35, -0.42, 0.42),
    # cowling: unrolled round the thrust line (a = arc from the top, b = -station), and its front plate
    "cowl_ring": (0.9, 0.9, -1.62, 1.62, -0.68, -0.18),
    "cowl_front": (1.0, 1.0, -0.52, 0.52, -0.52, 0.52),
    # tail: a = span |x| or station, b = -station or height
    "tail": (1.0, 1.0, -0.02, 1.42, -5.71, -3.93),
    "fin": (1.0, 1.0, 4.24, 5.36, 0.38, 0.72),
    "rudder": (1.0, 1.0, 4.94, 5.89, -0.08, 1.13),
    "plain_green": (0.15, 0.15, 0.0, 1.0, 0.0, 1.0),
})

# painted from the atlas; the markings only take their relief and roughness from it
SKIN_MATERIALS = ("Mat_Lozenge", "Mat_Panel_Green", "Mat_Wing_Top", "Mat_Wing_Under", "Mat_Rudder_White",
                  "Mat_Rudder_Red")


def project(node, material, normal, centre):
    """The region a face lies in and the map from a datum point to its UV.

    `normal`, `centre`: of the face, datum frame. Whole faces go to one region, so none is torn."""
    n, marked = node, node.endswith("_Markings")
    if n.startswith(("Wing_", "Aileron_")) and "Cables" not in n:  # the markings are on the upper side
        r = A["wing_bottom" if material == "Mat_Wing_Under" else "wing_top"]
        return lambda p: r.uv(abs(p[0]), p[1] - G.WING_LE_Y)
    if n == "Axle_Fairing":  # painted like the wing: borrows a clean part of it
        r = A["wing_top"]
        return lambda p: r.uv(abs(p[0]) + 0.1, p[1] - G.AXLE_Y - 0.7)
    if n.startswith(("Stab_H", "Elevator_")):
        r = A["tail"]
        return lambda p: r.uv(abs(p[0]), p[1])
    if n == "Stab_V" or n == "Rudder":
        r = A["fin" if n == "Stab_V" else "rudder"]
        return lambda p: r.uv(-p[1], p[2])
    if n in ("Fuselage", "Fuselage_Markings"):
        if not marked and abs(normal[2]) > 0.7:
            r = A["fus_top" if normal[2] > 0 else "fus_belly"]
            return lambda p: r.uv(-p[1], p[0])
        r = A["fus_side"]
        return lambda p: r.uv(-p[1], p[2])
    if n == "Cowling":
        if abs(normal[1]) > 0.7:
            r = A["cowl_front"]
            return lambda p: r.uv(p[0], p[2])
        r = A["cowl_ring"]
        mid = math.atan2(centre[0], centre[2])

        def unrolled(p):
            turn = math.atan2(p[0], p[2]) - mid
            return r.uv((mid + (turn + math.pi) % (2 * math.pi) - math.pi) * G.COWL_R, p[1])
        return unrolled
    c = A["plain_green"].uv(0.5, 0.5)
    return lambda p: c


def _cloth(part, seed):
    """Printed lozenge fabric under clear dope."""
    a, b = A[part].grid()
    p = Paint(tiled(tg.lozenge(1024), a, b, 1.0), 0.62, 0.0, a, b, seed)
    p.cloth(0.07)
    return p


def _wing(under):
    part = "wing_bottom" if under else "wing_top"
    a, b = A[part].grid()
    c = -b
    base = UNDER if under else tiled(tg.streaked(512, (0.33, 0.37, 0.25), (0.035, 0.04, 0.03), 11), a, b, 1.2)
    p = Paint(base, 0.50, 0.0, a, b, 40 if under else 30)
    p.sheet(0.05, waves=0.0008)  # plywood skin: no sag between the ribs
    p.shade(0.05 * noise(a, b, 0.9, 0.9, p.seed + 4, 4))
    le = along(a, lambda x: G.WING_LE_Y - G.wing_le(min(x, G.HALF_SPAN)))
    te = along(a, lambda x: G.WING_LE_Y - G.wing_te(min(x, G.HALF_SPAN)))
    inside = smooth(-0.002, 0.004, c - le) * smooth(-0.002, 0.004, te - c)
    for x in PLY_JOINTS_X:  # strips of fabric doped over the joints
        p.tape(a - x, None, inside, 0.05)
        for d in (-0.016, 0.016):
            p.rivets(a - x + d, c, 0.05, inside)
    hinge = te - along(a, lambda x: np.interp(x, (G.AIL_X0, G.AIL_X1), (G.AIL_CHORD_IN, G.AIL_CHORD_OUT)))
    ail = smooth(G.AIL_X0 - 0.01, G.AIL_X0, a) * (1 - smooth(G.AIL_X1, G.AIL_X1 + 0.01, a))
    p.shade(-0.12 * band(c - hinge, 0.02, 0.03) * ail)
    p.edges(c, le, te, -0.07 if under else 0.07)
    if under:  # castor oil thrown back by the rotary engine
        p.streaks_b(0.45 * np.exp(-a / 0.45), 47)
    else:
        p.mix(MUD, 0.08 * smooth(0.0, 0.8, noise(a, b, 0.7, 0.9, 38, 3)), 0.75)
    return part, p


def _fuselage(part):
    belly, top = part == "fus_belly", part == "fus_top"
    p = _cloth(part, {"fus_side": 70, "fus_top": 80, "fus_belly": 90}[part])
    s, q = p.a, p.b
    edge = -G.COCKPIT_YC if top else 1.30  # sheet metal ahead of here (geom.py)
    metal = 1.0 - smooth(edge - 0.004, edge + 0.004, s)
    p.mix(GREEN, metal, 0.45, 0.05)
    lo = along(s, (lambda v: G.fus_zb(-v)) if not (top or belly) else (lambda v: -G.fus_hw(-v)))
    hi = along(s, (lambda v: G.fus_zt(-v)) if not (top or belly) else (lambda v: G.fus_hw(-v)))
    t = np.clip((q - lo) / np.maximum(hi - lo, 0.02), 0, 1)
    p.h -= SAG_M * (1 - metal) * np.minimum(sag(s, [edge, *UPRIGHTS_S, -G.Y_STERN]), 1.0) * 4 * t * (1 - t)
    for f in UPRIGHTS_S:
        p.shade(-0.05 * band(s - f, 0.03, 0.03))
    if not top:
        p.tape(s - edge - 0.03)
    back = np.clip(s - 0.6, 0, None)
    if belly:
        p.streaks(0.75 * np.exp(-back / 2.2) * smooth(0.42, 0.1, np.abs(q)), 95, long=1.0, rough=0.28)
        p.specks(0.35 * np.exp(-np.clip(s - 1.2, 0, None) / 2.2), 97)
    elif top:
        p.streaks(0.25 * np.exp(-back / 0.8), 85)
    else:
        for line in (hi, lo + 0.02):
            p.shade(-0.06 * band(q - line, 0.02, 0.03))
        p.streaks(0.60 * np.exp(-back / 1.8) * smooth(0.15, -0.35, q), 76, rough=0.28)
        p.specks(0.40 * smooth(-0.05, -0.45, q) * np.exp(-np.clip(s - 1.4, 0, None) / 1.8), 77)
    return part, p


def _cowl(part):
    a, b = A[part].grid()
    p = Paint(GREEN, 0.42, 0.1, a, b, 110 if part == "cowl_ring" else 120)
    p.sheet(0.07)
    if part == "cowl_ring":
        low = smooth(0.5, 1.4, np.abs(a))
        p.streaks_b(0.25 + 0.45 * low, 114)
    else:
        d = np.hypot(a, b)
        p.streaks_b(0.35 * smooth(0.2, -0.4, b), 124)
        p.shade(-0.15 * band(d - 0.44, 0.01, 0.03))
        p.rivets(d - 0.41, np.arctan2(b, a) * 0.41, 0.06)
    return part, p


def _tail():
    p = _cloth("tail", 140)
    a, s = p.a, -p.b
    hinge, xs = -G.ELEV_HINGE_Y, G.STAB_HALF_SPAN_FIXED
    fixed = (s < hinge).astype(float)
    p.covering(a, [0.0, *STAB_RIBS, xs], s, -G.STAB_ROOT_LE_Y, hinge, fixed)
    p.covering(a, [0.0, *ELEV_RIBS, G.ELEV_TIP_X], s, hinge, -G.ELEV_TE_Y, 1 - fixed)
    for d in (-0.03, 0.03):
        p.tape(s - hinge + d)
    return "tail", p


def _fin():
    p = _cloth("fin", 160)
    hinge = -G.RUD_HINGE_Y
    p.h -= SAG_M * smooth(4.3, 4.9, p.a) * smooth(0.0, 0.10, hinge - p.a) * smooth(0.38, 0.5, p.b)
    p.tape(hinge - 0.03 - p.a)
    return "fin", p


def _rudder():
    s, z = A["rudder"].grid()
    p = Paint(WHITE, 0.62, 0.0, s, z, 170)
    p.mix(RED, smooth(RUDDER_SPLIT_Z - 0.002, RUDDER_SPLIT_Z + 0.002, z))
    p.cloth(0.05)
    hinge = -G.RUD_HINGE_Y
    r = np.hypot((s - hinge - 0.15) / 0.36, (z - 0.60) / 0.48)
    p.h -= SAG_M * np.clip(1 - r * r, 0, 1)
    p.tape(s - hinge - 0.03)
    p.mix(MUD, 0.30 * smooth(0.5, 0.0, z) * smooth(-0.3, 0.6, noise(s, z, 0.2, 0.2, 173)), 0.8)
    p.shade(-0.10 * smooth(0.8, 1.05, r))
    return "rudder", p


def _plain():
    a, b = A["plain_green"].grid()
    return "plain_green", Paint(GREEN, 0.48, 0.05, a, b, 1)


def build():
    """The three textures by name."""
    return A.assemble([
        _wing(False), _wing(True), _fuselage("fus_side"), _fuselage("fus_top"), _fuselage("fus_belly"),
        _cowl("cowl_ring"), _cowl("cowl_front"), _tail(), _fin(), _rudder(), _plain()])


if __name__ == "__main__":  # quick look: python3 skin.py <folder>
    import sys

    preview(build(), sys.argv[1])
