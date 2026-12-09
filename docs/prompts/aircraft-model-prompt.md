# Prompt: flyable aircraft model (Blender → glTF) for flying-sim

> Paste everything below the line into a fresh Claude Code session started in
> `/Users/michalbachor/repositories/flying-sim`, and add one line naming the aircraft spec file,
> e.g. "Aircraft: `docs/prompts/aircraft/fokker_ev_stec.md`". This file is the generic task; it
> contains no data of any particular aircraft. To make a new aircraft, copy
> `docs/prompts/aircraft/_template.md` to `docs/prompts/aircraft/<id>.md`, fill it in, put the
> plans and photos in `tools/aircraft/<id>/reference/`, and start a session with that line.

---

## Task

Build ONE flyable aircraft model for flying-sim, authored in Blender by a script, exported to glTF
(`.glb`), with a collision set and a complete interface (named nodes + `extras`) so that application
code can later drive the control surfaces, propeller, landing gear and lights from world data, and can
build rigid-body, collision and aerodynamic data from the model without hand-copying numbers.

The model is **data for the application**. No flight model, no aerodynamics coefficients and no game
code are part of this task (see Out of scope).

## Read first (do not skip)

1. `CLAUDE.md` in this repo and `../CLAUDE.md` (minimal-dependency rules).
2. `vendor/usf/docs/architecture/USF_TECHNICAL_BLUEPRINT.md`: A-8 (application independence),
   §5.4 and §8 (physics: `RigidBody`, `Collider`, `Forces`), §10.3 (assets and **model handle**),
   §11.1 (world frame: X = east, Y = up, −Z = north, metres, right-handed).
3. `vendor/usf/packages/physics/src/components/components.ts`: the real `Collider` / `RigidBody` shapes.
4. The reference pipeline for boats in `../sailboat-game/models/` (note: the directory is
   `sailboat-game`): `common/README.md`, `common/build_blend.py`, `common/export.py`,
   `common/physics_extras.py`, `omega/README.md`, and the node contract in
   `../sailboat-game/apps/frontend/rendering/three/rig/README.md`. **Read-only inspiration.** Take
   the general ideas (pivot + `_Mesh`, `COL_*`, `Pt_*`, extras measured from geometry, contract
   test). Do not import, copy-paste, symlink or depend on any file from `sailboat-game`, and do not
   inherit its tool chain or its boat-specific concepts (see "Isolation from the boat pipeline").

## Hard rules

- Never edit anything under `vendor/usf`. USF knows no aircraft (A-8). Everything below lives in this repo.
- Do not commit or push. Do not touch git config.
- No new runtime dependency. Build-time tools only (Blender). Any other dependency needs the
  approval block from `../CLAUDE.md` first: stop and ask.
- Missing/invalid data is an error naming the field. No silent defaults, no borrowed numbers.

## Aircraft spec (given in a separate file)

The aircraft to build is named in the line that came with this prompt: `docs/prompts/aircraft/<id>.md`.
Read it first and in full. It holds the `id`, class label, dimensions, masses, engine, control
surfaces, landing gear, cockpit, livery and the list of reference files, each value marked **plan**
(read from the supplied drawings), **verify** (from general knowledge, unconfirmed: check against
sources and record the outcome in the README) or **derive** (measure it from the drawings).
Rules for it:

- If no spec file is named, or a required row of it is empty, stop and ask. Do not invent an aircraft.
- The spec file wins over your general knowledge; the plans win over the spec's `verify` values.
- Where a number is not given, derive it from the drawings/geometry and record the source in
  `tools/aircraft/<id>/README.md` (a "numbers and where each comes from" table).
- Unusual structure named in the spec (e.g. a rotary engine that turns with its propeller, a parasol
  wing, a pusher, a canard) is binding for the node contract: the node tree follows the real structure.

## Conventions (mandatory, stated in the model's root extras too)

