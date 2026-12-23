# bristol_f2b: Bristol F.2B Fighter 20.48 (H1279), Polish Air Force 1920, Hispano-Suiza 300 hp

Class label (free text, never a code path): WWI two-seat **equal-span two-bay biplane**
fighter/reconnaissance aircraft with a fixed water-cooled V8, a fixed synchronised Vickers for the pilot
and a Lewis on a Scarff ring for the observer.

This directory is the complete, self-contained development pipeline of this one aircraft. It produces
two files and nothing else reaches the simulator:

```
public/models/bristol_f2b/bristol_f2b.glb             visual model, extras, no COL_*
public/models/bristol_f2b/bristol_f2b_colliders.glb   COL_* only
```

The application reads them through `src/aircraft/bristol_f2b/model.ts` (contract check, nodes by name).
Nothing in `src/` or `public/` refers to this directory. No code here is shared with any other aircraft:
`build.py`, `export.py`, `validate.mjs` and `lib/` started as a deliberate copy of another aircraft's
pipeline skeleton; geometry, cockpits, textures, node tree, validator rules and this README were written
for the F.2B.

Spec: `docs/prompts/aircraft/bristol_f2b.md` (reference file map, legend translation, livery, the engine
decision, open points). **Owner's rule for this aircraft: do not guess.** Every engine-area and cockpit item
below names its source; what no source shows is marked `not visible: assumed X` and repeated under
"Open points".

## Rebuild

Blender 4.5.9 LTS (its own Python and numpy; no pip packages), Node 24 for the check.

```sh
BLENDER=/Applications/Blender.app/Contents/MacOS/Blender
$BLENDER -b --factory-startup -P tools/aircraft/bristol_f2b/build.py      # out/bristol_f2b.blend
$BLENDER -b tools/aircraft/bristol_f2b/out/bristol_f2b.blend -P tools/aircraft/bristol_f2b/export.py
npm run model:check:bristol_f2b                                          # validate.mjs
```

| file | role |
|---|---|
| `geom.py` | all dimensions; fuselage lofted from traced sections, boxy Hispano nose (shell / side / top / belly cowl panels with cut holes), flat radiator face with shutter columns, wings (four ailerons), tail, struts and wires, undercarriage, generator, V8 banks, exhausts, Vickers, propeller; node, mass-budget, control and collider registries |
| `cockpit.py` | both cockpits: wooden girder inside, tanks, pilot's panel from the photo (8 dials, quadrant, cylinder, placard, knob plate, box, bow tube), compass, stick, rudder bar, throttle, Vickers cocking handle, seat, coaming, windscreen, Aldis sight; observer's Scarff ring + Lewis, swivel seat, drums, tank cocks |
| `textures.py`, `lib/texgen.py` | procedural textures (fixed seeds): markings atlas ("H·1279", "20·48", chequerboards, "8"), dial atlas (graduations only, no legends), wood |
| `skin.py` | the skin atlas: colour, relief and roughness of fabric and cowl, drawn in metres at their place on the aircraft (see "Surface"); `python3 skin.py <dir>` writes the three images for a look (needs Pillow) |
| `lib/skinkit.py`, `lib/surface.py` | atlas and paint layers of `skin.py`; its material nodes and UVs in Blender |
| `lib/occlusion.py` | ambient occlusion of every vertex |
| `lib/meshkit.py`, `lib/measure.py` | mesh primitives; planform rasteriser and mass properties |
| `build.py` | Blender objects, materials, UVs, modifiers (solidify, boolean cuts), LODs, colliders, `extras.fsim` -> `out/*.blend`, `out/build_extras.json` |
| `export.py` | plain `.glb` export (no Draco, no meshopt), extras into the JSON chunk, copy to `public/` |
| `validate.mjs` | `npm run model:check:bristol_f2b` |
| `reference/` | the owner's files: J. Rozwadowski "Modelarz" drawing `Bristol_F2B_Fighter.jpg` (side, structure, front, top, sections, legend, scale bar), a small three-view `Bristol_F.2B_Fighter_rys1.jpg` (Falcon nose, ≈ 51 px/m: cross-check only), the DRAF booklet pages (map in the spec) |

The build is deterministic: two consecutive build + export runs give byte-identical `.glb` files, so
`colliders_sha256` in the visual file's extras identifies the colliders file.

## Conventions

- Units: metres, kilograms, degrees, seconds.
- File frame: nose **-Z**, right wing **+X**, up **+Y** (authoring frame in Blender: nose +Y, right +X,
  up +Z). The aircraft at identity orientation flies north.
- **Origin = centre of mass at the reference loading (1290 kg).** Authoring datum: front face of the
  propeller hub on the thrust line; `frame.datum_offset_m` gives it relative to the CG. Station s = metres
  aft of the datum.
- Root node `Aircraft`, `extras.fsim` = JSON **string**, `"domain": "aircraft"`, `"id": "bristol_f2b"`,
  `"schema": 1` (counted for this aircraft only).
- Groups: `Exterior`, `Cockpit`, `Engine_Bay`; `Cockpit` holds the sub-groups `Cockpit_Pilot` and
  `Cockpit_Observer`. Every mesh node is under exactly one group. Cylinder banks, exhausts, crankcase,
  bearers, intake, magnetos and the radiator core are `Engine_Bay`; the radiator shell and grille, the cowl
  panels, the Vickers, the coaming, windscreen and Aldis sight are `Exterior`.
