// Obstacles (damage model spec §9): buildings and tree trunks are rigid, crowns are soft.

import { QUAT_IDENTITY, quatFromAxisAngle } from '@usf/core';
import { describe, expect, it } from 'vitest';
import { AIRFIELDS } from '../../airfields.js';
import type { Primitive } from '../damage/primitive.js';
import { collide } from './collide.js';
import { type Obstacle, obstacleField } from './field.js';
import { obstaclesFromScenery } from './from-scenery.js';

const AT_ORIGIN = { position: { x: 0, y: 0, z: 0 }, rotation: QUAT_IDENTITY };

function box(size: { x: number; y: number; z: number }): Primitive {
  return { name: 'b', shape: 'box', center: { x: 0, y: 0, z: 0 }, rotation: QUAT_IDENTITY, size };
}

describe('obstacleField far away', () => {
  it('a query box at 10^35 m (a diverged body) returns at once', () => {
    const field = obstacleField([
      { kind: 'trunk', base: { x: 0, y: 0, z: 0 }, heightM: 10, radiusM: 0.3 },
    ]);
    const at = { x: 7e33, y: 3e35, z: -1e35 };
    const t0 = performance.now();
    const found = field.near(
      { x: at.x - 3, y: at.y - 3, z: at.z - 3 },
      { x: at.x + 3, y: at.y + 3, z: at.z + 3 },
    );
    expect(found).toEqual([]);
    expect(performance.now() - t0).toBeLessThan(50);
  });

  it('a query box with NaN or infinite bounds finds nothing and returns', () => {
    const field = obstacleField([
      { kind: 'trunk', base: { x: 0, y: 0, z: 0 }, heightM: 10, radiusM: 0.3 },
    ]);
    expect(
      field.near({ x: -Infinity, y: 0, z: 0 }, { x: Infinity, y: 1, z: 1 }).length,
    ).toBeLessThanOrEqual(1);
    expect(field.near({ x: Number.NaN, y: 0, z: 0 }, { x: 1, y: 1, z: 1 })).toEqual([]);
  });
});

describe('collide', () => {
  it('a box 0.1 m into a trunk: depth 0.1, normal horizontal, out of the trunk', () => {
    // a 4 m × 0.2 m × 1 m wing panel; the trunk's axis 0.4 m beyond its right end, radius 0.5
    const trunk: Obstacle = {
      kind: 'trunk',
      base: { x: 2.4, y: -5, z: 0 },
      heightM: 10,
      radiusM: 0.5,
    };
    const c = collide(box({ x: 4, y: 0.2, z: 1 }), AT_ORIGIN, trunk);
    expect(c.length).toBeGreaterThan(0);
    const deepest = c[0];
    expect(deepest?.depth).toBeCloseTo(0.1, 2);
    expect(deepest?.normal.y).toBeCloseTo(0, 6);
    expect(deepest?.normal.x).toBeCloseTo(-1, 6);
  });

  it('a box clear of a trunk: no contact', () => {
    const trunk: Obstacle = {
      kind: 'trunk',
      base: { x: 3, y: -5, z: 0 },
      heightM: 10,
      radiusM: 0.5,
    };
    expect(collide(box({ x: 4, y: 0.2, z: 1 }), AT_ORIGIN, trunk)).toEqual([]);
  });

  it('two overlapping boxes: the deepest vertex first, pushed out along the nearest face', () => {
    const wall: Obstacle = {
      kind: 'box',
      center: { x: 0, y: 0, z: -5.3 },
      rotation: QUAT_IDENTITY,
      size: { x: 20, y: 20, z: 10 },
    };
    // the part's front face (z = −0.5) reaches 0.2 m into the wall (its face at z = −0.3)
    const c = collide(box({ x: 1, y: 1, z: 1 }), AT_ORIGIN, wall);
    expect(c[0]?.depth).toBeCloseTo(0.2, 6);
    expect(c[0]?.normal).toEqual({ x: 0, y: 0, z: 1 });
  });

  it('a building corner in a wing: contact at the corner, pushing the wing off it', () => {
    const hut: Obstacle = {
      kind: 'box',
      center: { x: 0, y: -2.05, z: 0 },
      rotation: quatFromAxisAngle({ x: 0, y: 1, z: 0 }, Math.PI / 4),
      size: { x: 2, y: 4, z: 2 },
    };
    // the hut's top (y = −0.05) is 0.05 m into the bottom (y = −0.1) of a wide flat panel
    const c = collide(box({ x: 8, y: 0.2, z: 8 }), AT_ORIGIN, hut);
    expect(c[0]?.depth).toBeCloseTo(0.05, 6);
    expect(c[0]?.normal.y).toBeCloseTo(1, 6);
  });

  const forward30 = () => ({ x: 0, y: 0, z: -30 });

  it('a wing through a building narrower than its span: the wing is pushed back out', () => {
    const hut: Obstacle = {
      kind: 'box',
      center: { x: 0, y: 0, z: -0.3 },
      rotation: QUAT_IDENTITY,
      size: { x: 2, y: 6, z: 2 },
    };
    // an 8 m panel of 1.5 m chord flying forward (−z) into it: no corner of either is inside
    const c = collide(box({ x: 8, y: 0.2, z: 1.5 }), AT_ORIGIN, hut, forward30);
    expect(c.length).toBeGreaterThan(0);
    expect(c[0]?.normal.z).toBeCloseTo(1, 6);
  });

  it('a mast through the middle of a wing: pushed back, the way it came, not over it', () => {
    const mast: Obstacle = {
      kind: 'box',
      center: { x: 0, y: 0, z: 0 },
      rotation: QUAT_IDENTITY,
      size: { x: 0.3, y: 6, z: 0.3 },
    };
    const c = collide(box({ x: 8, y: 0.2, z: 1.5 }), AT_ORIGIN, mast, forward30);
    expect(c.length).toBeGreaterThan(0);
    // its front edges 0.6 m, its back edges 0.9 m behind the leading edge it came through
    for (const k of c) {
      expect(k.normal.x).toBeCloseTo(0, 9);
      expect(k.normal.y).toBeCloseTo(0, 9);
      expect(k.normal.z).toBeCloseTo(1, 9);
    }
    expect(Math.min(...c.map((k) => k.depth))).toBeCloseTo(0.6, 6);
  });

  it('crowns are not rigid: no contacts', () => {
    const crown: Obstacle = {
      kind: 'crown',
      center: { x: 0, y: 0, z: 0 },
      radii: { x: 3, y: 2, z: 3 },
    };
    expect(collide(box({ x: 1, y: 1, z: 1 }), AT_ORIGIN, crown)).toEqual([]);
  });
});

