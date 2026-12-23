"""Propeller, engine bay, lift struts, landing gear, lights, anchors, mass budget and colliders of
the Cessna 172S (cessna172). Same frame as geom.py (arm = metres aft of the firewall datum)."""

import math

import geom as G
import geom_body as B
from lib import meshkit as mk
from lib.meshkit import merge

A, Z = G.A, G.Z
IDENT = G.IDENT
PROP_PITCH = 1.524  # McCauley 1A170E/JHA7660: 76 in diameter, 60 in pitch ("7660")


# ----------------------------------------------------------------------------------------------
# Propeller and spinner: fixed pitch, two blades
# ----------------------------------------------------------------------------------------------
def build_prop():
    R = G.PROP_D / 2
    py = -G.PROP_ARM  # prop plane y (forward of the datum)
    st = [0.10, 0.16, 0.24, 0.34, 0.46, 0.58, 0.70, 0.80, 0.88, 0.94, 0.98, 1.0]
    chord = [0.060, 0.085, 0.115, 0.135, 0.142, 0.140, 0.132, 0.120, 0.105, 0.088, 0.060, 0.025]
    thick = [0.040, 0.030, 0.024, 0.020, 0.016, 0.0135, 0.011, 0.0095, 0.008, 0.0065, 0.0045, 0.002]
    rings = []
    for s, c, t in zip(st, chord, thick):
        r = s * R
        beta = math.atan2(PROP_PITCH, 2 * math.pi * max(r, 0.15))
        ring = []
        for k in range(18):
            a = 2 * math.pi * k / 18
            cx, ty = 0.5 * c * math.cos(a), 0.5 * t * math.sin(a) * (0.75 + 0.25 * math.cos(a))
            ring.append((cx * math.cos(beta) - ty * math.sin(beta),
                         cx * math.sin(beta) + ty * math.cos(beta), r))
        rings.append(ring)
    blade = mk.loft(rings, "Mat_Prop_Metal", cap_start=True, cap_end=True)
    blade.smooth_angle = 60.0
    tips = mk.loft(rings[-3:], "Mat_Prop_Tip", cap_end=True)
    parts = []
    for k in range(2):
        parts.append(blade.copy().rotate((0, 1, 0), 180.0 * k))
        parts.append(tips.copy().rotate((0, 1, 0), 180.0 * k))
    # spinner (arm -0.90 .. -1.274), back plate, hub clamp
    sp = mk.lathe([(0.152, -0.045), (0.150, 0.0), (0.138, 0.06), (0.112, 0.15), (0.075, 0.26),
                   (0.035, 0.34), (1e-4, 0.374)], (0, 0, 0), (0, 1, 0), 32, "Mat_Spinner",
                  hint=(0, 0, 1))
    parts.append(sp)
    parts.append(mk.tube((0, -0.06, 0), (0, 0.04, 0), 0.07, 16, "Mat_Steel"))
    base = merge(parts)
    po = (0.0, py, G.THRUST_Z)
    pm = base.copy().translate(po)
    G.pivot("Prop_1", "Exterior", po, pm,
            extras={"control": {"axis": "Z", "unit": "deg", "wraps": True, "kind": "spin",
                                "positive": "cw_from_pilot"}})
    d = mk.disc(po, (0, 1, 0), R, 48, "Mat_Prop_Disc")
    d.add(mk.disc(po, (0, -1, 0), R, 48, "Mat_Prop_Disc"))
    G.node("Prop_1_Disc", "Prop_1", "mesh", origin=po, mesh=d, hidden=True, lod=False,
           keep_normals=True)
    G.point("Pt_Thrust_1", po)


# ----------------------------------------------------------------------------------------------
# Engine bay: Lycoming IO-360-L2A flat four, mount, exhaust, nose gear housing
# ----------------------------------------------------------------------------------------------
def _fy(p):
    return (p[0], -p[1], p[2])  # the engine is authored with arms positive aft, like the cabin


