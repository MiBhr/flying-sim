# mig29: MiG-29 9-12A model pipeline

Independent Blender pipeline for the MiG-29 of the Polish Air Force (NATO "Fulcrum-A", two Klimov
RD-33). It shares no code with any other aircraft in this repository: `lib/` holds this pipeline's
own copies of the mesh and texture helpers.

**Aircraft shown:** single-seat 4103 of 41 Eskadra Lotnictwa Taktycznego, 22 Baza Lotnictwa
Taktycznego, Malbork, in the two-grey scheme of about 2008. It is a 9-12A, first of the East German
air force, then of the Luftwaffe as a MiG-29G, handed over to Poland in 2003 and 2004 with the others.
Chosen because it is a Malbork aircraft and has the best set of free photographs.

Spec: `docs/prompts/aircraft/mig29.md`. Reference images: `reference/` (not in git; sources and
licences in `reference_sources.tsv`).

## Build

```bash
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup -P tools/aircraft/mig29/build.py
/Applications/Blender.app/Contents/MacOS/Blender -b tools/aircraft/mig29/out/mig29.blend -P tools/aircraft/mig29/export.py
npm run model:check:mig29
```

Two builds of the same sources give the same bytes. Review renders (`MIG29_VIEWS=nose,tail` limits the
views, `MIG29_RENDER_FAST=1` draws a shape check in seconds instead of the full EEVEE picture):

```bash
/Applications/Blender.app/Contents/MacOS/Blender -b tools/aircraft/mig29/out/mig29.blend -P tools/aircraft/mig29/render.py
```

| File | Role |
| --- | --- |
| `plan_data.py` | outlines and stations read from the drawings |
| `sections.py` | the 26 fuselage sections and the loft between them |
| `geom.py` | airframe, intakes, nozzles, undercarriage with doors and wells, points, mass budget, colliders |
| `cockpit.py` | tub, panels, dials with their needles, head-up display, seat, controls |
| `textures.py` | the paint maps (top, bottom, sides, fins) and the cockpit atlas |
| `lib/relief.py` | relief, roughness and wear of the paint maps (see "Surface") |
| `lib/occlusion.py` | ambient occlusion of every vertex |
| `build.py` | materials, node contract, LODs, `extras.fsim`, checks, `.blend` |
| `export.py` | glTF export of the two files to `public/models/mig29/` |
| `render.py` | review renders to `docs/renders/mig29_*.png` |
| `validate.mjs` | contract and plan checks of the shipped files |

## Frame and calibration

Authoring frame: +X right, +Y forward, +Z up, metres. Datum: station s = 0 at the tip of the radome,
z = 0 on the fuselage axis of the drawings; a station s is y = -s. `build.py` moves the origin to the
centre of mass; the glTF has nose -Z, up +Y.

- Side view and sections (`plan_sections.png`): 322 px/m along, 323.3 px/m across; planform
  (`plan_top.png`): 321.4 and 327.6 px/m.
- Cross-check of the two sets of drawings against the textbook: length with the pitot boom 17.33 m
  (17.32), wheelbase 3.61 to 3.645 m (3.645).
- The model: length 17.31 m (17.32), span 11.359 m (11.36), gross wing area 38.06 m² (38.056), height
  on the wheels 4.74 m (4.73), reference chord 3.768 m (3.768).

## Numbers and sources

"Book" is the textbook «Практическая аэродинамика самолёта МиГ-29» (practical aerodynamics of the
MiG-29, Soviet Air Force), scan at <http://www.airwar.ru/other/bibl/mig29aerodin.html>; pages 56 to 59 are
missing from it.

| Quantity | Value | Source |
| --- | --- | --- |
| Length, span, height; wheelbase, track | 17.32, 11.36, 4.73; 3.645, 3.10 m | book, p. 9 to 11 |
| Wing, root extension | 38.056 m², 42°, −3°; 4.71 m², 73.5° | book, p. 10 |
| Tailplane | 7.05 m², span 7.78 m, 50°, −3.5°, hinge axis swept 45° | book, p. 10 |
| Fins | 10.1 m² together, 47.5°, canted 6° | book, p. 11, 19 |
| Travels: tailplane, ailerons, flaps, leading edge, rudders, airbrakes | +15/−35°, ±20° about 5° up, 25°, 20°, ±25°, 56°/60° | book, p. 10, 11, 16 |
| Empty, clean take-off, maximum mass | 10 900, 14 375, 18 480 kg | book, p. 11, 12, 295 |
| Internal fuel | 3300 kg (4300 l) | book, p. 12 |
| Engine thrust, bench | 81.4 kN with afterburner, 49.4 kN dry | <http://www.airwar.ru/enc/fighter/mig29.html> |
| Specific consumption | 75 dry, 188 kg/(kN·h) with afterburner | <https://en.wikipedia.org/wiki/Klimov_RD-33> |
| Centre of mass | 27.5 % of the mean chord | book, p. 148 |
| Tyres | main 840×290, nose 570×140 twin | second plan |
| Brake parachute | 17 m² | book |
| Fuselage shape | 26 sections with their stations | `plan_sections.png` |
| Identity of 4103 | 9-12A, ex-Luftwaffe | <https://pl.wikipedia.org/wiki/MiG-29>, photographs |

