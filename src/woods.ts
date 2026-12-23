// The trees of the woods: the map has the woods as an area (land-cover class of about 10 m), not
// the single trees, so where each stands is made up here, always the same for the same map. They
// stand on a loose grid wherever the class is trees or shrubs, and keep off the mapped roads,
// railways, waters, runways and buildings. Assumed, as no source we have says it: how densely they
// grow, how tall they are, and which stands are conifers (more of them higher up).
//
// The same trees for the view (src/tree-renderer.tsx) and the obstacles (src/flight/obstacles).
// To be replaced by USF's vegetation layer (stage 10f).

import {
  FEATURE_UNITS,
  type FeatureSet,
  type FeatureTile,
  LAND_COVER,
  type Terrain,
  type TileKey,
  tileAt,
  tileBounds,
  tileSpanDeg,
} from '@usf/terrain';
import { locationToWorld, worldToLocation } from './terrain.js';
import { TreeGrid } from './tree-lod.js';
import {
  CROWN_REACH_M,
  chance,
  type Tree,
  type TreeSource,
  type TreeTile,
  treesNear,
} from './trees.js';

/** Woods are planted and drawn by tiles of this level: about 610 m north–south, 385 m east–west. */
const PATCH_LEVEL = 15;
/** One tree stands in every square of this side, m: about 150 a hectare, crowns just touching. */
const SPACING_M = 8;
/** Squares of the ground heights taken across a patch (the terrain's own samples are 38 m apart). */
const GROUND_CELLS = 16;
/** Side of a cell of the mask of places without trees, m. */
const MASK_M = 2;
/** Patches kept in memory; the ones not used for longest go first. */
const KEPT = 220;
/** The trees stand this deep in the ground, m: hides the gap on a slope. */
const SUNK_M = 0.2;

interface Growth {
  /** Share of the squares with a tree. */
  readonly fill: number;
  /** Height of a tree, m, and its crown's diameter as a part of it. */
  readonly height: readonly [number, number];
  readonly crown: readonly [number, number];
}

const BROADLEAF: Growth = { fill: 0.94, height: [13, 22], crown: [0.42, 0.56] };
const CONIFER: Growth = { fill: 0.97, height: [16, 26], crown: [0.33, 0.43] };
const SHRUB: Growth = { fill: 0.4, height: [2.5, 6], crown: [0.8, 1.1] };

/** How far trees keep from the edge of what the map has there, m. */
const CLEAR_M: Readonly<Record<string, number>> = {
  roads: 1.5,
  rail: 5,
  waterways: 1,
  water: 1,
  aeroways: 15,
  buildings: 3,
};

const between = ([a, b]: readonly [number, number], t: number): number => a + (b - a) * t;
const smooth = (a: number, b: number, t: number): number => {
  const s = Math.min(1, Math.max(0, (t - a) / (b - a)));
  return s * s * (3 - 2 * s);
};

/** The places of a patch where the map has something else than woods. */
export class ClearMask {
  private readonly columns: number;
  private readonly rows: number;
  private readonly cells: Uint8Array;

  constructor(
    readonly widthM: number,
    readonly lengthM: number,
  ) {
    this.columns = Math.ceil(widthM / MASK_M);
    this.rows = Math.ceil(lengthM / MASK_M);
    this.cells = new Uint8Array(this.columns * this.rows);
  }

  has(xM: number, yM: number): boolean {
    const i = Math.floor(xM / MASK_M);
    const j = Math.floor(yM / MASK_M);
    return (
      i >= 0 &&
      j >= 0 &&
      i < this.columns &&
      j < this.rows &&
      this.cells[j * this.columns + i] === 1
    );
  }

  /** Everything within `r` of the segment a–b. */
  line(ax: number, ay: number, bx: number, by: number, r: number): void {
    const i0 = Math.max(0, Math.floor((Math.min(ax, bx) - r) / MASK_M));
    const i1 = Math.min(this.columns - 1, Math.floor((Math.max(ax, bx) + r) / MASK_M));
    const j0 = Math.max(0, Math.floor((Math.min(ay, by) - r) / MASK_M));
    const j1 = Math.min(this.rows - 1, Math.floor((Math.max(ay, by) + r) / MASK_M));
    const dx = bx - ax;
    const dy = by - ay;
    const d2 = dx * dx + dy * dy;
    for (let j = j0; j <= j1; j++) {
      for (let i = i0; i <= i1; i++) {
        const px = (i + 0.5) * MASK_M - ax;
        const py = (j + 0.5) * MASK_M - ay;
        const t = d2 === 0 ? 0 : Math.min(1, Math.max(0, (px * dx + py * dy) / d2));
        if ((px - t * dx) ** 2 + (py - t * dy) ** 2 <= r * r) {
          this.cells[j * this.columns + i] = 1;
        }
      }
    }
  }