def build_engine():
    zt = G.THRUST_Z
    E = "Engine_Bay"
    cc = mk.box((0.0, -0.40, zt), (0.34, 0.52, 0.34), "Mat_Engine_Alu")  # crankcase
    parts = [cc]
    for k, ay in enumerate((0.50, 0.26)):  # two cylinders each side
        for sx in (-1.0, 1.0):
            x0, x1 = sx * 0.14, sx * 0.29
            parts.append(mk.tube((x0, -ay, zt), (x1, -ay, zt), 0.062, 14, "Mat_Engine_Black"))
            for f in range(7):  # cooling fins
                xf = x0 + (x1 - x0) * (f + 0.5) / 7
                parts.append(mk.tube((xf, -ay, zt), (xf + sx * 0.012, -ay, zt), 0.082, 14,
                                     "Mat_Engine_Alu"))
            parts.append(mk.box((x1 + sx * 0.02, -ay, zt), (0.06, 0.14, 0.12), "Mat_Engine_Alu"))
            parts.append(mk.tube((x1, -ay - 0.06, zt + 0.06), (x1, -ay + 0.06, zt + 0.06), 0.03,
                                 8, "Mat_Engine_Black"))  # rocker cover
    parts.append(mk.box((0.0, -0.12, zt - 0.02), (0.30, 0.20, 0.28), "Mat_Engine_Alu"))  # accessory
    parts.append(mk.box((0.0, -0.40, zt - 0.24), (0.22, 0.46, 0.14), "Mat_Engine_Alu"))  # sump
    parts.append(mk.tube((0.0, -0.72, zt), (0.0, -0.82, zt), 0.045, 14, "Mat_Steel"))  # crank nose
    parts.append(mk.tube((0.17, -0.10, zt + 0.07), (0.17, -0.20, zt + 0.07), 0.05, 12,
                         "Mat_Engine_Black"))  # alternator
    G.static("Engine_IO360", E, merge(parts).transform(_fy))
    # mount: tubular cone from the engine bearers to the firewall
    mt = []
    for sx in (-1.0, 1.0):
        for sz in (-1.0, 1.0):
            mt.append(mk.tube((sx * 0.22, -0.15, zt + sz * 0.12), (sx * 0.30, 0.0, zt + sz * 0.20),
                              0.012, 8, "Mat_Steel_Dark"))
            mt.append(mk.tube((sx * 0.22, -0.15, zt + sz * 0.12), (sx * 0.16, -0.50, zt + sz * 0.12),
                              0.012, 8, "Mat_Steel_Dark"))
    G.static("Engine_Mount", E, merge(mt).transform(_fy))
    # exhaust: stacks from the cylinders, collected under the engine, tailpipe right side down
    ex = []
    for sx in (-1.0, 1.0):
        ex.append(mk.polytube([(sx * 0.34, -0.50, zt - 0.06), (sx * 0.27, -0.50, zt - 0.20),
                               (sx * 0.12, -0.40, zt - 0.28), (sx * 0.06, -0.15, zt - 0.28)],
                              0.022, 8, "Mat_Exhaust"))
        ex.append(mk.polytube([(sx * 0.34, -0.26, zt - 0.06), (sx * 0.27, -0.26, zt - 0.20),
                               (sx * 0.12, -0.18, zt - 0.28)], 0.022, 8, "Mat_Exhaust"))
    ex.append(mk.polytube([(0.06, -0.15, zt - 0.28), (0.15, -0.08, 0.78),
                           (0.22, -0.01, 0.64)], 0.036, 10, "Mat_Exhaust"))
    G.static("Exhaust", E, merge(ex).transform(_fy))
    G.point("Pt_Exhaust_1", (0.22, 0.01, 0.63))
    # firewall and baffle
    G.static("Firewall", E, mk.box((0.0, -0.005, 1.0), (1.0, 0.01, 0.80), "Mat_Steel_Dark"))
    G.MUST["engine_nodes"] = ["Engine_IO360", "Engine_Mount", "Exhaust"]
    G.MUST["inside_engine"] = ["Engine_IO360", "Engine_Mount", "Exhaust"]


