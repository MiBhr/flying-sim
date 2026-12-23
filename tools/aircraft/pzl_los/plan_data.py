"""Measurements of the PZL.37B Łoś, read from the book plan and scaled to the published size.

The plan draws the aircraft 13.24 m long and 18.08 m across; the published figures are 12.92 m and 17.93 m.
Tables are written in the metres of the plan's own scale bar and converted here: `st` for stations (aft of
the tip of the nose), `la` for widths and heights. Height 0 is the axis of the rear fuselage and tailplane.
"""

K_S, K_L = 0.976, 0.9917


def st(v):
    return v * K_S


def la(v):
    return v * K_L


def _sl(rows):
    return [(st(a), *(la(b) for b in r)) for a, *r in rows]


def _ls(rows):
    return [(la(a), *(st(b) for b in r)) for a, *r in rows]


# ---- fuselage: station -> top, bottom, half width ----------------------------------------------------
# the top includes the pilot's canopy (from 2.36) and the gunner's shield (to 7.27); behind it the back
# falls to a deck, whose height is a table of its own
FUS_TOP = _sl([(0, 0.006), (0.02, 0.136), (0.05, 0.20), (0.1, 0.291), (0.2, 0.378), (0.3, 0.469), (0.4, 0.530), (0.5, 0.581), (0.6, 0.625),
               (0.8, 0.693), (1, 0.744), (1.2, 0.783), (1.5, 0.825), (1.8, 0.857), (2, 0.872), (2.25, 0.884), (2.36, 0.905), (2.4, 0.965),
               (2.5, 1.036), (2.6, 1.107), (2.7, 1.135), (3, 1.136), (3.3, 1.145), (3.5, 1.165), (4, 1.170), (4.5, 1.167), (5, 1.158),
               (5.5, 1.141), (6, 1.112), (6.5, 1.080), (6.9, 1.050), (7.2, 1.004), (7.7, 0.880), (8.2, 0.740), (8.6, 0.632), (9, 0.587),
               (9.5, 0.523), (10, 0.460), (10.5, 0.404), (11, 0.341), (11.5, 0.281), (12, 0.218), (12.5, 0.155), (12.9, 0.09), (13.2, 0.035), (13.24, 0.012)])
FUS_BOT = _sl([(0, -0.006), (0.02, -0.141), (0.05, -0.214), (0.1, -0.32), (0.2, -0.433), (0.3, -0.509), (0.4, -0.568), (0.5, -0.621),
               (0.6, -0.667), (0.8, -0.736), (1, -0.788), (1.2, -0.822), (1.5, -0.861), (1.8, -0.884), (2, -0.894), (2.25, -0.905), (2.5, -0.913),
               (3, -0.921), (3.5, -0.923), (4, -0.919), (4.5, -0.912), (5, -0.902), (5.5, -0.881), (6, -0.857), (6.5, -0.827), (7, -0.797),
               (7.5, -0.763), (8, -0.723), (8.5, -0.67), (9, -0.62), (9.5, -0.572), (10, -0.521), (10.5, -0.462), (11, -0.398), (11.5, -0.325),
               (12, -0.242), (12.5, -0.150), (12.9, -0.070), (13.2, -0.020), (13.24, -0.006)])
FUS_HW = _sl([(0, 0.006), (0.02, 0.085), (0.05, 0.115), (0.1, 0.155), (0.2, 0.225), (0.3, 0.288), (0.4, 0.333), (0.5, 0.369), (0.6, 0.397), (0.8, 0.438),
              (1, 0.466), (1.25, 0.495), (1.5, 0.519), (1.75, 0.543), (2, 0.563), (2.5, 0.580), (3, 0.585), (4, 0.584), (5, 0.580), (5.5, 0.573),
              (6, 0.561), (6.5, 0.544), (7, 0.524), (7.5, 0.503), (8, 0.477), (8.3, 0.456), (8.6, 0.432), (9, 0.403), (9.5, 0.368), (10, 0.330),
              (10.5, 0.286), (11, 0.239), (11.5, 0.190), (12, 0.138), (12.5, 0.086), (12.9, 0.045), (13.2, 0.012), (13.24, 0.004)])
