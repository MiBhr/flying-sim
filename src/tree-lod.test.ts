import { ShaderLib } from 'three';
import { describe, expect, it } from 'vitest';
import { lodVertexShader, TreeGrid } from './tree-lod.js';
import type { Tree } from './trees.js';

/** 5000 trees over 20 km × 20 km, off any grid. */
const trees = Array.from(
  { length: 5000 },
  (_, i): Tree => ({
    kind: 'broadleaf',
    x: ((i * 7919.3) % 20000) - 10000,
    y: 0,
    z: ((i * 104729.7) % 20000) - 10000,
    heightM: 10,
    crownM: 6,
    yawRad: 0,
    shade: 0,
  }),
);

describe('TreeGrid', () => {
  it('finds exactly the trees within the radius', () => {
    const grid = new TreeGrid(trees);
    for (const [x, z, r] of [
      [0, 0, 360],
      [6000, 8000, 250],
      [-1234, 567, 90],
    ] as const) {
      const found = new Set(grid.near(x, z, r));
      trees.forEach((t, i) => {
        expect(found.has(i)).toBe((t.x - x) ** 2 + (t.z - z) ** 2 <= r * r);
      });
    }
  });
});

describe('lodVertexShader', () => {
  for (const side of ['near', 'far'] as const) {
    it(`${side}: declares the uniforms and moves the other side's instances out of view`, () => {
      const s = lodVertexShader(ShaderLib.standard.vertexShader, side);
      expect(s).toContain('uniform vec3 uTreeViewer;');
      expect(s).toContain('gl_Position = vec4(2.0, 2.0, 2.0, 1.0);');
      expect(s).toContain(side === 'far' ? '1.0 * (distance' : '-1.0 * (distance');
      expect(s.indexOf('#include <project_vertex>')).toBeLessThan(s.indexOf('treeFoot'));
    });
  }
});