describe('obstacleField', () => {
  it('near: only the obstacles whose bounds reach the box asked about', () => {
    const near: Obstacle = {
      kind: 'trunk',
      base: { x: 10, y: 0, z: 10 },
      heightM: 5,
      radiusM: 0.3,
    };
    const far: Obstacle = {
      kind: 'trunk',
      base: { x: 500, y: 0, z: 10 },
      heightM: 5,
      radiusM: 0.3,
    };
    const field = obstacleField([near, far]);
    expect(field.near({ x: 0, y: 0, z: 0 }, { x: 20, y: 20, z: 20 })).toEqual([near]);
    expect(field.near({ x: 0, y: 50, z: 0 }, { x: 20, y: 60, z: 20 })).toEqual([]);
  });
});

describe('obstaclesFromScenery', () => {
  it('every building is a box standing on the ground, every tree a trunk and a crown', () => {
    const trees = [
      {
        kind: 'broadleaf' as const,
        x: 100,
        y: 0,
        z: 200,
        heightM: 12,
        crownM: 8,
        yawRad: 0,
        shade: 0.5,
      },
    ];
    const obstacles = obstaclesFromScenery(AIRFIELDS, trees, 0);
    const buildings = AIRFIELDS.reduce((n, a) => n + a.buildings.length, 0);
    expect(obstacles.filter((o) => o.kind === 'box')).toHaveLength(buildings);
    const trunk = obstacles.find((o) => o.kind === 'trunk');
    const crown = obstacles.find((o) => o.kind === 'crown');
    expect(trunk).toMatchObject({ base: { x: 100, y: 0, z: 200 } });
    expect(crown?.kind === 'crown' && crown.center.y).toBeGreaterThan(5);
    for (const o of obstacles) {
      if (o.kind === 'box') {
        expect(o.center.y - o.size.y / 2).toBeCloseTo(0, 6);
      }
    }
  });

  it('a tree on raised ground: its trunk and crown stand on its own base', () => {
    const tree = {
      kind: 'conifer' as const,
      x: 3000,
      y: 42,
      z: -2000,
      heightM: 20,
      crownM: 7,
      yawRad: 0,
      shade: 0.5,
    };
    const obstacles = obstaclesFromScenery([], [tree], 0);
    expect(obstacles.find((o) => o.kind === 'trunk')).toMatchObject({
      base: { x: 3000, y: 42, z: -2000 },
    });
    const crown = obstacles.find((o) => o.kind === 'crown');
    expect(crown?.kind === 'crown' && crown.center.y).toBeGreaterThan(42 + 10);
  });
});