- Units: metres, kilograms, degrees in `extras` (radians never), seconds.
- **Blender authoring axes:** nose along **+Y**, right wing (starboard) along **+X**, up **+Z**.
  The glTF exporter's +Y-up conversion then yields in the file: nose **−Z**, right wing **+X**, up **+Y**.
  This is the Three.js/USF-native frame (aircraft at identity orientation flies north, right wing east),
  so the application needs no per-model yaw (unlike the boats' `model.frame`). Do not change this
  without asking.
- **Origin = reference centre of mass** (design loading) in the exported file, because USF applies
  `Forces` at the body origin. Author around any datum you like (e.g. nose or wing leading edge), but
  `export.py` re-bases all nodes so the CG is at (0,0,0). Record the datum offset in extras.
- Symmetry: left/right parts are mirrored copies named `_L` / `_R` (port = left = −X in file).
- Apply all scale and rotation transforms to meshes; no non-uniform node scale anywhere except where
  stated. Pivots keep a clean rest pose (identity rotation = neutral/undeflected/extended).
- Materials: named (`Mat_*`), PBR, real-world scale, flat shading only where intended. Textures
  are allowed and expected where detail needs them (instrument faces, placards, panel lines, livery,
  worn metal), embedded in the `.glb` (no external files), with a stated budget (see Level of detail).

## Level of detail: the model is detailed, to the plans

The model is a **detailed** reproduction of the real aircraft, not a placeholder. Everything that is
on the plans, drawings, manuals and photos supplied in `tools/aircraft/<id>/reference/` is modelled,
**inside and outside**. This is the default; omitting something needs a stated reason.

- **Plan-coverage table** in the aircraft's README: every item visible in the references (each
  instrument, switch, lever, panel, hatch, antenna, light, probe, fairing, vent, strut, wire, access
  door, gear well, internal bay, seat component, …) with: source (which drawing/photo), node name, and
  status `modelled | texture-only | omitted(reason)`. The task is not done while an item has no row.
  The validate command fails if a row names a node that does not exist.
- **Exterior:** correct planform, airfoil sections, fairings, panel lines (geometry or normal map),
  hinged parts as separate parts with visible hinge gaps, gear legs with oleos, links and doors,
  wheel wells, intakes/ducts as real volumes, nozzle/exhaust, pitot and static probes, antennas, lights
  with lenses, landing gear details, external stores/hardpoints and their pylons if on the plans.
- **Cockpit (full interior):** floor, side consoles, seat (with harness, rails, handles), canopy
  frame and glazing with the real thickness, coaming, glareshield, mirrors, instrument panel and
  every instrument as a real object (bezel, glass, dial face texture, needle/drum/flag as separate
  parts), switch and breaker panels, levers, gang bars, trim wheels, placards, pedals, stick or yoke
  with its grips and buttons, throttle quadrant, radio and navigation boxes, fuel/oxygen/ejection
  items, harness. Texture the dial faces and placards from the references (legible at cockpit view
  distance).
- **Internals that are visible or openable:** engine bay or cowling interior, gear wells,
  access panels that the plans show opening, bomb/weapon bay, canopy mechanism.
- **Instrumentation and controls are interface, not decoration:** see "Cockpit interface" in the
  node contract. Every instrument needle/drum/flag and every control the pilot moves is a named pivot
  with a declared range, so the application can drive it from simulation data.
- Detail is organised so the application can hide what it does not need: separate top-level groups
  `Exterior`, `Cockpit`, `Engine_Bay`, `Gear_Wells`, so external views can drop the cockpit and
  cockpit views can drop heavy exterior parts without touching meshes.
- **Budgets** (state actual numbers in the README; ask before exceeding): exterior LOD0 and cockpit
  each have a triangle budget you propose from the plans (typical for this level: exterior
  150k–400k, cockpit 100k–300k tris), total textures ≤ 128 MB decoded, `.glb` ≤ 150 MB. Use
  instancing/shared meshes for repeated parts (rivet rows, screws, switch toggles, identical
  instruments) and bake fine surface detail into normal/ORM maps instead of geometry.
- Accuracy over beauty: dimensions from the plans (tolerance ≤ 1 % on main dimensions, ≤ 5 mm on
  cockpit item positions); where plans disagree with photos, follow the plans and note it.

## Node contract (names are API; USF does not interpret them, the app does)

Every **moving** part = an empty pivot named `<Name>` + a child mesh `<Name>_Mesh` (same pattern as the
boats). Rotate/scale the pivot, never the mesh. Static parts are plain meshes.

