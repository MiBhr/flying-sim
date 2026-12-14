// Contact of a part's primitive with a rigid obstacle (damage model spec §9): the points where
// they overlap, each with the normal that pushes the part out of the obstacle and the depth.

import { type Quat, quatMultiply, quatRotateVec3, type Vec3, vec3Add } from '@usf/core';
import { closestPoint, corners, type Primitive, signedDistance } from '../damage/primitive.js';
import { vec3Length, vec3Normalize, vec3Scale, vec3Sub } from '../math.js';
import type { Obstacle } from './field.js';

export interface ObstacleContact {
  /** World frame. */
  readonly point: Vec3;
  /** Unit, world frame: out of the obstacle, the way the part is pushed. */
  readonly normal: Vec3;
  /** Overlap along the normal, m (> 0). */
  readonly depth: number;
}

/** `p` (model frame) placed in the world at `pose`. */
function inWorld(p: Primitive, pose: { position: Vec3; rotation: Quat }): Primitive {
  return {
    ...p,
    center: vec3Add(pose.position, quatRotateVec3(pose.rotation, p.center)),
    rotation: quatMultiply(pose.rotation, p.rotation),
  };
}

/**
 * The face of box `b` a point inside it came in through, and how deep it is behind that face: of
 * the faces it moves inward through (velocity `relVel` relative to the box) and could have crossed
 * within `horizonS`, the one it would leave by first going back; else the nearest face (a point at
 * rest in a face, or one that has stopped). Outward normal, world frame.
 */
function entryFace(
  b: Primitive,
  point: Vec3,
  relVel: Vec3,
  horizonS: number,
): { normal: Vec3; depth: number } {
  const inv = { x: -b.rotation.x, y: -b.rotation.y, z: -b.rotation.z, w: b.rotation.w };
  const l = quatRotateVec3(inv, vec3Sub(point, b.center));
  const v = quatRotateVec3(inv, relVel);
  const faces: { axis: Vec3; depth: number; inward: number }[] = [];
  for (const [k, half] of [
    ['x', b.size.x / 2],
    ['y', b.size.y / 2],
    ['z', b.size.z / 2],
  ] as const) {
    for (const sign of [1, -1]) {
      const axis = { x: 0, y: 0, z: 0, [k]: sign };
      faces.push({ axis, depth: half - sign * l[k], inward: -sign * v[k] });
    }
  }
  const moving = faces.filter((f) => f.inward > 1e-9 && f.depth / f.inward <= horizonS);
  const face =
    moving.length > 0
      ? moving.reduce((a, c) => (c.depth / c.inward < a.depth / a.inward ? c : a))
      : faces.reduce((a, c) => (c.depth < a.depth ? c : a));
  return { normal: quatRotateVec3(b.rotation, face.axis), depth: face.depth };
}

/** The 12 edges of box `b`, world frame. */
function edges(b: Primitive): [Vec3, Vec3][] {
  const c = corners(b);
  const out: [Vec3, Vec3][] = [];
  // corners are ordered by x, then y, then z (bits 4, 2, 1): an edge joins two that differ in one
  for (let i = 0; i < 8; i++) {
    for (const bit of [1, 2, 4]) {
      const j = i | bit;
      const a = c[i];
      const d = c[j];
      if (j !== i && a !== undefined && d !== undefined) {
        out.push([a, d]);
      }
    }
  }
  return out;
}

/** The middle of the part of segment `a`–`d` inside box `b`, if any. */
function segmentInside(b: Primitive, a: Vec3, d: Vec3): Vec3 | undefined {
  const inv = { x: -b.rotation.x, y: -b.rotation.y, z: -b.rotation.z, w: b.rotation.w };
  const p = quatRotateVec3(inv, vec3Sub(a, b.center));
  const q = quatRotateVec3(inv, vec3Sub(d, b.center));
  let t0 = 0;
  let t1 = 1;
  for (const [k, half] of [
    ['x', b.size.x / 2],
    ['y', b.size.y / 2],
    ['z', b.size.z / 2],
  ] as const) {
    const dk = q[k] - p[k];
    if (Math.abs(dk) < 1e-12) {
      if (Math.abs(p[k]) >= half) {
        return undefined;
      }
      continue;
    }
    let ta = (-half - p[k]) / dk;
    let tb = (half - p[k]) / dk;
    if (ta > tb) {
      [ta, tb] = [tb, ta];
    }
    t0 = Math.max(t0, ta);
    t1 = Math.min(t1, tb);
    if (t0 >= t1) {
      return undefined;
    }
  }
  const t = (t0 + t1) / 2;
  return vec3Add(a, vec3Scale(vec3Sub(d, a), t));
}

