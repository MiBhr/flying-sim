import { QUAT_IDENTITY, quatFromAxisAngle, VEC3_ZERO, type Vec3 } from '@usf/core';
import { describe, expect, it } from 'vitest';
import { angularAccelerationWorld, inertiaTensor } from './inertia.js';

function expectVec(actual: Vec3, expected: Vec3, digits = 9): void {
  expect(actual.x).toBeCloseTo(expected.x, digits);
  expect(actual.y).toBeCloseTo(expected.y, digits);
  expect(actual.z).toBeCloseTo(expected.z, digits);
}

const ISOTROPIC = { Ixx: 4, Iyy: 4, Izz: 4, Ixy: 0, Ixz: 0, Iyz: 0 };

describe('inertiaTensor', () => {
  it('negates the products of inertia (fsim convention Ixy = sum(m*x*y))', () => {
    expect(inertiaTensor({ Ixx: 1, Iyy: 2, Izz: 3, Ixy: 0.1, Ixz: 0.2, Iyz: 0.3 })).toEqual([
      1, -0.1, -0.2, -0.1, 2, -0.3, -0.2, -0.3, 3,
    ]);
  });
});

describe('angularAccelerationWorld', () => {
  it('isotropic body: α = τ / I', () => {
    const a = angularAccelerationWorld(
      inertiaTensor(ISOTROPIC),
      QUAT_IDENTITY,
      { x: 8, y: 0, z: 0 },
      VEC3_ZERO,
      VEC3_ZERO,
    );
    expectVec(a, { x: 2, y: 0, z: 0 });
  });

  it('principal axes rotated 90° about Y: a torque about world X acts on body Z', () => {
    const a = angularAccelerationWorld(
      inertiaTensor({ Ixx: 1, Iyy: 5, Izz: 10, Ixy: 0, Ixz: 0, Iyz: 0 }),
      quatFromAxisAngle({ x: 0, y: 1, z: 0 }, Math.PI / 2),
      { x: 10, y: 0, z: 0 },
      VEC3_ZERO,
      VEC3_ZERO,
    );
    expectVec(a, { x: 1, y: 0, z: 0 });
  });

  it('gyroscopic: a rotor spinning about −Z under a pitch rate about X accelerates in yaw', () => {
    const a = angularAccelerationWorld(
      inertiaTensor({ Ixx: 2, Iyy: 2, Izz: 2, Ixy: 0, Ixz: 0, Iyz: 0 }),
      QUAT_IDENTITY,
      VEC3_ZERO,
      { x: 1, y: 0, z: 0 },
      { x: 0, y: 0, z: -3 },
    );
    // −ω × H = −(1,0,0) × (0,0,−3) = (0,−3,0); / 2
    expectVec(a, { x: 0, y: -1.5, z: 0 });
  });

  it('torque-free rotation about a non-principal axis is not steady (Euler term ω × Iω)', () => {
    const a = angularAccelerationWorld(
      inertiaTensor({ Ixx: 1, Iyy: 2, Izz: 3, Ixy: 0, Ixz: 0, Iyz: 0 }),
      QUAT_IDENTITY,
      VEC3_ZERO,
      { x: 1, y: 1, z: 0 },
      VEC3_ZERO,
    );
    // Iω = (1,2,0); ω × Iω = (0,0,1); α = −(0,0,1)/3
    expectVec(a, { x: 0, y: 0, z: -1 / 3 });
  });
});
