# Flight model: one generic model driven by the aircraft's own `extras.fsim`

Status: design, waiting for the owner's approval. Date: 2026-12-09.

## 1. Intent

flying-sim will fly many aircraft classes: WWI biplanes now, then monoplanes, twin- and
four-engine aircraft, later jets. Every aircraft already ships a `.glb` whose root carries
`extras.fsim`: mass, centre of mass, full inertia tensor, every lifting panel (area, span, chords,
incidence, dihedral, sweep, aerodynamic centre), every control surface (hinge line, area, chord
ratio, limits), every engine (thrust point and direction, propeller diameter, blades, spin) and
the landing gear (contact points, wheel radius, strut travel). These numbers are measured from the
generated geometry by `tools/aircraft/<id>/build.py`.

The flight model turns that data into forces and torques. **No aircraft gets its own physics
code.** A new aircraft flies when its model is exported and a small data file supplies what
geometry cannot give (engine power, airfoil limits, published performance).

Nobody on the project has flown these aircraft, so "good" is defined by measurement, not by feel
(§3).

## 2. Current state (what this design builds on)

- `src/scene.ts`: the craft is a placeholder box (1 kg, scalar inertia, damping 1 and 3) that
  hovers: `createCraftControlSystem` writes a force that cancels gravity plus keyboard thrust.
  The aircraft `.glb` is only drawn on top of it (`src/renderers.tsx`).
- Loop: `createSimulationLoop` with `dt = 1/60`; systems in order: environment, craft control,
  `createPhysicsSystem(createBasicIntegrator(), { gravity: GRAVITY })` (`src/main.tsx`).
- World frame: local tangent plane, Y up, flat ground at `GROUND_LEVEL = 0`.
- Model frame (`extras.fsim.frame`): forward −Z, right +X, up +Y, metres, kg, degrees; the model
  origin is the centre of mass at the reference loading (`cg_m` is checked to be 0,0,0).
- Each aircraft has its own `src/aircraft/<id>/model.ts` with its own copy of `parseFsim`
  (5 copies). They check the fields the renderer needs, not all physics fields.
- `@usf/physics` (ADR 0004): `RigidBody.inertia` is a **scalar**; the contract says
  `angularAcceleration = torque / inertia`, torque and ω in the world frame, force at the centre
  of mass. `BasicIntegrator` is semi-implicit Euler:
  `ω ← (ω + τ/I·h) / (1 + h·angularDamping)`, then rotation by the exponential map. No
  collisions. Gravity is added by `PhysicsSystem`.
- `@usf/environment` has no air density, pressure or temperature. Its `wind` fields are cloud
  drift only, not air motion.
- Aircraft specs `docs/prompts/aircraft/<id>.md` hold published data (engine power and rpm, top
  speed, ceiling, masses) as free text with sources.

## 3. Goals, non-goals, anti-goals

**Goals**

1. **Realistic core.** Physics is honest even when that makes the aircraft hard to fly (ground
   loops, torque swing on takeoff, wing drop at the stall, spins). Owner's decision.
2. **Measured correctness.** For each aircraft, headless tests fly it and compare with the
   published figures in its data file. Tolerance ±10 %. Required per aircraft: maximum level speed
   **with its altitude**, and one climb figure (rate at an altitude, or time to an altitude, which
   is the usual WWI form and is tested as such). Optional, tested when published: stall or landing
   speed, service ceiling, takeoff ground roll. Each figure carries the mass and configuration it
   was measured at (§6.7). The specs in `docs/prompts/aircraft/` hold too little (the D.VII has
   no altitude for its 187 km/h and no climb figure; `pzl_los.md` has no performance at all), so
   gathering published figures from sources is part of the work (§11), recorded with the source
   like the specs do. A figure that cannot be found is skipped with a note, never invented.
3. **Character emerges from data.** Without per-aircraft code: a light Fokker rolls fast, the
   PZL.37 Łoś responds slowly; the rotary Fokker E.V shows gyroscopic coupling; propeller torque
   and slipstream swing the aircraft on takeoff; a stalled panel drops its wing; the Łoś yaws
   towards a dead engine; a trimmed aircraft flies hands-off.
4. **Numerically stable** at the loop's fixed step: no divergence in flight, an aircraft at rest
   on the ground does not jitter or creep.
5. **One model for every class.** Biplanes, monoplanes, any number of engines and twin fins work
   through the same code path; the data format already has room for jets (§8).

**Non-goals (this design)**

- Pilot assists (auto-coordination, gentler stall): a separate, switchable layer, later.
- Jets implemented: the format and extension points are designed (§8), the code comes with the
  first jet model.
- Damage models (a crash ends the flight, §6.9), weapons, multiplayer. Fuel, electrics and
  hydraulics as systems (they fit as subsystems later, §7.6).
- Physical response between two vehicles (bouncing, pushing): designed for later (§6.10).
- Engine management beyond start/stop, throttle, rpm and magnetos (no mixture, temperatures,
  fuel burn affecting mass).
- Wind, gusts, turbulence (`@usf/environment` has no air motion yet).
- Water, floats, helicopters.

**Anti-goals (a failure even if it works)**

- Per-aircraft physics code or per-aircraft "feel" hacks. The only per-aircraft knobs are the
  documented calibration multipliers (§6.8).
