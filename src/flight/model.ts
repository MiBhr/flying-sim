// The flight model (spec §5.2, §7.5): `computeLoads` turns the aircraft's state and motion into
// forces (pure), `advance` moves the commands, cockpit, subsystems and element memory one step
// (pure). Body frame inside, world frame at the boundary.

import { type Quat, VEC3_ZERO, type Vec3, vec3Add } from '@usf/core';
import { isTurbofan } from './aircraft-data.js';
import type { Airframe, Strip } from './airframe.js';
import type { Air } from './atmosphere.js';
import { initialCockpit, updateCockpit } from './cockpit.js';
import type { PilotCommands } from './commands.js';
import { bodyForce } from './elements/body.js';
import { centreShift, waveDragArea } from './elements/compressibility.js';
import { fuselageSidewash } from './elements/fuselage-flow.js';
import { gearLegForce } from './elements/gear-leg.js';
import {
  type ContactPoint,
  groundContactPoints,
  hullSkipSet,
  solveContacts,
} from './elements/hull-contact.js';
import { inSlipstream, slipstreamVelocity, swirlVelocity } from './elements/propeller.js';
import { slenderBodyForce } from './elements/slender-body.js';
import { stripAlpha, stripForce, stripMoment } from './elements/strip.js';
import type { GroundFn } from './ground.js';
import { angularAccelerationWorld } from './inertia.js';
import {
  bodyToWorld,
  vec3Cross,
  vec3Dot,
  vec3Length,
  vec3Normalize,
  vec3Scale,
  vec3Sub,
  worldToBody,
} from './math.js';
import { collide } from './obstacles/collide.js';
import { NO_OBSTACLES, type Obstacle, type ObstacleField } from './obstacles/field.js';
import {
  type AircraftStateData,
  EMPTY_OUTPUTS,
  type FlightOutputs,
  NO_COMMANDS,
  NO_DAMAGE,
} from './state.js';
import { GEAR_DOWN, GEAR_UP, type GearState } from './subsystems/gear.js';
import { createSubsystems } from './subsystems/registry.js';
import type { MeasuredMotion, Subsystem, SubsystemContext } from './subsystems/subsystem.js';

/** World-frame motion of the centre of mass (the model origin). */
export interface Kinematics {
  readonly position: Vec3;
  readonly rotation: Quat;
  readonly velocity: Vec3;
  readonly angularVelocity: Vec3;
}

export interface Contact {
  readonly kind: 'gear' | 'hull' | 'obstacle';
  readonly index: number;
  /** Velocity along the ground normal, m/s (negative: sinking). */
  readonly normalSpeedMs: number;
  /** Gear leg: its normal force over its ultimate load (1 or more: it breaks). */
  readonly overload?: number;
}

/** The physics step the loads are applied over: the hull contact is solved for it (spec §6.9). */
export interface LoadStep {
  readonly dtS: number;
  readonly gravity: Vec3;
}

export interface Loads {
  readonly forceWorld: Vec3;
  readonly torqueWorld: Vec3;
  /**
   * `forceWorld`, `torqueWorld` with each contact's load on the structure in place of the impulse
   * that stops it within the step (`solveContacts`): what the parts' root loads balance.
   */
  readonly structuralForceWorld: Vec3;
  readonly structuralTorqueWorld: Vec3;
  readonly rotorMomentumWorld: Vec3;
  readonly contacts: readonly Contact[];
  readonly outputs: FlightOutputs;
  /** Total wing lift over q·S_wing (drives the downwash lag). */
  readonly wingLiftCoefficient: number;
  /**
   * External load on each part (damage model spec §3), indexed like `airframe.parts.parts`;
   * undefined without a part model. Their sum is the total load.
   */
  readonly partLoads?: readonly PartLoad[];
}

/** Force on a part and its moment about the centre of mass, body frame; gravity not included. */
export interface PartLoad {
  readonly forceBodyN: Vec3;
  readonly torqueBodyNm: Vec3;
  /**
   * A load on the part's own root only, not passed on to the parts it hangs on: a blade strike,
   * which breaks the propeller before its reaction reaches the shaft (damage model spec §2).
   */
  readonly rootOnly?: { readonly forceBodyN: Vec3; readonly torqueBodyNm: Vec3 };
}

