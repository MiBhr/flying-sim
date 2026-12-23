# Damage model: breakable parts, debris, obstacles, overstress (design)

Status: draft for the owner's approval, 2026-12-13. Extends the flight model spec
(`2026-12-09-flight-model-design.md`, §6.9 "Airframe–ground contact and crashes").

## Intent

When the aircraft hits the ground or an obstacle, or is pulled too hard in the air, it should
break and tumble the way a real one would, depending on how and what it hit. For example:
- a wingtip strike tears off the wing panel;
- a nose-over breaks the propeller;
- a hard belly landing wrecks the gear but leaves the aircraft sliding;
- a tree trunk takes off a wing;
- too hard a pull-out folds the wings.

The owner asked for the whole thing at once, including pieces that come off and fly on their own.

The guiding rule (owner, 2026-12-13, memory "physics, not thresholds"): outcomes follow from the
modelled forces. A part breaks when the load it actually carries exceeds what it can carry. That
capacity is a physical limit (ultimate = 1.5 × limit design load), never a speed or angle set by
hand.

## Goals

- **Breakable parts.** The airframe is made of parts, each with a mass and a strength. A part
  breaks when the load at its attachment exceeds its ultimate load: loads from aerodynamics, from
  contact with the ground and obstacles, and from its own inertia.
- **A broken part leaves the aircraft.**
  - Its lift, drag, contact points, mass and inertia go with it.
  - The aircraft's centre of mass and inertia change.
  - The engine stops when its propeller or its mount breaks.
- **Debris.** The part continues as debris: its own rigid body with ground contact and drag,
  drawn with the aircraft's own meshes for that part.
- **No freeze on crash.** After a crash the simulation goes on: the wreck slides, flips and comes
  to rest by the same physics.
  - `crashed` becomes an outcome with a reason, set when the fuselage (the cockpit) itself fails.
  - Once crashed, the pilot's commands are ignored. R resets.
- **Obstacles.** Collision with scenery: buildings, tree trunks, and tree crowns as a soft drag
  volume. Contact is solved by the same velocity-level solver as the ground.
- **Overstress in flight.** Too much g or too fast a pull folds a wing or breaks off a tail
  surface, from the same strength check.
- **Generic.** It works for every flying aircraft (D.VII, Łoś) from data already in their files,
  with a validation test per aircraft.

## Non-goals

- Deformation, bending or partial damage of a part. A part is whole or gone.
- Fire, fuel leaks, pilot injury model, sounds, particles (dust, splinters).
- Damage from weapons. Collisions between two aircraft. Debris hitting debris.
- Repairing the aircraft. Reset (R) restores it.

## Anti-goals (a failure even if it works)

- **Hand-set outcomes.** Any outcome decided by a hand-set speed, angle or "if hit nose then X"
  rule.
- **Phantom breakage.** Breakage in ordinary flying, on landings the gear is built for, or on the
  takeoff run: a normal 3-point landing, a firm landing at 2 m/s, or a 4 g loop must not break
  anything.
- **Instability.** Debris or wreck behaviour that blows up numerically, as the old spring contact
  did at 60 Hz.
- **Load.** A frame-rate collapse: debris count and obstacle queries stay bounded.

## Constraints

- USF in `vendor/usf` is not edited. Debris bodies are ordinary USF entities (`RigidBody`,
  `Forces`, `LocalTransform`) integrated by USF's integrator. USF inertia is a scalar, so debris
  uses the same adapter the aircraft does (torque written as angular acceleration, §5.4).
- No new dependencies (collision geometry is written here, a few hundred lines).
- Fixed step 60 Hz. Everything must be stable at it (the contact solver already is).
- Domain code stays in this repository. Scenery is visual-only today, built in another session
  (`src/scenery*.ts`, `src/obstacle-limits.ts`). Obstacle collision reads its placement data
  through a small interface, without changing how the scenery is drawn.

## Approaches considered

1. **Breakable parts with physical strength (chosen by the owner).** Parts come from the colliders
   file. Strength is n_ult × each part's design load, computed at build. A broken part is removed
   from the airframe and becomes debris.
   - Outcomes emerge from loads.
   - It reuses the contact solver.
   - The data is mostly there already (part primitives, mass budget, surface names).
2. **Damage table by impact speed and attitude.** Rejected: contradicts "physics, not
   thresholds"; cannot tell a tree from a field.
3. **Finite-element or soft-body structure.** Rejected: far too heavy for a browser game, and
   needs structural data we do not have.

The owner chose approach 1 and asked for all of it at once (debris, obstacles and overstress
included) rather than in stages.

## Design

### 1. Parts (build time)

