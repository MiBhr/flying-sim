import { describe, expect, it } from 'vitest';
import { FLIGHT_DATA } from '../../aircraft/fa50/flight.js';
import type { CompressibilityData } from '../aircraft-data.js';
import {
  centreShift,
  clMaxShare,
  flapEffect,
  liftSlopeRatio,
  oswaldAt,
  waveDragArea,
} from './compressibility.js';

const DATA = FLIGHT_DATA.compressibility as CompressibilityData;
const WING = 23.8;

describe('compressibility', () => {
  it('lift slope: 1 at rest, up towards Mach 1, down again in supersonic flow', () => {
    expect(liftSlopeRatio(0, 3.75, 0.3)).toBeCloseTo(1, 12);
    expect(liftSlopeRatio(0.8, 3.75, 0.3)).toBeGreaterThan(1.1);
    expect(liftSlopeRatio(1.2, 3.75, 0.3)).toBeGreaterThan(liftSlopeRatio(2, 3.75, 0.3));
    // linear theory: 4/β less the tips' loss, at M 2 with A = 3.75
    const slope = (4 / Math.sqrt(3)) * (1 - 1 / (2 * 3.75 * Math.sqrt(3)));
    const zero = (2 * Math.PI * 3.75) / (2 + Math.sqrt(3.75 ** 2 * (1 + 0.09) + 4));
    expect(liftSlopeRatio(2, 3.75, 0.3)).toBeCloseTo(slope / zero, 9);
  });

  it('is continuous over the whole Mach range', () => {
    for (let m = 0; m < 2; m += 0.005) {
      const step = (f: (x: number) => number) => Math.abs(f(m + 0.005) - f(m));
      expect(step((x) => liftSlopeRatio(x, 3.75, 0.3))).toBeLessThan(0.03);
      expect(step((x) => oswaldAt(x, 0.8, 3.75, 0.82))).toBeLessThan(0.03);
      expect(step((x) => waveDragArea(x, DATA, WING))).toBeLessThan(0.08);
      expect(step((x) => clMaxShare(x, DATA))).toBeLessThan(0.03);
      expect(step(centreShift)).toBeLessThan(0.02);
    }
  });

  it('wave drag: none below divergence, 0.002 at it, near its peak just above Mach 1', () => {
    expect(waveDragArea(0.8, DATA, WING)).toBe(0);
    expect(waveDragArea(DATA.mDragDivergence, DATA, WING)).toBeCloseTo(0.002 * WING, 9);
    expect(waveDragArea(1.1, DATA, WING)).toBeGreaterThan(waveDragArea(1.5, DATA, WING));
    expect(waveDragArea(1.5, DATA, WING)).toBeGreaterThan(0.6 * waveDragArea(1.1, DATA, WING));
  });

  it('a trailing-edge control loses effect in supersonic flow, never below its own area', () => {
    expect(flapEffect(0.5, 0.55, 0.21)).toBeCloseTo(0.55, 12);
    expect(flapEffect(1.5, 0.55, 0.21)).toBeCloseTo(0.21, 12);
    // an all-moving surface keeps it all
    expect(flapEffect(1.5, 1, 1)).toBe(1);
  });
});
