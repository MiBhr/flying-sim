// The trees past NEAR_M (src/tree-lod.ts): each is one picture of its near model
// (src/tree-models.ts) on a card turned to the viewer, two triangles instead of some six hundred, so
// a whole wood can be drawn. The pictures are taken once, when the page starts, on the GPU: every
// archetype from the side and from above, and a card blends the two by how steeply it is looked at.
// The light is worked out at the card's corners from a normal bent round the crown, so the side to
// the Sun is the brighter one, as on the near model.

import {
  BufferAttribute,
  type BufferGeometry,
  Color,
  DoubleSide,
  Group,
  HalfFloatType,
  InstancedBufferAttribute,
  InstancedBufferGeometry,
  LinearFilter,
  LinearMipmapLinearFilter,
  Mesh,
  MeshBasicMaterial,
  OrthographicCamera,
  Scene,
  ShaderMaterial,
  Sphere,
  type Texture,
  UniformsLib,
  UniformsUtils,
  Vector3,
  type WebGLRenderer,
  WebGLRenderTarget,
} from 'three';
import type { TreeLodUniforms } from './tree-lod.js';
import type { Tree, TreeKind } from './trees.js';

/** Side of one picture, pixels: a 20 m tree at NEAR_M is about as high on the screen. */
const PICTURE = 256;
/** How far above the horizon the two pictures are taken from, degrees. */
export const PICTURE_ELEVATIONS_DEG = [6, 58] as const;
/** Crown diameter as a part of the height in the pictures: the middle of the trees drawn. */
const ASPECT: Readonly<Record<TreeKind, number>> = { broadleaf: 0.52, conifer: 0.38 };
const RAD = Math.PI / 180;

/**
 * In a wood fewer trees are drawn the farther they are: past THIN_M a share (THIN_M / distance) ^
 * THIN_POWER of them, their crowns wider to close the gaps, up to WIDEST times.
 */
const THIN_M = 600;
const THIN_POWER = 1.6;
const WIDEST = 1.8;

/** The share of a wood's trees drawn at `distanceM`. */
export function keptAt(distanceM: number): number {
  return distanceM <= THIN_M ? 1 : (THIN_M / distanceM) ** THIN_POWER;
}

/** How far the tree with this place (0 … 1) in the order of its tile is drawn, m. */
export function drawnTo(place: number, rangeM: number): number {
  return Math.min(rangeM, THIN_M * Math.max(place, 1e-6) ** (-1 / THIN_POWER));
}

/** What a picture is taken of. */
export interface Subject {
  readonly kind: TreeKind;
  readonly bark: BufferGeometry;
  readonly leaves: BufferGeometry;
  readonly leafMap: Texture;
  /** What the colours of the bark and the leaves are multiplied by. */
  readonly barkTint: Color;
  readonly leafTint: Color;
}

/** Height of a card that holds a tree seen from `elevation` (rad), for its height and crown. */
export function cardHeight(heightM: number, crownM: number, elevation: number): number {
  return heightM * Math.cos(elevation) + crownM * Math.sin(elevation);
}

/**
 * The pictures: a column for each subject, a row for each elevation; linear colour, black and
 * transparent round the tree (so filtered texels are multiplied by their alpha).
 */
