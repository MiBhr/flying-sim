import {
  type ComposedTile,
  createSyntheticTileset,
  LAND_COVER,
  parseTilesetManifest,
  type TileKey,
  tileAt,
  tileBounds,
} from '@usf/terrain';
import { describe, expect, it } from 'vitest';
import { featureTile, type HandFeature } from './feature-tile.test-helpers.js';
import { FIELD_LOCATION } from './home.js';
import { locationToWorld } from './terrain.js';
import { ClearMask, WoodTrees } from './woods.js';

const HOME = [FIELD_LOCATION.latitudeDeg, FIELD_LOCATION.longitudeDeg] as const;
const PATCH = tileAt(...HOME, 15);
const FEATURES = tileAt(...HOME, 12);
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
const COLUMNS = 1024;

/** Woods over a map whose land cover is `classAt` (cell column and row of the tile of level 11). */
function woods(
  classAt: (i: number, j: number) => number,
  features: readonly HandFeature[] = [],
  loaded = { ground: true, features: true },
): WoodTrees {
  const landCover = Uint8Array.from({ length: COLUMNS * COLUMNS }, (_, n) =>
    classAt(n % COLUMNS, Math.floor(n / COLUMNS)),
  );
  return new WoodTrees(
    {
      tileset,
      composedTile: (key) =>
        loaded.ground
          ? ({ key, landCover, landCoverColumns: COLUMNS } as unknown as ComposedTile)
          : undefined,
      featureTile: (k) => {
        const here = k.x === FEATURES.x && k.y === FEATURES.y;
        return loaded.features ? featureTile(k, here ? features : []) : undefined;
      },
    },
    (x, z) => 0.01 * x - 0.02 * z,
  );
}
const wooded = () => LAND_COVER.trees;

/** World corners of the patch. */
const box = (key: TileKey) => {
  const b = tileBounds(key);
  return { nw: locationToWorld(b.northDeg, b.westDeg), se: locationToWorld(b.southDeg, b.eastDeg) };
};
/** Place in the feature tile (its units) of a place in the patch, 0…1. */
const inTile = (u: number, v: number): [number, number] => [
  Math.round(((PATCH.x / 8 - FEATURES.x + u / 8 - 0.5) * 32768) as number),
  Math.round(((PATCH.y / 8 - FEATURES.y + v / 8 - 0.5) * 32768) as number),
];

describe('WoodTrees', () => {
  it('fills a wood with trees of plausible size, standing on the ground', () => {
    const { nw, se } = box(PATCH);
    const trees = woods(wooded).tile(PATCH)?.trees ?? [];
    const hectares = ((se.x - nw.x) * (se.z - nw.z)) / 1e4;
    expect(trees.length / hectares).toBeGreaterThan(130);
    expect(trees.length / hectares).toBeLessThan(160);
    for (const t of trees) {
      expect(t.x).toBeGreaterThan(nw.x - 1);
      expect(t.x).toBeLessThan(se.x + 1);
      expect(t.z).toBeGreaterThan(nw.z - 1);
      expect(t.z).toBeLessThan(se.z + 1);
      expect(Math.abs(t.y - (0.01 * t.x - 0.02 * t.z))).toBeLessThan(0.3);
      expect(t.heightM).toBeGreaterThan(9);
      expect(t.heightM).toBeLessThanOrEqual(26);
      expect(t.crownM).toBeLessThan(16);
    }
  });

  it('plants the same trees whatever was asked before', () => {
    const a = woods(wooded);
    const b = woods(wooded);
    a.tile({ ...PATCH, x: PATCH.x + 1 });
    expect(a.tile(PATCH)?.trees).toEqual(b.tile(PATCH)?.trees);
  });

  it('leaves open land open, and plants only where the class is trees', () => {
    expect(woods(() => LAND_COVER.grassland).tile(PATCH)?.trees).toEqual([]);
    // the western half of every 8 cells
    const half = woods((i) => (i % 8 < 4 ? LAND_COVER.trees : LAND_COVER.cropland)).tile(PATCH);
    const all = woods(wooded).tile(PATCH);
    const share = (half?.trees.length ?? 0) / (all?.trees.length ?? 1);
    expect(share).toBeGreaterThan(0.4);
    expect(share).toBeLessThan(0.6);
    expect(half?.casters.length).toBeGreaterThan(0);
    expect(all?.casters.length).toBeLessThan((all?.trees.length ?? 0) / 10);
  });

  it('keeps off roads and out of houses', () => {
    const road: HandFeature = {
      layer: 'roads',
      kind: 'tertiary',
      geometry: 'line',
      sizeM: 6,
      points: [inTile(-0.1, 0.5), inTile(1.1, 0.5)],
    };
    const house: HandFeature = {
      layer: 'buildings',
      kind: 'house',
      geometry: 'area',
      points: [inTile(0.4, 0.1), inTile(0.6, 0.1), inTile(0.6, 0.3), inTile(0.4, 0.3)],
    };
    const { nw, se } = box(PATCH);
    const trees = woods(wooded, [road, house]).tile(PATCH)?.trees ?? [];
    expect(trees.length).toBeGreaterThan(1000);
    const middle = (nw.z + se.z) / 2;
    for (const t of trees) {
      expect(Math.abs(t.z - middle)).toBeGreaterThan(3);
      const u = (t.x - nw.x) / (se.x - nw.x);
      const v = (t.z - nw.z) / (se.z - nw.z);
      expect(u > 0.4 && u < 0.6 && v > 0.1 && v < 0.3).toBe(false);
    }
  });

  it('waits for the ground and the map', () => {
    const loaded = { ground: false, features: false };
    const w = woods(wooded, [], loaded);
    expect(w.tile(PATCH)).toBeUndefined();
    loaded.ground = true;
    expect(w.tile(PATCH)).toBeUndefined();
    loaded.features = true;
    expect(w.tile(PATCH)?.trees.length).toBeGreaterThan(1000);
  });

  it('names the patches the circle reaches, nearest first, and finds the trees near a point', () => {
    const w = woods(wooded);
    const { nw, se } = box(PATCH);
    const x = (nw.x + se.x) / 2;
    const z = (nw.z + se.z) / 2;
    expect(w.keysAround(x, z, 20)).toEqual([PATCH]);
    expect(w.keysAround(se.x - 5, z, 20)).toHaveLength(2);
    const many = w.keysAround(x, z, 2500);
    expect(many[0]).toEqual(PATCH);
    expect(many.length).toBeGreaterThan(80);
    expect(many.length).toBeLessThan(130);
    const near = w.near(x, z, 10);
    expect(near.length).toBeGreaterThan(5);
    for (const t of near) {
      expect(Math.hypot(t.x - x, t.z - z)).toBeLessThanOrEqual(22);
    }
  });
});

describe('ClearMask', () => {
  it('marks the inside of an area but not its hole', () => {
    const mask = new ClearMask(100, 100);
    mask.area([
      [
        [10, 10],
        [90, 10],
        [90, 90],
        [10, 90],
      ],
      [
        [40, 40],
        [60, 40],
        [60, 60],
        [40, 60],
      ],
    ]);
    expect(mask.has(20, 50)).toBe(true);
    expect(mask.has(50, 50)).toBe(false);
    expect(mask.has(5, 50)).toBe(false);
    expect(mask.has(-1, 50)).toBe(false);
  });
});
