import { quatFromAxisAngle, quatRotateVec3, type Vec3 } from '@usf/core';
import { describe, expect, it } from 'vitest';
import {
  bodyToWorld,
  FORWARD,
  mat3FromQuat,
  mat3Inverse,
  mat3Mul,
  mat3MulVec3,
  mat3Transpose,
  quatConjugate,
  RIGHT,
  UP,
  vec3Cross,
  vec3Dot,
  vec3Length,
  vec3Normalize,
  vec3Scale,
  vec3Sub,
  worldToBody,
} from './math.js';

function expectVec(actual: Vec3, expected: Vec3, digits = 12): void {
  expect(actual.x).toBeCloseTo(expected.x, digits);
  expect(actual.y).toBeCloseTo(expected.y, digits);
  expect(actual.z).toBeCloseTo(expected.z, digits);
}

describe('vectors', () => {
  it('cross product is right-handed: RIGHT × UP = +Z (aft)', () => {
    expectVec(vec3Cross(RIGHT, UP), { x: 0, y: 0, z: 1 });
    expectVec(FORWARD, { x: 0, y: 0, z: -1 });
  });

  it('sub, scale, dot, length, normalize', () => {
    expectVec(vec3Sub({ x: 3, y: 2, z: 1 }, { x: 1, y: 1, z: 1 }), { x: 2, y: 1, z: 0 });
    expectVec(vec3Scale({ x: 1, y: -2, z: 3 }, 2), { x: 2, y: -4, z: 6 });
    expect(vec3Dot({ x: 1, y: 2, z: 3 }, { x: 4, y: 5, z: 6 })).toBe(32);
    expect(vec3Length({ x: 3, y: 4, z: 0 })).toBe(5);
    expectVec(vec3Normalize({ x: 0, y: 0, z: 5 }), { x: 0, y: 0, z: 1 });
  });

  it('normalize of the zero vector is the zero vector, not NaN', () => {
    expectVec(vec3Normalize({ x: 0, y: 0, z: 0 }), { x: 0, y: 0, z: 0 });
  });
});

describe('frames', () => {
  const q = quatFromAxisAngle({ x: 0.3, y: 1, z: -0.2 }, 1.1);

  it('worldToBody undoes bodyToWorld', () => {
    const v = { x: 1.5, y: -2, z: 0.25 };
    expectVec(worldToBody(q, bodyToWorld(q, v)), v);
  });

  it('quatConjugate negates the vector part', () => {
    expect(quatConjugate({ x: 1, y: 2, z: 3, w: 4 })).toEqual({ x: -1, y: -2, z: -3, w: 4 });
  });

  it('mat3FromQuat agrees with quatRotateVec3 on the three axes', () => {
    const m = mat3FromQuat(q);
    for (const axis of [RIGHT, UP, FORWARD]) {
      expectVec(mat3MulVec3(m, axis), quatRotateVec3(q, axis));
    }
  });
});

describe('matrices', () => {
  it('inverse times matrix is identity (pzl_los inertia tensor)', () => {
    const m = [45279.8, 0, 0, 0, 89105.9, -2362.75, 0, -2362.75, 49641.3] as const;
    const p = mat3Mul(mat3Inverse(m), m);
    const identity = [1, 0, 0, 0, 1, 0, 0, 0, 1];
    p.forEach((value, i) => {
      expect(value).toBeCloseTo(identity[i] ?? Number.NaN, 12);
    });
  });

  it('transpose swaps rows and columns', () => {
    expect(mat3Transpose([1, 2, 3, 4, 5, 6, 7, 8, 9])).toEqual([1, 4, 7, 2, 5, 8, 3, 6, 9]);
  });

  it('inverse of a singular matrix throws', () => {
    expect(() => mat3Inverse([1, 2, 3, 2, 4, 6, 0, 0, 1])).toThrow(/singular/);
  });
});