  /** The inside of an area (even–odd over all its rings). */
  area(rings: readonly (readonly (readonly [number, number])[])[]): void {
    for (let j = 0; j < this.rows; j++) {
      const y = (j + 0.5) * MASK_M;
      const cuts: number[] = [];
      for (const ring of rings) {
        ring.forEach(([ax, ay], n) => {
          const [bx, by] = ring[(n + 1) % ring.length] ?? [ax, ay];
          if (ay > y !== by > y) {
            cuts.push(ax + ((y - ay) / (by - ay)) * (bx - ax));
          }
        });
      }
      cuts.sort((a, b) => a - b);
      for (let c = 0; c + 1 < cuts.length; c += 2) {
        const from = Math.max(0, Math.ceil((cuts[c] ?? 0) / MASK_M - 0.5));
        const to = Math.min(this.columns - 1, Math.floor((cuts[c + 1] ?? 0) / MASK_M - 0.5));
        this.cells.fill(1, j * this.columns + from, j * this.columns + Math.max(from, to + 1));
      }
    }
  }
}

/** Marks what the map has in a patch; `u0`, `v0`, `share`: the patch's place in the feature tile. */
function clearFeatures(
  mask: ClearMask,
  tile: FeatureTile,
  u0: number,
  v0: number,
  share: number,
): void {
  const at = (set: FeatureSet, p: number): [number, number] => [
    (((set.x[p] ?? 0) / FEATURE_UNITS + 0.5 - u0) / share) * mask.widthM,
    (((set.y[p] ?? 0) / FEATURE_UNITS + 0.5 - v0) / share) * mask.lengthM,
  ];
  for (const [layer, clear] of Object.entries(CLEAR_M)) {
    const set = tile.layers[layer as keyof typeof tile.layers];
    for (let f = 0; f < (set?.count ?? 0); f++) {
      if (set === undefined || set.geometry[f] === 3) {
        continue;
      }
      const isArea = set.geometry[f] === 2;
      const r = clear + (isArea ? 0 : (set.sizeM[f] ?? 0) / 2);
      const rings: [number, number][][] = [];
      const low = [Number.POSITIVE_INFINITY, Number.POSITIVE_INFINITY];
      const high = [Number.NEGATIVE_INFINITY, Number.NEGATIVE_INFINITY];
      for (let k = set.ringStart[f] ?? 0; k < (set.ringStart[f + 1] ?? 0); k++) {
        const ring: [number, number][] = [];
        for (let p = set.pointStart[k] ?? 0; p < (set.pointStart[k + 1] ?? 0); p++) {
          const [x, y] = at(set, p);
          ring.push([x, y]);
          low[0] = Math.min(low[0] ?? 0, x);
          low[1] = Math.min(low[1] ?? 0, y);
          high[0] = Math.max(high[0] ?? 0, x);
          high[1] = Math.max(high[1] ?? 0, y);
        }
        rings.push(ring);
      }
      if (
        (low[0] ?? 0) > mask.widthM + r ||
        (low[1] ?? 0) > mask.lengthM + r ||
        (high[0] ?? 0) < -r ||
        (high[1] ?? 0) < -r
      ) {
        continue;
      }
      if (isArea) {
        mask.area(rings);
      }
      for (const ring of rings) {
        for (let p = 0; p + (isArea ? 0 : 1) < ring.length; p++) {
          const a = ring[p] ?? [0, 0];
          const b = ring[(p + 1) % ring.length] ?? a;
          mask.line(a[0], a[1], b[0], b[1], r);
        }
      }
    }
  }
}

/** Smooth 0 … 1 over the map, one value every quarter of a patch (about 150 m). */
function stand(key: TileKey, u: number, v: number, salt: number): number {
  const x = 4 * (key.x + u);
  const y = 4 * (key.y + v);
  const i = Math.floor(x);
  const j = Math.floor(y);
  const s = smooth(0, 1, x - i);
  const t = smooth(0, 1, y - j);
  const at = (di: number, dj: number): number =>
    chance(i + di, j + dj, { level: 0, x: 0, y: 0 }, salt);
  return between([between([at(0, 0), at(1, 0)], s), between([at(0, 1), at(1, 1)], s)], t);
}

/** What the woods need of the terrain. */
export type WoodTerrain = Pick<Terrain, 'tileset' | 'composedTile' | 'featureTile'>;

