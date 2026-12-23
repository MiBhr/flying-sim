# Aircraft spec: PZL.37B Łoś 72.114 "M", 17. Eskadra Bombowa, September 1939

Spec for `docs/prompts/aircraft-model-prompt.md` (the generic task). Aircraft id: `pzl_los`.
References: `tools/aircraft/pzl_los/reference/` (not in git); file, origin, source and licence of each in
`tools/aircraft/pzl_los/reference_sources.tsv`.

This spec was written from zero in December 2026. It does not use the earlier Łoś of this repository.

Every value is marked **pub** (published figure, source named), **plan** (measured on the drawings), **photo** (read on
a photograph), **derive** (computed from the above) or **assumed**.

## Variant and airframe

| | |
|---|---|
| type | **PZL.37B I Łoś**, series aircraft with twin fins and PZL Pegaz XX engines |
| why this variant | the main series: 50 built, and the squadrons of the bomber brigade flew it in September 1939. The PZL.37A had one fin and the weaker Pegaz XII; of the 37B II (Pegaz XIX, which differs in its reduction gear) only 16 of 44 were finished (samolotypolskie.pl) |
| unit | 17. Eskadra Bombowa (until mobilisation 217.), XV Dywizjon Bombowy, Brygada Bombowa, September 1939 |
| airframe | **72.114**, white letter **M** |

The scheme, the low demarcation line, the squares on the fins and the absence of a squadron emblem are read on photographs of
Polish aircraft of the bomber brigade: `photo_217_squadron.jpeg`, `photo_210_squadron.jpeg`, `photo_airfield.jpeg` and
`photo_commons_1st_regiment_lineup.jpg`. The pair "72.114 / M" itself comes from the decal sheet and painting guide of the IBG 72514
kit (`kit_ibg72514_*.jpg`), a **secondary** source: no photograph of 72.114 was found (see "Open points").

Two candidates were rejected. The "3" with an emblem in `photo_airwar_lineup_nose_left.jpg` belongs to a PZL.23 Karaś standing
behind the Łoś; the "10" of the airwar.ru photographs is a captured machine with a Soviet star on the fin.

## Sources and how far to trust them

