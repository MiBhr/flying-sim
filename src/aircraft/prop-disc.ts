// A spinning propeller as the eye and a film camera see it. The model's flat disc node
// (`fsim.engines[].disc`) is drawn with the blades' time-integrated coverage: for each point of the
// disc, the fraction of one exposure during which a blade covers it. The blades' planform, colour
// (tip paint included), finish and twist come from the blade mesh itself, so the near-hub part of
// the blade, where its chord spans a large angle, shows as a dense dark band that thins toward the
// tips, painted tips leave a thin ring and the blade twist shades the disc in radial bands (and
// moves the sun's glint along the radius). Below `rpm` where the smear is short the real blade
// mesh is shown and fades out as the smear grows; the residual smear pattern turns with the shaft
// at the frame rate, so at mid rpm it strobes the way film does.

import {
  type BufferGeometry,
  Color,
  DataTexture,
  DoubleSide,
  FloatType,
  type Material,
  Matrix4,
  type Mesh,
  MeshStandardMaterial,
  NearestFilter,
  type Object3D,
  RGBAFormat,
  Vector3,
} from 'three';

/** Radial bins of the blade profile (disc centre to blade tip). */
export const PROFILE_BINS = 64;
/** Exposure of one frame, s: the eye's integration time, near a film camera's shutter. */
export const EXPOSURE_S = 1 / 40;
/** A mesh whose farthest point is inside this fraction of the tip radius is hub, not blade. */
const HUB_FRACTION = 0.35;
/** A smaller primitive with at least this share of a bin's largest one is paint on it. */
const PAINT_SHARE = 0.25;
/** The blade mesh fades out while the smear grows from `FADE_START` to `FADE_END` blade widths. */
const FADE_START = 1;
const FADE_END = 3;

/** One drawn primitive of the propeller, in the disc node's frame. */
export interface PropPrimitive {
  /** xyz per vertex, m. */
  readonly positions: ArrayLike<number>;
  /** Vertex indices, three per triangle; omitted = non-indexed. */
  readonly indices?: ArrayLike<number> | undefined;
  /** Linear rgb of the surface (the texture's average tint for a textured one). */
  readonly color: readonly [number, number, number];
  readonly metalness: number;
  readonly roughness: number;
}

/**
 * The blade as a function of radius (bins of `radiusM / PROFILE_BINS`), in a frame that turns
 * with the radius vector: x radial, y tangential (counter-clockwise about +Z), z axial.
 */
export interface BladeProfile {
  readonly radiusM: number;
  /** Farthest point of the hub meshes, m (the disc is not drawn inside it). */
  readonly hubRadiusM: number;
  readonly blades: number;
  /** Angle of blade 0's tip about +Z from +X, rad. */
  readonly bladeAngleRad: number;
  /** Per bin: angular half-width of the blade's projection on the disc, rad (0 = no blade). */
  readonly halfWidthRad: Float32Array;
  /** Per bin: angle of the projection's centre from `bladeAngleRad`, rad. */
  readonly centreRad: Float32Array;
  /** Per bin: linear rgb. */
  readonly color: Float32Array;
  /** Per bin: metalness, roughness. */
  readonly finish: Float32Array;
  /** Per bin: mean unit normal of the faces looking to +Z / to −Z (x, y, z). */
  readonly normalFront: Float32Array;
  readonly normalBack: Float32Array;
}

function radiusOf(positions: ArrayLike<number>, i: number): number {
  return Math.hypot(positions[3 * i] ?? 0, positions[3 * i + 1] ?? 0);
}

function wrapPi(a: number): number {
  return a - 2 * Math.PI * Math.round(a / (2 * Math.PI));
}

function triangleCount(p: PropPrimitive): number {
  return Math.floor((p.indices?.length ?? p.positions.length / 3) / 3);
}

function vertexIndex(p: PropPrimitive, i: number): number {
  return p.indices === undefined ? i : (p.indices[i] ?? 0);
}

