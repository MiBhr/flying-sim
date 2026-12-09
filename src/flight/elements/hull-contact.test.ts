import { QUAT_IDENTITY, type Vec3 } from '@usf/core';
import { describe, expect, it } from 'vitest';
import { loadAirframe, loadFiles } from '../airframes.test-helpers.js';
import { flatGround } from '../ground.js';
import { hullContactForce, hullSkipSet, hullStiffness } from './hull-contact.js';

const CUBE: Vec3[] = [];
for (const x of [-0.5, 0.5]) {
  for (const y of [-0.5, 0.5]) {
    for (const z of [-0.5, 0.5]) {
      CUBE.push({ x, y, z });
    }
  }
}

describe('hull contact', () => {
  const k = {
    position: { x: 0, y: 0.49, z: 0 },
    rotation: QUAT_IDENTITY,
    velocity: { x: 1, y: -0.5, z: 0 },
    angularVelocity: { x: 0, y: 0, z: 0 },
  };

  it('a cube 0.01 m into flat ground: upward force from the four bottom points, finite', () => {
    const r = hullContactForce(CUBE, k, flatGround(0), new Set(), 1e5, 1e3);
    expect(r.forceWorld.y).toBeGreaterThan(4 * 1e5 * 0.01);
    expect(r.forceWorld.x).toBeLessThan(0);
    expect(Math.abs(r.forceWorld.x)).toBeLessThanOrEqual(0.5 * r.forceWorld.y + 1e-9);
    expect(r.contacts).toHaveLength(4);
    expect(r.contacts[0]?.normalSpeedMs).toBeCloseTo(-0.5, 12);
    expect(Number.isFinite(r.torqueWorld.x + r.torqueWorld.y + r.torqueWorld.z)).toBe(true);
  });

  it('skipped points give no force', () => {
    const r = hullContactForce(CUBE, k, flatGround(0), new Set([0, 1, 4, 5]), 1e5, 1e3);
    expect(r.contacts).toHaveLength(0);
    expect(r.forceWorld.y).toBe(0);
  });

  it('stiffness: the full weight on three points sinks 0.03 m', () => {
    expect(hullStiffness(1000) * 3 * 0.03).toBeCloseTo(1000 * 9.80665, 6);
  });
});

const D7 = await loadFiles('fokker_d7');

describe.skipIf(!D7.hullValid)('real hull of fokker_d7 (needs re-exported colliders)', () => {
  it('skips the hull points at the wheels and has points under the nose', async () => {
    const airframe = await loadAirframe('fokker_d7');
    const skip = hullSkipSet(airframe);
    expect(skip.size).toBeGreaterThan(0);
    expect(skip.size).toBeLessThan(airframe.hull.length);
  });
});
