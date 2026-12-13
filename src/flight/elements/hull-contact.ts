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

interface Point {
  readonly index: number;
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

/** The contact impulses of the step, handed over as the force and torque that apply them in `dtS`. */
export function hullContactForce(
  points: readonly Vec3[],
  k: Kinematics,
  ground: GroundFn,
  skip: ReadonlySet<number>,
  step: HullStep,
): { forceWorld: Vec3; torqueWorld: Vec3; contacts: readonly Contact[] } {
  const r = mat3FromQuat(k.rotation);
  const invI = mat3Mul(mat3Mul(r, mat3Inverse(step.inertiaBody)), mat3Transpose(r));
  const invM = 1 / step.massKg;
  const dt = step.dtS;
  const effective = (arm: Vec3, d: Vec3) => {
    const w = mat3MulVec3(invI, vec3Cross(arm, d));
    return 1 / (invM + vec3Dot(d, vec3Cross(w, arm)));
  };

  let v = step.velocity;
  let w = step.angularVelocity;
  const pointVelocity = (arm: Vec3) => vec3Add(v, vec3Cross(w, arm));

  const active: Point[] = [];
  points.forEach((p, index) => {
    if (skip.has(index)) {
      return;
    }
    const arm = bodyToWorld(k.rotation, p);
    const pos = vec3Add(k.position, arm);
    const g = ground(pos.x, pos.z);
    const n = g.normal;
    const depth = (g.heightM - pos.y) * n.y;
    const reach = SPECULATIVE_M + Math.max(0, -vec3Dot(pointVelocity(arm), n)) * dt;
    if (depth <= -reach) {
      return;
    }
    const t1 = tangent(n);
    const t2 = vec3Cross(n, t1);
    const now = vec3Add(k.velocity, vec3Cross(k.angularVelocity, arm));
    active.push({
      index,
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
    });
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
    .map((c): Contact => ({ kind: 'hull', index: c.index, normalSpeedMs: c.approachMs }));
  return {
    forceWorld: vec3Scale(impulse, 1 / dt),
    torqueWorld: vec3Scale(angular, 1 / dt),
    contacts,
  };
}
