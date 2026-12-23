// The map's buildings and trees as obstacles (damage model spec §9): the same buildings and trees
// that are drawn (USF terrain features, src/trees.ts), looked up round the aircraft as it flies.

import { quatFromAxisAngle, UsfError, type Vec3 } from '@usf/core';
import type { Building, Terrain } from '@usf/terrain';
import type { MapTrees, Tree } from '../../trees.js';
import { type Obstacle, type ObstacleField, obstacleBounds } from './field.js';

/**
 * Tree shapes as fractions of the tree's height (y) and crown diameter (x, z), read off the
 * unit-sized tree models: the crown's centre and half-sizes, and the trunk's radius. The rigid trunk
 * reaches the crown's centre (assumed: above it the wood is thin enough to go through).
 */
const TREE_SHAPE = {
  broadleaf: { crownY: 0.64, crownRy: 0.36, crownRxz: 0.5, trunkR: 0.07 },
  conifer: { crownY: 0.575, crownRy: 0.425, crownRxz: 0.4, trunkR: 0.06 },
} as const;

export function treeObstacles(tree: Tree): Obstacle[] {
  const s = TREE_SHAPE[tree.kind];
  const crown: Obstacle = {
    kind: 'crown',
    center: { x: tree.x, y: tree.y + s.crownY * tree.heightM, z: tree.z },
    radii: {
      x: s.crownRxz * tree.crownM,
      y: s.crownRy * tree.heightM,
      z: s.crownRxz * tree.crownM,
    },
  };
  if (tree.bush === true) {
    return [crown];
  }
  return [
    {
      kind: 'trunk',
      base: { x: tree.x, y: tree.y, z: tree.z },
      heightM: s.crownY * tree.heightM,
      radiusM: s.trunkR * tree.crownM,
    },
    crown,
  ];
}

/** Corners closer than this along the building make one cut, m. */
const CUT_M = 0.25;
/** A wall at an angle to the building's axes is followed in steps of about this width, m. */
const STEP_M = 2;
/** Levels of boxes a gabled roof is made of. */
const ROOF_STEPS = 3;

interface Slab {
  readonly u0: number;
  u1: number;
  readonly v0: number;
  readonly v1: number;
}

/**
 * The outline cut into rectangles along its longest wall: exact for right-angled outlines, in
 * steps where a wall runs at an angle.
 */
function rectangles(outline: readonly { readonly u: number; readonly v: number }[]): Slab[] {
  const us = outline.map((p) => p.u).sort((a, b) => a - b);
  const cuts = us.filter((u, i) => i === 0 || u - (us[i - 1] ?? 0) > CUT_M);
  cuts[cuts.length - 1] = us[us.length - 1] ?? 0;
  const edges = outline.map((p, i) => ({ p, q: outline[(i + 1) % outline.length] ?? p }));
  const done: Slab[] = [];
  let open: Slab[] = [];
  for (let c = 0; c + 1 < cuts.length; c++) {
    const from = cuts[c] ?? 0;
    const width = (cuts[c + 1] ?? 0) - from;
    const mid = from + width / 2;
    const crossing = edges.filter(({ p, q }) => p.u > mid !== q.u > mid);
    const rise = Math.max(
      0,
      ...crossing.map(({ p, q }) => Math.abs(((q.v - p.v) / (q.u - p.u)) * width)),
    );
    const steps = rise > 2 * CUT_M ? Math.ceil(width / STEP_M) : 1;
    for (let k = 0; k < steps; k++) {
      const u0 = from + (k * width) / steps;
      const u1 = from + ((k + 1) * width) / steps;
      const vs = crossing
        .map(({ p, q }) => p.v + ((q.v - p.v) * ((u0 + u1) / 2 - p.u)) / (q.u - p.u))
        .sort((a, b) => a - b);
      const next: Slab[] = [];
      for (let i = 0; i + 1 < vs.length; i += 2) {
        const v0 = vs[i] ?? 0;
        const v1 = vs[i + 1] ?? 0;
        const same = open.find((s) => Math.abs(s.v0 - v0) < 0.1 && Math.abs(s.v1 - v1) < 0.1);
        if (same === undefined) {
          next.push({ u0, u1, v0, v1 });
        } else {
          same.u1 = u1;
          next.push(same);
        }
      }
      done.push(...open.filter((s) => !next.includes(s)));
      open = next;
    }
  }
  return [...done, ...open];
}

