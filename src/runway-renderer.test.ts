import { ShaderChunk } from 'three';
import { describe, expect, it } from 'vitest';
import {
  pulledVertexShader,
  RUNWAY_DEPTH_PULL,
  RUNWAY_LAYER_LIFT_M,
  rectsGeometry,
} from './runway-renderer.js';

describe('rectsGeometry', () => {
  it('two triangles per rectangle, wound to face +Y, covering the rectangle', () => {
    const g = rectsGeometry([{ centerX: 1, centerZ: -2, widthM: 4, lengthM: 6 }]);
    const p = g.getAttribute('position');
    expect(p.count).toBe(6);
    for (let t = 0; t < 2; t++) {
      const v = [0, 1, 2].map((k) => [p.getX(t * 3 + k), p.getY(t * 3 + k), p.getZ(t * 3 + k)]);
      const [a, b, c] = v as [number[], number[], number[]];
      const u = [(b[0] ?? 0) - (a[0] ?? 0), (b[2] ?? 0) - (a[2] ?? 0)];
      const w = [(c[0] ?? 0) - (a[0] ?? 0), (c[2] ?? 0) - (a[2] ?? 0)];
      // y of (b − a) × (c − a)
      expect((u[1] ?? 0) * (w[0] ?? 0) - (u[0] ?? 0) * (w[1] ?? 0)).toBeGreaterThan(0);
    }
    g.computeBoundingBox();
    expect(g.boundingBox?.min.toArray()).toEqual([-1, 0, -5]);
    expect(g.boundingBox?.max.toArray()).toEqual([3, 0, 1]);
  });

  it('lifted: every vertex at the given height, the strip layers a few centimetres apart', () => {
    const g = rectsGeometry([{ centerX: 0, centerZ: 0, widthM: 2, lengthM: 2 }], 0.08);
    const p = g.getAttribute('position');
    for (let i = 0; i < p.count; i++) {
      expect(p.getY(i)).toBeCloseTo(0.08, 6);
    }
    expect(RUNWAY_LAYER_LIFT_M).toBeGreaterThanOrEqual(0.03);
    expect(3 * RUNWAY_LAYER_LIFT_M).toBeLessThanOrEqual(0.2);
  });

  it('the strip is pulled towards the camera in depth only: the view position is scaled after projection', () => {
    const src = `void main() {\n#include <project_vertex>\n#include <logdepthbuf_vertex>\n}`;
    const out = pulledVertexShader(src);
    const project = out.indexOf('#include <project_vertex>');
    const pull = out.indexOf('mvPosition.xyz *= 1.0 - usfDepthPull;');
    const reproject = out.indexOf('gl_Position = projectionMatrix * mvPosition;');
    expect(project).toBeGreaterThanOrEqual(0);
    expect(pull).toBeGreaterThan(project);
    expect(reproject).toBeGreaterThan(pull);
    // before the log depth reads gl_Position.w
    expect(out.indexOf('#include <logdepthbuf_vertex>')).toBeGreaterThan(reproject);
    expect(out).toContain('uniform float usfDepthPull;');
    // three's chunk still names the view position mvPosition
    expect(ShaderChunk.project_vertex).toContain('mvPosition = modelViewMatrix * mvPosition;');
    expect(() => pulledVertexShader('void main() {}')).toThrow();
    // covers the terrain's level-of-detail error (≈ 0.3 % of the distance), yet stays small
    expect(RUNWAY_DEPTH_PULL).toBeGreaterThanOrEqual(0.005);
    expect(RUNWAY_DEPTH_PULL).toBeLessThanOrEqual(0.02);
  });
});
