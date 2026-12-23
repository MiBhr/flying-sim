# albatros_b2: Albatros B.IIa "Ada", Alb. B.II 1302/15, Polish Air Force 1919-1920

Class label (free text, never a code path): WWI two-seat **unequal-span biplane** trainer /
reconnaissance aircraft with a fixed inline engine.

This directory is the complete, self-contained development pipeline of this one aircraft. It
produces two files and nothing else reaches the simulator:

```
public/models/albatros_b2/albatros_b2.glb             visual model, extras, no COL_*
public/models/albatros_b2/albatros_b2_colliders.glb   COL_* only
```

The application reads them through `src/aircraft/albatros_b2/model.ts` (contract check, nodes by
name). Nothing in `src/` or `public/` refers to this directory. No code here is shared with any
other aircraft or any other project: the build/export/validate scripts and `lib/` started as a
deliberate copy of another aircraft's pipeline skeleton; the node tree, schema and README were
rebuilt for this aircraft.

## Rebuild

Blender 4.5.9 LTS (its own Python and numpy; no pip packages), Node 24 for the check.

```sh
BLENDER=/Applications/Blender.app/Contents/MacOS/Blender
$BLENDER -b --factory-startup -P tools/aircraft/albatros_b2/build.py      # out/albatros_b2.blend
$BLENDER -b tools/aircraft/albatros_b2/out/albatros_b2.blend -P tools/aircraft/albatros_b2/export.py
npm run model:check:albatros_b2                                          # validate.mjs
```

| file | role |
|---|---|
| `geom.py` | all dimensions; geometry of the wings, fuselage, tail, struts and bracing, radiator, undercarriage, engine, propeller; node, mass-budget, control and collider registries |
| `cockpit.py` | both cockpits: structure, firewall, floor, seats, main tank, instrument panel, dual columns with wheels, dual rudder bars, engine controls, instruments |
| `textures.py`, `lib/texgen.py` | procedural textures (fixed seeds): camouflage tile, markings atlas, dials atlas, wood |
| `skin.py` | the skin atlas: colour, relief and roughness, drawn in metres at their place on the aircraft (see "Surface"); `python3 skin.py <dir>` writes the three images for a look (needs Pillow) |
| `lib/skinkit.py`, `lib/surface.py` | atlas and paint layers of `skin.py`; its material nodes and UVs in Blender |
| `lib/occlusion.py` | ambient occlusion of every vertex |
| `lib/meshkit.py` | mesh primitives (pure Python) |
| `lib/measure.py` | planform rasteriser, mass properties (the numbers in `extras.fsim`) |
| `build.py` | Blender objects, materials, UVs, modifiers, LODs, colliders, `extras.fsim` -> `out/*.blend`, `out/build_extras.json` |
| `export.py` | plain `.glb` export (no Draco, no meshopt), extras written into the JSON chunk, copy to `public/` |
| `validate.mjs` | `npm run model:check:albatros_b2` |
| `reference/` | the booklet sheets, the 3-view, the profile illustration and the museum photo (file map in `docs/prompts/aircraft/albatros_b2.md`); `wojtek-fikus-ada-*.jpg` are an artist's renders added by the owner, used **for shape only** (box fuselage with sharp longeron edges, round crew openings, radiator at the wing LE); their wood fuselage, 1302/17 serial and gun ring are not followed |
| `reference/albatros_b_ii-63154.jpg` | a B.II 3-view with side, top, front and two perspective views: cross-check of the box fuselage, the rounded cowl, the cabane and the wide-track gear |
| `reference/img_0246-albatros-biia.jpg` | museum photo of the nose: box radiator on its supports ahead of the upper leading edge with the top hose forward to the header (`Radiator_Pipes`), the drum-shaped brass gravity tank lying spanwise under the centre section (`Gravity_Tank`), the six exhaust stubs curving out and down on the right (`Exhaust`) |
| `reference/PAWA-srodek-scaled.jpg` | the P-PAWA flying replica's pilot cockpit: black instrument board across the whole cockpit front under the coaming (`Instrument_Panel`), wooden hand wheel with four spokes standing upright in front of it, facing the pilot (`Ctl_Wheel_*`), leather coaming roll, brass tank under the board, throttle on the left wall. Replica fittings (its modern gauges, the ochre interior paint) are not followed |

The build is deterministic: two consecutive build + export runs give byte-identical `.glb` files,
so `colliders_sha256` in the visual file's extras identifies the colliders file.

## Conventions

- Units: metres, kilograms, degrees, seconds.
- File frame: nose **-Z**, right wing **+X**, up **+Y** (authoring frame in Blender: nose +Y,
  right +X, up +Z). The aircraft at identity orientation flies north.
- **Origin = centre of mass at the reference loading (1012 kg).** Authoring datum: front face of
  the propeller hub on the thrust line (crankshaft axis); `frame.datum_offset_m` gives it relative
  to the CG. Station s = metres aft of the datum.
- Root node `Aircraft`, `extras.fsim` = JSON **string**, `"domain": "aircraft"`,
  `"id": "albatros_b2"`, `"schema": 1` (counted for this aircraft only).