const SEA_LEVEL_DENSITY = 1.225;
const G0 = 9.80665;
/** Below this airspeed the wing's lift coefficient (for the downwash) is referred to it, m/s. */
const DOWNWASH_MIN_SPEED_MS = 10;
/** Steering angle of a steerable or steering tail wheel at full pedal, rad (assumed). */
const MAX_STEER_RAD = 0.5;

const subsystemCache = new WeakMap<Airframe, readonly Subsystem<unknown>[]>();

export function subsystemsOf(airframe: Airframe): readonly Subsystem<unknown>[] {
  let list = subsystemCache.get(airframe);
  if (list === undefined) {
    list = createSubsystems(airframe);
    subsystemCache.set(airframe, list);
  }
  return list;
}

/** Mass now: the airframe's less the fuel burnt (engines with fuel data; the others' is left out), kg. */
export function currentMassKg(airframe: Airframe, s: AircraftStateData): number {
  let burnt = 0;
  for (const e of airframe.engines) {
    const engine = s.subsystems[`engine_${e.index + 1}`] as { fuelUsedKg?: number } | undefined;
    burnt += engine?.fuelUsedKg ?? 0;
  }
  return airframe.massKg - burnt;
}

function gearState(s: AircraftStateData): GearState {
  return (s.subsystems.gear as GearState | undefined) ?? GEAR_DOWN;
}

interface BodyMotion {
  readonly velocityBody: Vec3;
  readonly omegaBody: Vec3;
  readonly speed: number;
}

function bodyMotion(k: Kinematics): BodyMotion {
  // calm air (spec §6.6): the velocity relative to the air is the ground velocity
  const velocityBody = worldToBody(k.rotation, k.velocity);
  return {
    velocityBody,
    omegaBody: worldToBody(k.rotation, k.angularVelocity),
    speed: vec3Length(velocityBody),
  };
}

function subsystemContext(
  s: AircraftStateData,
  m: BodyMotion,
  k: Kinematics,
  air: Air,
  outputs: Readonly<Record<string, number>>,
  motion?: MeasuredMotion,
): SubsystemContext {
  return {
    cockpit: s.cockpit,
    kinematics: { velocityBody: m.velocityBody, omegaBody: m.omegaBody, altitudeM: k.position.y },
    air,
    airspeedMs: m.speed,
    motion,
    outputs,
  };
}

/** Outputs of every subsystem in registry order, merged. */
function subsystemOutputs(airframe: Airframe, s: AircraftStateData): Record<string, number> {
  const out: Record<string, number> = {};
  for (const sub of subsystemsOf(airframe)) {
    const state = s.subsystems[sub.id];
    if (state !== undefined && sub.outputs) {
      Object.assign(out, sub.outputs(state));
    }
  }
  return out;
}

function deflectionsFrom(outputs: Readonly<Record<string, number>>): Map<string, number> {
  const map = new Map<string, number>();
  for (const [key, value] of Object.entries(outputs)) {
    if (key.startsWith('deflection:')) {
      map.set(key.slice('deflection:'.length), value);
    }
  }
  return map;
}

function slatOpening(airframe: Airframe, strip: Strip, vLocal: Vec3): number {
  const slats = airframe.data.slats;
  if (!strip.slatted || slats === undefined) {
    return 0;
  }
  const alphaDeg = (stripAlpha(strip, vLocal) * 180) / Math.PI;
  const [open0, open1] = slats.openAlphaDeg;
  return Math.min(1, Math.max(0, (alphaDeg - open0) / (open1 - open0)));
}

/** Drag coefficient of an airbrake's plate (assumed: a flat plate's). */
const AIRBRAKE_CD = 1.2;

/** Foliage drag per metre of crown crossed (assumed). */
const FOLIAGE_CD_PER_M = 0.5;

const reachCache = new WeakMap<Airframe, number>();

