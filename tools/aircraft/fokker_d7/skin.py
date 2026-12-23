"""The skin of fokker_d7: where every covered surface lies in the atlas, and what is painted there.

Each region is a flat projection of a surface, so ribs, tapes and seams are drawn in metres at their
place on the aircraft (lib/skinkit.py). Port and starboard share a region. Everything is in the
authoring datum frame of geom.py (s = -y, metres aft of the propeller hub).

Taken from the plan (Luranc 1975, reference/Fokker_D-VII_plany1.jpg and plany2.jpg, 95 px/m): the ribs
of both wings, the tailplane and the elevators, the toothed plywood of the upper wing's nose, the frames
of the fuselage girder and the lacing along the middle of the belly.
Assumed, as no source shows them (README "Surface"): the sag of the fabric between the ribs, width of the
tapes, pitch of the stitches, and all fading, dirt, oil and soot.
"""

import numpy as np

import geom as G
import textures
from lib.skinkit import MUD, OIL, SAG_M, SOOT, TAPE_M, Atlas, Paint, along, band, noise, preview, sag, smooth, tiled

# --- structure read off the plan ---------------------------------------------------------------------
UP_RIBS = [0.147 + 0.302 * k for k in range(14)]
LO_RIBS = [0.316 + 0.3025 * k for k in range(11)]
PLY_C, PLY_TOOTH = 0.15, 0.11  # plywood of the upper nose: behind the leading edge, and its teeth at the ribs
STAB_RIBS = (0.26, 0.54, 0.83)
ELEV_RIBS = (0.26, 0.55, 0.84, 1.13)
FRAMES_S = (2.96, 3.60, 4.33, 5.02, 5.60)  # girder uprights aft of the cockpit

OLIVE = np.array((0.33, 0.35, 0.22))

A = Atlas(2048, {
    # wings: a = span |x|, b = -distance behind the leading edge
    "up_top": (1.0, 1.0, -0.02, 4.47, -1.62, 0.02),
    "up_bottom": (1.0, 1.0, -0.02, 4.47, -1.62, 0.02),
    "lo_top": (1.0, 1.0, -0.02, 3.52, -1.22, 0.02),
    "lo_bottom": (1.0, 1.0, -0.02, 3.52, -1.22, 0.02),
    # fuselage: a = station, b = height (sides) or x (top, belly)
    "fus_side": (1.0, 1.0, 1.60, 6.45, -0.47, 0.66),
    "fus_top": (1.0, 0.6, 1.60, 6.45, -0.40, 0.40),
    "fus_belly": (1.0, 0.6, 1.60, 6.45, -0.40, 0.40),
    "cowl_side": (1.0, 1.0, 0.19, 1.64, -0.46, 0.62),
    "cowl_top": (0.8, 0.8, 0.19, 1.64, -0.40, 0.40),
    "cowl_belly": (0.7, 0.7, 0.19, 1.64, -0.40, 0.40),
    # tail: a = span |x| or station, b = station or height
    "tail_top": (0.85, 0.85, -0.02, 1.55, -6.83, -5.05),
    "tail_bottom": (0.85, 0.85, -0.02, 1.55, -6.83, -5.05),
    "fin": (0.85, 0.85, 5.15, 7.01, -0.21, 1.15),
    "wheel": (0.9, 0.9, -0.36, 0.36, -0.36, 0.36),
    "plain_olive": (0.15, 0.15, 0.0, 1.0, 0.0, 1.0),
})

# painted from the atlas; the markings only take their relief and roughness from it
SKIN_MATERIALS = ("Mat_Lozenge", "Mat_Lozenge_Under", "Mat_Olive", "Mat_Wheel_Cover")


def project(node, material, normal, centre):
    """The region a face lies in and the map from a datum point to its UV.

    `normal`, `centre`: of the face, datum frame. Whole faces go to one region, so none is torn."""
    n, marked = node, node.endswith("_Markings")
    if n.startswith(("Wing_", "Aileron_Upper")) and "Horn" not in n:
        w = "Upper" if "_Upper" in n else "Lower"
        under = centre[2] < G.chord_line_z(w, centre[0], centre[1]) if marked else material == "Mat_Lozenge_Under"
        r = A[("up_" if w == "Upper" else "lo_") + ("bottom" if under else "top")]
        le = G.WINGS[w]["le_y"]
        return lambda p: r.uv(abs(p[0]), p[1] - le)
    if n.startswith(("Stab_H", "Elevator_")) and "Horn" not in n:
        r = A["tail_bottom" if material == "Mat_Lozenge_Under" else "tail_top"]
        return lambda p: r.uv(abs(p[0]), p[1])
    if n.startswith(("Stab_V", "Rudder")) and n != "Rudder_Horn":
        r = A["fin"]
        return lambda p: r.uv(-p[1], p[2])
    if n == "Fuselage" or n.startswith(("Fuselage_Markings", "Cowl_")):
        part = "cowl_" if n.startswith("Cowl_") else "fus_"
        if not marked and abs(normal[2]) > 0.7:
            r = A[part + ("top" if normal[2] > 0 else "belly")]
            return lambda p: r.uv(-p[1], p[0])
        r = A[part + "side"]
        return lambda p: r.uv(-p[1], p[2])
    if material == "Mat_Wheel_Cover":
        r = A["wheel"]
        return lambda p: r.uv(p[1] + G.AXLE_S, p[2] - G.AXLE_Z)
    c = A["plain_olive"].uv(0.5, 0.5)
    return lambda p: c


