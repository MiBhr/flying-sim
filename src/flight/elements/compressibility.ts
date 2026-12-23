// The effect of the Mach number on the aerodynamics (aircraft with `compressibility` data).
// Subsonic to M 0.9 and supersonic from M 1.2 follow published methods; between them the values
// are blended, as those methods themselves prescribe.

import type { CompressibilityData } from '../aircraft-data.js';

const SUBSONIC = 0.9;
const SUPERSONIC = 1.2;
/**
 * Aft move of the lift from the quarter chord in supersonic flow, chords: 0.25 in two-dimensional
 * theory (to mid-chord), less on a finite wing (assumed 0.2).
 */
const SUPERSONIC_AC_SHIFT = 0.2;

function clamp01(x: number): number {
  return Math.min(1, Math.max(0, x));
}

function smooth(x: number, lo: number, hi: number): number {
  const t = clamp01((x - lo) / (hi - lo));
  return t * t * (3 - 2 * t);
}

function lerp(a: number, b: number, t: number): number {
  return a + (b - a) * t;
}

/** Value at `x` of a line through points of rising x; held past its ends. */
export function interpolate(points: readonly (readonly [number, number])[], x: number): number {
  let [x0, y0] = points[0] ?? [0, 0];
  for (const [x1, y1] of points) {
    if (x < x1) {
      return x <= x0 ? y0 : lerp(y0, y1, (x - x0) / (x1 - x0));
    }
    [x0, y0] = [x1, y1];
  }
  return y0;
}

/** Subsonic to supersonic flow, 0 to 1. */
export function supersonicShare(mach: number): number {
  return smooth(mach, SUBSONIC, SUPERSONIC);
}

/** DATCOM's subsonic lift slope of a finite wing with the Prandtl-Glauert β, per rad. */
function subsonicSlope(mach: number, a: number, tanHalf: number): number {
  const beta2 = 1 - mach * mach;
  return (2 * Math.PI * a) / (2 + Math.sqrt(a * a * (beta2 + tanHalf * tanHalf) + 4));
}

/** Linear supersonic theory, 4/β, less the loss at the tips, 1/(2Aβ), per rad. */
function supersonicSlope(mach: number, a: number): number {
  const beta = Math.sqrt(mach * mach - 1);
  return (4 / beta) * (1 - 1 / (2 * a * beta));
}

/** Lift slope at `mach` over that at M = 0, of a wing of aspect ratio `a`. */
export function liftSlopeRatio(mach: number, a: number, tanHalf: number): number {
  const zero = subsonicSlope(0, a, tanHalf);
  if (mach <= SUBSONIC) {
    return subsonicSlope(mach, a, tanHalf) / zero;
  }
  if (mach >= SUPERSONIC) {
    return supersonicSlope(mach, a) / zero;
  }
  const t = supersonicShare(mach);
  return lerp(subsonicSlope(SUBSONIC, a, tanHalf), supersonicSlope(SUPERSONIC, a), t) / zero;
}

/** Aft move of the centre of lift, chords. */
export function centreShift(mach: number): number {
  return SUPERSONIC_AC_SHIFT * supersonicShare(mach);
}

/**
 * Effectiveness of a trailing-edge control: `tau` in subsonic flow; in supersonic flow only the
 * control's own area feels it, so its share of the chord.
 */
export function flapEffect(mach: number, tau: number, chordRatio: number): number {
  return lerp(tau, Math.min(tau, chordRatio), supersonicShare(mach));
}

/**
 * Oswald factor that gives the drag due to lift at `mach`: `e` in subsonic flow, from M 1.2 up
 * Raymer's K = A(M² − 1)cos Λ / (4A√(M² − 1) − 2) ("Aircraft Design", eq. 12.51).
 */
export function oswaldAt(mach: number, e: number, a: number, cosSweepLe: number): number {
  if (mach <= SUBSONIC) {
    return e;
  }
  const m = Math.max(mach, SUPERSONIC);
  const b2 = m * m - 1;
  const k = (a * b2 * cosSweepLe) / (4 * a * Math.sqrt(b2) - 2);
  return lerp(e, Math.min(e, 1 / (Math.PI * a * k)), supersonicShare(mach));
}

/** Share of the low-speed maximum lift left at `mach`. */
export function clMaxShare(mach: number, data: CompressibilityData): number {
  return 1 - data.clMaxLoss * smooth(mach, 0.6, 0.95);
}

/**
 * Wave drag area, m² (Raymer, "Aircraft Design", §12.5): from M 1.2 up the Sears-Haack body's
 * (9π/2)(A_max/l)² times E_WD, falling slowly with the Mach number; the same at M 1.05, half at
 * M 1, ΔCD = 0.002 at drag divergence and nothing 0.08 below it.
 */
export function waveDragArea(mach: number, data: CompressibilityData, wingAreaM2: number): number {
  if (data.dragRise !== undefined) {
    return interpolate(data.dragRise, mach) * wingAreaM2;
  }
  const searsHaack = 4.5 * Math.PI * (data.maxAreaM2 / data.lengthM) ** 2;
  const full = data.waveDragEfficiency * searsHaack;
  if (mach >= SUPERSONIC) {
    const sweep = 1 - (Math.PI * data.sweepLeDeg ** 0.77) / 100;
    return full * (1 - 0.386 * (mach - SUPERSONIC) ** 0.57 * sweep);
  }
  const mdd = data.mDragDivergence;
  const points: readonly (readonly [number, number])[] = [
    [mdd - 0.08, 0],
    [mdd, 0.002 * wingAreaM2],
    [1, 0.5 * full],
    [1.05, full],
    [SUPERSONIC, full],
  ];
  for (let i = 1; i < points.length; i++) {
    const [m0, d0] = points[i - 1] as readonly [number, number];
    const [m1, d1] = points[i] as readonly [number, number];
    if (mach < m1) {
      return mach <= m0 ? d0 : lerp(d0, d1, (mach - m0) / (m1 - m0));
    }
  }
  return full;
}
