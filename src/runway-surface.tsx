// The surface of the home field's runway, over the flat-coloured strip the map gives it: concrete
// slabs with their joints, stains, tyre marks and painted markings, or mown grass worn along the
// middle. Its place, width and kind are the mapped ones (src/home.ts); the markings are the
// standard ones for a runway of that width (ICAO Annex 14, 5.2) with the field's designators.
//
// One draw call. The pattern is computed in the fragment shader from metres along and across the
// runway, every edge filtered by the size of a pixel, so it stays sharp close up and does not
// shimmer far away. Drawn like USF's own strips: over the opaque ground, nudged to the camera,
// without writing depth.

import { useFrame } from '@react-three/fiber';
import { useTexture } from '@usf/render';
import type { Terrain } from '@usf/terrain';
import { type ReactNode, useEffect, useMemo } from 'react';
import {
  BufferAttribute,
  BufferGeometry,
  CanvasTexture,
  LinearFilter,
  LinearMipmapLinearFilter,
  Mesh,
  MeshLambertMaterial,
  RepeatWrapping,
  type Texture,
} from 'three';
import { useGroundView } from './ground-view.js';
import { FIELD, type Field } from './home.js';
import { runwayDrawn } from './runway-drawn.js';
import { RunwayFollower, runwayGrid } from './runway-mesh.js';
import { CONCRETE, GRASS } from './surface-materials.js';
import { SURFACES, surfaceAsset } from './surface-textures.js';

/** Rows of the grid laid on the terrain in one frame. */
const ROWS_PER_FRAME = 24;
/** Drawn this much nearer to the camera, as a share of the distance; USF's strips use 3e-4. */
const BIAS = 6e-4;

const VERTEX_HEAD = /* glsl */ `
attribute vec2 along;
varying vec2 vAlong;
`;

const VERTEX_PROJECT = /* glsl */ `
#include <project_vertex>
vAlong = along;
mvPosition.xyz *= 1.0 - ${BIAS.toFixed(6)};
gl_Position = projectionMatrix * mvPosition;
`;

const FRAGMENT_HEAD = /* glsl */ `
varying vec2 vAlong;
uniform sampler2D uDetail;
uniform float uDetailM;
uniform vec2 uSize;

float hash(vec2 p) {
  uvec2 c = uvec2(ivec2(p) + 4096);
  uint h = c.x * 0x8da6b343u ^ c.y * 0xd8163841u;
  h = (h ^ (h >> 13u)) * 0x85ebca6bu;
  return float(h ^ (h >> 16u)) / 4294967295.0;
}
/** Share of a pixel of width w at x that lies in a…b. */
float inside(float x, float a, float b, float w) {
  return clamp((x - a) / w + 0.5, 0.0, 1.0) - clamp((x - b) / w + 0.5, 0.0, 1.0);
}
/** The same for a line of width "wide" at every multiple of "every". */
float lines(float x, float every, float wide, float w) {
  float d = abs(fract(x / every + 0.5) - 0.5) * every;
  return clamp((0.5 * wide - d) / w + 0.5, 0.0, 1.0) * min(1.0, wide / w);
}
`;

const GRASS_COLOUR = /* glsl */ `
  float s = vAlong.x;
  float t = vAlong.y;
  vec3 c = diffuseColor.rgb;
  // mown up and down the runway, 6 m at a time
  float w = max(fwidth(t), 0.4);
  c *= 1.0 + 0.05 * (2.0 * lines(t + 3.0, 12.0, 6.0, w) - 1.0);
  // worn and dry where the wheels run
  float patchy = texture2D(uDetail, vAlong / 97.0).g * 2.0;
  float worn = exp(-t * t / 60.0) * smoothstep(0.75, 1.2, patchy);
  c = mix(c, vec3(0.21, 0.17, 0.09), 0.4 * worn);
  c *= texture2D(uDetail, vAlong / uDetailM).rgb * 2.0;
  diffuseColor.rgb = c;
  float edge = min(0.5 * uSize.y - abs(t), min(s, uSize.x - s));
  diffuseColor.a *= smoothstep(0.0, 4.0, edge);
`;

