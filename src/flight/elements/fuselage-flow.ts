// The fuselage in a sideslip: the crossflow around its section, as 2-D potential flow (a dipole of
// the section's strength). Over a high wing the air rises on the windward side and sinks on the
// lee side, under a low wing the other way round: the wing-body part of the roll due to sideslip,
// which strips on their own leave out.

import type { Vec3 } from '@usf/core';

/** The fuselage's cross-section at the wing, model frame (its axis along z). */
export interface FuselageSection {
  /** The axis, model frame. */
  readonly x: number;
  readonly y: number;
  readonly halfWidthM: number;
  readonly halfHeightM: number;
}

const ZERO: Vec3 = { x: 0, y: 0, z: 0 };

/**
 * Velocity the fuselage adds to the air at a wing strip's `point` (model frame; its z is not used:
 * the section is the wing's) when the air crosses it at
 * `lateralAirMs` (+x: air moving to the right), m/s, body frame. An ellipse of half-width a and
 * half-height b in a flow across its width is, far off, a dipole of strength c = b·(a + b)/2
 * (c = R² for a circle); nearer than the section's own size the field is held at its surface value.
 */
export function fuselageSidewash(
  section: FuselageSection,
  point: Vec3,
  lateralAirMs: number,
): Vec3 {
  if (lateralAirMs === 0) {
    return ZERO;
  }
  const a = section.halfWidthM;
  const b = section.halfHeightM;
  const c = (b * (a + b)) / 2;
  const x = point.x - section.x;
  const y = point.y - section.y;
  const r2 = Math.max(x * x + y * y, c);
  const r4 = r2 * r2;
  const u = lateralAirMs;
  return { x: (-u * c * (x * x - y * y)) / r4, y: (-2 * u * c * x * y) / r4, z: 0 };
}
