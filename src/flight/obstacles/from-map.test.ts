import { quatRotateVec3, UsfError, type Vec3 } from '@usf/core';
import type { Building, RoofWing, Tree } from '@usf/terrain';
import { describe, expect, it } from 'vitest';
import type { Obstacle } from './field.js';
import { buildingObstacles, mapObstacles, treeObstacles } from './from-map.js';

const UP = { x: 0, y: 1, z: 0 };

/** A building from its outline (x, z), turned by `yawRad` and moved to (3000, 5, −2000). */
function building(
  outline: readonly (readonly [number, number])[],
  o: Partial<Building> = {},
  yawRad = 0.4,
): Building {
  const c = Math.cos(yawRad);
  const s = Math.sin(yawRad);
  const heightM = o.heightM ?? 8;
  return {
    id: 'a',
    kind: 'house',
    roof: 'flat',
    footprint: outline.map(([x, z]) => ({
      x: 3000 + x * c + z * s,
      y: 5,
      z: -2000 - x * s + z * c,
    })),
    up: UP,
    heightM,
    eavesM: heightM,
    wings: [],
    ...o,
  };
}

/** A roof over a rectangle of the unturned outline; its ridge runs from the side p–q to the opposite one. */
function wing(corners: readonly (readonly [number, number])[], riseM: number): RoofWing {
  const [a, b, c, d] = corners.map(([x, z]) => ({ x: 3000 + x, y: 5, z: -2000 + z }));
  if (a === undefined || b === undefined || c === undefined || d === undefined) {
    throw new Error('a wing has four corners');
  }
  return { corners: [a, b, c, d], riseM };
}

const L_SHAPE = [
  [0, 0],
  [0, 10],
  [6, 10],
  [6, 4],
  [20, 4],
  [20, 0],
] as const;

type Box = Extract<Obstacle, { kind: 'box' }>;
const boxes = (b: Building): Box[] =>
  buildingObstacles(b).filter((o): o is Box => o.kind === 'box');

/** Whether a world point is inside any of the boxes. */
function inside(list: readonly Box[], p: Vec3): boolean {
  return list.some((b) => {
    const q = quatRotateVec3(
      { x: -b.rotation.x, y: -b.rotation.y, z: -b.rotation.z, w: b.rotation.w },
      { x: p.x - b.center.x, y: p.y - b.center.y, z: p.z - b.center.z },
    );
    return (
      Math.abs(q.x) < b.size.x / 2 && Math.abs(q.y) < b.size.y / 2 && Math.abs(q.z) < b.size.z / 2
    );
  });
}

const area = (list: readonly Box[]): number => list.reduce((a, b) => a + b.size.x * b.size.z, 0);

describe('buildingObstacles', () => {
  it('a rectangular flat roof: one box over the outline, from its base to its top', () => {
    const [only, ...rest] = boxes(
      building([
        [0, 0],
        [0, 6],
        [12, 6],
        [12, 0],
      ]),
    );
    expect(rest).toEqual([]);
    expect(only?.size.x).toBeCloseTo(12, 6);
    expect(only?.size.y).toBeCloseTo(8, 6);
    expect(only?.size.z).toBeCloseTo(6, 6);
    expect((only?.center.y ?? 0) - 4).toBeCloseTo(5, 6);
  });

  it('an L: solid in both wings, open in the corner between them', () => {
    const list = boxes(building(L_SHAPE, {}, 0));
    const at = (x: number, z: number) => inside(list, { x: 3000 + x, y: 8, z: -2000 + z });
    expect([at(3, 8), at(3, 2), at(15, 2)]).toEqual([true, true, true]);
    expect([at(15, 8), at(7, 5), at(-1, 5), at(21, 2)]).toEqual([false, false, false, false]);
    expect(area(list)).toBeCloseTo(60 + 56, 3);
  });

  it('a slanted wall: followed in steps, the area kept', () => {
    const list = boxes(
      building([
        [0, 0],
        [0, 12],
        [10, 22],
        [40, 22],
        [40, 0],
      ]),
    );
    expect(area(list)).toBeCloseTo(40 * 22 - 50, 0);
    expect(list.length).toBeGreaterThan(3);
    expect(list.length).toBeLessThan(12);
  });

  it('a gable: full walls to the eaves, narrowing to the ridge', () => {
    const b = building(
      [
        [0, 0],
        [0, 8],
        [14, 8],
        [14, 0],
      ],
      {
        roof: 'gabled',
        heightM: 9,
        eavesM: 6,
        wings: [
          wing(
            [
              [0, 0],
              [0, 8],
              [14, 8],
              [14, 0],
            ],
            3,
          ),
        ],
      },
      0,
    );
    const list = boxes(b);
    const at = (z: number, y: number) => inside(list, { x: 3007, y: 5 + y, z: -2000 + z });
    expect([at(0.2, 5.9), at(4, 8.9)]).toEqual([true, true]);
    expect([at(0.2, 6.5), at(1, 8.5), at(4, 9.1)]).toEqual([false, false, false]);
  });

  it('an L with two gables: every wing has its own ridge, across the other', () => {
    const b = building(
      L_SHAPE,
      {
        roof: 'gabled',
        heightM: 9,
        eavesM: 6,
        wings: [
          // over the short wing, ridge along z; over the long one, ridge along x, into the first
          wing(
            [
              [6, 10],
              [0, 10],
              [0, 0],
              [6, 0],
            ],
            3,
          ),
          wing(
            [
              [20, 0],
              [20, 4],
              [3, 4],
              [3, 0],
            ],
            2,
          ),
        ],
      },
      0,
    );
    const list = boxes(b);
    const at = (x: number, z: number, y: number) =>
      inside(list, { x: 3000 + x, y: 5 + y, z: -2000 + z });
    expect([at(3, 9, 8.9), at(3, 1, 8.9), at(15, 2, 7.9)]).toEqual([true, true, true]);
    // beside the ridges, above the lower one, and over the open corner
    expect([at(0.3, 9, 8), at(15, 0.2, 7), at(15, 2, 8.1), at(12, 8, 7)]).toEqual([
      false,
      false,
      false,
      false,
    ]);
  });
});

