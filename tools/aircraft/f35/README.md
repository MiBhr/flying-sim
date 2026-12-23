# f35: Lockheed Martin F-35A model pipeline

Independent Blender pipeline for the Lockheed Martin F-35A Lightning II "Husarz", Polish Air Force
3502 (single-seat fighter, Pratt & Whitney F135-PW-100). It shares no code with any other aircraft in
this repository: `lib/` holds this pipeline's own copies of the mesh and texture helpers.

Spec, full list of sources and open points: `docs/prompts/aircraft/f35.md`. Reference images:
`reference/` (not in git; sources and licences in `reference_sources.tsv`).

## Build

```bash
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup -P tools/aircraft/f35/build.py
/Applications/Blender.app/Contents/MacOS/Blender -b tools/aircraft/f35/out/f35.blend -P tools/aircraft/f35/export.py
npm run model:check:f35
```

`F35_FAST=1` before `build.py` keeps the paint maps of the last build (shape work only; the shipped
files are built without it). Review renders (`F35_VIEWS=nose,tail` limits the views,
`F35_RENDER_FAST=1` draws a shape check in seconds instead of the full EEVEE picture):

```bash
/Applications/Blender.app/Contents/MacOS/Blender -b tools/aircraft/f35/out/f35.blend -P tools/aircraft/f35/render.py
```

| File | Role |
| --- | --- |
| `geom.py` | airframe, intakes, nozzle, undercarriage, doors, bays, points, mass budget, colliders |
| `cockpit.py` | cockpit: tub, panoramic display, coaming, pedestal, seat, controls, helmet display plane |
| `textures.py` | the three paint maps (top, bottom, sides) and the cockpit display atlas |
| `lib/relief.py` | relief, roughness and wear of the paint maps (see "Surface") |
| `lib/occlusion.py` | ambient occlusion of every vertex |
| `build.py` | materials, node contract, LODs, `extras.fsim`, checks, `.blend` |
| `export.py` | glTF export of the two files to `public/models/f35/` |
| `render.py` | review renders to `docs/renders/f35_*.png` |
| `validate.mjs` | contract and plan checks of the shipped files |

## Frame and calibration

Authoring frame: +X right, +Y forward, +Z up, metres. Datum: station s = 0 and z = 0 at the tip of the
nose; a station s is y = -s. `build.py` moves the origin to the centre of mass; the glTF has nose -Z,
up +Y. The outlines are read on the three-view `threeview_wiki.png`, scaled to the published length and
span. The wing drawn there has 43.7 m²; the published area is 42.7 m², so the wing is laid out from the
published span and area and the sweeps of the drawing (within 8 cm of its outline).

## Sections

Two lofts share the chine line and the crown: the forward body (chined nose, canopy sill, bump ahead of
the intake) and the centre body, whose front part is the sheared intake cowl. `Intake_Blend` closes the
belly between them. The views do not show sections; they follow the front and belly photographs.

## Numbers and sources

| Quantity | Value | Source |
| --- | --- | --- |
| Length, span, wing area, fuel | 15.7 m, 10.7 m, 42.7 m², 8278 kg | Lockheed Martin F-35A product card |
| Height | 4.38 m | US Air Force fact sheet |
| Empty mass | 13 290 kg | Wikipedia, "Lockheed Martin F-35 Lightning II" |
| Maximum take-off mass | 27 000 kg | Virginia Tech F-35A study, 59 525 lb |
| Track, wheelbase | 4.34, 6.02 m | the same study, checked on photographs |
| Engine | 125 kN dry, 191 kN with afterburner | US Air Force fact sheet; Wikipedia, "Pratt & Whitney F135" |
| Panoramic display | 20 × 8 in | press descriptions, photographs |
| Colours | grey close to FS 36170, lighter bands | photographs of 3501 and 3502 |

## Deviations and open points

- Livery: photographs of 3501 and 3502 show grey low-visibility chequerboards, not red and white ones.
- Chequerboard under the wings: not visible on any photograph found, left out.
- Section thickness (6 % at the root), camber, control-surface limits, fin and tailplane thickness:
  assumed.
- Wheel radii 0.405 m and 0.30 m: measured on photographs, no tyre size is public.
- Main undercarriage bay: position follows the doors on the photographs; the stowed attitude of the
  wheel and the split of the doors are assumed.
- Bays: frames, lines and the ejector rack stand in for equipment that is not published; the bay doors
  are pivots, the application leaves them shut.
- Nozzle: 15 petals counted on photographs; opening angle 9° assumed. Fan radius 0.58 m assumed.
- Angle of attack is limited to 35° in the flight model (airframe limit 50°); see the spec.
- The aircraft has no speedbrake panel and no head-up display; `Display_HMD` is only the plane on which
  the application draws the helmet symbols.
- Display pages (drawn live by `src/aircraft/f35/displays.ts`) and switch legends are typical, not taken
  from a manual.
- Centre of mass at 33 % of the reference chord: assumed. The split of the empty mass is assumed; only
  the total and the fuel are published.