/** How far the parts reach from the centre of mass, m; 0 without a part model. */
function partsReach(airframe: Airframe): number {
  let r = reachCache.get(airframe);
  if (r === undefined) {
    r = 0;
    for (const p of airframe.parts?.parts ?? []) {
      const s = p.primitive.size;
      r = Math.max(r, vec3Length(p.primitive.center) + 0.5 * Math.hypot(s.x, s.y, s.z));
    }
    reachCache.set(airframe, r);
  }
  return r;
}

/**
 * A part's point inside an obstacle came in through the face it crossed within this many steps
 * (the contact solver takes out a penetration over a few steps); after that, its nearest face.
 */
const ENTRY_HORIZON_STEPS = 3;

/** Contact points of the parts that are still on with the rigid obstacles `nearby`. */
function obstacleContactPoints(
  airframe: Airframe,
  k: Kinematics,
  nearby: readonly Obstacle[],
  dtS: number,
): ContactPoint[] {
  const model = airframe.parts;
  if (model === undefined) {
    return [];
  }
  const velocityAt = (p: Vec3) =>
    vec3Add(k.velocity, vec3Cross(k.angularVelocity, vec3Sub(p, k.position)));
  const out: ContactPoint[] = [];
  nearby.forEach((o, index) => {
    if (o.kind === 'crown') {
      return;
    }
    model.parts.forEach((part, tag) => {
      if (model.broken.has(part.id)) {
        return;
      }
      for (const c of collide(part.primitive, k, o, velocityAt, ENTRY_HORIZON_STEPS * dtS)) {
        out.push({
          arm: vec3Sub(c.point, k.position),
          normal: c.normal,
          depth: c.depth,
          tag,
          kind: 'obstacle',
          index,
        });
      }
    });
  });
  return out;
}

/**
 * A turning propeller whose blade touches the ground (damage model spec §2): the ground stops the
 * blade, so it meets the shaft's angular momentum within the step, as a force at the blade tip
 * along its path. Body frame; undefined when the point is not a turning propeller's.
 */
function propStrike(
  airframe: Airframe,
  part: number,
  pointBody: Vec3,
  outputs: Readonly<Record<string, number>>,
  dt: number,
): { force: Vec3; torque: Vec3 } | undefined {
  const p = airframe.parts?.parts[part];
  const e =
    p?.kind === 'prop' && p.engineIndex !== undefined ? airframe.engines[p.engineIndex] : undefined;
  if (e === undefined || e.broken === true || isTurbofan(e.data)) {
    return undefined;
  }
  const omega = ((outputs[`rpm:${e.index + 1}`] ?? 0) * 2 * Math.PI) / 60;
  if (omega <= 0) {
    return undefined;
  }
  const radius = e.diameterM / 2;
  const inertia =
    e.data.rotatingInertiaKgM2 + (e.data.rotary ? (e.data.engineInertiaKgM2 ?? 0) : 0);
  const r = vec3Sub(pointBody, e.thrustPoint);
  const radial = vec3Sub(r, vec3Scale(e.spinAxis, vec3Dot(r, e.spinAxis)));
  if (vec3Length(radial) < 1e-6) {
    return undefined;
  }
  // the ground pushes the blade against its motion
  const along = vec3Normalize(vec3Cross(radial, e.spinAxis));
  const dir = vec3Scale(along, e.fsim.spinSign);
  const force = vec3Scale(dir, (inertia * omega) / (radius * dt));
  return { force, torque: vec3Cross(pointBody, force) };
}