# the top without the canopy's step: from it the height of the greatest width is taken
FUS_SPINE = [r for r in FUS_TOP if not 2.3 * K_S < r[0] < 3.7 * K_S]
DECK = _sl([(7.0, 0.684), (7.3, 0.684), (7.5, 0.690), (7.7, 0.700), (8, 0.695), (8.3, 0.672), (8.6, 0.650), (9, 0.72)])  # behind the shield; no effect from 8.6 on
WIDEST = 0.47  # the greatest width lies this part of the depth below the top (section M-M)

NOSE_FRAMES = tuple(st(s) for s in (0.19, 0.77, 1.30, 1.86))
CHIN_Z = la(-0.62)
SCREEN = (st(2.36), st(2.67))
CANOPY = tuple(st(s) for s in (2.70, 3.14, 3.55))
CANOPY_Z = (la(0.63), la(1.03))
SHIELD = (st(6.78), st(7.27))
PIT = (st(7.27), st(7.66))
TUB = (st(8.58), st(9.61))  # ventral gunner's tub
MAST_S = st(3.64)
MAST_TOP = la(1.70)

# ---- wing ---------------------------------------------------------------------------------------------
SPAN = 17.93
HALF = SPAN / 2
WING_AREA_REF = 53.51  # published; the outline of the plan outside the fuselage
CENTRE_X = la(2.45)  # straight centre section of the leading edge
JOINT_X = la(3.10)
TIP_JOINT_X = la(8.45)
LE0, LE_SLOPE = st(3.156), 0.0893 * K_S / K_L
TE2, TE_SLOPE = st(7.12), 0.158 * K_S / K_L  # straight part of the trailing edge: at x = 2 m, and its sweep
FILLET = _ls([(0.4, 8.75), (0.5, 8.52), (0.6, 8.33), (0.7, 8.18), (0.8, 8.03), (1, 7.76), (1.25, 7.51), (1.5, 7.32), (1.75, 7.195), (2, 7.12)])
TIP_S = st(4.65)
TIP_LE_X0, TIP_TE_X0 = la(7.5), la(6.3)
WING_Z0 = la(-0.325)  # height of the leading edge of the centre section
INCIDENCE = 2.0
DIHEDRAL = 1.5  # of the leading edge outside the joint; the chord line rises 1.4
TC_ROOT, TC_TIP = 0.142, 0.130
UPPER, CAMBER_AT = 0.095, 0.40  # aerofoil No. 743: height over the chord line, place of the greatest thickness

SLAT_IN, SLAT_OUT = (la(3.67), la(5.64)), (la(5.87), la(8.04))
SLAT_C = [(la(3.67), 0.37), (la(8.04), 0.22)]  # their chord, m
AILERON_X = (la(5.78), la(8.45))
AILERON_HINGE = ((la(5.78), st(5.88)), (la(8.45), st(5.47)))
AILERON_TAB_X = (la(5.78), la(6.97))
FLAP_IN_X, FLAP_OUT_X = (la(0.62), la(1.93)), (la(1.93), la(5.78))
FLAP_HINGE = [(la(0.62), st(6.53)), (la(1.93), st(6.53)), (la(3.1), st(6.42)), (la(5.78), st(5.94))]
FLAP_IN_TE = st(7.10)
WALKWAY = (la(0.65), la(0.92), st(3.6), st(7.9))  # right wing
WING_CELLS = [(la(a), la(b)) for a, b in ((0.60, 0.905), (0.935, 1.245), (1.275, 1.59), (1.62, 1.93))]
BOMB_S = (st(3.75), st(5.44))
BODY_BAY_HW = la(0.39)
COOLER_X = ((la(0.90), la(1.18)), (la(1.24), la(1.62)))

