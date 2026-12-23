# PZL.37B Łoś 72.114 "M" – model pipeline

Builds the model of the twin-engine medium bomber PZL.37B I Łoś, series aircraft 72.114, white letter M, of the
17. Eskadra Bombowa in September 1939. Aircraft id `pzl_los`.

| file | what |
|---|---|
| `public/models/pzl_los/pzl_los.glb` | the visual model: exterior, crew stations, engines, three levels of detail |
| `public/models/pzl_los/pzl_los_colliders.glb` | collision shapes only (`COL_Hull`, boxes, spheres) |
| `docs/prompts/aircraft/pzl_los.md` | the specification: sources, values, open points |
| `docs/renders/pzl_los_*.png` | check renders |

The pipeline stands alone. Every shape, station, texture and instrument was made for it from the references below; the plumbing (mesh
helpers, occlusion baking, export, contract checks) is a copy adapted here and shares no code with another aircraft. An
earlier model of this type in the repository's history was not used.

## Build

Needs Blender 4.5 (its own Python and numpy, no add-ons) and Node 24. No package is installed.

```sh
blender -b --factory-startup -P tools/aircraft/pzl_los/build.py
blender -b tools/aircraft/pzl_los/out/pzl_los.blend -P tools/aircraft/pzl_los/export.py
npm run model:check:pzl_los
blender -b tools/aircraft/pzl_los/out/pzl_los.blend -P tools/aircraft/pzl_los/render.py
```

The same sources give the same bytes: no random seed, date or path goes into the files. `PZL_LOS_VIEWS` (comma list) picks single
views, `PZL_LOS_SAMPLES` their quality, `PZL_LOS_DOCS` another folder for them.

| module | content |
|---|---|
| `plan_data.py` | every measured number: stations, sections, planform, aerofoil, undercarriage, tanks |
| `geom.py` | wing, slats, flaps, tail surfaces, markings, reference points, mass budget, colliders |
| `geom_body.py` | fuselage, glazing, canopy, gun positions, aerials |
| `geom_power.py` | nacelles, cowlings, engines, propellers, undercarriage and its doors |
| `cockpit.py`, `cabin.py` | pilot's position; structure, nose, radio and gunners' stations, bombs, tanks |
| `skin.py`, `textures.py`, `art.py` | paint, panel lines, rivets, wear; dials and placards; national and unit markings |
| `build.py`, `export.py`, `render.py`, `validate.mjs`, `lib/` | assembly, files, pictures, checks, helpers |

## Conventions

- glTF axes: −Z forward, +X right, +Y up, metres. The origin is the centre of mass at 8,865 kg (26.7 % of the mean chord).
- Drawing datum: station s = metres aft of the tip of the nose glazing; height 0 = axis of the rear fuselage and tailplane.
- A moving part is an empty pivot `<Name>` with identity rotation and a child `<Name>_Mesh`; its range is in `extras.control`.
- Instrument parts (`Instr_*`) carry the quantity and the scale they follow in `extras.fsim.cockpit`.
- `extras.lod` 0, 1, 2: show one level only. `extras.hidden`: not shown at first (propeller discs).
- `extras.fsim` on the root node `Aircraft`: masses, inertia, surfaces, hinges, undercarriage, engines, instruments.

## Sources

Full list with addresses and licences: `reference_sources.tsv` (the pictures themselves are not in git). In order of trust:

