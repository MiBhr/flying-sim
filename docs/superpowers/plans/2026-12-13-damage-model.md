# Damage Model Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Aircraft parts break under the loads they carry (ground, obstacles, overstress), leave
the airframe, and fly on as debris, with no crash freeze.

**Architecture:**
- Parts come from the colliders-file primitives, with the mass budget and the aerodynamic surfaces
  assigned to them.
- Strength is 1.5 × the largest load in a set of design conditions, computed at build.
- Every step, `computeLoads` reports the external load per part. A pure check turns these into root
  loads (Newton per part) and breaks.
- `damagedAirframe` derives the airframe that is left. The flight system swaps it in and spawns
  debris entities.
- Contact is one velocity-level solver for ground points and obstacle primitives.

**Tech Stack:** TypeScript, Vitest, three.js / React Three Fiber, USF (`@usf/*`, vendored, not
edited).

**Spec:** `docs/superpowers/specs/2026-12-13-damage-model-design.md` (approved by the owner
2026-12-13). Read it first; this plan argues from it.

## Global Constraints

- Never edit `vendor/usf`. No new npm dependencies.
- Fixed step 1/60 s; everything stable at it.
- Outcomes from loads only: ultimate = 1.5 × limit design load. No speed or angle thresholds.
- Assumed constants are marked `(assumed)` in a comment, with their value:
  - part inertia: a uniform box;
  - propeller strength: its centrifugal load at rated rpm;
  - debris drag: Cd 1.2;
  - foliage drag: 0.5 per m;
  - sleep: after 3 s still;
  - debris limit: 12;
  - obstacle grid cell: 50 m;
  - n_limit: D.VII 6, Łoś 3.5.
- Do not commit; the owner commits on request (CLAUDE.md). Skip every commit step.
- `npm run check` and `npx vitest run` must pass at the end of every task.
- Scenery files (`src/scenery*.ts`, `src/obstacle-limits.ts`, `src/scene.ts`) belong to the
  scenery session until it reports done. Task 12 only reads them, and runs last.

## Review Focus

1. Ordinary use must not break anything: the takeoff run, taxiing over the grass, a 3-point
   landing at 81 km/h, a 2 m/s firm landing, a 4 g pull-up.
   - Expected: no part breaks.
   - Covered: Task 8, phantom-breakage tests.
2. Reset (R) after breakage: the full airframe, no debris, all nodes visible, engines working.
   - Covered: Task 8 and Task 10 tests.
3. A break in the same step as a crash, or several parts at once (a nose-over breaks the propeller
   and the nose): no double removal, mass still positive, no NaN.
   - Covered: Task 7 test "breaking a parent takes its children once".
4. Aircraft whose colliders file has no part primitives (Fokker E.V, Albatros, Bristol: not
   flying today) and `hullValid=false`: no damage model, no crash.
   - Covered: Task 3 test.
5. Debris resting on the ground for a long session: it sleeps and the count stays at most 12.
   - Covered: Task 9 test.

---

### Task 1: Collider primitives from the colliders file

**Files:**
- Modify: `src/flight/glb.ts`, `src/flight/load.ts`
- Create: `src/flight/damage/primitive.ts`
- Test: `src/flight/damage/primitive.test.ts`, extend `src/flight/load.test.ts` (or create it)

**Interfaces:**
- Produces:
  ```ts
  // primitive.ts
  export type PrimitiveShape = 'box' | 'capsule' | 'sphere';
  export interface Primitive {
    readonly name: string;          // part name: 'Wing_Upper_R', 'StabH', 'Nose', 'Prop_1' …
    readonly shape: PrimitiveShape;
    readonly center: Vec3;          // model frame, m (extras.offset)
    readonly rotation: Quat;        // from extras.orientation_deg (XYZ Euler, degrees)
    readonly size: Vec3;            // full extents; capsule: x = diameter, y = length; sphere: x = diameter
  }
  export function signedDistance(p: Primitive, point: Vec3): number; // < 0 inside
  export function contains(p: Primitive, point: Vec3): boolean;
  export function closestPoint(p: Primitive, point: Vec3): Vec3;
  export function corners(p: Primitive): readonly Vec3[];             // box 8; sphere/capsule: 6 axis extremes
  // glb.ts
  export function colliderPrimitives(glb: Glb): readonly Primitive[];  // every COL_<Name>_<shape> but Hull, Bounds
  // load.ts: LoadedAircraftFiles gains `readonly primitives: readonly Primitive[]`
  ```
