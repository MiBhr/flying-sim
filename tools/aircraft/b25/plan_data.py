"""Dimensions and outlines of the B-25J that the geometry is built from (b25).

Sources (reference/, spec docs/prompts/aircraft/b25.md):
  [article]  C. J. Hansen, Design Analysis of the B-25 Mitchell, Aviation, March 1945
  [plan]     two-sheet plan b25_01.png / b25_02.png, measured at 121.7 to 122 px/m
  [photo]    photographs of 43-35972
  [assumed]  no source found; listed in the README under "Open points"

Station s = metres aft of the tip of the nose glazing, z = metres above the thrust line,
x = metres to starboard.
"""

import math

IN = 0.0254
LB = 0.45359237

# --- whole aircraft [article] ---------------------------------------------------------------------
LENGTH = 16.300
SPAN = 20.591
HEIGHT = 4.997
WING_AREA_REF = 56.65
MAC_REF = 2.950
MAX_TAKEOFF_KG = 35000 * LB
EMPTY_LB = 19480.0

# --- wing [article] ---------------------------------------------------------------------------------
ROOT_CHORD, TIP_CHORD = 3.927, 1.632
SWEEP_LE = 4.2  # deg
INC_ROOT, INC_TIP = 3.006, 0.5  # deg, linear
JOINT_X = 157 * IN  # end of the centre section
DIH_IN = 4.640  # deg, leading edge, centre section
DIH_OUT = -0.361  # deg; the article gives 0 deg 21'39", the plan's front views show it drooping
TC_ROOT, TC_TIP = 0.17, 0.09  # NACA 23017, 4409R
WING_S0, WING_Z0 = 4.847, 0.203  # leading edge at the centreline [plan]
TIP_X0 = 9.66  # the tip cap begins at the last joint [plan]
AILERON_X = (6.05, 9.66)
AILERON_HINGE = ((6.05, 7.38), (9.66, 7.02))  # (x, s) [plan]
AILERON_TAB_X = (6.10, 7.55)
FLAP_OUT_X = (3.45, 6.05)
FLAP_IN_X = (0.78, 2.33)
FLAP_HINGE = ((0.78, 7.94), (6.05, 7.27))

# --- fuselage [plan], heights x 1.02 and widths to the article's 2.235 x 1.435 m ----------------------
FUS_TOP = [(0.0, 0.02), (0.01, 0.10), (0.03, 0.16), (0.09, 0.235), (0.22, 0.385), (0.37, 0.48),
           (0.59, 0.59), (0.74, 0.65), (1.08, 0.77), (1.49, 0.85), (1.88, 0.89), (2.20, 0.915),
           (2.30, 1.00), (2.42, 1.11), (2.53, 1.20), (2.70, 1.265), (3.00, 1.27), (4.50, 1.27),
           (6.43, 1.243), (7.64, 1.23), (8.74, 1.187), (10.05, 1.12), (11.20, 1.063),
           (13.0, 0.96), (13.95, 0.90), (15.0, 0.83), (16.0, 0.77)]
FUS_BOT = [(0.0, 0.02), (0.01, -0.05), (0.03, -0.10), (0.09, -0.175), (0.20, -0.40), (0.33, -0.567),
           (0.44, -0.63), (0.76, -0.70), (1.49, -0.772), (1.88, -0.80), (2.68, -0.866), (3.54, -0.91),
           (5.0, -0.92), (7.6, -0.92), (8.07, -0.914), (9.0, -0.866), (10.05, -0.80), (11.2, -0.71),
           (11.8, -0.61), (13.0, -0.415), (14.92, -0.095), (16.0, 0.115)]
Z_SCALE = 1.02
FUS_HW = [(0.0, 0.0), (0.01, 0.095), (0.03, 0.16), (0.07, 0.24), (0.145, 0.33), (0.385, 0.47),
          (0.73, 0.54), (1.24, 0.60), (1.84, 0.68), (2.30, 0.7175), (9.5, 0.7175), (11.1, 0.69),
          (11.47, 0.68), (12.5, 0.61), (13.55, 0.51), (14.6, 0.475), (15.4, 0.44), (16.0, 0.34)]
# corner sizes as parts of the half width and of the depth: s, bottom (across, up), top (across, down)
FUS_CORNERS = [(0.0, 1.0, 0.50, 1.0, 0.50), (0.42, 1.0, 0.48, 1.0, 0.45), (1.0, 0.72, 0.32, 1.0, 0.42),
               (1.86, 0.45, 0.19, 0.95, 0.38), (2.70, 0.52, 0.18, 0.95, 0.31), (3.70, 0.55, 0.18, 0.95, 0.31),
               (8.93, 0.55, 0.18, 0.95, 0.33), (11.55, 0.55, 0.20, 0.92, 0.36), (14.5, 0.55, 0.26, 0.85, 0.34),
               (16.0, 0.60, 0.32, 0.70, 0.34)]
