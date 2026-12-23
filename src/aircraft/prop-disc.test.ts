import { BufferAttribute, BufferGeometry, Group, Mesh, MeshStandardMaterial } from 'three';
import { describe, expect, it } from 'vitest';
import { readGlb } from '../flight/glb.js';
import { modelPath, readPublicFile } from '../flight/test-files.test-helpers.js';
import {
  bladeFade,
  bladeProfile,
  bladeWidthRad,
  createPropDisc,
  PROFILE_BINS,
  type PropPrimitive,
} from './prop-disc.js';

interface RawJson {
  nodes: { name?: string; mesh?: number }[];
  meshes: {
    primitives: { attributes: Record<string, number>; indices?: number; material?: number }[];
  }[];
  accessors: { bufferView: number; byteOffset?: number; count: number; componentType: number }[];
  bufferViews: { byteOffset?: number; byteLength: number }[];
  materials: {
    pbrMetallicRoughness?: {
      baseColorFactor?: number[];
      baseColorTexture?: unknown;
      metallicFactor?: number;
      roughnessFactor?: number;
    };
  }[];
}

/** The primitives of a node's mesh in its own frame (the shipped props have no node offsets). */
async function primitives(id: string, node: string): Promise<PropPrimitive[]> {
  const glb = readGlb(await readPublicFile(modelPath(id)));
  const json = glb.json as unknown as RawJson;
  const bin = glb.bin as Uint8Array;
  const read = (accessor: number): Float32Array | Uint16Array | Uint32Array => {
    const a = json.accessors[accessor];
    const v = a === undefined ? undefined : json.bufferViews[a.bufferView];
    if (a === undefined || v === undefined) {
      throw new Error('accessor');
    }
    const start = bin.byteOffset + (v.byteOffset ?? 0) + (a.byteOffset ?? 0);
    const copy = bin.buffer.slice(start, start + v.byteLength - (a.byteOffset ?? 0));
    if (a.componentType === 5126) {
      return new Float32Array(copy, 0, a.count * 3);
    }
    return a.componentType === 5125
      ? new Uint32Array(copy, 0, a.count)
      : new Uint16Array(copy, 0, a.count);
  };
  const mesh = json.meshes[json.nodes.find((n) => n.name === node)?.mesh ?? -1];
  return (mesh?.primitives ?? []).map((p) => {
    const pbr = json.materials[p.material ?? -1]?.pbrMetallicRoughness ?? {};
    const c = pbr.baseColorTexture ? [0.17, 0.09, 0.03] : (pbr.baseColorFactor ?? [1, 1, 1]);
    return {
      positions: read(p.attributes.POSITION ?? -1),
      indices: p.indices === undefined ? undefined : read(p.indices),
      color: [c[0] ?? 0, c[1] ?? 0, c[2] ?? 0],
      metalness: pbr.metallicFactor ?? 1,
      roughness: pbr.roughnessFactor ?? 1,
    };
  });
}

const at = (frac: number): number => Math.min(PROFILE_BINS - 1, Math.floor(frac * PROFILE_BINS));