- **Name parsing:** `COL_Wing_Upper_R_box` → name `Wing_Upper_R`, shape `box`. The capsule's long
  axis is its local Y before rotation: `COL_Fuselage_capsule` has orientation x = 90°, so the
  fuselage lies along Z.

- [ ] **Step 1:** Write the failing tests:
  - `colliderPrimitives` on the real D.VII colliders file (`loadFiles('fokker_d7')` bytes) returns
    9 primitives named `Fuselage, Wing_Upper_R, Wing_Upper_L, Wing_Lower_R, Wing_Lower_L, StabH,
    StabV, Nose, Gear`;
  - `Wing_Upper_R` has center (2.2249, 0.9228, 0.1130) and size (4.45, 0.2302, 1.6) to 1e-4;
  - Łoś returns 13, including `Prop_1`, `Nacelle_L`, `Gear_R`;
  - `signedDistance` on a unit box: −0.5 at the centre, 0.5 at (1,0,0), √0.5−0.5 … (pick corner
    values);
  - a capsule rotated 90° about X contains (0,0,2) when its length is 5;
  - `closestPoint` of an outside point lies on the surface (signedDistance ≈ 0).
- [ ] **Step 2:** Run `npx vitest run src/flight/damage/primitive.test.ts`. Expected: FAIL (module
  missing).
- [ ] **Step 3:** Implement as specified. Box: local-frame clamp. Capsule: segment ± radius.
  Sphere: radius.
- [ ] **Step 4:** Run the tests: PASS. Then `npm run check`.

### Task 2: Structure data (limit load factor)

**Files:**
- Modify: `src/flight/aircraft-data.ts` (type and validation), `src/aircraft/fokker_d7/flight.ts`,
  `src/aircraft/pzl_los/flight.ts`
- Test: `src/flight/aircraft-data.test.ts`

**Interfaces:**
- Produces: `AircraftFlightData.structure?: Sourced & { readonly limitLoadFactor: number }`.
- Values:
  - D.VII: 6, with source "assumed: 1918 Idflieg strength rules for single-seat fighters
    (Bauvorschriften), to be checked against a primary source".
  - Łoś: 3.5, with source "assumed: medium bomber category, to be sourced".
- `validateFlightData` rejects a `limitLoadFactor` that is not finite or is ≤ 1.

- [ ] **Step 1:** Write the failing tests:
  - D.VII data has `structure.limitLoadFactor` 6, and Łoś 3.5;
  - `validateFlightData` throws on `limitLoadFactor: 0.5`.
- [ ] **Step 2:** Run them: FAIL.
- [ ] **Step 3:** Implement.
- [ ] **Step 4:** Run them: PASS, plus `npm run check`.

### Task 3: Parts (ownership, mass, inertia)

**Files:**
- Create: `src/flight/damage/parts.ts`
- Modify: `src/flight/airframe.ts` (field), `src/flight/build.ts` (build call)
- Test: `src/flight/damage/parts.test.ts`

**Interfaces:**
- Consumes: `Primitive`, `contains`, `signedDistance` (Task 1); `fsim.mass.budget` (parsed in
  `fsim.ts`; add the type there if missing:
  `{ part: string; kg: number; cg_m: Vec3; box_m: Vec3 }[]`).