The flight data (`src/aircraft/mig29/flight.ts`) names the source of each of its numbers itself.

## Colours and markings

Sampled on the photographs of 4103 and evened out; no paint codes were found.

- Dark blue-grey nose, spine and patches; light grey root extensions, wings, nacelles, fins and undersides.
- Red number 4103 edged in white on both nacelles behind the intake lip.
- White and red chequerboards with borders of the opposite colours on the outer faces of the fins and
  under the wings.
- Blue badge of 41 ELT below the windscreen, black anti-glare panel, green wheel hubs, bare dark metal round
  the nozzles.
- Upper wing and undersides: no photograph of 4103 from straight above or below. The patches there continue
  the oblique views; the wing chequerboards follow sister aircraft.

## Deviations and open points

- Aerofoil: name and ordinates not found. Thickness (5.6 % root, 5 % tip) and drooped nose are read from
  the drawn sections, the form between is assumed.
- Louvres open 38°: read on photographs, about ±5°.
- Undercarriage: one rotation per leg from the drawn extended to the drawn stowed position; the real main
  wheel also twists. Strut travel 0.3 m is assumed; the bays and ducts are drawn by position only.
- The split of the empty mass is assumed; total, engines, fuel and centre of mass are published.
- Cockpit: the panel follows photographs of Polish and German 9-12A; the fit of 4103 itself may differ.
  Dials read knots and feet, as on the photograph of the Polish panel. Switch legends are typical.
- Live pictures on the head-up and head-down displays (`src/aircraft/mig29/displays.ts`): the only
  photograph of the Polish display shows it switched off, so symbols and units are assumed.
- Turbine gas temperature on its dials (420 to 780 °C) is assumed.
- Stores: none. 4103 carries its six underwing launch rails, empty, as photographed.
- The airbrakes have 0.61 m² each on the model, 0.75 and 0.55 m² in the book.

## Surface

Every joint, access cover and louvre that `textures.py` draws on a paint map is cut into a depth map as
well; `lib/relief.py` turns that into `Tex_Paint_*_Normal` (half the size of the paint map) and
`Tex_Paint_*_ORM` (G roughness, B metalness, R unused; a quarter of the size), on the same UVs.

| what | value | source |
|---|---|---|
| place of joints, covers and louvres | as on the paint maps | drawings, photographs |
| depth of a joint / a louvre | 1.2 mm / 6 mm | assumed; joints are drawn wider than real ones |
| unevenness of the skin | 0.8 mm over about 0.45 m | assumed |
| dirt | reaches 30 mm beside the joints, streaks of 0.45 m behind them | assumed |

Ambient occlusion: 64 rays a vertex, reach 1.5 m, with the controls at rest, in `COLOR_0`
(`extras.color0 = "occlusion"` on every material: the application takes it off the light of the sky and the
ground only, a plain viewer multiplies the colour by it). Glass, symbols and flames shade nothing.

Textures 127.3 MB decoded with mipmaps (limit 128 MB), visual file 14.1 MB.

## Mass budget

Empty 10 900 kg: engines with gearbox and accessories 2 × 1240, fuselage structure 3050, wing with flaps
1180, tailplane 330, fins 2 × 190, main undercarriage 620, nose undercarriage 190, canopy, seat and cockpit
480, radar and sight 640, gun with 150 rounds 230, systems 1320. Reference 14 375 kg adds the pilot (100),
oil, oxygen and residual fuel (75) and full internal fuel (3300). Inertia comes from the part boxes; the
budget is in `extras.fsim.mass`.

## Plan coverage

