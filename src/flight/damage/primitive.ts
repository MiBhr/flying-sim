// Part primitives (damage model spec §1): the boxes, capsules and spheres of `<id>_colliders.glb`,
// in the model frame (origin = centre of mass). Each one is the shape of one breakable part.

import {
  type Quat,
  quatFromAxisAngle,
  quatMultiply,
  quatRotateVec3,
  type Vec3,
  vec3Add,
} from '@usf/core';
import { quatConjugate, vec3Length, vec3Sub } from '../math.js';

export type PrimitiveShape = 'box' | 'capsule' | 'sphere';

export interface Primitive {
  /** Part name: `Wing_Upper_R`, `StabH`, `Nose`, `Prop_1` … */
  readonly name: string;
  readonly shape: PrimitiveShape;
  /** Model frame, m. */
  readonly center: Vec3;
  /** Model-frame orientation of the shape's local axes. */
  readonly rotation: Quat;
  /** Full extents, local axes; capsule: x = diameter, y = length (end to end); sphere: x = diameter. */
  readonly size: Vec3;
}

const DEG = Math.PI / 180;

/** XYZ Euler angles in degrees (x applied first) to a quaternion. */
export function quatFromEulerDeg(d: Vec3): Quat {
  const qx = quatFromAxisAngle({ x: 1, y: 0, z: 0 }, d.x * DEG);
  const qy = quatFromAxisAngle({ x: 0, y: 1, z: 0 }, d.y * DEG);
  const qz = quatFromAxisAngle({ x: 0, y: 0, z: 1 }, d.z * DEG);
  return quatMultiply(qz, quatMultiply(qy, qx));
}

function toLocal(p: Primitive, point: Vec3): Vec3 {
  return quatRotateVec3(quatConjugate(p.rotation), vec3Sub(point, p.center));
}

function toModel(p: Primitive, local: Vec3): Vec3 {
  return vec3Add(p.center, quatRotateVec3(p.rotation, local));
}

const clamp = (v: number, lo: number, hi: number): number => Math.min(hi, Math.max(lo, v));

/** Capsule axis half-segment (local y) between the cap centres. */
function capsuleHalf(p: Primitive): number {
  return Math.max(0, p.size.y / 2 - p.size.x / 2);
}

/** Signed distance from `point` (model frame) to the surface; negative inside. */
export function signedDistance(p: Primitive, point: Vec3): number {
  const l = toLocal(p, point);
  switch (p.shape) {
    case 'sphere':
      return vec3Length(l) - p.size.x / 2;
    case 'capsule': {
      const h = capsuleHalf(p);
      const y = clamp(l.y, -h, h);
      return vec3Length({ x: l.x, y: l.y - y, z: l.z }) - p.size.x / 2;
    }
    case 'box': {
      const q = {
        x: Math.abs(l.x) - p.size.x / 2,
        y: Math.abs(l.y) - p.size.y / 2,
        z: Math.abs(l.z) - p.size.z / 2,
      };
      const outside = vec3Length({ x: Math.max(q.x, 0), y: Math.max(q.y, 0), z: Math.max(q.z, 0) });
      return outside + Math.min(Math.max(q.x, q.y, q.z), 0);
    }
  }
}

export function contains(p: Primitive, point: Vec3): boolean {
  return signedDistance(p, point) <= 0;
}

/** The point of the solid nearest `point` (itself when inside), model frame. */
export function closestPoint(p: Primitive, point: Vec3): Vec3 {
  const l = toLocal(p, point);
  switch (p.shape) {
    case 'box':
      return toModel(p, {
        x: clamp(l.x, -p.size.x / 2, p.size.x / 2),
        y: clamp(l.y, -p.size.y / 2, p.size.y / 2),
        z: clamp(l.z, -p.size.z / 2, p.size.z / 2),
      });
    case 'sphere':
    case 'capsule': {
      const h = p.shape === 'capsule' ? capsuleHalf(p) : 0;
      const axis = { x: 0, y: clamp(l.y, -h, h), z: 0 };
      const d = vec3Sub(l, axis);
      const len = vec3Length(d);
      const r = p.size.x / 2;
      if (len <= r) {
        return point;
      }
      const s = r / len;
      return toModel(p, { x: axis.x + d.x * s, y: axis.y + d.y * s, z: axis.z + d.z * s });
    }
  }
}

/**
 * The point of the solid's core nearest `point`, model frame: of a capsule its axis between the
 * cap centres, of a sphere its centre, of a box the whole box. A capsule round a fuselage has the
 * radius of the thickest section, so its surface stands well off the tapering tail.
 */
export function corePoint(p: Primitive, point: Vec3): Vec3 {
  switch (p.shape) {
    case 'box':
      return closestPoint(p, point);
    case 'sphere':
      return p.center;
    case 'capsule': {
      const h = capsuleHalf(p);
      return toModel(p, { x: 0, y: clamp(toLocal(p, point).y, -h, h), z: 0 });
    }
  }
}

/** Box: its 8 corners; sphere and capsule: the 6 extremes of their local axes. Model frame. */
export function corners(p: Primitive): readonly Vec3[] {
  const hx = p.size.x / 2;
  const hy = p.size.y / 2;
  const hz = p.size.z / 2;
  if (p.shape === 'box') {
    const out: Vec3[] = [];
    for (const sx of [-1, 1]) {
      for (const sy of [-1, 1]) {
        for (const sz of [-1, 1]) {
          out.push(toModel(p, { x: sx * hx, y: sy * hy, z: sz * hz }));
        }
      }
    }
    return out;
  }
  const r = p.size.x / 2;
  const ry = p.shape === 'capsule' ? hy : r;
  return [
    { x: r, y: 0, z: 0 },
    { x: -r, y: 0, z: 0 },
    { x: 0, y: ry, z: 0 },
    { x: 0, y: -ry, z: 0 },
    { x: 0, y: 0, z: r },
    { x: 0, y: 0, z: -r },
  ].map((l) => toModel(p, l));
}

/** A primitive moved by `shift` (model frame). */
export function shiftPrimitive(p: Primitive, shift: Vec3): Primitive {
  return { ...p, center: vec3Add(p.center, shift) };
}