/** Splits the primitives into hub and blades and samples blade 0 into radial bins. */
export function bladeProfile(
  primitives: readonly PropPrimitive[],
  blades: number,
  radiusM: number,
): BladeProfile {
  const n = PROFILE_BINS;
  const binM = radiusM / n;
  const maxR = (p: PropPrimitive): number => {
    let r = 0;
    for (let i = 0; i < p.positions.length / 3; i++) {
      r = Math.max(r, radiusOf(p.positions, i));
    }
    return r;
  };
  const hub = primitives.filter((p) => maxR(p) < HUB_FRACTION * radiusM);
  const bladePrims = primitives.filter((p) => !hub.includes(p));
  const hubRadiusM = Math.max(0, ...hub.map(maxR));
  // blade 0: the one through the farthest vertex
  let tipR = -1;
  let bladeAngleRad = 0;
  for (const p of bladePrims) {
    for (let i = 0; i < p.positions.length / 3; i++) {
      const r = radiusOf(p.positions, i);
      if (r > tipR) {
        tipR = r;
        bladeAngleRad = Math.atan2(p.positions[3 * i + 1] ?? 0, p.positions[3 * i] ?? 0);
      }
    }
  }
  const sector = Math.PI / blades;
  const lo = new Float32Array(n).fill(Infinity);
  const hi = new Float32Array(n).fill(-Infinity);
  const weight = new Float32Array(n);
  const color = new Float32Array(3 * n);
  const finish = new Float32Array(2 * n);
  const front = new Float32Array(3 * n);
  const back = new Float32Array(3 * n);
  const a = new Vector3();
  const b = new Vector3();
  const c = new Vector3();
  const e1 = new Vector3();
  const e2 = new Vector3();
  const nrm = new Vector3();
  const pt = new Vector3();
  const corner = (p: PropPrimitive, i: number, out: Vector3): Vector3 => {
    const v = vertexIndex(p, i);
    return out.set(
      p.positions[3 * v] ?? 0,
      p.positions[3 * v + 1] ?? 0,
      p.positions[3 * v + 2] ?? 0,
    );
  };
  // surface per primitive and bin: where a smaller primitive lies on a bigger one it is paint on
  // it (tip paint, a decal), and the paint is what is seen
  const surface = bladePrims.map(() => ({
    weight: new Float32Array(n),
    color: new Float32Array(3 * n),
    finish: new Float32Array(2 * n),
    area: 0,
  }));
  bladePrims.forEach((p, pi) => {
    const own = surface[pi];
    if (own === undefined) {
      return;
    }
    for (let t = 0; t < triangleCount(p); t++) {
      corner(p, 3 * t, a);
      corner(p, 3 * t + 1, b);
      corner(p, 3 * t + 2, c);
      const centreAngle = Math.atan2((a.y + b.y + c.y) / 3, (a.x + b.x + c.x) / 3);
      if (Math.abs(wrapPi(centreAngle - bladeAngleRad)) > sector) {
        continue; // another blade
      }
      e1.subVectors(b, a);
      e2.subVectors(c, a);
      nrm.crossVectors(e1, e2);
      const area = nrm.length() / 2;
      if (area === 0) {
        continue;
      }
      nrm.normalize();
      own.area += area;
      // a grid of points over the triangle, about half a bin apart
      const edge = Math.max(e1.length(), e2.length(), b.distanceTo(c));
      const steps = Math.min(96, Math.max(1, Math.ceil(edge / (binM / 2))));
      const samples = ((steps + 1) * (steps + 2)) / 2;
      const w = area / samples;
      for (let i = 0; i <= steps; i++) {
        for (let j = 0; j <= steps - i; j++) {
          pt.copy(a)
            .addScaledVector(e1, i / steps)
            .addScaledVector(e2, j / steps);
          const r = Math.hypot(pt.x, pt.y);
          const bin = Math.min(n - 1, Math.floor(r / binM));
          const phi = Math.atan2(pt.y, pt.x);
          const rel = wrapPi(phi - bladeAngleRad);
          lo[bin] = Math.min(lo[bin] ?? 0, rel);
          hi[bin] = Math.max(hi[bin] ?? 0, rel);
          weight[bin] = (weight[bin] ?? 0) + w;
          own.weight[bin] = (own.weight[bin] ?? 0) + w;
          for (let k = 0; k < 3; k++) {
            own.color[3 * bin + k] = (own.color[3 * bin + k] ?? 0) + w * (p.color[k] ?? 0);
          }
          own.finish[2 * bin] = (own.finish[2 * bin] ?? 0) + w * p.metalness;
          own.finish[2 * bin + 1] = (own.finish[2 * bin + 1] ?? 0) + w * p.roughness;
          // the normal in the frame of the radius through this point
          const cs = Math.cos(phi);
          const sn = Math.sin(phi);
          const nx = nrm.x * cs + nrm.y * sn;
          const ny = -nrm.x * sn + nrm.y * cs;
          const side = nrm.z >= 0 ? front : back;
          side[3 * bin] = (side[3 * bin] ?? 0) + w * nx;
          side[3 * bin + 1] = (side[3 * bin + 1] ?? 0) + w * ny;
          side[3 * bin + 2] = (side[3 * bin + 2] ?? 0) + w * nrm.z;
        }
      }
    }
  });
  const byArea = [...surface].sort((x, y) => x.area - y.area);
  for (let i = 0; i < n; i++) {
    const most = Math.max(0, ...surface.map((sf) => sf.weight[i] ?? 0));
    const seen = byArea.find((sf) => (sf.weight[i] ?? 0) >= PAINT_SHARE * most);
    const w = seen?.weight[i] ?? 0;
    if (seen === undefined || w === 0) {
      continue;
    }
    for (let k = 0; k < 3; k++) {
      color[3 * i + k] = (seen.color[3 * i + k] ?? 0) / w;
    }
    finish[2 * i] = (seen.finish[2 * i] ?? 0) / w;
    finish[2 * i + 1] = (seen.finish[2 * i + 1] ?? 0) / w;
  }
  const halfWidthRad = new Float32Array(n);
  const centreRad = new Float32Array(n);
  for (let i = 0; i < n; i++) {
    const wi = weight[i] ?? 0;
    if (wi > 0) {
      halfWidthRad[i] = ((hi[i] ?? 0) - (lo[i] ?? 0)) / 2;
      centreRad[i] = ((hi[i] ?? 0) + (lo[i] ?? 0)) / 2;
    }
    for (const side of [front, back]) {
      const len = Math.hypot(side[3 * i] ?? 0, side[3 * i + 1] ?? 0, side[3 * i + 2] ?? 0);
      if (len > 0) {
        for (let k = 0; k < 3; k++) {
          side[3 * i + k] = (side[3 * i + k] ?? 0) / len;
        }
      } else {
        side[3 * i + 2] = side === front ? 1 : -1;
      }
    }
  }
  fillGaps(weight, [color, finish], [3, 2]);
  return {
    radiusM,
    hubRadiusM,
    blades,
    bladeAngleRad,
    halfWidthRad,
    centreRad,
    color,
    finish,
    normalFront: front,
    normalBack: back,
  };
}

