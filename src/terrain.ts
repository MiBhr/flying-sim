// The world's terrain (USF @usf/terrain): the world is a local tangent plane at the aircraft's field
// (src/home.ts), and everything on the ground comes from a tileset
// (src/terrain-source.ts): heights, land cover, and the map's roads, railways, water, runways,
// buildings and trees. Nothing is flattened or added: the tileset is the only source of the ground.

import type { Vec3 } from '@usf/core';
import {
  ecefToLocation,
  type GeoLocation,
  localFrameAt,
  locationToEcef,
  type WorldFrame,
} from '@usf/geo';
import { createTerrain, type Terrain } from '@usf/terrain';
import type { GroundFn } from './flight/ground.js';
import { FIELD_LOCATION } from './home.js';
import { syntheticSource, type TerrainSource } from './terrain-source.js';

/** World axes: +X east, +Y up, −Z north at the home field (USF local tangent plane). */
export const WORLD_FRAME: WorldFrame = { kind: 'local-tangent-plane', origin: FIELD_LOCATION };

const EARTH_CENTRED: WorldFrame = { kind: 'earth-centred' };
const ORIGIN_ECEF = locationToEcef(FIELD_LOCATION);
const AXES = localFrameAt(ORIGIN_ECEF, EARTH_CENTRED);

/** Place (latitude, longitude, altitude above sea level) of a world point. */
export function worldToLocation(p: Vec3): GeoLocation {
  const { east, north, up } = AXES;
  return ecefToLocation({
    x: ORIGIN_ECEF.x + p.x * east.x + p.y * up.x - p.z * north.x,
    y: ORIGIN_ECEF.y + p.x * east.y + p.y * up.y - p.z * north.y,
    z: ORIGIN_ECEF.z + p.x * east.z + p.y * up.z - p.z * north.z,
  });
}

/** World (x, z) of a place: where its vertical meets the plane y = 0 (to centimetres near the field). */
export function locationToWorld(
  latitudeDeg: number,
  longitudeDeg: number,
): { x: number; z: number } {
  const p = locationToEcef({ latitudeDeg, longitudeDeg, altitudeM: FIELD_LOCATION.altitudeM });
  const d = { x: p.x - ORIGIN_ECEF.x, y: p.y - ORIGIN_ECEF.y, z: p.z - ORIGIN_ECEF.z };
  const { east, north } = AXES;
  return {
    x: d.x * east.x + d.y * east.y + d.z * east.z,
    z: -(d.x * north.x + d.y * north.y + d.z * north.z),
  };
}

/** Above sea level of the world plane y = 0 at the home field, m (for the air's density). */
export const DATUM_ALTITUDE_M = FIELD_LOCATION.altitudeM;

/** The terrain of the world frame from `source`; without `fineGround`, only its tiles of about 30 m. */
export function createWorldTerrain(
  source: TerrainSource = syntheticSource(),
  fineGround = true,
): Terrain {
  return createTerrain({
    frame: WORLD_FRAME,
    tileset: source.tileset,
    baseUrl: source.baseUrl,
    fetchTile: source.fetchTile,
    composition: {
      overlays: fineGround ? source.overlays : [],
      surface: { kind: source.tileset.layers.imagery === undefined ? 'classes' : 'imagery' },
    },
  });
}

/**
 * The flight model's ground from the terrain: the world height of the surface under (x, z) and
 * its normal, from the finest resident level (the guard keeps the simulation level resident round
 * the aircraft). `fallbackM` where nothing is resident yet.
 */
export function terrainGround(terrain: Terrain, fallbackM = 0): GroundFn {
  const fallback = { heightM: fallbackM, normal: { x: 0, y: 1, z: 0 } };
  return (x, z) => {
    const s = terrain.peekAt({ x, y: 0, z });
    if (s === undefined) {
      return fallback;
    }
    // the query point is on y = 0: the surface is heightAboveGround below it (along the local
    // vertical, which within the map leans from world +Y by less than 0.1°)
    return { heightM: -s.heightAboveGroundM, normal: s.normal };
  };
}

const later = (globalThis as unknown as { setTimeout(cb: () => void, ms: number): unknown })
  .setTimeout;

/** Resolves once the terrain is ready and its guard is resident; rejects when tiles failed. */
export async function waitForGuard(terrain: Terrain): Promise<void> {
  await terrain.ready();
  while (!terrain.isGuardResident()) {
    if (terrain.stats().failed > 0) {
      throw new Error(`flying-sim: ${terrain.stats().failed} terrain tiles failed to load`);
    }
    await new Promise<void>((resolve) => later(() => resolve(), 20));
  }
}
