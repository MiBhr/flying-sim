# Aircraft spec: Fokker D.VII (Polish Air Force, no. 22.04, 15 Eskadra Myśliwska, 1920)

Spec for `docs/prompts/aircraft-model-prompt.md` (the generic task). Aircraft id: `fokker_d7`.
References: `tools/aircraft/fokker_d7/reference/` (file map at the end).

Every value is marked **plan** (read from the supplied drawings), **web** (found on the web, source named,
disagreements stated), **verify** (to be checked against plans/sources, outcome recorded in the README) or
**derive** (to be measured from the drawings). An unmarked value is a decision in this spec.

Two kinds of "plan" exist here, with different trust:

- **Luranc plans** (`Fokker_D-VII_plany1/2.jpg`): scale drawings by Zb. Luranc, Polish magazine sheets
  35-1/1975 and 35-2/1975, with a metre scale bar and dimension lines in mm. These are the **dimensional
  source**. They show 3 views, fuselage cross-sections A-E and F-F, wing sections G-G/H-H (upper) and
  I-I/J-J (lower), a fuselage frame drawing (steel-tube cockpit/nose structure, braced tail section),
  detail sketches of the aileron, the rudder/elevator horn balance and the cockpit/guns.
- **Card model booklet** (`Kartonowa Kolekcja` no. 41, 1-4/2023, "Fokker D.VII", scale 1:33, design Paweł
  Mistewicz): colour sheets, exploded assembly drawings, a 3-view in 1:33 and a part list. A paper model: use for
  colours, markings, part inventory (the plan-coverage table is built from its part numbers) and for the cockpit
  and engine detail it shows, but its shapes are simplified; where it conflicts with the Luranc plans, the
  Luranc plans win and the README says so.

