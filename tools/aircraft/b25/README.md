# b25: North American B-25J Mitchell "Maid in the Shade" model pipeline

Independent Blender pipeline for the B-25J-10-NC 43-35972 (N125AZ) as the Commemorative Air Force flies
it, with its wartime equipment. It shares no code with any other aircraft in this repository: `lib/` holds
this pipeline's own copies of the mesh and texture helpers.

Spec, identification of the airframe and sources: `docs/prompts/aircraft/b25.md`. Reference images:
`reference/` (not in git; source, licence and author of each file in `reference_sources.tsv`).

Tags used below: [article] C. J. Hansen, Aviation, March 1945; [manual] AN 01-60GE-1 and the Pilot Training
Manual; [plan] measured on the two-sheet plan; [photo] photographs, of 43-35972 unless another B-25J is
named; [assumed] an estimate.

## Build

```bash
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup -P tools/aircraft/b25/build.py
/Applications/Blender.app/Contents/MacOS/Blender -b tools/aircraft/b25/out/b25.blend -P tools/aircraft/b25/export.py
npm run model:check:b25
```

Review renders (EEVEE, slow; `B25_VIEWS=overall,nose` limits the views):

```bash
/Applications/Blender.app/Contents/MacOS/Blender -b tools/aircraft/b25/out/b25.blend -P tools/aircraft/b25/render.py
```

Outputs: `public/models/b25/b25.glb` (visual, LOD0-2, embedded textures) and `b25_colliders.glb` (`COL_*`
only). The build is deterministic: the same sources give byte-identical files (the colliders file's SHA-256
is stored in `extras.fsim`). Python standard library, numpy and Blender's own modules only.

| File | Role |
| --- | --- |
| `plan_data.py` | the measurements: stations, sections, planforms, positions, each with its tag |
| `geom.py` | node table, cutting, mass budget, colliders, points |
| `geom_body.py` | fuselage, glazing, wing, tail, control surfaces, markings on the skin |
| `geom_power.py` | nacelles, engines, propellers, landing gear, turrets and guns |
| `cockpit.py` | flight deck: panel, instruments, pedestal, columns, switches |
| `cabin.py` | the other stations, bomb bay, tanks, formers, bulkheads, radio |
| `art.py` | the nose picture, badge, lettering and insignia as own vector drawing |
| `textures.py` | markings and dial atlases |
| `skin.py`, `lib/skinkit.py`, `lib/surface.py` | the skin atlas (colour, relief, roughness) and its materials |
| `lib/occlusion.py` | ambient occlusion of every vertex |
| `build.py` | materials, node contract, LODs, `extras.fsim`, checks, `.blend` |
| `export.py` | glTF export of the two files |
| `render.py` | review renders to `docs/renders/b25_*.png` |
| `validate.mjs` | contract and plan checks of the shipped files |

## Frame and calibration

Authoring frame: +X right, +Y forward, +Z up, metres. Datum: tip of the nose glazing (station s = 0), z = 0 on
the propeller thrust line; a station s is y = -s. `build.py` moves the origin to the centre of mass; the glTF
has nose -Z, up +Y. Axes named in the extras are those of the glTF.

The plan is scaled to the manufacturer's length (16.300 m), span (20.591 m) and fuselage width and depth
(1.435 m and 2.235 m) [article]. Between the stations the slab sides, corner radii and top and bottom lines
are interpolated separately, so the sides stay flat. Openings (glazing, waist windows, wells, doors, hatches)
are cut from the closed skin, so their edges follow it exactly.

Wing: NACA 23017 to 4409R sections, washout from 3° 0′ to 0° 30′ [article], the gull bend at 3.988 m. Wing, tailplane and
fin tips close with a thickness that falls as sqrt(1 - u²) over the last part of the span: no flat end, smooth
normals and continuous UVs across the leading edge.

## Numbers and sources