**Part list.** Parts come from the primitives in `<id>_colliders.glb`: every `COL_<Name>_<shape>`
except `COL_Hull` and `COL_Bounds`.
- D.VII: `Fuselage`, `Wing_Upper_R/L`, `Wing_Lower_R/L`, `StabH`, `StabV`, `Nose`, `Gear`.
- Łoś: `Fuselage`, `Wing_R/L`, `Nacelle_R/L`, `StabH`, `StabV_R/L`, `Prop_1/2`, `Gear_R/L`.

Each primitive (box, capsule, sphere with offset, orientation and size) is the part's shape.

Besides these, one part per engine propeller (`Prop_n`) and one per gear leg:
- **Propeller.** Its shape is the disc from the engine's `thrustPoint`, `spinAxis` and
  `diameterM`. Where the file already has a `COL_Prop_n` primitive, that one is used.
- **Gear leg.** A leg is already a part with an ultimate load (§6.9). `COL_Gear*` boxes are the
  legs' parts; a leg belongs to the gear part whose box contains its contact point.

**The fuselage is the root part.** Its capsule has the radius of the thickest section, so parts
attach towards its axis, not its surface. Everything else is attached to it, except a propeller (attached
to its engine's nose or nacelle part), a gear leg (attached to its gear part) and a fin that stands
clear of the fuselage (attached to the tailplane it touches, as on the Łoś).

**What a part owns.** Each element of the airframe belongs to exactly one part, by containment in
its primitive (nearest primitive by signed distance when none contains it; the fuselage last):
- **Strips:** by their surface name first (`Wing_Upper_R` → `COL_Wing_Upper_R_box`;
  `Stab_H_L/R` → `StabH`; `Stab_V` → `StabV`), else by containment of the strip point.
- **Hull points:** by containment.
- **Body elements, engines, legs:** by containment of their point.

**Mass.** Each part's mass comes from `fsim.mass.budget`, by keyword on the budget line:
- `wing` → the wing parts, by area share and side;
- `tail` → the stab parts by area;
- `stab`, `tailplane`, `elevator` → `StabH`; `fin`, `rudder` → `StabV`;
- `propeller` → propeller parts; `engine`, `nacelle`, `cowl`, `radiator`, `exhaust` → the
  nose or nacelle part nearest the line's `cg_m`;
- `undercarriage`, `gear`, `wheel` → gear parts nearest its `cg_m`;
- everything else → the fuselage.

The masses sum to the aircraft's mass. Each part's centre of mass is its share of the lines'
`cg_m`. Its inertia is that of a uniform box of the primitive's size, scaled to its mass (assumed).

**Visual nodes.** A part's nodes are the `Exterior` (and `Engine_Bay`) mesh nodes whose bounding
box centre lies inside the part's primitive: `Wing_Upper_L`, its markings, `Aileron_Upper_L_Hinge`
and so on. A node in no primitive stays with the fuselage. The renderer hides a broken part's nodes
and the debris draws clones of them.

**Validation test per flying aircraft:**
- every part has mass, and the masses sum to the total;
- every strip and hull point is owned;
- every gear leg and engine maps to a part;
- each wing panel owns its own strips.

### 2. Strength (build time)

Every part except the fuselage gets an **ultimate load**:
- an ultimate force F_ult and an ultimate moment M_ult at its attachment point;
- each is 1.5 × the largest limit load the part meets in a set of design conditions.

*Amended 2026-12-23, direction.* Engine mounts, nacelles and gear mounts have an ultimate load per
body axis: 1.5 × the largest design load along that axis, and along the main axis (the one carrying
the most) 1.5 × the largest design load as a whole, since the fitting is sized for its drag and side
share too. A mount sized by a hard landing therefore holds less against a blow from ahead. Every
other part has one strength for all directions: a wing or tail surface is not weaker fore and aft
for the small loads it is designed for there (assumed: its spars stand further apart than they are
deep), a propeller turns, and a leg is checked on its force alone.

**Attachment point.** For a box this is the centre of the face nearest the root part's primitive,
e.g. the root rib of a wing panel. A propeller's is its hub; a leg's is its strut top.

**Design conditions,** computed with the flight model at the reference mass:
- **(a) Manoeuvre.** Level flight trimmed at cruise, every load scaled by the limit load factor
  n_limit. This sizes the wings, and the tail's balancing load.
- **(b) Control.** At manoeuvring speed V_A = V_stall·√n_limit, full deflection of the part's own
  control surface. This sizes the tailplane, the fin and an aileron-carrying wing.
- **(c) Inertia.** The part's own weight × n_limit along each body axis. This sizes the nose or
  engine mount, nacelles and anything with little aerodynamic load.
- **(d) Gear.** The existing ultimate load of the leg (§6.9, from the design sink speed).
  Unchanged.
  *Amended 2026-12-23:* the structure behind the gear is sized by the legs' limit loads on top of
  the air loads of level flight sinking at the gear's design speed (the wings still lift at
  touchdown), times the fitting factor 1.15 (CS 23.625; assumed for older aircraft), so that the
  leg fails first. The legs' loads are taken level and in the attitude the aircraft stands in: a
  taildragger's three-point landing, where the vertical leans forward in the body.
