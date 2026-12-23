# Aircraft spec: Cessna 172S Skyhawk SP (civil, Poland, factory-style white with colour stripes)

Spec for `docs/prompts/aircraft-model-prompt.md` (the generic task). Aircraft id: `cessna172`.
References: `tools/aircraft/cessna172/reference/` (file map at the end; download URLs in
`tools/aircraft/cessna172/reference_sources.tsv`).

Every value is marked **plan** (read from the manufacturer's three-view), **web** (official or
published source, named), **verify** (checked against the plan or photos, outcome in the README),
**derive** (measured from the drawing) or **estimate** (no source found; the default used is stated in
"Open points / missing data" below). An unmarked value is a decision of this spec.

Variant decision: **172S Skyhawk SP** (1998-present), Lycoming IO-360-L2A, 180 hp at 2700 rpm,
McCauley fixed-pitch propeller, steam-gauge panel, no wheel fairings, no speed fairings. The task
text allowed a 172P/R/S-class variant; the S is the best documented one (current POH and the EASA
type-certificate data sheet are public) and is what flying clubs fly today. The G1000 panel is not
modelled. The airframe is the same for every 172 since 1968 apart from details, so the model is
also a good Skyhawk of the 172N/R family.

Corrections to the task text, found in the sources: the flaps are **single-slotted** (POH, not Fowler);
the 172S has **no jury strut** (one lift strut per side); Frise ailerons could not be confirmed
(treated as plain ailerons, differential travel +20°/-15° is from the TCDS); power-off stall speed at
maximum weight is **53 KCAS flaps up and 48 KCAS flaps full** (POH section 5; in KIAS 48 and 40),
not 48/55 kt.