| reference | what it is | trust |
|---|---|---|
| `detail_kubicki_1986_*.png` ([airwar.ru](http://www.airwar.ru/other/draw/draw2/p37detail)) | construction details redrawn in 1986 by co-designer Piotr Kubicki: aerofoil No. 743 with its tunnel polars for split flaps 0 to 60°, tail section with the two elevator tabs, wing joint, outer wing section with slat and corrugated box, bomb racks | first |
| `plan_book_*.png` ([airwar.ru](http://www.airwar.ru/other/draw/draw2/pzlp37)) | pages of a book, "Konstrukcja i malowanie samolotu": all views of the 37B with rivets, sections, nacelle, structure | first for every shape; scaled to the published length and span |
| `plan_modelist_konstruktor_*.png` ([airwar.ru](http://www.airwar.ru/other/draw/pzl37.html)), `plan_samoloty_wrzesnia_1939_*.png` ([airwar.ru](http://www.airwar.ru/other/draw/draw2/pzl37sw)), `three_view_pzl37b_modelarz_1958_mroczek.jpg`, `plan_airwar_37*.gif` | further plans | cross-check only |
| `cutaway_37a_chmielewska.gif` | cutaway of the 37A with 54 items | equipment and its places |
| `photo_airwar_cockpit_panel.jpg` | the pilot's instrument panel | first for the panel |
| `photo_*.jpg/jpeg/png` | wartime photographs (Polish, captured, Romanian) | first for equipment, cowlings, finish |
| `museum_mlp_pegasus_xx_*.jpg` | Pegaz XX in the Polish Aviation Museum ([exhibit](https://muzeumlotnictwa.pl/en/exhibits/pzl-pegaz-20-2/)) | engine shape, bore, power, mass |
| [samolotypolskie.pl](http://www.samolotypolskie.pl/samoloty/2308/84/PZL-37-los) (after Glass and Morgała) | technical description, data table | first for figures |
| [infolotnicze.pl](https://www.infolotnicze.pl/2012/08/26/pzl-37b-los/2/) | quotes the *Instrukcja użytkowania samolotu PZL.37* | first for limits, fields of fire, flap settings |
| [polot.net](https://polot.net/en/pzl-37-los-design-1936-7377), `polot_data_table_tt.png` | description, table of variants | second |
| [Wikipedia PL](https://pl.wikipedia.org/wiki/PZL.37_%C5%81o%C5%9B), [airwar.ru](http://www.airwar.ru/enc/bww2/pzl37.html) | summaries; Soviet test of a captured aircraft | second |
| `replica_*.jpg`, `kit_*.jpg`, `profile_*.jpg` | replica, kit, colour profiles | never for shapes; colours and markings only as secondary evidence |

Source priority: Kubicki's details, the *Instrukcja* as quoted, Glass/Morgała figures, photographs, book plan, other plans.
Closest existing pipeline: the plumbing (build, export, validate, mesh helpers) is a deliberate copy of `b25`; every shape,
texture, instrument and number is new.

## Values

| field | value |
|---|---|
| class label | twin-engine medium bomber, low-wing monoplane, twin fins, retractable twin-wheel undercarriage, tail skid |
| length, span (m) | 12.92 / 17.93 (**pub**) |
| height (m) | 5.10 in flight attitude, 4.25 parked (**pub**) |
| scale of the book plan | it draws 13.24 m × 18.08 m: stations × 0.976, widths and heights × 0.9917 (**derive**) |
| wing area | 53.51 m² (**pub**). The outline of the plan gives that area **outside the fuselage**; up to the centreline it is about 57 m² (**plan**), which the model states as gross area |
| wing | rectangular nose of the centre section out to x = 2.48 m, straight taper to a rounded tip; joint of the outer panel at x = 3.07 m; dihedral 0° inside it, about 1.4° outside; incidence about 2.0° (**plan**); no wash-out found |
| aerofoil | No. 743, "JD-12/P.37", numbered IAW-743 by the Aerodynamic Institute in Warsaw: greatest thickness 14 % at 40 % of the chord, 9.5 % above and 4.7 % below the chord line; 13 % at the tip (**pub** Kubicki, **plan**) |
| tunnel polars | Re about 3·10⁵, aspect ratio 5, split flap 0/15/30/45/60°: greatest Cz 1.08 / 1.43 / 1.77 / 1.92 / 1.87; least Cx about 0.0095; nose-down moment 0.055 at Cz = 0 (**pub** Kubicki) |
| high lift | automatic slats in two parts on each outer wing, x = 3.64 to 5.59 and 5.82 to 7.97 m; split flaps in two parts a side from the fuselage to x = 5.73 m, settings 25, 45, 60° (**pub** infolotnicze, **plan**) |
| ailerons | x = 5.73 to 8.38 m, 28° up, 14° down (**pub**), a tab set on the ground |
| tailplane | half span 2.97 m, on the fuselage axis; two elevator tabs, one automatic and one trimmed by the pilot (**pub** Kubicki); here the pilot's is on the port elevator, the automatic one on the starboard (**assumed**) |
| fins and rudders | two at x = ±2.52 m, about 1.87 m high; rudder travel about 20° (**pub**), one tab each |
| elevator travel | ± 25° / 20° **assumed** |
| fuselage | semi-monocoque, nearly elliptical, 1.16 m wide, 2.08 m deep at the pilot (**plan**, eighteen stations) |
| masses (kg) | empty 4 935, normal 8 865, greatest 9 120, landing 8 500 (**pub**); fuel 945, oil up to 185 |
| engines | 2 × PZL Pegaz XX (licence Bristol Pegasus XX), nine-cylinder single-row radial, one-speed supercharger: take-off and greatest 663 to 692 kW (900 to 940 KM) at 2 600 rpm, nominal 597 to 626 kW (810 to 850 KM) at 2 250 rpm at 2 600 m, 28.7 l, 456 to 467 kg, 1.404 m across (**pub**); electric inertia starter |
| propellers | three-blade PZL-Hamilton (de Havilland licence), diameter 3.50 m, **two-position** pitch, both clockwise from the pilot (**pub**); axis at x = ±2.48 m, 0.45 m below the fuselage axis (**plan**) |
| undercarriage | main legs with **twin wheels** side by side (Polish patent 29090, Piotr Kubicki), retracting aft into the nacelles; tyres 775 × 240, track 4.98 m, brakes; fixed castering **tail skid** (**pub**, **plan**) |
| fuel | tanks 532 l under the pilot's floor, 2 × 238 l in the wing roots, 2 × 119 l in the nacelles = 1 246 l; two optional 369 l tanks in the bomb bay for long flights, not fitted here (**pub**) |
| crew | four: bombardier/nose gunner, pilot, radio operator/dorsal gunner, ventral gunner; the commander's place is the nose or the seat behind the pilot |
| armament | three PWU wz. 37 (7.92 mm): nose, dorsal behind a shield, ventral tub. Fields of fire: nose 25° up and sideways, 45° down; dorsal 60° up, 10° down, 85° sideways; ventral 60° down and sideways (**pub** infolotnicze) |
| bombs | 20 × 110 kg: two tiers of four cells in each wing root (16) and four in the fuselage bay; two 300 kg bombs could hang in the fuselage only (**pub**, **plan**). They lie **horizontally** |
| other | radio N1L/L, flare chamber in the right wing tip, parachute flares in the nacelle tails, landing light in the nose, pitot on the aerial mast (**pub**, **plan**) |

Datum: station s = metres aft of the tip of the nose glazing; z = 0 on the axis of the rear fuselage and tailplane.

## Performance the flight model is held to

| quantity | value | source |
|---|---|---|
| top speed | 412 km/h at 2 625 m | samolotypolskie.pl, infolotnicze.pl |
| rate of climb | 4.7 m/s at sea level | infolotnicze.pl |
| ceiling | 5 900 m at 8 580 kg; 9 250 m after the bombs are gone | infolotnicze.pl |
| least speed | 120 to 125 km/h with slats and flaps out | infolotnicze.pl |
| cruise | 320 to 360 km/h | infolotnicze.pl |
| take-off run | up to 820 m loaded; polot.net prints 300 to 450 m without giving the mass | infolotnicze.pl, polot.net |
| landing run | 340 to 420 m | infolotnicze.pl |
| range | 1 500 km with full bombs, 2 600 km with the extra tanks | samolotypolskie.pl |
| limits | dive 520 km/h | infolotnicze.pl |
| stability | flies hands off at 270 to 280 km/h | Soviet test of a captured 37A, airwar.ru |

The least speed of 120 to 125 km/h needs a lift coefficient of about 2.2 on the gross area at 8 500 kg. The tunnel gives 1.92 for flaps alone at
model scale; slats and the full-size Reynolds number are the plausible difference. The model's stall comes from its lift curves, no speed is a threshold.

## Structure notes that the node tree must follow

- Pivots: `Aileron_*`, `Flap_Inner_*`, `Flap_Outer_*` (split flaps: the upper skin of the wing stays), `Slat_Inner_*`, `Slat_Outer_*`,
  `Elevator_*`, `Trim_Elevator_L` (pilot), `Tab_Elevator_R` (automatic), `Rudder_*`, `Trim_Rudder_*`.
- `Gear_Main_*`, `Gear_Oleo_Main_*`, `Wheel_Main_*` (both wheels of a leg on one axle), `Tail_Skid`; doors `Gear_Door_Leg_*`,
  `Gear_Door_Front_*_In/Out` that stay open and `Gear_Door_Rear_*_In/Out` that shut again behind the leg (**assumed** from the plan and photographs).
- `Bomb_Door_*` for the wing cells and the fuselage bay, `Bombs_Wing_*`, `Bombs_Fuselage`.
- `Prop_1` left, `Prop_2` right; `Gun_Nose`, `Gun_Dorsal`, `Gun_Ventral`; `Canopy`, `Shield_Dorsal`, `Window_Nose`; the ventral position is the open tub `Tub_Ventral`.
- `Instr_*`, `Ctl_*`, `Sw_*` carry their scales, ranges or positions in `extras`.

## Livery

Upper surfaces, fuselage sides down to a low line and outer fin faces khaki (Polish "khaki"), undersides and inner parts of the undercarriage light
blue-grey. Red and white squares with the counterchanged border: large under both wings, smaller and **asymmetrical** above them (**plan**), and on the
outer faces of the rudders. Black serial 72.114 on the rear fuselage, white M ahead of it; "ŁOŚ" with the PZL badge on the outer fin faces
(**photo**, kit sheet). Propellers: bare metal in front, black behind.

All of it is drawn by the pipeline; no reference picture goes into the shipped model.

## Start

On the ground at Jelenia Góra (EPJG), end of grass runway 29, as before.

## Open points / missing data

| missing | default used |
|---|---|
| Photograph of 72.114 itself, and whether "M" and "72.114" belong together | IBG 72514 decal sheet |
| Code letters under the wing (carried in peacetime) | left out |
| Exact paint colours | khaki and light blue-grey chosen by eye from the colour profiles |
| Fuselage and wing drawings with the manufacturer's stations | book plan, scaled to the published length and span |
| Coordinates of aerofoil No. 743 | curve with the published thickness, place of it and share above and below the chord |
| Wash-out, tail settings and aerofoils | none; symmetrical section of 9 to 10 % |
| Travel of elevator and tabs | 25° up / 20° down; ±15° **assumed** |
| Reduction gear of the Pegaz XX | 0.5 (the Pegasus was built with 0.5 and 0.666) |
| Blade angles of the two-position propeller | fine and coarse pitch chosen so that the engine turns 2 600 rpm at the take-off and 2 250 to 2 600 rpm at top speed: geometric pitch 4.0 m and 7.0 m |
| Supercharger pressures, fuel consumption map | Pegasus figures of the class; consumption 0.30 to 0.36 kg/kWh, checked against the 1 500 km |
| Speeds and masses behind "take-off run up to 820 m" | taken for 8 865 kg on grass with an estimated tolerance |
| Oleo strokes and damping | 0.25 m main **assumed** |
| Exact path of the undercarriage doors | front leaves open with the leg down, rear leaves shut again |
| Places of single levers and switches outside the panel photograph | described arrangement, **assumed** in detail |
| Moments of inertia | from the mass budget |
| Limit load factor | 3.5 **assumed** for the class; the published figure was not found |
| Speeds for engine failure (Vmc) | result of the model, not checked against a source |