| node | required | notes |
|---|---|---|
| `Aircraft` (root) | yes | holds root `extras` (below) |
| `Fuselage`, `Wing_L`, `Wing_R`, `Stab_H_L`, `Stab_H_R`, `Stab_V` (+ `Canard`, `Engine_Nacelle_*` as needed) | yes | static visual meshes, split per logical part, never one fused mesh |
| `Aileron_L`, `Aileron_R` | if present | pivot at hinge line; local **X** axis = hinge axis |
| `Elevator_L`, `Elevator_R` (or `Elevator`) | if present | same |
| `Rudder` | if present | hinge axis local **X** |
| `Flap_L`, `Flap_R` | if present | same; extras give detents |
| `Trim_*`, `Spoiler_*`, `Slat_*`, `Airbrake` | optional | same pattern |
| `Prop_<n>` (pivot, spin axis local **Z**=thrust axis, see below) + `Prop_<n>_Mesh` (blades) + `Prop_<n>_Disc` (blur disc, hidden by default) | per engine | |
| `Gear_Nose`, `Gear_Main_L`, `Gear_Main_R` | if gear | strut pivot; rest pose = **extended**; extras give stowed angle/axis |
| `Wheel_Nose`, `Wheel_Main_L`, `Wheel_Main_R` | if gear | children of the strut pivot; spin about local X (axle); nose wheel steering = rotation of `Gear_Nose` about local Y-up axis (declared in extras) |
| `Gear_Door_*` | optional | |
| `Canopy` | optional | pivot, open angle in extras |
| `Pt_Eye` | yes | pilot eye point (empty), forward = −Z |
| `Exterior`, `Cockpit`, `Engine_Bay`, `Gear_Wells` | yes (as applicable) | top-level group empties; every visual node sits under exactly one |
| **Cockpit interface** (all under `Cockpit`) | | |
| `Instr_<Name>` (e.g. `Instr_Airspeed`, `Instr_Altimeter`, `Instr_AttitudeInd`, `Instr_Heading`, `Instr_VSI`, `Instr_RPM`, `Instr_Manifold`, `Instr_OilPress`, `Instr_Fuel_L`, `Instr_Compass`) | per instrument on the plans | static body mesh + movable parts as pivots below |
| `Instr_<Name>_Needle[_n]` / `_Drum_<n>` / `_Flag_<n>` / `_Card` | per moving element | pivot, rest at 0 reading; `extras.instrument` = `{ "quantity": "airspeed_ms", "unit", "scale": [{ "value", "angle_deg" } ...], "axis", "wraps": bool }`, piecewise scale exactly as on the real dial face (nonlinear scales allowed) |
| `Instr_<Name>_Horizon` (attitude indicator ball/card) | if present | pivots for pitch (X) and roll (Z), ranges in extras |
| `Ctl_Stick` / `Ctl_Yoke` (+ `_Grip`), `Ctl_Pedal_L/R` | yes | pivots, axes and travel (deg or m) in extras, plus brake-toe pivots if on the plans |
| `Ctl_Throttle`, `Ctl_Prop`, `Ctl_Mixture`, `Ctl_Flaps_Lever`, `Ctl_Gear_Lever`, `Ctl_Trim_Wheel_<axis>`, `Ctl_Brake_Lever`, `Ctl_Airbrake`, `Ctl_Canopy_Handle`, ... | per control on the plans | pivots; `extras.control` = `{ "axis", "min", "max", "rest", "detents": [...], "unit" }` |
| `Sw_<Name>`, `Knob_<Name>`, `Btn_<Name>`, `Brk_<Name>` | per switch/knob/button/breaker on the plans | pivots with discrete positions in extras (`positions: [{ "name": "OFF", "angle_deg": 0 }, ...]`) |
| `Lamp_<Name>` | per warning/indicator lamp | separate mesh with its own emissive material `Mat_Lamp_<Name>` (off by default) so the app can light it |
| `Pt_Cockpit_Light_*`, `Pt_Hand_L/R`, `Pt_Head_Pivot` | optional | anchors for lighting, hands, head movement |
| `Pt_Cam_Chase`, `Pt_Cam_Tail`, `Pt_Cam_Wing_L/R` | optional | camera anchors |
| `Pt_Thrust_<n>` | per engine | thrust application point; its −Z = thrust direction |
| `Pt_AC_Wing`, `Pt_AC_Stab_H`, `Pt_AC_Stab_V` | yes | aerodynamic centre of each lifting surface (25 % local chord at mean aerodynamic chord station), used later by the application's flight model |
| `Pt_Gear_Contact_*` | if gear | ground-contact points at the extended tyre bottom, for a raycast/spring suspension |
| `Pt_Light_Nav_L/R/Tail`, `Pt_Light_Strobe_*`, `Pt_Light_Landing`, `Pt_Light_Taxi` | optional | light anchors |
| `Pt_Exhaust_<n>`, `Pt_Smoke_*`, `Pt_Hardpoint_*` | optional | effect and payload anchors |
| `COL_*` | yes | see Collision |

