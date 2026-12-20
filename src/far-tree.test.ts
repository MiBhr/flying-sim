import { describe, expect, it } from 'vitest';
import { unitTreeGeometry } from './far-tree.js';

describe('unitTreeGeometry', () => {
  for (const [kind, distant] of [
    ['broadleaf', false],
    ['broadleaf', true],
    ['conifer', false],
    ['conifer', true],
  ] as const) {
    it(`${kind}${distant ? ', distant' : ''}: unit height and crown, standing on the origin, coloured`, () => {
      const g = unitTreeGeometry(kind, distant);
      expect(g.getAttribute('position').count / 3).toBeLessThan(distant ? 30 : 100);
      g.computeBoundingBox();
      const box = g.boundingBox;
      expect(box?.min.x).toBeCloseTo(-0.5, 6);
      expect(box?.max.x).toBeCloseTo(0.5, 6);
      expect(box?.min.y).toBeCloseTo(0, 6);
      expect(box?.max.y).toBeCloseTo(1, 6);
      expect(box?.min.z).toBeCloseTo(-0.5, 6);
      expect(box?.max.z).toBeCloseTo(0.5, 6);
      expect(g.getAttribute('color').count).toBe(g.getAttribute('position').count);
    });
  }
});