export function computeLoads(
  airframe: Airframe,
  k: Kinematics,
  s: AircraftStateData,
  air: Air,
  ground: GroundFn,
  step: LoadStep,
  /** Buildings and trees (damage model spec §9); none when left out. */
  obstacles: ObstacleField = NO_OBSTACLES,
): Loads {
  const m = bodyMotion(k);
  const rho = air.densityKgM3;
  const outputs = subsystemOutputs(airframe, s);
  const deflections = deflectionsFrom(outputs);
  const gear = gearState(s);
  const massKg = currentMassKg(airframe, s);
  const mach = m.speed / air.speedOfSoundMs;
  const compressible = airframe.data.compressibility;
  const flow = compressible === undefined ? undefined : { mach, data: compressible };

  let force: Vec3 = VEC3_ZERO;
  let torque: Vec3 = VEC3_ZERO;
  // the same loads by source, body frame (HUD telemetry)
  const sources = new Map<string, { force: Vec3; torque: Vec3 }>();
  // the same loads by part, body frame (damage model spec §3)
  const model = airframe.parts;
  const partF: Vec3[] | undefined = model?.parts.map(() => VEC3_ZERO);
  const partT: Vec3[] | undefined = model?.parts.map(() => VEC3_ZERO);
  /** Blade strikes, by part: on the propeller's own root only. */
  const strikes = new Map<number, { forceBodyN: Vec3; torqueBodyNm: Vec3 }>();
  /** `f`, `t` on the body (telemetry); `fPart`, `tPart` on the part's structure, if other. */
  const credit = (id: string, f: Vec3, t: Vec3, part = 0, fPart = f, tPart = t) => {
    const c = sources.get(id) ?? { force: VEC3_ZERO, torque: VEC3_ZERO };
    sources.set(id, { force: vec3Add(c.force, f), torque: vec3Add(c.torque, t) });
    if (partF !== undefined && partT !== undefined) {
      partF[part] = vec3Add(partF[part] ?? VEC3_ZERO, fPart);
      partT[part] = vec3Add(partT[part] ?? VEC3_ZERO, tPart);
    }
  };
  const add = (id: string, f: Vec3, at: Vec3, part = 0) => {
    const t = vec3Cross(at, f);
    force = vec3Add(force, f);
    torque = vec3Add(torque, t);
    credit(id, f, t, part);
  };
  const addTorque = (id: string, t: Vec3, part = 0) => {
    torque = vec3Add(torque, t);
    credit(id, VEC3_ZERO, t, part);
  };
  const brokenEngine = (subId: string): boolean => {
    const m = /^engine_(\d+)$/.exec(subId);
    return m !== null && airframe.engines[Number(m[1]) - 1]?.broken === true;
  };
  const enginePartOf = (subId: string): number => {
    const m = /^engine_(\d+)$/.exec(subId);
    return m === null ? 0 : (model?.enginePart[Number(m[1]) - 1] ?? 0);
  };

  // slipstream increment of each engine (far wake), from the thrust of the last step
  const slip = airframe.engines
    .filter((e) => e.diameterM > 0)
    .map((e) => {
      const thrust = e.broken === true ? 0 : (outputs[`thrustN:${e.index + 1}`] ?? 0);
      const axial = vec3Dot(m.velocityBody, e.thrustDir);
      const area = (Math.PI * e.diameterM * e.diameterM) / 4;
      const dv = slipstreamVelocity(thrust, rho, area, axial);
      // mass flow through the disc, which the flow crosses at the airspeed plus half the increment
      const massFlow = rho * area * Math.max(0, axial + dv / 2);
      const torqueNm = outputs[`propTorqueNm:${e.index + 1}`] ?? 0;
      return { e, dv, massFlow, torqueNm };
    });
  const downwashMs = s.aero.downwashRad * m.speed;
  const jetShare = airframe.data.slipstreamLift?.share ?? 1;

  let wingLift = 0;
  const liftDir = (() => {
    // unit vector ⟂ to the airflow in the body symmetry plane, towards body up
    if (m.speed < 1e-6) {
      return { x: 0, y: 1, z: 0 };
    }
    const v = vec3Scale(m.velocityBody, 1 / m.speed);
    const up = { x: 0, y: 1, z: 0 };
    const along = vec3Dot(up, v);
    const d = vec3Sub(up, vec3Scale(v, along));
    const len = vec3Length(d);
    return len < 1e-9 ? up : vec3Scale(d, 1 / len);
  })();

  airframe.strips.forEach((strip, stripIndex) => {
    const part = model?.stripPart[stripIndex] ?? 0;
    let v = vec3Add(m.velocityBody, vec3Cross(m.omegaBody, strip.point));
    if (strip.kind === 'stab_h' && downwashMs !== 0) {
      // the wing's downwash: air moving down past the tail
      v = { x: v.x, y: v.y + downwashMs, z: v.z };
    }
    if (strip.kind === 'wing' && airframe.fuselage !== undefined) {
      // the crossflow around the fuselage in a sideslip (its section is the wing's)
      v = vec3Sub(v, fuselageSidewash(airframe.fuselage, strip.point, -m.velocityBody.x));
    }
    const outside = v;
    for (const { e, dv, massFlow, torqueNm } of slip) {
      if (dv > 0 && inSlipstream(strip.point, e.thrustPoint, e.thrustDir, e.diameterM / 2)) {
        v = vec3Add(v, vec3Scale(e.thrustDir, dv));
        // the swirl: air turning with the propeller moves past the tail sideways. Not on the wing:
        // strips would credit it with far more roll than the torque the swirl carries (spec §6.5)
        const swirl =
          strip.kind === 'wing'
            ? VEC3_ZERO
            : swirlVelocity(
                e.thrustPoint,
                e.spinAxis,
                e.fsim.spinSign,
                e.diameterM,
                torqueNm,
                massFlow,
                strip.point,
              );
        v = vec3Sub(v, swirl);
      }
    }
    let f = stripForce(strip, v, rho, deflections, slatOpening(airframe, strip, v), flow);
    if (strip.kind === 'wing' && jetShare < 1 && v !== outside) {
      const free = stripForce(
        strip,
        outside,
        rho,
        deflections,
        slatOpening(airframe, strip, outside),
        flow,
      );
      const added = vec3Dot(vec3Sub(f, free), strip.normal);
      f = vec3Sub(f, vec3Scale(strip.normal, (1 - jetShare) * added));
    }
    // in supersonic flow the lift acts farther aft than the quarter chord
    const aft = flow === undefined ? 0 : centreShift(mach) * strip.chordM;
    const at = aft === 0 ? strip.point : vec3Add(strip.point, vec3Scale(strip.chordDir, -aft));
    add(strip.kind, f, at, part);
    addTorque(strip.kind, stripMoment(strip, v, rho, deflections), part);
    if (strip.kind === 'wing') {
      wingLift += vec3Dot(f, liftDir);
    }
  });

  airframe.bodies.forEach((body, bodyIndex) => {
    const v = vec3Add(m.velocityBody, vec3Cross(m.omegaBody, body.point));
    const f = bodyForce(body, v, rho);
    add(
      'body',
      body.gearTag ? vec3Scale(f, gear.extension) : f,
      body.point,
      model?.bodyPart[bodyIndex] ?? 0,
    );
  });

  for (const body of airframe.slenderBodies) {
    const v = vec3Add(m.velocityBody, vec3Cross(m.omegaBody, body.point));
    add('body', slenderBodyForce(body, v, rho), body.point);
  }
  for (const brake of airframe.airbrakes) {
    // a plate across the flow, its frontal area growing with sin δ, its normal force too (assumed)
    const open = Math.sin(deflections.get(brake.control) ?? 0) ** 2;
    if (open > 0) {
      const v = vec3Add(m.velocityBody, vec3Cross(m.omegaBody, brake.point));
      const q = 0.5 * rho * vec3Length(v) * AIRBRAKE_CD * brake.areaM2 * open;
      add('body', vec3Scale(v, -q), brake.point);
    }
  }
  if (compressible !== undefined) {
    const cdA =
      waveDragArea(
        mach,
        compressible,
        airframe.fsim.dimensions.wingAreaGrossM2 ?? airframe.fsim.dimensions.wingAreaM2,
      ) * airframe.data.calibration.cd0;
    add('body', vec3Scale(m.velocityBody, -0.5 * rho * m.speed * cdA), VEC3_ZERO);
  }

  const ctx = subsystemContext(s, m, k, air, outputs);
  let rotor: Vec3 = VEC3_ZERO;
  for (const sub of subsystemsOf(airframe)) {
    const state = s.subsystems[sub.id];
    if (state === undefined || brokenEngine(sub.id)) {
      continue;
    }
    const part = enginePartOf(sub.id);
    for (const load of sub.loads?.(state, ctx) ?? []) {
      add(sub.id, load.force, load.point, part);
      if (load.torque) {
        addTorque(sub.id, load.torque, part);
      }
    }
    if (sub.rotorMomentumBody) {
      rotor = vec3Add(rotor, sub.rotorMomentumBody(state));
    }
  }

  // obstacles within the aircraft's reach (damage model spec §9)
  const reach = partsReach(airframe);
  const nearby =
    reach === 0
      ? []
      : obstacles.near(
          vec3Sub(k.position, { x: reach, y: reach, z: reach }),
          vec3Add(k.position, { x: reach, y: reach, z: reach }),
        );
  // tree crowns: foliage drag on each strip inside one (assumed: Cd 0.5 per metre of foliage, over
  // a path through the crown of its diameter)
  for (const crown of nearby) {
    if (crown.kind !== 'crown') {
      continue;
    }
    airframe.strips.forEach((strip, i) => {
      const arm = bodyToWorld(k.rotation, strip.point);
      const d = vec3Sub(vec3Add(k.position, arm), crown.center);
      const r = crown.radii;
      if ((d.x / r.x) ** 2 + (d.y / r.y) ** 2 + (d.z / r.z) ** 2 > 1) {
        return;
      }
      const vBody = worldToBody(k.rotation, vec3Add(k.velocity, vec3Cross(k.angularVelocity, arm)));
      const speed = vec3Length(vBody);
      const drag = 0.5 * rho * speed * FOLIAGE_CD_PER_M * 2 * Math.max(r.x, r.z) * strip.areaM2;
      add('foliage', vec3Scale(vBody, -drag), strip.point, model?.stripPart[i] ?? 0);
    });
  }

  let forceWorld = bodyToWorld(k.rotation, force);
  let torqueWorld = bodyToWorld(k.rotation, torque);

  const contacts: Contact[] = [];
  const compression = airframe.legs.map(() => 0);
  if (gear.mode === 'down_locked') {
    for (const leg of airframe.legs) {
      if (leg.broken === true) {
        continue;
      }
      const arm = bodyToWorld(k.rotation, leg.contact);
      const pos = vec3Add(k.position, arm);
      const vel = vec3Add(k.velocity, vec3Cross(k.angularVelocity, arm));
      const steer = leg.steering ? (outputs.steerRad ?? s.cockpit.pedals * MAX_STEER_RAD) : 0;
      const r = gearLegForce(leg, pos, k.rotation, vel, ground, s.cockpit.brakes, steer);
      if (r.compressionM > 0) {
        const legTorque = vec3Cross(arm, r.forceWorld);
        forceWorld = vec3Add(forceWorld, r.forceWorld);
        torqueWorld = vec3Add(torqueWorld, legTorque);
        credit(
          'gear',
          worldToBody(k.rotation, r.forceWorld),
          worldToBody(k.rotation, legTorque),
          model?.legPart[leg.index] ?? 0,
        );
        compression[leg.index] = r.compressionM;
        contacts.push({
          kind: 'gear',
          index: leg.index,
          normalSpeedMs: r.normalSpeedMs,
          overload: r.normalForceN / leg.ultimateLoadN,
        });
      }
    }
  }

  // hull points: only from a valid colliders file (spec §6.9: the current exports are not), and
  // the parts against rigid obstacles (damage model spec §9). Solved last, against the step's
  // velocities under every other load, so the contact sees them all.
  // until the contacts: the structure takes the same loads as the body
  let structuralForceWorld = forceWorld;
  let structuralTorqueWorld = torqueWorld;
  const dt = step.dtS;
  const rigidNearby = nearby.some((o) => o.kind !== 'crown');
  const hullStep =
    airframe.hullValid || rigidNearby
      ? {
          dtS: dt,
          massKg,
          inertiaBody: airframe.inertiaBody,
          velocity: vec3Add(
            k.velocity,
            vec3Scale(vec3Add(step.gravity, vec3Scale(forceWorld, 1 / massKg)), dt),
          ),
          angularVelocity: vec3Add(
            k.angularVelocity,
            vec3Scale(
              angularAccelerationWorld(
                airframe.inertiaBody,
                k.rotation,
                torqueWorld,
                k.angularVelocity,
                bodyToWorld(k.rotation, rotor),
              ),
              dt,
            ),
          ),
        }
      : undefined;
  const gearDown = gear.mode === 'down_locked';
  const hullPoints =
    gearDown || airframe.hullGearUp === undefined
      ? { points: airframe.hull, part: model?.hullPart }
      : airframe.hullGearUp;
  const points =
    hullStep === undefined
      ? []
      : [
          ...(airframe.hullValid
            ? groundContactPoints(
                hullPoints.points,
                k,
                ground,
                gearDown ? hullSkipSet(airframe) : new Set(),
                hullStep,
                (i) => hullPoints.part?.[i] ?? 0,
              )
            : []),
          ...(rigidNearby ? obstacleContactPoints(airframe, k, nearby, dt) : []),
        ];
  if (hullStep !== undefined && points.length > 0) {
    const hull = solveContacts(points, k, hullStep);
    points.forEach((p, i) => {
      const fs = hull.structuralForces[i] ?? VEC3_ZERO;
      structuralForceWorld = vec3Add(structuralForceWorld, fs);
      structuralTorqueWorld = vec3Add(structuralTorqueWorld, vec3Cross(p.arm, fs));
    });
    forceWorld = vec3Add(forceWorld, hull.forceWorld);
    torqueWorld = vec3Add(torqueWorld, hull.torqueWorld);
    const struck = new Set<number>();
    points.forEach((p, i) => {
      const f = hull.pointForces[i] ?? VEC3_ZERO;
      if (f.x !== 0 || f.y !== 0 || f.z !== 0) {
        // the body takes the contact within the step; the part's structure over its crush
        const fs = hull.structuralForces[i] ?? f;
        credit(
          p.kind === 'obstacle' ? 'obstacle' : 'hull',
          worldToBody(k.rotation, f),
          worldToBody(k.rotation, vec3Cross(p.arm, f)),
          p.tag,
          worldToBody(k.rotation, fs),
          worldToBody(k.rotation, vec3Cross(p.arm, fs)),
        );
        const strike = propStrike(airframe, p.tag, worldToBody(k.rotation, p.arm), outputs, dt);
        if (
          strike !== undefined &&
          partF !== undefined &&
          partT !== undefined &&
          !struck.has(p.tag)
        ) {
          // a load on the blade only (damage model spec §2): the propeller breaks at once, so its
          // reaction on the shaft and airframe is left out
          struck.add(p.tag);
          strikes.set(p.tag, { forceBodyN: strike.force, torqueBodyNm: strike.torque });
        }
      }
    });
    contacts.push(...hull.contacts);
  }

  const v = m.velocityBody;
  const flightOutputs: FlightOutputs = {
    iasMs: m.speed * Math.sqrt(rho / SEA_LEVEL_DENSITY),
    tasMs: m.speed,
    altitudeM: k.position.y,
    heightAboveGroundM: k.position.y - ground(k.position.x, k.position.z).heightM,
    verticalSpeedMs: k.velocity.y,
    alphaRad: m.speed < 1e-6 ? 0 : Math.atan2(-v.y, -v.z),
    betaRad: m.speed < 1e-6 ? 0 : Math.asin(Math.max(-1, Math.min(1, v.x / m.speed))),
    mach,
    rpm: airframe.engines.map((e) => outputs[`rpm:${e.index + 1}`] ?? 0),
    shaftAngleRad: airframe.engines.map((e) => outputs[`shaftAngle:${e.index + 1}`] ?? 0),
    deflectionsRad: Object.fromEntries(deflections),
    afterburner: airframe.engines.map((e) => outputs[`afterburner:${e.index + 1}`] ?? 0),
    nozzle: airframe.engines.map((e) => outputs[`nozzle:${e.index + 1}`] ?? 0),
    steerRad: outputs.steerRad ?? 0,
    loadFactor: worldToBody(k.rotation, forceWorld).y / (massKg * G0),
    gearExtension: gear.extension,
    gearCompressionM: compression,
    loads: [...sources].map(([id, c]) => ({ id, forceBodyN: c.force, torqueBodyNm: c.torque })),
  };

  // referred to at least DOWNWASH_MIN_SPEED_MS: near a standstill the propwash alone lifts the wing
  // and L/(q·S) would grow without bound
  const qRef = 0.5 * rho * Math.max(m.speed, DOWNWASH_MIN_SPEED_MS) ** 2;
  const wingArea = airframe.downwash?.wingAreaM2 ?? airframe.fsim.dimensions.wingAreaM2;
  return {
    forceWorld,
    torqueWorld,
    structuralForceWorld,
    structuralTorqueWorld,
    rotorMomentumWorld: bodyToWorld(k.rotation, rotor),
    contacts,
    outputs: flightOutputs,
    wingLiftCoefficient: wingLift / (qRef * wingArea),
    ...(partF === undefined || partT === undefined
      ? {}
      : {
          partLoads: partF.map((f, i) => {
            const rootOnly = strikes.get(i);
            return {
              forceBodyN: f,
              torqueBodyNm: partT[i] ?? VEC3_ZERO,
              ...(rootOnly === undefined ? {} : { rootOnly }),
            };
          }),
        }),
  };
}

