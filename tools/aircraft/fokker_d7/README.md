# fokker_d7: Fokker D.VII no. 22.04, 15 Eskadra Myśliwska, Polish Air Force, September 1920

Class label (free text, never a code path): WWI single-seat **unequal-span single-bay biplane**
fighter with a fixed inline engine and two synchronised machine guns.

This directory is the complete, self-contained development pipeline of this one aircraft. It
produces two files and nothing else reaches the simulator:

```
public/models/fokker_d7/fokker_d7.glb             visual model, extras, no COL_*
public/models/fokker_d7/fokker_d7_colliders.glb   COL_* only
```

The application reads them through `src/aircraft/fokker_d7/model.ts` (contract check, nodes by
name). Nothing in `src/` or `public/` refers to this directory. No code here is shared with any
other aircraft: `build.py`, `export.py`, `validate.mjs` and `lib/` started as a deliberate copy of
another aircraft's pipeline skeleton (spec: "Closest existing aircraft"); geometry, cockpit,
textures, node tree and this README were written for the D.VII.

Spec: `docs/prompts/aircraft/fokker_d7.md` (reference file map, livery, structure notes).

## Rebuild

Blender 4.5.9 LTS (its own Python and numpy; no pip packages), Node 24 for the check.

```sh
BLENDER=/Applications/Blender.app/Contents/MacOS/Blender
$BLENDER -b --factory-startup -P tools/aircraft/fokker_d7/build.py      # out/fokker_d7.blend
$BLENDER -b tools/aircraft/fokker_d7/out/fokker_d7.blend -P tools/aircraft/fokker_d7/export.py
npm run model:check:fokker_d7                                          # validate.mjs
```

| file | role |
|---|---|
| `geom.py` | all dimensions; fuselage lofted from traced sections, nose panels with cut louvres, radiator and shutters, wings with the G-G section, tail, struts, undercarriage, engine, guns, propeller; node, mass-budget, control and collider registries |
| `cockpit.py` | the cockpit: tube structure, firewall, floor, seat + harness, headrest, tank, panel and dials, compass, stick with triggers, rudder bar with pedals, throttle and spark, pump, starting magneto, cocking handles, coaming, windshield |
| `textures.py`, `lib/texgen.py` | procedural textures (fixed seeds): five-colour lozenge (upper and lower print, laid out by `skin.py`), markings atlas ("22.04", chequerboards), dials atlas, wood |
| `skin.py` | the skin atlas: colour, relief and roughness, drawn in metres at their place on the aircraft (see "Surface"); `python3 skin.py <dir>` writes the three images for a look (needs Pillow) |
| `lib/skinkit.py`, `lib/surface.py` | atlas and paint layers of `skin.py`; its material nodes and UVs in Blender |
| `lib/occlusion.py` | ambient occlusion of every vertex |
| `lib/meshkit.py`, `lib/measure.py` | mesh primitives; planform rasteriser and mass properties |
| `build.py` | Blender objects, materials, UVs, modifiers (solidify, boolean cuts), LODs, colliders, `extras.fsim` -> `out/*.blend`, `out/build_extras.json` |
| `export.py` | plain `.glb` export (no Draco, no meshopt), extras into the JSON chunk, copy to `public/` |
| `validate.mjs` | `npm run model:check:fokker_d7` |
| `reference/` | the owner's photos: Luranc plans 35-1/35-2, card-model booklet no. 41 pages, two archive photos (map in the spec) |

The build is deterministic: two consecutive build + export runs give byte-identical `.glb` files,
so `colliders_sha256` in the visual file's extras identifies the colliders file.

## Conventions

- Units: metres, kilograms, degrees, seconds.
- File frame: nose **-Z**, right wing **+X**, up **+Y** (authoring frame in Blender: nose +Y,
  right +X, up +Z). The aircraft at identity orientation flies north.
- **Origin = centre of mass at the reference loading (812 kg).** Authoring datum: front face of the
  propeller hub on the thrust line (crankshaft axis); `frame.datum_offset_m` gives it relative to
  the CG. Station s = metres aft of the datum.
- Root node `Aircraft`, `extras.fsim` = JSON **string**, `"domain": "aircraft"`, `"id": "fokker_d7"`,
  `"schema": 1` (counted for this aircraft only).
- Groups: `Exterior`, `Cockpit`, `Engine_Bay`. Every mesh node is under exactly one group. Following
  the spec's structure notes, the radiator core, the exhaust collector and all engine parts are in
  `Engine_Bay`; the radiator shell, the shutters and the cowl panels are `Exterior`.