| field | value |
|---|---|
| id | `cessna172` |
| class label | single-engine piston, high-wing monoplane with one lift strut per side, fixed tricycle gear, 4 seats (Cessna 172S Skyhawk SP) |
| name / type | Cessna 172S Skyhawk SP, Cessna Aircraft Company, Wichita; EASA type certificate IM.A.051 |
| length, wingspan, height (m) | 8.205 / 10.998 / 2.357 (**web**: EASA TCDS IM.A.051 Issue 11; the 8 ft 11 in = 2.72 m of the marketing data is a different attitude/definition that could not be confirmed; the model reproduces the TCDS height; see open points) |
| wing area S (m²), mean aerodynamic chord (m), aspect ratio | S = 16.30 (**web**: TCDS 16.3045 m², POH 174 ft²); MAC 58.8 in = 1.494 m, LE of MAC 25.9 in aft of the datum (**web**: TCDS); AR 7.5 (**derive**) |
| wing: incidence (°), dihedral (°), sweep (°), taper, airfoil; layout | high wing, straight, constant chord inboard with a tapered outer panel (**plan**); NACA 2412-type section (**web**: Wikipedia "modified NACA 2412"); incidence 1.5° and dihedral 1.7° are **estimate**s (the POH gives neither); washout -3° **estimate** |
| empty mass / max takeoff mass (kg) | standard empty 754.3 kg (1663 lb), maximum takeoff 1156.7 kg (2550 lb) (**web**: POH section 6, TCDS). Reference load of the simulator: two front occupants 160 kg, 40 US gal usable fuel (108.9 kg), full oil: 1023.2 kg, CG 41.3 in aft of the datum, 25.5 % MAC (inside the TCDS envelope) |
| engines | 1 × Lycoming IO-360-L2A, 4-cylinder horizontally opposed, fuel-injected, 180 hp at 2700 rpm (**web**: TCDS), in the nose, thrust line along the fuselage axis 1.25 m above the wheel contact plane (consistent with the POH propeller ground clearance 11.25 in); McCauley 1A170E/JHA7660 fixed-pitch two-blade propeller, 76 in = 1.93 m (**web**: TCDS), turning clockwise seen from the pilot |
| control surfaces | ailerons +20°/-15° (up/down), single-slotted flaps 0/10/20/30° (detents), elevator 28° up/23° down with a trim tab on the right elevator 22° up/19° down, rudder ±17.7° (all **web**: TCDS); no spoilers, slats or airbrakes |
| landing gear | fixed tricycle: spring-steel main legs, track 2.45 m (**derive**: photos, POH gives none), nose wheel on an oleo strut with steering to ±30° (**web**: POH), wheelbase 1.65-1.70 m (POH 65 in = 1.65 m); main tyres 6.00-6, nose 5.00-5 (**web**: POH); hydraulic disc brakes on the main wheels; prop ground clearance 11.25 in (**web**: POH) |
| cockpit | 4 seats (two front, bench behind), two doors (hinged panels in the model), yokes for both front seats, pilot eye point 0.26 m left of the centreline, 1.46 m above the wheel plane (**estimate** from the seat and the windscreen). Steam-gauge panel: airspeed, attitude, altimeter, turn coordinator, heading, vertical speed, tachometer, oil temperature/pressure, EGT, fuel quantity ×2, suction; avionics stack; rocker switches, magneto key switch; pedestal with throttle, mixture, flap lever, elevator trim wheel, fuel selector (all **plan**/photos: the panel layout is read from reference photos, not from a drawing) |
| weapons/stores and other static detail | none; wing fuel tanks 28 US gal each (**web**: TCDS, 40 usable), strobe/nav/landing lights, beacon on the fin, pitot, stall-warning vane, COM antenna |
| external references | see the file map below; web: EASA TCDS IM.A.051 Issue 11 (https://www.easa.europa.eu/es/downloads/7423/en), Cessna 172S Nav III Information Manual 172SPHAUS-00 (https://kerrville.cap.gov/media/cms/C172SP_IM_2005_navIII_B45C89F810DC8.pdf), en.wikipedia.org/wiki/Cessna_172 (specifications), Wikimedia Commons photos listed in `reference_sources.tsv` |

Livery: factory-style white airframe (the usual Skyhawk scheme), a tapering **red band over a gold
pinstripe** along both sides from the nose and cowl back over the cabin to the fin, **SP-KWD** on the aft
fuselage (both sides; illustrative, not checked against the Polish civil register, no real
owner or operator), "SKYHAWK" script near the cowl. Black prop with a white-tipped spinner, grey
interior with black seats. Textured parts: fuselage side decals and the registration, instrument dials
(atlas), avionics screens.

Source priority: the POH side and plan views (Figure 1-1), then the TCDS numbers, then the
photographs of real aircraft, then the Wikipedia line drawing.

Closest existing aircraft to start a deliberate copy from: `pzl_los` (pipeline structure only; no
geometry shared).

## Flight model: sources and how it is checked

`src/aircraft/cessna172/flight.ts` is the data module, each value with its source; the tests are
`src/flight/cessna172.test.ts`. The simulator's published figures (all at maximum weight, ISA, from
the POH section 5):

| figure | value | model |
|---|---|---|
| top speed at sea level | 124 kt (126 kt with speed fairings less 2 kt) | 124.1 kt |
| climb at sea level, 74 KIAS | 730 ft/min | 731 ft/min |
| power-off stall, flaps up / 30° | 53 / 48 KCAS | 53.7 / 49.1 KCAS (the tests allow ±3 %) |
| service ceiling | 14,000 ft | climbs 30 ft/min there (POH defines the ceiling at 100 ft/min) |
| take-off ground roll | 960 ft = 293 m | within ±35 % in the test (the model rolls shorter) |

`calibration.cd0 = 0.91` and `calibration.power = 0.87` are tuned together to the speed and climb
figures; the propeller's effective pitch is 2.25 m in the simulator's single-station blade model
(nominal 60 in = 1.52 m), chosen to give a static rpm of about 2350-2400 at full throttle (the 172S figure of roughly
2300-2400 rpm is from general knowledge: **verify** against the POH performance section). See the README for the details.

## Open points / missing data

