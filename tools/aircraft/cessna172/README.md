# cessna172: Cessna 172S Skyhawk SP model pipeline

Independent Blender pipeline for the Cessna 172S Skyhawk SP (Lycoming IO-360-L2A, 180 hp,
fixed-pitch McCauley propeller, steam-gauge panel, factory-style white livery with a red band and
gold pinstripe, illustrative Polish registration `SP-KWD`). It shares no code with any other
aircraft in this repository: `lib/` holds this pipeline's own copies of the mesh and texture helpers.

Spec: `docs/prompts/aircraft/cessna172.md` (sources, decisions, open points). Reference images:
`reference/` (source URLs in `reference_sources.tsv`).

## Build

```bash
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup -P tools/aircraft/cessna172/build.py
/Applications/Blender.app/Contents/MacOS/Blender -b tools/aircraft/cessna172/out/cessna172.blend -P tools/aircraft/cessna172/export.py
npm run model:check:cessna172
```

Review renders (EEVEE, slow; `C172_VIEWS=overall,nose` limits the views, `C172_PCT` sets the
resolution percentage):

```bash
/Applications/Blender.app/Contents/MacOS/Blender -b tools/aircraft/cessna172/out/cessna172.blend -P tools/aircraft/cessna172/render.py
```

Outputs: `public/models/cessna172/cessna172.glb` (visual, LOD0-2, embedded textures) and
`cessna172_colliders.glb` (`COL_*` only). The build is deterministic: the same sources give
byte-identical files (the colliders file's SHA-256 is stored in `extras.fsim`).

| File | Role |
| --- | --- |
| `geom.py` | constants, registries, wing, tail, assembly |
| `geom_body.py` | fuselage and cowling loft from the POH side view, glazing, livery, doors |
| `geom_rest.py` | propeller, engine, details (struts, lights, pitot), gear, mass budget, colliders, points |
| `cockpit.py` | interior: seats, panel, instruments, switches, yokes, pedals, pedestal, wing tanks |
| `textures.py` | generated markings (registration, script) and dial atlas |
| `build.py` | materials, node contract, LODs, `extras.fsim`, checks, `.blend` |
| `export.py` | glTF export of the two files |
| `render.py` | review renders to `docs/renders/cessna172_*.png` |
| `validate.mjs` | contract and plan checks of the shipped files (`npm run model:check:cessna172`) |

## Frame and calibration

Authoring frame: +X right, +Y nose, +Z up, metres; `y = -arm`, where the arm is the distance aft of
the TCDS datum (lower front face of the firewall); `z` is the height above the wheel contact plane.
The build moves the origin to the centre of mass; glTF is written with the nose at -Z and up +Y.
The fuselage side profile and the plan view are calibrated from the POH three-view (Figure 1-1)
with the published span 10.998 m and the length; `geom.A(xp)` and `geom.Z(yp)` convert pixels.

## Numbers and sources

| quantity | published | model | source |
| --- | --- | --- | --- |
| length | 8.205 m | 8.241 m (+0.4 %) | EASA TCDS IM.A.051 Issue 11 |
| span | 10.998 m | 10.998 m | TCDS |
| height | 2.357 m | 2.363 m | TCDS |
| wing area | 16.30 m² | 16.12 m² (-1.1 %) | TCDS, POH |
| propeller diameter | 76 in = 1.93 m | 1.930 m | TCDS |
| empty mass | 754.3 kg (1663 lb) | 754.3 kg (budget sums exactly) | POH section 6 |
| maximum takeoff mass | 1156.7 kg | not modelled (flight data) | TCDS |
| reference mass (2 occupants, 40 gal, oil) | n/a | 1023.2 kg | decision |
| CG, reference load | 35.0-47.3 in envelope | 41.3 in, 25.5 % MAC | TCDS, computed |
| control travel | ail +20/-15, elev 28/23, tab 22/19, rud ±17.7, flaps 0-30 | the same | TCDS |
| nose wheel steering | 30° | 30° | POH |

Triangles (LOD0/1/2): Exterior 27224 / 10614 / 4106, Cockpit 11762 / 794, Engine_Bay 2456 / 866 /
254. The visual file is 1.92 MB, the colliders file 23 KB; `COL_Hull` has 57 vertices and lies
within 0.025 m of the visual skin.

## Plan coverage

| Item | Source | Node | Status |
| --- | --- | --- | --- |
| Wing, closed tips, root fairing | POH plan view, photos | `Wing_R`, `Wing_L` | modelled |
| Lift struts | POH front view, photos | `Lift_Strut_R`, `Lift_Strut_L` | modelled |
| Strut fittings | photos | `Strut_Fittings_R`, `Strut_Fittings_L` | modelled |
| Ailerons | POH, TCDS travel | `Aileron_R`, `Aileron_L` | modelled |
| Single-slotted flaps | POH, TCDS travel | `Flap_R`, `Flap_L` | modelled |
| Fuselage lofted from the side view | POH side view | `Fuselage` | modelled |
| Cowling | POH, photos | `Cowling`, `Cowl_Inlets` | modelled |
| Windscreen frame | photos | `Windscreen_Frame` | modelled |
| Rear side windows | photos | `Window_Rear_R`, `Window_Rear_L` | modelled |
| Doors (hinged panels, no cut-out) | photos | `Door_R`, `Door_L` | modelled |
| Stabiliser and elevators | POH, TCDS travel | `Stab_H_R`, `Elevator_R`, `Elevator_L` | modelled |
| Elevator trim tab | POH, TCDS travel | `Trim_Elevator` | modelled |
| Fin and rudder | POH, TCDS travel | `Stab_V`, `Rudder` | modelled |
| Beacon and navigation lights | photos | `Beacon`, `Nav_Light_R`, `Nav_Light_Tail` | modelled |
| Engine IO-360 with mount, exhaust, firewall | TCDS, general knowledge | `Engine_IO360`, `Engine_Mount`, `Exhaust`, `Firewall` | modelled |
| Propeller and spinner | TCDS, photos | `Prop_1` | modelled |
| Main gear legs and wheels with brakes | POH, photos | `Gear_Main_R`, `Wheel_Main_R`, `Brake_Caliper_R` | modelled |
| Nose gear with steering pivot | POH, photos | `Nose_Gear_Housing`, `Nose_Steer`, `Wheel_Nose` | modelled |
| Pitot tube and stall vane | photos | `Pitot_Tube`, `Stall_Warning` | modelled |
| Instrument panel with gauges | photos | `Instrument_Panel`, `Instr_ASI`, `Instr_RPM` | modelled |
| Switches and magneto key | photos | `Sw_Master`, `Sw_Magneto` | modelled |
| Yokes and pedals | photos | `Ctl_Yoke`, `Ctl_Rudder_Pedals` | modelled |
| Pedestal controls | photos | `Ctl_Throttle`, `Ctl_Mixture`, `Ctl_Flaps`, `Ctl_Trim_Wheel_Pitch` | modelled |
| Seats | photos | `Seat_Pilot`, `Seat_Copilot`, `Seat_Rear_L` | modelled |
| Wing fuel tanks | TCDS | `Fuel_Tank_R`, `Fuel_Tank_L` | modelled |
| Registration SP-KWD and script | decision | `Registration_R`, `Registration_L` | texture-only |
| Red band and gold pinstripe | photos | `Livery_R`, `Livery_L` | texture-only |
| G1000 glass panel | photos | - | omitted(steam-gauge variant chosen) |
| Speed fairings and wheel fairings | POH | - | omitted(not fitted to the chosen variant) |
| Door cut-outs in the fuselage skin | photos | - | omitted(doors are panels over a closed skin) |

Cockpit: the six-pack, tachometer, oil temperature and pressure, EGT, fuel quantity, suction, avionics
stack, ten rocker switches, magneto key, yokes for pilot and co-pilot, rudder pedals with toe brakes,
throttle, mixture, flap lever, elevator trim wheel, fuel selector, parking-brake handle. The throttle
and mixture are modelled as pivoting rods (the real controls slide in and out): decorative only.
The instruments and controls carry `extras.instrument` / `extras.control` scales for an eventual
cockpit view; the simulator does not drive them yet.

## Mass budget

The empty-weight lines sum to 754.3 kg; the engine is 175 kg and the wing group 160 kg
(**estimates**, the published data give only the total). Loads: two front occupants 160 kg, usable
fuel 40 US gal = 108.9 kg, oil and unusable fuel 15.8 kg. The reference mass is 1023.2 kg. A lateral
centre-of-mass offset of a few millimetres left by the off-centre lines (seats, tank caps) is
neglected and the budget moved by it, so that the model's mirror plane is `x = 0`.

## Flight model

`src/aircraft/cessna172/flight.ts` holds the aircraft data with the source of every value;
`src/flight/cessna172.test.ts` checks the result against the POH: sea-level top speed 124 kt (model
124.1), climb at 74 KIAS 730 ft/min (731), stall 53 KCAS flaps up (53.7) and 48 KCAS flaps 30°
(49.1) at maximum weight, the hands-off airborne start, a manoeuvre inside the 3.8 g limit, pedal
yaw, a stable parked aircraft, take-off roll and nose-wheel steering. `calibration.cd0` 0.91 and
`calibration.power` 0.87 are tuned together; the propeller's effective pitch (2.25 m) is the
single-station blade model's, not the real blade pitch. Outcomes of the ground and crash model
(spring-steel main legs, nose oleo, brakes, tail strike, structural failure) come from the forces of
the simulator, not from speed thresholds. The airborne start is trimmed with the stick free at 100 kt.

Known model limits: the full-throttle top speed at 8500 ft is 118.5 kt, 5 % below the POH 75 %-power
cruise; the service ceiling is reached with 30 ft/min climb left (POH 100 ft/min); the spin has no
published data to match and follows from the aerodynamics alone.

## Open points

The full table is in `docs/prompts/aircraft/cessna172.md` ("Open points / missing data"). In short:
wing incidence, dihedral and washout, the airfoil and flap coefficients, the mass split and
inertia, the panel layout, the engine power curve and the propeller are **estimates**; the height
(2.357 m TCDS vs 2.72 m marketing) and the length (8.205 vs 8.28 m) differ between sources; the
registration `SP-KWD` is illustrative and not checked against the Polish register; Frise ailerons
could not be confirmed; the doors have no cut-outs.