- Moving part = empty pivot `<Name>` with identity rest rotation + child `<Name>_Mesh`; where the
  axis is not a file axis a static `<Name>_Hinge` carries the frame: `<Name>_Hinge` -> `<Name>` ->
  `<Name>_Mesh`. Rotate the pivot; never touch `_Hinge`.
- `extras.lod` on every mesh node: 0, 1 or 2; `<Node>_LOD1/_LOD2` are siblings of the LOD0 mesh.
  `Cockpit_LOD1` is the single reduced cockpit mesh for views from outside.
- `extras.hidden = true` (`Prop_1_Disc`): hidden until the application shows it.
- Markings are separate meshes 3-4 mm above the skin (`*_Markings`, alpha mask).
- Left/right parts are mirror images about x = 0 (checked to 1 mm), except `Gun_L/R` and
  `Ctl_Cocking_L/R`: the two guns are identical copies (belt feed and cocking handle on the right of
  each receiver), not mirror images. Asymmetric single parts carry no suffix (`Exhaust`,
  `Engine_Intake`, `Fuselage_Markings_Port/Starboard`).

### Sign conventions

| node | positive rotation about local +X | range (deg) |
|---|---|---|
| `Aileron_Upper_R/L` (upper wing only, slanted hinge) | trailing edge **down** (each node); roll command: `angle = command * command_sign`, +1 right, -1 left | -22 .. +22 |
| `Elevator_L/R` | trailing edge **down** | -25 .. +25 |
| `Rudder` | trailing edge **left** (nose yaws right) | -30 .. +30 |
| `Radiator_Shutter_1..8` (`_Hinge`: local X vertical) | slat opens; 0 = closed (rest), 80 = open; driven by `Ctl_Radiator_Shutter` | 0 .. 80 |

| node | axis (local) | positive |
|---|---|---|
| `Prop_1` | Z (thrust axis) | `spin: cw_from_pilot`, `spin_sign = -1`; only the propeller turns |
| `Wheel_Main_L/R` | X (axle), wraps | |
| `Gear_Axle` | translation +Y, 0 .. 0.06 m | bungee-sprung axle moves up with both wheels |
| `Tail_Skid` | X, 0 .. 10 | tip up |
| `Ctl_Stick` | X, -20 .. 20 | stick aft (pitch) |
| `Ctl_Stick_Roll` (child of `Ctl_Stick`, `_Hinge` local X = fore-aft) | X, -18 .. 18 | stick right |
| `Btn_Trigger_L/R` (children of `Ctl_Stick_Roll`) | Y, `extras.positions` released / pressed; `extras.fires` names the gun | |
| `Ctl_Rudder_Bar` | Y, -25 .. 25 | right foot forward |
| `Ctl_Pedal_L/R` (children of the bar) | X, -20 .. 20 | toe forward (follower) |
| `Ctl_Throttle` | X, -50 .. 0 | lever aft closes |
| `Ctl_Spark` | X, -30 .. 0 | lever aft retards |
| `Ctl_Pump` | translation +Z, 0 .. 0.09 m | handle pulled aft |
| `Ctl_Radiator_Shutter` | translation +Z, 0 .. 0.06 m | knob pulled aft opens; `extras.control.drives` lists the slats |
| `Ctl_Starter_Magneto` | X, 0 .. 360, wraps | crank |
| `Ctl_Cocking_L/R` | X, 0 .. 70 | handle back; `extras.control.gun` |
| `Sw_Magneto`, `Knob_Fuel_Cock` | Z (panel normal), `extras.positions` (0/M1/M2/2; ZU/AUF/RES) | |
| needles, `Compass_Card` | Z (dial normal) | scale in `extras.instrument.scale` |

## Node list (LOD0)

Exterior, static: `Fuselage`, `Cowl_Front`, `Cowl_Side_L/R`, `Cowl_Top`, `Cowl_Belly`,
`Cowl_Details_L/R` (louvre hoods, access hatch, vent flange, panel seams), `Radiator_Shell`,
`Radiator_Filler_Cap`, `Lifting_Handles`, `Fuselage_Markings_Port/Starboard`, `Coaming`,
`Windshield`, `Headrest`, `Gun_L/R`, `Sight_L/R`, `Wing_Upper_L/R`, `Wing_Upper_L/R_Markings`,
`Wing_Lower_L/R`, `Wing_Lower_L/R_Markings`, `Cables_Aileron_L/R`, `Strut_Interplane_L/R`,
`Cabane_L/R`, `Wires_Tail`, `Stab_H_L/R`, `Stab_V`, `Tail_Struts_L/R`, `Tail_Control_Cables`,
`Gear_Legs_L/R`, `Gear_Bracing_Wires`, `Axle_Wing`, `Tail_Skid_Mount`.

