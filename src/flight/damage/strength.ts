// Part strength (damage model spec §2–§3). The load at a part's attachment follows from Newton's
// law for the part and everything that hangs on it (its subtree): what the attachment must supply
// to give that subtree the step's acceleration against its external loads. A part's ultimate load
// is 1.5 × the largest such load in its design conditions:
//   manoeuvre  level trim, every load × n_limit;
//   control    full aileron, elevator or rudder at the manoeuvring speed V_A = V_stall·√n_limit;
//   inertia    the subtree's weight × n_limit along each body axis;
//   landing    the gear legs at their limit load (ultimate / 1.5), together and one at a time,
//              vertical and with a quarter of it as drag or side load;
//   propeller  a blade's bending at full static thrust and torque (assumed: momentum theory).

import { type Vec3, vec3Add } from '@usf/core';
import { isTurbofan } from '../aircraft-data.js';
import type { Airframe } from '../airframe.js';
import { isa } from '../atmosphere.js';
import { flatGround } from '../ground.js';
import { angularAccelerationWorld } from '../inertia.js';
import {
  mat3Inverse,
  mat3MulVec3,
  vec3Cross,
  vec3Length,
  vec3Scale,
  vec3Sub,
  worldToBody,
} from '../math.js';
import { computeLoads, type Kinematics, type Loads, type PartLoad } from '../model.js';
import type { AircraftStateData } from '../state.js';
import { solveLevelFlight, stateFromTrim } from '../trim.js';
import type { PartModel } from './parts.js';

const G0 = 9.80665;
const ULTIMATE_FACTOR = 1.5;
const DESIGN_ALTITUDE_M = 1000;
const SEA_LEVEL_DENSITY = 1.225;
const ZERO: Vec3 = { x: 0, y: 0, z: 0 };
/** Drag and side ground loads as a share of the vertical landing load (assumed). */
const GROUND_LOAD_SHARE = 0.25;

/** The aircraft's motion in a step, body frame: specific force (a − g), angular acceleration and rate. */
export interface PartMotion {
  readonly specificForceBody: Vec3;
  readonly alphaBody: Vec3;
  readonly omegaBody: Vec3;
}

/** Load the attachment carries: force on the subtree and moment about the attachment point, body frame. */
export interface RootLoad {
  readonly forceN: Vec3;
  readonly momentNm: Vec3;
}

/** Ultimate load magnitudes at the attachment; the fuselage (root): infinite. */
export interface Strength {
  readonly forceN: number;
  readonly momentNm: number;
}

export interface DesignCondition {
  readonly name: string;
  /** Limit root loads, indexed like the parts. */
  readonly roots: readonly RootLoad[];
}

const childrenCache = new WeakMap<PartModel, readonly (readonly number[])[]>();

function childrenOf(model: PartModel): readonly (readonly number[])[] {
  let c = childrenCache.get(model);
  if (c === undefined) {
    const lists: number[][] = model.parts.map(() => []);
    model.parts.forEach((p, i) => {
      const parent = model.parts.findIndex((q) => q.id === p.parent);
      if (parent >= 0) {
        lists[parent]?.push(i);
      }
    });
    c = lists;
    childrenCache.set(model, c);
  }
  return c;
}

/**
 * Root load of every part: Newton for its subtree (broken parts left out). Indexed like the
 * parts; the root's entry is the whole aircraft's (about its own attach point, ≈ 0).
 */
