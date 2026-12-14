// Obstacles of the world (damage model spec §9) and a uniform grid to find the ones near the
// aircraft. Buildings are boxes and tree trunks vertical capsules, both rigid; crowns are soft
// ellipsoids that only drag.

import type { Quat, Vec3 } from '@usf/core';
import { quatRotateVec3 } from '@usf/core';

export type Obstacle =
  /** A building: rigid. */
  | { readonly kind: 'box'; readonly center: Vec3; readonly rotation: Quat; readonly size: Vec3 }
  /** A tree trunk: a vertical capsule from `base`, rigid. */
  | {
      readonly kind: 'trunk';
      readonly base: Vec3;
      readonly heightM: number;
      readonly radiusM: number;
    }
  /** A tree crown: an axis-aligned ellipsoid, soft (drag only). */
  | { readonly kind: 'crown'; readonly center: Vec3; readonly radii: Vec3 };

export interface ObstacleField {
  /** The obstacles whose bounds meet the world box from `minWorld` to `maxWorld`. */
  near(minWorld: Vec3, maxWorld: Vec3): readonly Obstacle[];
}

/** Grid cell, m (assumed: a few aircraft lengths, a few dozen trees a cell in a wood). */
const CELL_M = 50;

/** World bounding box of an obstacle. */
export function obstacleBounds(o: Obstacle): { readonly min: Vec3; readonly max: Vec3 } {
  switch (o.kind) {
    case 'box': {
      const h = { x: o.size.x / 2, y: o.size.y / 2, z: o.size.z / 2 };
      const ext = { x: 0, y: 0, z: 0 };
      for (const sx of [-1, 1]) {
        for (const sy of [-1, 1]) {
          for (const sz of [-1, 1]) {
            const c = quatRotateVec3(o.rotation, { x: sx * h.x, y: sy * h.y, z: sz * h.z });
            ext.x = Math.max(ext.x, Math.abs(c.x));
            ext.y = Math.max(ext.y, Math.abs(c.y));
            ext.z = Math.max(ext.z, Math.abs(c.z));
          }
        }
      }
      return {
        min: { x: o.center.x - ext.x, y: o.center.y - ext.y, z: o.center.z - ext.z },
        max: { x: o.center.x + ext.x, y: o.center.y + ext.y, z: o.center.z + ext.z },
      };
    }
    case 'trunk':
      return {
        min: { x: o.base.x - o.radiusM, y: o.base.y - o.radiusM, z: o.base.z - o.radiusM },
        max: {
          x: o.base.x + o.radiusM,
          y: o.base.y + o.heightM + o.radiusM,
          z: o.base.z + o.radiusM,
        },
      };
    case 'crown':
      return {
        min: { x: o.center.x - o.radii.x, y: o.center.y - o.radii.y, z: o.center.z - o.radii.z },
        max: { x: o.center.x + o.radii.x, y: o.center.y + o.radii.y, z: o.center.z + o.radii.z },
      };
  }
}

const cell = (v: number) => Math.floor(v / CELL_M);

export function obstacleField(obstacles: readonly Obstacle[]): ObstacleField {
  const bounds = obstacles.map(obstacleBounds);
  const cells = new Map<string, number[]>();
  obstacles.forEach((_, i) => {
    const b = bounds[i];
    if (b === undefined) {
      return;
    }
    for (let ix = cell(b.min.x); ix <= cell(b.max.x); ix++) {
      for (let iz = cell(b.min.z); iz <= cell(b.max.z); iz++) {
        const key = `${ix},${iz}`;
        const list = cells.get(key) ?? [];
        list.push(i);
        cells.set(key, list);
      }
    }
  });
  return {
    near(min, max) {
      const found = new Set<number>();
      for (let ix = cell(min.x); ix <= cell(max.x); ix++) {
        for (let iz = cell(min.z); iz <= cell(max.z); iz++) {
          for (const i of cells.get(`${ix},${iz}`) ?? []) {
            const b = bounds[i];
            if (
              b !== undefined &&
              b.min.x <= max.x &&
              b.max.x >= min.x &&
              b.min.y <= max.y &&
              b.max.y >= min.y &&
              b.min.z <= max.z &&
              b.max.z >= min.z
            ) {
              found.add(i);
            }
          }
        }
      }
      return [...found]
        .sort((a, b) => a - b)
        .flatMap((i) => {
          const o = obstacles[i];
          return o === undefined ? [] : [o];
        });
    },
  };
}

/** An empty field (no scenery). */
export const NO_OBSTACLES: ObstacleField = { near: () => [] };
