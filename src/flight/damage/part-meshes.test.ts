// Which model nodes go with which part (damage model spec §7).

import type { Vec3 } from '@usf/core';
import { describe, expect, it } from 'vitest';
import { loadAirframe } from '../airframes.test-helpers.js';
import { meshPositions, readGlb } from '../glb.js';
import { modelPath, readPublicFile } from '../test-files.test-helpers.js';
import { nodesByPart, PART_NODE_GROUPS } from './part-meshes.js';

/** Every child of `Exterior` and `Engine_Bay` with its meshes' bounding-box centre, model frame. */
async function nodeCentres(id: string): Promise<{ name: string; centre: Vec3 }[]> {
  const glb = readGlb(await readPublicFile(modelPath(id)));
  const nodes = glb.json.nodes;
  const out: { name: string; centre: Vec3 }[] = [];
  for (const group of PART_NODE_GROUPS) {
    const g = nodes.find((n) => n.name === group);
    for (const c of g?.children ?? []) {
      const points: Vec3[] = [];
      const stack = [c];
      while (stack.length > 0) {
        const i = stack.pop() as number;
        const n = nodes[i];
        if (n?.mesh !== undefined && n.name !== undefined) {
          points.push(...meshPositions(glb, n.name));
        }
        stack.push(...(n?.children ?? []));
      }
      const name = nodes[c]?.name;
      if (points.length === 0 || name === undefined) {
        continue;
      }
      const lo = (k: 'x' | 'y' | 'z') => Math.min(...points.map((p) => p[k]));
      const hi = (k: 'x' | 'y' | 'z') => Math.max(...points.map((p) => p[k]));
      out.push({
        name,
        centre: {
          x: (lo('x') + hi('x')) / 2,
          y: (lo('y') + hi('y')) / 2,
          z: (lo('z') + hi('z')) / 2,
        },
      });
    }
  }
  return out;
}

describe('nodesByPart', () => {
  it('fokker_d7: wing panels, propeller and tailplane take their own nodes', async () => {
    const airframe = await loadAirframe('fokker_d7');
    const byPart = nodesByPart(await nodeCentres('fokker_d7'), airframe.parts?.parts ?? []);
    expect(byPart.get('Wing_Upper_L')).toEqual(
      expect.arrayContaining(['Wing_Upper_L', 'Wing_Upper_L_Markings', 'Aileron_Upper_L_Hinge']),
    );
    expect(byPart.get('Prop_1')).toContain('Prop_1');
    expect(byPart.get('StabH')).toEqual(expect.arrayContaining(['Stab_H_L', 'Stab_H_R']));
    expect(byPart.get('Wing_Upper_R')).not.toContain('Wing_Upper_L');
  });

  it('the fuselage is never broken off, so it lists no nodes', async () => {
    const airframe = await loadAirframe('fokker_d7');
    const byPart = nodesByPart(await nodeCentres('fokker_d7'), airframe.parts?.parts ?? []);
    expect(byPart.has('Fuselage')).toBe(false);
  });

  it('pzl_los: each nacelle takes its engine', async () => {
    const airframe = await loadAirframe('pzl_los');
    const byPart = nodesByPart(await nodeCentres('pzl_los'), airframe.parts?.parts ?? []);
    expect(byPart.get('Nacelle_L')).toEqual(expect.arrayContaining(['Nacelle_L', 'Engine_L']));
    expect(byPart.get('Prop_2')).toContain('Prop_2');
  });
});