- Groups: `Exterior`, `Cockpit`, `Engine_Bay`. Every mesh node is under exactly one group. The
  radiator and the exhaust are `Exterior` parts (spec structure notes).
- Moving part = empty pivot `<Name>` with identity rest rotation + child `<Name>_Mesh`.
  Where the axis is not a file axis there is one more static node `<Name>_Hinge` that carries the
  frame: `<Name>_Hinge` -> `<Name>` -> `<Name>_Mesh` (ailerons, elevators, rudder, and the two
  control wheels, whose axis is the raked column). Rotate the pivot; never touch `_Hinge`.
- A glTF node with several materials loads in Three.js as a `Group` named like the node, holding
  one mesh per material. Address nodes by name and transform the pivot, not the mesh.
- `extras.lod` on every mesh node: 0, 1 or 2. `<Node>_LOD1` / `<Node>_LOD2` are siblings of the
  LOD0 mesh. `Cockpit_LOD1` is the single reduced mesh of both cockpits for views from outside.
- `extras.hidden = true` (`Prop_1_Disc`): hidden until the application shows it.
- Markings are separate meshes 3-4 mm above the skin (`*_Markings`, alpha mask).
- Left/right parts are exact mirror images about x = 0 (checked to 1 mm). Asymmetric parts carry
  no `_L`/`_R` suffix (`Exhaust`, `Engine_Intake`, `Radiator_Pipes`, `Fuselage_Markings_Port`, ...).

### Sign conventions

| node | positive rotation about local +X | range (deg) |
|---|---|---|
| `Aileron_R`, `Aileron_L` (upper wing only) | trailing edge **down** (each node); roll command: `angle = command * command_sign`, `command_sign` +1 right, -1 left | -20 .. +20 |
| `Elevator_L`, `Elevator_R` | trailing edge **down** | -25 .. +25 |
| `Rudder` | trailing edge **left** (nose yaws right) | -30 .. +30 |