def _cloth(part, under, seed):
    """Printed lozenge fabric under clear dope."""
    a, b = A[part].grid()
    print_ = textures.lozenge(1024, textures.LOZ_LOWER if under else textures.LOZ_UPPER, 6 if under else 5)
    p = Paint(tiled(print_, a, b, 1.0), 0.62, 0.0, a, b, seed)
    p.cloth(0.07)
    return p


def _wing(w, under):
    part = ("up_" if w == "Upper" else "lo_") + ("bottom" if under else "top")
    p = _cloth(part, under, {"up_top": 30, "up_bottom": 40, "lo_top": 50, "lo_bottom": 60}[part])
    a, b, c = p.a, p.b, -p.b
    chord, half = G.WINGS[w]["chord"], G.WINGS[w]["half"]
    le = along(a, lambda x: G.WINGS[w]["le_y"] - G.wing_le(w, min(x, half)))
    te = along(a, lambda x: G.WINGS[w]["le_y"] - G.wing_te(w, min(x, half)))
    ribs = [-UP_RIBS[0], *UP_RIBS, G.AIL_HORN_X] if w == "Upper" else [0.0, *LO_RIBS, half]
    stiff = 1.0
    if w == "Upper":  # plywood nose, its edge toothed: a tooth reaches back over every rib
        d = np.min([np.abs(a - x) for x in ribs[1:-1]], axis=0) / 0.151
        edge = PLY_C + PLY_TOOTH * np.clip(1 - d, 0, 1)
        stiff = smooth(-0.02, 0.05, c - le - edge)
        p.h += 0.0008 * (1 - smooth(-0.004, 0.004, c - edge))
        p.shade(-0.05 * band(c - edge, 0.006, 0.012))
    p.covering(a, ribs, c, le, te, stiff)
    p.tape(te - c - TAPE_M / 2)
    if w == "Upper":
        ail = smooth(G.AIL_X0 - 0.01, G.AIL_X0, a)
        hinge = te - along(a, G.ail_chord)
        for d in (-0.03, 0.03):
            p.tape(c - hinge + d, None, ail)
    p.edges(c, le, te, -0.07 if under else 0.06)
    if not under:
        p.mix(MUD, 0.10 * smooth(0.0, 0.8, noise(a, b, 0.7, 0.9, p.seed + 9, 3)), 0.75)
    if w == "Lower":  # mud from the wheels and the propeller blast at the root
        p.specks(0.35 * smooth(1.3, 0.4, a) * smooth(0.0, 0.5, c / chord + 0.2), p.seed + 10)
    return part, p


def _fuselage(part):
    belly, top = part == "fus_belly", part == "fus_top"
    p = _cloth(part, belly, {"fus_side": 70, "fus_top": 80, "fus_belly": 90}[part])
    s, q = p.a, p.b
    fabric = smooth(G.COWL_S1, G.COWL_S1 + 0.06, s)
    if top:  # sheet metal deck ahead of the cockpit
        deck = 1.0 - smooth(G.DECK_S1 - 0.005, G.DECK_S1 + 0.005, s)
        p.mix(OLIVE, deck, 0.5)
        fabric = 1.0 - deck
    lo = along(s, G.fus_zb if not (top or belly) else lambda v: -G.fus_hw(v))
    hi = along(s, G.fus_zs if not (top or belly) else G.fus_hw)
    t = np.clip((q - lo) / (hi - lo), 0, 1)
    frames = [G.COWL_S1, *FRAMES_S, G.RUD_HINGE_S]
    p.h -= SAG_M * fabric * np.minimum(sag(s, frames), 1.0) * 4 * t * (1 - t)
    for f in FRAMES_S:
        p.shade(-0.05 * band(s - f, 0.03, 0.03) * fabric)
    back = np.clip(s - 1.5, 0, None)
    if belly:
        p.lacing(q, s, smooth(2.80, 2.86, s) * (1.0 - smooth(6.15, 6.2, s)))
        p.streaks(0.70 * np.exp(-back / 1.8) * smooth(0.40, 0.1, np.abs(q)), 95, long=1.0)
        p.specks(0.35 * np.exp(-np.clip(s - 2.0, 0, None) / 2.2), 97)
    elif top:
        p.streaks(0.30 * np.exp(-back / 0.8), 85)
    else:
        p.tape(s - G.COWL_S1 - 0.03)
        for line in (hi, lo + 0.02):
            p.shade(-0.06 * band(q - line, 0.02, 0.03))
        run = noise(s, q, 0.8, 0.03, 75, 3)
        soot = np.exp(-((q - 0.30) / (0.05 + 0.06 * back)) ** 2) * np.exp(-back / 1.2)
        p.mix(SOOT, 0.55 * soot * (0.7 + 0.5 * run), 0.75)
        p.streaks(0.45 * np.exp(-back / 1.6) * smooth(0.10, -0.35, q), 76)
        p.specks(0.40 * smooth(-0.05, -0.40, q) * np.exp(-np.clip(s - 2.4, 0, None) / 1.8), 77)
    return part, p