export function rootLoads(
  model: PartModel,
  ext: readonly PartLoad[],
  motion: PartMotion,
): RootLoad[] {
  const { specificForceBody: fs, alphaBody: alpha, omegaBody: omega } = motion;
  // each part's own share: what must act on it beyond its external load, and its moment about the origin
  const own = model.parts.map((p, i) => {
    if (model.broken.has(p.id)) {
      return { f: ZERO, m: ZERO };
    }
    const r = p.cg;
    const acc = vec3Add(fs, vec3Add(vec3Cross(alpha, r), vec3Cross(omega, vec3Cross(omega, r))));
    const inertial = vec3Scale(acc, p.massKg);
    const e = ext[i] ?? { forceBodyN: ZERO, torqueBodyNm: ZERO };
    const spin = vec3Add(
      mat3MulVec3(p.inertiaBody, alpha),
      vec3Cross(omega, mat3MulVec3(p.inertiaBody, omega)),
    );
    return {
      f: vec3Add(inertial, vec3Scale(e.forceBodyN, -1)),
      m: vec3Add(vec3Add(vec3Cross(r, inertial), spin), vec3Scale(e.torqueBodyNm, -1)),
    };
  });
  const children = childrenOf(model);
  const sums: ({ f: Vec3; m: Vec3 } | undefined)[] = model.parts.map(() => undefined);
  const sum = (i: number): { f: Vec3; m: Vec3 } => {
    const done = sums[i];
    if (done !== undefined) {
      return done;
    }
    let acc = own[i] as { f: Vec3; m: Vec3 };
    for (const c of children[i] ?? []) {
      const s = sum(c);
      acc = { f: vec3Add(acc.f, s.f), m: vec3Add(acc.m, s.m) };
    }
    sums[i] = acc;
    return acc;
  };
  return model.parts.map((p, i) => {
    const s = sum(i);
    // a load on this root alone (a blade strike) is not carried by the parents
    const only = model.broken.has(p.id) ? undefined : ext[i]?.rootOnly;
    const f = only === undefined ? s.f : vec3Sub(s.f, only.forceBodyN);
    const m = only === undefined ? s.m : vec3Sub(s.m, only.torqueBodyNm);
    return { forceN: f, momentNm: vec3Add(m, vec3Scale(vec3Cross(p.attach, f), -1)) };
  });
}

/** The motion the step's loads give the aircraft. */
export function motionOf(
  airframe: Airframe,
  k: Kinematics,
  loads: Loads,
  massKg = airframe.massKg,
): PartMotion {
  const alphaWorld = angularAccelerationWorld(
    airframe.inertiaBody,
    k.rotation,
    loads.structuralTorqueWorld,
    k.angularVelocity,
    loads.rotorMomentumWorld,
  );
  return {
    specificForceBody: worldToBody(k.rotation, vec3Scale(loads.structuralForceWorld, 1 / massKg)),
    alphaBody: worldToBody(k.rotation, alphaWorld),
    omegaBody: worldToBody(k.rotation, k.angularVelocity),
  };
}

/**
 * Clean stall speed at sea level from the wing strips' section CLmax, m/s (assumed: the whole wing
 * at its section maximum; the trim solver's stall search is far too slow to run at load).
 */
export function stallSpeedEstimate(airframe: Airframe): number {
  let lift = 0;
  for (const s of airframe.strips) {
    if (s.kind === 'wing') {
      lift += s.areaM2 * s.airfoil.clMax;
    }
  }
  return Math.sqrt((2 * airframe.massKg * G0) / (SEA_LEVEL_DENSITY * Math.max(lift, 1e-6)));
}

function scaleRoots(roots: readonly RootLoad[], k: number): RootLoad[] {
  return roots.map((r) => ({ forceN: vec3Scale(r.forceN, k), momentNm: vec3Scale(r.momentNm, k) }));
}

const NO_STEP = { dtS: 1 / 60, gravity: { x: 0, y: -G0, z: 0 } };
const GROUND = flatGround(0);

function loadsAt(airframe: Airframe, k: Kinematics, s: AircraftStateData) {
  const loads = computeLoads(airframe, k, s, isa(DESIGN_ALTITUDE_M), GROUND, NO_STEP);
  return { loads, motion: motionOf(airframe, k, loads) };
}