| node | axis (file frame, local) | positive |
|---|---|---|
| `Prop_1` | Z (thrust axis) | `spin: cw_from_pilot`, `spin_sign = -1`. Only the propeller turns: the engine is fixed |
| `Wheel_Main_L/R` | X (axle), wraps | |
| `Gear_Axle` | translation +Y, 0 .. 0.07 m | bungee-sprung axle moves up with both wheels |
| `Tail_Skid` | X, 0 .. 10 | tip up |
| `Ctl_Column_Front/Rear` | X, -18 .. 18 | column aft |
| `Ctl_Wheel_Front/Rear` | Y of `Ctl_Wheel_*_Hinge` (= the wheel's own axis, aft and 25° up), -90 .. 90 | top of the wheel to the left |
| `Ctl_Rudder_Bar_Front/Rear` | Y, -25 .. 25 | right foot forward |
| `Ctl_Throttle` | X, -50 .. 0 | lever aft closes |
| `Ctl_Fuel_Pump` | translation +Z, 0 .. 0.10 m | plunger pulled aft |
| `Ctl_Starter_Magneto` | X, 0 .. 360, wraps | crank |
| `Sw_Magneto_Rear`, `Knob_Fuel_Cock` | Z (panel normal), `extras.positions` | |
| instrument needles | Z (dial normal, towards the pilot) | scale in `extras.instrument.scale` (clockwise needles have negative angles) |

## Node list (LOD0)

Exterior, static: `Fuselage`, `Fuselage_Markings_Port`, `Fuselage_Markings_Starboard`,
`Cockpit_Coamings`, `Windscreen_Front`, `Windscreen_Rear`, `Nose_Plate`, `Nose_Louvres_L/R`,
`Step_L/R`, `Wing_Upper_L/R`, `Wing_Upper_L/R_Markings`, `Wing_Lower_L/R`,
`Wing_Lower_L/R_Markings`, `Cables_Aileron_L/R`, `Strut_Inner_Front_L/R`,
`Strut_Inner_Rear_L/R`, `Strut_Outer_Front_L/R`, `Strut_Outer_Rear_L/R`, `Cabane_L/R`,
`Wires_L/R`, `Wires_Cabane`, `Wires_Tail`, `Gravity_Tank`, `Radiator`, `Radiator_Supports`,
`Radiator_Pipes`, `Exhaust`, `Stab_H_L/R`, `Stab_V`, `Tail_Struts_L/R`, `Tail_Control_Cables`,
`Gear_Legs_L/R`, `Gear_Bracing_Wires`, `Axle_Fairing`, `Tail_Skid_Mount`.

Engine bay: `Engine_Crankcase`, `Engine_Bearers`, `Engine_Cylinders`, `Engine_Water_Header`,
`Engine_Intake`, `Engine_Accessories`.

Cockpit: `Cockpit_Structure`, `Firewall`, `Cockpit_Floor`, `Seat_Front`, `Seat_Rear`,
`Seat_Front/Rear_Cushion_Legs`, `Fuel_Tank_Main`, `Instrument_Panel`, `Placard_Data`,
`Instr_RPM_Rear`, `Instr_Altimeter_Rear`, `Instr_FuelPress_Rear`, `Sw_Magneto_Rear_Plate`,
`Knob_Fuel_Cock_Plate`, `Rudder_Bar_Pedestal_Front/Rear`, `Control_Linkage`,
`Throttle_Quadrant`, `Fuel_Pump_Body`, `Starter_Magneto_Body`, `Cockpit_LOD1`.

Pivots (each with `_Mesh`): `Aileron_L/R` (+ `_Hinge`, `_Horn`, `_Markings`), `Elevator_L/R`
(+ `_Hinge`, `_Horn`), `Rudder` (+ `_Hinge`, `_Horn`, `_Markings`), `Prop_1` (+ `Prop_1_Disc`),
`Gear_Axle`, `Wheel_Main_L/R` (children of `Gear_Axle`), `Tail_Skid`, `Ctl_Column_Front/Rear`,
`Ctl_Wheel_Front/Rear` (+ `_Hinge`, children of the columns), `Ctl_Rudder_Bar_Front/Rear`,
`Ctl_Throttle`, `Ctl_Fuel_Pump`, `Ctl_Starter_Magneto`, `Sw_Magneto_Rear`, `Knob_Fuel_Cock`,
`Instr_RPM_Rear_Needle`, `Instr_Altimeter_Rear_Needle`, `Instr_FuelPress_Rear_Needle`.

Points: `Pt_Eye` (pilot, rear seat), `Pt_Eye_Observer` (front seat), `Pt_Head_Pivot`,
`Pt_Hand_L/R`, `Pt_Thrust_1`, `Pt_Exhaust_1`, `Pt_AC_Wing` (area-weighted biplane reference),
`Pt_AC_Wing_Upper`, `Pt_AC_Wing_Lower`, `Pt_AC_Stab_H`, `Pt_AC_Stab_V`,
`Pt_Gear_Contact_Main_L/R`, `Pt_Gear_Contact_Tail`, `Pt_Cam_Chase`, `Pt_Cam_Tail`,
`Pt_Cam_Wing_L/R`.

Dropped from the generic contract because this aircraft has no such part: flaps, trim, spoilers,
slats, airbrake, canopy, nose gear, gear doors, retraction, pedals (it has rudder bars), brakes,
lights, lamps, hardpoints, armament, `Gear_Wells`, `Engine_1` (the engine does not rotate).
Duplicated per cockpit where the drawings show both: column, wheel, rudder bar, seat. Pilot only
(no front-seat counterpart on the drawings): throttle, fuel pump, starting magneto, magneto
switch, fuel cock, instruments.

## extras.fsim (schema 1 of this aircraft)

`schema, domain, id, name, frame{forward,right,up,units,datum,datum_offset_m}`,
`mass{empty_kg, reference_kg, max_takeoff_kg, cg_m, cg_percent_mac, inertia_kgm2{Ixx..Iyz},
inertia_products, budget[{part,kg,cg_m,box_m}]}`,
`dimensions{length_m, span_m, height_m, height_level_m, wing_area_m2, mac_m, aspect_ratio,
wing_area_upper_m2, wing_area_lower_m2, gap_m, stagger_m, fuel_tank_main_l}`,
`surfaces[{name,kind,area_m2,span_m,mac_m,root_chord_m,tip_chord_m,incidence_deg,dihedral_deg,sweep_le_deg,ac_m}]`
for `Wing_Upper_L/R`, `Wing_Lower_L/R`, `Stab_H_L/R`, `Stab_V`,
`controls[{node,kind,axis,positive,command_sign,min_deg,max_deg,rest_deg,hinge_m[2],area_m2,chord_ratio,surface}]`
(ailerons name `Wing_Upper_*` as their surface), `sign_convention`,
`engines[{node,kind,type,thrust_point,thrust_dir,prop_diameter_m,blades,spin,spin_axis,spin_sign,rotating_nodes:["Prop_1"],disc}]`,
`gear{retractable,configuration,legs[],track_m,wheelbase_m,static_pitch_deg}`, `eye`,
`eye_observer`, `cockpit{group,instruments[],controls[],switches[],lamps[]}`, `groups`,
`coverage_table`, `budgets{tris{},texture_mb,file_mb,limits{}}`, `bounds_m`, `colliders_file`,
`colliders_sha256`, `colliders{hull,hull_tolerance_m,bounds,primitives[]}`, `lods[]`, `lod_rule`,
`hidden_rule`.

Biplane reference values: `wing_area_m2` is the sum of all four panels; `mac_m` and `Pt_AC_Wing`
are the area-weighted means of the upper and lower wings; `cg_percent_mac` is measured from the
area-weighted leading edge of that mean chord. Per-panel `span_m` is the panel's own span (root
to tip); `tip_chord_m` at 95 % of it (the upper tip includes the aileron overhang).

Inertia: full tensor about the CG in file axes; products are `Ixy = sum(m*x*y)` (off-diagonal
tensor elements are `-Ixy`).