- Produces:
  ```ts
  export interface Part {
    readonly id: string;                 // primitive name, or `Prop_<n>` / `Leg_<index>`
    readonly kind: 'root' | 'wing' | 'stab_h' | 'stab_v' | 'nose' | 'prop' | 'gear' | 'leg';
    readonly parent: string | undefined; // root: undefined
    readonly primitive: Primitive;       // a prop without a COL_ primitive: a disc-sized box (diameter × 0.1 × diameter) at its thrust point
    readonly massKg: number;
    readonly cg: Vec3;                   // model frame
    readonly inertiaBody: Mat3;          // about its own cg (assumed: uniform box of the primitive's size)
    readonly attach: Vec3;               // attachment point (spec §2)
    readonly engineIndex?: number;       // prop and nose/nacelle: the engine they carry
    readonly legIndex?: number;
  }
  export interface PartModel {
    readonly parts: readonly Part[];
    readonly stripPart: readonly number[];  // per airframe.strips index → parts index
    readonly hullPart: readonly number[];
    readonly bodyPart: readonly number[];
    readonly enginePart: readonly number[]; // the engine's mount part (nose/nacelle/root)
    readonly legPart: readonly number[];    // the leg's own part
  }
  export function buildParts(airframe: Airframe, primitives: readonly Primitive[], budget: readonly MassLine[]): PartModel;
  // airframe.ts: Airframe gains `readonly parts: PartModel | undefined` (undefined: no part primitives or !hullValid)
  ```
- **Rules** (spec §1):
  - Kinds by name: `Fuselage` → root; `Wing*` → wing; `StabH*` → stab_h; `StabV*` → stab_v;
    `Nose`, `Nacelle*` → nose; `Prop_*` → prop; `Gear*` → gear.
  - One `leg` part per airframe leg; its parent is the gear part that contains its contact point,
    else root.
  - A prop's parent is the nose or nacelle part nearest its thrust point, else root.
  - Every other part's parent is the root.
  - Strips are owned by surface name first (`Stab_H_*` → the `StabH` part; `Stab_V` → `StabV`;
    `Stab_V_R` → `StabV_R`), else by containment.
  - Mass keywords as in spec §1. Masses sum to `airframe.massKg` within 0.5 % (the budget's
    `reference_kg` vs the mass used: scale every line by `massKg / Σkg`).
  - `attach`: for a wing or stab box, the centre of its face nearest x = 0 (or of the face nearest
    the root primitive, for a box not on the side). For a prop, its thrust point. For a nose, the
    face of its primitive nearest the root's centre. For a gear part or leg, the top of the box or
    the leg's contact + travel.

- [ ] **Step 1:** Write the failing tests:
  - D.VII:
    - 9 primitive parts + 1 prop + 3 legs;
    - Σ mass = `massKg` ± 0.5 %;
    - each strip of surface `Wing_Upper_L` is owned by part `Wing_Upper_L`;
    - every hull point is owned;
    - `Prop_1` has parent `Nose` and mass 15 × scale ± 1 kg;
    - `Wing_Upper_R.attach.x` ≈ 0 (root rib).
  - Łoś: `Prop_1`'s parent is a `Nacelle_*` part; `Wing_R` mass ≈ 1250/2 × scale ± 5 %.
  - An airframe built with `primitives: []` has `parts === undefined` (Review Focus 4).
- [ ] **Step 2:** Run them: FAIL.
- [ ] **Step 3:** Implement `buildParts`; call it in `buildAirframe` with `files.primitives` and the
  budget.
- [ ] **Step 4:** Run them: PASS. Run the full suite (airframe shape changed). `npm run check`.

### Task 4: Contact solver over generic contact points, impulses per point

**Files:**
- Modify: `src/flight/elements/hull-contact.ts`, `src/flight/model.ts`
- Test: `src/flight/elements/hull-contact.test.ts`

**Interfaces:**
- Produces:
  ```ts
  export interface ContactPoint { readonly arm: Vec3; readonly normal: Vec3; readonly depth: number; readonly tag: number; readonly kind: 'hull' | 'obstacle'; readonly index: number }
  export function groundContactPoints(points: readonly Vec3[], k: Kinematics, ground: GroundFn, skip: ReadonlySet<number>, dtS: number, tag: (i: number) => number): ContactPoint[];
  export function solveContacts(points: readonly ContactPoint[], k: Kinematics, step: HullStep): {
    forceWorld: Vec3; torqueWorld: Vec3; contacts: readonly Contact[];
    /** Impulse ÷ dt per contact point, world, same order as `points`. */
    readonly pointForces: readonly Vec3[];
  };
  // hullContactForce keeps its signature (wrapper: groundContactPoints + solveContacts) so the Bullet tests stay
  ```
