# Aircraft spec: Fokker E.V (Stefan Stec, Polish colours)

Spec for `docs/prompts/aircraft-model-prompt.md` (the generic task). Aircraft id: `fokker_ev_stec`.
References: `tools/aircraft/fokker_ev_stec/reference/`.

Filled from the supplied plan (marked **plan**) and from general knowledge (marked **verify**: not on
the plan, treat as an assumption, check against sources and record the outcome in the README).

| field | value |
|---|---|
| id | `fokker_ev_stec` |
| class label | WWI single-seat parasol-monoplane fighter (Fokker E.V / D.VIII), Polish Air Force markings |
| name / type | Fokker E.V (D.VIII) as flown by Stefan Stec, Polish colours (chequerboard national marking, aircraft no. 001 as on the plan). Note: it is a **parasol monoplane**: one wing above the fuselage on a cabane, not a biplane |
| length, wingspan, height (m) | 5.865 / 8.400 / 2.?00 (**plan**; the height's second digit is unreadable in the scan, probably 2.80 from the real aircraft: **verify** from the side view at 1:50 and report the measured value) |
| wing area S (m²), mean aerodynamic chord (m), aspect ratio | max chord 1.500 m (**plan**, "głębokość płata max."); S ≈ 10.7 m² (**verify**: integrate the planform in the plan's top view and use that); MAC and AR derived from the planform |
| wing: incidence (°), dihedral (°), sweep (°), taper, airfoil | single thick cambered section from the plan's section E-E (thick, undercambered, with ribs shown); planform tapered with rounded tips, trailing edge cut-out over the cockpit; incidence, dihedral and sweep to be derived from the front/top/side views |
| empty mass / max takeoff mass (kg) | not on the plan; commonly cited ≈ 406 / ≈ 586 kg (**verify**; if not confirmable, state it as an assumption and ask) |
| engines: count, type, position, thrust line (°), propeller diameter (m), blades | 1 × 9-cylinder rotary (Oberursel UR.II, ≈ 110 hp, **verify**) in the nose, under a round cowling; two-blade wooden propeller, diameter 2.600 m (**plan**). **A rotary engine turns with the propeller**: cylinders and crankcase are part of the rotating `Prop_1` assembly, the fixed parts (engine mount, cowling) are not |
| control surfaces present | ailerons on the outer trailing edge of the wing (plan top view); elevator (left/right halves, hinged to the tailplane); rudder behind the fin (the Polish marking is drawn on it in the photos). No flaps, no trim tabs, no spoilers. Two synchronised machine guns on the cowl top, plus their ammo feed and sight, as static detail with a charging handle if visible |
| landing gear | fixed taildragger: axle with two spoked wheels on the V-strut undercarriage, **track 1.765 m** (**plan**), tail skid (not a wheel); wheel radius and wheelbase derived from the plan's side and front views; the airfoil-shaped axle fairing from the front view |
| cockpit: seats, pilot eye point | one open cockpit under the wing's trailing-edge cut-out; one seat; very sparse real instrumentation (WWI), model exactly what the references and the plan's cockpit sections (C-C, D-D) show and treat the rest as "verify"; pilot eye point derived from the side view |
| external references | in `tools/aircraft/fokker_ev_stec/reference/`: `plan_3view_luranc_1972.webp` (3-view + sections A-A to E-E, scale 1:50, Zb. Luranc, 1972, drawing no. 29, Polish text: dimensions incl. prop 2600 and track 1765), `photo_original_polish_001.png` (black-and-white photo of the original aircraft no. 001), `model_photo_lozenge_rear.png`, `model_photo_front_quarter.png`, `model_photo_side.png` (colour photos of paper/plastic **models**, not originals: use for the livery, lozenge camouflage and struts' look, never for dimensions). Card-model source page: http://www.kartonowki.pl/modele-galeria/model/2318,fokker-ev-dviii-maly-modelarz-71998 (the card model is a secondary source, may be used to cross-check parts; the plan wins, then the original photo) |

Livery: Polish Air Force of 1919–1920, as on the colour photos: chequerboard (red/white or
black/white as drawn on the plan for no. 001, **decide from the plan and photo 2 and note it**),
lozenge camouflage on the fuselage and tail, light wing top surface, the wing's chequerboard
squares as in the plan's wing view, aircraft number on the fuselage side. Texture it.

Source priority: the plan, then the photo of the original, then the card-model page and the model photos.
