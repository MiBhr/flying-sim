// Airframe–ground contact (spec §6.9): every `COL_Hull` point at or near the ground is a contact
// solved at velocity level, as rigid-body engines do (sequential impulses, e.g. Bullet): the
// normal impulse stops the point going into the ground and never pulls, friction is held within
// the Coulomb cone (μ = 0.5), and each point uses its own effective mass, so a wingtip or the
// nose, which the aircraft turns about its centre of mass, is as stable as a wheel at 60 Hz.
// Nose-overs, wingtip strikes, tail scrapes and belly landings need no special cases.
//
// A spring-damper per point, which this replaces, matched Bullet only at 480 Hz: at 60 Hz the
// points far from the centre of mass (effective mass ~36 kg at a D.VII wingtip, against the third
// of the mass the spring was sized for) made it diverge and fling the aircraft into the air.

import { type Vec3, vec3Add } from '@usf/core';
import type { Airframe } from '../airframe.js';
import type { GroundFn } from '../ground.js';
import {
  bodyToWorld,
  type Mat3,
  mat3FromQuat,
  mat3Inverse,
  mat3Mul,
  mat3MulVec3,
  mat3Transpose,
  vec3Cross,
  vec3Dot,
  vec3Length,
  vec3Normalize,
  vec3Scale,
  vec3Sub,
} from '../math.js';
import type { Contact, Kinematics } from '../model.js';

const FRICTION_MU = 0.5;
const ITERATIONS = 20;
/** Share of the penetration removed per step (Baumgarte), beyond the allowed slop. */
const BAUMGARTE = 0.2;
const SLOP_M = 0.005;
/** Points this close above the ground take part (speculative contact), besides the reach of the step. */
const SPECULATIVE_M = 0.01;
/**
 * How far the structure gives way while it stops an approach (damage model, final review C1):
 * the rigid contact stops it within a step, the airframe over its skin, ribs and frames
 * (assumed: 10 cm for wood, fabric and light-alloy structures).
 */
const CRUSH_M = 0.1;

/** One step of the rigid body, for the contact solver. */
export interface HullStep {
  readonly dtS: number;
  readonly massKg: number;
  readonly inertiaBody: Mat3;
  /** World velocities at the end of the step under every load but the hull contact (gravity included). */
  readonly velocity: Vec3;
  readonly angularVelocity: Vec3;
}

const skipCache = new WeakMap<Airframe, ReadonlySet<number>>();

/** Hull points within a wheel radius of a gear contact point (skipped while the gear is down). */
export function hullSkipSet(airframe: Airframe): ReadonlySet<number> {
  let set = skipCache.get(airframe);
  if (set === undefined) {
    const s = new Set<number>();
    airframe.hull.forEach((p, i) => {
      for (const leg of airframe.legs) {
        if (leg.broken === true) {
          continue;
        }
        const reach = Math.max(leg.fsim.radiusM, 0.1);
        if (vec3Length(vec3Sub(p, leg.contact)) <= reach) {
          s.add(i);
        }
      }
    });
    set = s;
    skipCache.set(airframe, set);
  }
  return set;
}

/** A contact point of the step: a hull point near the ground, or a part touching an obstacle. */
export interface ContactPoint {
  /** From the centre of mass to the point, world frame. */
  readonly arm: Vec3;
  /** Unit normal out of the ground or obstacle, world frame. */
  readonly normal: Vec3;
  /** Penetration, m; negative: the gap the point may still close this step (speculative). */
  readonly depth: number;
  /** Owner (the part index), or -1. */
  readonly tag: number;
  readonly kind: 'hull' | 'obstacle';
  /** Hull point index, or the obstacle contact's own index. */
  readonly index: number;
}

interface Point {
  readonly src: ContactPoint;
  readonly arm: Vec3;
  readonly n: Vec3;
  readonly t1: Vec3;
  readonly t2: Vec3;
  readonly kn: number;
  readonly kt1: number;
  readonly kt2: number;
  /** Normal velocity the contact allows: away from the ground out of a penetration, or up to the gap. */
  readonly target: number;
  readonly approachMs: number;
  jn: number;
  jt1: number;
  jt2: number;
}

function tangent(n: Vec3): Vec3 {
  const a = Math.abs(n.x) < 0.9 ? { x: 1, y: 0, z: 0 } : { x: 0, y: 0, z: 1 };
  return vec3Normalize(vec3Cross(n, a));
}

function inverseInertiaWorld(k: Kinematics, step: HullStep): Mat3 {
  const r = mat3FromQuat(k.rotation);
  return mat3Mul(mat3Mul(r, mat3Inverse(step.inertiaBody)), mat3Transpose(r));
}

/**
 * The hull points at or near the ground (within the speculative reach of the step), skipping
 * `skip`; `tag` names each point's owner.
 */
export function groundContactPoints(
  points: readonly Vec3[],
  k: Kinematics,
  ground: GroundFn,
  skip: ReadonlySet<number>,
  step: HullStep,
  tag: (index: number) => number = () => -1,
): ContactPoint[] {
  const out: ContactPoint[] = [];
  points.forEach((p, index) => {
    if (skip.has(index)) {
      return;
    }
    const arm = bodyToWorld(k.rotation, p);
    const pos = vec3Add(k.position, arm);
    const g = ground(pos.x, pos.z);
    const n = g.normal;
    const depth = (g.heightM - pos.y) * n.y;
    const v = vec3Add(step.velocity, vec3Cross(step.angularVelocity, arm));
    const reach = SPECULATIVE_M + Math.max(0, -vec3Dot(v, n)) * step.dtS;
    if (depth <= -reach) {
      return;
    }
    out.push({ arm, normal: n, depth, tag: tag(index), kind: 'hull', index });
  });
  return out;
}

