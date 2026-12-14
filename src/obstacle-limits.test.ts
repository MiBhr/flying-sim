import { describe, expect, it } from 'vitest';
import { clearsSurfaces, OBSTACLE_SURFACES, obstacleLimitM } from './obstacle-limits.js';
import { RUNWAY } from './runway.js';

const limit = (x: number, z: number) => obstacleLimitM(RUNWAY, OBSTACLE_SURFACES, x, z);
// the home strip: z from 60 (near end) to −740 (far end); clear zone ±75 m, to 120 and −800
const NEAR_CLEAR_Z = 120;
const FAR_CLEAR_Z = -800;

describe('obstacle limitation surfaces', () => {
  it('nothing in the clear zone: the strip, ±75 m beside it and 60 m past each end', () => {
    for (const [x, z] of [
      [0, 0],
      [-75, -300],
      [75, 60],
      [0, NEAR_CLEAR_Z],
      [40, FAR_CLEAR_Z],
    ] as const) {
      expect(limit(x, z)).toBe(0);
    }
  });

  it('beside the strip the transitional surface rises 1 m in 5 from the clear zone', () => {
    expect(limit(-100, -300)).toBeCloseTo(5, 9);
    expect(limit(125, 0)).toBeCloseTo(10, 9);
  });

  it('off each end the approach / take-off surface rises 1 m in 20, along the centreline', () => {
    expect(limit(0, NEAR_CLEAR_Z + 200)).toBeCloseTo(10, 9);
    expect(limit(0, FAR_CLEAR_Z - 400)).toBeCloseTo(20, 9);
    // lower than the transitional surface would be there
    expect(limit(0, NEAR_CLEAR_Z + 200)).toBeLessThan(0.2 * 200);
  });

  it('the funnel widens 10 % per side; outside it the transitional surface governs', () => {
    const s = 1000;
    // inside: 75 + 100 m from the centreline
    expect(limit(170, FAR_CLEAR_Z - s)).toBeCloseTo(0.05 * s, 9);
    // outside, the distance to the clear zone sets the limit
    expect(limit(400, FAR_CLEAR_Z - s)).toBeCloseTo(0.2 * Math.hypot(400 - 75, s), 9);
  });

  it('past 3 km the funnel ends', () => {
    expect(limit(0, NEAR_CLEAR_Z + 3500)).toBeCloseTo(0.2 * 3500, 9);
  });

  it('never negative, and grows away from the strip', () => {
    let previous = -1;
    for (let x = 0; x <= 1000; x += 25) {
      const l = limit(x, -300);
      expect(l).toBeGreaterThanOrEqual(previous);
      previous = l;
    }
  });

  it('clearsSurfaces checks the rim, not only the centre', () => {
    // centre at 125 m (10 m allowed), but the rim of a 10 m radius reaches 115 m (8 m allowed)
    expect(clearsSurfaces(limit, 125, -300, 0, 9)).toBe(true);
    expect(clearsSurfaces(limit, 125, -300, 10, 9)).toBe(false);
    expect(clearsSurfaces(limit, 125, -300, 10, 8)).toBe(true);
  });
});
