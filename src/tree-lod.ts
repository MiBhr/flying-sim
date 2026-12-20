// Two levels of detail for the trees (drawn by src/scenery-renderer.tsx), as in sailtakk: within
// NEAR_M of the camera a tree is a full model (src/tree-models.ts: limbs and leaf cards), past it
// the low-poly unitTreeGeometry (src/scenery-geometry.ts).
//
// The split is made per tree on the GPU, so it is exact every frame and costs no CPU: both levels
// share the viewer's position as a uniform, and each level's vertex shader moves the vertices of
// the instances on the other side of NEAR_M out of the clip volume (their triangles are culled).
// The far level holds every tree, in static meshes per tile; the near level only those within
// NEAR_M + REFILL_M of where the camera was when it was last filled (TreeGrid.near), refilled when
// the camera has moved REFILL_M across the ground. The shadow pass uses the same split
// (customDepthMaterial), so a tree never casts both shapes or none.

import { type Material, ShaderChunk, Vector3 } from 'three';
import type { Tree } from './scenery.js';

/** Within this distance of the camera (m, to the tree's foot) a tree is drawn in full. */
export const NEAR_M = 300;
/** The near trees are refilled when the camera has moved this far across the ground, m. */
export const REFILL_M = 60;

/** Trees by square cells, to find those near a point without visiting them all. */
export class TreeGrid {
  private readonly cells = new Map<string, number[]>();

  constructor(
    readonly trees: readonly Tree[],
    readonly cellM = 100,
  ) {
    trees.forEach((t, i) => {
      const key = this.key(Math.floor(t.x / cellM), Math.floor(t.z / cellM));
      const cell = this.cells.get(key);
      if (cell === undefined) {
        this.cells.set(key, [i]);
      } else {
        cell.push(i);
      }
    });
  }

  private key(i: number, j: number): string {
    return `${i},${j}`;
  }

  /** Indices of the trees within `radiusM` of (x, z) on the ground. */
  near(x: number, z: number, radiusM: number): number[] {
    const out: number[] = [];
    const c = this.cellM;
    const r2 = radiusM * radiusM;
    for (let i = Math.floor((x - radiusM) / c); i <= Math.floor((x + radiusM) / c); i++) {
      for (let j = Math.floor((z - radiusM) / c); j <= Math.floor((z + radiusM) / c); j++) {
        for (const k of this.cells.get(this.key(i, j)) ?? []) {
          const t = this.trees[k];
          if (t !== undefined && (t.x - x) ** 2 + (t.z - z) ** 2 <= r2) {
            out.push(k);
          }
        }
      }
    }
    return out;
  }
}

/** The uniforms every tree material shares: the viewer's world position and NEAR_M. */
export interface TreeLodUniforms {
  readonly uTreeViewer: { value: Vector3 };
  readonly uTreeNearM: { value: number };
}

export function treeLodUniforms(): TreeLodUniforms {
  return { uTreeViewer: { value: new Vector3(0, 1e6, 0) }, uTreeNearM: { value: NEAR_M } };
}

/**
 * The vertex shader of an instanced tree material, rewritten to draw only the instances on its
 * own side of NEAR_M (`side`: 'near' or 'far'); the others go outside the clip volume.
 */
export function lodVertexShader(source: string, side: 'near' | 'far'): string {
  // far: hidden while closer than NEAR_M; near: hidden while farther
  const sign = side === 'far' ? '1.0' : '-1.0';
  return source
    .replace(
      '#include <common>',
      '#include <common>\nuniform vec3 uTreeViewer;\nuniform float uTreeNearM;',
    )
    .replace(
      '#include <project_vertex>',
      `#include <project_vertex>
#ifdef USE_INSTANCING
  vec3 treeFoot = (modelMatrix * instanceMatrix * vec4(0.0, 0.0, 0.0, 1.0)).xyz;
  if (${sign} * (distance(treeFoot, uTreeViewer) - uTreeNearM) < 0.0) {
    gl_Position = vec4(2.0, 2.0, 2.0, 1.0);
  }
#endif`,
    );
}

/**
 * Makes `material` draw only its `side` of the split. With `twoSidedLight` its double-sided cards
 * keep their (bent) normals on both faces instead of turning them round on the back face.
 */
export function withTreeLod<M extends Material>(
  material: M,
  uniforms: TreeLodUniforms,
  side: 'near' | 'far',
  twoSidedLight = false,
): M {
  material.onBeforeCompile = (shader) => {
    Object.assign(shader.uniforms, uniforms);
    shader.vertexShader = lodVertexShader(shader.vertexShader, side);
    if (twoSidedLight) {
      shader.fragmentShader = shader.fragmentShader.replace(
        '#include <normal_fragment_begin>',
        ShaderChunk.normal_fragment_begin.replace('normal *= faceDirection;', ''),
      );
    }
  };
  material.customProgramCacheKey = () => `tree-lod-${side}-${twoSidedLight ? 2 : 1}`;
  return material;
}
