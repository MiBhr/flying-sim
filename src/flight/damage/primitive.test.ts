import { QUAT_IDENTITY } from '@usf/core';
import { describe, expect, it } from 'vitest';
import { colliderPrimitives, readGlb } from '../glb.js';
import { collidersPath, readPublicFile } from '../test-files.test-helpers.js';
import {
  closestPoint,
  contains,
  corners,
  type Primitive,
  quatFromEulerDeg,
  signedDistance,
} from './primitive.js';

const unitBox: Primitive = {
  name: 'B',
  shape: 'box',
  center: { x: 0, y: 0, z: 0 },
  rotation: QUAT_IDENTITY,
  size: { x: 1, y: 1, z: 1 },
};

describe('colliderPrimitives', () => {
  it('reads the 9 part primitives of the D.VII', async () => {
    const prims = colliderPrimitives(readGlb(await readPublicFile(collidersPath('fokker_d7'))));
    expect(prims.map((p) => p.name).sort()).toEqual(
      [
        'Fuselage',
        'Wing_Upper_R',
        'Wing_Upper_L',
        'Wing_Lower_R',
        'Wing_Lower_L',
        'StabH',
        'StabV',
        'Nose',
        'Gear',
      ].sort(),
    );
    const w = prims.find((p) => p.name === 'Wing_Upper_R');
    expect(w?.shape).toBe('box');
    expect(w?.center.x).toBeCloseTo(2.2249, 4);
    expect(w?.center.y).toBeCloseTo(0.9228, 4);
    expect(w?.center.z).toBeCloseTo(0.113, 4);
    expect(w?.size.x).toBeCloseTo(4.45, 4);
    expect(w?.size.y).toBeCloseTo(0.2302, 4);
    expect(w?.size.z).toBeCloseTo(1.6, 4);
    const fus = prims.find((p) => p.name === 'Fuselage');
    expect(fus?.shape).toBe('capsule');
    expect(fus && contains(fus, { x: 0, y: -0.08, z: 3.5 })).toBe(true);
  });

  it('reads 12 part primitives of the Łoś', async () => {
    const prims = colliderPrimitives(readGlb(await readPublicFile(collidersPath('pzl_los'))));
    expect(prims).toHaveLength(12);
    const names = prims.map((p) => p.name);
    expect(names).toContain('Prop_1');
    expect(names).toContain('Nacelle_L');
    expect(names).toContain('Gear_R');
  });
});

describe('primitive geometry', () => {
  it('signed distance of a unit box', () => {
    expect(signedDistance(unitBox, { x: 0, y: 0, z: 0 })).toBeCloseTo(-0.5);
    expect(signedDistance(unitBox, { x: 1, y: 0, z: 0 })).toBeCloseTo(0.5);
    expect(signedDistance(unitBox, { x: 1, y: 1, z: 0 })).toBeCloseTo(Math.SQRT1_2);
  });

  it('a capsule rotated 90° about X lies along Z', () => {
    const cap: Primitive = {
      name: 'C',
      shape: 'capsule',
      center: { x: 0, y: 0, z: 0 },
      rotation: quatFromEulerDeg({ x: 90, y: 0, z: 0 }),
      size: { x: 0.6, y: 5, z: 0.6 },
    };
    expect(contains(cap, { x: 0, y: 0, z: 2.4 })).toBe(true);
    expect(contains(cap, { x: 0, y: 2.4, z: 0 })).toBe(false);
  });

  it('closest point of an outside point lies on the surface', () => {
    const sphere: Primitive = { ...unitBox, shape: 'sphere', size: { x: 2, y: 2, z: 2 } };
    for (const p of [unitBox, sphere]) {
      const c = closestPoint(p, { x: 3, y: 0.2, z: -0.1 });
      expect(Math.abs(signedDistance(p, c))).toBeLessThan(1e-9);
    }
    expect(closestPoint(unitBox, { x: 0.1, y: 0, z: 0 })).toEqual({ x: 0.1, y: 0, z: 0 });
  });

  it('a box has 8 corners, a sphere 6 extremes', () => {
    expect(corners(unitBox)).toHaveLength(8);
    expect(corners({ ...unitBox, shape: 'sphere' })).toHaveLength(6);
  });
});