const CONCRETE_COLOUR = /* glsl */ `
  float s = vAlong.x;
  float t = vAlong.y;
  float ws = max(fwidth(s), 1e-3);
  float wt = max(fwidth(t), 1e-3);
  vec3 c = diffuseColor.rgb;
  // slabs of 7.5 m by 5 m, each cast on its own day
  vec2 slab = vec2(s / 7.5, t / 5.0);
  float slabs = 1.0 - smoothstep(1.0, 4.0, max(ws, wt));
  c *= 1.0 + 0.13 * slabs * (hash(floor(slab)) - 0.5);
  float joint = max(lines(s, 7.5, 0.05, ws), lines(t, 5.0, 0.05, wt));
  c *= 1.0 - 0.5 * joint;
  vec3 stain = texture2D(uDetail, vAlong / 61.0).rgb * 2.0;
  c *= 0.5 + 0.5 * stain;
  c *= texture2D(uDetail, vAlong / uDetailM).rgb * 2.0;

#ifdef RUNWAY_MARKINGS
  // from the threshold nearer to this point: u ahead of it, v to the right of the pilot landing there
  float first = step(s, 0.5 * uSize.x);
  float u = mix(uSize.x - s, s, first) - uInset;
  float v = mix(-t, t, first);
  float a = abs(v);
  // tyre marks where aircraft touch down, thinning out along the runway
  float streaks = texture2D(uDetail, vec2(s / 190.0, t / 7.0)).r * 2.0;
  float rubber = smoothstep(60.0, 320.0, u) * (1.0 - smoothstep(480.0, 1100.0, u));
  rubber *= exp(-pow(abs(a - 3.2) / 4.0, 2.0)) * smoothstep(0.75, 1.15, streaks);
  c = mix(c, vec3(0.022), 0.62 * rubber);
  // the paved ends before the thresholds are older and darker
  c *= mix(0.72, 1.0, smoothstep(-1.0, 0.0, u));

  float paint = 0.0;
  float half_ = 0.5 * uSize.y;
  // threshold: bars of 30 m by 1.8 m, the middle gap double
  float bars = lines(a - 2.7, 3.6, 1.8, wt) * inside(a, 1.7, half_ - 3.0, wt);
  paint += bars * inside(u, 6.0, 36.0, ws);
  paint += inside(u, 0.0, 1.8, ws) * inside(a, -1.0, half_ - 1.0, wt);
  // designator, read from the approach: 9 m high
  vec2 glyph = vec2(v / 9.0 + 0.5, (u - 48.0) / 9.0);
  vec2 dx = dFdx(vec2(v, u)) / 9.0;
  vec2 dy = dFdy(vec2(v, u)) / 9.0;
  if (glyph.x > 0.0 && glyph.x < 1.0 && glyph.y > 0.0 && glyph.y < 1.0) {
    vec2 scale = vec2(0.5, 1.0);
    vec2 at = vec2(0.5 * glyph.x + 0.5 * (1.0 - first), glyph.y);
    paint += textureGrad(uNumbers, at, dx * scale, dy * scale).r;
  }
  // centreline: 30 m on, 20 m off, between the designators
  float mid = uSize.x - 2.0 * uInset;
  float dash = lines(s - uInset - 90.0, 50.0, 30.0, ws);
  paint += inside(a, -1.0, 0.45, wt) * dash * step(75.0, u) * step(0.0, mid);
  // aiming point and touchdown zone
  paint += inside(u, 400.0, 460.0, ws) * inside(a, 9.0, 19.0, wt);
  float zone = inside(u, 150.0, 172.5, ws) + inside(u, 600.0, 622.5, ws);
  paint += zone * inside(a, 9.0, 16.5, wt) * lines(a - 10.5, 4.5, 3.0, wt);
  paint += inside(u, 750.0, 772.5, ws) * inside(a, 9.0, 12.0, wt);
  // side stripes
  paint += inside(a, half_ - 1.5, half_ - 0.6, wt) * step(0.0, u);
  // worn paint, thinner under the rubber
  float wear = texture2D(uDetail, vAlong / 5.3).g * 2.0;
  paint = clamp(paint, 0.0, 1.0) * (0.72 + 0.2 * smoothstep(0.8, 1.1, wear)) * (1.0 - 0.55 * rubber);
  c = mix(c, vec3(0.62, 0.61, 0.57), paint);
#endif
  diffuseColor.rgb = c;
  float edge = min(0.5 * uSize.y - abs(t), min(s, uSize.x - s));
  diffuseColor.a *= clamp(edge / max(max(ws, wt), 0.15), 0.0, 1.0);
`;

