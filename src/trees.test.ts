import {
  createSyntheticTileset,
  parseTilesetManifest,
  type TileKey,
  tileAt,
  tileBounds,
} from '@usf/terrain';
import { describe, expect, it } from 'vitest';
import { featureTile, type HandFeature } from './feature-tile.test-helpers.js';
import { FIELD_LOCATION } from './home.js';
import { locationToWorld } from './terrain.js';
import { MapTrees } from './trees.js';

const KEY = tileAt(FIELD_LOCATION.latitudeDeg, FIELD_LOCATION.longitudeDeg, 12);
const relief = createSyntheticTileset({
  seed: 1,
  bounds: { westDeg: 15, southDeg: 50, eastDeg: 17, northDeg: 52 },
  maxLevel: 11,
  simulationLevel: 11,
}).manifest;
const tileset = parseTilesetManifest({
  ...relief,
  layers: { ...relief.layers, features: { path: 'f/{level}/{x}/{y}.usfv', level: 12 } },
});

const point = (kind: string, x: number, y: number, sizeM = 0): HandFeature => ({
  layer: 'trees',
  kind,
  geometry: 'point',
  sizeM,
  points: [[x, y]],
});

function mapTrees(features: readonly HandFeature[], loaded = { ground: true }): MapTrees {
  const same = (k: TileKey) => k.x === KEY.x && k.y === KEY.y;
  return new MapTrees(
    {
      tileset,
      featureTile: (k) => (same(k) ? featureTile(k, features) : undefined),
      buildingBases: () => (loaded.ground ? new Float32Array(0) : undefined),
    },
    (x, z) => 0.01 * x - 0.02 * z,
  );
}

describe('MapTrees', () => {
  it('stands every mapped tree at its place, on the ground there', () => {
    const tile = mapTrees([
      point('broadleaved', 0, 0, 12.5),
      point('needleleaved', -16384, -16384),
    ]).tile(KEY);
    const [middle, corner] = tile?.trees ?? [];
    const b = tileBounds(KEY);
    const nw = locationToWorld(b.northDeg, b.westDeg);
    const mid = locationToWorld((b.northDeg + b.southDeg) / 2, (b.westDeg + b.eastDeg) / 2);
    expect(middle).toMatchObject({ kind: 'broadleaf', heightM: 12.5 });
    expect(middle?.x).toBeCloseTo(mid.x, 6);
    expect(middle?.z).toBeCloseTo(mid.z, 6);
    expect(corner).toMatchObject({ kind: 'conifer' });
    expect(corner?.x).toBeCloseTo(nw.x, 6);
    expect(corner?.z).toBeCloseTo(nw.z, 6);
    expect(corner?.y).toBeCloseTo(0.01 * nw.x - 0.02 * nw.z, 6);
  });

  it('assumes a plausible size and leaf for a tree mapped without them, always the same', () => {
    const features = Array.from({ length: 400 }, (_, i) => point('unknown', i * 37, i * 11));
    const a = mapTrees(features).tile(KEY)?.trees ?? [];
    expect(mapTrees(features).tile(KEY)?.trees).toEqual(a);
    expect(a).toHaveLength(400);
    const broad = a.filter((t) => t.kind === 'broadleaf').length;
    expect(broad).toBeGreaterThan(300);
    expect(broad).toBeLessThan(380);
    for (const t of a) {
      expect(t.heightM).toBeGreaterThanOrEqual(8);
      expect(t.heightM).toBeLessThanOrEqual(20);
      expect(t.crownM).toBeGreaterThan(2);
      expect(t.crownM).toBeLessThanOrEqual(24);
    }
    expect(new Set(a.map((t) => t.heightM)).size).toBeGreaterThan(300);
  });

  it('has no trees in a tile until the ground under it is loaded, and then has them', () => {
    const loaded = { ground: false };
    const trees = mapTrees([point('unknown', 0, 0)], loaded);
    expect(trees.tile(KEY)).toBeUndefined();
    loaded.ground = true;
    expect(trees.tile(KEY)?.trees).toHaveLength(1);
  });

  it('near: the trees that can reach the circle, also from the next tile', () => {
    const trees = mapTrees([point('unknown', -16384, 0), point('unknown', 0, 0)]);
    const edge = trees.tile(KEY)?.trees[0];
    if (edge === undefined) {
      throw new Error('tree');
    }
    // the point asked about lies in the tile to the west
    expect(trees.near(edge.x - 8, edge.z, 2)).toEqual([edge]);
    expect(trees.near(edge.x - 60, edge.z, 2)).toEqual([]);
  });
});
