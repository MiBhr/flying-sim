// How tall an object may be anywhere around the grass strip (src/runway.ts) without reaching into
// the take-off and landing paths: obstacle limitation surfaces in the manner of ICAO Annex 14 for
// a small non-instrument field, used to place the scenery (src/scenery.ts).
//
// - Clear zone: the strip with a margin on each side and past each end (room for a wingtip, a
//   swing on the ground, an overrun or a short landing). Nothing stands in it.
// - Transitional surface: rises from the clear zone's edge at 1:5 in every direction.
// - Approach / take-off surfaces: off each end of the clear zone, a funnel that widens by 10 % per
//   side and rises at 1:20 for 3 km, so a climbing or descending aircraft clears everything under
//   its path. Lower than the transitional surface there, so it governs off the ends.

import type { RunwaySpec } from './runway.js';

export interface ObstacleSurfaces {
  /** Half-width of the clear zone from the centreline, m. */
  readonly clearHalfWidthM: number;
  /** Clear zone beyond each end of the strip, m. */
  readonly endClearM: number;
  /** Rise per metre of the transitional surface. */
  readonly transitionalSlope: number;
  /** Rise per metre of the approach / take-off surfaces. */
  readonly approachSlope: number;
  /** Widening per metre of each side of the approach / take-off surfaces. */
  readonly approachDivergence: number;
  /** Length of the approach / take-off surfaces from the end of the clear zone, m. */
  readonly approachLengthM: number;
}

/**
 * Clear zone ±75 m (the 60 m strip, then 45 m: a 18 m Łoś span swinging off the edge still has
 * room), 60 m past each end; 1:5 transitional; 1:20 approach and take-off, 10 % divergence, 3 km.
 */
export const OBSTACLE_SURFACES: ObstacleSurfaces = {
  clearHalfWidthM: 75,
  endClearM: 60,
  transitionalSlope: 0.2,
  approachSlope: 0.05,
  approachDivergence: 0.1,
  approachLengthM: 3000,
};

/** Highest an object may reach at the ground point (x, z), m above the ground (0: nothing). */
export function obstacleLimitM(
  runway: RunwaySpec,
  surfaces: ObstacleSurfaces,
  x: number,
  z: number,
): number {
  const nearZ = runway.nearEndZ + surfaces.endClearM;
  const farZ = runway.nearEndZ - runway.lengthM - surfaces.endClearM;
  // distance from the clear zone's rectangle (0 inside it)
  const dx = Math.max(0, Math.abs(x) - surfaces.clearHalfWidthM);
  const dz = Math.max(0, z - nearZ, farZ - z);
  let limit = surfaces.transitionalSlope * Math.hypot(dx, dz);
  // beyond either end: s is the distance past the end of the clear zone
  for (const s of [z - nearZ, farZ - z]) {
    if (
      s > 0 &&
      s <= surfaces.approachLengthM &&
      Math.abs(x) <= surfaces.clearHalfWidthM + surfaces.approachDivergence * s
    ) {
      limit = Math.min(limit, surfaces.approachSlope * s);
    }
  }
  return limit;
}

/**
 * True when a body of `heightM` with a horizontal radius `radiusM` around (x, z) stays under the
 * limit `limitAt` (m at a ground point): checked at its centre and at eight points round its rim.
 */
export function clearsSurfaces(
  limitAt: (x: number, z: number) => number,
  x: number,
  z: number,
  radiusM: number,
  heightM: number,
): boolean {
  if (limitAt(x, z) < heightM) {
    return false;
  }
  for (let k = 0; k < 8; k++) {
    const a = (k * Math.PI) / 4;
    if (limitAt(x + radiusM * Math.cos(a), z + radiusM * Math.sin(a)) < heightM) {
      return false;
    }
  }
  return true;
}
