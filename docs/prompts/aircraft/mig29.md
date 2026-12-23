# Aircraft spec: MiG-29 (9-12A, "MiG-29G"), Polish Air Force 4103, 41 ELT, Malbork

Spec for `docs/prompts/aircraft-model-prompt.md` (the generic task). Aircraft id: `mig29`.
References: `tools/aircraft/mig29/reference/` (not in git; sources and licences in
`tools/aircraft/mig29/reference_sources.tsv`).

Every value is marked **plan** (read from the drawings), **book** (printed in the aerodynamics
textbook, below), **web** (with the source), **photo** (read on photographs), **derive** (computed from
the above) or **assumed**.

## Variant

Single-seat **MiG-29 izdeliye 9-12A**, NATO "Fulcrum-A", airframe **4103**. It is one of the 22 aircraft
Poland took over from the Luftwaffe in 2003 and 2004 (hence "MiG-29G": a 9-12A of the former East German air
force with Western radio, navigation and lights), and flew with 41 ELT of 22 BLT at Malbork
([pl.wikipedia: MiG-29](https://pl.wikipedia.org/wiki/MiG-29),
[polot.net, 41 ELT](https://polot.net/en/41-tactical-aviation-squadron-in-malbork-2000-2010-100)). Chosen because the
photographs show this one airframe from every side in the standard two-grey scheme. The commemorative
Kościuszko Squadron and 303 Squadron fins belong mostly to aircraft of Mińsk Mazowiecki and are not used.
Not modelled: the two-seat MiG-29UB (9-51), and the later Polish avionics upgrade except where the
cockpit photograph shows it.

## Values

| field | value |
|---|---|
| id | `mig29` |
| class label | twin-engine supersonic fighter, blended wing and body, twin fins, retractable tricycle gear |
| length, span, height (m) | 17.32 with the pitot boom, 14.875 fuselage / 11.36 / 4.73 (**book** p. 9 to 11) |
| wing | 38.056 m², MAC 3.768 m, aspect ratio 3.39, taper 4.15, leading edge 42°, dihedral −3° (**book** p. 10); root extension 4.71 m², 73.5°; section 5.6 % at the root, 5 % at the tip with a drooped nose (**plan** sections) |
| tailplane | all-moving, 7.05 m², span 7.78 m, leading edge 50°, dihedral −3.5°, hinge axis swept 45° (**book** p. 10) |
| fins | two, 10.1 m² together, leading edge 47.5°, canted 6° outwards, rudders 1.25 m² (**book** p. 11, 19) |
| masses (kg) | empty 10 900, take-off clean 14 375, maximum 18 480; internal fuel 3300; design landing mass 12 900 (**book** p. 11, 12, 295) |
| engines | 2 × RD-33, each 81.4 kN (8300 kgf) with full afterburner, 49.4 kN (5040 kgf) dry on the bench (**web**: airwar.ru); installed thrust of the pair over Mach and height (**book** p. 150, 151) |
| intakes | raked lips below the root extension, 70 mm gap; doors closed on the ground, five louvres on top of each root extension feed the engines below 200 km/h (**book** p. 15, 36 to 39; **photo**) |
| controls | tailplane +15/−35° across its axis (× 0.72 along the stream), ±5° differentially; ailerons ±20° about 5° up; flaps 25°; leading-edge flaps 20°, automatic; rudders ±25°; airbrakes above and below the tail beam 0.75 and 0.55 m², 56° and 60° (**book** p. 10, 11, 16) |
| landing gear | wheelbase 3.645, track 3.10 m (**book** p. 9); twin nose wheels 570×140, main wheels 840×290 (**plan**); nose wheels ±8° for take-off and landing, ±31° taxiing (**book**) |
| brake parachute | cruciform, 17 m², opened below 310 km/h, a weak link parts at 320 km/h (**book**); in the flight model the link parts by its load, the pull at 320 km/h at sea level |
| limits | angle of attack 26° (15° above Mach 0.85), +9/−2.5 (+7/−1.5) at up to 14 200 kg, ultimate 1.5 ×, 1500 km/h indicated, Mach 2.35, gear and flaps 700 km/h (**book** p. 148) |
| cockpit | single seat, K-36DM, centre stick, round dials, ILS-31 head-up display, SPO-15 warning display (**photo**) |
| stores | none; six empty underwing launch rails, three a side, as on the photographs of 4103 (**photo**) |

The flight control system is **not** fly-by-wire: hydraulic boosters driven by rods, a gearing that varies
with airspeed (ARU-29-2), an autopilot with dampers (SAU-451) and a stick-pushing angle-of-attack limiter
(SOS-3) (**book** p. 97 to 135).

## Structure notes that the node tree must follow

- `Fan_1`/`Fan_2` (left, right) turn about Z; `Nozzle_Petal_L_01`… open together; `Afterburner_Flame_L`/`_R` are hidden until lit.
- `Intake_Door_L`/`_R` closes the intake; `Louvre_L_1`…`_5`, `Louvre_R_1`…`_5` open above it.
- `Aileron_*`, `Flap_*`, `LEF_*`, `Stab_H_*`, `Rudder_*`, `Airbrake_Upper`, `Airbrake_Lower` are pivots.
- `Brake_Chute` is hidden until streamed.
- `Pylon_1`…`_3_L`/`_R` are the empty launch rails.
- `Gear_Door_Main_*` and `Gear_Door_Wheel_*` cover each main leg, `Gear_Door_Nose_*` the nose leg, whose `Gear_Brace_Nose` folds with its doors.
- `Instr_*` needles turn about their local Z; `Display_HUD` is a plain quad the application draws on.

## Livery

Two greys (**photo**, `pl4103_*`): dark blue-grey nose, spine and patches; light grey root extensions, wings and
nacelles; light fins with dark patches; light undersides. Red number 4103 with white edges on both nacelles behind the
intake lip; chequerboards with borders on the outer faces of the fins and on the wings; blue badge of 41 ELT below the
windscreen; black anti-glare panel; green wheel hubs; bare dark metal round the nozzles.

## Reference map

| file | shows | trust |
|---|---|---|
| `plan_912a_*` | 9-12A c/n 2960526377: four views | outlines, details; checks the second plan |
| `plan_sections.png` | side views, 26 fuselage sections with their stations | **main source of the shape** |
| `plan_top.png`, `plan_top_details.png`, `plan_front_rear.png` | planform, front, rear, undercarriage | outlines |
| `plan_cutaway.png` | inner layout | positions only |
| `pl4103_*` | the modelled airframe | colours, markings |
| `pl4120_*`, `pl4121_*`, `pl4122_*`, `underside`, `front_gear`, `nozzles`, `chute_open` | other Polish aircraft | details, undersides |
| `cockpit_pl`, `hud_pl`, `seat_*` | Polish cockpit | layout, colours |
| `cockpit_overall`, `cockpit_center_low`, `cockpit_stick`, `cockpit_left`, `canopy_inside` | German 9-12A cockpit before the hand-over | dial faces, scales |
| `cockpit_m29` | MiG-29M | **another version: not used** |

## Sources

- **book**: "Практическая аэродинамика самолёта МиГ-29", copy at <http://www.airwar.ru/other/bibl/mig29aerodin.html>
  (pages 56 to 59 are missing from the scan); flight manual and technical description at
  <http://www.airwar.ru/other/bibl/mig29tp.html> and <http://www.airwar.ru/other/bibl/mig29um.html>.
- Drawings: <http://www.airwar.ru/other/draw/mig29.html>, <http://www.airwar.ru/other/draw/mig29-2.html>.
- Type data: <http://www.airwar.ru/enc/fighter/mig29.html>.
- Photographs: Wikimedia Commons, one address and licence per file in `reference_sources.tsv`.

## Source priority

Printed values of the book; the drawings for shape (the two sets agree: length 17.33 m against 17.32, wheelbase 3.61
to 3.645 m, wing outline within centimetres); photographs of 4103, which win on colour and markings.

## Closest existing aircraft to start a deliberate copy from

`fa50`, for the generic skeleton of the pipeline only (own copies, no shared code).

## Open points / missing data

Each item names what would settle it and the default in use.

1. **Airfoil name and ordinates**: none found. Default: thickness and nose droop read from the drawn sections, 6-series-like form.
2. **Mass split, inertia**: only the total, fuel and centre of gravity (27.5 % MAC) are printed. Default: assumed split, equipment placed so that the centre of gravity matches.
3. **Main gear kinematics** (twist of the wheel while retracting): needs a gear drawing. Default: one rotation from the drawn extended to the drawn stowed position.
4. **Undercarriage strut data** (travel, spring, damping, strength): needs the technical description's volume on the undercarriage. Default: derived from the printed ground angles, landing masses and the 1.5 factor.
5. **Gains of the damper, ARU-29-2 and SOS-3**: only ranges, rates and limits are printed. Default: gains tuned to the printed response limits.
6. **Dry thrust above Mach 1 and thrust between the printed heights**: interpolated.
7. **Paint colour codes** of the Polish aircraft: not found. Default: sampled on the photographs.
8. **Upper wing and underside of 4103**: no photograph from straight above or below. Default: the pattern of the oblique views continued; wing chequerboards as on sister aircraft.
9. **Inside of the intake ducts and wheel bays**: drawn by position only.
10. **Panel fit of 4103 itself**: the photographs show other aircraft of the type. Default: the standard 9-12A dials.
11. **Drag of the brake parachute**: only its area is printed. Default: coefficient 1.0, derived from the two printed landing rolls.
12. **Lateral and directional derivatives**: not printed as numbers. Default: from the measured fins and wing.