| Quantity | Model | Reference |
| --- | --- | --- |
| length without guns | 16.300 m | 16.300 m [article] |
| span | 20.591 m | 20.591 m [article] |
| gross wing area | 56.49 m² | 56.65 m² [article] |
| mean aerodynamic chord | 2.838 m (trapezoid fitted to the panel) | 2.950 m [article] |
| height, standing | 4.74 m (4.88 to 4.91 m with the legs extended) | 4.71 m [plan], 4.80 m [manual], 4.997 m [article] |
| propeller | 3.835 m, three blades | 12 ft 7 in [article] |
| track | 5.89 m | [plan] |
| empty / normal gross / greatest mass | 8 836 / 12 247 / 15 876 kg | 19 480 / 27 000 / 35 000 lb [article] |
| centre of mass, gear down | 23.9 % MAC | 23.4 %, allowed 17.3 to 32.8 % [article] |

## Surface

`skin.py` draws the skin at true size at its place on the aircraft: lap joints and butt joints, rows of flush and
dome rivets, access panels, fabric tapes of the rudders and elevators, oil and exhaust staining. The metal's brightness
and roughness change from sheet to sheet, as they do on the polished aircraft [photo]. The relief (`Tex_Skin_Normal`), roughness and metalness
(`Tex_Skin_ORM`) and colour (`Tex_Skin`) share one atlas; the markings are thin sheets above the skin that
take its relief by a second UV set but have the finish of paint.

The nose picture is own work: `art.py` describes it as filled curves drawn from scratch, simplified and stylised. It is not a
copy or trace of the painting on the aircraft, no reference image is read by the build, and none is shipped.

## Moving parts

All pivots rest at identity rotation; tilted hinges have a `<Name>_Hinge` frame. Ranges are in `extras.control`.

- control surfaces with a tab in each: ailerons 28° up, 14° down, elevators 25° up, 10° down, rudders ± 20°,
  slotted flaps to 45° [article]; tabs ± 15° [assumed]
- three legs that fold aft, their sliding parts (`Gear_Oleo_*`), wheels and nose wheel steering; the wheel doors open
  only while the gear moves, the leg doors stay open with it [photo]
- bomb doors, hatches, cockpit side windows (the cowl flaps are fixed, only their levers move)
- dorsal turret and tail position (traverse and elevation), waist guns, nose gun; the simulator does not drive these
- both control columns, wheels and pedals, the pedestal's levers and trim wheels, switches and 40 instrument needles

## Cockpit and cabin

Panel, pedestal and controls follow the training manual's drawings and photographs of other B-25Js: no usable photograph
of the inside of 43-35972 was found. The dials are redrawn with the limits of the manual. The modern radios of the
flying aircraft are left out. Stations: two pilots, navigator, bombardier with a sight and the bomb controls, turret, radio and waist gunners, tail gunner;
the crawlway above the bomb bay joins the front and the rear.

## Flight model

`src/aircraft/b25/flight.ts` has the data and the source of every value, `src/flight/b25.test.ts` holds it to the published
figures. Estimates are marked "assumed" or "estimate" there.

## Mass budget

The groups are those of the weight table [article] with their weights; their places come from the model. The empty weight is
8 836 kg, the reference state 12 247 kg with four 500 lb bombs, crew, ammunition and 1 181 kg of fuel. One value was adjusted:
the structure of the fuselage has its centre at s = 7.30 m, so that the whole comes out near the published centre of gravity.
The inertia tensor is the sum over the groups [derive].

## Deviations and open points

| Point | What the model does |
| --- | --- |
| height: three published values | the plan's shape on the article's tyres |
| mean aerodynamic chord 4 % short of the article's | the article's includes the part of the wing inside the fuselage and nacelles; the area agrees to 0.3 % |
| outer wing dihedral 0° 22′ without a sign | drooping, as in both front views |
| tail airfoils | symmetrical, 12 % and 9 % [assumed] |
| oleo strokes, damping, tyre pressures | [assumed] |
| oil tanks, oxygen bottles, radio boxes | places from the manuals' drawings, shapes simplified [assumed] |
| fuel tanks | seen only inside the wing; outlines simplified |
| bomb shackles and hoist | simplified racks |
| gun bays of the blister guns | outside only |
| constructor's number (three versions printed) | not shown |