- Moving part = empty pivot `<Name>` with identity rest rotation + child `<Name>_Mesh`; where the axis is
  not a file axis a static `<Name>_Hinge` carries the frame: `<Name>_Hinge` -> `<Name>` -> `<Name>_Mesh`.
  Rotate the pivot; never touch `_Hinge`.
- `extras.lod` on every mesh node: 0, 1 or 2; `<Node>_LOD1/_LOD2` are siblings of the LOD0 mesh.
  `Cockpit_LOD1` is the single reduced mesh of both cockpits for views from outside.
- `extras.hidden = true` (`Prop_1_Disc`): hidden until the application shows it.
- Markings are separate meshes 4 mm above the skin (`*_Markings`, alpha mask).
  Their second UV set (`TEXCOORD_1`) is their place on the skin atlas: ribs and tapes show through the paint.
- `COLOR_0` of every mesh is **ambient occlusion**, not a colour; the materials say so with
  `extras.color0 = "occlusion"`. The application takes it off the light of sky and ground only.
- Left/right parts are mirror images about x = 0 (checked to 1 mm), except the engine side: the left
  cylinder bank is set back 35 mm against the right one (side-by-side connecting rods), so
  `Engine_Bank_L`, `Exhaust_L`, `Engine_Plugs_L` and `Cowl_Side_L` (its bank cut) are not mirror images.
  Single asymmetric parts carry no suffix (`Fuselage_Markings_Port/Starboard`, `Gun_Vickers` with its feed
  on the left).
- Cockpit items whose function no source shows carry `extras.function = "not identified ..."` and
  `extras.source` (photo item number).

### Sign conventions

| node | positive rotation about local +X | range (deg) |
|---|---|---|
| `Aileron_Upper_R/L`, `Aileron_Lower_R/L` | trailing edge **down** (each node); roll command: `angle = command * command_sign` | -20 .. +20 |
| `Elevator_L/R` | trailing edge **down** | -25 .. +25 |
| `Rudder` | trailing edge **left** (nose yaws right) | -30 .. +30 |

| node | axis (local, file frame) | positive |
|---|---|---|
| `Prop_1` | Z (thrust axis) | `spin: cw_from_pilot`, `spin_sign = -1` (not visible: assumed, verify); only the propeller turns |
| `Wheel_Main_L/R` | X (axle), wraps | |
| `Gear_Axle` | translation +Y, 0 .. 0.06 m | bungee-sprung axle moves up with both wheels |
| `Tail_Skid` | X, 0 .. 10 | tip up |
| `Generator_Prop` | Z, wraps | wind-driven generator propeller |
| `Ctl_Stick` | X, -20 .. 20 | stick aft (pitch) |
| `Ctl_Stick_Roll` (child of `Ctl_Stick`, `_Hinge` local X = fore-aft) | X, -18 .. 18 | stick right |
| `Btn_Trigger_Vickers` (child of `Ctl_Stick_Roll`) | Y, `extras.positions` released / pressed, `extras.fires = Gun_Vickers` | |
| `Ctl_Rudder_Bar` | Y, -25 .. 25 | right foot forward |
| `Ctl_Pedal_L/R` (children of the bar) | X, -20 .. 20 | toe forward (follower) |
| `Ctl_Throttle` | X, -35 .. 0 | lever aft closes (direction not visible: assumed forward = open) |
| `Ctl_Vickers_Cocking` | X, 0 .. 70 | handle back; `extras.control.gun` |
| `Ctl_Panel_Plunger` | translation +Y, 0 .. 0.06 m | pulled up (function not identified) |
| `Ctl_Panel_Knob_1/2` | Z (panel normal), -90 .. 90 | clockwise from the pilot (function and range not identified) |
| `Gun_Ring` | Y (vertical), 0 .. 360, wraps | counter-clockwise from above |
| `Gun_Lewis_Mount` (child of `Gun_Ring`) | X, -80 .. 15 | muzzle down; rest = Lewis stowed pointing aft, level |
| `Btn_Trigger_Lewis` (child of `Gun_Lewis_Mount`) | X, positions released / pressed, `fires = Gun_Lewis` | |
| `Seat_Observer` | Y, -180 .. 180 | counter-clockwise from above (swivel, legend 20) |
| `Ctl_Fuel_Cock_Main/Lower` | Z, 0 .. 90, detents 0 / 90 | open |
| needles `Instr_P_A_Needle` .. `Instr_P_H_Needle` | Z (dial normal) | generic scale 0 .. 1 over 270 deg, `quantity: "unidentified"` |
| `Compass_Card` | Y (vertical), wraps | heading |

## Node list (LOD0)

Exterior, static: `Fuselage`, `Cowl_Nose`, `Cowl_Side_L/R`, `Cowl_Top`, `Cowl_Belly`, `Cowl_Details_L/R`
(hole rims, seams, fasteners), `Radiator_Shell`, `Radiator_Grille`, `Radiator_Drain`, `Step`,
`Fuselage_Markings_Port/Starboard`, `Coaming`, `Windscreen`, `Aldis_Sight`, `Gun_Vickers`, `Wing_Upper_L/R`,
`Wing_Upper_L/R_Markings`, `Wing_Lower_L/R`, `Wing_Lower_L/R_Markings`, `Lower_Centre_Section`, `Cables_Aileron_L/R`,
`Struts_Interplane_L/R`, `Wires_Wing_L/R`, `Cabane_L/R`, `Wires_Cabane`, `Wing_Skid_L/R`, `Stab_H_L/R`,
`Stab_V`, `Rudder_Markings`, `Wires_Tail`, `Tail_Control_Cables`, `Gear_Legs_L/R`, `Gear_Bracing_Wires`,
`Gear_Spreader`, `Generator`, `Tail_Skid_Mount`.

