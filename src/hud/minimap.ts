// The topographic overview map (HUD, bottom right): north up, centred on the aircraft and moving
// with it. Pure part: the map's frame, the features drawn on it (src/hud/minimap-panel.tsx draws
// them), the aircraft's heading and the markers at the map's edge for airfields out of view.

import type { Quat } from '@usf/core';
import { type Airfield, toWorld } from '../airfields.js';
import { BUILDING_TYPES, buildingFootprint } from '../buildings.js';
import type { Tree } from '../scenery.js';

export interface MapPoint {
  readonly x: number;
  readonly z: number;
}

/** The area of the base map, world m; north (−Z) up, east (+X) right. */
export interface MapFrame {
  readonly minX: number;
  readonly minZ: number;
  /** Side of the square area, m. */
  readonly sizeM: number;
  /** Metres per pixel of the base map. */
  readonly metresPerPixel: number;
}

/** The base map: the trees' 20 km square and 1 km round it, 10 m a pixel (2200 px a side). */
export function mapFrame(extentM: number): MapFrame {
  const half = extentM + 1000;
  return { minX: -half, minZ: -half, sizeM: 2 * half, metresPerPixel: 10 };
}

/** Pixel of a world point on the base map (x right, y down = south). */
export function toMapPixel(f: MapFrame, x: number, z: number): { px: number; py: number } {
  return { px: (x - f.minX) / f.metresPerPixel, py: (z - f.minZ) / f.metresPerPixel };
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

export interface MapPolygon {
  readonly corners: readonly MapPoint[];
}

export interface AirfieldFeature {
  readonly id: string;
  readonly label: string;
  /** World centre of the strip. */
  readonly centre: MapPoint;
  readonly strip: MapPolygon;
  readonly buildings: readonly MapPolygon[];
}

const LABELS: Readonly<Record<string, string>> = { home: 'Home', farm: 'Farm strip' };

function rectCorners(
  a: Airfield,
  minX: number,
  maxX: number,
  minZ: number,
  maxZ: number,
): MapPolygon {
  return {
    corners: [
      toWorld(a, minX, minZ),
      toWorld(a, maxX, minZ),
      toWorld(a, maxX, maxZ),
      toWorld(a, minX, maxZ),
    ],
  };
}

/** Each airfield's strip and buildings as world polygons, and its name. */
export function airfieldFeatures(airfields: readonly Airfield[]): AirfieldFeature[] {
  return airfields.map((a) => {
    const { widthM, lengthM, nearEndZ } = a.runway;
    return {
      id: a.id,
      label: LABELS[a.id] ?? a.id,
      centre: toWorld(a, 0, nearEndZ - lengthM / 2),
      strip: rectCorners(a, -widthM / 2, widthM / 2, nearEndZ - lengthM, nearEndZ),
      buildings: a.buildings
        // the windsock is no building on a map
        .filter((b) => BUILDING_TYPES[b.kind].roof !== 'windsock')
        .map((b) => {
          const f = buildingFootprint(b);
          return rectCorners(a, f.minX, f.maxX, f.minZ, f.maxZ);
        }),
    };
  });
}

/** A tree's mark on the base map: centre and half-size in pixels (at least `minHalfPx`). */
export function treeMark(
  f: MapFrame,
  t: Tree,
  minHalfPx: number,
): { px: number; py: number; half: number } {
  const { px, py } = toMapPixel(f, t.x, t.z);
  return { px, py, half: Math.max(t.crownM / 2 / f.metresPerPixel, minHalfPx) };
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

export interface BlitRect {
  readonly sx: number;
  readonly sy: number;
  readonly sw: number;
  readonly sh: number;
  readonly dx: number;
  readonly dy: number;
  readonly dw: number;
  readonly dh: number;
}

/**
 * The part of the base map (`basePx` a side) to copy for a view of `spanPx` base pixels centred on
 * (px, py), drawn into `destPx` a side: clipped to the base map, the rest of the view left blank.
 * Undefined when the view lies wholly off the base map.
 */
export function viewBlit(
  px: number,
  py: number,
  spanPx: number,
  basePx: number,
  destPx: number,
): BlitRect | undefined {
  const x0 = px - spanPx / 2;
  const y0 = py - spanPx / 2;
  const sx = Math.max(0, x0);
  const sy = Math.max(0, y0);
  const sw = Math.min(basePx, x0 + spanPx) - sx;
  const sh = Math.min(basePx, y0 + spanPx) - sy;
  if (sw <= 0 || sh <= 0) {
    return undefined;
  }
  const k = destPx / spanPx;
  return { sx, sy, sw, sh, dx: (sx - x0) * k, dy: (sy - y0) * k, dw: sw * k, dh: sh * k };
}
