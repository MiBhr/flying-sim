// The world's terrain (USF stage 10b, @usf/terrain): the world is a local tangent plane at the home
// field, Jelenia Góra (EPJG), and the ground round it comes from a seeded synthetic tileset until
// real elevation data is wired in. Each airfield is flattened by an overlay into the world plane
// y = GROUND_LEVEL – the plane's slope makes up for the Earth's curvature away from the origin – so
// the strips, buildings and their obstacles keep standing on GROUND_LEVEL. Everything else asks the
// terrain for its ground (the flight model, the trees, the cameras).

import type { Vec3 } from '@usf/core';
import {
  ecefToLocation,
  type GeoLocation,
  localFrameAt,
  locationToEcef,
  type WorldFrame,
} from '@usf/geo';
import {
  createSyntheticTileset,
  createTerrain,
  LAND_COVER,
  type OverlaySet,
  parseOverlaySet,
  type Terrain,
} from '@usf/terrain';
import { AIRFIELDS, type Airfield, HOME_AIRFIELD, toWorld } from './airfields.js';
import { buildingFootprint, type GroundRect } from './buildings.js';
import type { GroundFn } from './flight/ground.js';

/**
 * Jelenia Góra (EPJG) aerodrome reference point, 341 m above sea level (OurAirports and
 * airfield.directory, which differ by about 30 m); taken as the centre of the home strip.
 */
const EPJG_REFERENCE = { latitudeDeg: 50.89875, longitudeDeg: 15.7857, altitudeM: 341 };

/**
 * The world's origin: the home field's ground start, on its strip `-(nearEndZ − length/2)` m from
 * the strip's centre against the take-off direction (metres to degrees on the local sphere).
 */
export const FIELD_LOCATION: GeoLocation = (() => {
  const { runway, headingDeg } = HOME_AIRFIELD;
  const back = runway.lengthM / 2 - runway.nearEndZ; // m from the centre to the origin
  const h = (headingDeg * Math.PI) / 180;
  const lat = EPJG_REFERENCE.latitudeDeg;
  const metresPerDegLat = 111_230;
  const metresPerDegLon = (Math.PI / 180) * 6_389_000 * Math.cos((lat * Math.PI) / 180);
  return {
    latitudeDeg: lat - (back * Math.cos(h)) / metresPerDegLat,
    longitudeDeg: EPJG_REFERENCE.longitudeDeg - (back * Math.sin(h)) / metresPerDegLon,
    altitudeM: EPJG_REFERENCE.altitudeM,
  };
})();

/** World axes: +X east, +Y up, −Z north at the home field (USF local tangent plane). */
export const WORLD_FRAME: WorldFrame = { kind: 'local-tangent-plane', origin: FIELD_LOCATION };

/**
 * Synthetic relief, seed 8: about 250…380 m above sea level within 15 km of the field, no sea
 * (ground near the field ≈ 330 m, close to the real EPJG elevation).
 */
const TERRAIN_SEED = 8;
/** Kept round every airfield's buildings, strip and aprons, flat, m. */
const FLAT_MARGIN_M = 60;
/** Width of the blend from an airfield's plane into the relief round it (outside the flat box), m. */
const BLEND_M = 400;
/**
 * Full weight reaches this far past the flat box: two cells of the simulation level (about 38 m),
 * so samples on the box's edge interpolate only fully flattened vertices, m.
 */
const CELL_PAD_M = 80;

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

/** Above sea level of the world plane y = 0 at the home field, m (for the air's density). */
export const DATUM_ALTITUDE_M = FIELD_LOCATION.altitudeM;

/** Box in the airfield's own frame round its strip, buildings and aprons, margin included. */
export function airfieldBounds(a: Airfield): GroundRect {
  const half = a.runway.widthM / 2;
  const rects: GroundRect[] = [
    {
      minX: -half,
      maxX: half,
      minZ: a.runway.nearEndZ - a.runway.lengthM,
      maxZ: a.runway.nearEndZ,
    },
    ...a.buildings.map(buildingFootprint),
    ...a.aprons,
  ];
  return {
    minX: Math.min(...rects.map((r) => r.minX)) - FLAT_MARGIN_M,
    maxX: Math.max(...rects.map((r) => r.maxX)) + FLAT_MARGIN_M,
    minZ: Math.min(...rects.map((r) => r.minZ)) - FLAT_MARGIN_M,
    maxZ: Math.max(...rects.map((r) => r.maxZ)) + FLAT_MARGIN_M,
  };
}