function withDeflection(
  airframe: Airframe,
  s: AircraftStateData,
  kind: 'aileron' | 'elevator' | 'rudder' | 'flaperon',
  stick: number,
): AircraftStateData {
  const id = `linkage_${kind}`;
  const deflectionsRad: Record<string, number> = {};
  for (const c of airframe.controls.filter((c) => c.kind === kind)) {
    const command = Math.max(-1, Math.min(1, -stick * c.commandSign));
    deflectionsRad[c.node] = command >= 0 ? command * c.maxRad : -command * c.minRad;
  }
  const before = (s.subsystems[id] as { deflectionsRad: Record<string, number> } | undefined)
    ?.deflectionsRad;
  return {
    ...s,
    subsystems: { ...s.subsystems, [id]: { deflectionsRad: { ...before, ...deflectionsRad } } },
  };
}

const conditionCache = new WeakMap<Airframe, readonly DesignCondition[]>();

/** The design conditions of spec §2 at limit load (memoised per airframe). */
export function designConditions(airframe: Airframe): readonly DesignCondition[] {
  const cached = conditionCache.get(airframe);
  if (cached !== undefined) {
    return cached;
  }
  const model = airframe.parts;
  const n = airframe.data.structure?.limitLoadFactor;
  if (model === undefined || n === undefined) {
    return [];
  }
  const none = model.parts.map(() => ({ forceBodyN: ZERO, torqueBodyNm: ZERO }));
  const out: DesignCondition[] = [];

  // manoeuvre and control, from level trim
  const gearDown = !airframe.fsim.gear.retractable;
  const trim = solveLevelFlight(airframe, {
    altitudeM: DESIGN_ALTITUDE_M,
    massKg: airframe.massKg,
    speedMs: airframe.data.cruiseKmh / 3.6,
    config: { flapsRad: 0, gearDown },
  });
  if (trim.converged) {
    const { kinematics, state } = stateFromTrim(airframe, trim, DESIGN_ALTITUDE_M);
    const level = loadsAt(airframe, kinematics, state);
    out.push({
      name: 'manoeuvre',
      roots: scaleRoots(rootLoads(model, level.loads.partLoads ?? none, level.motion), n),
    });
    const va = stallSpeedEstimate(airframe) * Math.sqrt(n);
    const speed = vec3Length(kinematics.velocity);
    const fast: Kinematics = {
      ...kinematics,
      velocity: vec3Scale(kinematics.velocity, va / speed),
    };
    for (const kind of ['aileron', 'elevator', 'rudder', 'flaperon'] as const) {
      if (!airframe.controls.some((c) => c.kind === kind)) {
        continue;
      }
      for (const stick of [-1, 1]) {
        const c = loadsAt(airframe, fast, withDeflection(airframe, state, kind, stick));
        out.push({
          name: `control_${kind}_${stick > 0 ? 'pos' : 'neg'}`,
          roots: rootLoads(model, c.loads.partLoads ?? none, c.motion),
        });
      }
    }
  }

  // inertia: the subtree's weight × n along each body axis
  for (const axis of ['x', 'y', 'z'] as const) {
    out.push({
      name: `inertia_${axis}`,
      roots: rootLoads(model, none, {
        specificForceBody: { ...ZERO, [axis]: n * G0 },
        alphaBody: ZERO,
        omegaBody: ZERO,
      }),
    });
  }

  // landing: the legs at their limit load, along body up, together (mains) and one at a time
  const invI = mat3Inverse(airframe.inertiaBody);
  const landing = (legs: readonly number[], drag = 0, side = 0): RootLoad[] => {
    const ext = model.parts.map(() => ({ forceBodyN: ZERO, torqueBodyNm: ZERO }));
    let total = ZERO;
    let torque = ZERO;
    for (const li of legs) {
      const leg = airframe.legs[li];
      const pi = model.legPart[li];
      if (leg === undefined || pi === undefined) {
        continue;
      }
      const vertical = leg.ultimateLoadN / ULTIMATE_FACTOR;
      // drag aft (+z) and side load across, as shares of the vertical load
      const f = { x: side * vertical, y: vertical, z: drag * vertical };
      const t = vec3Cross(leg.contact, f);
      ext[pi] = { forceBodyN: f, torqueBodyNm: t };
      total = vec3Add(total, f);
      torque = vec3Add(torque, t);
    }
    return rootLoads(model, ext, {
      specificForceBody: vec3Scale(total, 1 / airframe.massKg),
      alphaBody: mat3MulVec3(invI, torque),
      omegaBody: ZERO,
    });
  };
  const mains = airframe.legs.filter((l) => l.isMain).map((l) => l.index);
  // with inclined reactions: wheel spin-up and braking drag, and a side load either way, each a
  // quarter of the vertical load (assumed: the usual airworthiness ground-load conditions)
  const inclined: readonly (readonly [string, number, number])[] = [
    ['', 0, 0],
    ['_drag', GROUND_LOAD_SHARE, 0],
    ['_side_r', 0, GROUND_LOAD_SHARE],
    ['_side_l', 0, -GROUND_LOAD_SHARE],
  ];
  for (const [suffix, drag, side] of inclined) {
    if (mains.length > 0) {
      out.push({ name: `landing_mains${suffix}`, roots: landing(mains, drag, side) });
    }
    for (const leg of airframe.legs) {
      out.push({
        name: `landing_leg_${leg.index}${suffix}`,
        roots: landing([leg.index], drag, side),
      });
    }
  }

  // propeller blades: full static thrust (momentum theory) and torque at rated rpm, per blade
  const propRoots: RootLoad[] = model.parts.map(() => ({ forceN: ZERO, momentNm: ZERO }));
  for (const e of airframe.engines) {
    const pi = model.parts.findIndex((p) => p.kind === 'prop' && p.engineIndex === e.index);
    if (pi < 0 || isTurbofan(e.data)) {
      continue;
    }
    const powerW = e.data.powerKw * 1000;
    const area = (Math.PI * e.diameterM * e.diameterM) / 4;
    const thrust = Math.cbrt(2 * SEA_LEVEL_DENSITY * area * powerW * powerW);
    const blades = Math.max(1, e.fsim.blades);
    const omega = (e.data.rpmRated * 2 * Math.PI) / 60;
    const bending = (thrust / blades) * 0.75 * (e.diameterM / 2);
    const torque = powerW / omega / blades;
    propRoots[pi] = {
      forceN: { x: 0, y: 0, z: thrust / blades },
      momentNm: { x: bending, y: torque, z: 0 },
    };
  }
  out.push({ name: 'propeller', roots: propRoots });

  conditionCache.set(airframe, out);
  return out;
}