- A new runtime dependency. Everything is TypeScript on native platform features.
- Any edit under `vendor/usf`. Needed USF changes are proposed to the USF repository (§9).
- Flight-model code that touches the DOM or three.js: it must run in Node tests (USF A-6) and
  later in a Web Worker.

## 4. Approaches (decided)

| Approach | Trade-off | Decision |
|---|---|---|
| **A. Component buildup / strip theory.** Each panel of `surfaces[]` is split into spanwise strips; each strip sees its local airflow (flight velocity + ω×r + downwash + slipstream) and makes its own lift and drag at its own point. Fuselage, nacelles, gear and wires are drag elements; engines are thrust elements. | Damping, dihedral effect, one-wing stall, engine-out asymmetry, biplanes and twin fins come out of the geometry with no special cases. Nonlinear to any angle. Cost: about 50 elements per step, negligible. Interference between surfaces needs simple empirical corrections (downwash, biplane factor). | **Chosen** (owner, 2026-12-09) |
| B. Stability derivatives (JSBSim style): whole-aircraft coefficients (CLα, Cmq, Clp, Cnβ…) computed once from geometry with DATCOM, then one global equation. | Cheap and standard, but many DATCOM formulas to verify, linear (poor stall, spin, engine-out), special cases for biplanes and twin fins. | Rejected |
| C. Vortex lattice computed in the browser at load time. | Best surface interference, but much code, needs full panel geometry `fsim` does not carry, and ends up as B. | Rejected |
| External FDM (JSBSim compiled to WASM). | Proven, but needs coefficient tables (not geometry), a C++/Emscripten build, LGPL, owns its own integration and bypasses `Forces` (USF A-8). | Rejected earlier in the discussion |

## 5. Architecture

### 5.1 Place and boundaries

- All code lives in this repository under `src/flight/` (domain physics, USF A-8). Nothing in
  `vendor/usf` changes.
- The flight model is **pure TypeScript**: no DOM, no three.js, no `@react-three/*`. It may import
  `@usf/core` (math types) and the physics component types.
- The aircraft is one ECS entity with `LocalTransform`, `RigidBody`, `Forces` and the
  flight-model state. The flight system is the **only writer** of that entity's `Forces` (needed
  by §5.4).

### 5.2 Layers and data flow per fixed step (added 2026-12-09, owner)

The aircraft is a **pipeline of layers**, each a pure function of plain data, so a later feature
slots in between two layers without touching the others:

```
USF InputReader (keys, gamepad)
   ▼
1. PilotCommands     intents: pitch/roll/yaw axes, throttle up/down (or axis), rpm up/down,
   │                 engineStart/engineStop, magnetos, flaps up/down, gear toggle, brakes,
   │                 trim, reset
   ▼   ◄── command filters plug in here later: pilot assists, autopilot, fly-by-wire
2. CockpitControls   lever and switch positions with their own dynamics: throttle lever moves
   │                 at a rate, flap lever in notches, magneto and starter switches, stick
   ▼
3. Subsystems        stateful parts of the aircraft, each with its own state (§7.3):
   │                 engines (state machine + rpm), landing gear (state machine), control
   │                 linkages (stick → surface deflection with rate limits and fsim min/max)
   ▼
4. Elements          physics (§6): strips read the surface deflections, propellers read engine
   │                 torque and rpm, gear legs read the gear state → forces at points
   ▼
5. Sum → body force and torque → inertia adapter (§5.4) → Forces → PhysicsSystem integrates
   ▼
6. FlightStatus      observed after the physics step: flying / on_ground / crashed (§6.9, §7.4)
```

The flight system runs layers 1–5 after input and before `PhysicsSystem`, in the slot of today's
`createCraftControlSystem`, which it replaces. A status system runs layer 6 after
`PhysicsSystem`. Whether the aircraft flies or rolls is never a mode: it follows from the forces
(wheels in contact or not). The renderer and instruments only read.

### 5.3 Modules (`src/flight/`)

| Module | Responsibility |
|---|---|
| `glb.ts` | Read a `.glb` (header, JSON chunk, binary chunk), node positions in the model frame, accessor data. Native, used by the app (via `fetch`) and by Node tests. |
| `fsim.ts` | One generic parser and validator of the physics subset of `extras.fsim` (schema 1). Throws an error naming the field. The per-aircraft `parseFsim` copies stay for the renderer for now. |
| `aircraft-data.ts` | Type and validator of the per-aircraft **flight data** file (§6.7). |
| `atmosphere.ts` | ISA 1976 up to 20 km. |
| `build.ts` | `buildAirframe(fsim, nodes, hull, data)` → an immutable `Airframe`: element lists and subsystem descriptions with all derived constants precomputed. All geometry → aerodynamics derivation lives here, once, at load. |
| `commands.ts` | Layer 1: `InputReader` → `PilotCommands`; the command-filter chain (empty for now). |
| `cockpit.ts` | Layer 2: `CockpitControls` and its update. |
| `subsystems/*.ts` | Layer 3: one module per subsystem kind (`piston-engine`, `gear`, `control-linkage`), each implementing `Subsystem` (§7.3); `subsystems/registry.ts` maps a `kind` to its module. |
| `elements/*.ts` | Layer 4: one pure function per element kind: `strip`, `body`, `propeller`, `gear-leg`, `hull-contact`. |
| `model.ts` | Layers 3–5 together: `computeLoads` (pure) and `advance` (state update), §7.5. |
| `inertia.ts` | The inertia adapter (§5.4). |
| `status.ts` | Layer 6: the `FlightStatus` state machine. |
| `system.ts` | The USF systems: the flight system (layers 1–5) and the status system (layer 6). |
| `trim.ts` | Steady-state solver used by tests and by the airborne start. |