- `depth < 0` is the speculative gap, as now. `tag` is the owning part index (−1 when none).

- [ ] **Step 1:** Write the failing test: two hull points under a resting cube; `solveContacts`
  `pointForces` sum to `forceWorld` (1e-6), and each is ≈ half the weight.
- [ ] **Step 2:** Run it: FAIL.
- [ ] **Step 3:** Refactor (no behaviour change).
- [ ] **Step 4:** Run all `hull-contact` tests: PASS. The Bullet scenarios must stay within their
  bounds.

### Task 5: External load per part in `computeLoads`

**Files:**
- Modify: `src/flight/model.ts`
- Test: `src/flight/model.test.ts`

**Interfaces:**
- Consumes: `PartModel` (Task 3), `solveContacts.pointForces` (Task 4).
- Produces: `Loads.partLoads: readonly PartLoad[] | undefined`, where
  `interface PartLoad { readonly forceBodyN: Vec3; readonly torqueBodyNm: Vec3 }` is the external
  force on the part and its moment about the centre of mass, body frame, indexed like
  `airframe.parts.parts`. Contributions:
  - strips (aero, per strip);
  - body elements;
  - engines (thrust, torque) to their mount part;
  - legs (leg force) to their leg part;
  - hull and obstacle point forces to their owner.
  Σ over parts = total load (excluding gravity).

- [ ] **Step 1:** Write the failing test: D.VII in cruise. Σ `partLoads` forces = `forceWorld` in
  body (1e-6 relative); the `Wing_Upper_R` part's force `.y` > 0; and `partLoads` is undefined for
  an airframe without parts.
- [ ] **Step 2:** Run it: FAIL.
- [ ] **Step 3:** Implement (accumulate alongside the existing per-source `credit`).
- [ ] **Step 4:** Run it: PASS. Full suite.

### Task 6: Strength from design conditions

**Files:**
- Create: `src/flight/damage/strength.ts`
- Test: `src/flight/damage/strength.test.ts`

**Interfaces:**
- Consumes: `computeLoads` and `PartLoad` (Task 5), `solveLevelFlight` (`trim.ts`),
  `rootLoad` (below).
- Produces:
  ```ts
  export interface Strength { readonly forceN: number; readonly momentNm: number } // ultimate, at attach
  /** Load at the part's attachment: Newton for the part alone (spec §3). */
  export function rootLoad(part: Part, ext: PartLoad, accelBody: Vec3, alphaBody: Vec3, omegaBody: Vec3, gravityBody: Vec3): { forceN: Vec3; momentNm: Vec3 };
  export function partStrengths(airframe: Airframe, data: AircraftFlightData): readonly Strength[]; // memoised per airframe; root: Infinity
  ```
