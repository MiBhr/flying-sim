import { describe, expect, it } from 'vitest';
import { meshPositions, nodePositions, readGlb } from './glb.js';
import {
  AIRCRAFT_IDS,
  collidersPath,
  modelPath,
  readPublicFile,
} from './test-files.test-helpers.js';

describe('readGlb', () => {
  it.each(AIRCRAFT_IDS)('reads both files of %s with their binary chunk', async (id) => {
    for (const path of [modelPath(id), collidersPath(id)]) {
      const glb = readGlb(await readPublicFile(path));
      expect(glb.json.nodes.length).toBeGreaterThan(0);
      expect(glb.bin).toBeDefined();
    }
  });

  it('rejects bytes that are not a glTF binary', () => {
    expect(() => readGlb(new Uint8Array(12))).toThrow(/not a glTF binary/);
  });
});

describe('nodePositions', () => {
  it('composes the root Aircraft node: pzl_los Pt_AC_Wing lies at the wing panels ac_m', async () => {
    const glb = readGlb(await readPublicFile(modelPath('pzl_los')));
    const p = nodePositions(glb.json).get('Pt_AC_Wing');
    expect(p?.x).toBeCloseTo(0, 4);
    expect(p?.y).toBeCloseTo(0.08835, 4);
    expect(p?.z).toBeCloseTo(-0.40247, 4);
  });

  it('main gear contacts are mirror images', async () => {
    const glb = readGlb(await readPublicFile(modelPath('pzl_los')));
    const nodes = nodePositions(glb.json);
    const l = nodes.get('Pt_Gear_Contact_Main_L');
    const r = nodes.get('Pt_Gear_Contact_Main_R');
    expect(l?.x).toBeCloseTo(-(r?.x ?? Number.NaN), 6);
    expect(l?.y).toBeCloseTo(r?.y ?? Number.NaN, 6);
  });
});

describe('meshPositions', () => {
  it.each([
    ['fokker_d7', 116],
    ['pzl_los', 115],
  ])('COL_Hull of %s has %i unique points', async (id, count) => {
    const glb = readGlb(await readPublicFile(collidersPath(id)));
    expect(meshPositions(glb, 'COL_Hull')).toHaveLength(count);
  });

  it('throws for a node without a mesh', async () => {
    const glb = readGlb(await readPublicFile(modelPath('pzl_los')));
    expect(() => meshPositions(glb, 'Pt_AC_Wing')).toThrow(/Pt_AC_Wing/);
  });
});
