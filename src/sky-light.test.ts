import { describe, expect, it } from 'vitest';
import { looksDifferent, type SkyLook, surroundings } from './sky-light.js';

const day = { dayFactor: 1, twilightFactor: 0, nightFactor: 0 };
const twilight = { dayFactor: 0, twilightFactor: 1, nightFactor: 0 };
const night = { dayFactor: 0, twilightFactor: 0, nightFactor: 1 };
const sum = (c: readonly number[]) => c.reduce((a, b) => a + b, 0);

function look(altitudeDeg: number, factors = day): SkyLook {
  const a = (altitudeDeg * Math.PI) / 180;
  return { ...factors, sun: { x: Math.cos(a), y: Math.sin(a), z: 0 } };
}

describe('surroundings', () => {
  it('gets darker from day to twilight to night, everywhere', () => {
    for (const part of ['zenith', 'horizon', 'ground', 'glow'] as const) {
      expect(sum(surroundings(day)[part])).toBeGreaterThan(sum(surroundings(twilight)[part]));
      expect(sum(surroundings(twilight)[part])).toBeGreaterThan(sum(surroundings(night)[part]));
    }
  });
  it('by day the horizon is brighter than the zenith, and the ground darkest', () => {
    const s = surroundings(day);
    expect(sum(s.horizon)).toBeGreaterThan(sum(s.zenith));
    expect(sum(s.ground)).toBeLessThan(sum(s.zenith));
  });
});

describe('looksDifferent', () => {
  it('is made at first, then only once the Sun has moved 2° or the light has changed', () => {
    expect(looksDifferent(undefined, look(40))).toBe(true);
    expect(looksDifferent(look(40), look(41.9))).toBe(false);
    expect(looksDifferent(look(40), look(42.1))).toBe(true);
    expect(looksDifferent(look(0), look(0, twilight))).toBe(true);
  });
});