- **(e) Propeller.** The blade's bending strength: its centrifugal load at rated rpm is its design
  load (assumed). A blade touching the ground while turning meets it within a fraction of a
  revolution, so a spinning propeller breaks on a strike. A stopped one breaks only under a large
  load.

**Load factor.** n_limit comes from new flight data, `structure: { limitLoadFactor, source }`:
- **D.VII** ≈ 6, from the 1918 Idflieg strength rules for single-seat fighters, to be checked
  against a source when the data is written (assumed until sourced).
- **Łoś** ≈ 3.5–4, a medium bomber (assumed until sourced).

**Fuselage.** It is the root and does not detach. Its check (section 5) uses condition (c) for
the whole aircraft: n_limit × the aircraft's weight at the cockpit.

### 3. Loads on each part (every step)

After the step's loads are computed, the load each part carries at its attachment is found from
Newton's law, applied to the part alone:

  F_root = Σ F_ext,part − m_part·(a_part − g)
  M_root = Σ (r_i − r_root) × F_i − (inertial moment of the part about r_root)

**External forces on the part:**
- its strips' aerodynamic forces (computed per strip already);
- its hull points' contact impulses ÷ dt (the solver returns them per point);
- obstacle contacts on its primitive;
- for a gear leg, its leg force.

**Inertial terms.** a_part is the acceleration of the part's centre of mass. It is found from the
whole aircraft's linear and angular acceleration this step: a + α × r + ω × (ω × r). That is known,
because USF applies exactly the forces the flight system writes.

**Check.** A part breaks when |F_root| > F_ult or |M_root| > M_ult, with either taken per axis
for the parts whose strength has a direction (section 2). After a break the step is solved again
without the lost part; a part that this overloads breaks at the end of the step, once it has passed
the load on, so that the aircraft does not go on through the obstacle. Breaking is
checked in tree order, from the root outward: a wing that breaks takes its aileron, and a nose
that breaks takes its propeller.

**Contact spikes.** The solver's per-point impulses are exact for the step. They are not filtered:
a real hit is a short, high load, which is what breaks parts. The design conditions keep ordinary
landings below the limit, and the tests check that (anti-goal "phantom breakage").

### 4. Breaking (every step)

A broken part leaves the airframe. `damagedAirframe(airframe, broken)` is pure and memoised per
set of broken parts. It returns a new `Airframe` with:
- the part's strips, hull points, body elements, legs and engines (thrust) removed;
- the hull points of the parts that are left replaced by the extreme points of what is drawn of
  them (as for debris, §6): the convex hull of the whole aircraft has few points on the fuselage,
  so a wreck tipped into the ground (a gear part standing on its wheels keeps its own);
- `massKg` and `inertiaBody` recomputed;
- every body-frame position shifted so the origin stays at the new centre of mass.

**The flight system keeps the current airframe.** On a break it:
- moves the entity by the centre-of-mass shift, so the aircraft does not jump;
- keeps its velocity at the new centre of mass (v + ω × Δc);
- tells the renderer the visual offset and which nodes to hide;
- spawns the debris.

**Engines.**
- An engine whose propeller part breaks stops: the shaft has no load and no fuel cut-off model,
  so the mount is assumed to tear the engine apart.
- An engine whose mount part (nose or nacelle) breaks is removed with it.
- Their state reads "broken" on the engine HUD.

**Gear leg.** A leg that exceeds its ultimate load breaks as a part: the leg leaves, and the hull
points near it are no longer skipped. This replaces the `gear_overload` crash. A gear-up or
broken-gear landing is then a belly landing, and the fuselage check decides it. This replaces the
`gear_up_landing` crash, so `gear_overload` and `gear_up_landing` stop being crash reasons.

### 5. Crash and wreck

`crashed` (reasons below) is set when the fuselage check fails:
- **`airframe_impact`:** the load at the cockpit, i.e. the fuselage's contact load, exceeds
  n_ult × the aircraft's weight.

It replaces the 2 m/s hull-impact rule (owner: physics, not thresholds). In a structural failure
in flight the aircraft keeps flying with what is left, so no crash reason is set; the HUD shows
the lost parts.

**After `crashed`:**
- the pilot's commands are neutral;
- the physics goes on, with no `kinematic` freeze;
- the status line shows the reason;
- R resets as today.

**Wreck at rest.** Once the wreck and its debris have been still for 3 s, they sleep: they go
`kinematic` and their contact is no longer solved, which keeps the frame rate.

### 6. Debris