- **Conditions** (spec §2):
  - (a) level-flight trim at `data.cruiseKmh`, every part's root load × n_limit (as at n g, the
    inertia scales the same way);
  - (b) at V_A = V_stall·√n_limit (V_stall from `published` `stall` if any, else from the trim
    solver's CLmax), the part's own control at full deflection, from the trimmed state;
  - (c) part weight × n_limit on each body axis, as force and as moment about the attachment;
  - (d) legs: `leg.ultimateLoadN` as force, moment Infinity;
  - (e) props: centrifugal load at rated rpm, `m_prop · ω² · (D/4)` (assumed, half blade mass at
    a quarter diameter).

  Ultimate = 1.5 × the maximum over the conditions, per component. Floor: at least condition (c).
- `rootLoad` uses the transfer `M_attach = M_cg − (attach − cg_aircraft) × F` for the external
  part, minus the part's inertial force `m·(a_cg + α×r + ω×(ω×r) − g)` acting at the part's cg,
  minus the inertial moment `I_part·α + ω×(I_part·ω)`.

- [ ] **Step 1:** Write the failing tests:
  - for every D.VII and Łoś part, condition (a)'s root load at n_limit is below its strength, and
    at 1.05 × n_ult it is above (force or moment);
  - `rootLoad` of a part at rest in 1 g on the ground with no external load gives
    `forceN = m·g` (upward reaction needed = weight; sign: the load the attachment carries);
  - the prop's strength is finite and above its weight × n_limit.
- [ ] **Step 2:** Run them: FAIL.
- [ ] **Step 3:** Implement.
- [ ] **Step 4:** Run them: PASS.

### Task 7: Break check and the damaged airframe

**Files:**
- Create: `src/flight/damage/break.ts`, `src/flight/damage/damaged-airframe.ts`
- Test: `src/flight/damage/break.test.ts`, `src/flight/damage/damaged-airframe.test.ts`

**Interfaces:**
- Produces:
  ```ts
  /** Parts whose root load exceeds their strength this step, with their descendants; each once, parents first. */
  export function breaksThisStep(model: PartModel, strengths: readonly Strength[], roots: readonly { forceN: Vec3; momentNm: Vec3 }[], broken: ReadonlySet<string>): readonly string[];
  export interface Damaged { readonly airframe: Airframe; readonly cgShiftBody: Vec3 } // shift from the base airframe's origin
  /** Pure, memoised per base airframe + sorted broken ids. */
  export function damagedAirframe(base: Airframe, broken: ReadonlySet<string>): Damaged;
  export function descendants(model: PartModel, id: string): readonly string[];
  ```
- `damagedAirframe` removes the broken parts':
  - strips, hull points, body elements;
  - engines: they stay in the array with a `broken: true` flag (indexes stable for subsystems).
    Add `readonly broken?: boolean` to `EngineElement`; `computeLoads` gives a broken engine no
    thrust and no torque.
  - legs.

  It recomputes `massKg`, the cg, and `inertiaBody` (parallel axis over the remaining parts,
  using their `inertiaBody` and `cg`). It shifts every model-frame position by −Δcg, including
  `parts` primitives, `attach` and `nodes`. `airframe.parts` keeps every part, with broken ones
  marked: `PartModel.broken: ReadonlySet<string>`.

- [ ] **Step 1:** Write the failing tests:
  - breaking `Wing_Upper_L` on the D.VII:
    - mass drops by that part's mass;
    - no strip with surface `Wing_Upper_L` remains;
    - the cg moves toward +x (right);
    - the `Wing_Upper_R` strip points shift by exactly −Δcg;
  - breaking `Nose` takes `Prop_1` (descendants), and engine 0 has `broken: true`;
  - `breaksThisStep` returns `['Nose', 'Prop_1']` once when both exceed in the same step
    (Review Focus 3);
  - the memo returns the same object for the same set.
- [ ] **Step 2:** Run them: FAIL.
- [ ] **Step 3:** Implement.
- [ ] **Step 4:** Run them: PASS.

### Task 8: Flight system integration, crash without freeze

**Files:**
- Modify: `src/flight/state.ts`, `src/flight/system.ts`, `src/flight/status.ts`,
  `src/flight/model.ts`, `src/flight/subsystems/piston-engine.ts` (a broken engine stops), the
  spec `docs/superpowers/specs/2026-12-09-flight-model-design.md` §6.9
- Test: `src/flight/system.test.ts`, `src/flight/status.test.ts`,
  `src/flight/damage/scenarios.test.ts` (new, headless)

**Interfaces:**
- Consumes: Tasks 3–7.
- Produces:
  - `AircraftStateData.damage: { readonly broken: readonly string[]; readonly cgShiftBody: Vec3; readonly loadShare: readonly { id: string; share: number }[] }`,
    where `loadShare` is the top 5 by max(|F|/F_ult, |M|/M_ult), for the HUD.
  - `FlightSystem.lastBreaks(): readonly { id: string; poseWorld: { position: Vec3; rotation: Quat }; velocity: Vec3; angularVelocity: Vec3 }[]`,
    the parts that broke in the last step, for the debris system (Task 9).
  - `CrashReason`: `'airframe_impact' | 'collision'` only (`gear_overload` and `gear_up_landing`
    removed).
- **Flow in `fixedUpdate`:**
  1. Use the current damaged airframe (memoised from `state.damage.broken`).
  2. Compute the loads.
  3. Compute the root loads from this step's accelerations (`a = F/m + g`, α from
     `angularAccelerationWorld`).
  4. `breaksThisStep`.
  5. If any part broke: record it, compute the new damaged airframe, move the entity position by
     `R·(Δcg_new − Δcg_old)`, set velocity v + ω × that offset, and recompute the loads with the
     new airframe for this step's forces.