Deflection sign convention (document in root extras and README): positive aileron = right aileron
trailing-edge **down**; positive elevator = trailing-edge **down**; positive rudder = trailing-edge
**left** (nose yaw right); positive flap = trailing-edge **down**; all are rotations of the pivot about
its local X axis, with `min_deg`/`max_deg` in extras. State the direction of positive rotation in the
file as `positive = "trailing_edge_down"` etc. so the application never guesses.

## Collision set (separate file, hidden in the visual model)

Reality check of the platform: USF `Collider` supports only `box | sphere | capsule` plus `offset`
(no rotation, one collider per entity); mesh/convex colliders are LATER with an external engine
adapter (Blueprint §8.5, §10.3). So the model must serve **both** today's primitives and tomorrow's
convex shapes:

1. `COL_Hull`: one convex hull of the whole airframe (for the future engine adapter; also what
   the boats' `COL_Hull` does).
2. Primitive compound, one empty-parented mesh each, named `COL_<Part>_<shape>`:
   `COL_Fuselage_capsule`, `COL_Wing_L_box`, `COL_Wing_R_box`, `COL_StabH_box`, `COL_StabV_box`,
   `COL_Nose_sphere` (prop/engine), etc. Every one carries `extras = { "shape": "box|sphere|capsule",
   "size": {x,y,z}, "offset": {x,y,z}, "parent": "<node or Aircraft>" }` expressed exactly as USF's
   `ColliderData` (box: full edge lengths; sphere: x = radius; capsule: x = radius, y = segment length;
   offset in the body frame = origin at CG). Also `"orientation_deg": {x,y,z}` for shapes whose
   axis is not aligned with the body axes (USF cannot use it yet; it is there so the later adapter
   needs no remodelling).
3. `COL_Bounds_box`: the single tightest axis-aligned box, the "one `Collider` per entity" fallback.
4. Gear contact is **not** a collision primitive; it is the `Pt_Gear_Contact_*` points plus, per wheel,
   `extras.gear = { radius_m, strut_travel_m, spring_axis: "+Y" }`.

Collision geometry must be low-poly (hull ≤ 200 verts), closed, watertight, no inverted normals, and
must enclose the visual mesh within a stated tolerance (check it; fail the build if a visual vertex is
>`tol` outside `COL_Hull`). Export to `out/<id>_colliders.glb` with `export_extras=True`; the visual
`out/<id>.glb` must not contain any `COL_*`.

## Extras schema

Root node `Aircraft`, `extras.fsim` (a JSON **string**, as the boats do with `physics`/`sections`, parse in
the app):

```
{ "schema": 1, "domain": "aircraft",
  "id", "name",
  "frame": { "forward": "-Z", "right": "+X", "up": "+Y", "units": "m,kg,deg",
             "datum_offset_m": {x,y,z} },          // where the authoring datum sits relative to the CG
  "mass": { "empty_kg", "reference_kg", "max_takeoff_kg",
            "cg_m": {x,y,z},                        // always 0,0,0 after re-basing, kept as a check
            "inertia_kgm2": { "Ixx","Iyy","Izz","Ixz","Ixy","Iyz" },   // full tensor, about the CG, body axes
            "budget": [ {"part","kg","cg_m":{x,y,z}} ... ] },          // what the tensor was computed from
  "dimensions": { "length_m","span_m","height_m","wing_area_m2","mac_m","aspect_ratio" },
  "surfaces": [ { "name":"Wing_L", "kind":"wing|stab_h|stab_v|canard",
                  "area_m2","span_m","mac_m","root_chord_m","tip_chord_m",
                  "incidence_deg","dihedral_deg","sweep_le_deg",
                  "ac_m":{x,y,z} } ... ],
  "controls": [ { "node":"Aileron_L", "kind":"aileron|elevator|rudder|flap|trim|spoiler|slat",
                  "axis":"X", "positive":"trailing_edge_down",
                  "min_deg","max_deg","rest_deg":0,
                  "hinge_m":[{x,y,z},{x,y,z}],           // hinge line end points
                  "area_m2","chord_ratio" } ... ],
  "flap_detents_deg": [0,10,20,30],
  "engines": [ { "node":"Prop_1","kind":"piston_prop|turboprop|jet|electric",
                 "thrust_point":"Pt_Thrust_1","thrust_dir":"-Z",
                 "prop_diameter_m","blades","spin":"cw_from_pilot|ccw_from_pilot","spin_axis":"Z" } ],
  "gear": { "retractable":bool, "configuration":"tricycle|taildragger",
            "legs": [ { "strut":"Gear_Nose","wheel":"Wheel_Nose","contact":"Pt_Gear_Contact_Nose",
                        "radius_m","strut_travel_m","steerable":bool,"steer_max_deg",
                        "retract_axis":"X","retract_deg" } ... ],
            "track_m","wheelbase_m" },
  "canopy": { "node":"Canopy","open_deg":..., "axis":".." },
  "eye": "Pt_Eye",
  "cockpit": { "group":"Cockpit",
               "instruments": [ { "node":"Instr_Airspeed", "quantity":"airspeed_ms", "unit":"kt" } ... ],
               "controls":    [ { "node":"Ctl_Stick", "axis":"X|Z", "min","max","rest","unit" } ... ],
               "switches":    [ { "node":"Sw_Master", "positions":[{ "name","angle_deg" } ...] } ... ],
               "lamps":       [ { "node":"Lamp_GearDown", "material":"Mat_Lamp_GearDown" } ... ] },
  "groups": ["Exterior","Cockpit","Engine_Bay","Gear_Wells"],
  "coverage_table": "README.md#plan-coverage",
  "budgets": { "tris": { "exterior_lod0","cockpit_lod0" }, "texture_mb","file_mb" },
  "bounds_m": { "min":{x,y,z}, "max":{x,y,z} },
  "colliders_file": "<id>_colliders.glb", "colliders_sha256": "...",
  "lods": [ ... ] }
```

Everything numeric is **measured from the geometry or the mass budget by the build script**, not typed
twice (the boats' `physics_extras.py` principle): areas, ACs, hinge lines, bounds, inertia. Inertia:
integrate each budget item (mass at its CG, treated as a solid box of the part's bounding box) with
the parallel-axis theorem; assert it is a physically valid tensor (positive definite, triangle
inequalities).

Why not only what is needed today: USF's `RigidBody.inertia` is a scalar and `Collider` is a single
box. The app will start with those; the full tensor, per-surface data and orientation stay in the file so
the flight model and a later engine need no re-export.

## Isolation from the boat pipeline (mandatory)

Aircraft differ from yachts in nearly every respect that the boat tooling bakes in: lifting surfaces
instead of a hull, control surfaces and engines instead of sails and rig, gear contact instead of
buoyancy sections, a full inertia tensor instead of a waterline, free 6-DoF attitude instead of heel
and trim. The two pipelines must therefore never get mixed:

- **Separate code.** Nothing under `tools/aircraft/` in flying-sim imports from, copies from, or is shared
  with `sailboat-game`. No `build_blend.py`/`export.py`/`meshkit.py` clones that keep boat names or
  concepts (`PIVOTS`, `ROPES`, `REEF_MORPHS`, `section()`, buoyancy, windage, sails, waterline).
- **Separate contract and namespace.** Aircraft contract version lives in `extras.fsim`
  (`"schema": 1`, `"domain": "aircraft"`). Boats use their own contract. A loader or validator must
  reject a file whose `domain` is not what it expects, with a clear message.
- **Separate names.** Node, extras and file names in this pipeline use only aircraft vocabulary and
  the `fsim` namespace; nothing is called `boat`, `hull`, `rig`, `sail`.
- **No shared "common" with boats, and none across aircraft.** There is no `tools/aircraft/common/`.
  Helpers live inside the aircraft's directory (`tools/aircraft/<id>/lib/`). If a helper would be useful
  elsewhere, it stays duplicated; promoting it is a separate, explicit decision (Rule of Two,
  Blueprint §2.3), never a side effect of this task.
- **One pipeline per aircraft, never one pipeline with branches.** Aircraft differ from each other
  as much as they differ from boats, and even two aircraft of the same class differ in the details
  that matter (an F-16 and a Su-27 have different intakes, tails, gear, brakes, wing planforms; a
  Fokker Dr.I and a Bristol F.2B have different wing stacks, struts and wires). A shared "universal
  aircraft" or per-class pipeline with optional blocks and `if aircraft == …` branches is exactly the
  mixing to avoid. Therefore:
  - Every aircraft has its **own self-contained directory** `tools/aircraft/<id>/` with its own generator,
    export and validate scripts, its own node contract (README) and its own `extras.fsim` schema
    with its own version (`"domain": "aircraft"`, `"id": "<id>"`, `"schema": <n>` counted per
    aircraft). The class (jet, biplane, …) is only a free-text label in the README, never a code path.
  - **Code is not shared between aircraft.** No `tools/aircraft/common/`, no imports across aircraft
    directories, no `if id`/`kind` switches, no "optional blocks" inherited from elsewhere. The
    schema of an aircraft contains exactly the parts that aircraft has.
  - **New aircraft = deliberate copy.** Start from a copy of the closest existing aircraft's
    directory (or, for the first one, from scratch) and then change it freely. A bug fix in one
    aircraft is not automatically applied to the others; porting it is a conscious step.
  - Helpers that end up identical in two aircraft are promoted to a shared library only by a
    separate, explicit decision (Rule of Two, Blueprint §2.3), never as a side effect of a task.
  - This task builds the pipeline for **one aircraft only**, the one in the spec table. Do not
    generalise it "for later".
  - The application side follows the same split: one loader and contract test per aircraft
    (`src/aircraft/<id>/`), keyed by `domain`+`id`+`schema`, rejecting any other combination with a
    clear message.

## Pipeline

### The pipeline is a development tool, not part of the product

The pipeline only produces assets. It is never part of the shipped simulator, never imported by
application code and never bundled. Two zones, strictly separate:

```
DEV ONLY (not shipped, outside src/ and public/)
tools/aircraft/<id>/          one self-contained pipeline per aircraft
    README.md                 contract of this aircraft: node names, extras schema, sign
                              conventions, numbers + sources table, class label, how to rebuild
    lib/                      this aircraft's helpers: primitives, mass props, extras writer
    geom.py                   build() → parts, pivots, points, colliders, mass budget, constants
    build.py  export.py  validate.py     (names are free; they belong to this aircraft only)
    reference/                drawings, photos
    out/                      <id>.blend, <id>.glb, <id>_colliders.glb   (build output)

SHIPPED (the only things that reach the final simulator)
public/models/<id>/           <id>.glb and <id>_colliders.glb, copied by export.py. Nothing else:
                              no .blend, no Python, no reference images, no validator.
src/aircraft/<id>/            small runtime loader that reads those glb files (+ its test, which
                              Vitest runs but the bundle never includes)
```

Rules that keep it that way:
- Nothing in `src/` or `public/` imports, requires or references anything under `tools/`. Runtime
  needs only the two `.glb` files; all numbers it uses come from their `extras.fsim`.
- `tools/` is not in `tsconfig.json` `include`, not served by Vite, not listed in `package.json`
  `dependencies`. Blender is an external program, not an npm package. Tool scripts use Python
  (Blender's own) and Node's standard library only; any npm package they would need goes to
  `devDependencies` after the approval block from `../CLAUDE.md`, and is preferably avoided.
- The validate command checks the boundary: no file under `src/` or `public/` contains a
  `tools/` path, and `public/models/<id>/` contains exactly the two expected files.
- Acceptance includes `npm run build`, then confirming `dist/` holds the two `.glb` files and
  no `.blend`, `.py`, `reference/` or `tools/` content. `npm run check` and `npm test` stay green
  (biome already ignores unknown file types; keep tool scripts formatted if they are `.mjs`).
- The runtime loader stays small and boring: parse `extras.fsim`, check `domain`/`id`/`schema`,
  expose nodes by name. No generation, no mesh processing, no Blender-specific logic at runtime.

Everything in the Node contract and Extras schema sections above is the contract of **this**
aircraft. Where it names parts the aircraft does not have, drop them; where it has parts not listed,
add them to its README and schema. Nothing is inherited from another aircraft.

- Run Blender headless with its **own bundled Python** (`blender -b -P …`), using only `bpy`, `bmesh`,
  `mathutils`, `json`, `hashlib` and Blender's bundled numpy. No pip installs, no shapely/scipy/triangle,
  no Docker requirement. Document the Blender version used.
- **No mesh compression** (no meshopt/Draco) in v1: it would add a decoder dependency to the runtime.
  Plain `.glb`. Revisit by a documented decision if size becomes a problem.
- Deterministic: same input → same bytes (sorted node order, fixed seeds), so the colliders checksum
  in extras is meaningful.
- LODs are required at this level of detail: LOD0 is the full model; add LOD1 and LOD2 for the
  exterior (separate meshes `<Part>_LOD1`, `<Part>_LOD2`, distances in `extras.lods`) and a
  reduced `Cockpit` LOD for views from outside. Cockpit instruments with their needles stay intact in
  LOD0 only. State triangle counts per LOD in the README.
- Because the files are big, check that the plain-`.glb` rule still holds: if the size budget cannot
  be met without compression, stop and ask (a decoder is a runtime dependency).

## Validation (must exist and pass)

A single command (e.g. `npm run model:check` calling a small Node or Python script) and a Vitest test
`src/aircraft/<id>/model.test.ts` that load the `.glb` files and fail, **naming the missing/invalid item**, when:

- a required node, pivot `_Mesh` child or `Pt_*` is missing; a pivot has non-identity rest rotation;
- any `COL_*` is in the visual file, or the colliders file has none;
- `extras.fsim` is missing/invalid, `schema` mismatch, `domain` is not `"aircraft"`, `id` is not
  this aircraft's, units mismatch;
- code under `tools/aircraft/<id>/` imports from another aircraft's directory;
- the repo's `tools/aircraft/` contains any import or path reference to `sailboat-game`, or any boat-only
  term from the isolation list (a grep check in the validation command);
- a feature block is present but its nodes are missing (or nodes exist with no block);
- a plan-coverage table row names a node that does not exist, or an `Instr_*`/`Ctl_*`/`Sw_*` node has
  no `extras` range, or a scale is non-monotonic, or a node is outside the `Exterior`/`Cockpit`/
  `Engine_Bay`/`Gear_Wells` groups;
- triangle, texture-memory or file-size budget exceeded;
- symmetric parts differ (mirror error > 1 mm), left/right areas differ;
- `cg_m` ≠ 0 or the inertia tensor is not physically valid;
- control `min/max` do not bracket `rest_deg`, hinge line not on the surface;
- visual mesh vertices outside `COL_Hull` by > tolerance;
- the colliders checksum in extras does not match the colliders file;
- every `COL_*_<shape>` extras can be turned into a valid USF `ColliderData` (shape in the allowed
  set, positive sizes).

## Acceptance

1. `tools/aircraft/<id>/out/<id>.glb` opens in Blender/any glTF viewer: sensible shapes, correct scale
   (span/length match the spec), nose toward −Z, +Y up.
2. A tiny throwaway check (script, not app code) loads the file with Three.js `GLTFLoader`, finds every
   node by name, rotates each control pivot to its `min/max` and confirms the surface moves the right way
   (e.g. positive elevator = trailing edge down), spins the prop about its axis and retracts the gear.
3. Validation command and test pass; `npm test`, lint and typecheck of the repo still pass.
4. README table lists every number and its source; deviations from the spec are listed.
5. Boundary check passes: after `npm run build`, `dist/` contains only this aircraft's shipped
   `.glb` files and none of the tooling (no `.blend`, `.py`, `reference/`, `tools/`).
6. Final report: what was built, polygon counts, node list, extras summary, anything you could not
   verify, and the open questions.

## Out of scope (do not do)

Flight model, aerodynamic coefficients (`aero.json` etc.), engine/thrust curves, input mapping,
camera code, UI/HUD overlays, terrain, sounds, damage models, edits to `vendor/usf`. (Cockpit
interior, instruments, controls and all plan detail ARE in scope: see Level of detail. Making the
instruments move from simulation data is application code, out of scope; the nodes and ranges that
allow it are in scope.)

## Ask me before

Choosing the aircraft if no spec file is given or a required row is empty, adding any dependency, changing the axis convention,
or deciding anything about compression/LOD that increases runtime dependencies.
