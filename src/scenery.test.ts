import { describe, expect, it } from 'vitest';
import { AIRFIELDS, obstacleLimitAt, toLocal, toWorld } from './airfields.js';
import { buildingFootprint } from './buildings.js';
import { placeTrees, TREES, type Tree, treeTiles } from './scenery.js';

const trees = placeTrees(TREES, AIRFIELDS);

describe('trees', () => {
  it('stand on the given ground; trees that would reach an approach on raised ground are left out', () => {
    const ground = (x: number, z: number) => 50 + 0.001 * x - 0.002 * z;
    const raised = placeTrees(TREES, AIRFIELDS, ground);
    expect(raised.length).toBeGreaterThan(0);
    for (const t of raised.slice(0, 500)) {
      expect(t.y).toBe(ground(t.x, t.z));
    }
    expect(raised.length).toBeLessThan(trees.length);
    expect(trees.every((t) => t.y === 0)).toBe(true);
  });

  it('deterministic: the same seed gives the same trees, another seed others', () => {
    expect(placeTrees(TREES, AIRFIELDS)).toEqual(trees);
    expect(placeTrees({ ...TREES, seed: TREES.seed + 1 }, AIRFIELDS)).not.toEqual(trees);
  });

  it('tens of thousands of trees, both kinds, within the extent', () => {
    expect(trees.length).toBeGreaterThan(20_000);
    expect(trees.length).toBeLessThan(80_000);
    expect(trees.some((t) => t.kind === 'conifer')).toBe(true);
    expect(trees.some((t) => t.kind === 'broadleaf')).toBe(true);
    const outside = trees.filter(
      (t) =>
        Math.abs(t.x) > TREES.extentM ||
        Math.abs(t.z) > TREES.extentM ||
        !(t.heightM > 0) ||
        !(t.crownM > 0),
    );
    expect(outside).toEqual([]);
  });

  it('no tree, crown included, reaches into any airfield’s clear zone or approach paths', () => {
    const offending = trees.filter((t) => {
      const r = t.crownM / 2;
      const rim = [0, 1, 2, 3, 4, 5, 6, 7].map((k) => (k * Math.PI) / 4);
      return [
        obstacleLimitAt(AIRFIELDS, t.x, t.z),
        ...rim.map((a) => obstacleLimitAt(AIRFIELDS, t.x + r * Math.cos(a), t.z + r * Math.sin(a))),
      ].some((limit) => limit < t.heightM);
    });
    expect(offending).toEqual([]);
  });

  it('no tree on an apron or within a few metres of a building', () => {
    const offending = trees.filter((t) =>
      AIRFIELDS.some((a) => {
        const p = toLocal(a, t.x, t.z);
        const c = t.crownM / 2;
        return [...a.aprons, ...a.buildings.map(buildingFootprint)].some(
          (r) => p.x > r.minX - c && p.x < r.maxX + c && p.z > r.minZ - c && p.z < r.maxZ + c,
        );
      }),
    );
    expect(offending).toEqual([]);
  });

  it('every airfield has trees round it for reference: within 300 m … 1.5 km of its centre', () => {
    for (const a of AIRFIELDS) {
      const c = toWorld(a, 0, a.runway.nearEndZ - a.runway.lengthM / 2);
      const near = trees.filter((t) => {
        const d = Math.hypot(t.x - c.x, t.z - c.z);
        return d > 300 && d < 1500;
      });
      expect(near.length, a.id).toBeGreaterThan(500);
    }
  });
});

describe('treeTiles', () => {
  it('every tree in exactly one tile, each tile within one square', () => {
    const tileM = 2000;
    const tiles = treeTiles(trees, tileM);
    expect(tiles.reduce((n, t) => n + t.length, 0)).toBe(trees.length);
    expect(new Set(tiles.flat()).size).toBe(trees.length);
    for (const tile of tiles) {
      const first = tile[0] as Tree;
      const ix = Math.floor(first.x / tileM);
      const iz = Math.floor(first.z / tileM);
      for (const t of tile) {
        expect(Math.floor(t.x / tileM)).toBe(ix);
        expect(Math.floor(t.z / tileM)).toBe(iz);
      }
    }
  });
});
