import { ShaderMaterial } from 'three';
import { describe, expect, it } from 'vitest';
import { cardHeight, createImpostors, drawnTo, keptAt, strideFor } from './tree-impostors.js';
import type { Tree } from './trees.js';

const trees = Array.from(
  { length: 500 },
  (_, i): Tree => ({
    kind: 'conifer',
    x: 8 * (i % 25),
    y: 0,
    z: 8 * Math.floor(i / 25),
    heightM: 20,
    crownM: 7,
    yawRad: 0,
    shade: 0.5,
  }),
);

describe('thinning of the woods', () => {
  it('draws every tree near the viewer and ever fewer past that', () => {
    expect(keptAt(100)).toBe(1);
    expect(keptAt(1000)).toBeLessThan(0.5);
    expect(keptAt(2000)).toBeLessThan(keptAt(1000));
  });

  it('leaves out of a tile exactly the trees that are not drawn that far', () => {
    for (const d of [700, 1200, 2400]) {
      const kept = Math.ceil(1000 * keptAt(d));
      expect(drawnTo(kept / 1000, 1e6)).toBeLessThanOrEqual(d + 5);
      expect(drawnTo((kept + 1) / 1000, 1e6)).toBeLessThan(d);
    }
    expect(drawnTo(0.001, 2500)).toBe(2500);
  });

  it('visits every place once', () => {
    for (const n of [1, 2, 7, 100, 3393]) {
      const step = strideFor(n);
      expect(new Set(Array.from({ length: n }, (_, i) => (i * step) % n)).size).toBe(n);
    }
  });
});

describe('createImpostors', () => {
  it('holds every tree once, the first ones spread over the tile', () => {
    const mesh = createImpostors(
      trees,
      new Uint8Array(500),
      () => 1,
      new ShaderMaterial(),
      2500,
      true,
    );
    const foot = mesh.geometry.getAttribute('foot');
    const at = Array.from({ length: 500 }, (_, i) => `${foot.getX(i)},${foot.getZ(i)}`);
    expect(new Set(at).size).toBe(500);
    for (let i = 1; i < 500; i++) {
      expect(foot.getW(i)).toBeLessThanOrEqual(foot.getW(i - 1));
    }
    const rows = new Set(Array.from({ length: 40 }, (_, i) => foot.getZ(i)));
    expect(rows.size).toBeGreaterThan(15);
  });
});

describe('cardHeight', () => {
  it('is the height from the side and the crown from above', () => {
    expect(cardHeight(20, 6, 0)).toBeCloseTo(20);
    expect(cardHeight(20, 6, Math.PI / 2)).toBeCloseTo(6);
  });
});