### 5.4 Inertia adapter (works around the scalar inertia in USF)

ADR 0004 fixes `angularAcceleration = torque / inertia` with a scalar inertia. The aircraft's
tensor matters (Łoś: Ixx 45 279, Iyy 89 106, Izz 49 641 kg·m²; gyroscopic coupling of the rotary
engine). The adapter computes the true angular acceleration and hands the integrator a torque that
produces it:

```
I_w   = R · I_body · Rᵀ                       (tensor in world frame; I_body from fsim, off-diagonals −Ixy…)
α     = I_w⁻¹ · (τ_w − ω × (I_w ω + H_w))     (H_w: angular momentum of spinning propellers / rotary engines)
RigidBody.inertia = 1, angularDamping = 0
Forces.torque = α                              (1 kg·m² × α)
```

This relies only on the contract formula, not on the integrator's internals, so it stays correct
with any future engine adapter that keeps the scalar contract. The cost: `Forces.torque` of this
entity is an angular acceleration in disguise, so no other system may add torque to it (§5.1).
The adapter is one function; when USF gains a tensor or diagonal inertia (§9) it is deleted and
the real torque is written instead.

### 5.5 Frames and conventions

- Body frame = model frame: forward −Z, right +X, up +Y. All `fsim` points are already relative to
  the centre of mass.
- Angle of attack α and sideslip β are computed per element from its local relative wind in the
  element's own axes (chord direction, normal, span direction), not from one global α.
- Control deflections follow `fsim.controls[].positive` and `command_sign` (the renderer already
  uses them).

## 6. Elements (what geometry gives and how it is used)

### 6.1 Lifting strips (wings, tailplanes, fins)

From each `surfaces[]` entry:

- **Quarter-chord line**: schema 1 has `ac_m` (at the MAC station), semi-span `span_m`,
  `sweep_le_deg`, `dihedral_deg`, `root_chord_m`, `tip_chord_m`. The line is reconstructed through
  `ac_m` with the quarter-chord sweep (from the leading-edge sweep and the chord taper) and the
  dihedral; the root is at the panel's inboard end. The side (left/right) follows the sign of
  `ac_m.x`; a fin with `dihedral_deg = 90` points up.
- **Strips**: each panel is split into N strips along that line (N = 4 default, a constant in
  `build.ts`); chord interpolated root → tip; area per strip so that the strips sum to `area_m2`.
- **Lift slope**: from the wing's full aspect ratio (the panel and its mirror) and the
  quarter-chord sweep with the Helmbold/DATCOM formula; for fins the effective aspect ratio is
  doubled for the end-plate effect of the fuselage/tailplane (a documented constant).
- **Section curve**: lift linear up to the stall, then a smooth drop to a flat-plate model
  (`CL = 2 sin α cos α`, `CD = 2 sin² α`) that covers all angles (spins, tail slides, ground).
  Zero-lift angle, `cl_max` and the stall sharpness come from the flight data airfoil (§6.7);
  incidence from `incidence_deg`.
- **Drag**: profile drag from the airfoil's `cd0` plus induced drag `CL² / (π e AR)` with Oswald
  `e` from aspect ratio and sweep.
- **Controls**: a control surface covers the strips whose span overlaps its hinge line
  (`hinge_m`). Its deflection δ shifts the strip's zero-lift angle by `τ · K′(δ) · δ`, with `τ`
  from `chord_ratio` (thin-airfoil flap effectiveness) and `K′` the empirical loss at large
  deflections (Roskam Part VI Fig. 10.7, cf/c = 0.3, fit by Grasmeyer, VPI-AOE-254: 1 up to
  ~15°, 0.79 at 20°, 0.62 at 30°, held past 50°). *Amended 2026-12-13 (owner): without K′ the
  linear theory over-predicted full-deflection roll rates (Łoś ~100°/s at cruise).* It lowers `cl_max` for up deflection and raises it
  for flaps, and adds drag. Flaps use the same path with their own `cl_max` increment. Trim tabs
  act as a small offset of their parent control.
- **Slats** (the Łoś's `fsim.slats`): automatic, no input. Each slat raises `cl_max` (and the
  stall angle) of the strips it covers; it opens with the strip's local α over a band of a few
  degrees, so a slatted outer wing stalls later than the inner wing. Opening angle band and
  increment come from the flight data with a source.
- **Local airflow**: `v_local = v_body + ω × r + downwash + slipstream`. The resulting force acts
  at the strip's quarter-chord point, so moments come from the lever arms.

### 6.2 Interference

- **Downwash at the tail**: each `stab_h` strip gets a downwash angle proportional to the current
  total wing lift coefficient (`ε = k · CL_wing / (π AR)`, k from the tail's position relative to
  the wing), delayed by `l_t / V` (wing-to-tail distance over airspeed). The delay gives the
  α-dot damping without a separate derivative.
- **Biplanes**: two `wing` panels on one side at different heights form a biplane. Their mutual
  induced drag and lift-slope reduction use the Munk/Prandtl biplane factor from gap/span (gap
  and stagger from `dimensions.gap_m`, `stagger_m` when present, otherwise from the panels'
  `ac_m`).
- **Fuselage blanking of fins and wing roots**: not modelled in this design.