| Item | Source | Node | Status |
| --- | --- | --- | --- |
| Fuselage with root extensions and spine | 26 sections, side views | `Fuselage` | modelled |
| Engine nacelles | sections, front and rear views | `Nacelle_L`, `Nacelle_R` | modelled |
| Raked intakes with gap and ducts to the fan | sections, book p. 36 to 39 | `Intake_Diverter_L`, `Intake_Duct_L`, `Intake_Duct_R` | modelled |
| Intake doors against stones | book p. 15, photographs | `Intake_Door_L`, `Intake_Door_R` | modelled |
| Louvres on the root extensions, five a side | plan, photographs | `Louvre_L_1`, `Louvre_L_5`, `Louvre_R_1`, `Louvre_R_5` | modelled |
| Wing | plan, book p. 10 | `Wing_L`, `Wing_R` | modelled |
| Leading-edge flaps, two a side | plan, book p. 10 | `LEF_Inner_L`, `LEF_Outer_L` | modelled |
| Flaps and ailerons | plan, book p. 10 | `Flap_L`, `Aileron_L` | modelled |
| All-moving tailplane with anhedral | plan, book p. 10 | `Stab_H_L`, `Stab_Pivot_L` | modelled |
| Canted fins with rudders and strakes | plan, book p. 11 | `Stab_V_L`, `Rudder_L` | modelled |
| Aerial fairings of the fins | plan, photographs | `Fin_Pods_L`, `Fin_Aerials` | modelled |
| Flare dispensers | sections, photographs | `Flare_Dispenser_L`, `Flare_Dispenser_R` | modelled |
| Tail beam with airbrakes above and below | plan, book p. 11 | `Tail_Beam`, `Airbrake_Upper`, `Airbrake_Lower` | modelled |
| Brake parachute and its housing | `chute_open`, `pl4103_chute`, book | `Chute_Housing`, `Brake_Chute` | modelled |
| Variable nozzles, 18 petals each | `nozzles`, plan | `Nozzle_Skirt_L`, `Nozzle_Petal_L_01`, `Nozzle_Petal_R_18` | modelled |
| Afterburner duct, flame holder, plume | `nozzles` | `Afterburner_Duct_L`, `Flame_Holder_L`, `Afterburner_Flame_L` | modelled |
| Fan faces | cutaway | `Fan_1`, `Fan_2` | modelled |
| Windscreen and canopy | side view, `canopy_inside` | `Windscreen`, `Canopy`, `Canopy_Frame` | modelled |
| Infrared search sensor | plan, photographs | `IRST` | modelled |
| Gun | plan | `Gun_GSh301` | modelled |
| Pitot boom and air data probes | plan, photographs | `Pitot_Boom`, `Air_Data_Probes` | modelled |
| Main undercarriage, doors, wells | plan, photographs | `Gear_Main_L`, `Gear_Door_Main_L`, `Gear_Door_Wheel_L`, `Gear_Well_Main_L` | modelled |
| Steered twin-wheel nose undercarriage, brace, doors, well | plan, `front_gear` | `Gear_Nose`, `Nose_Steer`, `Gear_Brace_Nose`, `Gear_Door_Nose_L`, `Gear_Well_Nose` | modelled |
| Launch rails, three a side | `pl4103_*` | `Pylon_1_L`, `Pylon_2_L`, `Pylon_3_L` | modelled |
| Aerials, lights, static dischargers | plan, photographs | `Aerial_Upper`, `Aerials_Lower`, `Nav_Light_L`, `Beacon`, `Tail_Light`, `Static_Dischargers_L` | modelled |
| Cockpit with round dials | cockpit photographs | `Cockpit_Tub`, `Instr_ASI_Needle`, `Instr_ADI_Drum`, `Ctl_Stick`, `Ctl_Throttle_L` | modelled |
| Head-up and head-down displays | `hud_pl`, `cockpit_pl` | `HUD_Unit`, `HUD_Combiner`, `Display_HUD`, `Display_HDD` | modelled |
| Ejection seat K-36DM | `seat_*` | `Seat_K36DM` | modelled |
| Camouflage, chequerboards, number, badge | `pl4103_*` | `Fuselage`, `Wing_L`, `Stab_V_L`, `Nacelle_L` | texture-only |
| Panel lines and access covers | drawings | `Fuselage` | texture-only |
| Missiles, drop tanks | book p. 12 | | omitted(modelled clean) |
| Twist of the main wheel while retracting | no drawing found | | omitted(one rotation instead) |