/**
 * Overlays: each airfield flattened onto the world plane y = 0, grass on its flat box. The plane through the
 * centre of the airfield's box slopes by the tangent plane's rise over the Earth (east and north metres
 * measured 100 m either side), so the strip lies in y = 0 to millimetres.
 */
export function airfieldOverlays(airfields: readonly Airfield[]): OverlaySet {
  const overlays = airfields.map((a) => {
    const b = airfieldBounds(a);
    // tangent to y = 0 at the box's centre: off it by d²/2R at d from the centre (≤ 2 cm here)
    const c = toWorld(a, (b.minX + b.maxX) / 2, (b.minZ + b.maxZ) / 2);
    const o = worldToLocation({ x: c.x, y: 0, z: c.z });
    const altitudeAt = (dx: number, dz: number) =>
      worldToLocation({ x: c.x + dx, y: 0, z: c.z + dz }).altitudeM;
    const slopeEast = (altitudeAt(100, 0) - altitudeAt(-100, 0)) / 200;
    const slopeNorth = (altitudeAt(0, -100) - altitudeAt(0, 100)) / 200;
    // the blend runs inside the footprint (ADR 0018 overlays): the footprint reaches BLEND_M (and a
    // pad of two cells) past the flat box, so the whole box is at full weight
    const out = BLEND_M + CELL_PAD_M;
    const ring = [
      [b.minX - out, b.minZ - out],
      [b.maxX + out, b.minZ - out],
      [b.maxX + out, b.maxZ + out],
      [b.minX - out, b.maxZ + out],
    ].map(([lx, lz]) => {
      const w = toWorld(a, lx ?? 0, lz ?? 0);
      const p = worldToLocation({ x: w.x, y: 0, z: w.z });
      return [p.longitudeDeg, p.latitudeDeg];
    });
    const box = [
      [b.minX, b.minZ],
      [b.maxX, b.minZ],
      [b.maxX, b.maxZ],
      [b.minX, b.maxZ],
    ].map(([lx, lz]) => {
      const w = toWorld(a, lx ?? 0, lz ?? 0);
      const p = worldToLocation({ x: w.x, y: 0, z: w.z });
      return [p.longitudeDeg, p.latitudeDeg];
    });
    return [
      {
        id: `airfield-${a.id}-level`,
        footprint: { kind: 'polygon', rings: [ring] },
        blendM: BLEND_M,
        operations: [{ op: 'height.plane', origin: o, slopeEast, slopeNorth }],
      },
      // grass only on the flat box: round it the relief keeps its fields and woods
      {
        id: `airfield-${a.id}-grass`,
        footprint: { kind: 'polygon', rings: [box] },
        operations: [{ op: 'landcover.class', landCoverClass: LAND_COVER.grassland }],
      },
    ];
  });
  return parseOverlaySet(
    {
      format: 'usf-terrain-overlays',
      version: 1,
      id: 'flying-sim-airfields',
      overlays: overlays.flat(),
    },
    'memory:/flying-sim-airfields/',
  );
}

/** The terrain of the world frame: synthetic relief over 48–54° N, 12–20° E, the airfields flat. */
export function createWorldTerrain(): Terrain {
  const set = createSyntheticTileset({
    seed: TERRAIN_SEED,
    bounds: { westDeg: 12, southDeg: 48, eastDeg: 20, northDeg: 54 },
    maxLevel: 11,
    simulationLevel: 11,
  });
  return createTerrain({
    frame: WORLD_FRAME,
    tileset: set.manifest,
    baseUrl: set.baseUrl,
    fetchTile: set.fetchTile,
    composition: { overlays: [airfieldOverlays(AIRFIELDS)] },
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
