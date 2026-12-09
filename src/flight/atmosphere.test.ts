import { describe, expect, it } from 'vitest';
import { isa } from './atmosphere.js';

function expectRel(actual: number, expected: number, tolerance = 1e-3): void {
  expect(Math.abs(actual - expected) / expected).toBeLessThan(tolerance);
}

describe('ISA 1976', () => {
  it('sea level', () => {
    const air = isa(0);
    expectRel(air.temperatureK, 288.15);
    expectRel(air.pressurePa, 101_325);
    expectRel(air.densityKgM3, 1.225);
    expectRel(air.speedOfSoundMs, 340.29);
  });

  it('tropopause, 11 000 m', () => {
    const air = isa(11_000);
    expectRel(air.temperatureK, 216.65);
    expectRel(air.pressurePa, 22_632);
    expectRel(air.densityKgM3, 0.36392);
  });

  it('20 000 m (isothermal layer)', () => {
    const air = isa(20_000);
    expectRel(air.temperatureK, 216.65);
    expectRel(air.pressurePa, 5474.9);
    expectRel(air.densityKgM3, 0.08803);
  });

  it('clamps above 20 km and below −1 km, always finite', () => {
    expect(isa(25_000)).toEqual(isa(20_000));
    expect(isa(-2000)).toEqual(isa(-1000));
    for (const h of [-1e6, -1000, 0, 5000, 15_000, 1e6]) {
      const air = isa(h);
      for (const value of Object.values(air)) {
        expect(Number.isFinite(value)).toBe(true);
      }
    }
  });
});
