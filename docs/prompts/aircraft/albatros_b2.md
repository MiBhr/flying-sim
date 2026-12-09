# Aircraft spec: Albatros B.IIa (Polish Air Force, "Ada", 1302/15)

Spec for `docs/prompts/aircraft-model-prompt.md` (the generic task). Aircraft id: `albatros_b2`.
References: `tools/aircraft/albatros_b2/reference/` (file map at the end).

Every value is marked **plan** (read from the supplied drawings/booklet), **web** (found on the web, with the
source; sources disagree in places, the disagreement is stated), **verify** (to be checked against the plans
and sources and the outcome recorded in the README) or **derive** (to be measured from the drawings). An
unmarked value is a decision in this spec.

Important about the references: the "plans" are the drawings of a **card model** (GPM, "Albatros B.II",
Kartonowe ABC 14/2010, design Stanisław Śliwiński), not factory blueprints. They are accurate enough to build
from, but simplified in places (paper-model compromises). The drawings carry no legible scale: **calibrate them
with the booklet's overall dimensions** (length 7.65 m, span 12.8 m, height 3.15 m) and say in the README how
you did it and what the residual error is.

| field | value |
|---|---|
| id | `albatros_b2` |
| class label | WWI two-seat unequal-span tractor biplane, trainer/reconnaissance (Albatros B.IIa, German factory code L.30 in some sources) in Polish Air Force markings 1919-1920 |
| name / type | Albatros B.IIa, aircraft "Alb. B.II 1302/15" named "Ada" (the card model's marking; the museum text and the profile illustration give 1302/15 and 1302/17, see Livery). Two seats in tandem, wire-braced, fixed gear, tail skid |
| length, wingspan, height (m) | 7.65 / 12.8 / 3.15 (**plan**, booklet's technical data). Web: length 7.63, span 12.8 (B.II) or 12.96 (B.IIa), height 3.15 (**web**: Coletti, all-aero, aircraftinvestigation.info, pl.wikipedia, muzeumlotnictwa.pl). Use the booklet figures as the target and report the deviation of the built model. Sources disagree on the B.IIa span (12.8 vs 12.96): record which one the drawings support |
| wing layout | **Unequal-span biplane**: upper wing 12.8 m (**plan**); lower wing shorter, ≈ 11.1 m (**web**: Herris table via flyingmachines.ru, **verify** from the top view). Both wings with rounded tips, parallel chord, two spars, wooden, fabric covered; large cut-outs in the lower wing roots for downward visibility (see the drawing and the museum photo). Strut layout: cabane ("piramidka", part 21) over the fuselage plus interplane struts (parts 26a, 26b, 26cd) with cross wiring; web sources say "two-bay" (**verify**: count the struts in the front, side and top views and in the museum photo, and model what is drawn) |
| wing area S (m²), mean aerodynamic chord (m), aspect ratio | S ≈ 40.1–40.6 m² (**web**: 40.12 aircraftinvestigation.info, 40.64 pl.wikipedia/Herris; **derive**: integrate both wings' planforms from the top view and use that, report vs web); chord ≈ 1.6–1.8 m (**web**, estimates only; **derive** from the planform, the booklet sheet Ark.3/Ark.4 with the wing outlines helps); aspect ratio derived |
| wing: incidence (°), dihedral (°), sweep (°), taper, airfoil | dihedral ≈ 2° (**web**, Herris summary, **verify** against the front view), sweep ≈ 0.5° (**web**, **verify**), stagger: web says 0 but the drawings show the upper wing forward (**derive** from the side view and the museum photo; the drawings win); gap ≈ 1.7 m (**web**, an estimate: **derive** from the front/side view); incidence **derive**; airfoil: thin cambered section, the booklet has a "Przekrój przez skrzydło" (section through the wing) drawing on the wing-assembly sheet (**plan**): use it for both wings; no web source gives an airfoil |
| empty mass / max takeoff mass (kg) | empty 720 (**plan**, booklet; web 723); takeoff ≈ 1,050–1,079 (**web**: pl.wikipedia 1,079, aircraftinvestigation.info 1,078, all-aero 1,071, museum 1,050; one table says 1,165, ignore it unless confirmed). Inertia tensor from a mass budget built for this aircraft: engine ≈ 212 kg dry (**web**, calculated), propulsion system ≈ 265 kg incl. radiator, coolant, prop; fuel 132 L main tank + 14 L gravity tank, oil 13 L (**web**); crew 2 × ≈ 80 kg (**web**: 162 kg). Mark every budget item as assumed |
| engines: count, type, position, thrust line (°), propeller diameter (m), blades | 1 × **inline 6-cylinder water-cooled Mercedes D.II, 120 hp (88 kW)** (**plan**: the booklet names Mercedes D.II or Argus As II, ≈ 120 hp; the Kraków exhibit is described by its museum as a Mercedes D.III 160 hp: **verify**, use D.II unless the museum aircraft photo and the drawings decide otherwise). The engine is **fixed** (not rotating): the cylinders stand uncovered on the left/right of the nose with the exhaust manifold and valve gear visible (booklet parts 11-12: six cylinders, valve springs, intake/exhaust pipes, fuel and coolant pipes), exhaust pipe runs up over the top wing; the nose has only a light cowling (parts 10d, 10e). Two-blade fixed-pitch wooden tractor propeller (**plan**/**web**), diameter ≈ 2.7–2.8 m (**web**: 2.77 estimated; **derive** from the front view by calibration), thrust line parallel to the fuselage axis (**derive** the exact angle). The radiator (part 27) sits **on the upper wing's leading edge, centred**, with pipes (27c, 27d) down to the engine (**plan**) |
| control surfaces present | **ailerons on the upper wing only** (parts 28 L/R with checkerboard, hinged at the outer trailing edge, **plan**/**web**); elevator in two halves behind the tailplane (parts 18 L/R); rudder behind the fin (part 19); tailplane (parts 16 L/R) braced to the fuselage with struts (part 20); fin (part 17). No flaps, no trim tabs, no spoilers. Control layout: control column with hand wheel (part 4 "kolumna kierownicza": the wheel on a column, **plan**), rudder bar (part 3 "orczyk"), levers (parts 5 and 7), fuel hand pump (part 8). Dual controls on the B.IIa (**web**) |
| landing gear | fixed, two main wheels on a cross axle carried by two V-struts with a streamlined axle (parts 13, 13a-c, 14, 14a-d, **plan**), wheels 750 × 99 mm (**web**), wire spokes with covers as drawn (**plan**: look at parts 14 in the booklet and the wheel in the museum photo); **track derive** from the front view, wheelbase from the side view; tail skid with shock-cord mount (part 15, **plan**), the skid steels as drawn (not a tail wheel); no brakes known (**verify**) |
| cockpit: seats, pilot eye point | two open cockpits in tandem under/behind the upper wing, **observer in front, pilot behind** (**plan**: the booklet and web agree); the observer's cockpit has a small windscreen, both have wiatrochrony (windscreens, part 23/23a). Seats are plywood/wicker as in parts 9 (9a-9d); instrument panel (part 6) in the pilot's cockpit with the dials as printed on it (**plan**: read them from the colour sheet Ark.2 and the exploded view); fuel tank (part 2) and floor/side panels in the fuselage (parts 1a-1k and the colour sheet, i.e. the interior is shown in detail); dual controls: the front cockpit has its own column, wheel and rudder bar. Treat every instrument and lever as a modelled, animated-by-interface part per the generic prompt's cockpit rules; "verify" the dial labels against the printed sheets. Pilot eye point **derive** from the side view |
| weapons/stores and other static detail | no fixed armament (**web**); the booklet drawings show none. Do not invent a gun ring or bomb racks unless a drawing or the museum photo shows them (**verify**; web mentions optional light bombs carried by hand in the observer's cockpit and a 7.92 mm gun on Austro-Hungarian machines: out of scope unless on the plans). Static detail to model: pitot-less (no pitot known), inspection panels and rivets visible on the card-model sheets (the printed panel lines are on the fuselage side sheets 10a, 10b, 10c), the chequerboard national markings, the bracing wires (steel cable, 4.2 mm per the web calc, as thin cylinders), turnbuckles |
| external references | all in `tools/aircraft/albatros_b2/reference/`: see the file map below, and the web sources named in the rows above (pl.wikipedia.org/wiki/Albatros_B.II, muzeumlotnictwa.pl/en/exhibits/albatros-b-iia-l-30-2/, aircraftinvestigation.info Albatros_B.IIa, all-aero.com Albatros Werke B.I / B.II, flyingmachines.ru Herris and Thetford/Gray pages) |

## Structure notes that the node tree must follow (binding for the contract)

- **Fixed inline engine, spinning propeller only**: `Prop_1` is the propeller alone; cylinders, manifold, radiator
  and pipes are static (unlike a rotary engine). Add a small separate pivot for propeller-hub detail only if the
  plans show one.
- **Unequal-span biplane** with ailerons **only on the upper wing**: no `Aileron_*` on the lower wing; the
  wing parts are `Wing_Upper_L/R` and `Wing_Lower_L/R`. Interplane struts, cabane and bracing wires are
  separate static parts, wires thin and instanced.
- **Two cockpits with duplicated controls**: every `Ctl_*`, `Instr_*` and `Sw_*` in the spec of the generic
  prompt exists per cockpit with a `_Front`/`_Rear` suffix where the plans show both; the pilot (rear) one is
  the default for the application's `Pt_Eye`, add `Pt_Eye_Observer` for the front seat.
- **Control wheel with column** (not a stick, not a plain yoke): the wheel turns about the column axis for the
  ailerons and the column tilts fore/aft for the elevator; model both pivots with their travel (**derive**
  from the drawing).
- **Radiator on the upper wing leading edge** belongs under the group `Exterior` as a separate part; the
  exhaust pipe over the upper wing likewise.

## Livery

Default livery (decision of this spec, **confirm with the owner**): the card model's, i.e. the Polish Air
Force training machine **"Alb. B.II 1302/15", named "Ada"**, as printed on the colour sheets (Ark.1, 2, 5, 6):

- Fuselage sides and the upper-wing upper surfaces: a three/four-colour irregular patch camouflage in
  **brown, dark brown/maroon and olive green** (use the printed palette swatches on sheet Ark.5 "ZAPAS
  KOLORU" as the colour reference); undersides **light blue**.
- Polish red-and-white **chequerboard** ("szachownica") markings: on the fuselage sides, on the rudder, on
  the upper wing tops and under the lower wing as printed (squares 2 × 2, with the white border on the
  wings); take the exact positions and sizes from the sheets.
- Fuselage markings: black "Alb. B.II 1302/15" lettering on the left side (the card model prints it
  mirrored/upside down on the sheet, which is only the sheet's orientation), the name **"ADA"** in white
  script with a small portrait/figure beside it on the front fuselage sides, and on the **left side a blue
  panel with a stylised eye** (big eye with eyelashes) as on the sheet Ark.2 and the profile illustration.
  The right side differs from the left: read both sheets.
- Propeller: wood (brown, laminated look); metal parts, cylinders, radiator in grey/black; wheels with
  cream or light covers as printed (parts 14).
- Alternatives visible in the references, not default: the profile illustration (olive fuselage, cream wings,
  same eye and chequerboard, caption "Albatros B.IIa (Li) 1302/17 Ada, Oficerska Szkoła Obserwatorów
  Lotniczych, Toruń, August 1920") and the Kraków museum aircraft (camouflaged fuselage with chequerboard, grey-
  green wings). The museum states its exhibit wears a fictitious scheme imitating "1302/15 Ada"; sources give
  both /15 and /17: record the choice and the reason in the README.

Texture all of it (embedded in the `.glb`), with the chequerboards and lettering as decals/UV art, not as
geometry.

## Source priority

Dimensions: the 3-view drawing and part drawings calibrated by the booklet's overall dimensions, then the
booklet's technical data, then the web figures, then the photos. Colour and markings: the card model's
printed sheets, then the profile illustration, then the museum photo. Where the drawings are visibly
simplified for papercraft (flat panels, merged parts), follow the museum photo for the real shape and note it.

## Closest existing aircraft to start a deliberate copy from

`fokker_ev_stec` for the **pipeline skeleton only** (build/export/validate scripts, loader, extras writer,
boundary check). Its structure is not a template for this one: it is a rotary-engine parasol monoplane. Rebuild
the node tree, schema and README from this spec; do not inherit its parts or its `extras.fsim` blocks.

## Reference file map

(Photos of printed sheets taken by the owner; some are upside down. Sizes in the file system.)

| file | what it is |
|---|---|
| `0b979b2d-4af6-4e21-8ca8-233873288395.jpeg` (and `... (1).jpeg`, an identical duplicate) | Colour sheet **Ark.1**: upper and lower wing skins with the camouflage and chequerboards, ailerons, small cockpit parts (instrument/lever parts 5-8), plus assembly drawings of the undercarriage (13, 14), rudder bar/column (3, 4), fuel tank (22), cabane/radiator (21, 27) |
| `58cdb865-a689-4ea8-b438-f447b75f3cb7.jpeg` | **Ark.6** colour sheet (wings, struts, wheels, propeller, instrument panel 6) and a large **top view / side drawing with part numbers** (page upside down) |
| `60a4be5b-0a41-495f-98df-3a1458b71171.jpeg` | **Ark.3** card templates: tail surfaces, wing ribs, wheel discs (outlines only: useful for true shapes of tailplane, fin, rudder and the lower wing) |
| `660499bf-8e92-43ea-a193-ca4bbeb85374.jpeg` | Booklet page: history text, **technical data (length 7.65 m, span 12.8 m, height 3.15 m, empty mass 720 kg, max speed 110 km/h, ceiling 3000 m, range 400 km, crew 2)**, parts list of the wire/own-made elements, exploded drawing of the upper wing, tailplane, cabane, ailerons |
| `69c048c9-f11f-45a6-8017-529b4cf2dde1.jpeg` | Assembly drawings of the wings (24, 25, 26), tail (16-20), ailerons (28), with the **"Przekrój przez skrzydło"** (wing section) drawing |
| `846b8a58-828e-4b1c-be52-c6a974c3b2fc.jpeg` | **Ark.4** templates: wing planform strips (24, 25 a/b) and parts: use for the exact lower/upper wing outlines |
| `8d56256d-7700-4cf2-a786-85278dfba74d.jpeg` | **Ark.5** colour sheet: tailplane, fin, elevators, radiator, engine parts, undercarriage struts, and the **colour swatches "ZAPAS KOLORU"** (palette reference) |
| `Albatros-B-IIa-L.30-3.jpg` | Side-view colour **profile illustration** "Albatros B.IIa (Li) 1302/17 'Ada'", Muzeum Lotnictwa Polskiego (alternative livery; reliable side outline, engine, radiator, struts, skid) |
| `Albatros-B-IIa-L.30-4.jpeg` | **Photo of the Kraków museum aircraft** (original frame, wheel, struts, wing-root cut-out, camouflage): the only photo of a real airframe |
| `b524e8a3-9109-4219-a248-dd422071d20c.jpeg` | **Ark.2** colour sheet: fuselage side skins with camouflage and markings (10a, 10b, 10c: panel lines, the eye emblem, "ADA", lettering), fuselage interior skins (1a-1k, 9-9d seats, floor, bulkheads) |
| `c00d0af7-44b1-4b1c-bf8a-9ddbd69efff2.jpeg` | Exploded views of the fuselage, cockpit interior, engine (11-12) and radiator, propeller (29), undercarriage (13, 14) |
| `d7c43944-a2d9-4558-a35d-9459dac78122.jpeg` | The **3-view drawing** (front, side, top/rear with part numbers and wiring): the main dimensional source after calibration |
| `fb38906f-c46f-4a7d-a226-e36725741dd3.jpeg` | Polish assembly notes (part descriptions: 1 fuselage, 2 fuel tank, 3 rudder bar, 4 column, 5 levers, 6 instrument panel, 7 lever, 8 fuel pump, 9 seats, 10 skin, 11-12 engine, 13 undercarriage, 14 wheels, 15 tail skid, 16 tailplane, 17 fin, 18 elevators, 19 rudder, 20 struts, 21 cabane, 22 fuel tank, 23 windscreens, 24 lower wing, 25 upper wing, 26 interplane struts, 27 radiator, 28 ailerons, 29 propeller) |

Reading the part numbers off the drawings (the legend in the last row) is how the plan-coverage table in the
README is to be built: every numbered part of the booklet gets a row.

## Open points for the owner (the session must ask, not guess)

1. Livery: **confirmed by the owner**: the card model's camouflage "1302/15 Ada". (The /15 vs /17 serial
   is still to be recorded in the README with the reasoning.)
2. Whether a purely visual optional load (bombs, a gun on the observer's ring) is wanted. Not answered:
   default **none**; mention it in your plan and let the owner decide.
3. The Mercedes D.II 120 hp vs D.III 160 hp question for the engine (the plans show an inline six either
   way; the difference is in the data and details only). Not answered: default **D.II 120 hp**; mention it
   in your plan.