- `status.ts`: crashed `airframe_impact` when the root part's load (condition (c) for the whole
  aircraft: n_ult × weight, compared with the fuselage's contact force) is exceeded. Remove the
  hull 2 m/s, gear-overload and gear-up rules. Remove `crash.airframeImpactMs` and `gearSinkMs`
  from the data, unless `gearSinkMs` is still used for leg strength: keep that one.
- Crashed: no `kinematic` freeze; commands replaced by `NO_COMMANDS` (throttle 0, magnetos off).
- **Sleep:** when |v| < 0.05 m/s and |ω| < 0.05 rad/s for 3 s after a crash, set the body
  `kinematic` (assumed).
- Reset restores `damage` to empty and the base airframe.

- [ ] **Step 1:** Write the failing headless tests (`createHeadlessFlight`, with scripts from this
  session's landing and takeoff runs):
  - phantom guards (none breaks anything, `damage.broken` empty, never crashed):
    - takeoff run 30 s with 15 % forward stick and 20 % right aileron from 40 km/h;
    - scripted landing (idle, 100 km/h approach, flare at 4 m, hold-off) touching down at
      ≈ 81 km/h;
    - `touchdown(2)` sink;
    - a 4 g pull-up from cruise (stick back until the load factor reads 4, hold 1 s);
  - breaks:
    - `touchdown(4.5)` breaks at least one leg part and is not crashed by that alone within 1 s;
    - a 20° bank wingtip strike at 15 m/s (hull-only start, as in `hull-contact.test.ts`, but
      through the flight system) breaks a left wing part;
    - a nose-over at 20 m/s with the engine at full power breaks `Prop_1`;
    - a pull to ≥ 10 g at 250 km/h (stick full back) breaks a wing;
  - after a break, R restores an empty `broken` and full mass (Review Focus 2);
  - status tests updated to the new rules.
- [ ] **Step 2:** Run them: FAIL.
- [ ] **Step 3:** Implement. Amend spec §6.9 (crash rules, no freeze) with an *Amended 2026-12-13
  (owner)* note.
- [ ] **Step 4:** Run them: PASS. Full suite and `npm run check`.

### Task 9: Debris bodies

**Files:**
- Create: `src/flight/damage/debris.ts` (pure: spawn spec, drag, contact points),
  `src/flight/damage/debris-system.ts` (ECS)
- Modify: `src/main.tsx` (register the system after the flight system), `src/scene.ts` only if a
  component must be registered (prefer the new file)
- Test: `src/flight/damage/debris.test.ts`

**Interfaces:**
- Consumes: `FlightSystem.lastBreaks()` (Task 8), `solveContacts` and `groundContactPoints`
  (Task 4), `Part` (Task 3).
- Produces:
  - `Debris` component `{ partId: string; aircraft: string; restS: number }`.
  - `createDebrisSystem(o: { airframe: () => Airframe /* base */; flight: FlightSystem; ground: GroundFn; gravity: Vec3; obstacles?: ObstacleField }): System`.
  - Entities with `LocalTransform`, `RigidBody` (mass, inertia 1), `Forces`, `Debris`, and
    `Renderable { kind: 'debris' }`.
- **Per step:**
  - contact on the part's hull points, or its primitive corners when it has fewer than 4;
  - plate drag `½ρV²·1.2·A_proj` (assumed) at the cg against the velocity;
  - torque written as angular acceleration (the §5.4 adapter);
  - sleep after 3 s still (`kinematic`);
  - at most 12 debris; the oldest sleeping one is destroyed first, else the oldest;
  - all destroyed on reset (listen to the flight state's reset: `damage.broken` becomes empty).

- [ ] **Step 1:** Write the failing tests (headless world with the debris system and a fake
  `lastBreaks`):
  - a dropped `Wing_Upper_L` from 5 m comes to rest within 10 s without rising above 5 m (energy
    check);
  - 15 spawns leave 12 entities;
  - a reset removes all of them.
- [ ] **Step 2:** Run them: FAIL.
- [ ] **Step 3:** Implement.
- [ ] **Step 4:** Run them: PASS.

### Task 10: Rendering: hide broken parts, draw debris

**Files:**
- Modify: `src/aircraft/use-animation.ts` (shared by every aircraft renderer), `src/renderers.tsx`
- Create: `src/aircraft/damage-visuals.ts` (pure: node → part by bbox centre in primitive),
  `src/aircraft/debris-renderer.tsx`
- Test: `src/aircraft/damage-visuals.test.ts`

**Interfaces:**
- Consumes: `Part.primitive` (model frame), `AircraftStateData.damage`, the `Debris` component.
- Produces:
  ```ts
  /** For each part id, the Exterior/Engine_Bay mesh nodes whose bounding-box centre (model frame) lies in its primitive; nodes in none are omitted. */
  export function nodesByPart(nodes: readonly { name: string; centre: Vec3 }[], parts: readonly Part[]): ReadonlyMap<string, readonly string[]>;
  ```
- `useAircraftAnimation` (or a sibling hook it calls):
  - hides the nodes of `damage.broken`;
  - offsets the model root by `−cgShiftBody`;
  - restores both on reset.
- The debris renderer clones the part's nodes once per debris entity (meshes share geometry and
  material) under a group placed at the debris pose, the part's cg as origin.

- [ ] **Step 1:** Write the failing test: D.VII `nodesByPart` puts `Wing_Upper_L`,
  `Wing_Upper_L_Markings` and `Aileron_Upper_L_Hinge` under `Wing_Upper_L`, `Prop_1` under
  `Prop_1`, and `Stab_H_L` under `StabH`. Feed it the node centres read from the GLB in the test
  (`nodePositions` plus mesh bounds via `meshPositions`).
- [ ] **Step 2:** Run it: FAIL.
- [ ] **Step 3:** Implement.
- [ ] **Step 4:** Run it: PASS.
- [ ] **Step 5:** Browser check (`preview_start` "dev", `?aircraft=fokker_d7&start=ground`):
  - script a nose-over with full throttle and full forward stick: the propeller disappears from
    the aircraft and a propeller debris falls;
  - R restores everything;
  - no console errors;
  - take a screenshot.

### Task 11: HUD

**Files:**
- Modify: `src/main.tsx` (status line), `src/hud/engine-panel.tsx` (or the engine HUD file),
  the telemetry panel file
- Create: `src/hud/damage-view.ts` (pure)
- Test: `src/hud/damage-view.test.ts`

**Interfaces:**
- Produces:
  - `damageView(damage, parts): { lost: string; nearest: readonly { label: string; percent: number }[] }`;
  - labels: `Wing_Upper_L` → "upper wing L", `StabH` → "tailplane", `StabV` → "fin",
    `Prop_1` → "propeller 1", `Nose` → "engine mount", `Leg_0` → "gear L", and so on.
- The status line:
  - "crashed — airframe impact · lost: upper wing L, propeller 1";
  - in flight with losses: "flying · lost: …".
- Engine panel: "BROKEN" when the engine is broken.
- Telemetry: a "Damage" block with the top 5 `loadShare` entries in percent.

- [ ] **Step 1:** Write the failing tests for `damageView` labels and ordering.
- [ ] **Step 2:** Run them: FAIL.
- [ ] **Step 3:** Implement.
- [ ] **Step 4:** Run them: PASS. Browser check the texts after a nose-over.

### Task 12: Obstacles (after the scenery session is done)

**Files:**
- Create: `src/flight/obstacles/field.ts` (primitives + grid),
  `src/flight/obstacles/collide.ts` (box–box SAT, box/sphere/capsule vs capsule, closest points),
  `src/flight/obstacles/from-scenery.ts` (adapter over the scenery placement data)
- Modify: `src/flight/model.ts` (obstacle contact points in the solve, crown drag on strips),
  `src/flight/system.ts` and the debris system (pass the field), `src/main.tsx`
- Test: `src/flight/obstacles/*.test.ts`, a scenario in `src/flight/damage/scenarios.test.ts`

**Interfaces:**
- Produces:
  ```ts
  export type Obstacle =
    | { readonly kind: 'box'; readonly center: Vec3; readonly rotation: Quat; readonly size: Vec3 }        // building, rigid
    | { readonly kind: 'trunk'; readonly base: Vec3; readonly heightM: number; readonly radiusM: number }   // vertical capsule, rigid
    | { readonly kind: 'crown'; readonly center: Vec3; readonly radii: Vec3 };                            // ellipsoid, soft
  export interface ObstacleField { near(minWorld: Vec3, maxWorld: Vec3): readonly Obstacle[] } // uniform grid, cell 50 m (assumed)
  export function obstacleField(obstacles: readonly Obstacle[]): ObstacleField;
  export function obstaclesFromScenery(/* the scenery module's placement output */): readonly Obstacle[];
  /** Contacts of one part primitive (world pose) with one rigid obstacle: world point, normal out of the obstacle, depth > 0. */
  export function collide(primitive: Primitive, poseWorld: { position: Vec3; rotation: Quat }, o: Obstacle): readonly { point: Vec3; normal: Vec3; depth: number }[];
  ```
- `computeLoads` gains `obstacles?: ObstacleField`, which is queried with the aircraft's bounds.
  - Rigid contacts are added as `ContactPoint`s (kind `obstacle`, tag = part).
  - Crown drag: for each strip whose point lies inside a crown,
    `½ρV²·0.5·(path length in the crown ≈ its chord-wise crossing, use 2·radius)·chord·Δspan`
    (assumed: Cd_foliage 0.5 per m) against the strip's velocity, credited to the strip's part.
- `CollisionEvent`/`collision` crash reason: set when the root part's obstacle contact load
  exceeds its strength.

- [ ] **Step 1:** Write the failing tests:
  - collide: a box penetrating a trunk by 0.1 m gives a contact with depth 0.1 ± 0.01 and a
    horizontal normal;
  - two overlapping boxes give the deepest-vertex contact;
  - the grid `near` returns only obstacles in range;
  - scenario: the D.VII at 100 km/h, wings level, flown so the left lower wing meets a trunk
    placed 3 m left of the track breaks `Wing_Lower_L` (or `Wing_Upper_L`) and not the right wing;
  - scenario: flying through a crown at 100 km/h slows the aircraft and breaks nothing; at
    250 km/h through a dense crown it may break: assert only that the loads are finite.
- [ ] **Step 2:** Run them: FAIL.
- [ ] **Step 3:** Implement. Read the scenery's exported placement types first.
- [ ] **Step 4:** Run them: PASS.

### Task 13: Docs and final checks

**Files:** `README.md` (damage behaviour, R reset), spec §6.9 (if not done in Task 8)

- [ ] **Step 1:** Update the docs.
- [ ] **Step 2:** `npm run check` and `npx vitest run`: all pass.
- [ ] **Step 3:** Browser walk-through in the D.VII:
  - a normal takeoff and landing break nothing;
  - a wingtip strike breaks the wing and the wreck rolls;
  - a hard pull-up folds the wings;
  - a tree hit breaks the wing;
  - R resets;
  - take screenshots.