/** Layers 1–3 and element memory, one step. Pure. */
export function advance(
  airframe: Airframe,
  s: AircraftStateData,
  commands: PilotCommands,
  k: Kinematics,
  loads: Loads,
  air: Air,
  dt: number,
): AircraftStateData {
  const cockpit = updateCockpit(s.cockpit, commands, airframe, dt);
  const m = bodyMotion(k);
  const outputs: Record<string, number> = {};
  const subsystems: Record<string, unknown> = {};
  const withCockpit = { ...s, cockpit };
  const motion: MeasuredMotion = {
    specificForceBody: worldToBody(
      k.rotation,
      vec3Scale(loads.forceWorld, 1 / currentMassKg(airframe, s)),
    ),
    upBody: worldToBody(k.rotation, { x: 0, y: 1, z: 0 }),
    onGround: loads.contacts.some((c) => c.kind === 'gear'),
  };
  for (const sub of subsystemsOf(airframe)) {
    const before = s.subsystems[sub.id] ?? sub.init(airframe);
    const after = sub.update(
      before,
      subsystemContext(withCockpit, m, k, air, { ...outputs }, motion),
      dt,
    );
    subsystems[sub.id] = after;
    if (sub.outputs) {
      Object.assign(outputs, sub.outputs(after));
    }
  }
  let downwashRad = s.aero.downwashRad;
  const link = airframe.downwash;
  if (link !== undefined) {
    const target = (link.factor * 2 * loads.wingLiftCoefficient) / (Math.PI * link.wingAspectRatio);
    const lag = link.tailArmM / Math.max(m.speed, 1);
    downwashRad += (target - downwashRad) * Math.min(1, dt / lag);
  }
  return {
    commands,
    cockpit,
    subsystems,
    aero: { downwashRad },
    status: s.status,
    outputs: loads.outputs,
    damage: s.damage,
  };
}

