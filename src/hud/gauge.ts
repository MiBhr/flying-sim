// Geometry of the controls dials (pure: no rendering), drawn like the aircraft's own cockpit
// instruments. Angles are degrees clockwise from 12 o'clock; y grows downwards as in SVG.

/** The throttle needle sweeps ±this from straight up, as a rev counter's does. */
export const THROTTLE_SWEEP_DEG = 135;
/** The pedal needle swings ±this from straight up. */
export const PEDAL_SWEEP_DEG = 60;
/** The trim marker moves ±this about 3 o'clock. */
export const TRIM_SWEEP_DEG = 50;

const clamp = (v: number, lo: number, hi: number) => Math.min(hi, Math.max(lo, v));

/** The point at `radius` from a centre `(centre, centre)`, at `deg` clockwise from up. */
export function polar(centre: number, radius: number, deg: number): { x: number; y: number } {
  const rad = (deg * Math.PI) / 180;
  return { x: centre + radius * Math.sin(rad), y: centre - radius * Math.cos(rad) };
}

/** Throttle [0, 1]: closed at 7:30, open at 4:30. */
export function throttleNeedleDeg(throttle: number): number {
  return -THROTTLE_SWEEP_DEG + 2 * THROTTLE_SWEEP_DEG * clamp(throttle, 0, 1);
}

/** Pedals [−1, 1], +1 right pedal forward: the needle swings right. */
export function pedalNeedleDeg(pedals: number): number {
  return PEDAL_SWEEP_DEG * clamp(pedals, -1, 1);
}

/** Trim [−1, 1], +1 nose up: above 3 o'clock. */
export function trimMarkerDeg(trim: number): number {
  return 90 - TRIM_SWEEP_DEG * clamp(trim, -1, 1);
}

/** `intervals + 1` angles from `fromDeg` to `toDeg`, both included. */
export function ticks(fromDeg: number, toDeg: number, intervals: number): number[] {
  return Array.from(
    { length: intervals + 1 },
    (_, i) => fromDeg + ((toDeg - fromDeg) * i) / intervals,
  );
}