/** A building as boxes standing on its base: the walls, and steps narrowing to the ridge. */
export function buildingObstacles(b: Building): Obstacle[] {
  const points = b.footprint;
  let longest = 0;
  let yaw = 0;
  points.forEach((p, i) => {
    const q = points[(i + 1) % points.length] ?? p;
    const length = Math.hypot(q.x - p.x, q.z - p.z);
    if (length > longest) {
      longest = length;
      yaw = Math.atan2(p.z - q.z, q.x - p.x);
    }
  });
  const c = Math.cos(yaw);
  const s = Math.sin(yaw);
  const rotation = quatFromAxisAngle({ x: 0, y: 1, z: 0 }, yaw);
  // offsets from the first corner, so that large world coordinates lose nothing
  const o = points[0] ?? { x: 0, y: 0, z: 0 };
  const box = (r: Slab, y0: number, y1: number): Obstacle => {
    const u = (r.u0 + r.u1) / 2;
    const v = (r.v0 + r.v1) / 2;
    return {
      kind: 'box',
      center: { x: o.x + u * c + v * s, y: o.y + (y0 + y1) / 2, z: o.z - u * s + v * c },
      rotation,
      size: { x: r.u1 - r.u0, y: y1 - y0, z: r.v1 - r.v0 },
    };
  };
  const slabs = rectangles(
    points.map((p) => ({
      u: (p.x - o.x) * c - (p.z - o.z) * s,
      v: (p.x - o.x) * s + (p.z - o.z) * c,
    })),
  );
  const out = slabs.map((r) => box(r, 0, b.eavesM));
  if (b.roof === 'gabled') {
    const rise = (b.heightM - b.eavesM) / ROOF_STEPS;
    for (const r of slabs) {
      for (let k = 0; k < ROOF_STEPS; k++) {
        const inset = ((r.v1 - r.v0) / 2) * ((k + 0.5) / ROOF_STEPS);
        const y = b.eavesM + k * rise;
        out.push(box({ ...r, v0: r.v0 + inset, v1: r.v1 - inset }, y, y + rise));
      }
    }
  }
  return out;
}

interface Bounded {
  readonly obstacle: Obstacle;
  readonly min: Vec3;
  readonly max: Vec3;
}

const bounded = (list: readonly Obstacle[]): readonly Bounded[] =>
  list.map((obstacle) => ({ obstacle, ...obstacleBounds(obstacle) }));

/** Past this a position is no place on the map (a body that diverged), m. */
const FAR_M = 1e6;

/**
 * The obstacles of the map. Outside the terrain guard's features (debris far from the aircraft)
 * there are none.
 */
export function mapObstacles(
  terrain: Pick<Terrain, 'buildingsNear'>,
  trees: Pick<MapTrees, 'near'>,
): ObstacleField {
  const cache = new WeakMap<object, readonly Bounded[]>();
  const shapes = <T extends object>(of: T, make: (of: T) => Obstacle[]): readonly Bounded[] => {
    let list = cache.get(of);
    if (list === undefined) {
      list = bounded(make(of));
      cache.set(of, list);
    }
    return list;
  };
  return {
    near(min, max) {
      const x = (min.x + max.x) / 2;
      const z = (min.z + max.z) / 2;
      const radiusM = Math.hypot(max.x - min.x, max.z - min.z) / 2;
      // NaN fails the comparison
      if (!(Math.abs(x) + Math.abs(z) + Math.abs(min.y) + radiusM < FAR_M)) {
        return [];
      }
      let buildings: readonly Building[];
      try {
        buildings = terrain.buildingsNear({ x, y: 0, z }, radiusM);
      } catch (error) {
        if (error instanceof UsfError && error.code === 'terrain/outside-guard') {
          return [];
        }
        throw error;
      }
      const found: Obstacle[] = [];
      const add = (list: readonly Bounded[]): void => {
        for (const b of list) {
          if (
            b.min.x <= max.x &&
            b.max.x >= min.x &&
            b.min.y <= max.y &&
            b.max.y >= min.y &&
            b.min.z <= max.z &&
            b.max.z >= min.z
          ) {
            found.push(b.obstacle);
          }
        }
      };
      for (const b of buildings) {
        add(shapes(b, buildingObstacles));
      }
      for (const t of trees.near(x, z, radiusM)) {
        add(shapes(t, treeObstacles));
      }
      return found;
    },
  };
}