export function takePictures(
  renderer: WebGLRenderer,
  subjects: readonly Subject[],
): WebGLRenderTarget {
  const target = new WebGLRenderTarget(
    PICTURE * subjects.length,
    PICTURE * PICTURE_ELEVATIONS_DEG.length,
    {
      type: HalfFloatType,
      magFilter: LinearFilter,
      minFilter: LinearMipmapLinearFilter,
      generateMipmaps: true,
    },
  );
  target.texture.anisotropy = 2;
  target.scissorTest = true;
  const before = {
    target: renderer.getRenderTarget(),
    colour: renderer.getClearColor(new Color()),
    alpha: renderer.getClearAlpha(),
    autoClear: renderer.autoClear,
  };
  renderer.autoClear = true;
  subjects.forEach((s, column) => {
    const bark = new MeshBasicMaterial({ vertexColors: true, color: s.barkTint });
    const leaves = new MeshBasicMaterial({
      vertexColors: true,
      color: s.leafTint,
      map: s.leafMap,
      alphaTest: 0.4,
      side: DoubleSide,
    });
    const tree = new Group();
    tree.add(new Mesh(s.bark, bark), new Mesh(s.leaves, leaves));
    const a = ASPECT[s.kind];
    tree.scale.set(a, 1, a);
    const scene = new Scene();
    scene.add(tree);
    PICTURE_ELEVATIONS_DEG.forEach((deg, row) => {
      const high = cardHeight(1, a, deg * RAD) / 2;
      const camera = new OrthographicCamera(-a / 2, a / 2, high, -high, 0.1, 10);
      camera.position.set(0, 0.5 + 4 * Math.sin(deg * RAD), 4 * Math.cos(deg * RAD));
      camera.lookAt(0, 0.5, 0);
      target.viewport.set(column * PICTURE, row * PICTURE, PICTURE, PICTURE);
      target.scissor.copy(target.viewport);
      renderer.setRenderTarget(target);
      renderer.setClearColor(0x000000, 0);
      renderer.clear();
      renderer.render(scene, camera);
    });
    bark.dispose();
    leaves.dispose();
  });
  renderer.setRenderTarget(before.target);
  renderer.setClearColor(before.colour, before.alpha);
  renderer.autoClear = before.autoClear;
  return target;
}

const VERTEX = /* glsl */ `
#include <common>
#include <lights_pars_begin>
#include <fog_pars_vertex>
#include <logdepthbuf_pars_vertex>
attribute vec4 foot; // place, and how far it is drawn
attribute vec4 look; // crown, height, archetype, shade
uniform vec3 uTreeViewer;
uniform float uTreeNearM;
varying vec2 vPicture;
varying float vSteep;
varying vec3 vLight;

vec3 lightOn(vec3 n) {
  vec3 sum = ambientLightColor;
#if NUM_DIR_LIGHTS > 0
  #pragma unroll_loop_start
  for (int i = 0; i < NUM_DIR_LIGHTS; i++) {
    // leaves let some light through, so the shaded side is not dark at once
    sum += directionalLights[i].color * max(0.0, (dot(n, directionalLights[i].direction) + 0.25) / 1.25);
  }
  #pragma unroll_loop_end
#endif
#if NUM_HEMI_LIGHTS > 0
  #pragma unroll_loop_start
  for (int i = 0; i < NUM_HEMI_LIGHTS; i++) {
    sum += getHemisphereLightIrradiance(hemisphereLights[i], n);
  }
  #pragma unroll_loop_end
#endif
  return sum * RECIPROCAL_PI;
}

void main() {
  float d = distance(foot.xyz, uTreeViewer);
  // they grow out of the ground at the edge of their range instead of popping up
  float grown = 1.0 - smoothstep(0.82 * foot.w, foot.w, d);
  if (d < uTreeNearM || grown <= 0.0) {
    gl_Position = vec4(2.0, 2.0, 2.0, 1.0);
    return;
  }
  float crown = look.x * mix(0.6, 1.0, grown);
#ifdef WOOD
  crown *= clamp(pow(d / THIN_M, 0.5 * THIN_POWER), 1.0, WIDEST);
#endif
  float tall = look.y * grown;
  vec3 centre = foot.xyz + vec3(0.0, 0.5 * tall, 0.0);
  vec3 toEye = normalize(uTreeViewer - centre);
  vec2 flatEye = toEye.xz;
  float across = length(flatEye);
  vec3 right = across > 1e-3 ? vec3(flatEye.y, 0.0, -flatEye.x) / across : vec3(1.0, 0.0, 0.0);
  vec3 up = cross(toEye, right);
  float high = tall * across + crown * abs(toEye.y);
  vec4 world = vec4(centre + right * position.x * crown + up * position.y * high, 1.0);
  vec4 mvPosition = viewMatrix * world;
  gl_Position = projectionMatrix * mvPosition;
  #include <logdepthbuf_vertex>
  #include <fog_vertex>
  vSteep = smoothstep(0.25, 0.75, abs(toEye.y));
  vPicture = vec2((look.z + 0.5 + position.x * 0.98) / PICTURES, 0.5 + position.y * 0.98);
  vec3 n = normalize(right * position.x * 1.7 + up * position.y * 1.3 + toEye * 0.45 + vec3(0.0, 0.4, 0.0));
  vLight = lightOn(normalize(mat3(viewMatrix) * n)) * look.w;
}
`;