Engine bay: `Engine_Crankcase`, `Engine_Bearers`, `Engine_Cylinders`, `Engine_Valve_Gear`,
`Engine_Water_Pipes`, `Engine_Intake`, `Engine_Magnetos`, `Exhaust`, `Radiator`.

Cockpit: `Cockpit_Structure`, `Firewall`, `Cockpit_Floor`, `Seat`, `Seat_Frame`, `Seat_Harness`,
`Fuel_Tank`, `Instrument_Panel`, `Placard_Data`, `Instr_RPM`, `Instr_Altimeter`, `Instr_Clock`,
`Gauge_Fuel_Pressure`, `Gauge_Air_Pressure`, `Compass`, `Compass_Stand`, `Sw_Magneto_Plate`,
`Knob_Fuel_Cock_Plate`, `Stick_Grip`, `Rudder_Bar_Pedestal`, `Control_Linkage`,
`Throttle_Quadrant`, `Pump_Body`, `Starter_Magneto_Body`, `Cockpit_LOD1`.

Pivots (each with `_Mesh`): `Aileron_Upper_L/R` (+ `_Hinge`, `_Horn`), `Elevator_L/R` (+ `_Hinge`,
`_Horn`), `Rudder` (+ `_Hinge`, `_Horn`, `_Markings`), `Radiator_Shutter_1..8` (+ `_Hinge`),
`Prop_1` (+ `Prop_1_Disc`), `Gear_Axle`, `Wheel_Main_L/R`, `Tail_Skid`, `Ctl_Stick`,
`Ctl_Stick_Roll` (+ `_Hinge`), `Btn_Trigger_L/R`, `Ctl_Rudder_Bar`, `Ctl_Pedal_L/R`,
`Ctl_Throttle`, `Ctl_Spark`, `Ctl_Pump`, `Ctl_Radiator_Shutter`, `Ctl_Starter_Magneto`,
`Ctl_Cocking_L/R`, `Sw_Magneto`, `Knob_Fuel_Cock`, the five `*_Needle`, `Compass_Card`.

Points: `Pt_Eye`, `Pt_Head_Pivot`, `Pt_Hand_L/R`, `Pt_Thrust_1`, `Pt_Exhaust_1`, `Pt_Muzzle_L/R`,
`Pt_AC_Wing` (area-weighted biplane reference), `Pt_AC_Wing_Upper/Lower`, `Pt_AC_Stab_H`,
`Pt_AC_Stab_V`, `Pt_Gear_Contact_Main_L/R`, `Pt_Gear_Contact_Tail`, `Pt_Cam_Chase`,
`Pt_Cam_Tail`, `Pt_Cam_Wing_L/R`.

Dropped from the generic contract because the D.VII has no such part: flaps, trim, spoilers,
slats, airbrake, canopy, nose gear, retraction, brakes, lights, lamps, hardpoints, bomb rack
(spec open point 4), interplane bracing wires, `Engine_1` (the engine does not rotate).

## extras.fsim (schema 1 of this aircraft)

Same layout as the generic prompt's contract: `schema, domain, id, name, frame{...}`,
`mass{empty_kg, reference_kg, max_takeoff_kg, cg_m, cg_percent_mac, inertia_kgm2, budget[]}`,
`dimensions{length_m, span_m, height_m, height_level_m, wing_area_m2, mac_m, aspect_ratio,
wing_area_upper_m2, wing_area_lower_m2, gap_m, stagger_m, fuel_tank_main_l}`, `surfaces[]`
(`Wing_Upper_L/R`, `Wing_Lower_L/R`, `Stab_H_L/R`, `Stab_V`), `controls[]` (the five hinged
surfaces, ailerons name `Wing_Upper_*`), `sign_convention`, `engines[1]`, `gear`, `eye`,
**`weapons[2]`** (`node`, `kind`, `type`, `muzzle`, `trigger`, `cocking_handle`, `synchronised`),
`cockpit{group, instruments[], controls[], switches[], lamps[]}`, `groups`, `coverage_table`,
`budgets`, `bounds_m`, `colliders_file`, `colliders_sha256`, `colliders{}`, `lods[]`, `lod_rule`,
`hidden_rule`.