Engine bay: `Engine_Crankcase`, `Engine_Bearers`, `Engine_Bank_L/R`, `Engine_Plugs_L/R`, `Exhaust_L/R`,
`Engine_Intake`, `Engine_Magnetos`, `Radiator`.

Cockpit / `Cockpit_Pilot`: `Cockpit_Structure`, `Floor_Pilot`, `Fuel_Tank_Main`, `Fuel_Tank_Lower`,
`Seat_Pilot`, `Seat_Pilot_Frame`, `Seat_Pilot_Belt`, `Instrument_Panel`, `Panel_Side_Port`,
`Instr_P_A` .. `Instr_P_H`, `Panel_Quadrant`, `Panel_Cylinder`, `Placard_Panel`, `Panel_Knob_Plate`,
`Panel_Box`, `Panel_Bow_Tube`, `Compass`, `Compass_Mount`, `Throttle_Quadrant`, `Rudder_Bar_Pedestal`,
`Control_Linkage`. Cockpit / `Cockpit_Observer`: `Gun_Ring_Base`, `Floor_Observer`, `Seat_Observer_Post`,
`Ammo_Drums`, `Bulkhead_Seat`. `Cockpit_LOD1`.

Pivots (each with `_Mesh`): `Aileron_Upper_L/R`, `Aileron_Lower_L/R`, `Elevator_L/R`, `Rudder` (each +
`_Hinge`, `_Horn`), `Prop_1` (+ `Prop_1_Disc`), `Gear_Axle`, `Wheel_Main_L/R`, `Tail_Skid`, `Generator_Prop`,
`Ctl_Stick`, `Ctl_Stick_Roll` (+ `_Hinge`), `Btn_Trigger_Vickers`, `Ctl_Rudder_Bar`, `Ctl_Pedal_L/R`,
`Ctl_Throttle`, `Ctl_Vickers_Cocking`, `Ctl_Panel_Plunger`, `Ctl_Panel_Knob_1/2`, the eight
`Instr_P_*_Needle`, `Compass_Card`, `Gun_Ring` -> `Gun_Lewis_Mount` (+ static `Gun_Lewis`,
`Btn_Trigger_Lewis`, `Pt_Muzzle_Lewis`), `Seat_Observer`, `Ctl_Fuel_Cock_Main/Lower`.

Points: `Pt_Eye` (pilot), `Pt_Eye_Observer`, `Pt_Head_Pivot`, `Pt_Hand_L/R`, `Pt_Thrust_1`,
`Pt_Exhaust_L/R`, `Pt_Muzzle_Vickers`, `Pt_Muzzle_Lewis`, `Pt_AC_Wing` (area-weighted biplane reference),
`Pt_AC_Wing_Upper/Lower`, `Pt_AC_Stab_H`, `Pt_AC_Stab_V`, `Pt_Gear_Contact_Main_L/R`,
`Pt_Gear_Contact_Tail`, `Pt_Cam_Chase`, `Pt_Cam_Tail`, `Pt_Cam_Wing_L/R`.

Dropped from the generic contract because the F.2B has no such part (or no source shows it): flaps,
trim tabs and the tailplane-incidence control (legend 11: the cockpit control is not visible), spoilers,
slats, airbrake, canopy, nose gear, retraction, brakes, lights, lamps, bomb racks, radiator shutters
(no source shows moving slats or a control), `Engine_1` (the engine does not rotate).

## extras.fsim (schema 1 of this aircraft)

Same layout as the generic prompt's contract: `schema, domain, id, name, frame{...}`,
`mass{empty_kg, reference_kg, max_takeoff_kg, cg_m, cg_percent_mac, inertia_kgm2, budget[]}`,
`dimensions{length_m, span_m, height_m, height_level_m, wing_area_m2, mac_m, aspect_ratio,
wing_area_upper_m2, wing_area_lower_m2, gap_m, stagger_m, fuel_tanks_l}`, `surfaces[]`
(`Wing_Upper_L/R`, `Wing_Lower_L/R`, `Stab_H_L/R`, `Stab_V`), `controls[]` (the seven hinged surfaces,
each aileron names its own wing panel), `sign_convention`, `engines[1]`, `gear`, `eye` (pilot),
**`eyes{pilot, observer}`**, **`weapons[2]`** (`Gun_Vickers`: muzzle, trigger, cocking handle, synchronised;
`Gun_Lewis`: muzzle, trigger, `mount: [Gun_Ring, Gun_Lewis_Mount]`, not synchronised),
`cockpit{group, instruments[], controls[], switches[], lamps[]}`, `groups`, `coverage_table`, `budgets`,
`bounds_m`, `colliders_file`, `colliders_sha256`, `colliders{}`, `lods[]`, `lod_rule`, `hidden_rule`.