const FRAGMENT = /* glsl */ `
#include <common>
#include <fog_pars_fragment>
#include <logdepthbuf_pars_fragment>
uniform sampler2D uPictures;
varying vec2 vPicture;
varying float vSteep;
varying vec3 vLight;
void main() {
  vec4 c = mix(
    texture2D(uPictures, vec2(vPicture.x, 0.5 * vPicture.y)),
    texture2D(uPictures, vec2(vPicture.x, 0.5 + 0.5 * vPicture.y)),
    vSteep
  );
  if (c.a < 0.35) discard;
  #include <logdepthbuf_fragment>
  gl_FragColor = vec4(c.rgb / c.a * vLight, 1.0);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
  #include <fog_fragment>
}
`;

export function createImpostorMaterial(
  pictures: Texture,
  count: number,
  lod: TreeLodUniforms,
  wood: boolean,
): ShaderMaterial {
  const material = new ShaderMaterial({
    name: 'tree-impostors',
    defines: {
      PICTURES: count.toFixed(1),
      ...(wood
        ? {
            WOOD: '',
            THIN_M: THIN_M.toFixed(1),
            THIN_POWER: THIN_POWER.toFixed(2),
            WIDEST: WIDEST.toFixed(2),
          }
        : {}),
    },
    uniforms: UniformsUtils.merge([UniformsLib.lights, UniformsLib.fog]),
    vertexShader: VERTEX,
    fragmentShader: FRAGMENT,
    lights: true,
    fog: true,
    side: DoubleSide,
  });
  Object.assign(material.uniforms, lod, { uPictures: { value: pictures } });
  return material;
}

/** A step through `count` places that visits each once and spreads any run of them evenly. */
export function strideFor(count: number): number {
  const gcd = (a: number, b: number): number => (b === 0 ? a : gcd(b, a % b));
  let step = Math.max(1, Math.round(count * 0.381966));
  while (gcd(step, count) > 1) {
    step++;
  }
  return step;
}

const CARD = new Float32Array([-0.5, -0.5, 0, 0.5, -0.5, 0, 0.5, 0.5, 0, -0.5, 0.5, 0]);

/**
 * The cards of one tile's trees, in the order they are left out with distance if it is a `wood`;
 * `archetypeOf`, `shadeOf`: each tree's picture and brightness.
 */
export function createImpostors(
  trees: readonly Tree[],
  archetypeOf: ArrayLike<number>,
  shadeOf: (t: Tree) => number,
  material: ShaderMaterial,
  rangeM: number,
  wood: boolean,
): Mesh<InstancedBufferGeometry, ShaderMaterial> {
  const foot = new Float32Array(trees.length * 4);
  const look = new Float32Array(trees.length * 4);
  const low = new Vector3(
    Number.POSITIVE_INFINITY,
    Number.POSITIVE_INFINITY,
    Number.POSITIVE_INFINITY,
  );
  const high = low.clone().negate();
  const p = new Vector3();
  let reach = 0;
  // every n-th place, n without a common factor: neighbours are not left out together
  const step = strideFor(trees.length);
  trees.forEach((t, i) => {
    const n = (i * step) % trees.length;
    foot.set([t.x, t.y, t.z, wood ? drawnTo((n + 1) / trees.length, rangeM) : rangeM], 4 * n);
    look.set([t.crownM, t.heightM, archetypeOf[i] ?? 0, shadeOf(t)], 4 * n);
    p.set(t.x, t.y, t.z);
    low.min(p);
    high.max(p);
    reach = Math.max(reach, t.heightM + t.crownM);
  });
  const g = new InstancedBufferGeometry();
  g.instanceCount = trees.length;
  g.setAttribute('position', new BufferAttribute(CARD, 3));
  g.setAttribute('foot', new InstancedBufferAttribute(foot, 4));
  g.setAttribute('look', new InstancedBufferAttribute(look, 4));
  g.setIndex([0, 1, 2, 0, 2, 3]);
  g.boundingSphere = new Sphere(
    low.clone().add(high).multiplyScalar(0.5),
    low.distanceTo(high) / 2 + reach,
  );
  const mesh = new Mesh(g, material);
  mesh.name = 'tree-impostors';
  mesh.matrixAutoUpdate = false;
  return mesh;
}