/** Bins with no sample (outside the blade) take the nearest sampled bin's surface. */
function fillGaps(weight: Float32Array, arrays: Float32Array[], sizes: number[]): void {
  const sampled = [...weight.keys()].filter((i) => (weight[i] ?? 0) > 0);
  if (sampled.length === 0) {
    return;
  }
  for (let i = 0; i < weight.length; i++) {
    if ((weight[i] ?? 0) > 0) {
      continue;
    }
    const near = sampled.reduce((m, s) => (Math.abs(s - i) < Math.abs(m - i) ? s : m));
    arrays.forEach((arr, k) => {
      const size = sizes[k] ?? 1;
      for (let j = 0; j < size; j++) {
        arr[size * i + j] = arr[size * near + j] ?? 0;
      }
    });
  }
}

/** Angular width of the blade at three quarters of the radius, rad. */
export function bladeWidthRad(profile: BladeProfile): number {
  const bin = Math.min(PROFILE_BINS - 1, Math.floor(0.75 * PROFILE_BINS));
  return 2 * (profile.halfWidthRad[bin] ?? 0);
}

/**
 * How far the blade mesh has faded out (0 = solid blades, 1 = only the disc) when one exposure's
 * smear is `smearRad`.
 */
export function bladeFade(smearRad: number, widthRad: number): number {
  const w = Math.max(widthRad, 1e-3);
  const x = (smearRad / w - FADE_START) / (FADE_END - FADE_START);
  const t = Math.min(1, Math.max(0, x));
  return t * t * (3 - 2 * t);
}