const inside = (u: number): number => Math.min(1 - 1e-4, Math.max(1e-4, u));

const parent = (key: TileKey, level: number): TileKey => ({
  level,
  x: key.x >> (key.level - level),
  y: key.y >> (key.level - level),
});

export class WoodTrees implements TreeSource {
  /** In the order they were last used. */
  private readonly patches = new Map<string, TreeTile>();

  constructor(
    private readonly terrain: WoodTerrain,
    private readonly groundHeight: (x: number, z: number) => number,
  ) {}

  /** Keys of the patches that reach within `radiusM` of (x, z), nearest first. */
  keysAround(x: number, z: number, radiusM: number): TileKey[] {
    const nw = worldToLocation({ x: x - radiusM, y: 0, z: z - radiusM });
    const se = worldToLocation({ x: x + radiusM, y: 0, z: z + radiusM });
    const a = tileAt(nw.latitudeDeg, nw.longitudeDeg, PATCH_LEVEL);
    const b = tileAt(se.latitudeDeg, se.longitudeDeg, PATCH_LEVEL);
    const span = tileSpanDeg(PATCH_LEVEL);
    const perColumn = ((2 * radiusM) / (se.longitudeDeg - nw.longitudeDeg)) * span;
    const perRow = ((2 * radiusM) / (nw.latitudeDeg - se.latitudeDeg)) * span;
    const ox = (nw.longitudeDeg + 180) / span;
    const oy = (90 - nw.latitudeDeg) / span;
    const found: { key: TileKey; d: number }[] = [];
    for (let j = a.y; j <= b.y; j++) {
      for (let i = a.x; i <= b.x; i++) {
        // from the middle of the circle to the nearest point of the patch
        const cx = (i + 0.5 - ox) * perColumn - radiusM;
        const cy = (j + 0.5 - oy) * perRow - radiusM;
        const d = Math.hypot(
          Math.max(0, Math.abs(cx) - perColumn / 2),
          Math.max(0, Math.abs(cy) - perRow / 2),
        );
        if (d <= radiusM) {
          found.push({ key: { level: PATCH_LEVEL, x: i, y: j }, d: Math.hypot(cx, cy) });
        }
      }
    }
    return found.sort((p, q) => p.d - q.d).map((p) => p.key);
  }

  /** The trees of a patch; undefined until the map and the ground under it are loaded. */
  tile(key: TileKey): TreeTile | undefined {
    const id = `${key.x},${key.y}`;
    const known = this.patches.get(id);
    if (known !== undefined) {
      this.patches.delete(id);
      this.patches.set(id, known);
      return known;
    }
    const made = this.plant(key);
    if (made !== undefined) {
      this.patches.set(id, made);
      if (this.patches.size > KEPT) {
        const oldest = this.patches.keys().next().value;
        if (oldest !== undefined) {
          this.patches.delete(oldest);
        }
      }
    }
    return made;
  }