# ----------------------------------------------------------------------------------------------
# Details on the skin: cowl inlets, windscreen frame, lights, pitot, strut
# ----------------------------------------------------------------------------------------------
def build_details():
    zt = G.THRUST_Z
    fr = -A(112)  # cowl front plane (y)
    inl = merge([mk.disc((sx * 0.20, fr + 0.003, zt - 0.015), (0, 1, 0), 0.085, 24, "Mat_Black")
                 for sx in (-1.0, 1.0)])
    G.static("Cowl_Inlets", "Exterior", inl, keep_normals=True, lod=False)
    # windscreen frame: centre post and the two A pillars
    fr_parts = []
    for sx in (-1.0, 0.0, 1.0):
        pts = []
        for a in (0.20, 0.45, 0.70, 0.95, 1.08):
            z = (B.sec_at(a)[1] - 0.01) if sx == 0.0 else None
            if sx == 0.0:
                pts.append((0.0, -a, z + 0.004))
            else:
                hw = B.fus_x_at(a, B.sec_at(a)[1] - 0.20)
                pts.append((sx * hw, -a, B.sec_at(a)[1] - 0.20 + 0.004))
        if sx == 0.0:
            fr_parts.append(mk.polytube(pts, 0.008, 6, "Mat_Black", caps=True))
    # windscreen bottom/top rails are the glass edge: leave as is
    G.static("Windscreen_Frame", "Exterior", merge(fr_parts)) if fr_parts else None
    # wing tip lights, strobes
    for side, sx, mat in (("L", -1.0, "Mat_Lamp_Red"), ("R", 1.0, "Mat_Lamp_Green")):
        tp = G.wing_pt(sx * (G.HALF - 0.06), 0.45, True)
        G.static(f"Nav_Light_{side}", "Exterior",
                 mk.sphere((tp[0], tp[1], tp[2] + 0.004), 0.030, 10, 6, mat, scale=(0.9, 1.4, 0.7)))
        G.static(f"Strobe_{side}", "Exterior",
                 mk.sphere((tp[0], tp[1] + 0.09 * 0 - 0.28, tp[2] + 0.0), 0.022, 8, 6,
                           "Mat_Lamp_White"))
    # lift struts (one per side, streamlined), pitot on the left strut, brake-less
    for side, sx in (("R", 1.0), ("L", -1.0)):
        top = G.wing_pt(sx * 2.45, 0.30, False)
        top = (top[0], top[1] - 0.0, top[2] + 0.02)
        bot = (sx * 0.56, -1.08, 0.70)
        st = mk.strut(bot, top, 0.115, 0.032, 16, "Mat_White")
        st.smooth_angle = 50.0
        G.static(f"Lift_Strut_{side}", "Exterior", st)
        # fittings
        G.static(f"Strut_Fittings_{side}", "Exterior", merge([
            mk.box((top[0] - sx * 0.01, top[1], top[2] + 0.02), (0.05, 0.14, 0.05), "Mat_Alu"),
            mk.box((bot[0], bot[1], bot[2] - 0.01), (0.06, 0.14, 0.05), "Mat_Alu")]))
    pit = mk.tube((-2.95, -0.62, G.chord_line_z(2.95, 0.62) - 0.05), (-2.95, 0.04,
                                                                       G.chord_line_z(2.95, 0.62) - 0.15),
                  0.007, 8, "Mat_Steel")
    G.static("Pitot_Tube", "Exterior", pit)
    G.point("Pt_Pitot", (-2.95, 0.04, G.chord_line_z(2.95, 0.62) - 0.15))
    # stall warning vane, left leading edge
    sv = G.wing_pt(-2.25, 0.0, True)
    G.static("Stall_Warning", "Exterior", mk.box((sv[0], sv[1] + 0.02, sv[2] - 0.05),
                                                (0.03, 0.04, 0.05), "Mat_Alu"))
    # landing / taxi lights in the cowl, antennas
    G.static("Landing_Light", "Exterior", mk.disc((0.0, fr + 0.002, G.Z(300)), (0, 1, 0), 0.03, 16,
                                                  "Mat_Lamp_White"), keep_normals=True, lod=False)
    G.static("Antenna_Com", "Exterior", merge([
        mk.box((0.0, -1.75, B.sec_at(1.75)[1] + 0.012), (0.05, 0.12, 0.03), "Mat_Black"),
        mk.tube((0.0, -2.20, B.sec_at(2.2)[1]), (0.0, -2.20, B.sec_at(2.2)[1] + 0.20), 0.004, 6,
                "Mat_Black")]))
    # fuel filler caps on both wings (flush discs on the upper surface)
    for sx in (-1.0, 1.0):
        p = G.wing_pt(sx * 3.3, 0.22, True)
        G.static(f"Fuel_Cap_{'R' if sx > 0 else 'L'}", "Exterior",
                 mk.tube((p[0], p[1], p[2] - 0.001), (p[0], p[1], p[2] + 0.004), 0.035, 12,
                         "Mat_Alu"))


