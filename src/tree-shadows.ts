// The shadows of the trees outside the Sun's shadow box, which only covers the surroundings of the
// aircraft: without them a tree seems to float over its field. One soft dark ellipse per tree, laid
// on the slope it stands on and drawn out away from the Sun, one draw call per map tile. Inside the
// box the shadow map draws the real ones, and these fade out.

import {
  BufferAttribute,
  InstancedBufferAttribute,
  InstancedBufferGeometry,
  Mesh,
  ShaderMaterial,
  Sphere,
  Vector2,
  Vector3,
  Vector4,
} from 'three';
import type { Tree } from './trees.js';

/** Darkness at the middle of a shadow under a high Sun: what the sky alone leaves of the light. */
const DARKNESS = 0.55;
/** A shadow is drawn out to at most this many tree heights (the Sun near the horizon). */
const MAX_STRETCH = 3.5;
/** The ground's slope at a tree is taken over this distance, m. */
const SLOPE_STEP_M = 2;

export interface TreeShadowUniforms {
  /** Shadow of a unit height on level ground (x, z), and the strength 0…1. */
  readonly uCast: { value: Vector3 };
  /** Centre (x, z), inner and outer radius of the ground the shadow map covers. */
  readonly uBox: { value: Vector4 };
  readonly uFogFar: { value: number };
  /** The shadows fade out before this distance, m. */
  readonly uRangeM: { value: number };
}

/** `rangeM`: how far the shadows are drawn. */
export function treeShadowUniforms(rangeM: number): TreeShadowUniforms {
  return {
    uCast: { value: new Vector3() },
    uBox: { value: new Vector4(0, 0, 0, 0) },
    uFogFar: { value: 50_000 },
    uRangeM: { value: rangeM },
  };
}

/** Shadow of a unit height for the Sun in direction `sun` (unit), and how strong it is. */
export function castOf(sun: { x: number; y: number; z: number }): Vector3 {
  if (sun.y <= 0) {
    return new Vector3();
  }
  const flat = new Vector2(-sun.x, -sun.z);
  const length = Math.min(MAX_STRETCH, flat.length() / sun.y);
  if (flat.lengthSq() > 0) {
    flat.setLength(length);
  }
  // direct sunlight fades in over the first 10° (USF's Sun)
  const strength = Math.min(1, Math.asin(Math.min(1, sun.y)) / ((10 * Math.PI) / 180));
  return new Vector3(flat.x, flat.y, strength);
}

/**
 * Where the shadow map's box, centred on the aircraft, meets the ground: centre and radii. Zero
 * radii when the ground is out of the box's reach.
 */
export function shadowBoxOnGround(
  craft: { x: number; y: number; z: number },
  groundM: number,
  sun: { x: number; y: number; z: number },
  extentM: number,
  rangeM: number,
): Vector4 {
  const along = sun.y > 0 ? (craft.y - groundM) / sun.y : Number.POSITIVE_INFINITY;
  if (along > rangeM) {
    return new Vector4(0, 0, 0, 0);
  }
  return new Vector4(
    craft.x - sun.x * along,
    craft.z - sun.z * along,
    0.75 * extentM,
    0.95 * extentM,
  );
}