const strengthCache = new WeakMap<Airframe, readonly Strength[]>();

/** Ultimate loads of every part: 1.5 × the largest design condition (spec §2); root: infinite. */
export function partStrengths(airframe: Airframe): readonly Strength[] {
  const cached = strengthCache.get(airframe);
  if (cached !== undefined) {
    return cached;
  }
  const model = airframe.parts;
  if (model === undefined) {
    return [];
  }
  const conditions = designConditions(airframe);
  const out = model.parts.map((p, i): Strength => {
    if (p.kind === 'root') {
      return { forceN: Number.POSITIVE_INFINITY, momentNm: Number.POSITIVE_INFINITY };
    }
    // a leg is checked on its force alone, as the gear was before (spec §6.9: its ultimate load)
    const legMoment = p.kind === 'leg' ? Number.POSITIVE_INFINITY : undefined;
    let f = 0;
    let m = 0;
    for (const c of conditions) {
      const r = c.roots[i];
      if (r !== undefined) {
        f = Math.max(f, vec3Length(r.forceN));
        m = Math.max(m, vec3Length(r.momentNm));
      }
    }
    return { forceN: ULTIMATE_FACTOR * f, momentNm: legMoment ?? ULTIMATE_FACTOR * m };
  });
  strengthCache.set(airframe, out);
  return out;
}