function boxPrimitive(o: Extract<Obstacle, { kind: 'box' }>): Primitive {
  return { name: 'obstacle', shape: 'box', center: o.center, rotation: o.rotation, size: o.size };
}

/**
 * The contacts of `primitive` (model frame) at `poseWorld` with the rigid obstacle `o`, deepest
 * first; none with a crown (soft). Box against box: the corners of each inside the other and the
 * middle of each edge's stretch through the other, each pushed out through the face it came in
 * by; against a trunk: the closest points of the solid and the trunk's axis.
 */
export function collide(
  primitive: Primitive,
  poseWorld: { position: Vec3; rotation: Quat },
  o: Obstacle,
  /** Velocity of the part at a world point; none: each point is pushed out by its nearest face. */
  pointVelocity: (pointWorld: Vec3) => Vec3 = () => ({ x: 0, y: 0, z: 0 }),
  /** How long ago a point can have come in through a face, s (a few steps). */
  horizonS = Number.POSITIVE_INFINITY,
): readonly ObstacleContact[] {
  const part = inWorld(primitive, poseWorld);
  const out: ObstacleContact[] = [];
  switch (o.kind) {
    case 'crown':
      return [];
    case 'trunk': {
      const top = o.base.y + o.heightM;
      const onAxis = (q: Vec3): Vec3 => ({
        x: o.base.x,
        y: Math.min(top, Math.max(o.base.y, q.y)),
        z: o.base.z,
      });
      let a = onAxis(part.center);
      for (let i = 0; i < 4; i++) {
        a = onAxis(closestPoint(part, a));
      }
      const q = closestPoint(part, a);
      const d = signedDistance(part, a);
      if (d >= o.radiusM) {
        return [];
      }
      // from the axis to the part; with the axis inside the part, toward the part's centre
      let n = vec3Sub(q, a);
      if (vec3Length(n) < 1e-9) {
        n = { x: part.center.x - a.x, y: 0, z: part.center.z - a.z };
      }
      if (vec3Length(n) < 1e-9) {
        n = { x: 1, y: 0, z: 0 };
      }
      return [{ point: q, normal: vec3Normalize(n), depth: o.radiusM - d }];
    }
    case 'box': {
      const box = boxPrimitive(o);
      // the part's points in the building, pushed out through the face they came in by
      const intoBox = (p: Vec3) => {
        if (signedDistance(box, p) < 0) {
          const f = entryFace(box, p, pointVelocity(p), horizonS);
          out.push({ point: p, normal: f.normal, depth: f.depth });
        }
      };
      // the building's points in the part: the part is pushed back off them
      const intoPart = (p: Vec3) => {
        if (part.shape === 'box' && signedDistance(part, p) < 0) {
          const f = entryFace(part, p, vec3Scale(pointVelocity(p), -1), horizonS);
          out.push({ point: p, normal: vec3Scale(f.normal, -1), depth: f.depth });
        }
      };
      corners(part).forEach(intoBox);
      for (const c of corners(box)) {
        intoPart(c);
      }
      // edge through face: a part wider than the building, a building thinner than the part
      if (part.shape === 'box') {
        for (const [a, d] of edges(part)) {
          const m = segmentInside(box, a, d);
          if (m !== undefined) {
            intoBox(m);
          }
        }
        for (const [a, d] of edges(box)) {
          const m = segmentInside(part, a, d);
          if (m !== undefined) {
            intoPart(m);
          }
        }
      }
      return out.sort((x, y) => y.depth - x.depth);
    }
  }
}
