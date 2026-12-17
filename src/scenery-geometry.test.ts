import { describe, expect, it } from 'vitest';
import { AIRFIELDS, toLocal, toWorld } from './airfields.js';
import { BUILDING_TYPES, buildingFootprint } from './buildings.js';
import { buildingsGeometry, unitTreeGeometry } from './scenery-geometry.js';

describe('unitTreeGeometry', () => {
  for (const kind of ['broadleaf', 'conifer'] as const) {
    it(`${kind}: unit height and crown, standing on the origin, coloured`, () => {
      const g = unitTreeGeometry(kind);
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

describe('buildingsGeometry', () => {
  for (const a of AIRFIELDS) {
    for (const b of a.buildings) {
      it(`${a.id} ${b.kind} at (${b.centerX}, ${b.centerZ}): within its footprint, up to its ridge`, () => {
        const g = buildingsGeometry([{ ...a, buildings: [b] }]);
        const p = g.getAttribute('position');
        const f = buildingFootprint(b);
        const t = BUILDING_TYPES[b.kind];
        // the door and the glazing stand 5 cm proud of the walls
        const e = 0.06;
        let top = 0;
        for (let i = 0; i < p.count; i++) {
          const l = toLocal(a, p.getX(i), p.getZ(i));
          expect(l.x).toBeGreaterThanOrEqual(f.minX - e);
          expect(l.x).toBeLessThanOrEqual(f.maxX + e);
          expect(l.z).toBeGreaterThanOrEqual(f.minZ - e);
          expect(l.z).toBeLessThanOrEqual(f.maxZ + e);
          expect(p.getY(i)).toBeGreaterThanOrEqual(0);
          top = Math.max(top, p.getY(i));
        }
        expect(top).toBeCloseTo(t.ridgeM, 6);
      });
    }
  }

  it('faces wound outward: the walls of a box-shaped building face away from its centre', () => {
    const a = AIRFIELDS[0];
    if (a === undefined) {
      throw new Error('airfield');
    }
    const b = a.buildings.find((x) => x.kind === 'barracks');
    if (b === undefined) {
      throw new Error('barracks');
    }
    const g = buildingsGeometry([{ ...a, buildings: [b] }]);
    const p = g.getAttribute('position');
    const n = g.getAttribute('normal');
    const eaves = BUILDING_TYPES.barracks.eavesM;
    // the building's centre in the world (the airfield's frame is turned to its heading)
    const c = toWorld(a, b.centerX, b.centerZ);
    for (let i = 0; i < p.count; i++) {
      const y = p.getY(i);
      if (y > 0.01 && y < eaves - 0.01 && Math.abs(n.getY(i)) < 1e-6) {
        const out = (p.getX(i) - c.x) * n.getX(i) + (p.getZ(i) - c.z) * n.getZ(i);
        expect(out).toBeGreaterThan(0);
      }
    }
  });
});
