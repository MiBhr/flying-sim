// Minimal binary glTF (.glb) reader for the flight model: the JSON chunk, the binary chunk,
// composed node positions and mesh vertex positions. No rendering library; runs in Node tests
// and in the browser. Only what the aircraft files use (TRS nodes, float32 POSITION).

import { type Quat, quatRotateVec3, type Vec3 } from '@usf/core';
import { type Primitive, type PrimitiveShape, quatFromEulerDeg } from './damage/primitive.js';

export interface GltfNode {
  readonly name?: string;
  readonly children?: readonly number[];
  readonly translation?: readonly [number, number, number];
  readonly rotation?: readonly [number, number, number, number];
  readonly scale?: readonly [number, number, number];
  readonly matrix?: readonly number[];
  readonly mesh?: number;
  readonly extras?: Readonly<Record<string, unknown>>;
}

export interface GltfJson {
  readonly nodes: readonly GltfNode[];
  readonly meshes?: readonly {
    readonly primitives: readonly { readonly attributes: Readonly<Record<string, number>> }[];
  }[];
  readonly accessors?: readonly {
    readonly bufferView?: number;
    readonly byteOffset?: number;
    readonly componentType: number;
    readonly count: number;
    readonly type: string;
  }[];
  readonly bufferViews?: readonly {
    readonly byteOffset?: number;
    readonly byteLength: number;
    readonly byteStride?: number;
  }[];
}

export interface Glb {
  readonly json: GltfJson;
  readonly bin: Uint8Array | undefined;
}

const MAGIC_GLTF = 0x46546c67;
const CHUNK_JSON = 0x4e4f534a;
const CHUNK_BIN = 0x004e4942;
const FLOAT32 = 5126;

export function readGlb(bytes: Uint8Array): Glb {
  const view = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
  if (bytes.byteLength < 20 || view.getUint32(0, true) !== MAGIC_GLTF) {
    throw new Error('glb: not a glTF binary');
  }
  if (view.getUint32(4, true) !== 2) {
    throw new Error(`glb: unsupported version ${view.getUint32(4, true)}`);
  }
  const jsonLength = view.getUint32(12, true);
  if (view.getUint32(16, true) !== CHUNK_JSON) {
    throw new Error('glb: first chunk is not JSON');
  }
  const json = JSON.parse(
    new TextDecoder().decode(bytes.subarray(20, 20 + jsonLength)),
  ) as GltfJson;
  let bin: Uint8Array | undefined;
  const binHeader = 20 + jsonLength;
  if (bytes.byteLength >= binHeader + 8 && view.getUint32(binHeader + 4, true) === CHUNK_BIN) {
    const binLength = view.getUint32(binHeader, true);
    bin = bytes.subarray(binHeader + 8, binHeader + 8 + binLength);
  }
  return { json, bin };
}

/** Maps a point from node `index`'s local frame to the scene frame (through every ancestor). */
function sceneMapper(json: GltfJson): (index: number, p: Vec3) => Vec3 {
  const parent = new Map<number, number>();
  json.nodes.forEach((node, i) => {
    for (const child of node.children ?? []) {
      parent.set(child, i);
    }
  });
  return (index, p) => {
    let point = p;
    for (let i: number | undefined = index; i !== undefined; i = parent.get(i)) {
      const node = json.nodes[i];
      if (node === undefined) {
        throw new Error(`glb: node ${i} is missing`);
      }
      if (node.matrix !== undefined) {
        throw new Error(`glb: node "${node.name ?? i}" uses a matrix; only TRS is supported`);
      }
      const [sx, sy, sz] = node.scale ?? [1, 1, 1];
      const [rx, ry, rz, rw] = node.rotation ?? [0, 0, 0, 1];
      const [tx, ty, tz] = node.translation ?? [0, 0, 0];
      const rotation: Quat = { x: rx, y: ry, z: rz, w: rw };
      const r = quatRotateVec3(rotation, { x: point.x * sx, y: point.y * sy, z: point.z * sz });
      point = { x: r.x + tx, y: r.y + ty, z: r.z + tz };
    }
    return point;
  };
}

/** Origin of every named node in the scene frame (the model frame: origin = centre of mass). */
export function nodePositions(json: GltfJson): ReadonlyMap<string, Vec3> {
  const toScene = sceneMapper(json);
  const result = new Map<string, Vec3>();
  json.nodes.forEach((node, i) => {
    if (node.name !== undefined) {
      result.set(node.name, toScene(i, { x: 0, y: 0, z: 0 }));
    }
  });
  return result;
}