## Plan coverage

| Item | Source | Node | Status |
| --- | --- | --- | --- |
| Fuselage with slab sides | plan sections, article | `Fuselage` | modelled |
| Glazed nose | plan, photo | `Glazing`, `Glazing_Frames` | modelled |
| Cockpit canopy, side windows, escape hatch | plan, photo | `Window_Pilot`, `Window_Copilot`, `Hatch_Cockpit` | modelled |
| Gull wing with closed tips | plan, article | `Wing_R`, `Wing_L` | modelled |
| Ailerons with tabs | article, plan | `Aileron_R`, `Trim_Aileron_R` | modelled |
| Slotted flaps in two sections | article, plan | `Flap_Inner_R`, `Flap_Outer_R` | modelled |
| Tailplane, elevators with tabs | plan, article | `Stab_H_R`, `Elevator_R`, `Trim_Elevator_R` | modelled |
| Twin fins, rudders with tabs | plan, article | `Stab_V_R`, `Rudder_R`, `Trim_Rudder_R` | modelled |
| Nacelles, cowlings, cowl flaps | plan, photo | `Nacelle_R`, `Cowl_R`, `Cowl_Flaps_R` | modelled |
| Collector exhaust | photo | `Exhaust_R` | modelled |
| Engines | photo | `Engine_R`, `Engine_Mount_R` | modelled |
| Propellers | article, photo | `Prop_1`, `Prop_2` | modelled |
| Main and nose gear with doors | plan, photo | `Gear_Main_R`, `Gear_Oleo_Main_R`, `Gear_Nose`, `Gear_Door_Wheel_R` | modelled |
| Tail bumper | plan | `Tail_Bumper` | modelled |
| Dorsal turret | plan, photo | `Turret_Dorsal`, `Turret_Dorsal_Guns` | modelled |
| Waist windows and guns | plan, photo | `Waist_Window_R`, `Gun_Waist_R` | modelled |
| Tail position | plan, photo | `Turret_Tail`, `Turret_Tail_Guns`, `Tail_Canopy_Glazing` | modelled |
| Nose and package guns | photo | `Gun_Nose`, `Gun_Nose_Fixed`, `Guns_Package_R` | modelled |
| Bomb bay with doors, racks, bombs | article, photo | `Bomb_Door_R`, `Bomb_Racks`, `Bombs`, `Bomb_Bay_Roof` | modelled |
| Crawlway over the bomb bay | article, photo | `Floor_Crawlway` | modelled |
| Flight deck | manual, photo | `Instrument_Panel`, `Pedestal`, `Seat_Pilot`, `Seat_Copilot` | modelled |
| Bombardier's station | manual, photo | `Bombsight`, `Bombardier_Panel`, `Seat_Bombardier` | modelled |
| Navigator's and radio operator's stations | manual | `Navigator_Table`, `Radio_Station` | modelled |
| Entry hatches | plan | `Hatch_Fwd`, `Hatch_Aft` | modelled |
| Fuel tanks | manual | `Fuel_Tank_Front_R`, `Fuel_Tank_Rear_R`, `Fuel_Tank_Aux_R` | modelled |
| Aerials, loop, pitot, lights | photo | `Aerial_Masts`, `Loop_Aerial`, `Pitot_Boom`, `Landing_Light_R` | modelled |
| Nose picture and lettering | photo, own drawing | `Nose_Art_L`, `Nose_Art_R` | modelled |
| Star and bar, battle number, serial | photo | `Fuselage_Star_L`, `Wing_L_Markings`, `Rudder_L_Number_Markings` | modelled |
| Panel lines, rivets, fasteners | plan, photo | `Fuselage`, `Wing_R` | texture-only |
| De-icer boots | photo | | omitted(none visible in the photographs of 43-35972) |
| Modern radios and seats of the flying aircraft | photo | | omitted(wartime equipment shown) |
| Wing bomb racks, torpedo gear | manual | | omitted(not on this aircraft) |