| item | what is missing | default used |
|---|---|---|
| height | TCDS 2.357 m vs 8 ft 11 in = 2.72 m in marketing data (attitude/definition unknown) | model 2.363 m (level attitude); the spec accepts 5 % |
| length | TCDS 8.205 m vs POH 8.28 m (8 ft 11 in is the height; the length is 27 ft 2 in = 8.28 m) | model 8.241 m, measured from the POH side view including spinner and rudder; within 0.5 % of the TCDS |
| wing area | 16.3045 m² (TCDS) vs 16.17 m² (some sources) | model planform 16.118 m² (1.1 % below the TCDS: the wing-root fairing is not counted) |
| wing incidence, dihedral, washout | not published | 1.5°, 1.7°, -3° (**estimate**, from photographs and typical 172 data) |
| wing airfoil coefficients | Cessna's actual section data | NACA 2412 lift curve, clMax 1.6 (**estimate**; tuned so the model's stall speed meets the POH) |
| flap Cl increment | not published | 0.72 (**estimate**; tuned so the 30° stall speed meets the POH) |
| Frise ailerons | could not be confirmed | plain ailerons (differential travel from the TCDS) |
| mass split | only the empty mass and the CG arm are published | the budget lines (engine 175 kg, wings 160 kg, ...) are **estimate**s that sum exactly to 754.3 kg |
| inertia | not published | derived from the mass budget and the geometry |
| door cut-outs | the doors are hinged panels over a closed skin (no hole in the fuselage) | documented limitation |
| panel layout | no drawing; read from photographs | steam-gauge layout of the 172S, positions **estimate** |
| cockpit throttle and mixture | modelled as pivoting rods (the real controls slide) | decorative only |
| propeller | McCauley 1A170E/JHA7660 blade angles and the static rpm limits were not found in the references | effective pitch 2.25 m in the model (see above); static rpm ~2350 is a model result, the 2300-2400 target is unverified |
| engine power curve | Lycoming performance charts not in the references | Gagg-Ferrar lapse of the simulator, 134.2 kW at 2700 rpm |
| top speed at altitude | the model's full-throttle top speed at 8500 ft is 118.5 kt, below the POH 75 % power cruise of 124 KTAS | known limit of the single-station propeller model; the test allows 10 % |
| spin | no spin test data in the POH (the 172S is a normal-category aircraft, intentional spins prohibited) | not tuned: spin behaviour follows from the aerodynamic model only |
| Vne / Vno / Vfe | 163 / 129 / 85 KIAS (TCDS) | structure limit 3.8 g normal category (+3.8/-1.52 g, TCDS); the structural model breaks the airframe from its forces, not from these speeds |
| registration | illustrative `SP-KWD` | not checked against the register |
| start position | the owner asked for an airborne start over Bogatynia (50.90 N 14.95 E), ~1000 m MSL, ~100 kt | 750 m above the terrain (the ground there is about 250 m), heading 100°, 100 kt trimmed; see the README |

## Reference file map (`tools/aircraft/cessna172/reference/`)

| file | what it is | trust |
|---|---|---|
| `poh172s_fig1-1_plan_front-011.png`, `poh172s_fig1-1_side-012.png` | Cessna three-view, POH Figure 1-1 | main calibration source (length, wing, tail, gear, prop clearance) |
| `Cessna_172_Skyhawk_line_drawing.svg` | Commons line drawing | cross-check of the profile |
| `Cessna_172S_Skyhawk_SP_N5204A_1.JPG`, `Cessna_172S_Skyhawk_SP_Private_JP6817606.jpg` | exterior photos of 172S aircraft | cowling, windows, gear, livery |
| `Cessna_172SP_G1000_01-03.jpg` | cockpit and exterior of the G1000 variant | seats, door, windscreen; panel not copied |
| `Cessna_172_Instrument_Panel_left_Photo_by_Theo_2006_.jpg`, `Cessna_172_Skyhawk_II_-_Cockpit.jpg`, `Cessna_172_D-EDRN_cockpit.jpg`, `Cockpit_Cessna_172_PD_002.JPG` | steam-gauge panels | instrument layout, switches, pedestal |
