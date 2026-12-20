import { describe, expect, it } from 'vitest';
import type { Tree } from './scenery.js';
import { leafTexture, TREE_VARIANTS, treeModel, treeVariant } from './tree-models.js';

describe('treeModel', () => {
  for (const kind of ['broadleaf', 'conifer'] as const) {
    for (let v = 0; v < TREE_VARIANTS[kind]; v++) {
      it(`${kind} ${v}: unit height and crown on the origin, textured leaves with bent normals`, () => {
        const { bark, leaves } = treeModel(kind, v);
        const box = bark.boundingBox?.clone().union(leaves.boundingBox ?? bark.boundingBox);
        expect(box?.min.x).toBeCloseTo(-0.5, 6);
        expect(box?.max.x).toBeCloseTo(0.5, 6);
        expect(box?.min.y).toBeCloseTo(0, 6);
        expect(box?.max.y).toBeCloseTo(1, 6);
        expect(box?.min.z).toBeCloseTo(-0.5, 6);
        expect(box?.max.z).toBeCloseTo(0.5, 6);
        for (const g of [bark, leaves]) {
          const n = g.getAttribute('position').count;
          expect(g.getAttribute('normal').count).toBe(n);
          expect(g.getAttribute('uv').count).toBe(n);
          expect(g.getAttribute('color').count).toBe(n);
          expect(g.index?.count ?? 0).toBeGreaterThan(0);
        }
        // enough cards to fill a crown, few enough for a few thousand near trees
        const cards = (leaves.index?.count ?? 0) / 3;
        expect(cards).toBeGreaterThan(80);
        expect(cards + (bark.index?.count ?? 0) / 3).toBeLessThan(800);
        // the leaves light from above more than from below: normals bent up out of the crown
        const ny = leaves.getAttribute('normal');
        let up = 0;
        for (let i = 0; i < ny.count; i++) {
          up += ny.getY(i);
        }
        expect(up / ny.count).toBeGreaterThan(0.1);
      });
    }
  }

  it('is deterministic', () => {
    const a = treeModel('broadleaf', 1).leaves.getAttribute('position').array;
    const b = treeModel('broadleaf', 1).leaves.getAttribute('position').array;
    expect(Array.from(a)).toEqual(Array.from(b));
  });
});

describe('treeVariant', () => {
  it('spreads the trees over every archetype of their kind', () => {
    const seen = new Set<number>();
    for (let i = 0; i < 200; i++) {
      const t: Tree = {
        kind: 'broadleaf',
        x: i * 7.3,
        y: 0,
        z: i * -3.1,
        heightM: 10,
        crownM: 6,
        yawRad: 0,
        shade: 0.5,
      };
      const v = treeVariant(t);
      expect(v).toBeGreaterThanOrEqual(0);
      expect(v).toBeLessThan(TREE_VARIANTS.broadleaf);
      seen.add(v);
    }
    expect(seen.size).toBe(TREE_VARIANTS.broadleaf);
  });
});

describe('leafTexture', () => {
  for (const kind of ['broadleaf', 'conifer'] as const) {
    it(`${kind}: partly opaque green foliage, transparent texels bled to the foliage colour`, () => {
      const { size, data } = leafTexture(kind);
      expect(data.length).toBe(size * size * 4);
      let opaque = 0;
      for (let i = 0; i < data.length; i += 4) {
        const a = data[i + 3] ?? 0;
        expect(a === 0 || a === 255).toBe(true);
        if (a === 255) {
          opaque++;
        }
        // green dominates every texel, opaque or not (no black fringe under filtering)
        expect(data[i + 1] ?? 0).toBeGreaterThan(data[i + 2] ?? 0);
      }
      const coverage = opaque / (size * size);
      expect(coverage).toBeGreaterThan(0.25);
      expect(coverage).toBeLessThan(0.85);
    });
  }
});