Collision file: `COL_Hull` (convex hull, 135 vertices, encloses every visual vertex within
`hull_tolerance_m` = 0.02 m), `COL_Bounds_box`, and the primitive compound
`COL_Fuselage_capsule`, `COL_Wing_Upper_L/R_box`, `COL_Wing_Lower_L/R_box`, `COL_StabH_box`,
`COL_StabV_box`, `COL_Nose_box`, `COL_Radiator_box`, `COL_Gear_box`. Each primitive's extras
are USF `ColliderData` (`shape`, `size`, `offset`) plus `orientation_deg` and `parent`. Gear
contact is not a collider: use `Pt_Gear_Contact_*` and their `extras.gear`.

## Numbers and where each comes from

"plan" = the booklet (Kartonowe ABC / GPM card model, technical data and sheets), "3-view" =
`reference/d7c43944-a2d9-4558-a35d-9459dac78122.jpeg`, "web" = the sources named in the spec.

### Calibration

The 3-view is a photograph of a printed sheet without a legible scale bar, and the photograph
scales the two page axes differently, so each view has its own scale (pixels of the original
photo; side view rotated -90 deg and flipped so the nose is left and the wheels down):

| view | scale | calibrated by | residual check |
|---|---|---|---|
| side, along the fuselage | 152.5 px/m | prop hub face x = 32 to rudder trailing edge x = 1200 = 7.65 m (plan length) | model length 7.66 m (+0.1 %) |
| side, vertical | 160.0 px/m | wheel 120 px = 0.75 m (web 750 x 99 mm) | prop 430 px = 2.69 m (front view 2.70 m) |
| front, spanwise | 145.8 px/m | upper half span 933 px = 6.40 m (plan span 12.8 m) | lower half span 820 px -> lower span 11.25 m (web 11.1 m); track 305 px = 2.09 m |
| bottom view (sheet Ark.6) | 104.4 px/m | prop to rudder = 7.65 m | fuselage widths |
| top view (sheet Ark.6) | 106.7 px/m | prop to rudder = 7.65 m | chord 1.81 m (side view 1.91, bottom view 1.89) |

Reading accuracy is about 2-3 px, i.e. +-2 cm along the fuselage and +-3 cm across the span.

The sheet has two side views (A: the middle one, B: the left one, both rotated to nose-left). The
photographed page is curled, and since one view is the mirror image of the other, the curl moves
them in opposite directions: they agree at s 2 and differ by 0.05 m at s 3.9 and about 0.2 m at
the tail (B tail-high, A tail-low). Every height above the thrust line (fuselage lines, tailplane,
fin and rudder, tail skid, axle) is the mean of the two. View A: prop face x 18, rudder trailing
edge x 1150 -> 148 px/m along, 147 px/m vertical (0.75 m wheel 110 px, 2.70 m propeller 390 px).
View B: the scales in the table above. The deck crown is a difference within one view, so the curl
cancels.

### Dimensions

