// Airframe–ground contact (spec §6.9): every `COL_Hull` point below the ground gets a stiff
// spring-damper along the ground normal plus sliding friction. Nose-overs, wingtip strikes,
// tail scrapes and belly landings need no special cases.

import { VEC3_ZERO, type Vec3, vec3Add } from '@usf/core';
import type { Airframe } from '../airframe.js';
import type { GroundFn } from '../ground.js';
import { bodyToWorld, vec3Cross, vec3Dot, vec3Length, vec3Sub } from '../math.js';
import type { Contact, Kinematics } from '../model.js';

const SLIDING_MU = 0.5;
const STICTION_SPEED_MS = 0.05;
const G0 = 9.80665;
/** The full weight on three points sinks this far. */
const SINK_ON_THREE_POINTS_M = 0.03;
const DAMPING_RATIO = 0.6;

/** Spring stiffness per hull point, N/m. */
export function hullStiffness(massKg: number): number {
  return (massKg * G0) / (3 * SINK_ON_THREE_POINTS_M);
}

/** Damping per hull point, N·s/m: ratio 0.6 for a third of the mass on one point. */
export function hullDamping(massKg: number): number {
  return 2 * DAMPING_RATIO * Math.sqrt((hullStiffness(massKg) * massKg) / 3);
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

export function hullContactForce(
  points: readonly Vec3[],
  k: Kinematics,
  ground: GroundFn,
  skip: ReadonlySet<number>,
  stiffness: number,
  damping: number,
): { forceWorld: Vec3; torqueWorld: Vec3; contacts: readonly Contact[] } {
  let force: Vec3 = VEC3_ZERO;
  let torque: Vec3 = VEC3_ZERO;
  const contacts: Contact[] = [];
  points.forEach((p, index) => {
    if (skip.has(index)) {
      return;
    }
    const arm = bodyToWorld(k.rotation, p);
    const pos = vec3Add(k.position, arm);
    const g = ground(pos.x, pos.z);
    const n = g.normal;
    const depth = (g.heightM - pos.y) * n.y;
    if (depth <= 0) {
      return;
    }
    const vel = vec3Add(k.velocity, vec3Cross(k.angularVelocity, arm));
    const vn = vec3Dot(vel, n);
    const normal = Math.max(0, stiffness * depth - damping * vn);
    const vt = { x: vel.x - vn * n.x, y: vel.y - vn * n.y, z: vel.z - vn * n.z };
    const speed = vec3Length(vt);
    const kf =
      speed > 0 ? (-SLIDING_MU * normal * Math.min(1, speed / STICTION_SPEED_MS)) / speed : 0;
    const f = {
      x: normal * n.x + kf * vt.x,
      y: normal * n.y + kf * vt.y,
      z: normal * n.z + kf * vt.z,
    };
    force = vec3Add(force, f);
    torque = vec3Add(torque, vec3Cross(arm, f));
    contacts.push({ kind: 'hull', index, normalSpeedMs: vn });
  });
  return { forceWorld: force, torqueWorld: torque, contacts };
}