NOSE_FRAMES = (0.425, 0.724, 1.284, 1.88)
SILL_FWD, SILL_AFT, SILL_STEP = 0.03, 0.10, 1.284
CHIN_Z = -0.60
WINDSCREEN = (2.20, 2.70)
WINDOW_1, WINDOW_2 = (2.74, 3.22), (3.27, 3.74)
WINDOW_Z = (0.655, 1.10)
WAIST = {"R": (8.75, 9.55), "L": (9.56, 10.36)}
WAIST_Z = (-0.04, 0.69)
WAIST_BULGE = 0.135
BOMB_BAY = (5.12, 7.60)
TURRET_S, TURRET_R, TURRET_TOP = 4.89, 0.49, 1.70
BLISTER_S = (3.49, 4.80)
BLISTERS = ((-0.13, 0.34, 0.86), (-0.685, -0.21, 0.975))  # z range, outer x
HATCH_FWD, HATCH_AFT = (4.05, 4.72), (10.40, 11.05)  # [plan, view from below]
TAIL_CANOPY = [(13.98, 0.02, 0.0), (14.4, 0.20, 0.09), (14.8, 0.30, 0.21), (15.04, 0.35, 0.30),
               (15.35, 0.37, 0.41), (15.58, 0.37, 0.475), (15.76, 0.36, 0.44), (15.88, 0.35, 0.30),
               (15.95, 0.33, 0.10)]  # s, half width, height over the fuselage top

# --- tail [plan] --------------------------------------------------------------------------------------
STAB_Z = 0.80
STAB_LE = ((0.53, 13.60), (3.27, 14.27))
STAB_TE = 15.907
STAB_HINGE = 14.948
STAB_TC = 0.10  # [plan]
ELEV_X = (0.50, 3.18)
ELEV_TAB_X, ELEV_TAB_C = (0.95, 1.70), 0.195
FIN_X = 3.34
FIN_T = 0.178
FIN_LE = [(14.92, 0.092), (14.72, 0.100), (14.55, 0.118), (14.25, 0.204), (14.07, 0.372), (13.965, 0.60),
          (14.00, 0.93), (14.12, 1.36), (14.25, 1.835), (14.38, 2.31), (14.476, 2.46), (14.70, 2.58), (14.92, 2.60)]
FIN_TE = [(14.92, 0.092), (15.37, 0.185), (15.60, 0.316), (15.745, 0.446), (15.80, 0.62), (15.80, 1.40),
          (15.80, 2.10), (15.77, 2.22), (15.71, 2.312), (15.52, 2.424), (15.185, 2.543), (14.92, 2.60)]
RUD_HINGE = 14.93
RUD_Z = (0.30, 2.44)
RUD_TAB = (15.63, 1.09, 1.94)

# --- nacelles [plan] ------------------------------------------------------------------------------------
NAC_X = 2.921  # ribs at 97 and 133 in [article], their middle
PROP_S = 3.62
PROP_D = 151 * IN  # [article]
COWL = (3.757, 4.66, 4.92)  # front, cowl flaps, their end
COWL_R = 0.755
NAC = [  # s, half width, top z, bottom z
    (4.90, 0.735, 0.80, -0.80), (5.40, 0.745, 0.84, -0.81), (5.98, 0.74, 0.83, -0.81), (6.40, 0.72, 0.80, -0.81),
    (6.88, 0.68, 0.74, -0.805), (7.62, 0.565, 0.53, -0.78), (8.24, 0.437, 0.32, -0.725), (8.56, 0.36, 0.18, -0.68),
    (8.93, 0.265, 0.02, -0.58), (9.15, 0.18, -0.08, -0.51), (9.30, 0.10, -0.16, -0.44), (9.386, 0.0, -0.30, -0.30)]

# --- undercarriage: wheels [article], place [plan], strokes [assumed] ----------------------------------------
WHEEL_R_MAIN, WHEEL_W_MAIN = 47 * IN / 2, 15 * IN
WHEEL_R_NOSE, WHEEL_W_NOSE = 30 * IN / 2, 9.5 * IN
GROUND_Z = -2.14  # with the legs carrying the aircraft
STROKE_MAIN, STROKE_NOSE = 0.20, 0.20
TYRE_SPRING = 0.15  # part of the wheel radius that the flight model lets the tyre give (src/flight/build.ts)
MAIN_AXLE_X, MAIN_STRUT_X, MAIN_S = 2.947, 2.700, 6.554
MAIN_PIVOT = (6.35, -0.30)
NOSE_S, NOSE_PIVOT = 1.668, (1.72, -0.72)
NOSE_STEER_DEG = 60.0


def extended(radius, stroke):
    """Height of an axle with its leg fully out: half the travel below its place under load."""
    return GROUND_Z + radius - 0.5 * (stroke + TYRE_SPRING * radius)


MAIN_AXLE_Z = extended(WHEEL_R_MAIN, STROKE_MAIN)
NOSE_AXLE_Z = extended(WHEEL_R_NOSE, STROKE_NOSE)
SPIN = -1

# --- weights [article], lb ------------------------------------------------------------------------------------
WEIGHTS = dict(wing=2938, tail=508, fuselage=1955, gear_main=1562, gear_nose=274, tail_bumper=12, nacelles=914,
               engines=3935, accessories=217, engine_controls=113, propellers=973, starting=90, oil_tanks=200,
               oil_piping=243, fuel_tanks=1025, fuel_piping=284, instruments=101, surface_controls=423,
               hydraulics=186, electrical=525, radio=284, armament=2089, furnishings=554, anti_ice=75)
LOAD = dict(crew=1200, oil=300, trapped_oil=195, fuel=2604, trapped_fuel=16, photographic=31, pyrotechnics=14,
            armament=580, ammunition=480, bombs=2100)
assert abs(sum(WEIGHTS.values()) - EMPTY_LB) < 1
assert abs(sum(LOAD.values()) + EMPTY_LB - 27000) < 1

TAN_SWEEP = math.tan(math.radians(SWEEP_LE))