function profileTexture(p: BladeProfile): DataTexture {
  const n = PROFILE_BINS;
  const data = new Float32Array(4 * n * 4);
  for (let i = 0; i < n; i++) {
    const row = (r: number, values: readonly number[]): void => {
      values.forEach((v, k) => {
        data[4 * (r * n + i) + k] = v;
      });
    };
    row(0, [
      p.halfWidthRad[i] ?? 0,
      p.centreRad[i] ?? 0,
      p.finish[2 * i] ?? 0,
      p.finish[2 * i + 1] ?? 0,
    ]);
    row(1, [p.color[3 * i] ?? 0, p.color[3 * i + 1] ?? 0, p.color[3 * i + 2] ?? 0, 0]);
    row(2, [
      p.normalFront[3 * i] ?? 0,
      p.normalFront[3 * i + 1] ?? 0,
      p.normalFront[3 * i + 2] ?? 1,
      0,
    ]);
    row(3, [
      p.normalBack[3 * i] ?? 0,
      p.normalBack[3 * i + 1] ?? 0,
      p.normalBack[3 * i + 2] ?? -1,
      0,
    ]);
  }
  const tex = new DataTexture(data, n, 4, RGBAFormat, FloatType);
  tex.minFilter = NearestFilter;
  tex.magFilter = NearestFilter;
  tex.needsUpdate = true;
  return tex;
}

const VERTEX_HEAD = /* glsl */ `
varying vec2 vDiscPos;
varying vec3 vDiscX;
varying vec3 vDiscY;
varying vec3 vDiscZ;
`;

const VERTEX_BODY = /* glsl */ `
vDiscPos = position.xy;
vDiscX = normalize( normalMatrix * vec3( 1.0, 0.0, 0.0 ) );
vDiscY = normalize( normalMatrix * vec3( 0.0, 1.0, 0.0 ) );
vDiscZ = normalize( normalMatrix * vec3( 0.0, 0.0, 1.0 ) );
`;

const FRAGMENT_HEAD = /* glsl */ `
#define PROFILE_BINS ${PROFILE_BINS}
uniform sampler2D uProfile;
uniform float uRadius;
uniform float uHubRadius;
uniform float uBladeAngle;
uniform float uPitch;      // angle between blades, rad
uniform float uSmear;      // angle swept in one exposure, rad
uniform float uSpin;       // +1: blades move counter-clockwise about +Z
uniform float uOpacity;    // fade-in of the disc against the blade mesh
varying vec2 vDiscPos;
varying vec3 vDiscX;
varying vec3 vDiscY;
varying vec3 vDiscZ;

vec4 discProfile( int row, float r ) {
  float x = clamp( r / uRadius * float( PROFILE_BINS ) - 0.5, 0.0, float( PROFILE_BINS - 1 ) );
  int i0 = int( floor( x ) );
  int i1 = min( i0 + 1, PROFILE_BINS - 1 );
  return mix( texelFetch( uProfile, ivec2( i0, row ), 0 ), texelFetch( uProfile, ivec2( i1, row ), 0 ), x - float( i0 ) );
}

// angle covered by blades along the sweep from 0 to x (blade windows [0, w) repeating every pitch)
float discCovered( float x, float w ) {
  return floor( x / uPitch ) * w + min( mod( x, uPitch ), w );
}
`;

const FRAGMENT_COVERAGE = /* glsl */ `
float discR = length( vDiscPos );
float discPhi = atan( vDiscPos.y, vDiscPos.x );
float discPx = length( fwidth( vDiscPos ) );
vec4 discShape = discProfile( 0, discR );
float discHalf = discShape.x;
// a point is covered while some blade is within the half-width of it; the blade swept back from
// its present angle through uSmear during the exposure (pixel width added as a box filter)
float discSweep = uSmear + discPx / max( discR, 1e-3 );
float discStart = uSpin * ( discPhi - uBladeAngle - discShape.y ) + discHalf;
float discCoverage = ( discCovered( discStart + discSweep, 2.0 * discHalf ) - discCovered( discStart, 2.0 * discHalf ) ) / discSweep;
discCoverage *= 1.0 - smoothstep( uRadius - discPx, uRadius + discPx, discR );
discCoverage *= smoothstep( uHubRadius - discPx, uHubRadius + discPx, discR );
diffuseColor.rgb = discProfile( 1, discR ).rgb;
diffuseColor.a = clamp( discCoverage, 0.0, 1.0 ) * uOpacity;
if ( diffuseColor.a < 0.002 ) discard;
`;