# ----------------------------------------------------------------------------------------------
# Landing gear: tubular spring-steel main legs, air-oil steerable nose gear
# ----------------------------------------------------------------------------------------------
def _wheel(c, r, w, hub_r):
    rm = r - w * 0.45
    tyre = mk.torus(c, (1, 0, 0), rm, w * 0.5, 36, 10, "Mat_Rubber")
    hub = merge([
        mk.lathe([(0.03, -w * 0.42), (hub_r, -w * 0.40), (hub_r, w * 0.40), (0.03, w * 0.42)], c,
                 (1, 0, 0), 24, "Mat_Alu", hint=(0, 0, 1)),
        mk.tube(mk.vadd(c, (-w * 0.6, 0, 0)), mk.vadd(c, (w * 0.6, 0, 0)), 0.022, 10, "Mat_Steel"),
    ])
    return merge([tyre, hub])


def build_gear():
    r, w = G.WHEEL_R_MAIN, 0.152
    for side, sx in (("R", 1.0), ("L", -1.0)):
        wc = (sx * (G.TRACK / 2 - 0.05), -G.MAIN_ARM, r)
        root = (sx * 0.52, -1.30, 0.66)
        leg = merge([
            mk.strut(root, (sx * 1.18, -G.MAIN_ARM + 0.02, r + 0.05), 0.095, 0.034, 14, "Mat_Steel_Dark"),
            mk.tube((sx * 1.15, -G.MAIN_ARM, r + 0.01), (sx * (G.TRACK / 2 - 0.20), -G.MAIN_ARM, r), 0.028,
                    10, "Mat_Steel_Dark"),  # axle stub
            mk.box((sx * 0.58, -1.30, 0.665), (0.12, 0.16, 0.05), "Mat_Alu"),  # root fitting
        ])
        leg.smooth_angle = 40.0
        G.static(f"Gear_Main_{side}", "Exterior", leg)
        G.pivot(f"Wheel_Main_{side}", "Exterior", wc,
                merge([_wheel(wc, r, w, 0.092),
                       mk.tube(mk.vadd(wc, (-sx * 0.045, 0, 0)), mk.vadd(wc, (-sx * 0.052, 0, 0)),
                               0.085, 20, "Mat_Steel_Dark")]),  # brake disc
                extras={"control": {"axis": "X", "unit": "deg", "wraps": True, "kind": "spin"}})
        G.static(f"Brake_Caliper_{side}", "Exterior",
                 mk.box((wc[0] - sx * 0.07, wc[1] - 0.075, wc[2] + 0.02), (0.05, 0.05, 0.08),
                        "Mat_Alu"))
        G.point(f"Pt_Gear_Contact_Main_{side}", (wc[0], wc[1], 0.0),
                extras={"gear": {"radius_m": r, "strut_travel_m": G.GEAR_TRAVEL_MAIN,
                                 "spring_axis": "+Y"}})
    # nose gear: outer cylinder fixed under the engine mount, steered inner tube with fork
    rn = G.WHEEL_R_NOSE
    na = G.NOSE_ARM  # strut axis arm; the axle is ahead of it
    top = (0.0, -(na + 0.02), 0.62)
    axle = (0.0, -(na - 0.05), rn)
    outer = merge([
        mk.tube((0.0, -(na + 0.04), 0.70), (0.0, -na, 0.40), 0.036, 14, "Mat_Steel_Dark"),
        mk.box((0.0, -(na + 0.04), 0.66), (0.14, 0.12, 0.05), "Mat_Alu"),
        mk.tube((0.0, -(na + 0.01), 0.50), (0.12, -(na + 0.10), 0.62), 0.008, 6, "Mat_Steel"),  # shimmy
    ])
    G.static("Nose_Gear_Housing", "Exterior", outer)
    inner = merge([
        mk.tube((0.0, -na, 0.44), (0.0, -na, 0.31), 0.026, 12, "Mat_Steel"),
        mk.tube((0.0, -na, 0.34), (0.0, -na, 0.24), 0.032, 12, "Mat_Steel_Dark"),
        mk.obox((-0.058, -na, 0.30), (-0.058, axle[1], axle[2]), 0.016, 0.034, "Mat_Steel_Dark",
                up=(0, 1, 0)),
        mk.obox((0.058, -na, 0.30), (0.058, axle[1], axle[2]), 0.016, 0.034, "Mat_Steel_Dark",
                up=(0, 1, 0)),
        mk.tube((-0.015, -na - 0.02, 0.54), (-0.015, -na - 0.02, 0.38), 0.010, 6, "Mat_Steel"),
        mk.tube((0.015, -na - 0.02, 0.54), (0.015, -na - 0.02, 0.38), 0.010, 6, "Mat_Steel"),
    ])
    so = (0.0, -na, 0.40)
    G.pivot("Nose_Steer", "Exterior", so, inner,
            hinge_axes=G.hinge_frame((0.0, 0.0, 1.0), (0.0, -1.0, 0.0)),
            extras={"control": {"axis": "X", "unit": "deg", "min": -G.NOSE_STEER_DEG,
                                "max": G.NOSE_STEER_DEG, "rest": 0.0, "kind": "steering",
                                "positive": "wheel_left"}})
    G.pivot("Wheel_Nose", "Nose_Steer", axle, merge([_wheel(axle, rn, 0.127, 0.075)]),
            hinge_axes=IDENT,
            extras={"control": {"axis": "X", "unit": "deg", "wraps": True, "kind": "spin"}})
    G.point("Pt_Gear_Contact_Nose", (0.0, axle[1], 0.0),
            extras={"gear": {"radius_m": rn, "strut_travel_m": G.GEAR_TRAVEL_NOSE,
                             "spring_axis": "+Y"}})