Biplane reference values: `wing_area_m2` is the sum of all four panels (ailerons and horns included);
`mac_m` and `Pt_AC_Wing` are area-weighted means of the upper and lower wings; `cg_percent_mac` is
measured from the area-weighted leading edge of that chord. `gap_m` is the vertical distance of the
quarter-chord points 0.5 m from the centre line; `stagger_m` the leading-edge offset.

Collision file: `COL_Hull` (convex hull, 107 vertices, encloses every visual vertex within 0.02 m),
`COL_Bounds_box`, primitives `COL_Fuselage_capsule`, `COL_Wing_Upper_L/R_box`, `COL_Wing_Lower_L/R_box`,
`COL_StabH_box`, `COL_StabV_box`, `COL_Nose_box`, `COL_Gear_box`.

## Calibration

Rozwadowski drawing `Bristol_F2B_Fighter.jpg` (1200 × 1089 px), scale bar 0-3 m = x 801..1009 px ->
**69.3 px/m**. The drawing shows the Falcon nose (length 7.84 m); the booklet's Hispano version is 7.72 m
long, so every side-view station is shifted forward by `NOSE_SHIFT = 0.12 m`.

| view | formula / use | residual |
|---|---|---|
| side (with markings) | s = (x - 47) / 69.3 - 0.12, z = (141 - y) / 69.3 (thrust line y 141, hub face x 47) | length 7.72 (booklet) by construction; wheel r 26 px = 0.375 m vs 0.38 web |
| front | centre x 455; half widths and heights | span 11.96 vs 11.97 booklet (-0.1 %) |
| top | **vertically stretched** and inconsistent with the side view: used for half widths and planform shapes only (tip radii, cut-out, tailplane span 4.18) | - |
| sections A-D | half widths and top arches; section C is narrower (hw 0.33) than B and D and is not used for width | - |

Wing stations (side view): upper wing x 132..248 px, lower x 163..278 px -> leading edges s 1.11 / 1.55,
chord 1.66 (web 5 ft 6 in = 1.68), stagger 0.45 (web 18 in = 0.46). Undercarriage: wheel centre x 160,
y 232; front leg almost vertical from the fuselage at x 155, rear leg to the lower-wing root at x 197.

### Cockpit photo calibration

