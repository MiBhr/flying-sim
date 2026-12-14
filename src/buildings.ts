// Buildings of the airfields (src/airfields.ts): the kinds, with their sizes and colours, and
// where each stands in its airfield's frame. Drawn by src/scenery-geometry.ts.

/** An axis-aligned rectangle on the ground, m. */
export interface GroundRect {
  readonly minX: number;
  readonly maxX: number;
  readonly minZ: number;
  readonly maxZ: number;
}

export type RoofKind =
  /** Pitched, ridge from front to back: the doors are in the gable end (a hangar). */
  | 'gable_end'
  /** Pitched, ridge along the front. */
  | 'gable_side'
  /** A curved roof from front to back (an interwar hangar). */
  | 'arch'
  /** A glazed lookout room on the roof of a one-storey hut, with its own pitched roof. */
  | 'lookout'
  /** Not a building: a mast (to the eaves) with a windsock hanging limp in the calm. */
  | 'windsock';

export interface BuildingType {
  /** Along the front, m. */
  readonly widthM: number;
  /** Front to back, m. */
  readonly depthM: number;
  /** Top of the walls (of the lower storey for a lookout), m. */
  readonly eavesM: number;
  /** Top of the building, m. */
  readonly ridgeM: number;
  readonly roof: RoofKind;
  readonly wallColour: string;
  readonly roofColour: string;
  /** Opening in the front: fractions of the width and of the eaves height. */
  readonly door?: { readonly widthFrac: number; readonly heightFrac: number };
}

/** Dark interior seen through an open door, and the glazing of the lookout. */
export const OPENING_COLOUR = '#2e2a24';

export const BUILDING_TYPES = {
  // WWI Bessonneau: canvas over a timber frame, 20 m span, doors across the gable end
  canvas_hangar: {
    widthM: 20,
    depthM: 24,
    eavesM: 4.5,
    ridgeM: 8,
    roof: 'gable_end',
    wallColour: '#cfc5a4',
    roofColour: '#bdb28e',
    door: { widthFrac: 0.85, heightFrac: 0.95 },
  },
  // interwar hangar: timber or steel arches, corrugated roof, wide sliding doors
  arched_hangar: {
    widthM: 30,
    depthM: 36,
    eavesM: 5,
    ridgeM: 11,
    roof: 'arch',
    wallColour: '#8b7f6a',
    roofColour: '#6f7276',
    door: { widthFrac: 0.8, heightFrac: 0.95 },
  },
  workshop: {
    widthM: 16,
    depthM: 10,
    eavesM: 3.5,
    ridgeM: 5,
    roof: 'gable_side',
    wallColour: '#7a5a3c',
    roofColour: '#4d4a46',
    door: { widthFrac: 0.3, heightFrac: 0.85 },
  },
  // a timber watch hut with a glazed lookout room
  control_hut: {
    widthM: 5,
    depthM: 5,
    eavesM: 3,
    ridgeM: 7,
    roof: 'lookout',
    wallColour: '#e6e0cf',
    roofColour: '#5a3b2e',
    door: { widthFrac: 0.25, heightFrac: 0.7 },
  },
  fuel_store: {
    widthM: 5,
    depthM: 4,
    eavesM: 2.5,
    ridgeM: 3.2,
    roof: 'gable_side',
    wallColour: '#9a4f38',
    roofColour: '#4d4a46',
    door: { widthFrac: 0.3, heightFrac: 0.8 },
  },
  barracks: {
    widthM: 24,
    depthM: 7,
    eavesM: 2.8,
    ridgeM: 4.4,
    roof: 'gable_side',
    wallColour: '#6f5a40',
    roofColour: '#3f4a3a',
    door: { widthFrac: 0.06, heightFrac: 0.8 },
  },
  barn: {
    widthM: 24,
    depthM: 12,
    eavesM: 5,
    ridgeM: 9,
    roof: 'gable_side',
    wallColour: '#6b4a30',
    roofColour: '#8a5a3a',
    door: { widthFrac: 0.2, heightFrac: 0.85 },
  },
  // a farmer's timber shed, open at the front, where a light aircraft is kept
  aircraft_shed: {
    widthM: 16,
    depthM: 12,
    eavesM: 3.5,
    ridgeM: 5.5,
    roof: 'gable_side',
    wallColour: '#8a6a48',
    roofColour: '#5a5148',
    door: { widthFrac: 0.8, heightFrac: 0.9 },
  },
  windsock: {
    widthM: 2,
    depthM: 2,
    eavesM: 6,
    ridgeM: 6,
    roof: 'windsock',
    wallColour: '#e9e7dc',
    roofColour: '#e0702a',
  },
  farmhouse: {
    widthM: 12,
    depthM: 9,
    eavesM: 4.5,
    ridgeM: 8,
    roof: 'gable_side',
    wallColour: '#ddd5c0',
    roofColour: '#9b4a32',
    door: { widthFrac: 0.1, heightFrac: 0.5 },
  },
} as const satisfies Readonly<Record<string, BuildingType>>;

export type BuildingKind = keyof typeof BUILDING_TYPES;

export interface Building {
  readonly kind: BuildingKind;
  /** Centre of the footprint, m. */
  readonly centerX: number;
  readonly centerZ: number;
  /** The front looks along +X (1) or −X (−1), toward the strip. */
  readonly facing: 1 | -1;
}

/** The footprint (the front along z, the depth along x). */
export function buildingFootprint(b: Building): GroundRect {
  const t = BUILDING_TYPES[b.kind];
  return {
    minX: b.centerX - t.depthM / 2,
    maxX: b.centerX + t.depthM / 2,
    minZ: b.centerZ - t.widthM / 2,
    maxZ: b.centerZ + t.widthM / 2,
  };
}

/** A building whose front is at `frontX`, looking along `facing` (its airfield's frame). */
export function buildingAt(
  kind: BuildingKind,
  frontX: number,
  centerZ: number,
  facing: 1 | -1,
): Building {
  return { kind, centerX: frontX - (facing * BUILDING_TYPES[kind].depthM) / 2, centerZ, facing };
}
