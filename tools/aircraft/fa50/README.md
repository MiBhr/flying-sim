# fa50: KAI FA-50GF model pipeline

Independent Blender pipeline for the KAI FA-50GF, Polish Air Force 5001 (two-seat light combat
aircraft, General Electric F404-GE-102). It shares no code with any other aircraft in this
repository: `lib/` holds this pipeline's own copies of the mesh and texture helpers.

Spec: `docs/prompts/aircraft/fa50.md`. Reference images: `reference/` (not in git; sources and
licences in `reference_sources.tsv`).

## Build

```bash
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup -P tools/aircraft/fa50/build.py
/Applications/Blender.app/Contents/MacOS/Blender -b tools/aircraft/fa50/out/fa50.blend -P tools/aircraft/fa50/export.py
npm run model:check:fa50
```

Review renders (`FA50_VIEWS=nose,tail` limits the views, `FA50_RENDER_FAST=1` draws a shape check
in seconds instead of the full EEVEE picture):

```bash
/Applications/Blender.app/Contents/MacOS/Blender -b tools/aircraft/fa50/out/fa50.blend -P tools/aircraft/fa50/render.py
```

| File | Role |
| --- | --- |
| `geom.py` | airframe, intakes, nozzle, undercarriage with doors and wells, points, mass budget, colliders |
| `cockpit.py` | tandem cockpit: tub, panels, displays, head-up display, seats, controls |
| `paint_outlines.py` | outlines of the two-tone camouflage, traced from the top and side views |
| `textures.py` | the three paint maps (top, bottom, sides) and the cockpit display atlas |
| `lib/relief.py` | relief, roughness and wear of the paint maps (see "Surface") |
| `lib/occlusion.py` | ambient occlusion of every vertex |
| `build.py` | materials, node contract, LODs, `extras.fsim`, checks, `.blend` |
| `export.py` | glTF export of the two files to `public/models/fa50/` |
| `render.py` | review renders to `docs/renders/fa50_*.png` |
| `validate.mjs` | contract and plan checks of the shipped files |

## Frame and calibration

Authoring frame: +X right, +Y forward, +Z up, metres. Datum: station s = 0 at the tip of the
radome, z = 0 on the engine axis, which is also the wing plane; a station s is y = -s. `build.py`
moves the origin to the centre of mass; the glTF has nose -Z, up +Y.

- Side view (`side_left.png`): 194.5 px/m over the published length 13.14 m; s = (X - 51) / 194.5,
  z = (690 - Y) / 194.5.
- Top and bottom views: 90.7 px/m along, 90.2 px/m across (published span 9.45 m over the wingtip
  launchers).
- Cross-check: the wing trapezoid of those views, carried to the centreline, has 23.8 m²; the
  published area is 23.69 m². The height on the wheels comes out at 4.88 m with the beacon, published
  4.82 m.

## Sections

The fuselage is one loft of 53-point half sections between tables traced from the views: keel, top
line, half width, strake edge, canopy sill. The side and top views do not show the sections between
those lines; they follow the front photographs `photo_c01` and `photo_c18` (oval nose, flat belly with
rounded corners between the intakes, concave upper surface of the strake).

## Numbers and sources

| Quantity | Value | Source |
| --- | --- | --- |
| Length, span, height | 13.14, 9.45, 4.82 m | Wikipedia "KAI T-50 Golden Eagle" (KAI data) |
| Wing area | 23.69 m² | as above; Lockheed Martin TF-50N card: 255 ft² |
| Empty mass | 6470 kg | Wikipedia; TF-50N card 14 726 lb (6680 kg) |
| Maximum take-off mass | 12 215 kg | TF-50N card, 26 929 lb |
| Internal fuel | 2191 kg | TF-50N card, 4830 lb |
| Engine | F404-GE-102, 78.7 kN with afterburner; length 3.91 m, inlet 0.71 m, 1035 kg | GE F404 data sheet |
| Tyres | main 25.5×8.0-14, nose 18×5.7-8 | read on `photo_c03` |
| Wheelbase, track | 5.27, 2.54 m | measured on `photo_c03` and `photo_c18` against the published size |
| Gun | M197 20 mm, three barrels, left strake | Wikipedia; top view |
| Colours | FS 36375, FS 36320 | kit colour table; contrast and radome after `photo_c00` |

## Deviations and open points

- Aerofoil: root thickness 5.7 % measured on the section drawn in the side view; tip 4.5 % and the
  thickness form (6-series like, maximum near 40 % chord) are assumed.
- Tailplane anhedral 10°: read on photographs, 9° to 12°.
- Petals: the drawing shows the nozzle's two rings; the number of visible petals (12) is counted on
  photographs, the opening angle 10.5° follows from the nozzle areas in the flight data.
- Where photograph and kit drawing disagree (radome colour, formation strips), the photograph of the
  real 5001 wins.
- Retracted wheel positions follow the outline of the doors; no drawing of the bays was found.
- Front eye point: 7.5 cm below the top of the head box, as the rear one, which puts it level with the
  top of the head-up display.
- Standby attitude indicator: painted, it does not move.
- Centre of mass at 35 % of the reference chord: assumed. The split of the empty mass is assumed; only
  the total, the engine and the fuel are published.