Back cover `eedaeb0d`, lowest photo (pilot's cockpit looking forward, ≈ 360 × 200 px). Scale 1312 px/m at the
panel plane, from the Vickers receiver width (≈ 0.10 m) and the cockpit width; centreline at photo X 755 (the
breech). Positions are panel-face coordinates (x right, z up), panel face at s 1.98. Accuracy ≈ ±1 cm; the
photo has perspective and the breech (nearer the camera) is drawn larger than it is.

| photo item | node | x, z (m) | radius / size | seen |
|---|---|---|---|---|
| 1 small dial, silver bezel | `Instr_P_A` | -0.154, 0.570 | r 0.019 | face not legible |
| 2 large black dial | `Instr_P_B` | -0.075, 0.512 | r 0.053 | white numerals, not legible (x moved 6 mm clear of the gun) |
| 3 black dial top right | `Instr_P_C` | 0.137, 0.623 | r 0.038 | not legible |
| 4 largest black dial | `Instr_P_D` | 0.210, 0.520 | r 0.065 | not legible |
| 5 dial at the right edge | `Instr_P_E` | 0.339, 0.500 | r 0.038 | partly hidden |
| 5 white-faced dial below it | `Instr_P_F` | 0.370, 0.436 | r 0.030 | not legible |
| 6 small black dial left | `Instr_P_G` | -0.158, 0.500 | r 0.027 | not legible |
| 7 slotted arc, yellow strip | `Panel_Quadrant` | -0.126, 0.47 | 0.115 wide | function not identified |
| 8 black dial lower left | `Instr_P_H` | -0.110, 0.405 | r 0.038 | not legible |
| 9 slim silver cylinder + knob | `Panel_Cylinder`, `Ctl_Panel_Plunger` | 0.140, 0.394..0.470 | r 0.012 | assumed hand pump |
| 10 placard | `Placard_Panel` | 0.095, 0.314 | 0.08 × 0.034 | text not legible |
| 10 plate with two knobs | `Panel_Knob_Plate`, `Ctl_Panel_Knob_1/2` | 0.095, 0.257 | 0.115 × 0.06 | assumed switches |
| 11 black box, pipes | `Panel_Box` | 0.30, 0.265 | 0.08 × 0.06 | function not identified |
| 12 Vickers breech + handle | `Gun_Vickers`, `Ctl_Vickers_Cocking` | 0, 0.58 | receiver 0.10 × 0.13 | |
| 19 black bow tube, bracket | `Panel_Bow_Tube` | -0.21..0.35, 0.32..0.41, s 2.06 | tube r 0.009 | function not identified |
| plywood board / olive side panel | `Instrument_Panel`, `Panel_Side_Port` | split at x -0.20, lower edge z 0.196 | | |
| throttle with flat grip | `Ctl_Throttle` | x -0.40..-0.35, z 0.21..0.36, s 2.10 (assumed) | | |
| tan leather coaming | `Coaming` | pilot opening | tube r 0.024 | |

## Numbers and where each comes from

Marks: **plan** (Rozwadowski drawing or booklet), **photo** (back-cover photos of the Kraków exhibit),
**web**, **derive** (computed from the others), **assumed** (no source).

| quantity | value | source |
|---|---|---|
| length / span | 7.72 / 11.97 m | plan, booklet (Hispano version) |
| height | 3.02 m (three-point, model) | derive from the drawn outline; web 2.97 m (Falcon) |
| wing area | 37.49 m² (model) | derive; web 405 ft² = 37.6 m² (-0.3 %) |
| chord / stagger / gap | 1.66 / 0.45 / 1.60 m | plan side + front views; web 1.68 / 0.46 / 1.64 |
| dihedral / incidence | 2.8° / 2.0° | plan front view / side view chord line (decalage not known: both 2.0) |
| empty / max takeoff | 938 / 1370 kg | plan, booklet (Hispano version) |
| engine | Hispano-Suiza 8Fb, V8, 300 hp, 256 kg dry | plan booklet; web (aircraftinvestigation.info; en.wikipedia lists 270 kg) |
| bank angle / bank length | 90° V (45° each side) / 0.62 m | web (HS 8 is a 90° V); length not visible: assumed 4 × 155 mm pitch |
| propeller | 2 blades, 2.80 m | plan side view (tips y 44 / 238 px) |
| wheels / track | 760 × 95 mm / 1.69 m | web / plan front view |
| fuel | 205 L (45 gal), model tanks 199 L | web; tank boxes sized to it (legend 14 positions) |
| Vickers axis | centreline, z 0.58 | web ("under the cowling"), photo (breech at the panel top centre) |
| Scarff ring | centre s 3.02, tube radius 0.37 | derive (top view outline); diameter not found on the web |
| eye points | pilot (0, s 2.45, z 0.82), observer (0, s 3.05, z 0.98) | derive (pilot sight line over the Vickers; observer standing at the ring) |

### Mass budget (assumed split of the booklet's 938 kg empty)

| part | kg | source |
|---|---|---|
| engine HS 8Fb dry | 256 | web |
| propeller | 22 | assumed |
| radiator + water | 60 | 32.4 dry web + water assumed |
| exhaust, cowl, bearers | 32 | 23.6 + 8.1 web |
| fuselage structure | 170 | assumed |
| starter, oil tank, piping | 26 | starter 5.0 web, rest assumed |
| upper wing + ailerons / lower wing + ailerons | 95 / 90 | assumed |
| struts, cabane, wires | 30 | assumed |
| tailplane + elevators / fin + rudder | 16 / 7 | assumed |
| undercarriage | 40 | wheels 26.5 web |
| tail skid | 5 | assumed |
| fuel tanks empty | 22 | assumed |
| Vickers | 14 | web ≈ 13.6 |
| Scarff ring + Lewis + mount | 19 | ring 5.0 web, Lewis ≈ 12 assumed |
| seats, controls, instruments | 30 | assumed |
| generator | 4 | assumed |

Reference loading (1290 kg) adds pilot 80, observer 80, fuel 150, oil 12, ammunition and drums 30
(all assumed). CG at that loading: s 2.00, **40.5 % of the area-weighted MAC** (see "Deviations").

## Livery

Olive drab (PC10) fuselage aft of the cowl, tail and wing upper surfaces; clear-doped linen undersides;
light blue-grey nose cowl and the metal decking round the pilot; red-white 2 × 2 chequerboards on both
fuselage sides aft of the observer, on top of the upper wings, under the lower wings and on the rudder; "H·1279" white on both
fuselage sides, "20·48" small yellow by the chequerboard, white "8" on a red patch by the tail; varnished
wooden struts, laminated propeller, tan leather coaming, plain plywood panel (spec "Livery").

Chequerboards: every square carries a narrow frame in the opposite colour (red round white, white round
red), as printed on the booklet sheets 724105fa (fuselage), ccdaf57f (wings) and c9050218 (rudder). Wing
positions from the cut-out sheet ccdaf57f: panel 51aP has the chequerboard on its olive half, so it is the
**upper-wing top**; panel 49aP has it on its linen half, so it is the **lower-wing underside**; the museum
photo shows the upper-wing underside plain. Orientation as printed: upper top red at outboard-forward and
inboard-aft; lower underside red at inboard-forward and outboard-aft. Each wing chequerboard is a square of
side chord - 0.08 m against the tip curve, split at the aileron hinge: the part ahead of it is static
(`Wing_*_Markings`), the part behind it moves with the aileron (`Aileron_*_Markings`).

## Surface

Fabric, painted metal and wheel covers (`Mat_Olive_Drab`, `Mat_Linen`, `Mat_Cowl_Grey`, `Mat_Wheel_Cover`)
share one atlas (`skin.py`): `Tex_Skin` (colour, 2048 px), `Tex_Skin_Normal` (relief, 2048 px) and
`Tex_Skin_ORM` (G roughness, B metalness, R unused; 1024 px). Scale: 300 px/m on wings and fuselage sides,
270 on the cowl, 230 on the tail. Port and starboard use the same part of the atlas, and so do the upper and
the lower wing.

| what | value | source |
|---|---|---|
| wing ribs, 15 a side | spacing 0.36 .. 0.43 m | plan top view, right wing, measured on the scan at 69.3 px/m |
| nose riblets | two between each pair of ribs, to 13 % of the chord | plan top view |
| tailplane / elevator ribs | 4 / 5 a side | plan top view (mean of the two sides) |
| fin / rudder ribs | 3 upright / 2 sloping | plan side view |
| girder uprights showing through the fuselage fabric | s 3.7 .. 5.6 m | plan structure view |
| lacing along the longerons | aft of the observer | plan side view (serrated edges); pitch 35 mm assumed |
| spars and ribs dark on the linen underside | at the drawn spars and ribs | assumed (clear-doped linen lets light through) |
| sag of the fabric between ribs | 6 mm on 0.37 m | assumed |
| rib tapes, stitches | 40 mm wide, pitch 75 mm | assumed |
| drain eyelets | one a bay at the trailing edge | assumed |
| fading, dirt, mud, oil and soot | from the engine and the exhaust stubs aft, mud on wheels and belly | assumed |
| wood grain of the struts | `Tex_Wood_Strut` | assumed; varnished wood [photo] |

Ambient occlusion: 64 rays a vertex, reach 1.5 m, with the controls at rest; the propeller, glass and the
markings shade nothing. It is kept in vertices and not in a texture, so that the parts without UVs get it too and
no further image is needed.

## Plan coverage

Status `modelled` = geometry; `texture-only` = paint/decal; `omitted(reason)` = not built.

| item | source | nodes | status |
|---|---|---|---|
| fuselage, lofted from sections A-D | plan side / top / sections | `Fuselage` | modelled |
| pilot and observer openings | plan top + structure view | `Fuselage`, `Coaming`, `Gun_Ring_Base` | modelled |
| nose shell ring, small top hole | photo eedaeb0d | `Cowl_Nose` | modelled |
| side cowl panels: flat sides, round holes, bank cut (no louvres: the slots on the photo are the radiator face) | photo eedaeb0d | `Cowl_Side_L`, `Cowl_Side_R`, `Cowl_Details_L`, `Cowl_Details_R` | modelled |
| top cowl with the Vickers trough | photo; trough position not visible: assumed centreline | `Cowl_Top` | modelled |
| belly panel | plan side view | `Cowl_Belly` | modelled |
| flat upright radiator face, rounded rectangle; horizontal shutter slats (pitch of 17 per height) in a left and a right column from under the top edge to just below the shaft opening; centre strip with a filler hole at its top, slats down to the round shaft opening, plain below; plain lower face with two round holes either side of the hub (function not identified) | photo eedaeb0d, cover 86e97c93 (layout); booklet 620b83bf (frame, posts) | `Radiator_Shell`, `Radiator_Grille`, `Radiator` | modelled |
| boss under the front (assumed drain) | photo | `Radiator_Drain` | modelled |
| radiator shutters moving | no source shows the slats move or a control | `Radiator_Grille` | omitted(static grille: open point) |
| 2 engine cylinder cover / black bank tops proud of the cowl | legend 2, photo | `Engine_Bank_L`, `Engine_Bank_R`, `Engine_Plugs_L`, `Engine_Plugs_R` | modelled |
| crankcase, bearers, intake, magnetos | booklet 620b83bf | `Engine_Crankcase`, `Engine_Bearers`, `Engine_Intake`, `Engine_Magnetos` | modelled |
| 7 exhaust, short stubs outboard of each bank | legend 7, photo (right bank; left by symmetry) | `Exhaust_L`, `Exhaust_R`, `Pt_Exhaust_L`, `Pt_Exhaust_R` | modelled |
| propeller, 8-bolt boss, brass ring | photo | `Prop_1`, `Prop_1_Disc`, `Pt_Thrust_1` | modelled |
| 1 / 13 pilot's Vickers, muzzle | legend 1, 13; web; photo | `Gun_Vickers`, `Pt_Muzzle_Vickers`, `Ctl_Vickers_Cocking` | modelled |
| Aldis sight | web weight list; photo tube on the cowl (verify) | `Aldis_Sight` | modelled |
| upper wing, centre cut-out, elliptical tips (LE quarter-ellipse 0.62 m spanwise, TE 0.40 m) | plan top / front views (Rozwadowski top view) | `Wing_Upper_L`, `Wing_Upper_R` | modelled |
| lower wing; covered flat centre section under the fuselage on short struts (the fuselage sits in the gap, clear of the lower wing; centre-section paint not visible: assumed as the wing) | plan front view (wing unbroken under the fuselage); web: BAE Systems heritage (covered lower centre section), Wikipedia (fuselage in the gap) | `Wing_Lower_L`, `Wing_Lower_R`, `Lower_Centre_Section` | modelled |
| four ailerons, horns, cables | plan top / front views | `Aileron_Upper_L`, `Aileron_Upper_R`, `Aileron_Lower_L`, `Aileron_Lower_R`, `Cables_Aileron_L`, `Cables_Aileron_R` | modelled |
| interplane struts (2 bays), flying / landing / incidence wires | plan front view, photo (varnished wood) | `Struts_Interplane_L`, `Struts_Interplane_R`, `Wires_Wing_L`, `Wires_Wing_R` | modelled |
| cabane | plan | `Cabane_L`, `Cabane_R`, `Wires_Cabane` | modelled |
| 6 wing-tip skids | legend 6 | `Wing_Skid_L`, `Wing_Skid_R` | modelled |
| tailplane, elevators | plan top view | `Stab_H_L`, `Stab_H_R`, `Elevator_L`, `Elevator_R` | modelled |
| fin, rudder | plan side view trace | `Stab_V`, `Rudder` | modelled |
| 10 / 12 rudder and elevator cables | legend 10, 12 | `Tail_Control_Cables`, `Control_Linkage`, `Wires_Tail` | modelled |
| 11 tailplane incidence adjustment | legend 11; cockpit control not visible | `Stab_H_L` | omitted(no source for the control: open point) |
| undercarriage V legs, spreader, bungee axle, wheels | plan side / front views, web wheel size | `Gear_Legs_L`, `Gear_Legs_R`, `Gear_Spreader`, `Gear_Axle`, `Wheel_Main_L`, `Wheel_Main_R`, `Gear_Bracing_Wires` | modelled |
| tail skid | plan | `Tail_Skid`, `Tail_Skid_Mount` | modelled |
| 4 generator | legend 4 (Falcon drawing; on the Hispano aircraft not visible: assumed present) | `Generator`, `Generator_Prop` | modelled |
| 5 / 23 step | legend 5, 23 | `Step` | modelled |
| markings: framed chequerboards, H·1279, 20·48, 8 | booklet 724105fa, cover, photo | `Fuselage_Markings_Port`, `Fuselage_Markings_Starboard`, `Rudder_Markings` | texture-only |
| wing chequerboards: upper-wing top, lower-wing underside | booklet ccdaf57f panels 51aP, 49aP | `Wing_Upper_L_Markings`, `Wing_Upper_R_Markings`, `Wing_Lower_L_Markings`, `Wing_Lower_R_Markings`, `Aileron_Upper_L_Markings`, `Aileron_Upper_R_Markings`, `Aileron_Lower_L_Markings`, `Aileron_Lower_R_Markings` | texture-only |
| wooden girder inside the cockpits | legend structure view | `Cockpit_Structure` | modelled |
| 14 fuel tanks | legend 14, web 205 L | `Fuel_Tank_Main`, `Fuel_Tank_Lower` | modelled |
| 15 tank cocks | legend 15 (handle shape assumed) | `Ctl_Fuel_Cock_Main`, `Ctl_Fuel_Cock_Lower`, `Bulkhead_Seat` | modelled |
| 16 compass | legend 16, en.wikipedia (centre line ahead of the pilot); mount assumed | `Compass`, `Compass_Card`, `Compass_Mount` | modelled |
| 17 instrument panel, plywood + olive side panel | photo, legend 17 | `Instrument_Panel`, `Panel_Side_Port` | modelled |
| panel dials 1-6, 8 (none legible) | photo | `Instr_P_A`, `Instr_P_B`, `Instr_P_C`, `Instr_P_D`, `Instr_P_E`, `Instr_P_F`, `Instr_P_G`, `Instr_P_H` | modelled |
| panel items 7, 9, 10, 11, 19 | photo | `Panel_Quadrant`, `Panel_Cylinder`, `Ctl_Panel_Plunger`, `Placard_Panel`, `Panel_Knob_Plate`, `Ctl_Panel_Knob_1`, `Ctl_Panel_Knob_2`, `Panel_Box`, `Panel_Bow_Tube` | modelled |
| 18 throttle | legend 18, photo (flat grip) | `Ctl_Throttle`, `Throttle_Quadrant`, `Pt_Hand_L` | modelled |
| 21 control stick (grip and trigger assumed) | legend 21 | `Ctl_Stick`, `Ctl_Stick_Roll`, `Btn_Trigger_Vickers`, `Pt_Hand_R` | modelled |
| 22 rudder bar, pedals | legend 22 | `Ctl_Rudder_Bar`, `Ctl_Pedal_L`, `Ctl_Pedal_R`, `Rudder_Bar_Pedestal` | modelled |
| 24 pilot's seat (shape assumed), lap belt (assumed) | legend 24 | `Seat_Pilot`, `Seat_Pilot_Frame`, `Seat_Pilot_Belt` | modelled |
| floors | assumed | `Floor_Pilot`, `Floor_Observer` | modelled |
| leather coaming | photo | `Coaming` | modelled |
| windscreen (shape assumed) | whole-aircraft photo | `Windscreen` | modelled |
| 3 observer's Lewis, 97-round drum, no shroud | legend 3, booklet b519729c | `Gun_Lewis`, `Pt_Muzzle_Lewis`, `Btn_Trigger_Lewis` | modelled |
| Scarff No. 2 ring, elevating arch, carrier | booklet b519729c, plan top view | `Gun_Ring_Base`, `Gun_Ring`, `Gun_Lewis_Mount` | modelled |
| 19 ammunition drums | legend 19 | `Ammo_Drums` | modelled |
| 20 movable observer's seat | legend 20 (shape assumed) | `Seat_Observer`, `Seat_Observer_Post` | modelled |
| eye points | derive | `Pt_Eye`, `Pt_Eye_Observer`, `Pt_Head_Pivot` | modelled |
| 8 / 9 type and serial numbers (drawing's other aircraft) | legend 8, 9 | `Fuselage_Markings_Port` | omitted(the drawing shows 28-23; this aircraft carries H·1279 / 20·48) |
| twin Lewis, bomb racks, yellow objects under the lower wing roots | photo (not identified) | `Gun_Lewis` | omitted(spec open point 3) |
| observer's other equipment | no source | `Cockpit_Observer` | omitted(not visible) |

## Budgets (actual)

| | LOD0 | LOD1 | LOD2 | limit (LOD0) |
|---|---|---|---|---|
| exterior tris | 52 770 | 19 940 | 7 308 | 150 000 |
| cockpit tris | 12 228 | 1 552 (`Cockpit_LOD1`) | - | 60 000 |
| engine bay tris | 1 662 | 740 | 388 | 60 000 |

Textures 65.0 MB in memory (8 images), visual file ≈ 8.7 MB, colliders ≈ 0.06 MB.

## Deviations

- **Wing stations corrected during the build**: a first reading put the leading edges 30 px (0.43 m) too
  far forward; re-measured on the side view (see Calibration). The CG fell from 64 % to 40.5 % MAC with it.
- **CG 40.5 % of the area-weighted MAC** at the reference loading. The structure split of the empty mass is
  assumed (no source gives it); a real F.2B balance figure would let the budget be tuned. Kept as computed,
  not adjusted to a target (open point).
- Height 3.02 m against 2.97 m (web, Falcon aircraft): the model follows the drawn outline; the validator
  holds the height to 5 %.
- Wing area 37.49 m² against 37.6 m² (web): chord 1.66 drawn (web 1.68), elliptical tips from the top view.
- Drawn wheel 0.72 m: the web's 760 mm is used (the side view at the axle measures 0.75 m).
- Top view is vertically stretched against the side view; section C is narrower than B and D;
  left/right halves of the drawing differ by up to 2 px: stations from the side view, widths from the
  front view and sections B and D.
- **Nose rebuilt after the owner's review**: the first build used a rounded nose and side louvres. The
  booklet radiator drawing 620b83bf, the cover painting and the photo show a flat upright face (tall rounded
  rectangle) on a boxy cowl, and the slotted area on the photo is the radiator face itself. Face: full
  fuselage width (hw 0.44) and height (z -0.45 .. 0.72), top corners r ≈ 0.22; hub at 61 % of the height
  from the top (painting ≈ 54 %, drawing in perspective: derive, verify). Slat layout from the museum
  photo and the painting (second review): side columns end just below the hub, centre-strip slats sit
  above the hub, the face below is plain. The booklet drawing 620b83bf draws the round opening higher than
  the shaft; the photo of the real aircraft wins.
- **Wing tips and tail paint fixed after the owner's review**: the first build cut the tips square; they
  are now quarter-ellipses from the top view. The tailplane paint had top and underside swapped (olive
  top, linen underside now).
- **Tips closed round, not cut off (owner's review, all aircraft)**: the planform is unchanged (plan
  top view); only the closing of the section changed. In the wing tip zone (outboard of the LE curve
  start, 0.62 m) the section is the same airfoil scaled to the local chord between the curved LE and TE,
  so the LE radius carries round the tip bow and the thickness closes with the elliptical chord. The
  fixed panel and the aileron each end in a single shared vertex (a fan, no end cap), so the tip
  has one smooth normal. Stations in the tip zone are spaced by angle on both quarter ellipses. The
  aileron's outer end follows the TE curve and closes the same way. The tailplane, elevators, fin and
  rudder (plates) have a half-ellipse edge profile all round (skins meet in a rounded edge), 12 stations
  on the tailplane and elevator tip curves; the stabiliser root stays square where it butts its mirror
  half. Close-up renders: `docs/renders/bristol_f2b_tip_*.png`.
- **Lower centre section rebuilt after the owner's review**: the first build had only two thin spar
  fairings between the lower wing roots, so the lower wings looked detached from the fuselage. It is now a
  covered, flat wing panel (the root airfoil) across the centre, on short struts to the fuselage. The gap
  between the fuselage and the lower wing (0.07 .. 0.25 m) is the type's mid-gap layout and is kept. The
  wing area (37.49 m²) still counts the outer panels only.
- `Instr_P_B` moved 6 mm left of the photo reading to clear the Vickers receiver.

## Open questions

1. **Engine variant**: Hispano-Suiza 8Fb 300 hp (as the booklet and the Kraków exhibit) is built; the
   Falcon III nose would need the drawing's longer nose. Owner to confirm.
2. **Engine dimensions**: cylinder pitch (bank length) not found: assumed 155 mm; left-bank set-back
   35 mm assumed.
3. **Weapons**: one Vickers + one Lewis on the Scarff ring; twin Lewis and bomb racks not modelled.
4. **Cockpit dials**: none legible on the photo; modelled unidentified (`Instr_P_A` .. `H`, generic scale).
   A higher-resolution photo of the Kraków panel (and of the observer's cockpit) would identify them.
5. Function of photo items 7 (quadrant), 9 (cylinder), 10 (knobs), 11 (box), 19 (bow tube); round cowl
   holes; the two round holes low on the radiator face; boss under the radiator.
6. **Not visible, assumed**: stick grip and trigger, rudder pedals, pilot's seat shape and lap belt,
   windscreen shape, compass mount, throttle quadrant and direction, tank-cock handles, observer's seat
   shape and the arch rise of the Scarff ring, Vickers trough on the centre line, propeller spin
   direction, tyre colour, tailplane-trim control, radiator shutters (static).
7. Mass split and the resulting CG (40.5 % MAC): a source for the F.2B balance would replace the assumed split.