1. Construction details redrawn in 1986 by co-designer Piotr Kubicki ([airwar.ru](http://www.airwar.ru/other/draw/draw2/p37detail)):
   aerofoil No. 743 and its tunnel polars, tail section with both elevator tabs, wing joint, slat, bomb racks.
2. Figures: [samolotypolskie.pl](http://www.samolotypolskie.pl/samoloty/2308/84/PZL-37-los) (after Glass and Morgała) and
   [infolotnicze.pl](https://www.infolotnicze.pl/2012/08/26/pzl-37b-los/2/), which quotes the *Instrukcja użytkowania samolotu PZL.37*.
3. Wartime photographs: finish, cowlings, gun positions, instrument panel. The engine: PZL Pegaz XX of the
   [Polish Aviation Museum](https://muzeumlotnictwa.pl/en/exhibits/pzl-pegaz-20-2/).
4. The seven plan pages "Konstrukcja i malowanie samolotu" ([airwar.ru](http://www.airwar.ru/other/draw/draw2/pzlp37)): every outline and section,
   scaled to the published length and span (stations × 0.976, widths × 0.9917). Three other plans were cross-checks.
5. Colour profiles, a kit's decal sheet and painting guide: markings and colours only. Replicas and kits: never for shapes.

## Decisions

- **Variant.** 37B I: fifty built, twin fins, Pegaz XX, the aircraft of the bomber brigade in 1939.
- **Markings.** 72.114 "M" after the decal sheet of a 1:72 kit; the style of the scheme after photographs of the brigade's aircraft. No
  photograph of 72.114 itself was found.
- **Wing tips and tail tips.** The thickness runs out as √(1 − u²) over the last part of the span, so the skin closes on a rounded edge with the
  normals and the texture continuous; there is no flat cap.
- **Split flaps.** Only the lower skin moves; the upper skin of the wing stays.
- **Throttles.** They open aft: a Soviet test of a captured aircraft reports levers working the opposite way to usual.
- **Propellers.** Two pitch settings, no governor, so each has a two-position lever.
- **Bombs.** Twenty of 110 kg, lying horizontally: two tiers in each wing root and four in the fuselage. The two optional long-range tanks are
  not fitted.
- **Port and starboard tabs.** The section drawing shows an automatic and a pilot's elevator tab without the side; the pilot's is on the port side here.

## Surface

One texture atlas for the skin with colour, relief (panel lines, rivets), roughness and baked occlusion; a second for dials and placards and one for
the markings. All are drawn by the scripts. Upper surfaces and fuselage sides khaki, lower surfaces light blue-grey with a low line of division;
stains behind the exhausts, worn paint on the walkway and the leading edges. No reference picture goes into the files.

## Open points

| point | what the model does |
|---|---|
| Height | published 5.10 m in flight attitude and 4.25 m parked. The model stands 4.32 m high at rest; 5.10 m cannot be reached with the undercarriage of the plan (4.59 m in level attitude), so that figure probably includes a propeller blade or is an error |
| Wing area | published 53.51 m². The outline of the plan gives 54.6 m² outside the fuselage with the slats shut (+2 %) and 56.8 m² up to the centreline, stated as gross area |
| Photograph of 72.114 | not found; the letter and the number rest on a secondary source |
| Paint colours | matched by eye to colour profiles |
| Aerofoil coordinates | rebuilt from the published thickness, its place and its shares above and below the chord |
| Tail sections, tail settings, wash-out | symmetrical 9 to 10 %; none |
| Travel of elevator and tabs | 25° up, 20° down; ±15°, assumed |
| Undercarriage doors | the rear leaves shut again behind the leg, the front ones stay open: read from photographs, their mechanism not documented |
| Undercarriage retracted | turned 3.7° further than the plan's geometry gives so that the wheels clear the shut doors |
| Places of single levers and switches | the instrument panel follows a photograph; the side panels follow the description only |
| Inner face of the fins | assumed khaki like the outer one |
| Tail skid | the sprung skid is left out of the rigid collision hull, or the hull would carry the tail in its place; its roller stands clear of the ground when parked |
| Boxing over the wing roots inside the cabin | assumed; it hides the wing where it enters the fuselage |
| Mass of each part | estimates that add up to the published empty mass of 4,935 kg; the inertia follows from them |

## Flight model against the published figures

The data are in `src/aircraft/pzl_los/flight.ts` with the source of each value; `src/flight/pzl_los.test.ts` holds the figures.

| figure | published | model | |
|---|---|---|---|
| top speed at 2,625 m | 412 km/h | 412 km/h | drag set from it |
| least speed, slats and flaps 60°, 8,500 kg | 122.5 km/h | 124 km/h | |
| rate of climb at sea level | 4.7 m/s | 5.6 m/s at 80 % throttle, 7.6 m/s at full | the power behind the published figure is not known; 80 % stands for climbing power (assumed) |
| ceiling at 8,580 kg | 5,900 m | above 7,000 m | the published one may be a service ceiling at lower power; not matched |
| ceiling without bombs | 9,250 m | still climbs 1 m/s there | |
| range at 330 km/h | 1,500 km | within 15 % | consumption assumed |
| take-off run | 820 m | 490 m with flaps 25°, 650 m without | technique and surface of the published run not known |
| hands-off speed | 270 to 280 km/h | trimmed at 275 km/h | |

Not published, and assumed: both blade settings (4.0 and 7.0 m geometric pitch), inertia of engines and propellers, reduction
gear, spring and damper of the undercarriage. On one engine the model holds its heading down to some 190 km/h; no measured figure was
found to compare it with. In a sideslip it hardly rolls: the simulator's crossflow round the deep fuselage takes away nearly
all that the dihedral of the low wing gives, more than handbook estimates do.

## Plan coverage

| item on the plan | source | node | status |
|---|---|---|---|
| Fuselage shell, eighteen sections | plan | `Fuselage` | modelled |
| Glazed nose with its frames | plan, photo | `Glazing`, `Glazing_Frames` | modelled |
| Sliding nose window | photo | `Window_Nose` | modelled |
| Pilot's canopy, opening to port | plan, photo | `Canopy` | modelled |
| Dorsal gun behind its glazed shield | photo | `Shield_Dorsal`, `Gun_Dorsal` | modelled |
| Ventral gun position | plan | `Tub_Ventral`, `Gun_Ventral` | modelled |
| Nose gun | photo | `Gun_Nose` | modelled |
| Aerial mast with pitot tube | plan, photo | `Aerial_Mast` | modelled |
| Wing | plan | `Wing_R`, `Wing_L` | modelled |
| Automatic slats in two parts | plan, detail 1986 | `Slat_Inner_R`, `Slat_Outer_R` | modelled |
| Split flaps in two parts | plan, photo | `Flap_Inner_R`, `Flap_Outer_R` | modelled |
| Ailerons | plan | `Aileron_R`, `Aileron_L` | modelled |
| Aileron tab set on the ground | plan | `Aileron_R` | modelled (fixed) |
| Tailplane and elevators | plan | `Stab_H_R`, `Elevator_R` | modelled |
| Elevator tabs, pilot's and automatic | detail 1986 | `Trim_Elevator_L`, `Tab_Elevator_R` | modelled |
| Twin fins and rudders with tabs | plan | `Stab_V_R`, `Rudder_R`, `Trim_Rudder_R` | modelled |
| Tail skid | plan, photo | `Tail_Skid` | modelled |
| Nacelles and cowlings with collector ring | plan, photo | `Nacelle_R`, `Cowl_R`, `Exhaust_R` | modelled |
| Nine-cylinder engines | museum photos | `Engine_R`, `Engine_L` | modelled |
| Propellers | plan, photo | `Prop_1`, `Prop_2` | modelled |
| Oil coolers | plan | `Oil_Cooler_R` | modelled |
| Undercarriage with twin wheels | plan, patent 29090 | `Gear_Main_R`, `Gear_Oleo_Main_R`, `Wheel_Main_R` | modelled |
| Undercarriage doors | plan, photo | `Gear_Door_Front_R_In`, `Gear_Door_Rear_R_In` | modelled |
| Bomb cells of the wing with doors | plan, detail 1986 | `Bombs_Wing_R`, `Bomb_Racks_Wing_R`, `Bomb_Door_R_0a` | modelled |
| Fuselage bomb bay | plan | `Bombs_Fuselage` | modelled |
| Fuel tanks | description | `Fuel_Tank_Front`, `Fuel_Tank_Wing_R`, `Fuel_Tank_Nacelle_R` | modelled |
| Pilot's position with instrument panel | photo | `Instrument_Panel`, `Throttle_Quadrant`, `Seat_Pilot` | modelled |
| Commander's station with sight | photo, cutaway | `Seat_Commander`, `Bombsight` | modelled |
| Radio station | cutaway | `Radio_Set`, `Seat_Radio` | modelled |
| Rivet and panel lines | plan | `Wing_R`, `Fuselage` | texture-only |
| Two long-range tanks in the bomb bay | description | – | omitted(optional fit in place of the bombs) |
| Two 300 kg bombs | description | – | omitted(alternative load of the fuselage bay) |
| Letters under the wing | profile | – | omitted(carried in peacetime only) |
