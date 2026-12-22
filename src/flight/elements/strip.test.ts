import { VEC3_ZERO, type Vec3 } from '@usf/core';
import { describe, expect, it } from 'vitest';
import type { Strip } from '../airframe.js';
import { largeDeflectionFactor, sectionCoefficients, stripForce } from './strip.js';

const DEG = Math.PI / 180;

const SECTION = {
  liftSlope: 4.5,
  alpha0Rad: -2 * DEG,
  clMax: 1.4,
  cd0: 0.01,
  stallWidthRad: 5 * DEG,
  oswald: 0.8,
  aspectRatio: 6,
};

const STRIP: Strip = {
  surface: 'Wing_R',
  kind: 'wing',
  side: 1,
  point: { x: 3, y: 0, z: 0 },
  chordDir: { x: 0, y: 0, z: -1 },
  normal: { x: 0, y: 1, z: 0 },
  spanDir: { x: 1, y: 0, z: 0 },
  areaM2: 5,
  chordM: 2,
  liftSlope: 4.5,
  oswald: 0.8,
  aspectRatio: 6,
  tanSweepHalf: 0,
  airfoil: { alpha0Rad: 0, clMax: 1.4, cd0: 0.01, stallWidthRad: 5 * DEG, cmAc: 0 },
  controls: [
    {
      control: 'Aileron_R',
      kind: 'aileron',
      tau: 0.5,
      fraction: 1,
      chordRatio: 0.25,
      clMaxPerRad: 0,
    },
  ],
  slatted: false,
  slatClMaxIncrement: 0,
};

/** Velocity of a strip moving at `speed` with angle of attack `alpha` (wing below the wind). */
function velocityAt(speed: number, alpha: number): Vec3 {
  return { x: 0, y: -speed * Math.sin(alpha), z: -speed * Math.cos(alpha) };
}

describe('sectionCoefficients', () => {
  it('zero lift at the zero-lift angle, slope = liftSlope there', () => {
    expect(sectionCoefficients(SECTION.alpha0Rad, SECTION).cl).toBeCloseTo(0, 6);
    const h = 1e-4;
    const slope =
      (sectionCoefficients(SECTION.alpha0Rad + h, SECTION).cl -
        sectionCoefficients(SECTION.alpha0Rad - h, SECTION).cl) /
      (2 * h);
    expect(Math.abs(slope - SECTION.liftSlope) / SECTION.liftSlope).toBeLessThan(0.01);
  });

  it('peak lift within ±5 % of clMax; flat plate at 90°', () => {
    let peak = 0;
    for (let a = -180; a <= 180; a += 0.1) {
      peak = Math.max(peak, sectionCoefficients(a * DEG, SECTION).cl);
    }
    expect(Math.abs(peak - SECTION.clMax) / SECTION.clMax).toBeLessThan(0.05);
    const c90 = sectionCoefficients(90 * DEG, SECTION);
    expect(Math.abs(c90.cl)).toBeLessThan(0.05);
    expect(c90.cd).toBeCloseTo(SECTION.cd0 + 2, 1);
  });

  it('finite and continuous over the full circle (Review Focus 2)', () => {
    let previous = sectionCoefficients(-Math.PI, SECTION);
    for (let a = -180 + 0.1; a <= 180; a += 0.1) {
      const c = sectionCoefficients(a * DEG, SECTION);
      expect(Number.isFinite(c.cl) && Number.isFinite(c.cd)).toBe(true);
      expect(Math.abs(c.cl - previous.cl)).toBeLessThan(0.05);
      expect(c.cd).toBeGreaterThan(0);
      previous = c;
    }
  });
});

describe('stripForce', () => {
  const none = new Map<string, number>();

  it('no airflow, no force (Review Focus 1)', () => {
    expect(stripForce(STRIP, VEC3_ZERO, 1.225, none, 0)).toEqual(VEC3_ZERO);
  });

  it('positive angle of attack: lift up, drag against the motion', () => {
    const v = velocityAt(50, 4 * DEG);
    const f = stripForce(STRIP, v, 1.225, none, 0);
    expect(f.y).toBeGreaterThan(0);
    // drag component: force along the motion direction is negative
    const along = (f.x * v.x + f.y * v.y + f.z * v.z) / 50;
    expect(along).toBeLessThan(0);
  });

  it('spanwise flow makes no lift', () => {
    const f = stripForce(STRIP, { x: 50, y: 0, z: 0 }, 1.225, none, 0);
    expect(Math.hypot(f.x, f.y, f.z)).toBeCloseTo(0, 9);
  });

  it('a trailing-edge-down deflection adds lift on a covered strip only', () => {
    const v = velocityAt(50, 2 * DEG);
    const base = stripForce(STRIP, v, 1.225, none, 0).y;
    const down = stripForce(STRIP, v, 1.225, new Map([['Aileron_R', 0.2]]), 0).y;
    const other = stripForce(STRIP, v, 1.225, new Map([['Aileron_L', 0.2]]), 0).y;
    expect(down).toBeGreaterThan(base);
    expect(other).toBeCloseTo(base, 9);
  });

  it('a large deflection adds less lift per degree than a small one (K′)', () => {
    // a low angle of attack keeps the strip far from its stall: only the deflection's effect counts
    const v = velocityAt(50, 0);
    const base = stripForce(STRIP, v, 1.225, none, 0).y;
    const lift = (deg: number) =>
      stripForce(STRIP, v, 1.225, new Map([['Aileron_R', deg * DEG]]), 0).y - base;
    expect(lift(30) / lift(10)).toBeCloseTo(3 * largeDeflectionFactor(30 * DEG), 2);
    expect(lift(30) / lift(10)).toBeLessThan(2);
  });
});

describe('largeDeflectionFactor (K′, Roskam Fig. 10.7, cf/c ≈ 0.3)', () => {
  it('1 for small deflections, either sign', () => {
    expect(largeDeflectionFactor(0)).toBe(1);
    expect(largeDeflectionFactor(10 * DEG)).toBe(1);
    expect(largeDeflectionFactor(-10 * DEG)).toBe(1);
  });

  it('falls with the deflection: about 0.79 at 20°, 0.62 at 30°, 0.55 at 50°', () => {
    expect(largeDeflectionFactor(20 * DEG)).toBeCloseTo(0.795, 2);
    expect(largeDeflectionFactor(-20 * DEG)).toBeCloseTo(0.795, 2);
    expect(largeDeflectionFactor(30 * DEG)).toBeCloseTo(0.622, 2);
    expect(largeDeflectionFactor(50 * DEG)).toBeCloseTo(0.552, 2);
  });

  it('continuous and never rising with the deflection, held past the fitted range', () => {
    let last = 1;
    for (let deg = 0; deg <= 90; deg += 0.05) {
      const k = largeDeflectionFactor(deg * DEG);
      expect(k).toBeLessThanOrEqual(last + 1e-9);
      expect(last - k).toBeLessThan(0.005);
      last = k;
    }
    expect(largeDeflectionFactor(80 * DEG)).toBeCloseTo(largeDeflectionFactor(50 * DEG), 9);
  });
});
