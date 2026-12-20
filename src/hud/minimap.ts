// The topographic overview map (HUD, bottom right): north up, centred on the aircraft and moving
// with it. Pure part: where the map tiles lie in the view (src/hud/map-tile.ts draws them), the
// aircraft's heading and the marker at the map's edge for the home field out of view.

import type { Quat } from '@usf/core';

export interface MapPoint {
  readonly x: number;
  readonly z: number;
}

/** Heading of the aircraft (its nose, local −Z), degrees clockwise from north, 0 … 360. */
export function headingDeg(q: Quat): number {
  const fx = -2 * (q.x * q.z + q.w * q.y);
  const fz = -(1 - 2 * (q.x * q.x + q.y * q.y));
  const deg = (Math.atan2(fx, -fz) * 180) / Math.PI;
  return (deg + 360) % 360;
}

/** A heading as the compass shows it, whole degrees 000° … 359° (359.6° reads 000°). */
export function headingText(deg: number): string {
  return `${(Math.round(deg) % 360).toString().padStart(3, '0')}°`;
}

/** Bearing from one world point to another, degrees clockwise from north, 0 … 360. */
export function bearingDeg(from: MapPoint, to: MapPoint): number {
  const deg = (Math.atan2(to.x - from.x, -(to.z - from.z)) * 180) / Math.PI;
  return (deg + 360) % 360;
}

export interface EdgeMarker {
  /** Offset from the view's centre, as a fraction of its half-span: on the square's edge. */
  readonly u: number;
  readonly v: number;
  readonly bearingDeg: number;
  readonly distanceM: number;
}

/**
 * Where to mark a target outside the view (a square of `halfSpanM` round `centre`): on the view's
 * edge, in the target's direction; undefined when the target is in view.
 */
export function edgeMarker(
  centre: MapPoint,
  target: MapPoint,
  halfSpanM: number,
): EdgeMarker | undefined {
  const dx = target.x - centre.x;
  const dz = target.z - centre.z;
  const m = Math.max(Math.abs(dx), Math.abs(dz));
  if (m <= halfSpanM) {
    return undefined;
  }
  return {
    u: dx / m,
    v: dz / m,
    bearingDeg: bearingDeg(centre, target),
    distanceM: Math.hypot(dx, dz),
  };
}

/** View spans the map offers, m across; a click on the map steps through them. */
export const VIEW_SPANS_M: readonly number[] = [3000, 8000, 20000];

/** What the map shows: `halfSpanM` of world each way round `centre`, `sizePx` across. */
export interface MapView {
  readonly centre: MapPoint;
  readonly halfSpanM: number;
  readonly sizePx: number;
}

/** View pixels of a world point (x right, y down = south). */
export function toViewPixel(v: MapView, p: MapPoint): { px: number; py: number } {
  const k = v.sizePx / (2 * v.halfSpanM);
  return {
    px: v.sizePx / 2 + (p.x - v.centre.x) * k,
    py: v.sizePx / 2 + (p.z - v.centre.z) * k,
  };
}

/** Coefficients of a canvas transform: x' = a·x + c·y + e, y' = b·x + d·y + f. */
export type Affine = readonly [a: number, b: number, c: number, d: number, e: number, f: number];

/**
 * Where a map tile drawn `widthPx` × `heightPx` goes in the view, from the world places of three of
 * its corners: away from the world's origin north is not quite −Z, so a tile lies a little turned.
 */
export function tileTransform(
  v: MapView,
  corners: { readonly nw: MapPoint; readonly ne: MapPoint; readonly sw: MapPoint },
  widthPx: number,
  heightPx: number,
): Affine {
  const nw = toViewPixel(v, corners.nw);
  const ne = toViewPixel(v, corners.ne);
  const sw = toViewPixel(v, corners.sw);
  return [
    (ne.px - nw.px) / widthPx,
    (ne.py - nw.py) / widthPx,
    (sw.px - nw.px) / heightPx,
    (sw.py - nw.py) / heightPx,
    nw.px,
    nw.py,
  ];
}