Biplane reference values: `wing_area_m2` is the sum of all four panels (ailerons and horns
included); `mac_m` and `Pt_AC_Wing` are area-weighted means of the upper and lower wings;
`cg_percent_mac` is measured from the area-weighted leading edge of that chord. `gap_m` is the
vertical distance of the quarter-chord points 0.5 m from the centre line; `stagger_m` the
leading-edge offset.

Collision file: `COL_Hull` (convex hull, 116 vertices, encloses every visual vertex within 0.02 m;
built by adding the farthest-out visual vertex until all are within 0.01 m — the earlier centre
scaling inflated the span by ~15 %),
`COL_Bounds_box`, primitives `COL_Fuselage_capsule`, `COL_Wing_Upper_L/R_box`,
`COL_Wing_Lower_L/R_box`, `COL_StabH_box`, `COL_StabV_box`, `COL_Nose_box`, `COL_Gear_box`.

## Calibration

The Luranc sheets are photographs of printed pages; each view has its own scale, fixed by its
dimension lines, and the remaining readings use the local scale.

| view | scale | fixed by | residual |
|---|---|---|---|
| side (plany1) | 95.6 px/m along, 96.2 px/m vertical; datum x 65 px, thrust line y 200 px | prop hub face .. rudder TE = 6985 | rudder TE 733 px -> 6.985 (0) |
| front (plany1) | 96.4 px/m, centre x 465.75 px | track 1800, interplane struts | track 1.80 (0); struts ±2.975 |
| top (plany2) | 95.1 px/m spanwise, centre x 485.75; 95-98 px/m chordwise | 8900 / 8400 / 7000 spans, 1600 / 1200 chords | upper tips 4.21-4.24 (dim 4.20); horns 4.45 (0) |

Corrections found while calibrating (the spec is updated): the **8400** line is the upper wing over
its tips (8900 = over the aileron horns), the lower span is **7000**; "**178**" is the lower
trailing edge behind the upper trailing edge, the leading-edge stagger measures **0.58 m**;
"**1500**" is upper-wing top surface to lower-wing top surface.

Drawn vs dimension, where they disagree, the **dimension wins**: stabiliser root chord drawn 1.32,
dimension 1.220 (used); wheel drawn 0.765 m, web 740 × 89 (used); propeller drawn 2.78 (side view)
vs 2.67 (front-view circle): 2.78 used, the side view is the better-scaled view.

Fuselage sections (traced side + top views and sections A-E; metres, s = station):

| s | top centre z | flat side ends z | bottom centre z | belly curve | half width |
|---|---|---|---|---|---|
| 0.21 (radiator face) | 0.56 | 0.22 | -0.03 | 0.03 | 0.35 |
| 0.68 (section A) | 0.60 (was 0.51: top line straightened, owner review) | 0.38 | -0.36 | 0.09 | 0.37 |
| 2.03 (section B) | 0.612 | 0.40 | -0.47 | 0 | 0.375 |
| 3.22 (section C) | 0.57 | 0.39 | -0.47 | 0 | 0.368 |
| 4.55 (section D) | 0.42 | 0.37 | -0.37 | 0 | 0.32 |
| 6.43 (tail post) | 0.30 | 0.26 | -0.19 | 0 | 0.03 |

Section shape: flat vertical sides, an elliptical top arch from the "flat side ends" line to the top
centre, a flat bottom from s 1.6 back and a curved belly ahead of it (`FUS_*` tables in `geom.py`).

Nose details read from the side view (both sides alike): louvre slots at s 0.59, 0.785, 1.11 (long),
1.19, 1.27 (upper, short), 1.386 / 1.45 / 1.517 (low group); access hatch s 0.85-1.06,
z -0.10..0.22; round vent r 0.052 at s 1.28, z -0.23; top-cowl lower edge z 0.37 from s 0.51 to 1.39;
filler cap at s 0.405; six rocker bumps at s 0.445 + 0.16 i, tops z 0.655; radiator face s 0.21,
core z 0.05-0.43, 0.70 wide (front view).

Wings: upper LE s 0.94, chord line LE z 1.005, incidence 1.6° (fitted to the drawn top 1.187,
bottom 0.979, TE 0.96); lower LE s 1.52, LE z -0.42, incidence 3.0° (fitted to top -0.30, bottom
-0.455). The "chord incidence 3.5-3.7°" read off the leading-edge nose point alone was rejected: it
puts the drawn top and bottom 4 cm off. Section G-G traced for both wings, thickness tapering to
0.45 (upper) / 0.55 (lower) at the tips (H-H, J-J); lower wing scaled 0.90 (I-I is thinner).

