// Trees round the airfields (src/airfields.ts) and across the country between them, so the pilot
// can judge height, speed and drift near the ground: field hedgerows, a tree line round each
// field, copses and single trees. Placement only (drawn by src/scenery-renderer.tsx);
// deterministic: the same seed always gives the same trees.
//
// No tree stands in a clear zone or reaches an approach or take-off surface
// (src/obstacle-limits.ts), on an apron or by a building. Each tree stands on the ground under it
// (src/terrain.ts for the map); the flight model meets it as an obstacle (src/flight/obstacles).

import { createRandom, type Random } from '@usf/core';
import { AIRFIELDS, type Airfield, obstacleLimitAt, toLocal, toWorld } from './airfields.js';
import { buildingFootprint, type GroundRect } from './buildings.js';
import { clearsSurfaces } from './obstacle-limits.js';

export type TreeKind = 'broadleaf' | 'conifer';

export interface Tree {
  readonly kind: TreeKind;
  readonly x: number;
  /** World height of the tree's base (the ground under it), m. */
  readonly y: number;
  readonly z: number;
  readonly heightM: number;
  /** Crown diameter, m. */
  readonly crownM: number;
  /** Turn about the vertical, rad, so the low-poly crowns differ. */
  readonly yawRad: number;
  /** 0 … 1: darker … lighter foliage. */
  readonly shade: number;
}

export interface TreeSpec {
  readonly seed: number;
  /** Trees stand within ±extent of the origin in x and z, m. */
  readonly extentM: number;
}

/** Trees over 20 km × 20 km round both fields; past it the fog thickens over open country. */
export const TREES: TreeSpec = { seed: 1918, extentM: 10000 };

/** Kept between a tree's crown and a building's walls, m. */
const BUILDING_MARGIN_M = 6;

function range(rng: Random, min: number, max: number): number {
  return min + (max - min) * rng.next();
}

function makeTree(rng: Random, x: number, z: number, conifer: boolean, sizes: SizeRange): Tree {
  const heightM = range(rng, sizes.minM, sizes.maxM);
  const kind: TreeKind = conifer ? 'conifer' : 'broadleaf';
  const crownM = heightM * (conifer ? range(rng, 0.32, 0.42) : range(rng, 0.55, 0.8));
  return {
    kind,
    x,
    y: 0,
    z,
    heightM,
    crownM,
    yawRad: range(rng, 0, 2 * Math.PI),
    shade: rng.next(),
  };
}

interface SizeRange {
  readonly minM: number;
  readonly maxM: number;
}

const HEDGE: SizeRange = { minM: 6, maxM: 15 };
const COPSE: SizeRange = { minM: 9, maxM: 22 };
const SINGLE: SizeRange = { minM: 7, maxM: 20 };

/** A line of trees from a to b, about every `spacingM`, with gaps. */
function treeLine(
  rng: Random,
  out: Tree[],
  a: { x: number; z: number },
  b: { x: number; z: number },
  spacingM: number,
): void {
  const length = Math.hypot(b.x - a.x, b.z - a.z);
  const n = Math.floor(length / spacingM);
  const ux = (b.x - a.x) / length;
  const uz = (b.z - a.z) / length;
  const conifers = rng.next() < 0.15;
  for (let i = 0; i <= n; i++) {
    const gap = rng.next() < 0.12;
    const along = i * spacingM + range(rng, -0.3, 0.3) * spacingM;
    const across = range(rng, -1.5, 1.5);
    const tree = makeTree(
      rng,
      a.x + ux * along - uz * across,
      a.z + uz * along + ux * across,
      conifers && rng.next() < 0.5,
      HEDGE,
    );
    if (!gap) {
      out.push(tree);
    }
  }
}

/** A copse: a round wood of `radiusM`, a tree for about every 80 m². */
function copse(rng: Random, out: Tree[], x: number, z: number, radiusM: number): void {
  const n = Math.round((Math.PI * radiusM * radiusM) / 80);
  const coniferShare = rng.next() < 0.4 ? range(rng, 0.3, 0.9) : 0;
  for (let i = 0; i < n; i++) {
    // uniform over the disc, thinner toward the edge
    const r = radiusM * Math.sqrt(rng.next()) * range(rng, 0.85, 1);
    const a = range(rng, 0, 2 * Math.PI);
    out.push(
      makeTree(rng, x + r * Math.cos(a), z + r * Math.sin(a), rng.next() < coniferShare, COPSE),
    );
  }
}

/** Grid lines from −extent to +extent, 350–750 m apart. */
function fieldLines(rng: Random, extentM: number): number[] {
  const lines: number[] = [];
  for (let v = -extentM + range(rng, 0, 400); v < extentM; v += range(rng, 350, 750)) {
    lines.push(v);
  }
  return lines;
}

function inRect(r: GroundRect, x: number, z: number, marginM: number): boolean {
  return (
    x >= r.minX - marginM && x <= r.maxX + marginM && z >= r.minZ - marginM && z <= r.maxZ + marginM
  );
}

/**
 * The trees, from `spec.seed`: hedgerows along some edges of a grid of fields, a tree line round
 * each airfield, copses and single trees, near the airfields more densely. A tree is kept only
 * where it clears every airfield's obstacle surfaces, aprons and buildings.
 */
