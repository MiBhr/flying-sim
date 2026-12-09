# Aircraft spec: Bristol F.2B Fighter (Polish Air Force 1920; Kraków museum exhibit 20.48 / H1279)

Spec for `docs/prompts/aircraft-model-prompt.md` (the generic task). Aircraft id: `bristol_f2b`.
References: `tools/aircraft/bristol_f2b/reference/` (file map at the end).

Every value is marked **plan** (read from the supplied drawings), **photo** (seen on a photo of the real
aircraft, file and what is seen named), **web** (found on the web, source named, disagreements stated),
**verify** (unconfirmed, to be checked and the outcome recorded in the README) or **derive** (to be measured
from the drawings). An unmarked value is a decision in this spec.

**Owner's rule for this aircraft: do not guess.** Every detail of the engine area and of both cockpits points to
a photo (file + what is seen) or a web source, or is listed in the README's plan-coverage table as
`not visible: assumed X` and repeated under "Open points". No lever, dial label or panel layout is invented: a
dial whose face cannot be read is modelled with its real size and position and named by position
(`Instr_P_A`, `Instr_P_B`, ...) with a blank/neutral face, not given a made-up function.

## What the references are (important)

- The ten `*.jpeg` files with UUID names are phone photos of **one booklet**: **DRAF Model, "Bristol F.2B
  Fighter", card model 1:33, issue 1-2/2020** (cover `86e97c93`). It is a paper model of the **Polish Air Force
  Bristol with the 300 hp Hispano-Suiza engine**, marked **H·1279** and **20·48** (colour sheet `724105fa`), i.e. the
  aircraft now in the **Muzeum Lotnictwa Polskiego, Kraków**. Its acknowledgement (page `942436fc`, rotated
  180°) thanks the museum staff, so the paper model was designed from that exhibit.