## Numbers and where each comes from

| quantity | value in the model | source |
|---|---|---|
| length | 6.985 m | plan, dimension 6985 (booklet 6.95, web 6.95-6.954) |
| span | 8.900 m (upper, over horns); 8.40 over tips; lower 7.00 | plan |
| height (3-point) | 2.78 m (level 2.82) | derived from the drawn outline; booklet 2.85, web 2.75 |
| wing area | 21.90 m² (upper 13.52, lower 8.39) | derived from the planform; booklet/web 20.5 (+6.8 %) |
| MAC / AR | 1.424 m / 3.62 | derived |
| gap / stagger | 1.43 m / 0.58 m | derived (web gap 1.27) |
| stabiliser | span 3.05, root chord 1.22, elevator chord 0.51 | plan dimensions |
| track / wheel | 1.80 m / 740 × 89 mm | plan / web |
| wheelbase / static pitch | 5.27 m / 13.0° | derived |
| propeller | 2.78 m, two blades, pitch 2.30 m (assumed) | plan side view |
| engine | Mercedes D.IIIa 160 PS (booklet), 140 × 160 mm, fixed | plan booklet / web |
| masses | empty 650, reference 812, max 850 kg | booklet (Mercedes); split assumed, below |
| fuel tank | 68 L (box under the gun deck) | web 66 L total; tank shape assumed |
| guns | 2 × LMG 08/15, muzzles s 1.25, receivers to s 2.45, bores ±0.13 m, z 0.67 (receivers sit on the deck, owner review) | plan side + top view |
| eye | s 2.90, z 0.80 (on the line over the sights) | derived |

### Mass budget (assumed split of the booklet's 650 kg empty)

| part | kg |
|---|---|
| engine Mercedes D.IIIa dry | 290 (web 297-310) |
| propeller | 15 |
| radiator and water | 35 |
| exhaust, bearers, cowl | 22 |
| fuselage structure | 98 |
| upper wing + ailerons | 55 |
| lower wing | 30 |
| struts, cabane | 12 |
| tailplane + elevators / fin + rudder | 8 / 4 |
| undercarriage / tail skid | 30 / 3 |
| fuel tank (empty) | 8 |
| two LMG 08/15 | 28 |
| seat, controls, instruments | 12 |
| **empty** | **650** |
| pilot / fuel 66 L / oil 10 L / ammunition 2 × 500 | 80 / 48 / 9 / 25 |
| **reference** | **812** |

