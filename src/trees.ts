// The trees of the map: single trees and tree rows as OpenStreetMap has them, read from the
// terrain's feature tiles. Where each stands is mapped; most carry no species or height, and then
// those are assumed here (from a hash of the place, so they never change).
//
// One source for the view (src/tree-renderer.tsx) and the obstacles (src/flight/obstacles).

import { FEATURE_UNITS, type Terrain, type TileKey, tileAt, tileBounds } from '@usf/terrain';
import { locationToWorld, worldToLocation } from './terrain.js';
import { TreeGrid } from './tree-lod.js';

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
  /** A bush: no trunk to hit. */
  readonly bush?: true;
}

/** Heights of trees mapped without one, m, and crown diameter as a part of the height: assumed. */
const SIZES: Readonly<Record<TreeKind, { height: [number, number]; crown: [number, number] }>> = {
  broadleaf: { height: [8, 17], crown: [0.55, 0.8] },
  conifer: { height: [9, 20], crown: [0.32, 0.42] },
};
/** Of the trees mapped without a leaf type, this part is taken as broadleaved (assumed). */
const BROADLEAF_PART = 0.85;
/** No crown reaches farther from its trunk, m. */
export const CROWN_REACH_M = 12;

/** 0 … 1 from a place in a tile and what it is for. */
export function chance(x: number, y: number, key: TileKey, salt: number): number {
  let h = Math.imul(x ^ Math.imul(y, 0x9e3779b1), 0x85ebca6b);
  h ^= Math.imul(key.x ^ Math.imul(key.y, 0xc2b2ae35) ^ salt, 0x27d4eb2f);
  h = Math.imul(h ^ (h >>> 15), 0x2c1b3c6d);
  h = Math.imul(h ^ (h >>> 12), 0x297a2d39);
  return ((h ^ (h >>> 15)) >>> 0) / 2 ** 32;
}

const between = ([a, b]: readonly [number, number], t: number): number => a + (b - a) * t;

/** What the trees need of the terrain. */
export type TreeTerrain = Pick<Terrain, 'tileset' | 'featureTile' | 'buildingBases'>;

export interface TreeTile {
  readonly key: TileKey;
  readonly trees: readonly Tree[];
  /** Those whose shadow falls on open ground. */
  readonly casters: readonly Tree[];
  readonly grid: TreeGrid;
}

/** Trees by tiles: the mapped ones here, those of the woods in src/woods.ts. */
export interface TreeSource {
  /** Keys of the tiles that reach within `radiusM` of (x, z). */
  keysAround(x: number, z: number, radiusM: number): TileKey[];
  /** The trees of a tile; undefined until what they need is loaded. */
  tile(key: TileKey): TreeTile | undefined;
  /** The loaded trees any part of which can be within `radiusM` of (x, z). */
  near(x: number, z: number, radiusM: number): Tree[];
}

/** The trees of several sources near a point, for the obstacles. */
export function treesOf(sources: readonly TreeSource[]): Pick<TreeSource, 'near'> {
  return { near: (x, z, radiusM) => sources.flatMap((s) => s.near(x, z, radiusM)) };
}

export class MapTrees implements TreeSource {
  private readonly tiles = new Map<string, TreeTile>();
  private readonly level: number | undefined;

  constructor(
    private readonly terrain: TreeTerrain,
    private readonly groundHeight: (x: number, z: number) => number,
  ) {
    this.level = terrain.tileset.layers.features?.level;
  }

  /** Keys of the tiles that reach within `radiusM` of (x, z). */
  keysAround(x: number, z: number, radiusM: number): TileKey[] {
    const { level } = this;
    if (level === undefined) {
      return [];
    }
    const nw = worldToLocation({ x: x - radiusM, y: 0, z: z - radiusM });
    const se = worldToLocation({ x: x + radiusM, y: 0, z: z + radiusM });
    const a = tileAt(nw.latitudeDeg, nw.longitudeDeg, level);
    const b = tileAt(se.latitudeDeg, se.longitudeDeg, level);
    const keys: TileKey[] = [];
    for (let j = a.y; j <= b.y; j++) {
      for (let i = a.x; i <= b.x; i++) {
        keys.push({ level, x: i, y: j });
      }
    }
    return keys;
  }

  /** The trees of a tile; undefined until its features and the ground under them are loaded. */
  tile(key: TileKey): TreeTile | undefined {
    const id = `${key.x},${key.y}`;
    const known = this.tiles.get(id);
    if (known !== undefined) {
      return known;
    }
    const tile = this.terrain.featureTile(key);
    // resident only with the simulation's ground under the tile, which the trees need as well
    if (tile === undefined || this.terrain.buildingBases(key) === undefined) {
      return undefined;
    }
    const trees: Tree[] = [];
    const set = tile.layers.trees;
    const bounds = tileBounds(key);
    const spanDeg = bounds.northDeg - bounds.southDeg;
    for (let i = 0; i < (set?.count ?? 0); i++) {
      const px = set?.x[i] ?? 0;
      const py = set?.y[i] ?? 0;
      const { x, z } = locationToWorld(
        bounds.northDeg - (py / FEATURE_UNITS + 0.5) * spanDeg,
        bounds.westDeg + (px / FEATURE_UNITS + 0.5) * spanDeg,
      );
      const mapped = tile.kinds[set?.kind[i] ?? 0];
      const kind: TreeKind =
        mapped === 'needleleaved' ||
        (mapped !== 'broadleaved' && chance(px, py, key, 1) >= BROADLEAF_PART)
          ? 'conifer'
          : 'broadleaf';
      const size = SIZES[kind];
      const heightM = set?.sizeM[i] || between(size.height, chance(px, py, key, 2));
      trees.push({
        kind,
        x,
        y: this.groundHeight(x, z),
        z,
        heightM,
        crownM: Math.min(heightM * between(size.crown, chance(px, py, key, 3)), 2 * CROWN_REACH_M),
        yawRad: 2 * Math.PI * chance(px, py, key, 4),
        shade: chance(px, py, key, 5),
      });
    }
    const made = { key, trees, casters: trees, grid: new TreeGrid(trees) };
    this.tiles.set(id, made);
    return made;
  }

  /** The loaded trees any part of which can be within `radiusM` of (x, z). */
  near(x: number, z: number, radiusM: number): Tree[] {
    return treesNear(this, x, z, radiusM);
  }
}

/** The loaded trees of a source any part of which can be within `radiusM` of (x, z). */
export function treesNear(source: TreeSource, x: number, z: number, radiusM: number): Tree[] {
  const r = radiusM + CROWN_REACH_M;
  const found: Tree[] = [];
  for (const key of source.keysAround(x, z, r)) {
    const tile = source.tile(key);
    for (const i of tile?.grid.near(x, z, r) ?? []) {
      const t = tile?.trees[i];
      if (t !== undefined) {
        found.push(t);
      }
    }
  }
  return found;
}
