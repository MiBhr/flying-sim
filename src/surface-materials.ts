// What the land cover and the map's features look like (USF `TerrainLayer` `materials` and
// `features.colors`): muted colours of central Europe in June, each class with a close-up texture
// (src/surface-textures.ts). sRGB, 0…1.

import type { ClassMaterial, ClassMaterialTable, FeatureColors, Rgb } from '@usf/render/terrain';
import { LAND_COVER } from '@usf/terrain';
import { SURFACES, type SurfaceId, surfaceAsset } from './surface-textures.js';

/** Grass of meadows and of a grass runway alike: a mapped strip does not stand out as a slab. */
export const GRASS: Rgb = [0.37, 0.405, 0.245];

function textured(color: Rgb, surface: SurfaceId, variation = 0.14): ClassMaterial {
  return {
    color,
    variation,
    detailTexture: surfaceAsset(surface),
    detailScaleM: SURFACES[surface].tileM,
  };
}

export const SURFACE_MATERIALS: ClassMaterialTable = {
  [LAND_COVER.noData]: textured([0.4, 0.43, 0.31], 'grass'),
  [LAND_COVER.trees]: textured([0.2, 0.28, 0.14], 'canopy', 0.18),
  [LAND_COVER.shrubland]: textured([0.35, 0.39, 0.22], 'grass', 0.18),
  [LAND_COVER.grassland]: textured(GRASS, 'grass', 0.16),
  [LAND_COVER.cropland]: {
    ...textured([0.52, 0.5, 0.31], 'soil', 0.1),
    fields: {
      sizeM: 230,
      orientationJitterDeg: 35,
      // ripening grain, green grain, beet, hay meadow, fallow soil, barley
      palette: [
        [0.58, 0.53, 0.33],
        [0.42, 0.45, 0.27],
        [0.33, 0.39, 0.22],
        [0.45, 0.46, 0.29],
        [0.5, 0.42, 0.31],
        [0.62, 0.57, 0.38],
      ],
    },
  },
  [LAND_COVER.builtUp]: textured([0.45, 0.44, 0.4], 'urban', 0.15),
  [LAND_COVER.bare]: textured([0.55, 0.5, 0.42], 'soil'),
  [LAND_COVER.snowIce]: { color: [0.92, 0.93, 0.95], variation: 0.03 },
  [LAND_COVER.water]: { color: [0.13, 0.21, 0.25], variation: 0.04 },
  [LAND_COVER.wetland]: textured([0.32, 0.37, 0.23], 'grass', 0.2),
  [LAND_COVER.mangroves]: textured([0.18, 0.27, 0.15], 'canopy'),
  [LAND_COVER.mossLichen]: textured([0.45, 0.46, 0.33], 'grass'),
};

/** Weathered concrete of runways, taxiways and aprons. */
export const CONCRETE: Rgb = [0.49, 0.48, 0.45];

/**
 * Colours of the map's features round a home field with this runway. USF paints every aeroway whose
 * surface OpenStreetMap does not name in the colour of grass, and the taxiways and aprons of
 * Malbork are all unnamed: round a concrete runway they are taken as concrete. The grass strips of
 * that region, tens of kilometres away, then look like concrete too, until USF tells the two apart.
 */
export function featureColors(runway: 'grass' | 'concrete'): Partial<FeatureColors> {
  return {
    paved: [0.37, 0.37, 0.37],
    unpaved: [0.53, 0.47, 0.36],
    water: [0.13, 0.21, 0.25],
    grass: runway === 'concrete' ? CONCRETE : GRASS,
  };
}
