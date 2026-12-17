// Draws an airfield's grass strip (src/runway.ts) as three flat meshes on the entity's ground plane: the
// mown grass, its darker mowing bands and the white markers. All receive the Sun's shadow.
//
// The strip lies on the terrain, which src/terrain.ts flattens into y = 0 at every airfield (to
// within 2 cm). The layers are lifted a few centimetres each and depth-tested as usual – with the
// view's logarithmic depth buffer (src/main.tsx) a few centimetres are resolved kilometres away, and
// hills in front of a field hide its strip.

import type { RendererComponent, RendererProps } from '@usf/render';
import { type ReactNode, useEffect, useMemo } from 'react';
import { BufferAttribute, BufferGeometry } from 'three';
import type { Airfield } from './airfields.js';
import { type RunwayRect, runwayLayout } from './runway.js';

/** Render order of the ground: before the strip layers (−3 … −1) and every object (0). */
export const GROUND_RENDER_ORDER = -4;

/** Height of each strip layer above the one below it (the terrain first), m. */
export const RUNWAY_LAYER_LIFT_M = 0.04;

/** Whitewashed boards and canvas. */
const MARKER_COLOUR = '#e9e7dc';

/** Two upward-facing triangles per rectangle in the plane y = `liftM`. */
export function rectsGeometry(rects: readonly RunwayRect[], liftM = 0): BufferGeometry {
  const positions = new Float32Array(rects.length * 18);
  rects.forEach((r, i) => {
    const x0 = r.centerX - r.widthM / 2;
    const x1 = r.centerX + r.widthM / 2;
    const z0 = r.centerZ - r.lengthM / 2;
    const z1 = r.centerZ + r.lengthM / 2;
    // counter-clockwise seen from +Y
    const y = liftM;
    positions.set([x0, y, z0, x0, y, z1, x1, y, z0, x1, y, z0, x0, y, z1, x1, y, z1], i * 18);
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
      <meshStandardMaterial color={props.colour} roughness={1} />
    </mesh>
  );
}

/**
 * The strip of `airfield` in its own frame; the entity's transform places it (the airfield's
 * origin and heading, src/scene.ts). Mown grass lighter than the meadow round it.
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
      surface: rectsGeometry([layout.surface], RUNWAY_LAYER_LIFT_M),
      bands: rectsGeometry(layout.bands, 2 * RUNWAY_LAYER_LIFT_M),
      markers: rectsGeometry(layout.markers, 3 * RUNWAY_LAYER_LIFT_M),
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