def _cowl(part):
    s, q = A[part].grid()
    p = Paint(OLIVE, 0.50, 0.15, s, q, {"cowl_side": 110, "cowl_top": 120, "cowl_belly": 130}[part])
    p.sheet(0.07)
    for f in (G.NOSE_S1, G.COWL_S1):
        p.shade(-0.20 * band(s - f, 0.008, 0.02))
    if part == "cowl_side":
        run = noise(s, q, 0.05, 0.5, p.seed + 3, 3)  # water and oil run down from the engine
        p.mix(OIL, 0.45 * smooth(0.42, 0.60, s) * smooth(-0.35, 0.35, q) * smooth(0.1, 0.7, run), 0.3)
        p.streaks(0.35 * smooth(0.0, -0.40, q), p.seed + 4, long=0.5)
    else:
        p.streaks(0.40 if part == "cowl_belly" else 0.25 * smooth(0.4, 0.9, s), p.seed + 4, long=0.5)
    return part, p


def _tail(under):
    part = "tail_bottom" if under else "tail_top"
    p = _cloth(part, under, 150 if under else 140)
    a, s = p.a, -p.b
    fixed = (s < G.ELEV_HINGE_S).astype(float)
    p.covering(a, [0.0, *STAB_RIBS, G.STAB_TIP_X], s, G.STAB_ROOT_LE_S, G.ELEV_HINGE_S, fixed)
    p.covering(a, [0.0, *ELEV_RIBS, G.ELEV_TIP_X], s, G.ELEV_HINGE_S, G.ELEV_HINGE_S + G.ELEV_CHORD, 1 - fixed)
    for d in (-0.03, 0.03):
        p.tape(s - G.ELEV_HINGE_S + d)
    return part, p


def _fin():
    p = _cloth("fin", False, 160)
    s, z = p.a, p.b
    # steel-tube outlines without ribs drawn on the plan: one dished field each
    r = np.hypot((s - 6.58) / 0.40, (z - 0.48) / 0.62)
    p.h -= SAG_M * np.clip(1 - r * r, 0, 1) * smooth(0.0, 0.08, s - G.RUD_HINGE_S)
    p.h -= SAG_M * smooth(5.3, 5.9, s) * smooth(0.0, 0.10, G.RUD_HINGE_S - s) * smooth(0.36, 0.5, z)
    for d in (-0.03, 0.03):
        p.tape(s - G.RUD_HINGE_S + d)
    p.specks(0.25 * smooth(0.3, -0.2, z), 167)
    return "fin", p


def _wheel():
    y, z = A["wheel"].grid()
    d = np.hypot(y, z)
    p = Paint(OLIVE, 0.75, 0.0, y, z, 170)
    p.cloth(0.08)
    p.h -= 0.0012 * np.abs(np.sin(np.arctan2(z, y) * 20)) * smooth(0.06, 0.14, d) * smooth(0.33, 0.28, d)
    p.shade(-0.12 * band(d - 0.31, 0.01, 0.02))
    p.mix(MUD, 0.8 * (0.25 + 0.75 * smooth(0.12, 0.34, d)) * smooth(-0.4, 0.7, noise(y, z, 0.12, 0.12, 173, 4)), 0.9)
    return "wheel", p


def _plain():
    a, b = A["plain_olive"].grid()
    return "plain_olive", Paint(OLIVE, 0.55, 0.0, a, b, 1)


def build():
    """The three textures by name."""
    return A.assemble([
        _wing("Upper", False), _wing("Upper", True), _wing("Lower", False), _wing("Lower", True),
        _fuselage("fus_side"), _fuselage("fus_top"), _fuselage("fus_belly"),
        _cowl("cowl_side"), _cowl("cowl_top"), _cowl("cowl_belly"),
        _tail(False), _tail(True), _fin(), _wheel(), _plain()])


if __name__ == "__main__":  # quick look: python3 skin.py <folder>
    import sys

    preview(build(), sys.argv[1])