Each item's centre is the surface centroid of its nodes (or a stated box). Result: CG at s 1.627,
z 0.150 above the thrust line, **about 32 % of the reference MAC** (the fuselage structure's mass
centre is set at s 2.6, near the engine and cockpit, instead of its skin's surface centroid).

## Livery

Spec decision (owner to confirm): no. 22.04 of 15 Eskadra Myśliwska. Olive nose metal (cowl
panels, top deck to the cockpit, struts, axle wing, wheel covers); five-colour lozenge on the rear
fuselage, wings and tail (upper print and lighter lower print, colours
estimated from the booklet print, cells ≈ 0.2 m); red/white chequerboards on both fuselage sides,
both rudder sides, upper-wing tips (with the white border) and lower-wing undersides; white "22.04"
on both sides ahead of the chequerboard. Propeller laminated wood with a brass boss.

## Surface

Lozenge fabric, olive metal and wheel covers (`Mat_Lozenge`, `Mat_Lozenge_Under`, `Mat_Olive`, `Mat_Wheel_Cover`) share one atlas (`skin.py`): `Tex_Skin`
(colour, 2048 px), `Tex_Skin_Normal` (relief, 2048 px) and `Tex_Skin_ORM` (G roughness, B metalness, R unused;
1024 px). Scale: 284 px/m on wings, fuselage and cowl sides, 240 on the tail. Port and starboard use the same part of the atlas. The markings keep their own colour
texture and take relief and roughness from the atlas through a second UV set (`TEXCOORD_1`).

| what | value | source |
|---|---|---|
| wing ribs | 14 a side at 0.302 m (upper), 11 at 0.3025 m (lower) | plans 1 and 2, 95 px/m |
| toothed plywood of the upper wing's nose | 0.15 m deep, teeth of 0.11 m at the ribs | plan |
| tailplane / elevator ribs | 3 / 4 a side | plan |
| frames of the fuselage girder | s 2.96 .. 5.60 m | plan |
| lacing along the middle of the belly | aft of the cowl | plan; pitch 35 mm assumed |
| sag of the fabric between ribs | 6 mm on 0.37 m | assumed |
| rib tapes, stitches | 40 mm wide, pitch 75 mm | assumed |
| fading, dirt, mud, oil and soot | from the engine and the exhaust aft, mud on wheels and belly | assumed |
| wood grain of the struts | `Tex_Wood_Strut` | assumed |

Ambient occlusion: 64 rays a vertex, reach 1.5 m, with the controls at rest, in `COLOR_0`
(`extras.color0 = "occlusion"` on every material: the application takes it off the light of the sky and the
ground only, a plain viewer multiplies the colour by it). The propeller, glass and the markings shade nothing.

## Plan coverage

Booklet part numbers (exploded views steps 1-23, sheets Ark.1-4) and the Luranc plan items.

| item | source | node(s) | status |
|---|---|---|---|
| 1L/1P fuselage frames, X1-X3 frame wires | Ark.1, step 6 | `Fuselage`, `Cockpit_Structure` | modelled |
| 2 / 2a fuel tank, 22 / 22a "zbiornik paliwa" | Luranc frame drawing, step 5 | `Fuel_Tank` | modelled |
| 6 cockpit floor | step 1 | `Cockpit_Floor` | modelled |
| 6a rudder bar with pedals | step 1 | `Ctl_Rudder_Bar`, `Ctl_Pedal_L`, `Ctl_Pedal_R`, `Rudder_Bar_Pedestal` | modelled |
| 7 / 7a throttle and spark levers (functions verify) | Ark.2 | `Ctl_Throttle`, `Ctl_Spark`, `Throttle_Quadrant` | modelled |
| 8 hand air pump (function verify) | Ark.2 | `Ctl_Pump`, `Pump_Body` | modelled |
| 9 / 9a-9c control stick, grip, gun triggers | step 2 | `Ctl_Stick`, `Ctl_Stick_Roll`, `Stick_Grip`, `Btn_Trigger_L`, `Btn_Trigger_R` | modelled |
| 10 / 10a / 10b compass and stand | step 3 | `Compass`, `Compass_Card`, `Compass_Stand` | modelled |
| 11 / 11a / 11b magneto switch, hand starting magneto | Ark.2 | `Sw_Magneto`, `Ctl_Starter_Magneto`, `Starter_Magneto_Body` | modelled |
| 12 / 12a seat, X4-X6 seat frame | step 4, 7 | `Seat`, `Seat_Frame` | modelled |
| 12b headrest | Ark.1 | `Headrest` | modelled |
| 13 / 13a harness | step 4 | `Seat_Harness` | modelled |
| 14 engine base | Ark.1, step 5 | `Engine_Bearers`, `Engine_Crankcase` | modelled |
| engine: six cylinders, heads, valve gear | step 5, photo 05 | `Engine_Cylinders`, `Engine_Valve_Gear` | modelled |
| engine: water pipes, pump | step 5 | `Engine_Water_Pipes` | modelled |
| engine: inlet manifolds, carburettor | step 5 | `Engine_Intake` | modelled |
| engine: magnetos and leads | web | `Engine_Magnetos` | modelled |
| 23 instrument panel | Ark.1 | `Instrument_Panel`, `Placard_Data` | modelled |
| dials on 23: rev counter, altimeter, clock (scales verify) | Ark.2 | `Instr_RPM`, `Instr_Altimeter`, `Instr_Clock` | modelled |
| 24 / 25 gauges: fuel and air pressure (verify) | Ark.2 | `Gauge_Fuel_Pressure`, `Gauge_Air_Pressure` | modelled |
| fuel cock | web | `Knob_Fuel_Cock` | modelled |
| 26 / 27 fuselage sides (lozenge, "22.04", chequerboard) | Ark.2 | `Fuselage`, `Fuselage_Markings_Port`, `Fuselage_Markings_Starboard` | modelled |
| 29 / 29a radiator, surround | Luranc front view, Ark.2 | `Radiator`, `Radiator_Shell`, `Radiator_Filler_Cap` | modelled |
| radiator shutters (owner request; plans show the face hatched only) | spec | `Radiator_Shutter_1`, `Ctl_Radiator_Shutter` | modelled |
| 30 exhaust collector with six stubs | Ark.1 | `Exhaust` | modelled |
| 31 / 31a / 31b windshield | Ark.2 | `Windshield` | modelled |
| 32 / 32a top deck with the gun troughs | step 15 | `Fuselage`, `Cowl_Top` | modelled |
| 33 / 33a coaming | Ark.2 | `Coaming` | modelled |
| 34L / 34P side panels with louvres, 26a hatch, round vent | Luranc side view, Ark.4 | `Cowl_Side_L`, `Cowl_Side_R`, `Cowl_Details_L`, `Cowl_Details_R` | modelled |
| nose ring | Luranc | `Cowl_Front` | modelled |
| 43 / 43a-d belly panel | step 9 | `Cowl_Belly` | modelled |
| 43a-d drain and inspection plates on the belly | step 9 | `Cowl_Belly` | texture-only |
| 44 / 44a tail skid, bungee | Luranc side view | `Tail_Skid`, `Tail_Skid_Mount` | modelled |
| 45 / 45a receivers, 46 / 46a / 46b jackets, 47 muzzles, 49 / 50 belt feed | step 14 | `Gun_L`, `Gun_R` | modelled |
| 48 sights | step 14 | `Sight_L`, `Sight_R` | modelled |
| 51 cocking handles | step 14 | `Ctl_Cocking_L`, `Ctl_Cocking_R` | modelled |
| gun muzzles (points) | Luranc | `Pt_Muzzle_L`, `Pt_Muzzle_R` | modelled |
| 40 / 41 lower wing | step 10, Luranc | `Wing_Lower_L`, `Wing_Lower_R`, `Wing_Lower_L_Markings`, `Wing_Lower_R_Markings` | modelled |
| 58 / 59 upper wing with chequerboards | step 11, Luranc | `Wing_Upper_L`, `Wing_Upper_R`, `Wing_Upper_L_Markings`, `Wing_Upper_R_Markings` | modelled |
| 62 / 63 ailerons with horn balance, 63a-63d hinges and horns | step 12, Luranc detail | `Aileron_Upper_L`, `Aileron_Upper_R`, `Aileron_Upper_L_Horn`, `Cables_Aileron_L` | modelled |
| wing ribs, rib tapes | Ark.1 | `Wing_Upper_L` | omitted(not visible under the print at this scale) |
| 65 / 66 stabiliser | step 13, Luranc | `Stab_H_L`, `Stab_H_R`, `Tail_Struts_L` | modelled |
| 68 / 69 elevators with horn balances, 66a / 69a-b horns | step 16 | `Elevator_L`, `Elevator_R`, `Elevator_R_Horn` | modelled |
| 71 / 72 fin | step 17, Luranc | `Stab_V` | modelled |
| 70 / 73 / 74 rudder with horn balance and chequerboard | step 17 | `Rudder`, `Rudder_Markings`, `Rudder_Horn` | modelled |
| control cables ("linki sterów") | booklet notes | `Tail_Control_Cables`, `Control_Linkage`, `Cables_Aileron_R` | modelled |
| tail bracing wires | booklet notes | `Wires_Tail` | modelled |
| 75 / 75a interplane N struts | Ark.4, Luranc | `Strut_Interplane_L`, `Strut_Interplane_R` | modelled |
| 76 / 77 / 77a / 78 cabane, X12-X18 | Ark.4, Luranc | `Cabane_L`, `Cabane_R` | modelled |
| 79 / 80L / 80P / 81 axle wing | step 18, Luranc front view | `Axle_Wing`, `Gear_Axle` | modelled |
| 82-85 wheels, covers ("Continental") | Ark.4 | `Wheel_Main_L`, `Wheel_Main_R` | modelled |
| "Continental" lettering on the covers | Ark.4 | `Wheel_Main_L` | omitted(lettering too small to read; plain covers) |
| 86 / 87 V struts, X19 / X20 cross wires | step 18 | `Gear_Legs_L`, `Gear_Legs_R`, `Gear_Bracing_Wires` | modelled |
| 88-91 / 91a propeller blades and boss | Ark.4, step 20 | `Prop_1`, `Prop_1_Disc` | modelled |
| X7 / X8 handles | wire template | `Lifting_Handles` | modelled |
| firewall | Luranc frame drawing | `Firewall` | modelled |
| pilot eye, head pivot, hands | derived | `Pt_Eye`, `Pt_Head_Pivot`, `Pt_Hand_L`, `Pt_Hand_R` | modelled |
| bomb rack | blog, not on the plans | | omitted(spec open point 4) |
| pitot | not on the plans | | omitted(no source) |

## Budgets (actual)

| item | value | limit |
|---|---|---|
| triangles exterior LOD0 / LOD1 / LOD2 | 43 496 / 16 750 / 6 264 | 150 000 |
| triangles cockpit LOD0 / `Cockpit_LOD1` | 8 408 / 1 023 | 60 000 |
| triangles engine bay LOD0 | 9 120 | 60 000 |
| textures (decoded) | 70.3 MB | 128 MB |
| visual file / colliders file | 10.8 MB / 0.06 MB | 150 MB |

## Tips

Every free end is closed like a fabric-covered tip, never with a flat end plate:

- Wings: over the last `LE_CORNER_R` (0.15 m) of the span the planform follows the rounded
  leading-edge corner and the section thickness follows the same quarter ellipse,
  `tip_f = sqrt(1 - u^2)` (`tip_f()` in geom.py), on 10 stations spaced by angle
  (`TIP_ANGLES`). The last ring has zero thickness (it lies on the camber line); `weld()` merges
  its upper and lower vertices, so there is no end cap and the normals are shared round the tip.
- Ailerons: their thickness closes the same way over the last 0.12 m of the horn balance (span
  8.90 m); the horn's front and rear edges ease onto its short end edge without a step.
- Tailplane, elevators, fin and rudder (`round_plate()`): round the whole outline the edge
  section is a quarter ellipse (inset 20-25 mm, 6 steps) closing to zero thickness, upper and
  lower skins welded at the edge. Only the tailplane root at the centre line keeps full
  thickness (butt joint with the mirrored half).
- The planform outlines are unchanged (plans win); smoothing angle 40-50 deg keeps the rounded
  edges smooth. Lozenge UVs are box-projected per face (1 m tile), so the print continues round
  the tip without stretching. Close-ups: `docs/renders/fokker_d7_tip_*.png`.

## Deviations

- Wing area 21.90 m² against 20.5 m² (booklet, web): the planform follows the drawing (aileron
  horns and the parallel chords as drawn); the published figure probably excludes the horns and
  the part of the lower wing inside the fuselage.
- Height 2.78 m (3-point) against 2.85 (booklet) / 2.75 (web): follows the drawn outline; the
  validator holds the height to 5 %.
- Lozenge colours are estimated from a printed card sheet; the cell size and the regular hex grid
  are a simplification of the real irregular lozenge repeat.
- Radiator shutters: the owner asked for them; the plans show only the hatched face. Eight
  vertical slats behind the face opening, closed at rest.
- Guns are identical copies, not mirror images (see Conventions).
- Exhaust on the starboard side (the usual D.VII Mercedes layout); spec says verify against photo 05.
- Owner review (2026-12-05): the top line over the engine is straight (the traced dip to z 0.51
  read as a dent); gun bores raised to z 0.67 so the receivers sit on the deck instead of in it;
  the cockpit opening is a plain ellipse in top view (`COCKPIT_E = 2`), not a rounded rectangle.
- Owner review (2026-12-05), sections re-read: the top arch is a circular segment through the two
  top longerons and the centre line, meeting the flat sides at a sharp edge (sections A..D), not
  an ellipse tangent to the sides. The longeron line runs straight at z ~0.38 from s 0.45 aft
  (plan side view). Only the radiator shell (s < 0.30) keeps the rounded tangent arch, blended
  over s 0.30..0.45 (`crease()` in geom.py). The engine top slot is 0.23 wide so the exhaust
  ports and stubs show on the heads.
- Owner review (2026-12-05), tail: rudder outline re-traced from the plan side view as one smooth
  "D" (Catmull-Rom through 20 traced points, dimensions 810 and 1300) instead of a 16-point
  polygon; its bottom arcs into the foot of the post, and the horn balance's lower edge runs
  parallel to the fin leading edge (a gap above it), so fin and rudder read as one outline.

## Open questions

1. ~~CG at 40 % MAC~~ — decided 2026-12-09: the fuselage structure's centre is set at s 2.6
   (`station` in the mass budget), giving about 32 % MAC; at 40 % the flight model found the
   aircraft statically neutral and untrimmable.
2. Variant / engine (Mercedes D.IIIa 160 PS assumed) and livery 22.04: spec open points 1 and 2.
3. Instrument dial scales and the functions of levers 7 / 7a / 8 are period-typical, not read from
   the sheets (too small).
4. Exhaust side (starboard assumed) and the radiator shutters (no plan evidence).