/** POSITION vertices of node `nodeName`'s mesh in the scene frame, deduplicated at 1e-5 m. */
export function meshPositions(glb: Glb, nodeName: string): readonly Vec3[] {
  const { json, bin } = glb;
  const index = json.nodes.findIndex((n) => n.name === nodeName);
  const node = json.nodes[index];
  const mesh = node?.mesh === undefined ? undefined : json.meshes?.[node.mesh];
  if (node === undefined || mesh === undefined) {
    throw new Error(`glb: node "${nodeName}" has no mesh`);
  }
  if (bin === undefined) {
    throw new Error('glb: no binary chunk');
  }
  const toScene = sceneMapper(json);
  const view = new DataView(bin.buffer, bin.byteOffset, bin.byteLength);
  const seen = new Set<string>();
  const points: Vec3[] = [];
  for (const primitive of mesh.primitives) {
    const accessorIndex = primitive.attributes.POSITION;
    const accessor = accessorIndex === undefined ? undefined : json.accessors?.[accessorIndex];
    const bufferView =
      accessor?.bufferView === undefined ? undefined : json.bufferViews?.[accessor.bufferView];
    if (accessor === undefined || bufferView === undefined) {
      throw new Error(`glb: mesh of "${nodeName}" has no POSITION data`);
    }
    if (accessor.componentType !== FLOAT32 || accessor.type !== 'VEC3') {
      throw new Error(`glb: POSITION of "${nodeName}" is not float32 VEC3`);
    }
    const stride = bufferView.byteStride ?? 12;
    const start = (bufferView.byteOffset ?? 0) + (accessor.byteOffset ?? 0);
    for (let v = 0; v < accessor.count; v++) {
      const at = start + v * stride;
      const p = toScene(index, {
        x: view.getFloat32(at, true),
        y: view.getFloat32(at + 4, true),
        z: view.getFloat32(at + 8, true),
      });
      const key = `${Math.round(p.x * 1e5)},${Math.round(p.y * 1e5)},${Math.round(p.z * 1e5)}`;
      if (!seen.has(key)) {
        seen.add(key);
        points.push(p);
      }
    }
  }
  return points;
}

const PRIMITIVE_NAME = /^COL_(.+)_(box|capsule|sphere)$/;

function extrasVec(e: Readonly<Record<string, unknown>>, key: string, name: string): Vec3 {
  const v = e[key] as { x?: unknown; y?: unknown; z?: unknown } | undefined;
  if (
    v === undefined ||
    typeof v.x !== 'number' ||
    typeof v.y !== 'number' ||
    typeof v.z !== 'number'
  ) {
    throw new Error(`glb: collider "${name}" has no extras.${key}`);
  }
  return { x: v.x, y: v.y, z: v.z };
}

/**
 * Full extents of a collider. The file keeps the USF `ColliderData` convention: box: full edge
 * lengths; sphere: x = radius; capsule: x = radius, y = segment length between the caps.
 */
function fullSize(shape: PrimitiveShape, s: Vec3): Vec3 {
  if (shape === 'box') {
    return s;
  }
  const d = 2 * s.x;
  return { x: d, y: shape === 'capsule' ? s.y + d : d, z: d };
}

/**
 * The part primitives of a colliders file (damage model spec §1): every `COL_<Name>_<shape>` node
 * but `COL_Bounds_*`, with its offset, orientation (XYZ Euler, degrees) and full size.
 */
export function colliderPrimitives(glb: Glb): readonly Primitive[] {
  const out: Primitive[] = [];
  for (const node of glb.json.nodes) {
    const m = PRIMITIVE_NAME.exec(node.name ?? '');
    if (m === null || m[1] === 'Bounds' || node.extras === undefined) {
      continue;
    }
    const name = m[1] as string;
    const shape = m[2] as PrimitiveShape;
    out.push({
      name,
      shape,
      center: extrasVec(node.extras, 'offset', name),
      rotation: quatFromEulerDeg(extrasVec(node.extras, 'orientation_deg', name)),
      size: fullSize(shape, extrasVec(node.extras, 'size', name)),
    });
  }
  return out;
}