| quantity | value used | source |
|---|---|---|
| length | 7.65 m target; model 7.66 m | plan (booklet), web 7.63 |
| span (upper) | 12.80 m; model 12.80 m | plan; web 12.8 (B.II) / 12.96 (B.IIa). The front view supports 12.8 (it is the calibration, but the chord/span ratio of the top view agrees within 1 %) |
| span (lower) | 11.20 m | front view 11.25 m, web 11.1 m |
| height (3-point) | model 3.25 m; booklet 3.15 m | the two side views of the 3-view, averaged (see Calibration); see Deviations |
| chord (both wings) | 1.88 m | mean of side 1.91, top 1.81, bottom 1.89 |
| stagger | 0 | side view: both leading edges at x = 213/212 px. The spec expected the upper wing forward; the drawing does not show it (and web says 0) |
| gap | 1.93 m (chord lines) | side view 309 px / 160 px/m; web estimate 1.7 m |
| dihedral | upper 0 deg, lower 1.6 deg | side view: the upper wing band is only its own thickness, the lower band rises 26 px over the span; web 2 deg (both, a summary figure) |
| sweep | 0 | top view; web 0.5 deg is within reading accuracy |
| incidence | 1.0 deg | side view 0 +- 1 deg; 1 deg chosen as typical |
| airfoil | thin cambered: 6.5 % thick, 4.5 % camber at 35 % | "Przekroj przez skrzydlo" drawing on `69c048c9-...jpeg` (thickness and camber read, NACA-style distribution assumed) |
| wing tips | straight, rounded corners: 0.32 m spanwise, LE corner 0.32 m, TE corner 0.18 m | top view, Ark.4 strips |
| tip closing | no flat end plates. Wings and ailerons: over the 0.32 m tip zone the section thickness scales by sqrt(1-u^2) (u = 0 at the zone start, 1 at the tip; 9 stations spaced by angle), so the last ring is the camber line and the skins meet in a rounded tip bow; that ring is welded (`meshkit.weld`) so normals run smoothly round it, no end cap. Tailplane, elevators, fin, rudder: `lens_plate` closes every free edge with a quarter ellipse (inset in plane, half thickness across), and the elevator and rudder outlines are a Catmull-Rom curve through the drawn points. Camouflage UVs on these surfaces use one fixed projection (top for wings and tailplane, side for fin and rudder), so the pattern runs on round the tip. Close-ups: `docs/renders/albatros_b2_tip_*.png` | owner's bug report 2026-12-05, top view |
| upper TE cut-out over the pilot | half width 0.45 m, depth 0.20 m | top view, museum photo |
| lower wing root cut-outs | from LE + 0.89 m to the TE, from the root to x = 0.80 m | bottom view, museum photo |
| ailerons (upper only) | x 3.70 m to the tip, hinge at s 2.48 (0.58 m chord), TE 0.12 m behind the wing TE | top view, front view, side view |
| interplane struts | two bays: x 2.54 m (26a/26b) and 5.32 m (26cd), at 9 % and 46 % chord | front view 370 / 775 px, side view |
| wing area | 43.10 m^2 (upper 24.41, lower 18.70) | integrated from the built planforms; web 40.1 (aircraftinvestigation.info) / 40.6 (Herris). +6 % over web: the drawn chord (1.88 m) is larger than the web's 1.6-1.8 m estimate; the drawings win per the spec |
| MAC | 1.88 m (area-weighted) | derived |
| aspect ratio | 3.80 (span^2 / total area) | derived |
| fuselage | top longeron `FUS_ZT`, bottom `FUS_ZB`, deck crown `FUS_CROWN`, widths `FUS_HW` | heights: mean of the two side views (below); crown: the owner's trace of the top outline on side view A minus the longeron line in the same view; widths: bottom view. Top longeron nearly level (0.26-0.30) from the engine bay to s 5, then a straight fall to 0.23 at the rudder post; convex belly, deepest (-0.59) under the lower wing, which sits on the bottom longerons. The top deck is crowned over the longerons: from 0 at the nose cap up to 0.19 m at the observer's windscreen (deck top 0.46), 0.14 between the cockpits, running out by s 6; the round crew openings are cut into it (the dips of the drawn outline), and an opening over the cylinders (`ENGINE_OPENING`). Section: a rectangle with rounded corners (`FUS_R`, rounded all round only at the nose cap, from s 0.55 back sharp longeron edges r 8-12 mm) under the crowned deck. Per the museum and card-model photos (owner, 2026-12-04), the owner's reference renders and sheets 10a-10c |
| cockpits | front (observer) s 1.38-2.04, rear (pilot) s 2.45-3.10, **round** openings (ellipses 0.66 x 0.65-0.66 m) with padded leather rolls | top view, Ark.2 sheet 10c, reference renders |
| pilot eye | s 2.98, z 0.56 above the thrust line (seat at z -0.24) | over the crowned deck (0.44 ahead of the opening) and through the windscreen |
| observer eye | s 1.88, z 0.54 | as the pilot's |
| tailplane | LE root s 4.90, tip s 7.0-7.55, span 3.70 m; elevator hinge s 7.00 | bottom view, Ark.3 template 16 |
| fin / rudder | fin (5.23, 0.33)-(7.04, 1.17); rudder hinge s 7.04, top z 1.32, TE s 7.66 | side view, Ark.3 templates 17 / 19 |
| wheels | 0.75 m, centre s 1.36 z -1.48, track 2.09 m | web 750 x 99; side views A (-1.42) and B (-1.53) averaged, front view |
| tail skid | pivot s 6.35 z -0.09, contact s 7.0 z -0.32 | side view |
| static pitch | 15.9 deg | from wheel and skid contact; the side view gives 16.4 deg |
| propeller | 2.70 m, two blades, right-hand tractor, pitch 2.45 m (assumed) | side 430 px vertical, front 395 px; web 2.77 estimated |
| engine | Mercedes D.II 120 PS, six separate cylinders at s 0.38 + 0.16 i, heads z 0.59 | plan (booklet: D.II or Argus), side view; default of the owner's open point 3 |
| radiator 27 | 0.65 W x 0.34 H x 0.13 D, centre s 1.10, z 1.01-1.35, at the upper-wing LE, top flush with the wing, on V supports | side view (z 1.0-1.25), sheet Ark.1 21/27, reference renders (sits a little higher: see Deviations) |
| gravity tank 22 | under the centre section, s 1.48-1.98, 0.32 x 0.15 m (24 l) | booklet 22, side view |
| main tank 2 | s 2.08-2.42, as wide as the fuselage allows: 134 l in the model (spec 132 l) | booklet 2, PAWA panel photo |
| control travel | aileron +-20, elevator +-25, rudder +-30, column +-18, wheel +-90, rudder bar +-25 deg | assumed (no source gives them) |
| mass | empty 720 kg, reference 1012 kg, max takeoff 1079 kg | plan (empty), web (MTOW, pl.wikipedia / Herris) |

### Mass budget

All splits are **assumed** (spec: "mark every budget item as assumed"); the centre of each item is
the area centroid of the named nodes unless stated.