export function placeTrees(
  spec: TreeSpec,
  airfields: readonly Airfield[],
  ground: (x: number, z: number) => number = () => 0,
): Tree[] {
  const rng = createRandom(spec.seed);
  const e = spec.extentM;
  const candidates: Tree[] = [];

  for (const a of airfields) {
    const w = (lx: number, lz: number) => toWorld(a, lx, lz);
    const { nearEndZ, lengthM } = a.runway;
    const midZ = nearEndZ - lengthM / 2;
    // the boundary hedge, round the strip well outside the clear zone
    const bx = a.surfaces.clearHalfWidthM + 185;
    const bNear = nearEndZ + 650;
    const bFar = nearEndZ - lengthM - 650;
    treeLine(rng, candidates, w(-bx, bNear), w(-bx, bFar), 11);
    treeLine(rng, candidates, w(bx, bNear), w(bx, bFar), 11);
    treeLine(rng, candidates, w(-bx, bNear), w(bx, bNear), 11);
    treeLine(rng, candidates, w(-bx, bFar), w(bx, bFar), 11);
    // a ring of copses and single trees round it
    for (let i = 0; i < 12; i++) {
      const t = (i / 12) * 2 * Math.PI + range(rng, -0.2, 0.2);
      const r = range(rng, 500, 1500);
      const p = w(r * Math.cos(t), midZ + r * Math.sin(t));
      copse(rng, candidates, p.x, p.z, range(rng, 20, 60));
    }
    for (let i = 0; i < 150; i++) {
      const t = range(rng, 0, 2 * Math.PI);
      const r = range(rng, 150, 1200);
      const p = w(r * Math.cos(t), midZ + r * Math.sin(t));
      candidates.push(makeTree(rng, p.x, p.z, false, SINGLE));
    }
  }

  // hedgerows: some edges of a grid of fields
  const xs = fieldLines(rng, e);
  const zs = fieldLines(rng, e);
  for (const x of xs) {
    for (let j = 1; j < zs.length; j++) {
      if (rng.next() < 0.2) {
        treeLine(
          rng,
          candidates,
          { x, z: zs[j - 1] ?? 0 },
          { x, z: zs[j] ?? 0 },
          range(rng, 13, 19),
        );
      }
    }
  }
  for (const z of zs) {
    for (let i = 1; i < xs.length; i++) {
      if (rng.next() < 0.2) {
        treeLine(
          rng,
          candidates,
          { x: xs[i - 1] ?? 0, z },
          { x: xs[i] ?? 0, z },
          range(rng, 13, 19),
        );
      }
    }
  }

  // copses: about one per 2 km²; single trees: about 4 per km²
  const copses = Math.round(((2 * e) / 1000) ** 2 / 2);
  for (let i = 0; i < copses; i++) {
    copse(rng, candidates, range(rng, -e, e), range(rng, -e, e), range(rng, 25, 90));
  }
  const singles = Math.round(((2 * e) / 1000) ** 2 * 4);
  for (let i = 0; i < singles; i++) {
    candidates.push(makeTree(rng, range(rng, -e, e), range(rng, -e, e), rng.next() < 0.2, SINGLE));
  }

  const limitAt = (x: number, z: number) => obstacleLimitAt(airfields, x, z);
  const keepOuts = airfields.map((a) => ({
    a,
    aprons: a.aprons,
    footprints: a.buildings.map(buildingFootprint),
  }));
  const kept = candidates.filter((t) => {
    const radius = t.crownM / 2;
    if (Math.abs(t.x) > e || Math.abs(t.z) > e) {
      return false;
    }
    // the surfaces are heights above GROUND_LEVEL (0): the tree's top is its base plus its height
    if (!clearsSurfaces(limitAt, t.x, t.z, radius, ground(t.x, t.z) + t.heightM)) {
      return false;
    }
    return keepOuts.every(({ a, aprons, footprints }) => {
      const p = toLocal(a, t.x, t.z);
      return (
        !aprons.some((r) => inRect(r, p.x, p.z, radius)) &&
        !footprints.some((r) => inRect(r, p.x, p.z, radius + BUILDING_MARGIN_M))
      );
    });
  });
  return kept.map((t) => ({ ...t, y: ground(t.x, t.z) }));
}

let mapTreesCache: readonly Tree[] | undefined;
let mapGround: (x: number, z: number) => number = () => 0;

/**
 * The ground the map's trees stand on (world height under (x, z), m); flat at 0 until set. Set it
 * once the terrain round the trees is resident, before the first `mapTrees()`.
 */
export function setMapGround(ground: (x: number, z: number) => number): void {
  if (mapTreesCache !== undefined) {
    throw new Error('flying-sim: setMapGround after the map trees were placed');
  }
  mapGround = ground;
}

/** The trees of the map (TREES round AIRFIELDS), placed once and shared by the view and the HUD map. */
export function mapTrees(): readonly Tree[] {
  mapTreesCache ??= placeTrees(TREES, AIRFIELDS, mapGround);
  return mapTreesCache;
}

/** Trees grouped by square tiles of `tileM`, so each tile's mesh is culled on its own. */
export function treeTiles(trees: readonly Tree[], tileM: number): Tree[][] {
  const tiles = new Map<string, Tree[]>();
  for (const t of trees) {
    const key = `${Math.floor(t.x / tileM)},${Math.floor(t.z / tileM)}`;
    const tile = tiles.get(key);
    if (tile === undefined) {
      tiles.set(key, [t]);
    } else {
      tile.push(t);
    }
  }
  return [...tiles.values()];
}
