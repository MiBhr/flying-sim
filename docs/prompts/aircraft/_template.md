# Aircraft spec: <name> (<operator / livery>)

Spec for `docs/prompts/aircraft-model-prompt.md`. Copy this file to `docs/prompts/aircraft/<id>.md` and
fill every row. Mark each value **plan** (read from the drawings), **verify** (general knowledge, to be
checked and recorded in the README) or **derive** (to be measured from the drawings). An empty row means
the session must stop and ask.

| field | value |
|---|---|
| id (snake_case; names `tools/aircraft/<id>/`, `public/models/<id>/`, the files and the extras) | |
| class label (free text, README only) | |
| name / type | |
| length, wingspan, height (m) | |
| wing area S (m²), mean aerodynamic chord (m), aspect ratio | |
| wing: incidence (°), dihedral (°), sweep (°), taper, airfoil; wing layout (monoplane high/mid/low, parasol, biplane, ...) | |
| empty mass / max takeoff mass (kg) | |
| engines: count, type, position, thrust line (°), propeller diameter (m), blades; anything unusual (rotary engine turning with the propeller, pusher, jet intake/nozzle) | |
| control surfaces present (ailerons, elevator, rudder, flaps, trim tabs, spoilers, slats, canard, airbrakes) and where | |
| landing gear (configuration, fixed/retractable, wheel radius, track, wheelbase, tail wheel or skid) | |
| cockpit: seats, canopy, pilot eye point, instruments and controls known from the references | |
| weapons/stores and other static detail on the plans | |
| external references (files in `tools/aircraft/<id>/reference/` with what each is and how far to trust it, plus links) | |

Livery: <markings, camouflage, numbers, what the colour photos show, which parts to texture>.

Source priority: <e.g. the plan, then the photo of the original, then photos of models>.

Closest existing aircraft to start a deliberate copy from (or "from scratch"): <e.g. `fokker_ev_stec`>.
