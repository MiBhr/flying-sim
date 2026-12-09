# Flight Model Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace the hovering placeholder with one generic, data-driven flight model: every aircraft flies from its own `.glb` `extras.fsim` plus a small flight data file, with engines that start and stop, controls that move surfaces, gear, ground contact and crashes.

**Architecture:** Pure TypeScript in `src/flight/` as a pipeline of layers (commands → cockpit controls → subsystems → elements → forces), §5.2 of the spec. Aerodynamics by strip theory per panel of `fsim.surfaces`. Small orthogonal state machines (engine, gear, status) plus continuous state, composed from subsystems by `kind`. Forces go to USF `Forces`; a torque adapter makes the scalar-inertia integrator behave like a full tensor.

**Tech Stack:** TypeScript 6 (strict, `exactOptionalPropertyTypes`, `noUncheckedIndexedAccess`), USF 0.6.3 (`@usf/core`, `@usf/world`, `@usf/physics`, `@usf/runtime`, `@usf/input`, `@usf/render`), React 19 + @react-three/fiber for rendering only, Vitest 5, Biome 2.

**Spec:** `docs/superpowers/specs/2026-12-09-flight-model-design.md` (read it first; section numbers below refer to it).

## Global Constraints

- No new dependency in `package.json` (root `../CLAUDE.md`; spec §3 anti-goals).
- Never edit anything under `vendor/usf` (repo `CLAUDE.md`).
- `src/flight/**` imports no DOM, no `three`, no `react`, no `@react-three/*`, no `@usf/render`, no `@usf/ui` (USF A-6; spec §5.1). It may import `@usf/core`, `@usf/world`, `@usf/physics`, `@usf/runtime` (types), `@usf/input` (types).
- Body frame = model frame: forward −Z, right +X, up +Y, metres, kg; fsim degrees are converted to radians at the boundary (`fsim.ts`, `aircraft-data.ts`); everything inside `src/flight` is SI with radians.
- All fsim points (`ac_m`, node positions, hull vertices) are in the model frame whose origin is the centre of mass; node positions are composed through every ancestor including the root `Aircraft` node (verified: `pzl_los` `Pt_AC_Wing` composes to `(0, 0.0884, −0.4025)`, equal to the wing panels' `ac_m.y/z`).
- Tests: `src/**/*.test.ts`, colocated, Vitest in Node. Reading files in tests uses the existing untyped dynamic import of `'node:fs'` (pattern in `src/aircraft/pzl_los/model.test.ts`), because the repo has no Node types.
- Fixed step `dt = 1/60` s as in `src/main.tsx`, in the app and in every headless test.
- Every value in a flight data file carries a source string (spec §6.7); no invented published figures (spec §3 goal 2).
- Calibration multipliers stay within [0.7, 1.4]; only `cd0`, `cl_max`, `power`, `prop_efficiency` (spec §6.8).
- Checkpoint after every task: `npm run check` and `npm test` green (except the known red hull tests, Task 12). **Commit only when the owner asks** (repo `CLAUDE.md`); when committing, `git add` the task's files by name: the working tree holds unrelated uncommitted work, never `git add -A` or `git add .`.

## Review Focus

1. **Zero airspeed** (aircraft at rest, engine starting, tail slide): α and β are undefined; every element must return zero aerodynamic force, never NaN. Test in Task 7 and Task 13.
2. **Any attitude and angle** (inverted, α = ±180°, spins): section coefficients continuous and finite over the full circle. Test in Task 7.
3. **Altitude outside 0–20 km** (below sea level on low terrain, zoom climbs): ISA clamps, no NaN. Test in Task 2.
4. **Shaft at 0 rpm** (engine off, starting from rest): power/ω division; torque must stay finite and the propeller must start turning under the starter. Test in Task 9.
5. **Reset after a crash, repeated reset, reset in flight**: every piece of state (rpm, engine state, gear, downwash, lever positions, status, body velocity, kinematic flag) returns to the start. Test in Task 15.

---

### Task 1: Vector/matrix helpers and the inertia adapter

**Files:**
- Create: `src/flight/math.ts`, `src/flight/inertia.ts`
- Test: `src/flight/math.test.ts`, `src/flight/inertia.test.ts`

**Interfaces:**
- Produces (`math.ts`): `type Mat3 = readonly [number, number, number, number, number, number, number, number, number]` (row-major); `vec3Sub(a, b)`, `vec3Scale(v, k)`, `vec3Dot(a, b)`, `vec3Cross(a, b)`, `vec3Length(v)`, `vec3Normalize(v)` (returns `VEC3_ZERO` for zero length), `mat3MulVec3(m, v)`, `mat3Mul(a, b)`, `mat3Transpose(m)`, `mat3Inverse(m)` (throws on |det| < 1e-12), `mat3FromQuat(q)`, `quatConjugate(q)`, `bodyToWorld(rotation, v)`, `worldToBody(rotation, v)`; constants `FORWARD = {0,0,-1}`, `RIGHT = {1,0,0}`, `UP = {0,1,0}`. Reuse `vec3Add`, `quatRotateVec3`, `quatMultiply` from `@usf/core`; do not duplicate them.
- Produces (`inertia.ts`): `inertiaTensor(i: { Ixx, Iyy, Izz, Ixy, Ixz, Iyz }): Mat3` (off-diagonals `−Ixy` etc., fsim convention); `angularAccelerationWorld(inertiaBody: Mat3, rotation: Quat, torqueWorld: Vec3, omegaWorld: Vec3, rotorMomentumWorld: Vec3): Vec3` = `I_w⁻¹ (τ − ω × (I_w ω + H))`, `I_w = R I Rᵀ` (spec §5.4).

- [ ] **Step 1: Write failing tests**

```ts
it('inertiaTensor negates products', () => {
  expect(inertiaTensor({ Ixx: 1, Iyy: 2, Izz: 3, Ixy: 0.1, Ixz: 0.2, Iyz: 0.3 }))
    .toEqual([1, -0.1, -0.2, -0.1, 2, -0.3, -0.2, -0.3, 3]);
});
it('isotropic body: α = τ / I', () => {
  const a = angularAccelerationWorld(inertiaTensor({ Ixx: 4, Iyy: 4, Izz: 4, Ixy: 0, Ixz: 0, Iyz: 0 }),
    QUAT_IDENTITY, { x: 8, y: 0, z: 0 }, VEC3_ZERO, VEC3_ZERO);
  expect(a.x).toBeCloseTo(2, 12);
});
it('principal axes rotated 90° about Y: torque about world X acts on body Z', () => {
  // Ixx=1, Izz=10; body rotated +90° about Y maps body Z onto world X
  const a = angularAccelerationWorld(inertiaTensor({ Ixx: 1, Iyy: 5, Izz: 10, Ixy: 0, Ixz: 0, Iyz: 0 }),
    quatFromAxisAngle({ x: 0, y: 1, z: 0 }, Math.PI / 2), { x: 10, y: 0, z: 0 }, VEC3_ZERO, VEC3_ZERO);
  expect(a.x).toBeCloseTo(1, 9);
});
it('gyroscopic: spinning rotor H along −Z, pitch rate about X gives yaw acceleration', () => {
  const I = inertiaTensor({ Ixx: 2, Iyy: 2, Izz: 2, Ixy: 0, Ixz: 0, Iyz: 0 });
  const a = angularAccelerationWorld(I, QUAT_IDENTITY, VEC3_ZERO, { x: 1, y: 0, z: 0 }, { x: 0, y: 0, z: -3 });
  // −ω × H = −(1,0,0)×(0,0,−3) = −(0,3,0) → α = (0,−1.5,0)
  expect(a).toEqual({ x: 0, y: -1.5, z: 0 });
});
it('mat3Inverse(m)·m = identity for the pzl_los tensor', () => { /* Ixx 45279.8, Iyy 89105.9, Izz 49641.3, Iyz 2362.75 */ });
```

Plus `math.test.ts`: cross product handedness (`RIGHT × UP = {0,0,1}`), `worldToBody(q, bodyToWorld(q, v)) ≈ v`, `mat3FromQuat` agrees with `quatRotateVec3` on three axes.

- [ ] **Step 2: Run** `npx vitest run src/flight/math.test.ts src/flight/inertia.test.ts` → FAIL (modules missing).
- [ ] **Step 3: Implement** both modules as specified in Interfaces.
- [ ] **Step 4: Run** the same command → PASS; `npm run check` → clean.
- [ ] **Step 5: Checkpoint** (commit only if the owner asked).

### Task 2: ISA atmosphere

**Files:** Create `src/flight/atmosphere.ts`; Test `src/flight/atmosphere.test.ts`

**Interfaces:**
- Produces: `interface Air { readonly temperatureK: number; readonly pressurePa: number; readonly densityKgM3: number; readonly speedOfSoundMs: number }`; `isa(altitudeM: number): Air`. ISA 1976: troposphere lapse −0.0065 K/m to 11 000 m, isothermal 216.65 K to 20 000 m; below 0 m the troposphere formula continues down to −1000 m; altitude is clamped to [−1000, 20 000].

- [ ] **Step 1: Failing tests** (`toBeCloseTo` with relative tolerance 1e-3):
  - `isa(0)`: 288.15 K, 101 325 Pa, 1.2250 kg/m³, 340.29 m/s
  - `isa(11000)`: 216.65 K, 22 632 Pa, 0.36392 kg/m³
  - `isa(20000)`: 216.65 K, 5474.9 Pa, 0.08803 kg/m³
  - `isa(25000)` equals `isa(20000)`; `isa(-2000)` equals `isa(-1000)`; all fields finite.
- [ ] **Step 2: Run** `npx vitest run src/flight/atmosphere.test.ts` → FAIL.
- [ ] **Step 3: Implement** `isa`.
- [ ] **Step 4: Run** → PASS.
- [ ] **Step 5: Checkpoint.**

### Task 3: GLB reading

**Files:** Create `src/flight/glb.ts`; Test `src/flight/glb.test.ts`

**Interfaces:**
- Produces: `interface Glb { readonly json: GltfJson; readonly bin: Uint8Array | undefined }` (`GltfJson`: the subset with `nodes`, `meshes`, `accessors`, `bufferViews`, `scenes`, `scene`); `readGlb(bytes: Uint8Array): Glb` (magic `glTF`, version 2, JSON chunk then optional BIN chunk; throws with a message naming the problem); `nodePositions(json: GltfJson): ReadonlyMap<string, Vec3>` (every named node, origin composed through all ancestors' TRS); `meshPositions(glb: Glb, nodeName: string): readonly Vec3[]` (POSITION accessor, float32, honours `byteStride`, transformed by the node's composed TRS, deduplicated at 1e-5 m).
- Test helper (new, `src/flight/test-files.test-helpers.ts`): `readPublicFile(path: string): Promise<Uint8Array>` using the untyped `'node:fs'` import pattern; `AIRCRAFT_IDS = ['albatros_b2','bristol_f2b','fokker_d7','fokker_ev_stec','pzl_los'] as const`.

- [ ] **Step 1: Failing tests**
  - all five `<id>.glb` and `<id>_colliders.glb` parse; `bin` is defined for both.
  - `nodePositions` of `pzl_los`: `Pt_AC_Wing` ≈ `(0, 0.08835, −0.40247)` (±1e-4); `Pt_Gear_Contact_Main_L.x ≈ −Pt_Gear_Contact_Main_R.x`.
  - `meshPositions(colliders of fokker_d7, 'COL_Hull')` has 128 points (unique); `pzl_los` 115.
  - a 12-byte buffer with wrong magic throws `/not a glTF binary/`.
- [ ] **Step 2: Run** `npx vitest run src/flight/glb.test.ts` → FAIL.
- [ ] **Step 3: Implement.** Compose TRS with `transformCompose` from `@usf/core` if it fits, otherwise via quaternions; node `matrix` is not used by these files (assert absent, throw if present).
- [ ] **Step 4: Run** → PASS.
- [ ] **Step 5: Checkpoint.**

### Task 4: fsim physics parser and aircraft file loading

**Files:** Create `src/flight/fsim.ts`, `src/flight/load.ts`; Test `src/flight/fsim.test.ts`, `src/flight/load.test.ts`

**Interfaces:**
- Produces (`fsim.ts`): `parsePhysicsFsim(rootExtras: unknown): FsimPhysics` — generic (any `id`), checks `domain === 'aircraft'`, `schema === 1`, frame, and the fields below; angles converted to radians; throws `Error('fsim.<path> …')` naming the field.
  ```ts
  interface FsimPhysics {
    id: string; name: string;
    mass: { emptyKg; referenceKg; maxTakeoffKg; inertia: { Ixx; Iyy; Izz; Ixy; Ixz; Iyz } };
    dimensions: { spanM; wingAreaM2; macM; aspectRatio; gapM?: number; staggerM?: number };
    surfaces: readonly FsimSurface[];   // name, kind 'wing'|'stab_h'|'stab_v', areaM2, spanM (semi-span), macM, rootChordM, tipChordM, incidenceRad, dihedralRad, sweepLeRad, ac: Vec3
    controls: readonly FsimControl[];   // node, kind 'aileron'|'elevator'|'rudder'|'flap'|'trim_tab', surface, commandSign: 1|-1, positive, minRad, maxRad, restRad, hinge: [Vec3, Vec3], areaM2, chordRatio
    engines: readonly FsimEngine[];     // node, kind 'piston_prop'|'turboprop'|'jet'|'electric', thrustPoint (node name), thrustDir '-Z', propDiameterM, blades, spinSign: 1|-1, spinAxis 'Z', disc?: string
    gear: { retractable: boolean; configuration: string; legs: readonly FsimGearLeg[] }; // contact (node name), radiusM, strutTravelM, steerable, kind 'wheel'|'tail_wheel'|'skid', castering, retract?: { node, axis, retractedRad }
    slats?: { kind: 'automatic'; nodes: readonly string[] };
    boundsM: { min: Vec3; max: Vec3 };
    colliders: { hullToleranceM: number };
  }
  ```
- Produces (`load.ts`): `interface LoadedAircraftFiles { fsim: FsimPhysics; nodes: ReadonlyMap<string, Vec3>; hull: readonly Vec3[]; hullValid: boolean }`; `parseAircraftFiles(model: Uint8Array, colliders: Uint8Array): LoadedAircraftFiles` (finds the node whose `extras.fsim` exists; `hullValid` = every hull point inside `boundsM` widened by `hullToleranceM`, spec §6.9); `fetchAircraftFiles(id: string): Promise<LoadedAircraftFiles>` (browser `fetch` of `/models/<id>/<id>.glb` and `_colliders.glb`; logs `console.warn` when `!hullValid`).

- [ ] **Step 1: Failing tests**
  - all five aircraft parse; `fokker_d7` has 4 `wing` surfaces and `dimensions.gapM ≈ 1.4295`; `pzl_los` has 2 engines, `gear.retractable === true`, `slats.nodes.length === 4`, 2 `stab_v`.
  - `fokker_d7` `Wing_Upper_R.incidenceRad ≈ 1.6°` in radians.
  - removing `mass.inertia_kgm2.Ixz` throws `/fsim\.mass\.inertia_kgm2\.Ixz/`.
  - `hullValid` is **false** for all five today (spec §6.9 note) — this test asserts the current value and its name says so: `'hull validation reports the known export bug (flip to true after re-export)'`.
- [ ] **Step 2: Run** `npx vitest run src/flight/fsim.test.ts src/flight/load.test.ts` → FAIL.
- [ ] **Step 3: Implement.** Field names in fsim are snake_case (see spec §2 and the dumps in `tools/aircraft/fokker_ev_stec/README.md` "extras.fsim"); `gear.legs[].kind` absent means `'wheel'`.
- [ ] **Step 4: Run** → PASS.
- [ ] **Step 5: Checkpoint.**

### Task 5: Flight data type, validator, and the first two data files

**Files:** Create `src/flight/aircraft-data.ts`, `src/aircraft/fokker_d7/flight.ts`, `src/aircraft/pzl_los/flight.ts`, `src/aircraft/flight-data.ts`; Test `src/flight/aircraft-data.test.ts`

**Interfaces:**
- Produces: `interface AircraftFlightData` as spec §6.7 plus `flapNotchesDeg?: readonly number[]` (aircraft with flaps) (camelCase in TS, SI units with explicit suffixes, e.g. `powerKw`, `pitchM`, `cruiseKmh`), each leaf value that is a number either paired with a `source: string` on its object or listed in a `sources: Record<string,string>` of the object; `validateFlightData(data: AircraftFlightData, fsim: FsimPhysics): void` (throws naming the path): engines length equals `fsim.engines.length`; every `airfoils` key prefixes at least one surface name and every surface is covered; `published` contains one `vmax` with `altitudeM` and at least one of `climb_rate`/`time_to_altitude`; every published entry has `massKg` and a non-empty `source`; calibration values in [0.7, 1.4]; `slats` present iff `fsim.slats`; `gear.retractTimeS` present iff `fsim.gear.retractable`.
- Produces (`src/aircraft/flight-data.ts`): `FLIGHT_DATA: Partial<Readonly<Record<AircraftId, AircraftFlightData>>>` (ids from `src/aircraft-select.ts`).

- [ ] **Step 1: Research published figures** (spec §3 goal 2, §11 step 0) for the Fokker D.VII (Mercedes D.IIIa 160 hp variant, per `docs/prompts/aircraft/fokker_d7.md`) and the PZL.37B Łoś (Pegasus XX): max speed with altitude, climb (rate or time to altitude), and where available stall/landing speed, ceiling, takeoff roll; engine power, rated rpm, rated altitude (Pegasus XX is supercharged); propeller type and pitch; airfoil families (Fokker thick section; Łoś from sources). Use web sources; record each with the URL or book in `source`. A figure not found is omitted, never guessed. Write the findings into the two `flight.ts` files.
- [ ] **Step 2: Failing tests:** both files pass `validateFlightData` against their parsed fsim; a copy with `calibration.cd0 = 1.5` throws `/calibration\.cd0/`; a copy without a climb figure throws `/published/`.
- [ ] **Step 3: Run** `npx vitest run src/flight/aircraft-data.test.ts` → FAIL; implement the validator; run → PASS.
- [ ] **Step 4: Checkpoint.**

### Task 6: Airframe build — strips, controls mapping, bodies

**Files:** Create `src/flight/build.ts`, `src/flight/airframe.ts` (types only); Test `src/flight/build.test.ts`

**Interfaces:**
- Consumes: `LoadedAircraftFiles` (Task 4), `AircraftFlightData` (Task 5).
- Produces (`airframe.ts`):
  ```ts
  interface Strip { surface: string; kind: 'wing'|'stab_h'|'stab_v'; side: -1|0|1; point: Vec3 /* quarter chord */;
    chordDir: Vec3 /* leading edge → trailing edge is −chordDir; chordDir points forward incl. incidence */;
    normal: Vec3; spanDir: Vec3; areaM2: number; chordM: number; liftSlope: number /* per rad, 3-D */;
    oswald: number; aspectRatio: number; airfoil: AirfoilData; controls: readonly StripControl[]; slat?: SlatData; biplanePair?: string }
  interface StripControl { control: string /* fsim node */; kind: FsimControl['kind']; tau: number; fraction: number /* share of the strip span covered */ }
  interface Airframe { id; massKg; inertiaBody: Mat3; strips: readonly Strip[]; bodies: readonly BodyElement[];
    engines: readonly EngineElement[]; legs: readonly GearLegElement[]; hull: readonly Vec3[]; controls: readonly FsimControl[];
    downwash: readonly DownwashLink[]; data: AircraftFlightData; fsim: FsimPhysics }
  ```
  `buildAirframe(files: LoadedAircraftFiles, data: AircraftFlightData): Airframe`; `STRIPS_PER_PANEL = 4`.
- Geometry (spec §6.1), pinned:
  - outboard unit `o = (sign·cos Γ, sin Γ, 0)` with `sign = Math.sign(ac.x)` for `wing`/`stab_h`; for `stab_v`, `o = (0, 1, 0)`.
  - taper `λ = tip/root`; full-wing aspect ratio `A = (2·span)² / (2·area)`; `tan Λc/4 = tan ΛLE − (1−λ) / (A(1+λ))`.
  - MAC station `η_mac = (1+2λ) / (3(1+λ))`; line `p(η) = ac + (η − η_mac)·span·(o + tan Λc/4 · (0,0,1))`.
  - strip `i` centred at `η = (i+0.5)/N`, chord `root + (tip−root)·η`, areas scaled so their sum equals `area_m2` exactly.
  - normal: `stab_v` → `(1,0,0)` (positive `trailing_edge_left` pushes +X); others → `(−sign·sin Γ, cos Γ, 0)`; chordDir = `FORWARD` rotated by `incidence` about `spanDir` (leading edge up for positive incidence).
  - lift slope (DATCOM, M = 0, κ = 1): `a = 2πA / (2 + √(A²(1 + tan²Λc/2) + 4))`; fins use `2A` (end plate).
  - Oswald (Raymer, straight wing): `e = 1.78(1 − 0.045 A^0.68) − 0.64`, clamped to [0.5, 0.95].
  - control effectiveness: `θf = acos(2cf − 1)`, `τ = 1 − (θf − sin θf)/π`; a control covers the strips whose spanwise interval overlaps the projection of its `hinge` segment on the strip line; `fraction` = overlap / strip span.
  - biplane pairs: two `wing` panels with the same `sign` and |Δy of ac| > 0.3 m.
  - bodies and extra drag straight from the flight data.

- [ ] **Step 1: Failing tests**
  - DATCOM: `liftSlope` for A = 6, Λ = 0 → 4.528 (±0.005) (test the exported helper `datcomLiftSlope(A, tanSweepHalf)`); `oswald(6)` → 0.869 (±0.002); `flapTau(0.25)` → 0.609 (±0.001).
  - For every panel of `fokker_d7` and `pzl_los`: strip areas sum to `area_m2` (1e-9 rel); area-weighted mean of strip points within 3 % of `span_m` from `ac` (x and y), within 0.02 m in z.
  - `pzl_los` `Stab_V_L` and `Stab_V_R` strips both have normal `(1,0,0)`; `Wing_R` normal has negative x, `Wing_L` positive x.
  - `fokker_d7`: `Aileron_Upper_R` covers only outboard strips of `Wing_Upper_R` (the innermost strip has no aileron); upper and lower wings on each side form a biplane pair.
- [ ] **Step 2: Run** `npx vitest run src/flight/build.test.ts` → FAIL.
- [ ] **Step 3: Implement** `build.ts` (gear legs, engines and downwash links are added by Tasks 9–12 in the same file; leave typed empty arrays until then).
- [ ] **Step 4: Run** → PASS.
- [ ] **Step 5: Checkpoint.**

### Task 7: Strip and body aerodynamics

**Files:** Create `src/flight/elements/strip.ts`, `src/flight/elements/body.ts`; Test `src/flight/elements/strip.test.ts`, `src/flight/elements/body.test.ts`

**Interfaces:**
- Produces: `sectionCoefficients(alphaRad: number, p: { liftSlope; alpha0Rad; clMax; cd0; stallWidthRad; oswald; aspectRatio }): { cl: number; cd: number }` — linear `cl = a(α − α0)` blended by a smooth function of `|α − α0|` around the stall angle `clMax/a` (width `stallWidthRad`) into flat plate `cl = 2 sin α cos α`, `cd = cd0 + 2 sin²α`; induced `cl²/(πeA)` only in the attached part of the blend.
- `stripForce(strip: Strip, vLocalBody: Vec3, rho: number, deflectionsRad: ReadonlyMap<string, number>, slatOpen: number): Vec3` — airflow in the strip plane (component along `spanDir` removed); `α = atan2(−v·normal, −v·chordDir)` convention documented in the file; control effect `Δα0 = −τ·δ·fraction` for TE-down positive; flaps also `ΔclMax` per flight data; lift ⟂ local flow in the strip plane, drag along the flow.
- `bodyForce(b: BodyElement, vLocalBody: Vec3, rho: number): Vec3` — axial component with `cdAM2`, lateral (x, y) with `sideCdAM2`, `F = −½ρ|v_c| v_c CdA` per component.

- [ ] **Step 1: Failing tests**
  - `sectionCoefficients(α0)` → `cl = 0`; slope at α0 equals `liftSlope` (±1 %); max cl over α in [−180°, 180°] within ±5 % of `clMax`; at 90°: |cl| < 0.05, cd ≈ `cd0 + 2` (±0.05).
  - full-circle sweep at 0.1° steps: all finite, |Δcl| < 0.05 between neighbours.
  - `stripForce` with `v = 0` → `VEC3_ZERO` (no NaN).
  - a `Wing_R` strip of `pzl_los` at 50 m/s, α = 4°: force has positive `y`, and positive dot with `−v` direction is the drag sign (drag opposes flow).
  - deflecting the aileron TE down (+0.2 rad) on a covered strip increases lift; on an uncovered strip changes nothing.
  - `bodyForce` at 50 m/s forward, `cdA = 1`, ρ = 1.225 → `z = +1531.25` (±0.01).
- [ ] **Step 2: Run** `npx vitest run src/flight/elements` → FAIL.
- [ ] **Step 3: Implement.** Constants and formula sources in comments.
- [ ] **Step 4: Run** → PASS.
- [ ] **Step 5: Checkpoint.**

### Task 8: Layers 1–2 — pilot commands and cockpit controls

**Files:** Create `src/flight/commands.ts`, `src/flight/cockpit.ts`, `src/flight/state.ts`; Modify `src/input-map.ts`; Test `src/flight/commands.test.ts`, `src/flight/cockpit.test.ts`

**Interfaces:**
- Produces (`state.ts`, types only here; Task 11 adds the rest): `FlightStatus = { mode: 'flying'|'on_ground'|'crashed'; reason?: CrashReason }`, `CrashReason = 'airframe_impact'|'hard_landing'|'gear_overload'|'gear_up_landing'|'collision'`.
- Produces (`commands.ts`):
  ```ts
  interface PilotCommands { pitch: number; roll: number; yaw: number;          // [−1, 1], spec §7.3 signs
    throttle: number /* −1 down, +1 up, or absolute axis value when throttleAbsolute */; throttleAbsolute: boolean;
    rpm: number; engineStart: boolean; engineStop: boolean; magnetosToggle: boolean;
    flaps: -1|0|1; trim: number; brakes: number; gearToggle: boolean; reset: boolean }
  type CommandFilter = (c: PilotCommands, ctx: { readonly status: FlightStatus }) => PilotCommands;
  readCommands(input: InputReader): PilotCommands; applyFilters(c, filters: readonly CommandFilter[], ctx): PilotCommands
  ```
- Produces (`cockpit.ts`):
  ```ts
  interface CockpitControls { stick: { pitch: number; roll: number }; pedals: number; throttle: readonly number[]; rpmLever: readonly number[];
    magnetos: readonly boolean[]; starter: readonly boolean[]; flapNotch: number; trim: number; brakes: number; gearLever: 'up'|'down' }
  initialCockpit(airframe: Airframe, start: 'air'|'ground'): CockpitControls
  updateCockpit(c: CockpitControls, cmd: PilotCommands, airframe: Airframe, dt: number): CockpitControls
  ```
  Throttle lever rate `data.linkages.throttleRatePerS` (default 0.5/s); flap notches from the flight data (`flapNotchesDeg`, Łoś); trim only when the aircraft has a `trim_tab` control, else stays 0; `rpmLever` only for constant-speed props; `magnetosToggle` flips all; `engineStart` holds `starter` true while held; `gearToggle` only when retractable.
- `src/input-map.ts`: remove `moveX`, `moveY`, `moveZ`; add the actions of spec §7.7 (`pitch`, `roll`, `yaw`, `throttle`, `rpm`, `engineStart`, `engineStop`, `magnetos`, `flaps`, `trim`, `brakes`, `gear`, `reset` on `keyboard/KeyR`); keys free of the camera bindings already in the file; gamepad axes for pitch/roll/yaw/throttle.

- [ ] **Step 1: Failing tests** (fake `InputReader` as in `src/scene.test.ts`):
  - `readCommands` maps the axes and buttons; no input → all zero/false.
  - throttle up held 1 s at dt 1/60 from 0 → 0.5 (±1e-9); clamped to [0, 1].
  - `fokker_d7`: `trim` command leaves `trim = 0` (no trim device); `gearToggle` does nothing; `pzl_los`: `gearToggle` flips `gearLever`.
  - `input-map.ts` has no duplicated key across actions (iterate bindings).
- [ ] **Step 2: Run** `npx vitest run src/flight/commands.test.ts src/flight/cockpit.test.ts` → FAIL.
- [ ] **Step 3: Implement.** Keep `scene.ts`'s hover system compiling until Task 15 by leaving its tests alone; if removing `moveX/Y/Z` breaks `src/scene.ts`, move that removal into Task 15.
- [ ] **Step 4: Run** → PASS.
- [ ] **Step 5: Checkpoint.**

### Task 9: Subsystem interface, control linkages, piston engine and propeller

**Files:** Create `src/flight/subsystems/subsystem.ts`, `src/flight/subsystems/registry.ts`, `src/flight/subsystems/control-linkage.ts`, `src/flight/subsystems/piston-engine.ts`, `src/flight/elements/propeller.ts`; Modify `src/flight/build.ts` (engine elements); Test one `*.test.ts` per module

**Interfaces:**
- `subsystem.ts`: `Subsystem<S>` exactly as spec §7.3; `SubsystemContext { cockpit: CockpitControls; kinematics: BodyKinematics; air: Air; airspeedMs: number; outputs: Readonly<Record<string, number>> }`; `BodyKinematics { velocityBody: Vec3; omegaBody: Vec3; altitudeM: number }`; `Load { force: Vec3; point: Vec3 }` (body frame).
- `registry.ts`: `createSubsystems(airframe: Airframe): readonly Subsystem<unknown>[]` — order: linkages, engines (by `fsim.engines[].kind`, `piston_prop` → piston engine; other kinds throw `Unsupported engine kind`), gear (Task 10). Map `kind → factory` so a new kind is one entry.
- `control-linkage.ts`: one subsystem per control kind present; state `{ deflectionsRad: Record<controlNode, number> }`; target from cockpit (§7.3 signs, `commandSign`, `min/max`), moves at `stickRateDegS` / `flapRateDegS`; outputs `deflection:<node>`.
- `piston-engine.ts`: state `{ mode: 'off'|'cranking'|'running'; crankTimeS: number; shaftRadS: number; shaftAngleRad: number; pitchM: number }`; transitions per spec §7.3 diagram; shaft `I·dω/dt = Q_engine − Q_prop` with `I` = prop + (rotary ? engine : 0) rotating inertia from data; engine power `P = P0·f(throttle, idleFraction)·altitudeFactor` (unsupercharged: Gagg-Ferrar `1.132σ − 0.132`; supercharged: full power to `ratedAltitudeM`, Gagg-Ferrar above relative to it), torque `P / max(ω, ω_min)` with `ω_min` = 10 rad/s to stay finite at rest; starter torque in `cranking`; constant-speed governor adjusts `pitchM` towards the lever's target rpm. `loads` returns thrust at the thrust point along `thrustDir`, reaction torque as a force couple or a pure torque entry (add `torque?: Vec3` to `Load`), P-factor normal force. Outputs `rpm:<n>`, `shaftAngle:<n>`, `thrustN:<n>`, `rotorMomentumBody` exposed through a typed accessor (not the string map).
- `propeller.ts`: `propellerCoefficients(J: number, pitchToDiameter: number): { ct: number; cp: number }` generic, documented source; `slipstreamVelocity(thrustN, rho, discAreaM2, airspeedMs): number` = `√(V² + 2T/(ρA)) − V`; `inSlipstream(point: Vec3, thrustPoint: Vec3, dir: Vec3, radiusM: number): boolean` (behind the disc, within radius).

- [ ] **Step 1: Failing tests**
  - linkage: `roll = +1` held → right aileron (`Aileron_R`, `commandSign 1`) goes negative (TE up) to `minRad`, left positive to `maxRad`; after 0.1 s it has moved exactly `120°/s·0.1 s` (±1e-9); `pitch +1` → elevators negative; `yaw +1` → rudder negative.
  - engine from `off`, magnetos on, starter held: reaches `cranking`, then `running` once rpm ≥ `catchRpm`; with magnetos off, `engineStart` does nothing; not caught within `crankTimeoutS` → back to `off`.
  - running engine at full throttle, static, sea level (`fokker_d7`): rpm settles (|dω/dt| < 0.1 rad/s² after 10 s) and static thrust lies within [0.6, 1.0] × `(2ρA P²)^(1/3)`.
  - magnetos off in flight at 50 m/s: mode `off`, rpm stays > 0 (windmilling), finite everywhere.
  - shaft at 0 rad/s, mode `cranking`: torque finite, ω increases in the first step (Review Focus 4).
  - propeller: efficiency `ct·J/cp` ≤ 0.9 for every J; peak within [0.75, 0.88]; `ct ≤ 0` at J ≥ zero-thrust J.
  - Łoś constant-speed: lever at 2250 rpm, 80 m/s, full throttle → rpm within 2 % after 10 s.
  - Fokker E.V (`rotary: true`) has larger rotor angular momentum than with `rotary: false` (data copy).
- [ ] **Step 2: Run** `npx vitest run src/flight/subsystems src/flight/elements/propeller.test.ts` → FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** → PASS.
- [ ] **Step 5: Checkpoint.**

### Task 10: Landing gear subsystem and gear-leg element

**Files:** Create `src/flight/subsystems/gear.ts`, `src/flight/elements/gear-leg.ts`, `src/flight/ground.ts`; Modify `src/flight/build.ts`, `src/flight/subsystems/registry.ts`; Test `src/flight/subsystems/gear.test.ts`, `src/flight/elements/gear-leg.test.ts`

**Interfaces:**
- `ground.ts`: `type GroundFn = (x: number, z: number) => { heightM: number; normal: Vec3 }`; `flatGround(heightM: number): GroundFn`.
- `gear.ts`: `type GearMode = 'down_locked'|'retracting'|'up_locked'|'extending'`; state `{ mode: GearMode; extension: number }`; fixed gear always `down_locked`; retract time from data; outputs `gearExtension`.
- `gear-leg.ts`: `GearLegElement { contact: Vec3; radiusM; travelM; stiffnessNm; dampingNsm; kind; steerable; castering; brakes: boolean }` built in `build.ts`: static load per leg from the lever arms (main pair shares `W·l_tail/(l_tail+l_main)` equally; nose/tail leg the rest), `stiffness = load / (0.5·travel)`, `damping = 2·0.6·√(stiffness·load/g)`, hard stop `10×stiffness` beyond travel.
  `gearLegForce(leg, posWorld: Vec3, rotation: Quat, velWorldAtContact: Vec3, ground: GroundFn, brake: number, steerRad: number): { forceWorld: Vec3; compressionM: number; normalSpeedMs: number; bottomed: boolean }` — spring along body up, tyre rolling resistance μr 0.02, lateral force linear in slip up to μ 0.8, skid sliding μ 0.4, brakes μ 0.5 where `brakes`.
- Gear legs act only when the gear subsystem is `down_locked`.

- [ ] **Step 1: Failing tests**
  - `fokker_d7` static loads sum to `referenceKg·g` (1e-9 rel); stiffness positive for all three legs.
  - leg above ground → zero force; 0.03 m penetration at rest → force = stiffness·0.03 along the normal.
  - `pzl_los` gear: toggle up → `retracting` → `up_locked` after `retractTimeS` (±one step); legs give no force when not `down_locked`.
- [ ] **Step 2: Run** → FAIL. **Step 3: Implement.** **Step 4: Run** → PASS. **Step 5: Checkpoint.**

### Task 11: Model assembly — loads, interference, sanity tests

**Files:** Create `src/flight/model.ts`; Modify `src/flight/state.ts`; Modify `src/flight/build.ts` (downwash links); Test `src/flight/model.test.ts`

**Interfaces:**
- `state.ts` (extends Task 8's file): `AircraftStateData` as spec §7.2; `FlightOutputs { iasMs; altitudeM; verticalSpeedMs; alphaRad; betaRad; mach; rpm: readonly number[]; shaftAngleRad: readonly number[]; deflectionsRad: Record<string, number>; gearExtension: number; gearCompressionM: readonly number[] }`; `AircraftState = defineComponent<AircraftStateData>('AircraftState', …)`; `CollisionEvent` type (spec §6.10).
- `model.ts`: 
  ```ts
  interface Kinematics { position: Vec3; rotation: Quat; velocity: Vec3; angularVelocity: Vec3 } // world
  interface Loads { forceWorld: Vec3; torqueWorld: Vec3; rotorMomentumWorld: Vec3; contacts: readonly Contact[]; outputs: FlightOutputs; wingLiftCoefficient: number }
  interface Contact { kind: 'gear'|'hull'; index: number; normalSpeedMs: number; bottomed?: boolean; overload?: number }
  computeLoads(airframe, k: Kinematics, s: AircraftStateData, air: Air, ground: GroundFn): Loads
  advance(airframe, s: AircraftStateData, commands: PilotCommands, k: Kinematics, loads: Loads, air: Air, dt): AircraftStateData
  initialState(airframe, start: 'air'|'ground'): AircraftStateData
  ```
  Per strip local velocity `v + ω×r + downwash (stab_h only) + slipstream`; slat opening per slatted strip = linear in the strip's α over `data.slats.openAlphaDeg` (0 below, 1 above) — no state, passed to `stripForce`; `extra_drag` entries tagged `gear` scaled by the gear extension; tail-wheel/steerable leg steering from the pedals where `data.gear.tailWheelSteering` or `steerable`; downwash `ε_target = 2·CL_wing/(πA_wing)` (CL_wing = total wing lift / (q·S_wing)), first-order lag with time constant `l_t / V` stored in `s.aero.downwashRad`; biplane factor: induced drag of each wing in a pair multiplied by `1 + σ`, with `σ = (1 − 0.66·G/b) / (1.055 + 3.7·G/b)` (Prandtl, G gap, b span; source in comment).

- [ ] **Step 1: Failing sanity tests** (spec §11 step 2) on `fokker_d7` and `pzl_los`, sea level, 50 m/s (D.VII) / 70 m/s (Łoś), engines `off`, gear `up` or above ground:
  - symmetric flight (β = 0, ω = 0, no deflection): |roll torque| and |yaw torque| < 1e-6 · weight · span.
  - pitch stiffness: pitching moment at α+1° minus at α−1° < 0.
  - dihedral effect: sideslip from the right (β > 0) produces a rolling moment to the left.
  - weathercock: β > 0 produces a yawing moment turning the nose into the wind.
  - roll damping: roll rate +0.5 rad/s produces a torque opposite to it.
  - v = 0, engines off, aircraft resting above ground: all loads finite (Review Focus 1).
  - biplane: σ(G/b → 0) > σ(G/b = 0.16) > σ(G/b = 1) ≥ 0.
- [ ] **Step 2: Run** `npx vitest run src/flight/model.test.ts` → FAIL. **Step 3: Implement.** **Step 4: Run** → PASS. **Step 5: Checkpoint.**

### Task 12: Hull contact and flight status

**Files:** Create `src/flight/elements/hull-contact.ts`, `src/flight/status.ts`; Modify `src/flight/model.ts`; Test `src/flight/elements/hull-contact.test.ts`, `src/flight/status.test.ts`

**Interfaces:**
- `hullContactForce(points: readonly Vec3[], k: Kinematics, ground: GroundFn, skip: ReadonlySet<number>, stiffness: number, damping: number): { forceWorld; torqueWorld; contacts: readonly Contact[] }` — penalty spring-damper along the normal, sliding μ 0.5 (spec §6.9); stiffness so that the full weight on three points sinks ≤ 0.03 m; points within a gear leg's wheel radius of its contact point are in `skip` while that leg is `down_locked`.
- `status.ts`: `nextStatus(prev: FlightStatus, contacts: readonly Contact[], gearMode: GearMode, data: AircraftFlightData): FlightStatus` — thresholds `crash.airframeImpactMs` (default 2), `crash.gearSinkMs` (default 3), gear bottomed at > 2× static load, any ground contact with gear not `down_locked`; `crashed` sticky; `on_ground` when any gear contact, else `flying`.

- [ ] **Step 1: Failing tests**
  - synthetic hull (unit cube points) resting 0.01 m into flat ground: upward force, no NaN.
  - `nextStatus`: gear contact at 1.5 m/s → `on_ground`; at 4 m/s → `crashed` `hard_landing`; hull contact at 2.5 m/s → `crashed` `airframe_impact`; `crashed` stays `crashed` with any later contacts.
  - real-hull tests use `describe.skipIf(!files.hullValid)` with a title ending `(needs re-exported colliders)`; the Task 4 hull-validation test is the single place that shows the export bug.
- [ ] **Step 2: Run** → FAIL. **Step 3: Implement.** **Step 4: Run** → PASS. **Step 5: Checkpoint.**

### Task 13: Trim and performance solvers

**Files:** Create `src/flight/trim.ts`; Test `src/flight/trim.test.ts`

**Interfaces:**
- `solveLevelFlight(airframe, o: { altitudeM: number; massKg: number; speedMs?: number; throttle?: number; config: { flapsRad: number; gearDown: boolean } }): TrimResult` — unknowns: pitch attitude, and two of {speed, throttle, trim tab or elevator} per spec §7.7 (stick centred; aircraft without trim tab solves speed = hands-off speed); Newton with finite differences; rpm at shaft equilibrium; downwash at its steady value. `TrimResult { speedMs; pitchRad; throttle; trimRad; rpm: readonly number[]; residualN: number; converged: boolean }`.
- `solveClimb(airframe, o: { altitudeM; massKg; speedMs }): { rocMs: number; converged: boolean }` (full throttle, flight path angle unknown).
- `maxLevelSpeed(airframe, altitudeM, massKg): number` (full throttle, high-speed branch); `timeToAltitude(airframe, altitudeM, massKg): number` (∫ dh / best ROC over 100 m bands, best ROC over speed grid 1.2·Vstall … 0.9·Vmax); `stallSpeed(airframe, massKg, flapsRad): number` (lowest speed with a converged trim within stick limits).
- `stateFromTrim(airframe, trim, altitudeM): { kinematics: Kinematics; state: AircraftStateData }` for the airborne start.

- [ ] **Step 1: Failing tests**
  - `fokker_d7` hands-off trim at 1000 m: converged, speed within [90, 180] km/h, residual < 0.5 % of weight.
  - `pzl_los` trim at `cruiseKmh`, 1000 m: converged with stick centred and a tab angle within the tab's limits.
  - `stallSpeed` < hands-off speed < `maxLevelSpeed` for both.
- [ ] **Step 2: Run** → FAIL. **Step 3: Implement.** **Step 4: Run** → PASS. **Step 5: Checkpoint.**

### Task 14: Flight and status systems; headless harness

**Files:** Create `src/flight/system.ts`, `src/flight/harness.test-helpers.ts`; Test `src/flight/system.test.ts`

**Interfaces:**
- `createFlightSystem(o: { entity: Entity; airframe: Airframe; ground: GroundFn; filters?: readonly CommandFilter[]; start: StartSpec }): System` — `fixedUpdate`: read `LocalTransform` + `RigidBody` → `Kinematics`; `readCommands` → filters → `advance` → `computeLoads`; write `Forces.force = forceWorld`, `Forces.torque = angularAccelerationWorld(...)` (spec §5.4; the entity's `RigidBody` has `inertia: 1`, `angularDamping: 0`, `linearDamping: 0`); when status is `crashed`: set `RigidBody.type = 'kinematic'`, zero velocities, write no forces; on `reset`: restore `start` (transform, velocities, `type: 'dynamic'`, `initialState`).
- `createStatusSystem(o: { entity: Entity; airframe: Airframe }): System` — runs after `PhysicsSystem`, applies `nextStatus` to the contacts of the last `computeLoads` (kept in `AircraftState.outputs` or a private field of the flight system shared through the component).
- `StartSpec { kind: 'air'|'ground'; kinematics: Kinematics; state: AircraftStateData }`; `airStart(airframe, ground)`, `groundStart(airframe, ground)` (on wheels, static compression, engines off, brakes on).
- Harness: `createHeadlessFlight(id: AircraftId, start: 'air'|'ground', script?: (t: number) => Partial<FakeInput>)`: real `createWorld`, `createSimulationLoop`-free stepping of `[flightSystem, createPhysicsSystem(createBasicIntegrator(), { gravity: GRAVITY }), statusSystem]` at dt 1/60; exposes `step(seconds)`, `kinematics()`, `state()`.

- [ ] **Step 1: Failing tests**
  - airborne start, no input, `fokker_d7`, 30 s: altitude change < 30 m, speed change < 5 %, |bank| < 5° (hands-off; trimmed start does not jump).
  - same with `roll = +1` for 1 s: bank to the right (right wing down) > 20°.
  - Łoś: magnetos off on engine 1 at cruise → within 5 s the nose yaws towards engine 1 (left) with no pedal.
  - ground start `fokker_d7`: 10 s with no input: position drift < 0.01 m, no hull contact, status `on_ground` (Review Focus; goal 4).
  - ground start: `magnetos` + hold `engineStart` → engine `running` within `crankTimeoutS`, propeller angle advancing.
- [ ] **Step 2: Run** → FAIL. **Step 3: Implement.** **Step 4: Run** → PASS. **Step 5: Checkpoint.**

### Task 15: App wiring, reset, animation, status line

**Files:** Modify `src/scene.ts`, `src/scene.test.ts`, `src/main.tsx`, `src/input-map.ts` (if not done in Task 8), the five `src/aircraft/<id>/renderer.tsx`; Create `src/aircraft/animate.ts`; Test `src/scene.test.ts`, `src/aircraft/animate.test.ts`

**Interfaces:**
- `createScene(world, o: { airframe: Airframe; start: StartSpec }): Scene` — craft entity with `LocalTransform`, `RigidBody` (`mass = referenceKg`, `inertia 1`, dampings 0), `Forces`, `AircraftState`, `Renderable { kind: 'craft' }`; `createCraftControlSystem`, `THRUST`, `CRAFT_START` removed; ground unchanged.
- `main.tsx`: top-level `await fetchAircraftFiles(aircraft)` before the world is built. Aircraft with `FLIGHT_DATA[aircraft]` fly (airborne start, or ground start with `?start=ground`); aircraft without data are shown as a `kinematic` craft at the start position with the status line "no flight data for <id> yet", so their model can still be viewed. Systems order: environment, flight, physics, status.
- `animate.ts`: `animateAircraft(nodes: Readonly<Record<string, Object3D>>, outputs: FlightOutputs, fsim: FsimPhysics): void` — control pivots rotate about local X by `deflectionsRad[node]`; `Prop_n` about local Z by `spinSign·shaftAngleRad[n]`; `Prop_n_Disc` visible above 300 rpm with `Prop_n_Mesh` hidden; retract pivots by `extension`. Each renderer calls it in a `useFrame` reading `AircraftState` of its entity.
- Status line: a small overlay element in `main.tsx` showing `on ground` / `flying` / `CRASHED — <reason> (R to reset)`.

- [ ] **Step 1: Failing tests**
  - `scene.test.ts`: the craft has `AircraftState`, `inertia === 1`, mass `= referenceKg`; reset after a crash restores position, velocity, engine modes, gear mode, lever positions, downwash, status (Review Focus 5); two resets in a row equal one.
  - `animate.test.ts` (plain `Object3D`s, no renderer): aileron output 0.2 rad sets the pivot's rotation about X to 0.2; disc visible only above 300 rpm.
- [ ] **Step 2: Run** `npm test` → FAIL. **Step 3: Implement.** **Step 4: Run** `npm test` and `npm run check` → PASS.
- [ ] **Step 5: Verify in the browser** (dev server via the Browser pane `preview_start`, `.claude/launch.json` entry `npm run dev`): `?aircraft=fokker_d7` flies level hands-off, ailerons visibly move and roll the aircraft, throttle changes rpm and the disc; `?aircraft=pzl_los&start=ground`: start both engines, take off, retract gear; no console errors. Screenshot as proof.
- [ ] **Step 6: Checkpoint.**

### Task 16: Published-performance tests and calibration (D.VII, Łoś)

**Files:** Create `src/aircraft/fokker_d7/flight.test.ts`, `src/aircraft/pzl_los/flight.test.ts`; Modify their `flight.ts` (calibration only)

**Interfaces:** Consumes `trim.ts` solvers, the harness.

- [ ] **Step 1: Tests**, one per `published` entry, at the entry's mass and configuration, ±10 %: `vmax` → `maxLevelSpeed`; `time_to_altitude` → `timeToAltitude`; `climb_rate` → `solveClimb` at best speed; `stall`/`landing_speed` → `stallSpeed`; `ceiling` → altitude where best ROC = 0.5 m/s; `takeoff_roll` → harness ground start, full throttle, scripted rotation at 1.1·Vstall, distance until no gear contact.
- [ ] **Step 2: Run** `npx vitest run src/aircraft/fokker_d7/flight.test.ts src/aircraft/pzl_los/flight.test.ts`; record the uncalibrated errors in the task report.
- [ ] **Step 3: Calibrate** in the order of spec §6.8 (`cd0` → vmax, `prop_efficiency` → climb, `cl_max` only with a stall figure; `power` stays 1), each value ≠ 1 with a comment. If a figure needs a multiplier outside [0.7, 1.4], stop: fix the shared model, not the data.
- [ ] **Step 4: Run** → PASS; `npm test` all green except the known hull test.
- [ ] **Step 5: Checkpoint.**

### Task 17: Ground and crash scenarios

**Files:** Create `src/flight/scenarios.test.ts`

- [ ] **Step 1: Tests** (spec §11 step 4a) with the harness, `describe.skipIf(!hullValid)` for those needing the real hull:
  - `fokker_d7` at rest: on wheels, no hull contact for 10 s.
  - `pzl_los` ground start: full brakes at 20 m/s ground speed with tail up → nose-over onto nose/prop hull points → `crashed` `airframe_impact` (hull-dependent).
  - wings-level touchdown at 1.5 m/s sink → `on_ground`; at 4 m/s → `crashed` `hard_landing`.
  - gear up touchdown (Łoś) → `crashed` `gear_up_landing`.
  - wingtip dragged at 30 m/s → `crashed` (hull-dependent).
- [ ] **Step 2: Run** `npx vitest run src/flight/scenarios.test.ts` → PASS (skips named).
- [ ] **Step 3: Checkpoint.**

### Task 18: The other three aircraft, data only

**Files:** Create `src/aircraft/albatros_b2/flight.ts`, `src/aircraft/bristol_f2b/flight.ts`, `src/aircraft/fokker_ev_stec/flight.ts`, their `flight.test.ts`; Modify `src/aircraft/flight-data.ts`

- [ ] **Step 1: Research** published figures and engine data as in Task 5 (Albatros B.II Mercedes D.II 120 PS; Bristol F.2B Hispano-Suiza 8Fb 300 hp per its spec; Fokker E.V Oberursel UR.II rotary, `rotary: true`).
- [ ] **Step 2: Performance tests** as in Task 16; calibrate within the same rules.
- [ ] **Step 3: No new code in `src/flight/`.** If one aircraft needs it, stop and report what the shared model lacks.
- [ ] **Step 4: Run** `npm test` → green except known hull tests; Bristol additionally depends on its colliders re-export.
- [ ] **Step 5: Checkpoint.**
