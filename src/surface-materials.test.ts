import { LAND_COVER } from '@usf/terrain';
import { expect, it } from 'vitest';
import { CONCRETE, featureColors, GRASS, SURFACE_MATERIALS } from './surface-materials.js';
import { SURFACES, type SurfaceId, surfaceAsset } from './surface-textures.js';

it('every land-cover class has a material, with at most the four textures USF takes', () => {
  for (const code of Object.values(LAND_COVER)) {
    expect(SURFACE_MATERIALS[code], `class ${code}`).toBeDefined();
  }
  const used = new Set(
    Object.values(SURFACE_MATERIALS).flatMap((m) =>
      m.detailTexture === undefined ? [] : [m.detailTexture],
    ),
  );
  expect(used.size).toBeLessThanOrEqual(4);
  const made = (Object.keys(SURFACES) as SurfaceId[]).map(surfaceAsset);
  expect(made).toEqual(expect.arrayContaining([...used]));
});

it('aeroways of unnamed surface look like the home runway', () => {
  expect(featureColors('concrete').grass).toEqual(CONCRETE);
  expect(featureColors('grass').grass).toEqual(GRASS);
});