### 6.3 Bodies (fuselage, nacelles, fixed gear, struts and wires)

- Schema 1 has no body geometry. Each body comes from the flight data file (§6.7) as
  `{ name, point_m, cd_a_m2 (frontal), side_cd_a_m2 }`: drag along the local airflow and a side
  force with sideslip. Fuselage `point_m` default = the model origin; nacelles at their engine's
  thrust point.
- Extra drag of struts, wires, radiators and fixed gear: `extra_drag[{ name, point_m, cd_a_m2 }]`
  in the same file. These are the WWI aircraft's biggest drag source and cannot be measured from
  the meshes.
- Moving these geometric values into `extras.fsim` (wetted area, frontal and side area measured by
  `lib/measure.py`) is follow-up work (§10).

### 6.4 Propellers and piston engines

- **Engine**: power at full throttle and sea level, rated rpm, power vs. altitude (Gagg-Ferrar
  density law for unsupercharged engines; rated altitude for supercharged ones such as the
  Pegasus XX), idle power fraction. Engine + propeller rpm is a state integrated with the
  rotating inertia; the engine stops with magnetos off.
- **Rotary engine** (`rotary: true`, e.g. the Fokker E.V's Oberursel): the engine's mass turns
  with the propeller, so its polar moment adds to the angular momentum H.
- **Propeller**: diameter and blade count from `engines[]`; pitch type (fixed / two-position /
  constant speed) and geometric pitch from the flight data. Thrust and power coefficients
  `CT(J)`, `CP(J)` from a generic blade-element-derived table scaled by pitch/diameter (no
  per-aircraft tables). Constant-speed props hold the commanded rpm by changing pitch.
- **Effects**: thrust along `thrust_dir` at `thrust_point`; reaction torque on the airframe
  (opposite to `spin_sign`); P-factor as the propeller's normal force with α of the disc;
  gyroscopic torque through H in the inertia adapter (§5.4); slipstream from momentum theory
  added to the strips and bodies inside the disc's swept tube behind it (axial only; swirl is a
  later refinement).
- **Engine count**: any number; each engine has its own throttle, pitch and magneto inputs, mapped
  from shared controls by default.

### 6.5 Landing gear

- Each `gear.legs[]` entry: contact point `Pt_Gear_Contact_*` (positions read from the `.glb`
  nodes or the fsim, whichever carries them), `radius_m`, `strut_travel_m`, `steerable`,
  `kind: skid`.
- Strut: spring-damper along the body up axis. Stiffness chosen so that the static load on that
  leg (from the leg positions and the centre of mass) compresses it to half its travel; damping
  ratio 0.6; a hard stop at full travel.
- Ground: a `groundAt(x, z) → { height, normal }` function, flat `GROUND_LEVEL` today, replaceable
  by USF terrain (stage 10b) later.
- Tyre: rolling resistance, lateral force linear in slip angle up to a friction limit; skid:
  sliding friction only. Wheel brakes and a steerable tail wheel only where the flight data says
  the aircraft has them (the Fokker D.VII has no brakes).
- **Retractable gear** (`gear.retractable`, the Łoś): a gear up/down input; extension and
  retraction take a fixed time from the flight data; a leg produces ground force only when fully
  down and locked; the gear's drag (`extra_drag` entries tagged `gear`) scales with the extension
  fraction. Retracted legs that touch the ground give no force (a belly landing is a crash, out
  of scope).
- Gear animation outputs: compression per leg, wheel rotation, extension fraction.

### 6.6 Atmosphere

ISA 1976, sea level 15 °C, 101 325 Pa. Altitude = world Y above sea level (plus the scene's
location altitude). Calm air. Mach is computed and exposed for §8.

### 6.7 Per-aircraft flight data file

`src/aircraft/<id>/flight.ts`, one typed object per aircraft, holding **only what geometry cannot
give**, each value with its source (spec row, published figure or "assumed"):

```ts
{
  id: 'fokker_d7',
  airfoils: { Wing_Upper: { alpha0_deg, cl_max, cd0, stall_width_deg }, … },  // by panel name prefix
  bodies: [{ name: 'fuselage', point_m, cd_a_m2, side_cd_a_m2 }],
  extra_drag: [{ name: 'wires_and_struts', point_m, cd_a_m2 }, …],
  engines: [{ power_kw, rpm_rated, altitude_law: 'unsupercharged' | { rated_altitude_m },
              rotary, rotating_inertia_kgm2, idle_fraction,
              start: { catch_rpm, crank_timeout_s, starter_torque_nm },      // §7.3, defaults allowed
              prop: { pitch: 'fixed' | 'two_position' | 'constant_speed', pitch_m, … } }],
  linkages: { stick_rate_deg_s: 120, flap_rate_deg_s, throttle_rate_per_s },  // §7.3, defaults allowed
  slats: { open_alpha_deg: [start, end], cl_max_increment, … },             // Łoś only
  gear: { brakes, tail_wheel_steering, retract_time_s? },                    // retract time: retractable only
  cruise_kmh,                                                                // airborne start (§7)
  published: [                                // every entry: value, source, mass_kg, configuration
    { kind: 'vmax', kmh, altitude_m, mass_kg, config: { gear: 'up', flaps_deg: 0 }, source },
    { kind: 'time_to_altitude', altitude_m, seconds, mass_kg, source },
    { kind: 'climb_rate', ms, altitude_m, mass_kg, source },
    { kind: 'stall' | 'landing_speed', kmh, mass_kg, flaps_deg, source },
    { kind: 'ceiling', altitude_m, mass_kg, source },
    { kind: 'takeoff_roll', m, mass_kg, source },
  ],
  crash: { gear_sink_ms: 3, airframe_impact_ms: 2 },                        // §6.9, defaults
  calibration: { cd0: 1, cl_max: 1, power: 1, prop_efficiency: 1 },
}
```