| item | kg | nodes / position |
|---|---|---|
| engine Mercedes D.II, dry | 212 | crankcase, cylinders, intake, accessories, water header |
| propeller | 18 | `Prop_1_Mesh` |
| radiator, coolant, pipes | 35 | `Radiator`, `Radiator_Pipes`, `Radiator_Supports` |
| exhaust, engine bearers, nose plate | 15 | |
| fuselage structure | 175 | `Fuselage` |
| upper wing with ailerons | 75 | |
| lower wing | 60 | |
| struts, cabane, bracing | 25 | |
| tailplane and elevators | 14 | |
| fin and rudder | 7 | |
| undercarriage | 45 | |
| tail skid | 4 | |
| tanks, empty | 15 | `Fuel_Tank_Main`, `Gravity_Tank` |
| seats, controls, instruments | 20 | |
| **empty** | **720** | plan 720 kg |
| pilot | 80 | s 2.92 |
| observer | 80 | s 1.84 |
| fuel 146 l | 105 | main + gravity tank |
| oil 13 l | 12 | s 0.80 |
| equipment | 15 | s 2.30 |
| **reference** | **1012** | |

The engine, exhaust, radiator, tanks and cockpit items are slightly asymmetric (exhaust on the
right, intake and throttle on the left); their lateral offset (0.8 mm for the whole aircraft) is
neglected so that the mirror plane stays x = 0 (`centreline=True` in `geom.py`).

Result: CG at s 2.00, z 0.14 above the thrust line, **44 % of the reference MAC** (see open
questions). Inertia about the CG (file axes): Ixx 2491, Iyy 4058, Izz 2361 kg m^2.

## Livery

The owner confirmed the card model's camouflage, **"Alb. B.II 1302/15 Ada"** (sheets Ark.1, 2, 5, 6).

- Serial /15 vs /17: the card model prints **1302/15** and the museum states its exhibit imitates
  "1302/15 Ada"; only the profile illustration (`Albatros-B-IIa-L.30-3.jpg`) captions the machine
  1302/17. The model follows the confirmed card-model livery: **1302/15**.
- Camouflage: an irregular patch pattern (2.5 m tile, laid out by `skin.py`, mirrored between port and
  starboard) in the three swatches of
  Ark.5 "ZAPAS KOLORU", white-balanced against the sheet's paper: brown (0.42, 0.33, 0.24), dark
  brown/maroon (0.40, 0.26, 0.24), olive (0.35, 0.37, 0.30). Undersides light blue (0.62, 0.74,
  0.77), the fourth swatch. The patch pattern itself is generated, not traced from the sheets.
- Grey bare metal only on the nose cap 10e (ahead of a slanted seam: s 0.40 at the top
  longeron, s 0.62 at the bottom one), the top deck and a 45 mm sill strip along the top longeron
  ahead of s 1.30, and the underside ahead of s 1.00 (`NOSE_CAP_S`, `NOSE_DECK_S`,
  `NOSE_SILL_H`, `NOSE_CHIN_S` in geom.py). The side panels with the louvres behind the cap carry
  the camouflage, as on the museum aircraft and the card-model photos; struts and undercarriage legs brown wood
  (Ark.5 13c/13cP), wheels grey (zinc-oxide) rubber tyres with steel rims and spokes.
- Chequerboards (red top-left as seen from outside): fuselage sides at s 2.85-3.47, rudder both
  sides; upper wing top near the tips (with a white border and red outline, split at the aileron
  hinge); lower wing undersides.
- "ADA" in white on both sides; a small portrait above it on the starboard side and a small figure
  beside it on the port side (both simplified: the sheets show them only a few millimetres tall).
- Port side only: the blue panel with the stylised eye (Ark.2 10aL), and the black lettering
  "Alb. B.II 1302/15" on the rear fuselage.

## Surface

Camouflage, light blue undersides and grey metal (`Mat_Camo`, `Mat_Under_Blue`, `Mat_Metal_Grey`) share one atlas (`skin.py`): `Tex_Skin`
(colour, 2048 px), `Tex_Skin_Normal` (relief, 2048 px) and `Tex_Skin_ORM` (G roughness, B metalness, R unused;
1024 px). Scale: 210 px/m on the wings' upper sides, 240 on fuselage and nose sides, 180 on undersides and tail. Port and starboard use the same part of the atlas. The markings keep their own colour
texture and take relief and roughness from the atlas through a second UV set (`TEXCOORD_1`).

| what | value | source |
|---|---|---|
| wing ribs | 15 a side at 0.397 m (upper), 12 at 0.418 m (lower) | booklet Ark.1, Ark.4 |
| short ribs between them | to 1.16 m (upper), 0.30 m (lower) behind the leading edge | booklet Ark.1, Ark.4 |
| ribs of tailplane, elevators, fin and rudder | 3, 3, 2 and 3 | booklet Ark.5 |
| joints of the fuselage plywood | s 1.55, 2.98, 3.49, 4.75 m | booklet Ark.2 (sheets 10a-10c) |
| nails along those joints | | pitch assumed |
| sag of the fabric between ribs | 6 mm on 0.37 m | assumed |
| rib tapes, stitches | 40 mm wide, pitch 75 mm | assumed |
| fading, dirt and oil | from the engine aft | assumed |
| wood grain of the struts | `Tex_Wood_Strut` | assumed |

Ambient occlusion: 64 rays a vertex, reach 1.5 m, with the controls at rest, in `COLOR_0`
(`extras.color0 = "occlusion"` on every material: the application takes it off the light of the sky and the
ground only, a plain viewer multiplies the colour by it). The propeller, glass and the markings shade nothing.