const FRAGMENT_FINISH = /* glsl */ `
roughnessFactor = discShape.w;
metalnessFactor = discShape.z;
`;

const FRAGMENT_NORMAL = /* glsl */ `
{
  // the blade surface facing the eye, turned to this point's radius (twist shades the disc)
  bool discFront = dot( vDiscZ, vViewPosition ) > 0.0; // vViewPosition points to the eye
  vec3 nb = discProfile( discFront ? 2 : 3, discR ).xyz;
  float c = cos( discPhi );
  float s = sin( discPhi );
  vec3 nl = vec3( nb.x * c - nb.y * s, nb.x * s + nb.y * c, nb.z );
  normal = normalize( nl.x * vDiscX + nl.y * vDiscY + nl.z * vDiscZ );
}
`;

/** Uniforms of one disc material, updated each frame. */
interface DiscUniforms {
  readonly uSmear: { value: number };
  readonly uOpacity: { value: number };
}

function discMaterial(
  profile: BladeProfile,
  spin: 1 | -1,
): {
  material: MeshStandardMaterial;
  uniforms: DiscUniforms;
} {
  const uniforms = {
    uProfile: { value: profileTexture(profile) },
    uRadius: { value: profile.radiusM },
    uHubRadius: { value: profile.hubRadiusM },
    uBladeAngle: { value: profile.bladeAngleRad },
    uPitch: { value: (2 * Math.PI) / profile.blades },
    uSmear: { value: 0 },
    uSpin: { value: spin },
    uOpacity: { value: 0 },
  };
  const material = new MeshStandardMaterial({
    color: 0xffffff,
    transparent: true,
    depthWrite: false,
    side: DoubleSide,
  });
  material.name = 'Mat_Prop_Disc_Blur';
  material.onBeforeCompile = (shader) => {
    Object.assign(shader.uniforms, uniforms);
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', `#include <common>\n${VERTEX_HEAD}`)
      .replace('#include <begin_vertex>', `#include <begin_vertex>\n${VERTEX_BODY}`);
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', `#include <common>\n${FRAGMENT_HEAD}`)
      .replace('#include <alphamap_fragment>', `#include <alphamap_fragment>\n${FRAGMENT_COVERAGE}`)
      .replace(
        '#include <metalnessmap_fragment>',
        `#include <metalnessmap_fragment>\n${FRAGMENT_FINISH}`,
      )
      .replace(
        '#include <normal_fragment_maps>',
        `#include <normal_fragment_maps>\n${FRAGMENT_NORMAL}`,
      );
  };
  material.customProgramCacheKey = () => 'prop-disc-blur';
  return { material, uniforms };
}

type StandardLike = Material & {
  color?: Color;
  map?: unknown;
  metalness?: number;
  roughness?: number;
  opacity: number;
};

function meshesUnder(root: Object3D): Mesh[] {
  const out: Mesh[] = [];
  root.traverse((o) => {
    if ((o as Mesh).isMesh === true) {
      out.push(o as Mesh);
    }
  });
  return out;
}

function primitiveOf(mesh: Mesh, toDisc: Matrix4, textured: Color): PropPrimitive {
  const geometry = mesh.geometry as BufferGeometry;
  const pos = geometry.getAttribute('position');
  const positions = new Float32Array(pos.count * 3);
  const v = new Vector3();
  for (let i = 0; i < pos.count; i++) {
    v.fromBufferAttribute(pos, i).applyMatrix4(toDisc);
    positions.set([v.x, v.y, v.z], 3 * i);
  }
  const m = (Array.isArray(mesh.material) ? mesh.material[0] : mesh.material) as StandardLike;
  const base = m.map ? textured : (m.color ?? textured);
  return {
    positions,
    indices: geometry.getIndex()?.array,
    color: [base.r, base.g, base.b],
    metalness: m.metalness ?? 0,
    roughness: m.roughness ?? 0.5,
  };
}

