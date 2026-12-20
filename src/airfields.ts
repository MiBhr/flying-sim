// The airfields of the map, each flattened into GROUND_LEVEL by the terrain (src/terrain.ts), so an
// aircraft can land on any of them. Each has its own frame: the strip (src/runway.ts) runs along local −Z from
// `runway.nearEndZ`, local +X is to the right of the take-off direction; the frame stands at
// `origin` turned to `headingDeg`. Its buildings, aprons and obstacle surfaces are given in that
// frame.
//
// - Home: Jelenia Góra (EPJG), its main grass runway 11L/29R (850 m × 50 m), take-off on 29R to
//   289°; the ground start at the world origin, 60 m past the threshold. Its buildings are not
//   surveyed: they stand where the old test field had them, now south of the strip. The parallel
//   620 m runway 11R/29L is not drawn yet.
// - Farm strip: a farmer's field in the valley 8.6 km to the west-south-west, where the
//   real ground lies within a few metres of y = 0; a shorter and narrower strip
//   mown in cross bands, take-off to 070°, with a barn, a shed and a windsock instead of hangars.

import { type Building, buildingAt, type GroundRect } from './buildings.js';
import { OBSTACLE_SURFACES, type ObstacleSurfaces, obstacleLimitM } from './obstacle-limits.js';
import { HOME_LOOK, type RunwayLook, type RunwaySpec } from './runway.js';

export interface Airfield {
  readonly id: string;
  /** World position of the frame's origin, m. */
  readonly originX: number;
  readonly originZ: number;
  /** Compass direction of local −Z (take-off), degrees clockwise from north (world −Z). */
  readonly headingDeg: number;
  readonly runway: RunwaySpec;
  readonly look: RunwayLook;
  readonly surfaces: ObstacleSurfaces;
  readonly buildings: readonly Building[];
  /** Kept free of trees (where aircraft stand and taxi). */
  readonly aprons: readonly GroundRect[];
}

/**
 * The flight line west of the strip (left of the ground start's heading, by the landing T): the
 * hangars beside the ground start, the control hut by the near end, workshop and barracks behind;
 * east of the strip a farm, and a field barn near the far end. Each stands back from the strip as
 * far as its height needs (the 1:5 transitional surface).
 */
export const HOME_AIRFIELD: Airfield = {
  id: 'home',
  originX: 0,
  originZ: 0,
  headingDeg: 289,
  runway: { lengthM: 850, widthM: 50, nearEndZ: 60 },
  look: HOME_LOOK,
  surfaces: OBSTACLE_SURFACES,
  buildings: [
    buildingAt('control_hut', -110, 52, 1),
    buildingAt('fuel_store', -92, 72, 1),
    buildingAt('canvas_hangar', -116, 22, 1),
    buildingAt('canvas_hangar', -116, -3, 1),
    buildingAt('canvas_hangar', -116, -28, 1),
    buildingAt('arched_hangar', -131, -66, 1),
    buildingAt('workshop', -104, -104, 1),
    buildingAt('barracks', -100, -135, 1),
    buildingAt('barn', 122, -380, -1),
    buildingAt('farmhouse', 118, -420, -1),
    buildingAt('fuel_store', 100, -440, -1),
    buildingAt('barn', 125, -660, -1),
  ],
  // in front of the hangars, where aircraft are pushed out
  aprons: [{ minX: -132, maxX: -76, minZ: -95, maxZ: 82 }],
};

/**
 * 600 m × 40 m of drier grass, mown in 10 m bands across the strip, small square markers every
 * 100 m, no landing T. The farm east of the strip (the barn and house stand back as far as their
 * height needs), the aircraft shed by the near end, the windsock west of the strip.
 */
export const FARM_AIRFIELD: Airfield = {
  id: 'farm',
  originX: -8250,
  originZ: 2500,
  headingDeg: 70,
  runway: { lengthM: 600, widthM: 40, nearEndZ: 300 },
  look: {
    surfaceColour: '#93a060',
    bandColour: '#84924f',
    band: { widthM: 10, direction: 'across' },
    edgeMarker: { widthM: 2, lengthM: 2, insetM: 1, spacingM: 100 },
    landingT: false,
  },
  surfaces: { ...OBSTACLE_SURFACES, clearHalfWidthM: 55 },
  buildings: [
    buildingAt('aircraft_shed', 86, 120, -1),
    buildingAt('fuel_store', 75, 150, -1),
    buildingAt('barn', 102, 40, -1),
    buildingAt('farmhouse', 98, -8, -1),
    buildingAt('windsock', -86, 240, 1),
  ],
  aprons: [{ minX: 55, maxX: 86, minZ: 108, maxZ: 132 }],
};

export const AIRFIELDS: readonly Airfield[] = [HOME_AIRFIELD, FARM_AIRFIELD];

const RAD = Math.PI / 180;

/** World (x, z) of a point (lx, lz) in the airfield's frame. */
export function toWorld(a: Airfield, lx: number, lz: number): { x: number; z: number } {
  const c = Math.cos(a.headingDeg * RAD);
  const s = Math.sin(a.headingDeg * RAD);
  return { x: a.originX + lx * c - lz * s, z: a.originZ + lx * s + lz * c };
}

/** (x, z) in the airfield's frame of a world point. */
export function toLocal(a: Airfield, x: number, z: number): { x: number; z: number } {
  const c = Math.cos(a.headingDeg * RAD);
  const s = Math.sin(a.headingDeg * RAD);
  const dx = x - a.originX;
  const dz = z - a.originZ;
  return { x: dx * c + dz * s, z: -dx * s + dz * c };
}

/** Turn of the airfield's frame about the world's vertical (+Y), rad. */
export function airfieldYawRad(a: Airfield): number {
  return -a.headingDeg * RAD;
}

/** Highest an object may reach at the world point (x, z) for every airfield, m. */
export function obstacleLimitAt(airfields: readonly Airfield[], x: number, z: number): number {
  let limit = Number.POSITIVE_INFINITY;
  for (const a of airfields) {
    const p = toLocal(a, x, z);
    limit = Math.min(limit, obstacleLimitM(a.runway, a.surfaces, p.x, p.z));
  }
  return limit;
}