/**
 * Solves the contact points of the step together (sequential impulses) and hands the impulses
 * over as the force and torque that apply them in `dtS`; `pointForces` is each point's share,
 * world frame, in the order of `points`. `structuralForces` is the load the point puts on the
 * structure: the share of its impulse that stops its approach acts while the structure gives way
 * by `CRUSH_M` (time 2·CRUSH_M / approach speed, at least the step), the rest (the support
 * against the other loads) over the step.
 */
export function solveContacts(
  points: readonly ContactPoint[],
  k: Kinematics,
  step: HullStep,
): {
  forceWorld: Vec3;
  torqueWorld: Vec3;
  contacts: readonly Contact[];
  pointForces: readonly Vec3[];
  structuralForces: readonly Vec3[];
} {
  const invI = inverseInertiaWorld(k, step);
  const invM = 1 / step.massKg;
  const dt = step.dtS;
  const effective = (arm: Vec3, d: Vec3) => {
    const w = mat3MulVec3(invI, vec3Cross(arm, d));
    return 1 / (invM + vec3Dot(d, vec3Cross(w, arm)));
  };

  let v = step.velocity;
  let w = step.angularVelocity;
  const pointVelocity = (arm: Vec3) => vec3Add(v, vec3Cross(w, arm));

  const active: Point[] = points.map((src) => {
    const { arm, normal: n, depth } = src;
    const t1 = tangent(n);
    const t2 = vec3Cross(n, t1);
    const now = vec3Add(k.velocity, vec3Cross(k.angularVelocity, arm));
    return {
      src,
      arm,
      n,
      t1,
      t2,
      kn: effective(arm, n),
      kt1: effective(arm, t1),
      kt2: effective(arm, t2),
      target: depth > 0 ? (BAUMGARTE * Math.max(0, depth - SLOP_M)) / dt : depth / dt,
      approachMs: vec3Dot(now, n),
      jn: 0,
      jt1: 0,
      jt2: 0,
    };
  });
  let impulse: Vec3 = { x: 0, y: 0, z: 0 };
  let angular: Vec3 = { x: 0, y: 0, z: 0 };
  const apply = (arm: Vec3, p: Vec3) => {
    v = vec3Add(v, vec3Scale(p, invM));
    w = vec3Add(w, mat3MulVec3(invI, vec3Cross(arm, p)));
    impulse = vec3Add(impulse, p);
    angular = vec3Add(angular, vec3Cross(arm, p));
  };

  for (let it = 0; it < ITERATIONS && active.length > 0; it++) {
    for (const c of active) {
      // normal: push, never pull
      const vn = vec3Dot(pointVelocity(c.arm), c.n);
      const jn = Math.max(0, c.jn + (c.target - vn) * c.kn);
      const dn = jn - c.jn;
      c.jn = jn;
      if (dn !== 0) {
        apply(c.arm, vec3Scale(c.n, dn));
      }
      // friction: stop the sliding, within the cone μ·jn
      const vp = pointVelocity(c.arm);
      let a1 = c.jt1 - vec3Dot(vp, c.t1) * c.kt1;
      let a2 = c.jt2 - vec3Dot(vp, c.t2) * c.kt2;
      const limit = FRICTION_MU * c.jn;
      const mag = Math.hypot(a1, a2);
      if (mag > limit) {
        a1 *= limit / mag;
        a2 *= limit / mag;
      }
      const d1 = a1 - c.jt1;
      const d2 = a2 - c.jt2;
      c.jt1 = a1;
      c.jt2 = a2;
      if (d1 !== 0 || d2 !== 0) {
        apply(c.arm, vec3Add(vec3Scale(c.t1, d1), vec3Scale(c.t2, d2)));
      }
    }
  }

  const contacts: Contact[] = active
    .filter((c) => c.jn > 0)
    .map((c): Contact => ({ kind: c.src.kind, index: c.src.index, normalSpeedMs: c.approachMs }));
  const pointForces = active.map((c) =>
    vec3Scale(
      vec3Add(vec3Scale(c.n, c.jn), vec3Add(vec3Scale(c.t1, c.jt1), vec3Scale(c.t2, c.jt2))),
      1 / dt,
    ),
  );
  const structuralForces = active.map((c, i) => {
    const f = pointForces[i] ?? { x: 0, y: 0, z: 0 };
    if (c.jn <= 0) {
      return f;
    }
    const approach = Math.max(0, -c.approachMs);
    const stop = Math.min(c.jn, c.kn * approach);
    const durationS = approach > 0 ? Math.max(dt, (2 * CRUSH_M) / approach) : dt;
    return vec3Scale(f, (c.jn - stop + (stop * dt) / durationS) / c.jn);
  });
  return {
    forceWorld: vec3Scale(impulse, 1 / dt),
    torqueWorld: vec3Scale(angular, 1 / dt),
    contacts,
    pointForces,
    structuralForces,
  };
}

/** The ground contact of the hull points (spec §6.9): `groundContactPoints` solved by `solveContacts`. */
export function hullContactForce(
  points: readonly Vec3[],
  k: Kinematics,
  ground: GroundFn,
  skip: ReadonlySet<number>,
  step: HullStep,
): { forceWorld: Vec3; torqueWorld: Vec3; contacts: readonly Contact[] } {
  return solveContacts(groundContactPoints(points, k, ground, skip, step), k, step);
}