- The **back cover `eedaeb0d`** carries **three colour photos of the Kraków exhibit**: (1) the whole aircraft
  from the front-left, (2) the **nose from the front-right** (cowl, louvres, exposed engine top, exhaust, propeller
  boss), (3) the **pilot's cockpit looking forward** (coaming, panel, dials, Vickers breech, levers). These are the
  **primary source for the nose and the cockpit** (owner's instruction). They are small (≈ 360 × 200 px each):
  what they cannot resolve is stated per item.
- `Bristol_F2B_Fighter.jpg`: **J. Rozwadowski scale drawing** for the Polish magazine "Modelarz" ("Bristol F.2B
  'Fighter' Mark I"), 3-view + structure side view + 4 fuselage sections A-D + wing section E + a numbered legend of
  24 items (in Polish, translated in the file map), Polish 1920 markings (number "28-23", squadron badges of the 1st
  and 10th Eskadra Wywiadowcza), and a **metre scale bar 0-3 m**. This is the **dimensional source** (only file with
  a scale). It draws the **Rolls-Royce Falcon nose** (legend 2 "osłona cylindrów silnika" over a V12, short exhaust
  pipe "krótka rura wydechowa"), not the Hispano nose of the museum aircraft.
- `Bristol_F.2B_Fighter_rys1.jpg`: a clean line 3-view (top, front, side; author/scale unknown, no scale bar),
  Falcon nose with the vertical radiator shutter grille in a round-topped frontal radiator. Secondary dimensional
  cross-check only.
- The two `Unconfirmed ….crdownload` downloads have finished: they are `Bristol_F2B_Fighter.jpg` (the Rozwadowski
  drawing above) and `Bristol_F.2B_Fighter_rys1.jpg` (the 3-view above, ≈ 51 px/m, same Falcon nose as the
  Rozwadowski side view: no Hispano nose information).
- **Hispano nose shape** (owner review): flat upright radiator face, tall rounded rectangle on a boxy cowl, with
  horizontal shutter slats in a left and a right column and a centre strip (solid above the round shaft opening,
  slats below, filler hole at its top). Sources: booklet radiator drawing `620b83bf` (bottom right), cover
  painting `86e97c93`, photo `eedaeb0d` (the slotted area there is this face, seen obliquely; the side panels carry
  no louvres), print parts on `c9050218`.

## THE KEY DECISION FOR THE OWNER: engine / nose variant

The owner's brief says **Rolls-Royce Falcon III**. The primary sources say otherwise:

- booklet technical data (page `942436fc`): **"Dane techniczne (wersja z silnikiem Hispano-Suiza 300 KM)"**, and the
  text: "rzędowy silnik w układzie V Hispano-Suiza chłodzony wodą o mocy 300 KM" (**plan**);
- Polish press on the Kraków exhibit: rebuilt by The Vintage Aviator Ltd (New Zealand), ≈ 60 % original structure,
  **working Hispano-Suiza 300 hp**, can taxi (**web**: krakow.gosc.pl/doc/2194660, dzieje.pl/node/16632);
- en.wikipedia (Bristol F.2 Fighter, operators/survivors): Poland bought 106 (other sources 107; Gość says 100);
  **104 had the Hispano-Suiza 300 hp, 2 the Falcon III**; the survivor list names H1279 / 20.48 (**web**, from a
  page summary, **verify**);
- photo `eedaeb0d` nose view: the exposed engine top is a **short black block with a row of large hex/stud heads and
  short stub exhausts** on the right bank, and the cowl front is round with a **circular centre opening around the
  propeller shaft** (cover painting `86e97c93` and booklet drawing `620b83bf` bottom right show the same face: a
  round-topped radiator with vertical bars and a round central hole). That is the Polish Hispano nose, not the
  Falcon nose of the two line drawings.

**Proposal: build the Hispano-Suiza 8Fb 300 hp nose of the Kraków exhibit** (photos + booklet), because the owner
named those photos as the primary source of the nose. The Falcon III is then a documented deviation from the brief.
Building the Falcon nose instead would mean the photos cannot be used for the nose at all and every engine detail
would come from the two line drawings and the web. **Owner decides** (open point 1).

## Data table

| field | value |
|---|---|
| id | `bristol_f2b` |
| class label | WWI two-seat equal-span two-bay tractor biplane fighter/reconnaissance (Bristol Type 14 F.2B), Polish Air Force 1920 |
| name / type | Bristol F.2B Fighter, Polish Air Force, **20.48**, maker's serial **H1279** (colour sheet `724105fa`: "H·1279" white on both fuselage sides and "20·48" yellow small lettering by the chequerboard; **plan**). The Kraków museum exhibit (whole-aircraft photo `eedaeb0d` shows "H1279" white on the fuselage side, **photo**). Wooden box-girder fuselage, fabric covered, plywood/aluminium nose; two seats in tandem, pilot in front under the upper-wing trailing edge, observer behind with the Scarff ring |
| length, wingspan, height (m) | length **7.72** (**plan**, booklet, Hispano version); web for the Falcon F.2B 7.87 (25 ft 10 in: en.wikipedia, Coletti, aircraftinvestigation.info, Shuttleworth). The Hispano nose is shorter: the 0.15 m difference is real, not an error (**verify** by calibration of the Rozwadowski side view, which has the Falcon nose: expect ≈ 7.87). Span **11.97** (**plan**, booklet; web 11.96 / 39 ft 3 in; 11.99 one listing). Height **2.97** (**web**, 9 ft 9 in, en.wikipedia/Coletti/aircraftinvestigation; booklet gives none; **derive** from the Rozwadowski side view, 3-point attitude) |
| wing area S (m²), MAC (m), AR | 37.6-37.7 m² gross (**web**: 405 sq ft en.wikipedia; 37.68 aircraftinvestigation.info). **Derive** S by integrating both planforms from the Rozwadowski top view (both wings equal span; the upper wing has the centre-section cut-out over the pilot, the lower wing has root cut-outs at the fuselage), report against 37.6. Chord ≈ 1.68 m (5 ft 6 in, **verify**, **derive**); MAC and AR derived |
| wing: incidence, dihedral, sweep, taper, airfoil; layout | **Equal-span two-bay biplane** (**plan**, Rozwadowski front view: two pairs of interplane struts per side; whole-aircraft photo `eedaeb0d` shows two struts pairs per side and wooden varnished struts, **photo**). Parallel chord, raked/rounded tips (top view). **Stagger** upper wing forward (**derive**, side view). **Gap** (**derive**, front/side view). **Dihedral** both wings ≈ 3.5° (**web/verify**: not found in the fetched sources; **derive** from the Rozwadowski front view and `rys1` front view). Sweep 0. Airfoil: section **E** drawn on the Rozwadowski sheet (thin cambered RAF 14-like section, **plan**; trace it). Lower wing roots attach to the lower longerons; the **lower fuselage is clear of the lower wing** (the famous gap between fuselage and lower wing on the F.2B: the lower wing roots are on stub spars below the fuselage; **plan**: Rozwadowski front view, **photo** `eedaeb0d` whole-aircraft view) |
| empty mass / max takeoff mass (kg) | **938 / 1370** (**plan**, booklet, Hispano version). Web Falcon F.2B: empty 873-975 (885 plain empty, 973 en.wikipedia 2,145 lb, 975 operational aircraftinvestigation), max 1262-1474. Use the booklet pair; README lists the spread. Mass budget for the tensor, each item marked assumed or sourced: engine HS 8Fb dry **256** (**web**, aircraftinvestigation.info calc; en.wikipedia table 270), radiator **32.4**, exhaust + fuel lines **23.6**, cowling **8.1**, starter **5.0**, Scarff ring **5.0**, Aldis sight **0.8**, wheels **26.5** (all **web**, aircraftinvestigation.info Falcon calc: used for the Hispano aircraft as assumed), fuel tank 45 gal = 205 L (**web**, same) ≈ 150 kg full, crew 2 × 80 (assumed), Vickers ≈ 13.6 kg, Lewis ≈ 12 kg + drums (assumed, **verify**) |
| engines | 1 × **Hispano-Suiza 8Fb**, water-cooled **V8**, 300 hp, direct drive (**plan** booklet; **web** en.wikipedia Hispano-Suiza 8: bore × stroke 140 × 150 mm, compression 5.3:1, 8Fb = HS Type 42), **fixed** (not rotating). Engine overall dimensions **not found on the web**: derive the block length from the cylinder pitch (bore 140 + wall: the HS 8 cylinder pitch is **not visible: assumed 165 mm**, open point) and the photo proportions. **Exposed top**: on photo `eedaeb0d` (nose crop) the right-hand cylinder bank top shows as a **black rectangular block above the cowl line**, with a row of **four** bright studs/caps along its outer face and **short stub exhausts** angled outward/down on the outside of the bank, the cowl skin closing up to the block; the left bank is hidden. A second, similar block on the left is assumed by symmetry (**not visible: assumed mirror**). Radiator: **frontal**, filling the nose face, round-topped shape with **vertical bars/shutters** and a **round central opening** for the propeller shaft (**plan**: booklet drawing `620b83bf` bottom right with ≈ 18 vertical slats in the face, cover painting `86e97c93`; the shutter count is **derive** from `620b83bf`, the resolution is marginal: if not countable, assumed 18 and an open point). Whether the slats move (shutters) and from which cockpit control is **not visible** in any source: modelled as a static grille unless the owner confirms; no shutter lever is invented. Propeller: **two-blade** wooden, laminated, varnished (photo `eedaeb0d` nose: two-blade, mid-brown laminated wood, **photo**), boss: a round **metal hub plate with 8 bolts** on a ring (photo: silver disc with 8 bolt heads, **photo**) and a small **brass ring/fitting** on one blade near the root (photo: round brass ring on the lower blade: modelled as a small disc, **photo**); diameter **derive** (Rozwadowski front view draws the 2-blade prop; web: 2.95 m 2-blade, 2.79 m 4-blade from the prototype trials, en.wikipedia; 2.94 m aircraftinvestigation: those are Falcon propellers, **verify**). Rozwadowski note "niektóre z modeli miały śmigło czterołopatowe" (some had a four-blade propeller): not modelled. Spin direction **not visible: assumed clockwise from the pilot** (HS 8 direct-drive, **verify**) |
| nose / engine area (owner emphasis, dimensionally exact) | **Cowl**: light blue-grey painted metal (photo `eedaeb0d`, **photo**), round-nosed, the side panels carrying **vertical louvre slots in two blocks** (photo: ≈ 3 columns of ≈ 12-14 short vertical slots on the visible right panel, upper half of the panel, aft of the nose ring; booklet colour sheet `724105fa` and cover `86e97c93` show the louvre blocks on both sides: **plan**: count and position from the booklet louvre panels (sheet `c9050218`, parts 27/28 grey with slot rows) and the photo). Visible on the cowl in the photo: one **small round hole** high up near the nose ring top, a **large round dark opening low on the side forward** (hand-starting / inspection, with a smaller one beside it), a **round opening low near the bottom** and a small one aft of it (**photo**; their function is **not visible: assumed inspection holes**, open point), a **round boss under the front** (photo, right of the hub: assumed radiator drain/filler, open point). **Fuselage profile and sections**: lofted from traced sections. Source for the outlines: Rozwadowski side and top views, sections A-D (A at the nose behind the radiator: round top and flat sides; B at the pilot; C at the observer; D aft), calibrated with the scale bar; the Hispano nose shape (shorter, rounder) is re-traced over the first ≈ 1.2 m from the booklet's side panels (`724105fa`/`c9050218` printed cowl panel outlines at 1:33) and checked against photo `eedaeb0d`. Engine-bay top line: the bank tops stand proud of the cowl (photo). **Vickers**: under the top cowl on the **centre line**, its breech protruding into the pilot's cockpit at the panel top-centre (photo cockpit crop: black rectangular receiver with the cocking handle, **photo**); muzzle/fairing on the cowl top (Rozwadowski legend 1 "wylot lufy karabinu maszynowego pilota" (pilot's gun muzzle) on the cowl top left of the centre on the Falcon drawing: on the Hispano nose **not visible in the photos: assumed on the centre line in a trough in the top cowl**, open point). **Exhaust**: short stubs per cylinder, outboard of each bank (photo, right bank; the left bank by symmetry, assumed). Propeller boss as above |
| control surfaces present | **Ailerons on both upper and lower wings** (4), hinged at the rear spar (**plan**: Rozwadowski top view outlines them on the upper wing; front view lower wing; **verify** the lower ailerons on the top view of `rys1`: lower wing outlines visible under the upper). **Elevator** in one piece with a cut-out for the rudder, or two halves (**derive** from the Rozwadowski top view: it draws a one-piece elevator with the round tips), **tailplane** with **adjustable incidence** (legend 11 "regulacja statecznika poziomego": tailplane adjustment; the cockpit trim wheel/lever for it is **not visible** in any source: not modelled as a cockpit control, open point). **Fin + rudder**: rounded rudder (side view), small fin. No flaps, no tabs |
| landing gear | fixed taildragger: two wheels on a cross axle, **V-struts** each side (**plan**: Rozwadowski side/front views; booklet), axle with **bungee** shock cords at the V apex (**verify** in the booklet drawing `bd220338`), wheels **760 × 95 mm** (**web**, aircraftinvestigation.info), wheel covers **olive-drab discs** (photo `eedaeb0d` whole aircraft: olive covers, **photo**); **track derive** from the front view; tail skid (legend "płoza" and Rozwadowski side view, **plan**); wing-tip protective skids under the lower wing (legend 6 "ochronna płoza skrzydłowa", **plan**); the step ("stopień", legend 5 and 23) on the fuselage side. No brakes |
| cockpit: seats, eye point, instruments, controls (owner emphasis) | **Pilot's cockpit** (front), from photo `eedaeb0d` cockpit crop (**photo**, the only cockpit photo) plus the Rozwadowski legend: **coaming** padded with **tan/orange leather**, a deep U-shaped rim with a raised hump in front (photo); **instrument panel**: unpainted **light plywood** board, shaped (upper part narrower with chamfered upper corners), with these items, positions measured on the photo and scaled by the cockpit width: (1) small **silver-bezel round dial** top left (≈ 45 mm, face unreadable), (2) **large black dial** left of centre (≈ 90 mm, white numerals around the rim, face unreadable), (3) **black dial** top centre-right (≈ 75 mm, unreadable), (4) **large black dial** centre-right (≈ 110 mm, the largest, unreadable), (5) a **partly hidden dial** at the right edge (photo), (6) small **black dial** left, at mid height (≈ 55 mm), (7) a **curved slotted quadrant with a yellow strip** under it (photo: a black arc plate with a yellow band, left side; function **not visible**: assumed a control quadrant, no lever invented beyond what is seen), (8) **black dial with white graduations** lower left (≈ 70 mm), (9) a **vertical small cylinder/pressure pump** right of centre (photo: a slim silver vertical body with a knob: **not visible: assumed a hand pump**, open point), (10) a **placard** and a **metal plate with two knobs** low centre (photo: assumed switch plate / magneto switches, open point), (11) **pipework and a black box** low right (photo), (12) the **Vickers breech/receiver** top centre with its loading handle (photo), (13) **compass** (legend 16 "busola": position on the Rozwadowski structure view, cockpit floor in front of the stick; en.wikipedia: the Lewis on the Foster mount was offset to starboard **because of the compass**: compass on the centre line ahead of the pilot), (14) "tablica zegarów" (instrument panel, legend 17), (15) **throttle** "manetka regulacji gazu" (legend 18, Rozwadowski places it on the left side; photo: a **lever with a flat grip lower left**, **photo**), (16) **control stick** (legend 21; on the photo the stick is not identifiable; **not visible: assumed a plain spade-less column with a round grip and a gun trigger lever**, open point), (17) **rudder bar with pedals** (legend 22), (18) **pilot seat** (legend 24, bucket seat), (19) a **black curved tube** crossing the cockpit low in front of the panel (photo: a bow-shaped black tube from left to right with a bracket at its top: function **not visible**, modelled as seen, open point), (20) windscreen (small, ahead of the coaming: **not visible** on the cockpit photo; the whole-aircraft photo shows a small screen: **photo**, shape assumed flat glass in a frame). Dial functions: none readable. Candidates from the web for a Bristol panel (airspeed, altimeter, rev counter, oil pressure, air pressure, clock, inclinometer) are **not** assigned to positions without a source: the face textures stay unlabelled (graduations only) and the README lists each as `function not identified`. **Observer's cockpit** (rear): **Scarff ring** (No. 2 ring, **plan**: booklet technical drawings on `b519729c` right page: ring, elevating arch, gun carrier; Rozwadowski side view), **Lewis gun** on it (legend 3, booklet drawing of the Lewis on `b519729c` left page: aircraft Lewis with the 97-round drum and no cooling shroud), **ammunition drums** in racks (legend 19 "bębny amunicyjne"), **movable observer seat** (legend 20 "ruchomy fotel obserwatora": a seat on a pivot/rail), fuel tanks + tank cocks (legend 14/15 between the cockpits/under the pilot, **plan**). Ring diameter **not found** on the web: **derive** from the Rozwadowski top view. Observer's other equipment (no source): not modelled. Eye points **derive** from the side view (pilot sight line over the Vickers, observer standing at the ring) |
| weapons/stores and other static detail | 1 × **Vickers .303 synchronised**, fixed, under the top cowl on the centre line (**web** en.wikipedia: "under the cowling to avoid freezing"; **photo** breech in the cockpit), 1 × **Lewis .303** on the **Scarff ring** (**plan**/**web**), **Aldis sight** on the top cowl ahead of the windscreen (**web**: aircraftinvestigation weight list; **photo**: whole-aircraft photo shows a tube on the cowl top: **verify**). **Bomb racks**: the whole-aircraft photo shows **yellow objects under the lower wing roots** (**photo**: possibly museum supports or racks; **not identified**: not modelled, open point). Static detail: wind-driven **generator** "prądnica" (legend 4, on the undercarriage/wing root on the Rozwadowski drawing: **plan**, check the Hispano aircraft photo: not visible: assumed present per the drawing, open point), the step, the bracing wires (Rozwadowski front view: flying and landing wires per bay, incidence wires), the control cables (legend 10, 12), the wooden varnished interplane and cabane struts (photo) |
| external references | the 12 files below and the web: en.wikipedia.org/wiki/Bristol_F.2_Fighter, en.wikipedia.org/wiki/Hispano-Suiza_8, en.wikipedia.org/wiki/Rolls-Royce_Falcon, aircraftinvestigation.info/airplanes/Bristol_F.2B.html, aircraftinvestigation.info (Hispano Suiza 8Fb calc), shuttleworth.org (G-AEPH, Falcon III), krakow.gosc.pl/doc/2194660, dzieje.pl/node/16632, muzeumlotnictwa.pl (event page 2024, no technical data). Not reachable: airhistory.net photo 426677 (HTTP 403), pl.wikipedia "Bristol_F.2B" (404) |

## Structure notes that the node tree must follow (binding for the contract)

- **Fixed V8 engine, spinning propeller only**: `Prop_1` is propeller + boss; both cylinder banks, exhaust stubs,
  radiator and grille stay static in `Engine_Bay` (radiator face in `Exterior`).
- **Equal-span two-bay biplane, ailerons on all four wing panels**: `Wing_Upper_L/R`, `Wing_Lower_L/R`,
  `Aileron_Upper_L/R`, `Aileron_Lower_L/R`; interplane struts (2 pairs per side), cabane, flying/landing/incidence
  wires as separate static meshes. The lower wing roots sit below the fuselage (gap), carried by stub structure.
- **Two crew stations**: `Cockpit` group contains `Cockpit_Pilot` and `Cockpit_Observer` sub-groups; eye points
  `Pt_Eye` (pilot, required by the generic contract) and `Pt_Eye_Observer`.
- **Scarff ring is a moving mount**: `Gun_Ring` (pivot, azimuth, local Y up, 360° wraps) → `Gun_Lewis_Mount`
  (pivot, elevation, local X) → `Gun_Lewis` + `Pt_Muzzle_Lewis`. Movable observer seat `Seat_Observer` (pivot, yaw)
  only if the drawing shows a pivot; otherwise static (legend 20 says "ruchomy": pivot about the vertical axis).
- **Vickers is fixed**: `Gun_Vickers` static, `Pt_Muzzle_Vickers`; cocking handle `Ctl_Vickers_Cocking` (pivot)
  only as far as the photo shows it.
- **Nose is dimensionally exact (owner emphasis)**: `Fuselage` lofted from named stations (listed in the README),
  cowl split into `Cowl_Nose`, `Cowl_Side_L/R` (louvre slots cut as real openings), `Cowl_Top`, `Cowl_Belly`;
  `Radiator_Grille` with the slats; `Engine_Bay` holds the cylinder banks, stubs, engine bearers, crankcase.
- **Unidentified cockpit dials** are `Instr_P_<letter>` with a needle pivot `Instr_P_<letter>_Needle` and a
  generic linear scale stated as `"quantity": "unidentified"`, so the app can drive or ignore it.

## Livery (Polish Air Force 1920, 20.48 / H1279 as the Kraków exhibit and the booklet)

- **Fuselage aft of the cowl, tail, upper surfaces of the wings**: **olive drab / PC10 khaki-green** (booklet sheets
  `724105fa`, `ccdaf57f`: dark olive-brown; photo: olive): use the booklet print colour.
- **Wing undersides, tailplane underside**: **clear doped linen** (booklet `ccdaf57f`: the light grey-cream halves
  of the wing sheets; photo: pale undersides).
- **Nose cowl**: **light blue-grey** (photo `eedaeb0d`; booklet `8b36fcfc` large blue-grey panels and cover
  painting). Cockpit side panels by the cockpits: booklet `8b36fcfc` shows blue-grey panels too (**verify**).
- **Chequerboards** red-white 2 × 2 on the fuselage sides (aft of the observer, `724105fa`), on the **upper wing top
  near the tips** and the lower wing undersides (`ccdaf57f`: large red-white chequerboards on the light halves =
  undersides; tops **verify**), on the rudder (`c9050218` part 41/42 with the two small chequerboards: **verify**,
  whole-aircraft photo shows a white/red rudder chequerboard).
- **Lettering**: "H·1279" white on both fuselage sides, "20·48" small yellow by the chequerboard (`724105fa`);
  white "8" on a red patch on the fin/rudder area (cover `86e97c93` and the whole-aircraft photo show a white "8" on
  red near the tail: **photo**, position **derive**).
- Struts **varnished wood**, propeller **laminated wood**, coaming **tan leather**, panel **plain plywood** (photo).
- Squadron badge: **not on the museum aircraft photo** (none visible); the Rozwadowski drawing shows the 1st and 10th
  Eskadra badges for other aircraft: not used.

## Source priority

Dimensions: the Rozwadowski drawing (scale bar 0-3 m; calibrate per view, report residuals against span 11.97 and
length 7.87 Falcon / 7.72 Hispano), then the booklet data, then the web, then `rys1`. Nose shape and engine detail:
photo `eedaeb0d` nose crop and the booklet drawings `620b83bf`/`bd220338` (Hispano nose and engine) first, then
Rozwadowski. Cockpits: photo `eedaeb0d` cockpit crop first, then the booklet sheets (`b519729c` Scarff ring / seat /
Lewis / Vickers drawings, `c9050218` printed dial faces), then the Rozwadowski legend. Colours: the booklet print,
then the photos. Where the card model is simplified for paper, follow the photos.

## Closest existing aircraft to start a deliberate copy from

`fokker_d7` (newest skeleton: build/export/validate, extras writer, boundary check accepting other aircraft's
`dist/models/<dir>/*.glb`, loader/renderer/view in `src/aircraft/<id>/`). Its node tree, schema and README are not
a template: rebuilt from this spec (equal-span two-bay wings, four ailerons, two cockpits, Scarff ring, V8).

## Reference file map

| file | what it is |
|---|---|
| `Bristol_F2B_Fighter.jpg` (1200 × 1089) | **J. Rozwadowski, "Modelarz"**: side view with markings ("28-23", chequerboard), structure side view with the numbered legend, front view (two-bay, 2-blade prop), top view (wings, chequerboard), fuselage top view (cockpits, Scarff ring outline), sections A-D, wing section E, short exhaust detail, 4-blade prop note, 1st and 10th Eskadra Wywiadowcza badges, **scale bar 0-3 m**. Legend: 1 pilot's gun muzzle, 2 engine cylinder cover, 3 observer's machine gun, 4 generator, 5 step, 6 wing-tip protective skid, 7 exhaust pipe, 8 type number, 9 serial number, 10 rudder cable, 11 tailplane incidence adjustment, 12 elevator cables, 13 pilot's synchronised MG, 14 fuel tanks, 15 tank cocks, 16 compass, 17 instrument panel, 18 throttle lever, 19 ammunition drums, 20 movable observer's seat, 21 control stick, 22 rudder pedal, 23 step, 24 pilot's seat. Falcon nose |
| `Bristol_F.2B_Fighter_rys1.jpg` (1104 × 500) | line 3-view (top oblique, front, side), no scale; Falcon nose with the vertical radiator shutters; cross-check only |
| `86e97c93-…` | booklet **cover**: painting of 20.48 / "8", blue-grey nose with the round-hole grille, olive fuselage, chequerboards; caption "Bristol Fighter 1 Esk. W. 1920" (approx.) |
| `942436fc-…` | booklet pp. 2-3 (upside down): history in Polish, **technical data of the Hispano 300 hp version** (span 11.97, length 7.72, empty 938 kg, takeoff 1370 kg, 190 km/h, ceiling 5600 m, range 420 km), armament text, construction notes |
| `b519729c-…` | booklet pp. (rotated): English summary, DRAF accessory advert (Lewis, Vickers, wheels, cockpit parts), **technical drawings of the Scarff ring, the gun carrier, the observer seat, the control stick?** (right page, line drawings with part numbers: **verify** each) |
| `620b83bf-…` | booklet assembly drawings: engine (V8, two banks), propeller boss, **radiator face with round opening and vertical bars**, fuselage frame with the cockpit details, wing ribs, tail |
| `bd220338-…` | booklet assembly drawings: engine-bay boxes, radiator housing, nose shell; part sheet with the wheels, ribs, tail outlines |
| `dedc1d86-…` | colour sheet with the fuselage frames (internal wooden structure, longerons, tank bay with the round tank openings) + assembly drawings of the cockpit (stick, rudder bar, tank, seat frames, Vickers) |
| `724105fa-…` | colour sheet: fuselage sides (olive, chequerboard, "H·1279", "20·48"), blue-grey cockpit floors/panels, small parts (dials, levers, ring parts), struts |
| `8b36fcfc-…` | colour sheet: blue-grey nose panels, brown cockpit sidewall panels, fuselage top/bottom (linen with cross-bracing lines), black parts |
| `c9050218-…` | colour sheet: propeller blades (wood), wheel parts, **dial faces**, louvred cowl panels, tank parts, tail surfaces (olive/linen), rudder with chequerboards |
| `ccdaf57f-…` | colour sheet: wing panels (olive tops / linen undersides), **underside chequerboards**, ailerons, strut parts |
| `eedaeb0d-…` | booklet **back cover: 3 colour photos of the Kraków exhibit** (whole aircraft front-left; **nose** front-right; **pilot's cockpit** forward view). Primary source for nose and cockpit |

## Open points for the owner (the session asks, it does not guess)

1. **Engine/nose**: Hispano-Suiza 8Fb 300 hp (Kraków exhibit, booklet, 104 of 106 Polish aircraft) — proposed — or
   the Rolls-Royce Falcon III of the brief (only the two line drawings would then serve for the nose).
2. **Livery**: 20.48 / H1279 as the museum aircraft and the booklet (proposed).
3. **Weapons**: one Vickers + one Lewis on the Scarff ring (proposed); twin Lewis, bombs/racks not modelled. The
   yellow objects under the lower wing on the museum photo are not identified.
4. **Cockpit dials**: none of the ≈ 8 dials on the cockpit photo is legible at this resolution; they are modelled as
   unidentified (`Instr_P_A`..). A higher-resolution photo of the Kraków panel (and one of the observer's cockpit,
   which no reference shows) would let them be named.
5. **Radiator shutters**: no source shows whether the slats move or how they are worked: static grille proposed.
6. **Stick, trigger, windscreen, tailplane-trim control, observer cockpit interior**: not visible in any reference;
   assumed minimal forms listed in the README.