const builtDiscs = new WeakMap<Object3D, PropDisc>();

/** The drawing of one propeller: the blur disc and the blade meshes it replaces. */
export interface PropDisc {
  /** Sets this frame's look from the shaft speed (rpm, ≥ 0). */
  update(rpm: number): void;
  readonly profile: BladeProfile;
}

/**
 * The blur drawing of one propeller of `model`: `disc` is the flat disc node (a mesh in the
 * propeller's spin plane, centred on the shaft), `blades` the node holding the blade and hub
 * meshes (LOD0). Gives the disc its own material and the blade meshes their own copies of theirs,
 * so other clones of the model are untouched. Undefined when either node holds no mesh.
 */
export function createPropDisc(
  discNode: Object3D,
  bladesNode: Object3D,
  blades: number,
  spinSign: 1 | -1,
): PropDisc | undefined {
  const disc = meshesUnder(discNode)[0];
  const meshes = meshesUnder(bladesNode);
  if (disc === undefined || meshes.length === 0) {
    return undefined;
  }
  // built once per model clone: a second call (React may run a memo twice) must not read the
  // materials this one put in place
  const built = builtDiscs.get(disc);
  if (built !== undefined) {
    return built;
  }
  const root = discNode.parent ?? discNode;
  let top = root;
  while (top.parent !== null) {
    top = top.parent;
  }
  top.updateMatrixWorld(true);
  const fromWorld = new Matrix4().copy(disc.matrixWorld).invert();
  const discColor = (disc.material as StandardLike).color ?? new Color(0.2, 0.2, 0.2);
  const discPos = disc.geometry.getAttribute('position');
  let radiusM = 0;
  for (let i = 0; i < discPos.count; i++) {
    radiusM = Math.max(radiusM, Math.hypot(discPos.getX(i), discPos.getY(i)));
  }
  const prims = meshes.map((mesh) =>
    primitiveOf(mesh, new Matrix4().multiplyMatrices(fromWorld, mesh.matrixWorld), discColor),
  );
  const profile = bladeProfile(prims, blades, radiusM);
  const hubRadius = profile.hubRadiusM;
  const bladeMeshes = meshes.filter((_, i) => {
    const p = prims[i];
    let r = 0;
    for (let k = 0; p !== undefined && k < p.positions.length / 3; k++) {
      r = Math.max(r, radiusOf(p.positions, k));
    }
    return r > hubRadius;
  });
  // the blade meshes fade out: their own copies of the shared materials
  const fading = new Map<Material, StandardLike>();
  for (const mesh of bladeMeshes) {
    const own = (Array.isArray(mesh.material) ? mesh.material : [mesh.material]).map((m) => {
      let copy = fading.get(m);
      if (copy === undefined) {
        copy = m.clone() as StandardLike;
        fading.set(m, copy);
      }
      return copy;
    });
    mesh.material = Array.isArray(mesh.material) ? own : (own[0] as Material);
  }
  const { material, uniforms } = discMaterial(profile, spinSign);
  disc.material = material;
  const width = bladeWidthRad(profile);
  const prop: PropDisc = {
    profile,
    update(rpm: number): void {
      const smear = (Math.max(0, rpm) * 2 * Math.PI * EXPOSURE_S) / 60;
      const fade = bladeFade(smear, width);
      uniforms.uSmear.value = smear;
      uniforms.uOpacity.value = fade;
      // setShadowFlags in the renderer runs after this is built; a blur casts no solid shadow
      disc.castShadow = false;
      discNode.visible = fade > 0;
      bladesNode.visible = true;
      const solid = fade === 0;
      for (const mesh of bladeMeshes) {
        mesh.visible = fade < 1;
      }
      for (const m of fading.values()) {
        if (m.transparent === solid) {
          m.transparent = !solid;
          m.depthWrite = solid;
          m.needsUpdate = true;
        }
        m.opacity = 1 - fade;
      }
    },
  };
  builtDiscs.set(disc, prop);
  return prop;
}
