// The scenery's buildings and trees as obstacles (damage model spec §9): sizes from the building
// kinds and from the tree shapes the scenery draws (src/scenery-geometry.ts unitTreeGeometry).

import { quatFromAxisAngle } from '@usf/core';
import { type Airfield, airfieldYawRad, toWorld } from '../../airfields.js';
import { BUILDING_TYPES } from '../../buildings.js';
import type { Tree } from '../../scenery.js';
import type { Obstacle } from './field.js';

/**
 * Tree shapes as fractions of the tree's height (y) and crown diameter (x, z), read off the unit
 * tree geometry: the crown's centre and half-sizes, and the trunk's radius. The rigid trunk
 * reaches the crown's centre (assumed: above it the wood is thin enough to go through).
 */
const TREE_SHAPE = {
  broadleaf: { crownY: 0.64, crownRy: 0.36, crownRxz: 0.5, trunkR: 0.07 },
  conifer: { crownY: 0.575, crownRy: 0.425, crownRxz: 0.4, trunkR: 0.06 },
} as const;

/** Buildings stand on `groundY` (their airfield's level); each tree on its own base `y`. */
export function obstaclesFromScenery(
  airfields: readonly Airfield[],
  trees: readonly Tree[],
  groundY: number,
): readonly Obstacle[] {
  const out: Obstacle[] = [];
  for (const a of airfields) {
    const rotation = quatFromAxisAngle({ x: 0, y: 1, z: 0 }, airfieldYawRad(a));
    for (const b of a.buildings) {
      const t = BUILDING_TYPES[b.kind];
      const c = toWorld(a, b.centerX, b.centerZ);
      out.push({
        kind: 'box',
        center: { x: c.x, y: groundY + t.ridgeM / 2, z: c.z },
        rotation,
        size: { x: t.depthM, y: t.ridgeM, z: t.widthM },
      });
    }
  }
  for (const tree of trees) {
    const s = TREE_SHAPE[tree.kind];
    out.push({
      kind: 'trunk',
      base: { x: tree.x, y: tree.y, z: tree.z },
      heightM: s.crownY * tree.heightM,
      radiusM: s.trunkR * tree.crownM,
    });
    out.push({
      kind: 'crown',
      center: { x: tree.x, y: tree.y + s.crownY * tree.heightM, z: tree.z },
      radii: {
        x: s.crownRxz * tree.crownM,
        y: s.crownRy * tree.heightM,
        z: s.crownRxz * tree.crownM,
      },
    });
  }
  return out;
}