A broken part becomes its own entity:
- `RigidBody` with the part's mass, plus `Forces` and `LocalTransform`;
- its pose is the part's pose at the break;
- its velocity is the aircraft's velocity at the part's centre of mass, and the aircraft's
  angular velocity.

**Each step it gets:**
- **Contact:** the extreme points of its drawn meshes (without a visual model, the aircraft's hull
  points it owned) against the ground and obstacles, through the same solver (`hullContactForce`), with its own mass and inertia. A part
  with fewer than 4 hull points uses the corners of its primitive.
- **Drag:** a tumbling flat plate, Cd ≈ 1.2 on the part's projected area along its velocity
  (assumed). A wing panel flutters down; it does not glide away.
- **Inertia:** the same adapter as the aircraft (scalar USF inertia of 1, torque written as
  angular acceleration).

**Drawing.** Debris is drawn by cloning the part's visual nodes under a group at the part's
pose.

**Limits.** At most 12 debris bodies; the oldest sleeping one is removed first. Debris sleeps like
the wreck, and goes on reset.

### 7. Obstacles

**Interface.** `ObstacleField` gives, for a world region (an axis-aligned box), the obstacle
primitives in it:
- **Buildings:** oriented boxes, rigid.
- **Tree trunks:** vertical capsules, rigid.
- **Tree crowns:** spheres or ellipsoids, soft.

It is built from the scenery's placement data, with an adapter over what the scenery session
exposes, and a uniform grid (cell 50 m) for the queries.

**Rigid obstacles.** Each part's primitive is tested against the obstacles near it: box–box by
the separating axis test, box/capsule/sphere against a capsule by closest points. Every contact
(point, normal, depth) joins the same velocity-level solve as the hull points, with friction
μ = 0.5. The impulses count toward that part's load (section 3). Hull points are not used here:
they are about 1 m apart along a leading edge and would let a 0.3 m trunk slip between them.

**Tree crowns.** Flying into a crown gives every strip inside it a drag force of
½ρV²·Cd_foliage per unit area, with Cd_foliage ≈ 0.5 per metre of crown crossed (assumed). It
loads that part: a fast pass through a crown can break a wing, a slow one only drags.

**Ground.** Unchanged: hull points against `GroundFn`.

### 8. Overstress in flight

There is nothing separate to build: section 3 runs in flight too. The aerodynamic and inertial
loads of a hard pull-up reach the wing roots, and a wing whose root moment exceeds M_ult folds.
The tail breaks the same way under a violent control input at high speed.

**Test.** D.VII:
- a 4 g pull-up does not break anything;
- a pull to about 10 g at high speed breaks the wings (n_ult = 9 with n_limit 6).

### 9. HUD

- **Status line:** the crash reason, plus the parts lost ("lost: upper wing L, propeller").
- **Engine panel:** "BROKEN" for an engine that has stopped for good.
- **Telemetry:** gains a "Damage" section listing each part's load as a share of its ultimate,
  the highest 5, visible with the telemetry panel. This shows what is close to breaking during a
  hard landing.

## Builder's calls (marked as assumed in code)

- Part inertia: a uniform box of the primitive's size.
- Propeller strength: its centrifugal design load.
- Debris drag: Cd 1.2.
- Foliage drag: 0.5 per m.
- Sleep after 3 s still.
- Debris limit 12.
- Obstacle grid cell 50 m.
- n_limit 6 (D.VII) and 3.5 (Łoś) until sourced.

## Testing

- **Parts and masses** per aircraft (section 1 validation).
- **Strength:** each part survives its own design conditions at limit load, and breaks at
  1.05 × ultimate.
- **Phantom-breakage guards,** with headless flights: a scripted landing at 81 km/h and
  0.4 m/s sink (from the landing runs this session); a 2 m/s firm landing; the takeoff run; a
  4 g pull-up. None breaks anything.
- **Breakage cases:**
  - 15 m/s at 20° bank with a wingtip strike: that wing panel breaks, debris exists, and the
    aircraft rolls toward the lost side;
  - nose-over at 20 m/s with the engine running: the propeller breaks;
  - 4.5 m/s sink: the gear breaks, the aircraft slides on its belly and is not crashed by that
    alone;
  - a 10 g pull at high speed: the wings fold;
  - flying through a tree trunk at 100 km/h: the hitting wing panel breaks.
- **Stability:** debris and the wreck come to rest within 10 s without energy gain (the energy
  check from the Bullet comparison).
- **Centre-of-mass shift:** after a break, the aircraft's world position of every remaining part
  is unchanged on the step of the break.

## What is left to the builder

- Internal module layout (suggested: `src/flight/damage/` for parts, strength, loads, damaged
  airframe; `src/flight/obstacles/`; `src/debris/` for the debris system and renderer).
- Exact data field names, the HUD's look and the grid layout.
- How the scenery adapter reads the placement data, coordinated with the scenery session's
  modules.