## Plan coverage

| item | source | node | status |
|---|---|---|---|
| 1 fuselage frame, interior skins 1a-1k, bulkheads | exploded view, Ark.2 | `Cockpit_Structure`, `Firewall` | modelled |
| 1 cockpit floor | Ark.2 | `Cockpit_Floor` | modelled |
| 2 main fuel tank between the cockpits | booklet 2, PAWA photo | `Fuel_Tank_Main` | modelled |
| 3 rudder bars (orczyk), front and rear | Ark.1 assembly 3 | `Ctl_Rudder_Bar_Front`, `Ctl_Rudder_Bar_Rear` | modelled |
| 4 control columns with hand wheels, front and rear | Ark.1 assembly 4 | `Ctl_Column_Front`, `Ctl_Wheel_Front`, `Ctl_Column_Rear`, `Ctl_Wheel_Rear` | modelled |
| 4 control linkage (torque tube, rudder-bar cables) | exploded view | `Control_Linkage` | modelled |
| 5 / 5a levers: throttle quadrant (pilot) | Ark.1 parts 5-8 (verify: purpose of lever 5 not legible) | `Ctl_Throttle`, `Throttle_Quadrant` | modelled |
| 6 instrument panel with dials (verify dial faces) | Ark.6, PAWA photo | `Instrument_Panel`, `Instr_RPM_Rear`, `Instr_Altimeter_Rear`, `Instr_FuelPress_Rear`, `Placard_Data` | modelled |
| 6 magneto switch and fuel cock on the panel (verify) | PAWA photo | `Sw_Magneto_Rear`, `Knob_Fuel_Cock` | modelled |
| 7 lever: starting magneto crank (verify) | Ark.1 part 7 | `Ctl_Starter_Magneto`, `Starter_Magneto_Body` | modelled |
| 8 fuel hand pump | booklet 8 | `Ctl_Fuel_Pump`, `Fuel_Pump_Body` | modelled |
| 9 seats 9a-9d (plywood buckets, cushions) | Ark.2 | `Seat_Front`, `Seat_Rear`, `Seat_Front_Cushion_Legs`, `Seat_Rear_Cushion_Legs` | modelled |
| 10a-10c fuselage skins, panel lines, markings | Ark.2 | `Fuselage`, `Fuselage_Markings_Port`, `Fuselage_Markings_Starboard` | modelled |
| 10a-10c printed panel lines and rivets | Ark.2 | `Fuselage` | texture-only (`skin.py`: joints and their nails) |
| 10c / 10f / 10g cockpit coamings | Ark.2, museum photo | `Cockpit_Coamings` | modelled |
| 10d / 10e nose panels, front plate, louvres | side view, Ark.2 | `Nose_Plate`, `Nose_Louvres_L`, `Nose_Louvres_R` | modelled |
| 11 engine: crankcase, six cylinders 11b-11g, valve gear | exploded view, Ark.5 | `Engine_Crankcase`, `Engine_Cylinders`, `Engine_Bearers` | modelled |
| 12 engine pipes: water header 12d, intake 12a/12b, magnetos 12h-12j | exploded view, Ark.5 | `Engine_Water_Header`, `Engine_Intake`, `Engine_Accessories` | modelled |
| 12 exhaust (right side) | booklet "prawa strona", museum photo | `Exhaust` | modelled |
| 13 undercarriage V-struts | Ark.5 13c, side + front view | `Gear_Legs_L`, `Gear_Legs_R`, `Gear_Bracing_Wires` | modelled |
| 13a axle fairing, bungee-sprung axle | Ark.1 assembly 13 | `Axle_Fairing`, `Gear_Axle` | modelled |
| 14 wheels 14a-14d (tyre, rim, spokes, hub) | Ark.3, Ark.6, museum photo | `Wheel_Main_L`, `Wheel_Main_R` | modelled |
| 14 wheel covers | booklet 14 | `Wheel_Main_L` | omitted(drawn spokes left open as in the 3-view and the museum photo; verify) |
| 15 tail skid with shock cord | side view, booklet 15 | `Tail_Skid`, `Tail_Skid_Mount` | modelled |
| 16 tailplane halves | Ark.3, Ark.5 16a | `Stab_H_L`, `Stab_H_R` | modelled |
| 17 fin | Ark.3, Ark.5 17a | `Stab_V` | modelled |
| 18 elevators L/R with horns | Ark.5 18a | `Elevator_L`, `Elevator_R`, `Elevator_L_Horn`, `Elevator_R_Horn` | modelled |
| 19 rudder with chequerboards and horn | Ark.5 19a | `Rudder`, `Rudder_Markings`, `Rudder_Horn` | modelled |
| 20 tail struts 20/20a/20b and tail bracing | assembly sheet, Ark.5 | `Tail_Struts_L`, `Tail_Struts_R`, `Wires_Tail` | modelled |
| 16-19 control cables to the horns | assembly sheet | `Tail_Control_Cables` | modelled |
| 21 cabane (piramidka) with cross wires | Ark.1 21/27, side view | `Cabane_L`, `Cabane_R`, `Wires_Cabane` | modelled |
| 22 gravity tank with feed pipe | Ark.1 22, side view | `Gravity_Tank` | modelled |
| 23 / 23a windscreens | booklet 23, side view | `Windscreen_Front`, `Windscreen_Rear` | modelled |
| 24 lower wing with root cut-outs and underside chequers | Ark.4, Ark.6, bottom view | `Wing_Lower_L`, `Wing_Lower_R`, `Wing_Lower_L_Markings`, `Wing_Lower_R_Markings` | modelled |
| 25 upper wing with TE cut-out and top chequers | Ark.4, Ark.6, top view | `Wing_Upper_L`, `Wing_Upper_R`, `Wing_Upper_L_Markings`, `Wing_Upper_R_Markings` | modelled |
| 26 interplane struts 26a/26b (inner), 26cd (outer) | front + side view | `Strut_Inner_Front_L`, `Strut_Inner_Rear_L`, `Strut_Outer_Front_L`, `Strut_Outer_Rear_L`, `Strut_Inner_Front_R`, `Strut_Inner_Rear_R`, `Strut_Outer_Front_R`, `Strut_Outer_Rear_R` | modelled |
| 26 bracing: flying, landing and incidence wires with turnbuckles | 3-view | `Wires_L`, `Wires_R` | modelled |
| 27 radiator on V supports, water pipes 27c / 27d | Ark.1, Ark.5, side view | `Radiator`, `Radiator_Supports`, `Radiator_Pipes` | modelled |
| 28 ailerons (upper wing) with chequer part, horns, cables | Ark.1, top view | `Aileron_L`, `Aileron_R`, `Aileron_L_Markings`, `Aileron_R_Markings`, `Aileron_L_Horn`, `Aileron_R_Horn`, `Cables_Aileron_L`, `Cables_Aileron_R` | modelled |
| 29 propeller (laminated wood) | exploded view, side + front view | `Prop_1`, `Prop_1_Disc` | modelled |
| step / hand-holds on the fuselage sides | side view | `Step_L`, `Step_R` | modelled |
| armament, bombs | spec open point 2 | `Aircraft` | omitted(none on the drawings; owner default none) |