- The gun's lateral offset is left out of the centre of mass (8 mm), so that left and right meshes
  mirror exactly.
- Display pages (drawn live by the application, `src/aircraft/fa50/displays.ts`), switch legends and the scales of the standby dials are typical, not taken from a
  manual.
- No external stores: 5001 is modelled clean with empty wingtip launchers, as drawn.
- The depth of the intake ducts is painted in three steps from white to dark, standing in for the
  missing light in there.

## Surface

Every joint, access cover, ring and louvre that `textures.py` draws on a paint map is cut into a depth map as
well; `lib/relief.py` turns that into `Tex_Paint_*_Normal` (half the size of the paint map) and
`Tex_Paint_*_ORM` (G roughness, B metalness, R unused; a quarter of the size), on the same UVs.

| what | value | source |
|---|---|---|
| place of joints, covers and louvres | as on the paint maps | see "Numbers and sources" |
| depth of a joint / a louvre | 1.2 mm / 6 mm | assumed; joints are drawn wider than real ones |
| unevenness of the skin | 0.8 mm over about 0.45 m | assumed |
| dirt | darker by up to 10 % beside the joints and behind them along the airflow | assumed |
| roughness | 0.62 with patches of ±0.07, dull where dirty | assumed |
| bare panel by the heat exchangers | metal, roughness 0.36 | panel as on the paint map; roughness assumed |

Ambient occlusion: 64 rays a vertex, reach 1.5 m, with the controls at rest, in `COLOR_0`
(`extras.color0 = "occlusion"` on every material: the application takes it off the light of the sky and the
ground only, a plain viewer multiplies the colour by it). Glass, symbols and flames shade nothing.

Textures 121 MB decoded with mipmaps (limit 128 MB), visual file 12.5 MB.

## Mass budget

Empty 6470 kg: engine with accessories 1180, fuselage structure 1690, wing 790, tail 355,
undercarriage 470, canopy, seats and cockpit 430, radar and avionics 420, gun 135, systems 1000.
Reference 8861 kg adds two crew with equipment (200) and full internal fuel. Inertia comes from the
part boxes; the budget is in `extras.fsim.mass`.

## Plan coverage

| Item | Source | Node | Status |
| --- | --- | --- | --- |
| Fuselage with strakes, spine and aft shelves | side, top, bottom views, photographs | `Fuselage` | modelled |
| Raked intakes with diverter gap and ducts to the fan | views, `photo_c18` | `Intake_R`, `Intake_Duct_R`, `Intake_Diverter` | modelled |
| Wing with leading-edge flaps and flaperons | top and bottom views | `Wing_R`, `LEF_R`, `Flaperon_R` | modelled |
| Wingtip launchers | views | `Tip_Launcher_R` | modelled |
| Leading-edge sensor fairings | top view | `Edge_Sensor_R` | modelled |
| All-moving tailplane with anhedral | views, photographs | `Stab_H_R`, `Stab_Pivot_R` | modelled |
| Fin with rudder, tip cap, dorsal fillet | side view | `Stab_V`, `Rudder`, `Dorsal_Fillet` | modelled |
| Split airbrakes | top view, photographs | `Airbrake_Upper_R`, `Airbrake_Lower_R` | modelled |
| Variable nozzle, 12 petals | side view, photographs | `Nozzle_Ring`, `Nozzle_Petal_01` | modelled |
| Afterburner duct, flame holder, plume | GE data sheet dimensions | `Afterburner_Duct`, `Flame_Holder`, `Afterburner_Flame` | modelled |
| Fan face | GE data sheet inlet diameter | `Fan` | modelled |
| Windscreen, canopy and frames | side and top views | `Windscreen`, `Canopy`, `Canopy_Frame` | modelled |
| Main undercarriage, doors, wells | `photo_c03`, `photo_c18` | `Gear_Main_R`, `Gear_Door_Main_R`, `Gear_Well_Main_R` | modelled |
| Steered nose undercarriage, doors, well | `photo_c00`, `photo_c03` | `Gear_Nose`, `Nose_Steer`, `Gear_Door_Nose` | modelled |
| Gun | top view | `Gun_M197` | modelled |
| Arrester hook | side view, kit part A10 | `Arrester_Hook` | modelled |
| Aerials and probes | views, photographs | `Aerial_Upper`, `Aerial_Lower`, `Air_Data_Probes` | modelled |
| Lights and formation strips | views | `Nav_Light_R`, `Beacon`, `Formation_Lights` | modelled |
| Front and rear cockpit | cockpit photographs | `Instrument_Panel_Front`, `Instrument_Panel_Rear`, `Ctl_Stick`, `Ctl_Throttle` | modelled |
| Head-up display | side view, photographs | `HUD_Unit`, `HUD_Combiner` | modelled |
| Ejection seats | side view, photographs | `Seat_Front`, `Seat_Rear` | modelled |
| Camouflage, chequerboards, serial, stencils | kit sheet, `photo_c00` | `Fuselage`, `Wing_R`, `Stab_V` | texture-only |
| Panel lines and access covers | views | `Fuselage` | texture-only |
| Mirrors, canopy detonating cord | photographs | | omitted(not measurable on the available material) |
| External stores and pylons | kit sheet | | omitted(5001 is modelled clean) |