# ---- nacelles and power --------------------------------------------------------------------------------
NAC_X = la(2.50)
THRUST_Z = la(-0.45)
PROP_S = st(1.76)
PROP_D = 3.50
SPINNER = (st(1.34), st(2.0), la(0.29))
COWL = (st(2.024), st(2.855))
COLLAR = (st(2.855), st(3.155))
OPENING_R, COWL_R = la(0.562), la(0.745)
# station: half width, top and bottom over the thrust line
NAC = _sl([(2.86, 0.585, 0.585, -0.590), (3.0, 0.590, 0.590, -0.610), (3.15, 0.575, 0.565, -0.622), (3.5, 0.555, 0.600, -0.628), (4.0, 0.520, 0.620, -0.622),
           (4.3, 0.505, 0.600, -0.612), (4.5, 0.502, 0.570, -0.597), (4.96, 0.497, 0.490, -0.550), (5.2, 0.480, 0.410, -0.512), (5.4, 0.440, 0.330, -0.470),
           (5.7, 0.345, 0.200, -0.370), (6.0, 0.225, 0.110, -0.245), (6.2, 0.125, 0.050, -0.155), (6.3, 0.060, 0.010, -0.105), (6.35, 0.008, -0.045, -0.060)])

# ---- undercarriage --------------------------------------------------------------------------------------
GEAR_X = la(2.51)
WHEEL_R, WHEEL_W, WHEEL_DX = 0.775 / 2, 0.230, la(0.225)  # tyres 775 x 240
MAIN_PIVOT = (st(3.42), la(-0.95))
MAIN_AXLE = (st(3.47), la(-2.54))
STROKE_MAIN = 0.25  # assumed
STROKE_TAIL = 0.12  # assumed
TYRE_SPRING = 0.2
# plate in front of the leg, hinged at its front edge; two pairs of leaves behind it
LEG_DOOR, FRONT_DOOR, REAR_DOOR = (st(3.20), st(3.53), la(0.22)), (st(3.55), st(4.38), la(0.29)), (st(4.40), st(5.50), la(0.41))
SKID_PIVOT = (st(11.20), la(-0.33))
SKID_SHOE = (st(11.58), la(-0.85))

# ---- tail ----------------------------------------------------------------------------------------------
STAB_Z = la(0.03)
STAB_LE = ((la(0.28), st(10.94)), (la(2.56), st(11.72)))
STAB_HINGE = st(12.37)
STAB_TE = ((0.0, st(13.28)), (la(2.2), st(12.94)))
STAB_HALF = la(2.99)
STAB_TC = 0.095
ELEV_CUT = (la(2.20), la(2.47), st(12.58))  # the outer corner is cut away for the rudder
ELEV_TAB_X = (la(0.16), la(1.28))
ELEV_TAB_S = st(12.985)
FIN_X = la(2.545)
FIN_LE = [(la(z), st(s)) for s, z in ((11.95, -0.250), (11.72, -0.215), (11.61, -0.15), (11.535, 0.0), (11.51, 0.16), (11.52, 0.27), (11.565, 0.50), (11.64, 0.80),
                                      (11.71, 1.05), (11.78, 1.26), (11.88, 1.42), (12.02, 1.54), (12.18, 1.605), (12.36, 1.63))]
FIN_TE = [(la(z), st(s)) for s, z in ((11.95, -0.250), (12.25, -0.200), (12.75, -0.085), (13.04, -0.01), (13.115, 0.08), (13.14, 0.24), (13.12, 0.50), (13.06, 0.85),
                                      (12.98, 1.12), (12.90, 1.30), (12.78, 1.46), (12.64, 1.56), (12.50, 1.612), (12.36, 1.63))]
FIN_T = (0.14, 0.055)  # thickness at the base and near the top, m
RUD_HINGE = st(12.34)
RUD_HORN_Z = la(1.25)
RUD_TAB = (st(12.90), la(0.25), la(0.70))

# ---- masses, kg (published unless a comment says otherwise) -----------------------------------------------
EMPTY_KG, NORMAL_KG, MAX_TAKEOFF_KG = 4935.0, 8865.0, 9120.0
FUEL_KG, OIL_KG = 945.0, 162.0  # oil: 2 x 90 l of the tanks' 115 l
CREW_KG, BOMBS_KG = 4 * 90.0, 20 * 110.0
TANKS_L = {"front": 532.0, "wing": 238.0, "nacelle": 119.0}