**Mass in tests.** Each test flies at the `mass_kg` of the figure it checks. When a source gives
no mass, the WWI "loaded" weight (= `fsim.mass.max_takeoff_kg` for these aircraft) is assumed and
marked so. The inertia tensor stays the reference one (an accepted approximation; fuel and bombs
sit near the centre of mass). The app flies at `fsim.mass.reference_kg`.

### 6.8 Calibration

Only the four multipliers in `calibration`, all 1 at start. They are tuned per aircraft against
`published` and every value ≠ 1 gets a comment with the reason. Order, so that few figures pin
few knobs: `power` stays 1 (engine power is a published input, not a fit); `cd0` is fitted to
maximum speed; `prop_efficiency` to the climb figure; `cl_max` only when a stall or landing speed
is published, otherwise it stays 1. If a figure cannot be met within
±10 % with multipliers between 0.7 and 1.4, that is a modelling bug to fix in the shared code, not
a reason to widen the range.

### 6.9 Airframe–ground contact and crashes (added 2026-12-09, owner)

- **Contact points**: the vertices of `COL_Hull` from `<id>_colliders.glb` (a convex hull that
  encloses every visual vertex within `colliders.hull_tolerance_m`), deduplicated at load (the
  mesh repeats vertices; a few hundred unique points per aircraft), in the model frame. Reading
  them needs the `.glb` binary chunk (POSITION accessor, float32), so `glb.ts` reads both chunks.
- Each step every hull point is tested against `groundAt`. A point below the surface gets the
  same treatment as a gear leg: a stiff spring-damper along the ground normal (stiffness from the
  aircraft's weight, so that the whole weight on three points sinks at most a few centimetres)
  plus sliding friction (μ = 0.5, grass/earth). This gives nose-overs, wingtip strikes, tail
  scrapes and belly landings with no special cases. Gear legs keep their own model; hull points
  near a gear contact point (within the wheel radius) are skipped while that leg is down, so the
  wheels, not the hull, carry the aircraft.
  *Amended 2026-12-13 (owner):* the hull points are solved at velocity level instead, as
  rigid-body engines do (sequential impulses, as in Bullet): against the step's velocities under
  every other load and gravity, each point's normal impulse keeps it out of the ground (never
  pulling, with a Baumgarte push out of any penetration beyond 5 mm, and speculative contact for
  points about to land), and its friction impulse stays within μ = 0.5 of it, each with the point's
  own effective mass; the impulses reach USF as force and torque over the step. The spring-damper
  matched Bullet 3.2.7 only at 480 Hz; at 60 Hz the points far from the centre of mass diverged
  and flung the aircraft up. The solver matches Bullet at 60 Hz (slides, nose-overs, a 1 m drop,
  a wingtip strike; `hull-contact.test.ts`). A hull contact is reported (for the crash check
  below) where its normal impulse is not zero, with the point's normal speed before the step.
  While retractable gear is not down and locked, `COL_Hull` (built on the extended wheels) is
  replaced by the extreme drawn points of every part but the gear and legs (`hullGearUp`).
- **Crash**: the flight ends when
  - a hull point (not a gear leg) hits the ground with a normal speed above
    `crash.airframe_impact_ms` (default 2 m/s), or
  - a gear leg is loaded past its ultimate load: 1.5 × its peak load in a touchdown at the design
    sink speed `crash.gear_sink_ms` (default 3 m/s; from the flight data with a source where
    known), worked out at build from the leg's spring, damper and travel. *Amended 2026-12-13
    (owner): no crash at a set sink speed or on reaching full travel; what the gear takes follows
    from its physics, so a firm touchdown bounces or rolls out and only a load the gear cannot
    carry breaks it.* A leg's travel is its strut travel plus its tyre's deflection (assumed 15 %
    of the wheel radius; a skid has none), or
  - the aircraft touches the ground with retracted gear.