/** The two designators side by side, white on black: the start end's, then the far end's. */
function numbersTexture(start: string, far: string): CanvasTexture {
  const side = 256;
  const canvas = document.createElement('canvas');
  canvas.width = 2 * side;
  canvas.height = side;
  const ctx = canvas.getContext('2d');
  if (ctx !== null) {
    ctx.fillStyle = '#000';
    ctx.fillRect(0, 0, canvas.width, canvas.height);
    ctx.fillStyle = '#fff';
    ctx.font = `700 ${1.32 * side}px "Arial Narrow", Arial, sans-serif`;
    ctx.textAlign = 'center';
    ctx.textBaseline = 'alphabetic';
    [start, far].forEach((text, i) => {
      ctx.save();
      ctx.translate((i + 0.5) * side, 0.97 * side);
      // the painted figures are narrow: 3 m wide and 9 m high
      ctx.scale(Math.min(1, (0.78 * side) / ctx.measureText(text).width), 1);
      ctx.fillText(text, 0, 0);
      ctx.restore();
    });
  }
  const texture = new CanvasTexture(canvas);
  texture.minFilter = LinearMipmapLinearFilter;
  texture.magFilter = LinearFilter;
  texture.anisotropy = 8;
  return texture;
}

interface RunwayView {
  readonly mesh: Mesh<BufferGeometry, MeshLambertMaterial>;
  follow(): void;
  dispose(): void;
}

function createRunway(field: Field, terrain: Terrain, detail: Texture): RunwayView {
  const { surface } = field;
  if (detail.wrapS !== RepeatWrapping || detail.wrapT !== RepeatWrapping) {
    detail.wrapS = RepeatWrapping;
    detail.wrapT = RepeatWrapping;
    detail.needsUpdate = true;
  }
  const grid = runwayGrid(field);
  const follower = new RunwayFollower(grid, terrain);
  follower.follow(grid.rows);

  const geometry = new BufferGeometry();
  const position = new BufferAttribute(grid.positions, 3);
  const normal = new BufferAttribute(grid.normals, 3);
  geometry.setAttribute('position', position);
  geometry.setAttribute('normal', normal);
  geometry.setAttribute('along', new BufferAttribute(grid.along, 2));
  geometry.setIndex(new BufferAttribute(grid.indices, 1));
  geometry.computeBoundingSphere();

  const concrete = surface.kind === 'concrete';
  const { markings } = surface;
  const numbers = markings === undefined ? undefined : numbersTexture(markings.start, markings.far);
  const material = new MeshLambertMaterial({ transparent: true, depthWrite: false });
  material.color.setRGB(...(concrete ? CONCRETE : GRASS), 'srgb');
  material.onBeforeCompile = (shader) => {
    Object.assign(shader.uniforms, {
      uDetail: { value: detail },
      uDetailM: { value: SURFACES[surface.kind].tileM },
      uSize: { value: [grid.lengthM, grid.widthM] },
      uInset: { value: markings?.insetM ?? 0 },
      uNumbers: { value: numbers ?? null },
    });
    const marked =
      markings === undefined
        ? ''
        : '#define RUNWAY_MARKINGS\nuniform float uInset;\nuniform sampler2D uNumbers;\n';
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', `#include <common>\n${VERTEX_HEAD}`)
      .replace('#include <project_vertex>', VERTEX_PROJECT);
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', `#include <common>\n${marked}${FRAGMENT_HEAD}`)
      .replace(
        '#include <color_fragment>',
        `#include <color_fragment>\n${concrete ? CONCRETE_COLOUR : GRASS_COLOUR}`,
      );
  };
  material.customProgramCacheKey = () => `runway-${surface.kind}-${markings === undefined ? 0 : 1}`;

  const mesh = new Mesh(geometry, material);
  mesh.name = 'runway-surface';
  mesh.receiveShadow = true;
  mesh.matrixAutoUpdate = false;
  // after USF's strips (−1), before everything else that is transparent
  mesh.renderOrder = -0.8;
  return {
    mesh,
    follow() {
      if (follower.done || !follower.follow(ROWS_PER_FRAME)) {
        return;
      }
      position.needsUpdate = true;
      normal.needsUpdate = true;
      geometry.computeBoundingSphere();
    },
    dispose() {
      geometry.dispose();
      material.dispose();
      numbers?.dispose();
    },
  };
}

/** The home field's runway; a child of `SimulationView`, whose assets hold the surface textures. */
export function RunwaySurface({ terrain }: { readonly terrain: Terrain }): ReactNode {
  const photographs = useGroundView() !== 'textures' && terrain.imagery !== undefined;
  // a field without a runway (Bogatynia) has nothing to draw
  return runwayDrawn(FIELD, photographs) ? <Runway terrain={terrain} /> : null;
}

function Runway({ terrain }: { readonly terrain: Terrain }): ReactNode {
  const detail = useTexture(surfaceAsset(FIELD.surface.kind));
  const runway = useMemo(() => createRunway(FIELD, terrain, detail), [terrain, detail]);
  useEffect(() => () => runway.dispose(), [runway]);
  useFrame(() => runway.follow());
  return <primitive object={runway.mesh} />;
}