describe('bladeProfile', () => {
  it('a straight blade 0.2 m wide along +X: half-width 0.1/r, centred, hub left out', () => {
    // two triangles from r = 0.2 to 1, y in [−0.1, 0.1]; a small hub quad
    const blade: PropPrimitive = {
      positions: [0.2, -0.1, 0, 1, -0.1, 0, 1, 0.1, 0, 0.2, 0.1, 0],
      indices: [0, 1, 2, 0, 2, 3],
      color: [1, 0, 0],
      metalness: 0,
      roughness: 0.4,
    };
    const hub: PropPrimitive = {
      positions: [-0.1, -0.1, 0, 0.1, -0.1, 0, 0.1, 0.1, 0],
      color: [0, 0, 1],
      metalness: 1,
      roughness: 0.2,
    };
    const p = bladeProfile([blade, hub], 2, 1);
    // blade 0 runs through a tip corner; the centre offset brings it back onto +X
    expect(Math.abs(p.bladeAngleRad)).toBeCloseTo(Math.atan2(0.1, 1), 3);
    expect(p.hubRadiusM).toBeCloseTo(Math.hypot(0.1, 0.1), 6);
    const i = at(0.5);
    expect(p.bladeAngleRad + (p.centreRad[i] ?? 0)).toBeCloseTo(0, 2);
    const r = (i + 0.5) / PROFILE_BINS;
    expect(p.halfWidthRad[i]).toBeGreaterThan(Math.atan(0.1 / (r + 0.01)) * 0.9);
    expect(p.halfWidthRad[i]).toBeLessThan(Math.atan(0.1 / (r - 0.01)) * 1.05);
    expect([...p.color.slice(3 * i, 3 * i + 3)]).toEqual([1, 0, 0]);
    expect(p.normalFront[3 * i + 2]).toBeCloseTo(1, 6);
  });

  it('fokker_d7 wooden blade: wide near the hub, narrow at the tip, 2 blades', async () => {
    const p = bladeProfile(await primitives('fokker_d7', 'Prop_1_Mesh'), 2, 1.39);
    const root = p.halfWidthRad[at(0.25)] ?? 0;
    const tip = p.halfWidthRad[at(0.9)] ?? 0;
    expect(root).toBeGreaterThan(2 * tip);
    expect(tip).toBeGreaterThan(0);
    expect(p.hubRadiusM).toBeLessThan(0.2);
  });

  it('pzl_los blades are bare metal in front out to the tip, black behind', async () => {
    const p = bladeProfile(await primitives('pzl_los', 'Prop_1_Mesh'), 3, 1.75);
    for (const r of [0.5, 0.97]) {
      const i = at(r);
      expect(Math.abs((p.color[3 * i] ?? 0) - (p.color[3 * i + 2] ?? 0))).toBeLessThan(0.05);
    }
    expect(bladeWidthRad(p)).toBeGreaterThan(0);
  });

  it('b25 blades carry a painted tip ring', async () => {
    const p = bladeProfile(await primitives('b25', 'Prop_1_Mesh'), 3, 1.92);
    const mid = at(0.5);
    const tip = at(0.97);
    // the tips are yellow: red well above blue there, no colour at mid radius
    expect((p.color[3 * tip] ?? 0) - (p.color[3 * tip + 2] ?? 0)).toBeGreaterThan(0.2);
    expect(Math.abs((p.color[3 * mid] ?? 0) - (p.color[3 * mid + 2] ?? 0))).toBeLessThan(0.05);
    expect(bladeWidthRad(p)).toBeGreaterThan(0);
  });
});

describe('bladeFade', () => {
  it('solid blades while the smear is under a blade width, disc only past three', () => {
    expect(bladeFade(0, 0.2)).toBe(0);
    expect(bladeFade(0.2, 0.2)).toBe(0);
    expect(bladeFade(0.4, 0.2)).toBeCloseTo(0.5, 6);
    expect(bladeFade(0.6, 0.2)).toBe(1);
  });
});

describe('createPropDisc', () => {
  function rig() {
    const disc = new Mesh(
      new BufferGeometry().setAttribute(
        'position',
        new BufferAttribute(new Float32Array([1, 0, 0, -1, 0, 0, 0, 1, 0, 0, -1, 0]), 3),
      ),
      new MeshStandardMaterial(),
    );
    const bladeMaterial = new MeshStandardMaterial();
    const blade = new Mesh(
      new BufferGeometry().setAttribute(
        'position',
        new BufferAttribute(new Float32Array([0.2, -0.1, 0, 1, -0.1, 0, 1, 0.1, 0]), 3),
      ),
      bladeMaterial,
    );
    const hub = new Mesh(
      new BufferGeometry().setAttribute(
        'position',
        new BufferAttribute(new Float32Array([-0.1, 0, 0, 0.1, 0, 0, 0, 0.1, 0]), 3),
      ),
      new MeshStandardMaterial(),
    );
    const blades = new Group().add(blade, hub);
    new Group().add(disc, blades);
    return { disc, blades, blade, hub, bladeMaterial };
  }

  it('at rest only the solid blades show; at speed only the disc and the hub', () => {
    const { disc, blades, blade, hub, bladeMaterial } = rig();
    const prop = createPropDisc(disc, blades, 2, 1);
    expect(prop).toBeDefined();
    expect(blade.material).not.toBe(bladeMaterial); // its own copy fades
    prop?.update(0);
    expect([disc.visible, blade.visible, hub.visible]).toEqual([false, true, true]);
    expect((blade.material as MeshStandardMaterial).transparent).toBe(false);
    prop?.update(2000);
    expect([disc.visible, blade.visible, hub.visible]).toEqual([true, false, true]);
    expect(disc.castShadow).toBe(false);
  });
});
