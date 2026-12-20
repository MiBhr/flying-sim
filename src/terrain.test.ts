import type { Terrain } from '@usf/terrain';
import { afterAll, beforeAll, describe, expect, it } from 'vitest';
import { FIELD_LOCATION } from './home.js';
import {
  createWorldTerrain,
  locationToWorld,
  terrainGround,
  waitForGuard,
  worldToLocation,
} from './terrain.js';

let terrain: Terrain;

beforeAll(async () => {
  terrain = createWorldTerrain();
  terrain.setGuard([{ position: { x: 0, y: 0, z: 0 }, guardRadiusM: 6000 }]);
  await waitForGuard(terrain);
}, 60_000);

afterAll(() => terrain.dispose());

describe('world terrain round Jelenia Góra', () => {
  it('the world origin is the start point, 341 m above sea level, −Z north', () => {
    const at = worldToLocation({ x: 0, y: 0, z: 0 });
    expect(at.latitudeDeg).toBeCloseTo(FIELD_LOCATION.latitudeDeg, 9);
    expect(at.longitudeDeg).toBeCloseTo(FIELD_LOCATION.longitudeDeg, 9);
    expect(at.altitudeM).toBeCloseTo(341, 6);
    expect(worldToLocation({ x: 0, y: 0, z: -1000 }).latitudeDeg).toBeGreaterThan(at.latitudeDeg);
  });

  it('a place and its world point and back, to centimetres 10 km out', () => {
    for (const [x, z] of [
      [0, 0],
      [10_000, -3000],
      [-7000, 10_000],
    ] as const) {
      const at = worldToLocation({ x, y: 0, z });
      const p = locationToWorld(at.latitudeDeg, at.longitudeDeg);
      expect(Math.hypot(p.x - x, p.z - z)).toBeLessThan(0.05);
    }
  });

  it('the ground is the tileset’s, not flattened: nothing is laid over it', () => {
    expect(terrain.composition.overlays).toEqual([]);
    const ground = terrainGround(terrain);
    const heights = [
      ground(3000, -3000).heightM,
      ground(-3000, 2000).heightM,
      ground(0, 4000).heightM,
    ];
    expect(Math.max(...heights) - Math.min(...heights)).toBeGreaterThan(5);
  });

  it('far outside the guard the ground answers from a coarser level instead of throwing', () => {
    expect(Number.isFinite(terrainGround(terrain, -7)(200_000, 0).heightM)).toBe(true);
  });
});