G.NOSE_STEER_DEG = 30.0  # POH: max nose wheel steering angle 30 deg each side (aircraft limited by pedals)


# ----------------------------------------------------------------------------------------------
# Anchors, cabin liner, mass budget and colliders
# ----------------------------------------------------------------------------------------------
def build_liner():
    arms = [a for a in B.FUS_ARMS if -G.EPS <= a <= 2.9] + [2.9]
    arms = sorted(set(arms))
    rings = [B.ring_at(a, 0.985) for a in arms]
    m = mk.loft(rings, "Mat_Interior_Grey", cap_start=True, cap_end=True)
    # inside faces: reverse every face; windows are open (no liner behind the glass)
    out = mk.Mesh("Mat_Interior_Grey")
    out.v = list(m.v)
    out.smooth_angle = 38.0
    n = B.N_RING
    for i in range(len(arms) - 1):
        for k in range(n):
            if B.fus_paint_fn(arms[i], arms[i + 1], k) == "Mat_Glass":
                continue
            out.face(tuple(reversed(m.f[i * n + k])), "Mat_Interior_Grey")
    out.face(tuple(reversed(m.f[-2])), "Mat_Interior_Grey")
    out.face(tuple(reversed(m.f[-1])), "Mat_Interior_Grey")
    return out


def build_points():
    G.point("Pt_Eye", G.EYE_PILOT)
    G.point("Pt_Head_Pivot", (G.EYE_PILOT[0], G.EYE_PILOT[1] - 0.09, G.EYE_PILOT[2] - 0.10))
    G.point("Pt_Landing_Light", (0.0, 0.83, G.Z(300)))
    G.point("Pt_Cam_Chase", (0.0, -16.0, 3.4))
    G.point("Pt_Cam_Tail", (0.0, -11.0, 2.2))
    G.point("Pt_Cam_Wing_R", (5.5, -0.5, 2.2))
    G.point("Pt_Cam_Wing_L", (-5.5, -0.5, 2.2))