| field | value |
|---|---|
| id | `fokker_d7` |
| class label | WWI single-seat unequal-span single-bay tractor biplane fighter (Fokker D.VII), Polish Air Force markings 1920 |
| name / type | Fokker D.VII, Polish number **22.04** (white "22.04" on the fuselage side, red-white chequerboard), 15 Eskadra Myśliwska, September 1920 (card booklet caption; the archive photo `Fokker_D-VII_04.jpg` shows another Polish machine, lettering "FOK.D.VII 18-7", dark fuselage). Welded steel-tube fuselage, wooden box-spar wings, fabric covered; **no interplane bracing wires** (the booklet's closing notes say the D.VII, unlike most aircraft of the time, shows only the cross-bracing of the undercarriage and the tail; **plan**). One pair of interplane struts per side plus the cabane |
| length, wingspan, height (m) | length **6.985** (**plan**, Luranc; web 6.95 / 6.954, booklet 6.95), upper span **8.900** over the aileron horn balances and **8.400** over the wing tips proper (**plan**, Luranc top view: the 8900 line ends at the horns, the 8400 line at the tips; booklet and web 8.90-8.92), lower span **7.000** (**plan**, Luranc dimension 7000; calibration correction: the 8400 line belongs to the upper wing, not the lower), height **2.85** (**plan**, booklet; web 2.75: a 0.10 m disagreement; the Luranc side view has no height dimension: **derive** from it by calibration and report; the plan wins over both numbers) |
| wing area S (m²), mean aerodynamic chord (m), aspect ratio | booklet and web 20.5 m² (**plan**/**web**); Luranc chords: upper **1.600**, lower **1.200** (**plan**); web chords 1.58 / 1.20 (aircraftinvestigation.info). **Derive** S by integrating both planforms from the top view (the gross S counts both wings), use that and report against 20.5; MAC and AR derived from the planform. Upper-wing centre-section trailing-edge cut-out over the cockpit: count it in the area |
| wing: incidence (°), dihedral (°), sweep (°), taper, airfoil; layout | **Unequal-span biplane**, single bay. Upper wing longer, chord 1.6 m, parallel chord with rounded tips; lower wing 7.0 m, chord 1.2 m, parallel chord, rounded tips. **Stagger**: lower leading edge ≈ 0.58 m behind the upper one (**derive**, side + top view calibration; the Luranc "178" is the lower trailing edge 0.178 m behind the upper trailing edge: 1.6 − 1.2 − 0.178 = 0.222 is not it, the LE offset is 0.58 measured, residual recorded in the README); **gap** "1500" = upper-wing top surface to lower-wing top surface (**plan**, calibrated); chord-line gap ≈ 1.44 m (**derive**; web 1.27 m). Upper wing: thick cambered section G-G (centre) tapering to H-H (tip), lower wing I-I / J-J (**plan**, section drawings, trace them: both thick, cambered, flat-ish underside; the D.VII's thick Fokker section is a defining feature). Dihedral/incidence/sweep **derive** from the front/side/top views (expected: lower wing ≈ 1° dihedral, upper 0°; **verify**). Ailerons on the **upper wing only**; the tip of the aileron overhangs as a balance extension (**plan**, top view and detail sketch). Upper-wing centre section is carried on the cabane over the fuselage with a curved trailing-edge cut-out for the pilot's view (**plan**, plan2 top view) |
| empty mass / max takeoff mass (kg) | **650 / 850** with the Mercedes D.IIIa (**plan**, booklet table: the first figure of each pair is the Mercedes aircraft; the bracketed 670 / 880 belong to the BMW aircraft). Web: empty 670 (Wikipedia, aircraftinvestigation.info published), 700 (aero-web), 757 (militarywiki); max ≈ 880-906 (Wikipedia 906, aircraftinvestigation 900). Use the booklet's Mercedes pair; record the spread. Inertia from a mass budget built for this aircraft, every item marked as assumed: engine ≈ 297-310 kg dry (**web**: aircraftinvestigation 297 calculated, migflug 310 for D.IIIaü), radiator + water ≈ 25 kg (**assumed**), propeller ≈ 15 kg (**assumed**), 2 × LMG 08/15 ≈ 2 × 19 kg + ammunition ≈ 35 kg per 1000 rounds (**web**, aircraftinvestigation), pilot ≈ 80 kg (**assumed**), fuel tank 49 L main, 66 L total fuel ≈ 48 kg, oil 10 L (**web**, aircraftinvestigation; **verify**) |
| engines | 1 × **inline six water-cooled Mercedes D.IIIa**, 160 hp per the booklet (web: D.III 160 hp, D.IIIa 170-175 hp, D.IIIaü 180-200 hp; sources disagree, the booklet says 160 hp for its aircraft: **verify**, use 160 hp as the label and note the others). Bore × stroke 140 × 160 mm, ≈ 14.8 L, direct drive, normal ≈ 1400 rpm (**web**, Wikipedia Mercedes D.III / aircraftinvestigation). Dry mass ≈ 297-310 kg. Fixed engine (not rotating): six cylinders in a row standing **open at the top** with the rocker covers, valve gear and inlet manifold visible between the top-deck panels and under the upper wing; exhaust collector pipe along the **left or right side** of the cowl, running aft (card part 30 shows a six-stub collector: **verify** side from the photos: `Fokker_D-VII_05.jpg` shows the exhaust on the left side top). Magneto (the dual Bosch magnetos sit at the rear of the engine, hand starting magneto in the cockpit: **web**, **verify**). Propeller: two-blade fixed-pitch wooden tractor, diameter ≈ 2.7-2.86 m (**web** aircraftinvestigation estimate 2.86; the Luranc front view has the propeller disc drawn as a circle: **derive** the diameter from it by calibration); thrust line parallel to the fuselage datum (**derive** the angle); spin direction clockwise seen from the cockpit (**verify**: German inline engines of this period turned right-handed). Propeller boss: a round brass/steel hub with a flat front cover plate and bolts (booklet parts 88a-88e, 91, 91a; **plan**) |
| nose / engine area (owner emphasis, dimensionally exact) | Front **radiator**: a rectangular flat core in the nose face with vertical louvres/shutters (**plan**: Luranc front view shows the dark rectangular face; booklet part 29 dark grille with the surround 29a; **verify** shutter count). **Cowl**: sheet-metal nose in olive, removable side panels 34L/34R each with four tall louvre slots and small round filler/inspection openings and a small rectangular hatch (**plan**: Luranc side view and booklet 34 a-k, 26a, 43, 43a-d: model each opening, the vertical louvre slots are 3 long + 1 short in the side view: **derive** exact positions); top deck 32/32a between the guns and the cockpit with the **two Spandau openings**; belly panel 43 with the drain/inspection plates. Fuselage profile: built as **lofted cross-sections traced from the plans** (Luranc sections A, B, C, D, E, F-F and the side/top outlines): section A is the nose (round-topped with a flat-ish chin and the radiator), B/C/D rounded-rectangle-to-oval, E aft; the long curved top line down to the tail post and the belly line are read from the Luranc side view and cross-checked with `Fokker_D-VII_04/05.jpg` |
| control surfaces present | **Ailerons on the upper wing only** (booklet 62/63 L/P with 63a-63d hinges and the control horns, Luranc detail sketch of the aileron with the balance extension), hinged at the aileron's leading edge, **no lower-wing ailerons**; **elevator**: two halves with horn balances (booklet 68/69 P/L, 66a/69a-b), **fixed horizontal stabiliser** 65/66; **rudder** with a large horn balance (booklet 70, 73, 74 L/P); fixed fin 71/72 (the fin is the small triangular fairing, the big rounded surface behind it is the rudder: **plan**, Luranc side view with the rudder height 1300 mm above the axis). Stabiliser span **3.050**, stabiliser chord 1.220 (root) and elevator chord 0.510 (**plan**, Luranc top view dimensions 3050, 1220, 510; the drawn stabiliser root-to-hinge measures ≈ 1.32 m against the 1220 dimension: the dimension wins, residual in the README). Aileron cables, elevator and rudder control cables as thin wires/horns (booklet "linki sterów"). No flaps, no trim tabs, no spoilers. Stabiliser incidence adjustable in the real aircraft (ground-adjustable via a screw): not modelled as a control, static |
| landing gear | fixed taildragger: axle wing (an airfoil-section "skrzydełko" axle fairing, booklet 79/80L/80P/81: Luranc front view) between two wheels, carried by **two inverted-V struts per side** (booklet 86 front, 87 rear) with the cross-bracing wires (cz. X19 and X20, the only wires), **track 1.800** (**plan**, Luranc), wheels **740 × 89 mm** (**web**, aircraftinvestigation; the side view draws ≈ 0.765 m: the web size is used, residual in the README), wheel covers (booklet 82-85: tyres marked "Continental" with covered spoked discs: **plan**); tail skid (booklet 44/44a, **plan**; the Luranc side view shows the long curved skid with bungee), not a wheel. No brakes (**verify**) |
| cockpit: seats, eye point, instruments, controls | one open cockpit, one seat, behind the upper-wing trailing-edge cut-out, with a small round-section windscreen (booklet 31/31a/31b; Luranc cockpit sketch F-F and the exploded view). Items to model, each from the booklet part list (**plan**, to be verified on `Fokker_D-VII_plany1`, the booklet pages and the exploded view `212e1aff`): **cockpit floor and rudder-bar assembly** (part 6, 6a: two pedals on a rudder bar with a cross wire), **control stick** (part 9, 9a-9c with the **gun triggers** and the stick top, step 2 "Drążek sterowy"; the real stick carries two triggers and is a vertical column with a split top, **verify**), **levers** 7, 7a, 8 (throttle, spark advance, fuel-pressure hand pump handle: **verify** which is which from the photos and the exploded view, the booklet does not label them in the readable pages), **compass** (part 10, 10a, 10b, step 3 "Busola": a compass with its stand on the floor/forward cockpit face), **instrument panel** (part 23 on Ark.1: a small panel, a handful of dials and a knob: read each dial from the sheet; real D.VII panels carry tachometer, altimeter, fuel/air-pressure gauge, a clock on some, **verify**), **seat** (part 12/12a/12b with the headrest cushion 12b and the harness 13/13a, step 4 "Fotel pilota"; seat frame 'Stelaż fotela' X4-X6 in step 7: plywood-shell seat on a tubular frame), **fuel tank** behind the engine (part 2/2a, 22, 22a "Zbiornik paliwa" label on the Luranc side-view frame drawing), **wind-shield**, **coaming** (33, 33aP, 33aL: the padded cockpit rim), **magneto switch and hand starting magneto** (11, 11a, 11b, **verify**), gauges 24 and 25 (**verify**: pressure gauge plus a second small dial), **Spandau cocking handles** and the two **gun sights** (booklet step 14: 45-51). Pilot eye point **derive** from the side view and the gun sight line |
| weapons/stores and other static detail | **2 × 7.92 mm LMG 08/15 "Spandau" synchronised, above the engine**, side by side, barrels in the **perforated cooling jackets** with the muzzles in the cowl top openings (booklet 45-50: receivers 45/45a, barrel jackets 46/46a/46b, muzzle 47, sight ring 48, belt feed 49/50, charging handle 51; **plan**: step 14 and the top view), belt boxes in the fuselage with the feed chutes (guesswork unless shown: **verify**), ≈ 1000 rounds total (**web**). Static detail: the steel-tube rear fuselage is fabric-covered (the Luranc "dashed diagonals" are cross wires inside, drawn through: model as panel lines only), aerodynamic wing struts (booklet 75, 75a, 76, 77, 77a, 78, X12-X18: cabane A-frames and interplane strut), propeller boss, fuselage lifting handle X8 and handle X7 on the belly, the pitot is not on the plans (**verify**, omit unless a photo shows one), **no bomb rack** unless the owner asks (the blog `wwiaviation.blogspot.com` says many Polish D.VIIs carried one: not shown on the plans) |
| external references | the 12 files in `tools/aircraft/fokker_d7/reference/` (file map below) and the web: en.wikipedia.org/wiki/Fokker_D.VII, aircraftinvestigation.info (Fokker_D.VII, Mercedes_D.III(a)), migflug.com/aircraft/fokker-d-vii, en.wikipedia.org/wiki/Mercedes_D.III, wwiaviation.blogspot.com/2012/01/poland-1919-fokker-dvii-part-1.html. Web sources disagree on every mass and on the D.IIIa power; the booklet numbers are the decision, the spread is listed in the README |

## Structure notes that the node tree must follow (binding for the contract)

- **Fixed inline engine, spinning propeller only**: `Prop_1` is propeller + boss only; cylinders, rocker covers,
  magnetos, inlet and exhaust manifolds, radiator and its shutters stay static (like the Albatros pipeline, none
  of the other aircraft's code). The radiator **shutters** are a separate pivot group `Radiator_Shutter` with its
  own travel (a control `Ctl_Radiator_Shutter` in the cockpit, **verify**: the D.VII had a shutter cord/handle) if the
  photos or plans show them; otherwise a static louvre grille with a README note.
- **Unequal-span single-bay biplane, ailerons on the upper wing only**: `Wing_Upper_L/R`, `Wing_Lower_L/R`;
  `Aileron_Upper_L/R` with their horn balances; **no bracing wires between the wings** (undercarriage cross wires
  and control cables only); cabane A-frames and interplane struts separate static meshes.
- **Rudder with horn balance and an almost non-existent fin**: `Stab_V` is the small fixed fin, `Rudder` is the large
  surface; hinge axis local X is tilted forward at the top in the real aircraft: the pivot axis is **the hinge
  line** (extras give both end points), declared in extras, node axis = local X rotated to the hinge line.
- **Two Spandau guns, trigger on the stick**: `Gun_L`, `Gun_R` static (guns do not move) with `Pt_Muzzle_L/R`;
  triggers `Btn_Trigger_L/R` on `Ctl_Stick`; cocking handles `Ctl_Cocking_L/R` as pivots with travel.
- **Nose is dimensionally exact (owner emphasis)**: the nose is lofted from sections (`Fuselage` mesh with named
  section stations in the README), the cowl panels (`Cowl_Side_L/R`, `Cowl_Top`, `Cowl_Belly`) are separate parts with
  the louvre slots **cut as real openings** over the engine bay (`Engine_Bay` group shows through them), not
  texture-only. `Engine_Bay` holds the engine (six cylinders each with block, head, rocker cover, valve springs,
  inlet and exhaust pipes), the magnetos, the exhaust collector with its six stubs, the radiator core, the fuel
  and coolant pipes, the engine bearers, the firewall-side tank.
- **Cockpit (owner emphasis, very detailed)**: every part in the booklet list that sits in the cockpit is a node
  (`Seat`, `Seat_Harness`, `Headrest`, `Ctl_Stick` + `_Grip` + `Btn_Trigger_*`, `Ctl_Rudder_Bar` with
  `Ctl_Pedal_L/R`, `Ctl_Throttle`, `Ctl_Spark`, `Ctl_Pump`, `Instr_*`, `Compass`, `Sw_Magneto`, `Gauge_*`,
  `Windshield`, `Coaming`, `Sight_L/R`, `Fuel_Tank`): per the generic prompt, anything the pilot moves or any
  needle is a named pivot with ranges in `extras`.

## Livery

Default (decision of this spec, **confirm with the owner**): the booklet's **Fokker D.VII no. 22.04, 15
Eskadra Myśliwska, September 1920** (card caption "Fokker D.VII nr 22.04, 15 Eskadra Myśliwska, wrzesień 1920 r."):

- **Nose** (cowl panels, nose ring, radiator surround, top deck panels, wheel covers, axle wing, struts): olive
  green (`Ark.2`, `Ark.4` swatches; the cover painting shows a darker olive).
- **Rear fuselage, tail surfaces, both wings** (tops and undersides): 5-colour **lozenge fabric** ("ŚLIMAKI"
  hex pattern: pale blue, green, mauve, ochre, rose, dark green/violet) as printed on `Ark.2` and `Ark.3`; undersides
  a lighter version of the same print on the Luranc/booklet drawings (use the print as printed).
- **Polish chequerboard** red/white 2 × 2 squares (the archive B&W photo shows it dark/white: the red is from the
  booklet's colour print): fuselage both sides aft of the cockpit (booklet `Ark.2` shows it on both sides with the
  number), **rudder** both sides, **upper wing top** at each tip (2 × 2 large squares with the white border inside the
  wing, right and left, as `Ark.3` 59L/59P, positions from the Luranc top view), under the lower wing's tips as printed.
- **White "22.04"** on both fuselage sides in front of the chequerboard (the Luranc side view prints "22.04" in
  black on a plain outline: lettering style from the booklet).
- Propeller: laminated wood in orange-brown with the brass hub (booklet 88-91); tyres black with the "Continental"
  lettering on the covers (booklet 83).
- The archive photos (`Fokker_D-VII_04/05.jpg`) show other Polish machines ("FOK.D.VII 18-7": dark fuselage, large
  chequerboard; `05` shows 22.04-style lettering with the hexagon camouflage pattern and the louvres): use them for
  cross-checking positions and the look of the lozenge, not as the livery.

Texture all of it embedded in the `.glb`; lozenges, chequerboards and lettering as UV/decal art.

## Source priority

Dimensions: the Luranc plans (calibrated by the 6985 / 8900 / 8400 / 7000 / 1800 dimension lines and the metre scale bar;
report the residual per dimension), then the booklet technical data, then the booklet 1:33 3-view
(`fcacb7da`, `6eb5a0bd` are exploded/assembly pages), then the web figures, then the photos. Colour and markings: the booklet
print, then the archive photos. Nose/engine and cockpit detail: the Luranc detail views and F-F section first,
then the booklet exploded views and part sheets, then the photos (`05` shows the exposed cylinder heads under the
upper wing and the louvre panel clearly), then web. Where the card model is visibly simplified for papercraft (flat
panels, merged parts), follow the photos and plans for the real shape and say so.

## Closest existing aircraft to start a deliberate copy from

`albatros_b2` (inline-six fixed engine, unequal biplane, picker wiring, last session's validator that accepts any
`models/<dir>/*.glb`) for the **pipeline skeleton only** (build/export/validate, loader, extras writer, boundary
check, `src/aircraft/<id>/` loader, renderer and view code). Its node tree, schema and README are not a template:
rebuild them from this spec (different wing stack and gear, rudder with horn balance, two guns, no
two-seat or wheel/column controls, stick with triggers).

## Reference file map

(Photos taken by the owner; several pages are rotated. Sizes in the file system.)

| file | what it is |
|---|---|
| `Fokker_D-VII_plany1.jpg` | **Luranc 3-view, sheet 35-1/1975**: side view (6985 length; rudder height 1300; track 1800 front view; gap 1500), front view, fuselage sections A-E and F-F, the steel-tube/frame drawing with "zbiornik paliwa", top-of-fuselage view, fin/rudder and cockpit/gun sketches, propeller plan view. The **main dimensional source** |
| `Fokker_D-VII_plany2.jpg` | **Luranc sheet 35-2/1975**: top view of both wings (upper span 8900 over the horns / 8400 over the tips, lower span 7000, upper chord 1600, lower 1200, "178" trailing-edge offset), tail plan (stab span 3050, chords 1220 + 510), wing sections G-G, H-H, I-I, J-J, aileron/lower wing views and the 3/4 sketches of the wing root and strut attachments, and the cockpit/engine top sketch (the exposed engine bay) |
| `Fokker_D-VII_04.jpg` | B&W archive photo of a Polish D.VII "FOK.D.VII 18-7" (dark fuselage, large chequerboard, low-wing view, ground, wheel): overall look, panel shapes |
| `Fokker_D-VII_05.jpg` | B&W archive photo, near-front quarter: engine bay **open from the top** with the cylinder heads, louvre side panel with its slots, the cockpit and the aircraft number 22.04 with the chequerboard and lozenge pattern: the key nose cross-check |
| `212e1aff-12b4-429a-be7b-42ab3735c6ce.jpeg` | Booklet pp. 4-5 (rotated 0°): **exploded assembly steps 1-17**: cockpit floor (1), control stick (2), compass (3), seat (4), engine (5), fuselage skeleton (6), seat frame (7), fuselage skin (8), side panels (9), lower wings (10), upper wing (11), aileron (12), stabiliser (13), machine gun (14), top deck with the guns (15), elevators (16), rudder (17) |
| `6eb5a0bd-3a1b-440d-938c-9b28d4679634.jpeg` | Booklet pp. 8-9 (upside down): steps 18-23: undercarriage, wheel sections, propeller, final assembly, **construction drawings** (side/top frame views with the part numbers) and 'ready model' photos |
| `11d4d247-dc71-48b3-a8cc-f8f211a75914.jpeg` | Booklet pp. 6-7: **Ark.4** sheet (propeller blades 88-91, wheels 82-85, struts 75-78, side panels 34L/34P with louvres, small parts 45-51) + the wire template page "X1-X20, scale 1:1" and the assembly text (cabane, undercarriage, propeller) |
| `6c05fc9f-3e0f-4bff-b9d2-b7a2ff657ec9.jpeg` | **Ark.1\*** (uncoloured template sheet: part numbers with the skeleton: 6 floor/rudder bar, 23 instrument panel, 14 engine base, 30 exhaust collector, 12b headrest, wing ribs, tail ribs, the 83 wheel discs) |
| `b93298b5-e616-459f-bf5d-e10b21f7b723.jpeg` | **Ark.2 and Ark.3** colour sheets (rotated 90°): fuselage sides 26/27 with the lozenge and the chequerboard + "22.04", cowl 29, panels 34, wings 40/41/58/59, tail parts, **cockpit parts 6-13, 22-25, 28, 31-33, 44** |
| `2b7eb597-0bdd-463a-b3e4-ecee3086f529.jpeg` | Booklet pp. 1-2 (rotated): photos of the finished card model, **technical data** (span 8.90, length 6.95, height 2.85, area 20.5 m², empty 650 (670) kg, takeoff 850 (880) kg, 187 (205) km/h, ceiling 6400 (7000) m, range 400 (450) km, Mercedes D.IIIa 160 hp or BMW D.IIIa 180 hp, 2 × 7.92 mm Spandau), history, profile drawing of no. 22.04 |
| `7bbb4b13-694d-44a3-8c23-b0fe8b234534.jpeg` | Booklet cover (no. 41): painting of two Polish D.VIIs: the best view of the olive nose, the lozenge, the radiator face and the wheel covers |
| `fcacb7da-8546-49f8-b048-3cccf3a83f15.jpeg` | **Ark.1\*** (the same uncoloured sheet, another page, with the fuselage frames 1L/1P and the cockpit floor): see `6c05fc9f` |

Reading the part numbers off the sheets (the list in the cockpit/engine rows and the numbers 1-91 of the exploded views) is
how the plan-coverage table is built: every numbered part gets a row, with node name and status.

## Open points for the owner (the session must ask, not guess)

1. **Variant/engine**: no variant was named. Proposal: **Mercedes D.IIIa 160 hp** (booklet: "Mercedes D.IIIa 160 KM"
   for the first/main data set, BMW D.IIIa 180 hp in brackets), aircraft no. 22.04 as in the booklet. Say if you want
   BMW IIIa instead (visually close; the card model gives different masses/speeds).
2. **Livery**: proposal: no. 22.04 as above (olive nose, 5-colour lozenge, red-white chequerboards). The archive
   photos show a darker fuselage on other machines; say if you prefer one of those.
3. **Height 2.85 vs 2.75 m** (booklet vs web): the Luranc side view decides; the README reports the measured value.
4. **Armament**: two Spandau guns as on the plans; the optional bomb rack is **not** modelled unless you ask.
5. **Cockpit lever functions** (which of parts 7, 7a, 8, 11 is throttle, spark advance, pump, magneto switch) and the
   **dial list** of the instrument panel: read from the sheets as far as legible; unreadable items are marked
   `verify` and named by position (`Instr_A`..), the README lists them.