  private plant(key: TileKey): TreeTile | undefined {
    const { terrain } = this;
    const { simulationLevel, layers } = terrain.tileset;
    const ground = terrain.composedTile(parent(key, simulationLevel));
    if (ground === undefined) {
      return undefined;
    }
    const level = layers.features?.level;
    const features = level === undefined ? undefined : terrain.featureTile(parent(key, level));
    if (level !== undefined && features === undefined) {
      return undefined;
    }

    // the classes under the patch
    const columns = ground.landCoverColumns;
    const part = 2 ** (simulationLevel - key.level);
    const u0 = key.x * part - Math.floor(key.x * part);
    const v0 = key.y * part - Math.floor(key.y * part);
    const classAt = (u: number, v: number): number => {
      const i = Math.min(columns - 1, Math.max(0, Math.floor((u0 + u * part) * columns)));
      const j = Math.min(columns - 1, Math.max(0, Math.floor((v0 + v * part) * columns)));
      return ground.landCover[j * columns + i] ?? LAND_COVER.noData;
    };
    const cell = 1 / (part * columns);
    let any = false;
    for (let v = cell / 2; v < 1 && !any; v += cell) {
      for (let u = cell / 2; u < 1 && !any; u += cell) {
        const c = classAt(u, v);
        any = c === LAND_COVER.trees || c === LAND_COVER.shrubland;
      }
    }
    const trees: Tree[] = [];
    const casters: Tree[] = [];
    if (!any) {
      return { key, trees, casters, grid: new TreeGrid(trees) };
    }

    // the patch on the world: straight between its corners is exact to centimetres
    const b = tileBounds(key);
    const nw = locationToWorld(b.northDeg, b.westDeg);
    const ne = locationToWorld(b.northDeg, b.eastDeg);
    const sw = locationToWorld(b.southDeg, b.westDeg);
    const se = locationToWorld(b.southDeg, b.eastDeg);
    const place = (u: number, v: number): { x: number; z: number } => ({
      x: between([between([nw.x, ne.x], u), between([sw.x, se.x], u)], v),
      z: between([between([nw.z, ne.z], u), between([sw.z, se.z], u)], v),
    });
    const widthM = Math.hypot(ne.x - nw.x, ne.z - nw.z);
    const lengthM = Math.hypot(sw.x - nw.x, sw.z - nw.z);
    const n = GROUND_CELLS + 1;
    const heights = Float64Array.from({ length: n * n }, (_, i) => {
      // just inside the patch: on its edge the ground could be asked of a tile not loaded yet
      const p = place(inside((i % n) / GROUND_CELLS), inside(Math.floor(i / n) / GROUND_CELLS));
      return this.groundHeight(p.x, p.z);
    });
    const heightAt = (u: number, v: number): number => {
      const i = Math.min(GROUND_CELLS - 1, Math.floor(u * GROUND_CELLS));
      const j = Math.min(GROUND_CELLS - 1, Math.floor(v * GROUND_CELLS));
      const s = u * GROUND_CELLS - i;
      const h = (di: number, dj: number): number => heights[(j + dj) * n + i + di] ?? 0;
      return between(
        [between([h(0, 0), h(1, 0)], s), between([h(0, 1), h(1, 1)], s)],
        v * GROUND_CELLS - j,
      );
    };
    const middle = place(0.5, 0.5);
    const altitudeM = worldToLocation({ ...middle, y: heightAt(0.5, 0.5) }).altitudeM;

    const mask = new ClearMask(widthM, lengthM);
    if (features !== undefined && level !== undefined) {
      const share = 2 ** (level - key.level);
      const fu = key.x * share - Math.floor(key.x * share);
      const fv = key.y * share - Math.floor(key.y * share);
      clearFeatures(mask, features, fu, fv, share);
    }

    const across = Math.max(1, Math.round(widthM / SPACING_M));
    const along = Math.max(1, Math.round(lengthM / SPACING_M));
    for (let j = 0; j < along; j++) {
      for (let i = 0; i < across; i++) {
        const u = (i + 0.12 + 0.76 * chance(i, j, key, 11)) / across;
        const v = (j + 0.12 + 0.76 * chance(i, j, key, 12)) / along;
        const c = classAt(u, v);
        const shrub = c === LAND_COVER.shrubland;
        if ((c !== LAND_COVER.trees && !shrub) || mask.has(u * widthM, v * lengthM)) {
          continue;
        }
        // stands of one kind with a mixed border; above about 700 m nearly all are conifers
        const conifers = smooth(0.3, 0.75, stand(key, u, v, 21) + (altitudeM - 420) / 1100);
        const conifer = !shrub && chance(i, j, key, 13) < conifers;
        const growth = shrub ? SHRUB : conifer ? CONIFER : BROADLEAF;
        if (chance(i, j, key, 14) >= growth.fill) {
          continue;
        }
        const edge =
          !shrub &&
          (classAt(u - cell, v) !== c ||
            classAt(u + cell, v) !== c ||
            classAt(u, v - cell) !== c ||
            classAt(u, v + cell) !== c);
        // the trees of a stand are about of an age, those at its edge lower and wider
        const age = 0.65 * stand(key, u, v, 22) + 0.35 * chance(i, j, key, 15);
        const heightM = between(growth.height, age) * (edge ? 0.75 : 1);
        const crownM = heightM * between(growth.crown, chance(i, j, key, 16)) * (edge ? 1.25 : 1);
        const tree: Tree = {
          kind: conifer ? 'conifer' : 'broadleaf',
          ...place(u, v),
          y: heightAt(u, v) - SUNK_M,
          heightM,
          crownM: Math.min(crownM, 2 * CROWN_REACH_M),
          yawRad: 2 * Math.PI * chance(i, j, key, 17),
          shade: 0.5 * stand(key, u, v, 23) + 0.5 * chance(i, j, key, 18),
          ...(shrub ? { bush: true } : {}),
        };
        trees.push(tree);
        if (edge || shrub) {
          casters.push(tree);
        }
      }
    }
    return { key, trees, casters, grid: new TreeGrid(trees) };
  }

  /** The planted trees any part of which can be within `radiusM` of (x, z). */
  near(x: number, z: number, radiusM: number): Tree[] {
    return treesNear(this, x, z, radiusM);
  }
}