- After a crash the aircraft entity is stopped (velocities zeroed, the flight system stops
  writing forces, the body is set `kinematic`), a `FlightStatus` (`flying` / `on_ground` /
  `crashed`, with the reason) is exposed for the UI, and the reset action puts the aircraft back
  at its start (§7). No damage model, no debris.
  *Amended 2026-12-13 (owner; damage model, `2026-12-13-damage-model-design.md`):* for an
  aircraft with a part model (`structure.limitLoadFactor` in its flight data and `COL_*` part
  primitives) the rules above give way to the parts' strength. Each step every part's root load
  (the subtree's external loads less its mass times the aircraft's motion) is checked against its
  ultimate strength, 1.5 × its largest load over the design conditions; past it, the part and its
  children break off, one failure per step, and the airframe loses their strips, hull points,
  engines, legs, mass and inertia. A broken leg is a broken part, not a crash; there is no crash at
  a set impact speed. The aircraft crashes only when the load on its fuselage passes
  1.5 × n_limit × m × g (`airframe_impact`). No freeze: after a crash the physics goes on (engines
  stopped, the pilot's commands ignored), and the wreck sleeps (`kinematic`) once it has been still
  for 3 s. R restores the whole aircraft. An aircraft whose `COL_Hull` is unusable touches the
  ground with its parts' primitive corners instead. Without a part model the rules above stand.
- A validation check, run by a test per aircraft and logged as a warning at load (the aircraft
  still flies): every hull point lies inside `fsim.bounds_m` widened by `hull_tolerance_m`. **At the time of writing every colliders file fails it**: the hulls reach
  past the airframe (Fokker D.VII: x ±5.12 m against `bounds_m` ±4.45 m; PZL.37: ±11.2 against
  ±8.97; Bristol F.2B: ±17.6 against ±6.0), although the READMEs promise 0.02 m. This is an
  export bug in `tools/aircraft/*` (fixed separately); hull contact (§11 step 4a) needs the
  re-exported colliders files and its tests stay red until then.

### 6.10 Vehicle–vehicle collisions (designed now, built with the second vehicle)

Today the world has one aircraft, so there is nothing to collide with or test against. The
design, so nothing above has to change later:

- **Event**: `CollisionEvent { a: Entity, b: Entity, point: Vec3, relativeSpeedMs: number }`,
  emitted by a `createCollisionSystem` that runs after `PhysicsSystem`.
- **Detection (approach A, chosen)**: in the app, no dependency. Broadphase by bounding spheres
  (from `fsim.bounds_m`), narrowphase on the `COL_*` primitives of the colliders file (sphere,
  capsule, box with `orientation_deg`), world-transformed from each entity's pose. A sweep over
  the step (start and end pose) so fast closing speeds do not tunnel.
- **Response**: none physical. For aircraft any mid-air collision is a crash of both (§6.9
  status, reason `collision`). Ground vehicles, when they exist, decide their own response.
- **Approach B, later**: an external engine adapter `@usf/physics-rapier` in the USF repository
  (Blueprint OD-3, needs a Dependency Record) when vehicles must push or rest on each other. The
  flight model keeps writing `Forces`, so it does not change.

## 7. Controls, aircraft state and extensibility (rewritten 2026-12-09, owner)

### 7.1 Pattern

There is **no single state machine for the whole aircraft**. One machine over flight phases
(parked → start-up → taxi → takeoff → flight → landing) multiplies with every subsystem (engine ×
gear × flaps × phase) and makes the physics depend on a mode, which breaks at the transitions (a
bounce on landing). Instead:

- **Orthogonal small state machines** only for subsystems that really have discrete states:
  each engine, the landing gear, the flight status. They run side by side, like the regions of a
  statechart.
- **Continuous state** (rpm, surface deflections, lever positions, the body's motion) is
  integrated, never switched.
- **Composition**: the aircraft is the list of subsystems and elements that `buildAirframe`
  creates from `fsim` and the flight data. Nothing is hard-wired per aircraft.

State machines are TypeScript discriminated unions with a pure transition function
`(state, inputs) → state`. No library (a state-machine library would be a new dependency for
what a `switch` does).

### 7.2 Aircraft state

One ECS component, `AircraftState`, plain serialisable data. The flight system writes it; only
`status` is written by the status system:

```ts
interface AircraftStateData {
  commands: PilotCommands;             // layer 1 result of this step (instruments, replays)
  cockpit: CockpitControls;            // layer 2
  subsystems: Record<string, unknown>; // layer 3, keyed by subsystem id, each owned by its module
  aero: { downwashRad: number };       // element-side memory (downwash lag)
  status: FlightStatus;                // layer 6
  outputs: FlightOutputs;              // read-only view for renderer and instruments
}
```

Being plain data, it can be saved, replayed, sent over a network later, and moved into a Web
Worker with the physics (USF §8.6).

### 7.3 Subsystems

```ts
interface Subsystem<S> {
  readonly id: string;                                      // 'engine_1', 'gear', 'linkage_aileron'
  init(airframe: Airframe): S;
  update(state: S, ctx: SubsystemContext, dt: number): S;   // state machine + continuous state, pure
  loads?(state: S, ctx: SubsystemContext): readonly Load[]; // forces it produces itself (optional)
  outputs?(state: S): Readonly<Record<string, number>>;     // instruments and animation
}
// SubsystemContext: cockpit controls, kinematics, air, ground, and the read-only outputs of the
// subsystems before it in registry order.
```

Subsystems built for this design:

- **Piston engine** (one per `engines[]` entry with `kind: piston_prop`), state machine:

  ```
  off ──start command, magnetos on──► cranking ──rpm ≥ catch rpm──► running
   ▲                                   │ not caught in crank_timeout_s     │ magnetos off
   └───────────────────────────────────┴───────────────────────────────────┘
  ```

  The state only chooses **which torque acts** on the engine–propeller shaft: the starter's in
  `cranking`, combustion (throttle, altitude) in `running`, none in `off`. Shaft rpm is continuous
  (`I·dω/dt = Q_engine − Q_propeller`), so the propeller spins up on start, slows after a stop,
  and windmills in a dive. How the real aircraft was started (hand propping for WWI types) is
  abstracted to the same starter torque. `catch_rpm`, `crank_timeout_s` and the starter torque
  come from the flight data (§6.7), with defaults.
- **RPM control**: on a fixed-pitch propeller rpm follows the throttle. On a constant-speed
  propeller (the Łoś) the rpm lever sets the governor's target and the governor changes pitch.
- **Landing gear** (retractable aircraft), state machine
  `down_locked ⇄ retracting / extending ⇄ up_locked` with the extension fraction continuous;
  fixed gear is always `down_locked`.
- **Control linkages** (one per control kind: aileron, elevator, rudder, flap, trim tab): the
  cockpit control sets a target deflection; the surface moves towards it at a rate limit (deg/s
  from the flight data; default 120 deg/s for stick-driven surfaces, slower for flaps); the
  deflection is mapped with `command_sign` and `min_deg` / `max_deg` from fsim. Signs:
  `roll +1` = right wing down (right aileron trailing edge up), `pitch +1` = nose up (elevator
  trailing edge up), `yaw +1` = nose right (rudder trailing edge right).

The ailerons end to end: stick right → `roll = +1` → linkage targets → right aileron up, left
down → the strips under each aileron change lift → rolling moment → the aircraft rolls; the same
deflections turn the `Aileron_L/R` pivots of the 3D model, so what is seen matches the physics.

### 7.4 Flight status

State machine `flying ⇄ on_ground → crashed`, derived after each physics step from the contacts
(§6.9); `crashed` is sticky, with its reason, until `reset`. It only observes: no force depends
on it, except that `crashed` stops the flight system (§6.9).

### 7.5 Model API

```ts
computeLoads(airframe, kinematics, state, air, ground): Loads    // pure: body force and torque,
                                                                 // rotor angular momentum,
                                                                 // contacts, outputs
advance(airframe, state, commands, loads, dt): AircraftStateData // layers 1–3 and element
                                                                 // memory, pure
```

The trim solver calls `computeLoads` with steady values (engines `running`, rpm at equilibrium,
downwash at its steady value).

### 7.6 Extending later

| Need | Where it goes | Core changes |
|---|---|---|
| New engine kind (jet, turboprop) | new subsystem module + registry entry by `kind` | none |
| Fuel, electrics, hydraulics, damage, weapons | new subsystem | none |
| Pilot assists, autopilot, fly-by-wire | command filter between layers 1 and 2 | none |
| New control surface kind (spoilers, levered slats, airbrakes) | new linkage kind + its strip effect | strip effect only |
| New aircraft | `.glb` + flight data file | none |
| New input device | USF input map | none |

### 7.7 Input actions, start, outputs

- **Input actions** (added to `src/input-map.ts`): `pitch`, `roll`, `yaw` (keyboard and gamepad
  axes), `throttle` (up/down on the keyboard, axis on the gamepad), `rpm` (up/down, constant-speed
  propellers only), `engineStart`, `engineStop` (all engines; per-engine selection later),
  `magnetos`, `flaps` (up/down notches), `trim` (up/down), `brakes`, `gear` (toggle), `reset`
  (key R). Key bindings are left to the builder, without conflicts with the camera keys.
  *Amended 2026-12-13 (owner):* the stick keys are rate actions `pitchKeys`, `rollKeys` (0.5 of
  the travel per second) that move a held stick, which stays where they leave it; `stickCenter`
  (Space) centres it; the `pitch`/`roll` axes (gamepad) add to the held stick. A HUD indicator
  draws the stick, pedals, throttles and trim. An input
  the aircraft has no device for does nothing. The placeholder `moveX/Y/Z` actions and the hover
  system are removed.
- **Trim is honest.** Only an aircraft with an in-flight trim device (the Łoś's elevator tabs)
  has trim. The WWI aircraft have none (the D.VII's stabiliser is set on the ground): they fly
  hands-off at one speed set by their rigging and need stick pressure at any other.
- **Start**: airborne at 1000 m above the ground, in level flight, engines `running`. The trim
  solver finds speed, attitude and throttle **with the stick centred**, so nothing jumps when the
  player takes over: an aircraft with a trim tab is trimmed at `cruise_kmh` by the tab; one
  without starts at its hands-off speed (if that is not a plausible flying speed, the rigging or
  the model is wrong and a test says so). Retractable gear starts up. A **ground start** (URL
  parameter) puts the aircraft on its wheels with engines `off`, gear down, brakes on: the player
  starts the engines and takes off.
- **Outputs and animation (in scope)**: the renderer turns `Prop_n` about its spin axis by the
  integrated shaft angle and shows `Prop_n_Disc` above a blur rpm; control-surface pivots follow
  the linkage deflections; gear legs follow compression and extension. Instruments get IAS,
  altitude, vertical speed, rpm per engine, α, β, Mach. A minimal on-screen line shows the status
  (and the crash reason).
- Cameras keep working as they are; no camera may go below the terrain.

## 8. Room for jets (designed now, built later)

- `engines[].kind` already allows `jet` and `turboprop`. The element list is open: a `turbojet` /
  `turbofan` element (thrust vs. throttle, Mach and density, spool-up lag, afterburner) is added
  next to the propeller element without changing `model.ts`.
- Strips already know the local Mach. Compressibility enters as corrections inside the strip
  function: Prandtl-Glauert on the lift slope below the critical Mach, drag rise above the drag
  divergence Mach from the Korn equation (needs thickness ratio, §10).
- Flight control systems (stability augmentation, fly-by-wire) sit between `FlightControls` and
  the surface deflections, the same place as the later pilot assists.
- The ISA table already reaches 20 km.

## 9. USF follow-ups (proposed to the USF repository, not done here)

1. Diagonal or full tensor inertia in `RigidBody` (ADR 0004 open question 1): removes the
   adapter in §5.4.
2. Atmosphere state (density, pressure, temperature, wind) in `@usf/environment`: generic, any
   simulator needs it; the app's `atmosphere.ts` moves there when it exists.
3. Terrain height query (stage 10b) for `groundAt`.

## 10. App follow-ups (after this design)

- **fsim schema 2**: `build.py` / `lib/measure.py` of each aircraft export the quarter-chord line
  per panel, thickness ratio per panel, and body geometry (wetted, frontal and side area, length);
  the flight data file then keeps only non-geometric values. Needs Blender and regenerating the
  models, so it is its own task.
- Pilot assists layer. Wind and turbulence. Crash detection with colliders (needs an external
  physics engine adapter in USF).

## 11. Delivery order and tests

0. Gather published performance for the Fokker D.VII and the PZL.37 Łoś (§3 goal 2) into their
   flight data files, each figure with source, altitude, mass and configuration.
1. `glb.ts`, `fsim.ts`, `atmosphere.ts`, `inertia.ts` with unit tests (ISA reference values;
   adapter vs. a hand-computed tensor case; all five `.glb` files parse).
2. Strips, bodies, `build.ts`, `model.ts` with element unit tests and **physics sanity tests** on
   the real airframes: symmetric flight gives no roll or yaw moment; `∂Cm/∂α < 0` about the centre
   of mass (static stability); positive dihedral gives a restoring roll with sideslip; the fin
   gives weathercock stability; roll rate gives a damping moment.
2a. Layers 1–3 (§7): commands, cockpit controls, the subsystem interface and registry, control
    linkages, the engine and gear state machines, with unit tests: stick right deflects the right
    aileron up and the left down at the rate limit and within fsim limits; `engineStart` with
    magnetos on goes `off → cranking → running` and the shaft spins up; magnetos off stops
    combustion and the propeller runs down or windmills; the gear goes up and down in its time.
3. Propeller, engine, trim solver; airborne start in the app; the **published-performance tests**
   for the Fokker D.VII (biplane, fixed pitch, no brakes) and the PZL.37 Łoś (two engines, flaps,
   variable pitch, twin fins).
4. Gear and ground start (engines off: start them, take off); takeoff-roll tests where
   published; renderer animation of propellers, control surfaces and gear; status line.
4a. Hull contact and crashes (§6.9): an aircraft at rest stays on its wheels with no hull
    contact; braking hard in a taildragger at speed noses it over onto the propeller/nose hull
    points; a wings-level touchdown at 1.5 m/s sink is a landing, at 4 m/s a crash; a wingtip
    dragged on the ground at speed is a crash; reset restores the start state.
4b. Vehicle–vehicle collisions (§6.10): not built in this plan; only the `CollisionEvent` type
    is defined so `FlightStatus` can carry the reason.
5. Flight data for the Albatros B.II, Bristol F.2B and Fokker E.V (rotary): data only, no new
   code. If one of them needs new code, the shared model is missing something; fix it there.

Tests run in Node with Vitest (`npm test`), no rendering, no real time. Performance tests fly the
model with the same fixed step as the app.

## 12. Calls made in this document (for the owner to check)

- Flight data as a typed `src/aircraft/<id>/flight.ts`, not inside `extras.fsim` (the model prompt
  keeps flight-model data out of the `.glb`).
- Schema 1 is enough to start; the quarter-chord line is reconstructed and body drag comes from
  the flight data. Schema 2 is a follow-up (§10).
- Inertia adapter in the app instead of waiting for a USF change (§5.4).
- ISA atmosphere in the app; calm air.
- 4 strips per panel; downwash with a lag; biplane factor; no fuselage blanking.
- Airborne start by default, solved with the stick centred; ground start with engines off.
- Aircraft state: orthogonal small state machines (engines, gear, status) + continuous state,
  composed from subsystems by kind; no whole-aircraft state machine; no library (§7).
- Honest trim: no trim on aircraft without a trim device (§7).
- Retractable gear and automatic slats of the Łoś are in scope (§6.1, §6.5).
- Published figures are researched as part of the work; time to altitude is a valid climb test;
  missing figures are skipped, never invented; calibration order fixed (§6.8).
- Tests fly at the published figure's mass; the app at the reference mass; inertia not rescaled.
- Ground contact of the whole airframe through the `COL_Hull` vertices; crash thresholds
  2 m/s (airframe); a gear leg past its ultimate load (1.5 × a 3 m/s design touchdown); crash
  stops the aircraft, R resets (§6.9).
- Vehicle–vehicle collisions: own detection on `COL_*` primitives, crash on contact, built with
  the second vehicle; Rapier only when physical contact between vehicles is needed (§6.10).
- First two aircraft: Fokker D.VII and PZL.37 Łoś; the other three follow with data only.
- If the 60 Hz step proves unstable (gear, light aircraft at high roll rates), the loop's `dt`
  goes to 1/120 in `src/main.tsx` rather than adding substeps inside the flight model.

## 13. Left to the builder

- Exact empirical formulas and constants (lift slope, Oswald factor, flap effectiveness,
  downwash k, biplane factor, generic CT/CP tables) within the methods named above, each with its
  source in a comment.
- Module internals, names below the module level, test layout.
- Key bindings of the new actions.
- Where gear contact positions are read from (fsim or node positions), as long as Node tests can
  get them without three.js.