## Budgets (actual)

| budget | limit | actual |
|---|---|---|
| exterior LOD0 triangles | 150 000 | 47 799 (LOD1 19 110, LOD2 8 058) |
| cockpit LOD0 triangles | 60 000 | 9 450 (`Cockpit_LOD1` 1 285) |
| engine bay LOD0 triangles | 60 000 | 3 672 (LOD1 1 298, LOD2 386) |
| textures (decoded, with mipmaps) | 128 MB | 70.3 MB |
| visual file | 150 MB | 9.3 MB; colliders file 0.06 MB |

Textures: `Tex_Skin` and `Tex_Skin_Normal` 2048^2, `Tex_Skin_ORM` 1024^2, `Tex_Markings` 2048 x 1024, `Tex_Dials` 2048 x 1024,
`Tex_Wood_Prop` 256^2, `Tex_Wood_Strut`, `Tex_Wood_Ply` 256^2, all generated with fixed seeds.

## Deviations

- **Height 3.25 m vs the booklet's 3.15 m (+3.2 %).** The model follows the 3-view (both side
  views averaged). Getting 3.15 m would need the gap cut or a 3 % smaller vertical scale (then the
  wheel would be 0.73 m, against the web's 750 mm). The validator holds the height to 5 % instead
  of 1 % for this reason.
- **Wing area 43.1 m^2 vs web 40.1-40.6 m^2 (+6 %).** Derived from the drawn planforms as the spec
  asks; the drawn chord 1.88 m is larger than the web's estimate.
- **Stagger 0**: the spec expected the drawings to show the upper wing forward; they do not.
- **Upper wing dihedral 0** (web: 2 deg for both wings): the side view shows the upper wing flat.
- **Exhaust**: short stubs on the right curving down (booklet's right-hand engine view, museum
  photo), not the tall stack of the profile illustration. The thick pipe over the engine on the
  3-view is the radiator's water pipe (`Radiator_Pipes`).
- **Radiator height**: the reference renders show it standing a little above the upper wing; the
  3-view puts it lower (z 1.0-1.25). The model puts its top flush with the wing; raising it to the
  renders' position would make the 3-point height 3.43 m.
- Instruments, the magneto switch, the fuel cock and the starting-magneto crank follow period
  practice; the printed dial faces are too small to read (marked verify).
- Of the panel lines and rivets of sheets 10a-10c, the joints between the plywood sheets and their nails
  are drawn; the smaller covers are not.

## Open questions

1. CG at 43 % MAC with the assumed mass split is aft for a WWI two-seater (typically ~30 %). The
   fuselage's 175 kg sits at its skin's area centroid (s ~3.2); a real split puts more of it forward
   (engine bearers, longerons). Owner decision: keep, or move fuselage mass forward.
2. Height: accept the drawing's (model 3.25 m), or scale the vertical to the booklet's 3.15 m?
3. Engine D.II 120 PS vs D.III 160 PS (museum): D.II kept (geometry is the same inline six).
4. Optional visual load (bombs, observer's gun): none, per the default.
