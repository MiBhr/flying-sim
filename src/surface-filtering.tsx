// Texture filtering of the ground's close-up textures. The loader gives them none for slanted views,
// and the ground is nearly always seen at a slant: without it they blur away a few metres ahead.

import { useTexture } from '@usf/render';
import { type ReactNode, useLayoutEffect } from 'react';
import { SURFACES, type SurfaceId, surfaceAsset } from './surface-textures.js';

/** Samples along the slant; 8 is where more stops showing. */
const ANISOTROPY = 8;
const IDS = Object.keys(SURFACES) as SurfaceId[];

function Filtering({ id }: { readonly id: SurfaceId }): ReactNode {
  const texture = useTexture(surfaceAsset(id));
  useLayoutEffect(() => {
    if (texture.anisotropy !== ANISOTROPY) {
      texture.anisotropy = ANISOTROPY;
      texture.needsUpdate = true;
    }
  }, [texture]);
  return null;
}

/** A child of `SimulationView`, whose assets hold the surface textures. */
export function SurfaceFiltering(): ReactNode {
  return IDS.map((id) => <Filtering key={id} id={id} />);
}
