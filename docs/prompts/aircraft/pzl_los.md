# Aircraft spec: PZL.37B Łoś (Polish Air Force, 1939)

Spec for `docs/prompts/aircraft-model-prompt.md` (the generic task). Aircraft id: `pzl_los`.
References: `tools/aircraft/pzl_los/reference/` (file map at the end; download URLs in
`tools/aircraft/pzl_los/reference_sources.tsv`).

Every value is marked **plan** (read from the Modelarz three-view), **web** (found on the web, with the
source; disagreements stated), **verify** (to be checked against the plan and photos and the outcome
recorded in the README) or **derive** (measured from the drawing). An unmarked value is a decision of this
spec.

The main drawing is the three-view of the PZL.37B by A. A. Mroczek, *Modelarz* 9/1958 pp. 13-16
(Wikimedia Commons, CC BY-SA 3.0). It carries no legible scale: **calibrate it with the published length
12.92 m**; side view, sections and plan view share one scale (81.9 px/m in the Commons file).

| field | value |
|---|---|
| id | `pzl_los` |
| class label | twin-engine medium bomber, low/mid-wing monoplane, retractable taildragger gear, twin fins (PZL.37B "Łoś" B, 1938-1939) |
| name / type | PZL.37B Łoś, Państwowe Zakłady Lotnicze, Warsaw. Variant B: twin oval fins (the A had a single fin), Bristol Pegasus XX engines. Crew 4 |
| length, wingspan, height (m) | 12.92 / 17.93 / 4.25 (**web**: pl/en Wikipedia, polot.net). Some sources give height 5.1 m (other attitude, prop blade up in flying line: **verify**, report the model's 3-point heights) |
| wing area S (m²), mean aerodynamic chord (m), aspect ratio | S = 53.5 m² (**web**: polot.net, Wikipedia); MAC and AR **derive** from the plan planform; report the planform area vs 53.5 |
| wing: incidence (°), dihedral (°), sweep (°), taper, airfoil; layout | low/mid wing through the fuselage; flat centre section with the nacelles, outer panels with dihedral (**plan** front view; angle not legible: assume ≈ 5.5°); straight tapered LE and TE, elliptic tips (**plan**); laminar-type section ≈ 17.5 % at the root to ≈ 10 % at the tip (**web**: PZL laminar profile; **verify**); incidence ≈ 1.5°, washout ≈ 2° (assumed) |
| empty mass / max takeoff mass (kg) | empty 4935, max 9120 (**web**: polot.net, Wikipedia). Reference load for the simulator: crew 4, partial fuel, 2200 kg bombs (decision) |
| engines | 2 × Bristol Pegasus XX, 9-cylinder air-cooled radial, 900-940 hp (**web**: Wikipedia, polot.net; the MLP Kraków has a Pegasus XX on display: museum photos). In NACA-type cowls with gills in nacelles on the centre section (**plan**). 3-blade metal variable-pitch propellers, Ø 3.5 m (**web**, **verify** against the plan). Thrust lines parallel to the fuselage datum (**derive**) |
| control surfaces | ailerons on the outer wings; automatic **slats** ahead of the ailerons and outer wing (**plan**, photos); **split flaps** inner and outer of the nacelles (**plan**); elevators with trim tabs; **two rudders** on twin oval fins at the tailplane tips (**plan**) |
| landing gear | retractable main gear in the nacelles, **twin wheels** per leg, retracting backwards (**web**, photos); gear doors; castering tail wheel (**plan**, photos). Track ≈ 5.0 m (**derive**) |
| cockpit | four crew: commander/bomb aimer in the glazed nose (bombsight, navigation table, nose gun), pilot under the offset canopy behind (instrument panel, yoke, engine controls), upper gunner under the sliding hood, radio operator/lower gunner with the ventral gondola gun (**web**: 1939.pl, Wikipedia; photos). Pilot eye **derive** from the plan |
| weapons/stores and static detail | 3 × 7.92 mm wz.37 machine guns (nose, upper, lower: **web** 1939.pl). Bombs up to 2580 kg: fuselage bomb bay plus bomb cells in the wing centre section (**web**: 1939.pl, Wikipedia). Model 110 kg bombs on racks, bomb-bay doors as moving parts. Aerial mast and wire, landing light, navigation lights, walkway |
| external references | see the file map below; web: pl.wikipedia.org/wiki/PZL.37_Łoś, en.wikipedia.org/wiki/PZL.37_Łoś, polot.net/?p=7377 (data table), 1939.pl/uzbrojenie/polskie/samoloty/pzl_37b_los/, commons.wikimedia.org/wiki/Category:PZL.37_Łoś, skrzydla.org photo-PZL-37-o-185245 (Dęblin replica, photo B. Szczudło), NAC archive photos 1-W-3091-7, 1-W-3091-6, 1-W-1952-9, 1-W-1552-2, 1-M-674 |

## Structure notes that the node tree must follow

- **Two engines**: `Prop_1` left, `Prop_2` right, each with `Pt_Thrust_n`, `Pt_Exhaust_n` and a hidden
  `Prop_n_Disc`. Engines, cowls and gills are static.
- **Twin fins**: `Stab_V_L/R` with `Rudder_L/R`, both moving together.
- **Slats and split flaps** as pivots (`Slat_Inner/Outer_L/R`, `Flap_Inner/Outer_L/R`), flap detents in
  `extras.fsim`.
- **Retractable gear**: `Gear_Main_L/R` retraction pivots carrying the twin wheels, `Gear_Door_*`
  pivots; tail wheel castering (`Tail_Wheel_Fork`).
- **Bomb bay**: `Bomb_Door_Fwd/Aft_L/R` pivots, bombs and racks inside; wing bomb cells static.
- **Four crew stations**: `Pt_Eye` is the pilot; add `Pt_Eye_Commander`, `Pt_Eye_Gunner`, `Pt_Eye_Radio`.

## Livery

Polish Air Force 1939 standard: **khaki** (olive-brown) upper surfaces with a soft three-shade mottle,
**light blue-grey** undersides; red-and-white chequerboards on the fin outer faces/rudders and on both
wing surfaces near the tips (white border on the wings); "PZL 37" on the fins; serial on the fuselage.
Squadron emblems are not modelled (no identified aircraft). Glazing frames khaki outside. All of it as
generated textures embedded in the `.glb`.

## Source priority

Dimensions: published figures (length, span, wing area) to calibrate the Modelarz three-view, then the
drawing's outlines and sections, then photos. Engine and cowl detail: MLP museum photos of the Pegasus XX.
Colours and markings: 1939 photos and the Dęblin replica.

## Closest existing aircraft to start a deliberate copy from

From scratch: no other aircraft in the repository is a twin-engine monoplane bomber. Only the generic
pipeline skeleton (build/export/validate, loader) is re-created in `tools/aircraft/pzl_los/` with its own
copies, sharing nothing.

## Reference file map

| file | what it is |
|---|---|
| `three_view_pzl37b_modelarz_1958_mroczek.jpg` | **Main drawing**: three-view and sections of the PZL.37B, Modelarz 9/1958 (A. A. Mroczek, CC BY-SA 3.0) |
| `polot_data_table_tt.png` | Technical data table (polot.net): dimensions, masses, fuel, performance |
| `replica_deblin_skrzydla_szczudlo.jpg` | Full-size replica, Dęblin (skrzydla.org, photo B. Szczudło): colours, glazing, nacelles |
| `photo_37a_72-11_side.jpeg`, `photo_37a_72-11_front.jpg` | PZL.37A 72.11 (single fin): fuselage and glazing shapes, nose framing |
| `photo_37abis_sp-bnl.jpeg`, `photo_37abis_sp-bnl_flight.jpeg` | PZL.37A bis SP-BNL: nacelles, cowls, gear |
| `photo_1939pl_37b.jpg`, `photo_1939pl_37b_flight.jpg` | PZL.37B photos from 1939.pl: twin fins, markings |
| `photo_210_squadron.jpeg`, `photo_217_squadron.jpeg` | Squadron aircraft (NAC): markings, gondola, gear |
| `photo_jug.jpeg`, `photo_in_flight.jpeg`, `photo_lead.jpg`, `photo_airfield.jpeg` | In flight and on airfields: planform, slats, livery tone |
| `photo_mechanics.jpeg`, `photo_mechanics2.jpeg`, `photo_ground_crew.jpeg` | Ground crew at work: engine, cowl gills, gear legs, twin wheels |
| `photo_crews.jpg` | Crews by the aircraft: nose glazing, size scale |
| `photo_captured.jpg` | Captured aircraft: underside, bomb doors |
| `photo_prototype_37-II.jpeg`, `photo_pzl_p37.jpg`, `photo_pzl37abis_1939.jpeg` | Small historic photos: prototype and early outlines |
| `photo_romanian_alarm.png`, `photo_romanian_flight.png` | Aircraft in Romanian service after 1939: overall shape (livery not used) |
| `museum_mlp_pegasus_xx_01.jpg`, `museum_mlp_pegasus_xx_27.jpg` | Pegasus XX engine in the MLP Kraków: cylinders, crankcase, reduction gear |

Not downloaded (listed in `reference_sources.tsv`, still useful): replica_mielec, photo_1st_regiment,
photo_37b_group_1939, photo_37b_crew_1939, museum_mlp_archive_7976650940.

## Open points / missing data

Each item names what would settle it and the default used.

1. **Tailplane span**: the plan view is cut at the tail. Needed: a full top view or a dimension.
   Default **6.0 m**.
2. **Outer-wing dihedral and washout**: needed: a front view with readable angles or factory data.
   Default **5.5°** dihedral, **2°** washout.
3. **Cowl diameter**: the drawing gives ≈ 1.2 m, photos and the Pegasus XX (≈ 1.4 m) say larger.
   Needed: a cowl dimension. Default **1.48 m**.
4. **Height**: 4.25 m vs 5.1 m in sources. Needed: the attitude each refers to. Model gives 4.22 m (prop
   blade up, 3-point) and 4.11 m (airframe, 3-point).
5. **Wing area**: planform from the drawing gives 52.0 m² vs 53.5 m² published (−2.8 %). Needed: a
   dimensioned planform (root chord, tip shape).
6. **Wing bomb cells**: positions and count not dimensioned. Needed: a structural drawing. Default 4 cells
   per side inboard of the nacelles, 2 bombs stacked per cell.
7. **Mass split and CG**: the part masses are assumed; the reference CG lands at **37.8 % MAC** (aft).
   Needed: factory weight-and-balance data.
8. **Instrument panel**: no readable photo of a PZL.37B panel. Needed: a panel photo or drawing. Default
   layout and dial scales assumed (listed in the README).
9. **Pilot seat offset**: 0.10 m left assumed from crew photos. Needed: a cockpit drawing.
10. **Fuel tank sizes**: only the total (1246 l) is published; tank volumes in the model are geometry.
    Needed: tank capacities and positions.
11. **Squadron emblem / identity**: none chosen. Needed: the owner's choice of aircraft. Default: no emblem,
    illustrative serial 72.193.
