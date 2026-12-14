// Draws an airfield's grass strip (src/runway.ts) as three flat meshes on the entity's ground plane: the
// mown grass, its darker mowing bands and the white markers. All receive the Sun's shadow.
//
// The strip is coplanar with the ground, and the ground's top face is one 100 km triangle pair:
// with a 0.1 m near plane and a 60 km far plane the depth buffer cannot separate them reliably
// (looking down from 100–300 m the ground showed through most of the strip; polygon offset was
// not enough). So the strip is drawn as a decal: the ground first, then each strip layer over it
// without a depth test (it still writes depth), then everything else (render order 0, e.g. the
// aircraft) tested against it. Safe because the world is flat and the camera stays above it.

import type { RendererComponent, RendererProps } from '@usf/render';
import { type ReactNode, useEffect, useMemo } from 'react';
import { AlwaysDepth, BufferAttribute, BufferGeometry } from 'three';
import type { Airfield } from './airfields.js';
import { type RunwayRect, runwayLayout } from './runway.js';

/** Render order of the ground: before the strip layers (−3 … −1) and every object (0). */
export const GROUND_RENDER_ORDER = -4;

/** Whitewashed boards and canvas. */
const MARKER_COLOUR = '#e9e7dc';

/** Two upward-facing triangles per rectangle in the y = 0 plane. */
export function rectsGeometry(rects: readonly RunwayRect[]): BufferGeometry {
  const positions = new Float32Array(rects.length * 18);
  rects.forEach((r, i) => {
    const x0 = r.centerX - r.widthM / 2;
    const x1 = r.centerX + r.widthM / 2;
    const z0 = r.centerZ - r.lengthM / 2;
    const z1 = r.centerZ + r.lengthM / 2;
    // counter-clockwise seen from +Y
    positions.set([x0, 0, z0, x0, 0, z1, x1, 0, z0, x1, 0, z0, x0, 0, z1, x1, 0, z1], i * 18);
  });
  const normals = new Float32Array(positions.length);
  for (let i = 1; i < normals.length; i += 3) {
    normals[i] = 1;
  }
  const geometry = new BufferGeometry();
  geometry.setAttribute('position', new BufferAttribute(positions, 3));
  geometry.setAttribute('normal', new BufferAttribute(normals, 3));
  return geometry;
}

function Layer(props: {
  readonly geometry: BufferGeometry;
  readonly colour: string;
  /** 1, 2, 3: drawn in this order over the ground, each over the one before. */
  readonly layer: 1 | 2 | 3;
}): ReactNode {
  return (
    <mesh geometry={props.geometry} receiveShadow renderOrder={GROUND_RENDER_ORDER + props.layer}>
      <meshStandardMaterial color={props.colour} roughness={1} depthFunc={AlwaysDepth} />
    </mesh>
  );
}

/**
 * The strip of `airfield` in its own frame; the entity's transform places it (the airfield's
 * origin and heading, src/scene.ts). Mown grass lighter than the meadow (`ground` in
 * src/renderers.tsx).
 */
export function createRunwayRenderer(airfield: Airfield): RendererComponent {
  // biome-ignore lint/correctness/noComponentHookFactories: called once at startup to build the renderer registry, never during render, so the component identity is stable.
  return function RunwayRenderer(_props: RendererProps): ReactNode {
    return <Strip airfield={airfield} />;
  };
}

function Strip({ airfield }: { readonly airfield: Airfield }): ReactNode {
  const geometries = useMemo(() => {
    const layout = runwayLayout(airfield.runway, airfield.look);
    return {
      surface: rectsGeometry([layout.surface]),
      bands: rectsGeometry(layout.bands),
      markers: rectsGeometry(layout.markers),
    };
  }, [airfield]);
  useEffect(
    () => () => {
      for (const g of Object.values(geometries)) {
        g.dispose();
      }
    },
    [geometries],
  );
  return (
    <group>
      <Layer geometry={geometries.surface} colour={airfield.look.surfaceColour} layer={1} />
      <Layer geometry={geometries.bands} colour={airfield.look.bandColour} layer={2} />
      <Layer geometry={geometries.markers} colour={MARKER_COLOUR} layer={3} />
    </group>
  );
}