const TREE: Tree = {
  kind: 'conifer',
  position: { x: 3010, y: 42, z: -2000 },
  heightM: 20,
  crownM: 7,
  yawRad: 0,
  shade: 0.5,
  bush: false,
};

describe('treeObstacles', () => {
  it('a trunk and a crown on the tree’s own base', () => {
    const [trunk, crown] = treeObstacles(TREE);
    expect(trunk).toMatchObject({ kind: 'trunk', base: { x: 3010, y: 42, z: -2000 } });
    expect(crown?.kind === 'crown' && crown.center.y).toBeGreaterThan(42 + 10);
  });

  it('a bush has no trunk to hit', () => {
    expect(treeObstacles({ ...TREE, bush: true }).map((o) => o.kind)).toEqual(['crown']);
  });
});

describe('mapObstacles', () => {
  const b = building(L_SHAPE);
  const around = (x: number, y: number, z: number, r: number) =>
    [
      { x: x - r, y: y - r, z: z - r },
      { x: x + r, y: y + r, z: z + r },
    ] as const;

  it('gives what meets the box asked about, the same objects each time', () => {
    const asked: number[] = [];
    const field = mapObstacles(
      {
        buildingsNear: (_p, r) => {
          asked.push(r);
          return [b];
        },
      },
      { treesNear: () => [TREE] },
    );
    const all = field.near(...around(3005, 25, -2000, 30));
    expect(all.filter((o) => o.kind === 'box').length).toBeGreaterThan(0);
    expect(all.filter((o) => o.kind === 'trunk')).toHaveLength(1);
    expect(asked[0]).toBeCloseTo(30 * Math.SQRT2, 6);
    field.near(...around(3005, 25, -2000, 30)).forEach((o, i) => {
      expect(o).toBe(all[i]);
    });
    // above the roofs and the tree top
    expect(field.near(...around(3005, 100, -2000, 10))).toEqual([]);
  });

  it('nothing where the map is not loaded (debris left behind), other errors stay errors', () => {
    const failing = (code: string) =>
      mapObstacles(
        {
          buildingsNear: () => {
            throw new UsfError(code, 'x');
          },
        },
        { treesNear: () => [TREE] },
      );
    const box = around(0, 0, 0, 5);
    expect(failing('terrain/outside-guard').near(...box)).toEqual([]);
    expect(() => failing('terrain/disposed').near(...box)).toThrow();
  });

  it('a diverged body (10^35 m, NaN) finds nothing and asks nothing', () => {
    const field = mapObstacles(
      {
        buildingsNear: () => {
          throw new Error('asked');
        },
      },
      { treesNear: () => [] },
    );
    expect(field.near(...around(7e33, 3e35, -1e35, 5))).toEqual([]);
    expect(field.near({ x: Number.NaN, y: 0, z: 0 }, { x: 1, y: 1, z: 1 })).toEqual([]);
  });
});
