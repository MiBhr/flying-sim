import { LAND_COVER, type Terrain } from '@usf/terrain';
import { afterAll, beforeAll, describe, expect, it } from 'vitest';
import { AIRFIELDS, FARM_AIRFIELD, HOME_AIRFIELD, toWorld } from './airfields.js';
import {
  airfieldBounds,
  createWorldTerrain,
  FIELD_LOCATION,
  terrainGround,
  waitForGuard,
  worldToLocation,
} from './terrain.js';

let terrain: Terrain;

beforeAll(async () => {
  terrain = createWorldTerrain();
  terrain.setGuard(
    AIRFIELDS.map((a) => ({ position: { x: a.originX, y: 0, z: a.originZ }, guardRadiusM: 6000 })),
  );
  await waitForGuard(terrain);
}, 60_000);

afterAll(() => terrain.dispose());

describe('world terrain round Jelenia Góra', () => {
  it('the world origin is the home field’s start point, 341 m above sea level', () => {
    const at = worldToLocation({ x: 0, y: 0, z: 0 });
    expect(at.latitudeDeg).toBeCloseTo(FIELD_LOCATION.latitudeDeg, 9);
    expect(at.longitudeDeg).toBeCloseTo(FIELD_LOCATION.longitudeDeg, 9);
    expect(at.altitudeM).toBeCloseTo(341, 6);
    // world −Z is north
    expect(worldToLocation({ x: 0, y: 0, z: -1000 }).latitudeDeg).toBeGreaterThan(at.latitudeDeg);
  });

  it('the home strip’s centre is the EPJG reference point (50.8988° N, 15.7857° E), 341 m', () => {
    const r = HOME_AIRFIELD.runway;
    const c = toWorld(HOME_AIRFIELD, 0, r.nearEndZ - r.lengthM / 2);
    const at = worldToLocation({ x: c.x, y: 0, z: c.z });
    const northM = (at.latitudeDeg - 50.89875) * 111_200;
    const eastM = (at.longitudeDeg - 15.7857) * 70_180;
    expect(Math.hypot(northM, eastM)).toBeLessThan(40);
    expect(FIELD_LOCATION.altitudeM).toBe(341);
  });

  it('every airfield lies in the world plane y = 0 (GROUND_LEVEL) to within 5 cm', () => {
    const ground = terrainGround(terrain);
    for (const a of AIRFIELDS) {
      const b = airfieldBounds(a);
      for (const [lx, lz] of [
        [0, 0],
        [b.minX, b.minZ],
        [b.maxX, b.minZ],
        [b.minX, b.maxZ],
        [b.maxX, b.maxZ],
      ] as const) {
        const w = toWorld(a, lx, lz);
        expect(Math.abs(ground(w.x, w.z).heightM), `${a.id} (${lx}, ${lz})`).toBeLessThan(0.05);
      }
    }
  });

  it('only the flat box is grass; round it the land cover of the relief stays', () => {
    const b = airfieldBounds(HOME_AIRFIELD);
    const at = (lx: number, lz: number) => {
      const w = toWorld(HOME_AIRFIELD, lx, lz);
      return terrain.peekAt({ x: w.x, y: 0, z: w.z })?.landCoverClass;
    };
    expect(at((b.minX + b.maxX) / 2, (b.minZ + b.maxZ) / 2)).toBe(LAND_COVER.grassland);
    const ring: (number | undefined)[] = [];
    for (let k = 0; k < 24; k++) {
      ring.push(at(b.maxX + 250, b.minZ + (k / 23) * (b.maxZ - b.minZ)));
      ring.push(at(b.minX - 250, b.minZ + (k / 23) * (b.maxZ - b.minZ)));
    }
    expect(ring.some((c) => c !== LAND_COVER.grassland)).toBe(true);
  });

  it('the field is level: the normal is world up', () => {
    const n = terrainGround(terrain)(0, 0).normal;
    expect(n.y).toBeGreaterThan(0.99999);
  });

  it('away from the fields the ground has relief', () => {
    const ground = terrainGround(terrain);
    const far = toWorld(FARM_AIRFIELD, 0, 0);
    const heights = [
      ground(3000, -3000).heightM,
      ground(-3000, 2000).heightM,
      ground(far.x - 2500, far.z + 2500).heightM,
    ];
    expect(Math.max(...heights.map(Math.abs))).toBeGreaterThan(5);
  });

  it('far outside the guard the ground answers from a coarser level instead of throwing', () => {
    expect(Number.isFinite(terrainGround(terrain, -7)(200_000, 0).heightM)).toBe(true);
  });

  it('home bounds cover the strip and every building', () => {
    const b = airfieldBounds(HOME_AIRFIELD);
    expect(b.minZ).toBeLessThan(-660);
    expect(b.minX).toBeLessThan(-131);
    expect(b.maxX).toBeGreaterThan(125);
  });
});