- The depth of the intake ducts is painted in steps, standing in for the missing light in there.

## Surface

Every joint, access cover, ring and louvre that `textures.py` draws on a paint map is cut into a depth map as
well; `lib/relief.py` turns that into `Tex_Paint_*_Normal` (half the size of the paint map) and
`Tex_Paint_*_ORM` (G roughness, B metalness, R unused; a quarter of the size), on the same UVs.

| what | value | source |
|---|---|---|
| place of joints, covers and louvres | as on the paint maps | see "Numbers and sources" |
| depth of a joint / a louvre | 1.2 mm / 6 mm | assumed; joints are drawn wider than real ones |
| unevenness of the skin | 0.4 mm (composite skin) over about 0.45 m | assumed |
| dirt | darker by up to 10 % beside the joints and behind them along the airflow | assumed |
| roughness | 0.55 with patches of ±0.07, dull where dirty | assumed |

Ambient occlusion: 64 rays a vertex, reach 1.5 m, with the controls at rest, in `COLOR_0`
(`extras.color0 = "occlusion"` on every material: the application takes it off the light of the sky and the
ground only, a plain viewer multiplies the colour by it). Glass, symbols and flames shade nothing.

Textures 116 MB decoded with mipmaps (limit 128 MB), visual file 11.8 MB.

## Mass budget

Empty 13 290 kg, split over the parts in `geom.py` (`mass_budget`); reference 21 678 kg adds the pilot
with equipment (110) and full internal fuel. Inertia comes from the part boxes; the budget is in
`extras.fsim.mass`.

## Plan coverage

| Item | Source | Node | Status |
| --- | --- | --- | --- |
| Chined fuselage with spine | views, photographs | `Fuselage` | modelled |
| Bumped intakes without diverter, ducts | `pl_rollout_1`, views | `Intake_R`, `Intake_Blend_R`, `Intake_Duct_R` | modelled |
| Wing with leading-edge flaps and flaperons | views | `Wing_R`, `LEF_R`, `Flaperon_R` | modelled |
| Fairing over the main wheel bay | belly photographs | `Wheel_Fairing_R` | modelled |
| All-moving tailplane on its booms | views | `Stab_H_R`, `Boom_R` | modelled |
| Two canted fins with rudders | views, `pl_flight_1` | `Stab_V_R`, `Rudder_R`, `Fin_Fillet_R` | modelled |
| Nozzle with 15 petals and saw-tooth edge | `engine_mock`, `pl_flight_1` | `Nozzle_Petal_01`, `Nozzle_Teeth`, `Nozzle_Ring` | modelled |
| Afterburner duct, flame holder, plume | `engine_mock` | `Afterburner_Duct`, `Flame_Holder`, `Afterburner_Flame` | modelled |
| Fan face | assumed size | `Fan` | modelled |
| One-piece canopy with inner bow | photographs | `Canopy`, `Canopy_Frame` | modelled |
| Main undercarriage, doors, wells | `gear_a`, `gear_b`, `pl_rollout_1` | `Gear_Main_R`, `Gear_Door_Main_R`, `Gear_Door_Main_Inner_R`, `Gear_Well_Main_R` | modelled |
| Steered nose undercarriage, doors, well | `gear_c`, `pl_flight_1` | `Gear_Nose`, `Nose_Steer`, `Gear_Door_Nose_R`, `Gear_Well_Nose` | modelled |
| Weapon bays with two doors each | `bays_open` | `Weapon_Bay_R`, `Bay_Door_Inner_R`, `Bay_Door_Outer_R` | modelled |
| Electro-optical window under the nose | `eots` | `EOTS_Window`, `EOTS_Frame` | modelled |
| Infrared camera windows | `nose` | `DAS_Window` | modelled |
| Gun fairing on the left shoulder | views, `pl_rollout_1` | `Gun_Fairing` | modelled |
| Hook housing | belly photographs | `Hook_Housing` | modelled |
| Lights and formation strips | photographs | `Nav_Light_R`, `Formation_Lights` | modelled |
| Panoramic display, coaming, pedestal | `cockpit_sim`, `cockpit_mockup` | `Display_Panorama`, `Coaming`, `Pedestal` | modelled |
| Side stick, throttle, pedals, gear lever | `cockpit_sim` | `Ctl_Stick`, `Ctl_Throttle`, `Ctl_Rudder_Pedals`, `Ctl_Gear` | modelled |
| Ejection seat | photographs | `Seat` | modelled |
| Chequerboards, serial, stencils, edge bands | photographs of 3502 | `Stab_V_R`, `Wing_R`, `Fuselage` | texture-only |
| Panel lines and access covers | views, belly photograph | `Fuselage` | texture-only |
| Radar reflectors | photographs | | omitted(fitted for ferry flights only) |
| Fin art of 3511 | `pl_lask` | | omitted(another aircraft) |
| Weapons in the bays | | | omitted(modelled clean) |
