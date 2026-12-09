import { VEC3_ZERO } from '@usf/core';
import { describe, expect, it } from 'vitest';
import { bodyForce } from './body.js';

const BODY = {
  name: 'fuselage',
  point: VEC3_ZERO,
  cdAM2: 1,
  sideCdAM2: 3,
  gearTag: false,
};

describe('bodyForce', () => {
  it('axial drag: ½ρV²·CdA against the motion', () => {
    const f = bodyForce(BODY, { x: 0, y: 0, z: -50 }, 1.225);
    expect(f.z).toBeCloseTo(1531.25, 6);
    expect(Math.abs(f.x)).toBe(0);
    expect(Math.abs(f.y)).toBe(0);
  });

  it('sideslip uses the side drag area', () => {
    const f = bodyForce(BODY, { x: 10, y: 0, z: 0 }, 1.225);
    expect(f.x).toBeCloseTo(-0.5 * 1.225 * 100 * 3, 9);
  });

  it('no motion, no force', () => {
    const f = bodyForce(BODY, VEC3_ZERO, 1.225);
    expect(Math.hypot(f.x, f.y, f.z)).toBe(0);
  });
});