def build_budget():
    """Mass budget: kg per item (see README 'Mass budget'). Empty 754.3 kg = POH standard empty
    weight 1663 lb; the split between the items is ESTIMATED, the sum is not."""
    b = G.MASS_BUDGET
    b.append(dict(part="engine_io360_mount_exhaust_accessories", kg=175.0,
                  nodes=["Engine_IO360", "Engine_Mount", "Exhaust"]))
    b.append(dict(part="propeller_spinner", kg=20.0, nodes=["Prop_1_Mesh"]))
    b.append(dict(part="cowling_baffles", kg=14.0, nodes=["Cowling", "Cowl_Inlets"]))
    b.append(dict(part="nose_gear", kg=17.0, nodes=["Nose_Gear_Housing", "Nose_Steer_Mesh",
                                                    "Wheel_Nose_Mesh"]))
    b.append(dict(part="main_gear_wheels_brakes", kg=52.0,
                  nodes=["Gear_Main_L", "Gear_Main_R", "Wheel_Main_L_Mesh", "Wheel_Main_R_Mesh",
                         "Brake_Caliper_L", "Brake_Caliper_R"], centreline=True))
    b.append(dict(part="wing_flaps_ailerons_struts", kg=160.0,
                  nodes=["Wing_L", "Wing_R", "Aileron_L_Mesh", "Aileron_R_Mesh", "Flap_L_Mesh",
                         "Flap_R_Mesh", "Lift_Strut_L", "Lift_Strut_R"]))
    b.append(dict(part="fuselage_structure_doors_glazing", kg=170.0,
                  nodes=["Fuselage", "Door_R_Mesh", "Door_L_Mesh", "Cabin_Liner", "Firewall"],
                  centreline=True))
    b.append(dict(part="tail_unit", kg=28.0,
                  nodes=["Stab_H_L", "Stab_H_R", "Stab_V", "Elevator_L_Mesh", "Elevator_R_Mesh",
                         "Rudder_Mesh", "Trim_Elevator_Mesh"], centreline=True))
    b.append(dict(part="fuel_tanks_and_system", kg=16.0, nodes=G.MUST["fuel_tank_nodes"]))
    b.append(dict(part="electrical_avionics_instruments", kg=55.0,
                  nodes=["Instrument_Panel", "Avionics_Stack", "Pedestal", "Glare_Shield"],
                  centreline=True))
    b.append(dict(part="seats_interior_controls", kg=31.5,
                  nodes=["Seat_Pilot", "Seat_Copilot", "Seat_Rear_L", "Seat_Rear_R", "Floor"],
                  centreline=True))
    b.append(dict(part="oil_8qt_and_unusable_fuel", kg=15.8, cg=(0.0, 0.45, 0.50),
                  size=(0.3, 0.4, 0.2)))
    G.MUST["empty_parts"] = len(b)
    b.append(dict(part="pilot_and_passenger_front_2x80", kg=160.0,
                  cg=(0.0, -G.EYE_PILOT[1] * 0 - 0.96, 1.12), size=(0.8, 0.4, 0.6)))
    b.append(dict(part="fuel_40_gal_usable", kg=108.9, nodes=G.MUST["fuel_tank_nodes"]))
    c = G.COLLIDERS
    c.append(dict(name="COL_Cowling_box", shape="box", nodes=["Cowling"]))
    c.append(dict(name="COL_Fuselage_box", shape="box", nodes=["Fuselage"]))
    for s in ("R", "L"):
        c.append(dict(name=f"COL_Wing_{s}_box", shape="box",
                      nodes=[f"Wing_{s}", f"Aileron_{s}_Mesh", f"Flap_{s}_Mesh"]))
        c.append(dict(name=f"COL_Gear_Main_{s}_box", shape="box",
                      nodes=[f"Gear_Main_{s}", f"Wheel_Main_{s}_Mesh"]))
    c.append(dict(name="COL_StabH_box", shape="box",
                  nodes=["Stab_H_R", "Stab_H_L", "Elevator_R_Mesh", "Elevator_L_Mesh"]))
    c.append(dict(name="COL_StabV_box", shape="box", nodes=["Stab_V", "Rudder_Mesh"]))
    c.append(dict(name="COL_Gear_Nose_box", shape="box",
                  nodes=["Nose_Gear_Housing", "Wheel_Nose_Mesh"]))