const VERTEX = /* glsl */ `
#include <common>
#include <logdepthbuf_pars_vertex>
attribute vec3 foot;
attribute vec2 size;
attribute vec2 slope;
uniform vec3 uCast;
uniform vec4 uBox;
uniform float uFogFar;
uniform float uRangeM;
varying vec2 vAt;
varying float vStrength;
void main() {
  float crown = size.x;
  float tall = size.y;
  vec2 thrown = uCast.xy * tall;
  float reach = length(thrown);
  vec2 dir = reach > 0.01 ? thrown / reach : vec2(1.0, 0.0);
  vec2 side = vec2(-dir.y, dir.x);
  // the crown's shadow, from the foot (the trunk's) to past the top
  float halfLong = 0.5 * crown + 0.36 * reach;
  vec2 centre = 0.6 * thrown;
  vec2 offset = centre + dir * position.x * halfLong * 1.15 + side * position.z * crown * 0.6;
  vec4 world = vec4(foot, 1.0);
  world.xz += offset;
  world.y += dot(slope, offset) + 0.05;
  vec4 mvPosition = viewMatrix * world;
  float far = length(mvPosition.xyz);
  mvPosition.xyz *= 1.0 - 1.2e-3;
  gl_Position = projectionMatrix * mvPosition;
  #include <logdepthbuf_vertex>
  vAt = position.xz;
  float box = uBox.w > 0.0 ? smoothstep(uBox.z, uBox.w, distance(foot.xz, uBox.xy)) : 1.0;
  vStrength = ${DARKNESS.toFixed(2)} * uCast.z * box * max(0.0, 1.0 - far / uFogFar)
    * (1.0 - smoothstep(0.7 * uRangeM, 0.95 * uRangeM, far));
}
`;

const FRAGMENT = /* glsl */ `
#include <common>
#include <logdepthbuf_pars_fragment>
varying vec2 vAt;
varying float vStrength;
void main() {
  #include <logdepthbuf_fragment>
  float a = vStrength * (1.0 - smoothstep(0.35, 1.0, length(vAt)));
  if (a < 0.004) discard;
  gl_FragColor = vec4(0.0, 0.0, 0.0, a);
}
`;

export function createTreeShadowMaterial(uniforms: TreeShadowUniforms): ShaderMaterial {
  return new ShaderMaterial({
    name: 'tree-shadows',
    uniforms: uniforms as unknown as ShaderMaterial['uniforms'],
    vertexShader: VERTEX,
    fragmentShader: FRAGMENT,
    transparent: true,
    depthWrite: false,
  });
}

const QUAD = new Float32Array([-1, 0, -1, -1, 0, 1, 1, 0, 1, 1, 0, -1]);

/** The shadows of one tile's trees. `groundHeight`: the world height of the ground at (x, z). */
export function createTreeShadows(
  trees: readonly Tree[],
  groundHeight: (x: number, z: number) => number,
  material: ShaderMaterial,
): Mesh<InstancedBufferGeometry, ShaderMaterial> {
  const foot = new Float32Array(trees.length * 3);
  const size = new Float32Array(trees.length * 2);
  const slope = new Float32Array(trees.length * 2);
  const sphere = new Sphere();
  const p = new Vector3();
  if (trees[0] !== undefined) {
    sphere.center.set(trees[0].x, trees[0].y, trees[0].z);
    sphere.radius = 0;
  }
  let reach = 0;
  trees.forEach((t, i) => {
    foot.set([t.x, t.y, t.z], 3 * i);
    size.set([t.crownM, t.heightM], 2 * i);
    slope.set(
      [
        (groundHeight(t.x + SLOPE_STEP_M, t.z) - t.y) / SLOPE_STEP_M,
        (groundHeight(t.x, t.z + SLOPE_STEP_M) - t.y) / SLOPE_STEP_M,
      ],
      2 * i,
    );
    sphere.expandByPoint(p.set(t.x, t.y, t.z));
    reach = Math.max(reach, MAX_STRETCH * t.heightM + t.crownM);
  });
  sphere.radius += reach;
  const g = new InstancedBufferGeometry();
  g.instanceCount = trees.length;
  g.setAttribute('position', new BufferAttribute(QUAD, 3));
  g.setAttribute('foot', new InstancedBufferAttribute(foot, 3));
  g.setAttribute('size', new InstancedBufferAttribute(size, 2));
  g.setAttribute('slope', new InstancedBufferAttribute(slope, 2));
  g.setIndex([0, 1, 2, 0, 2, 3]);
  g.boundingSphere = sphere;
  const mesh = new Mesh(g, material);
  mesh.name = 'tree-shadows';
  mesh.matrixAutoUpdate = false;
  // on the ground: after the runway, before everything else that is transparent
  mesh.renderOrder = -0.5;
  return mesh;
}