/**
 * Start state: on the ground with engines off, gear down and brakes on; or in the air with engines
 * running at rated rpm and retractable gear up (the trim solver then sets speed, attitude, throttle).
 */
export function initialState(airframe: Airframe, start: 'air' | 'ground'): AircraftStateData {
  const subsystems: Record<string, unknown> = {};
  for (const sub of subsystemsOf(airframe)) {
    subsystems[sub.id] = sub.init(airframe);
  }
  if (start === 'air') {
    for (const e of airframe.engines) {
      const id = `engine_${e.index + 1}`;
      const engine = subsystems[id] as
        | { mode: string; shaftRadS: number; speed?: number }
        | undefined;
      if (engine !== undefined) {
        subsystems[id] = {
          ...engine,
          mode: 'running',
          shaftRadS: (e.data.rpmRated * 2 * Math.PI) / 60,
          ...(isTurbofan(e.data) ? { speed: 1 } : {}),
        };
      }
    }
    if (airframe.fsim.gear.retractable) {
      subsystems.gear = GEAR_UP;
    }
  }
  return {
    commands: NO_COMMANDS,
    cockpit: initialCockpit(airframe, start),
    subsystems,
    aero: { downwashRad: 0 },
    status: { mode: start === 'air' ? 'flying' : 'on_ground' },
    outputs: EMPTY_OUTPUTS,
    damage: NO_DAMAGE,
  };
}
