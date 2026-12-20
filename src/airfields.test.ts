import { describe, expect, it } from 'vitest';
import {
  AIRFIELDS,
  FARM_AIRFIELD,
  HOME_AIRFIELD,
  obstacleLimitAt,
  toLocal,
  toWorld,
} from './airfields.js';
import { BUILDING_TYPES, buildingFootprint, type GroundRect } from './buildings.js';
import { obstacleLimitM } from './obstacle-limits.js';

const overlap = (a: GroundRect, b: GroundRect) =>
  a.minX < b.maxX && b.minX < a.maxX && a.minZ < b.maxZ && b.minZ < a.maxZ;

/** Points over a rectangle, every metre and at its corners. */
function samples(r: GroundRect): { x: number; z: number }[] {
  const out: { x: number; z: number }[] = [];
  const nx = Math.ceil(r.maxX - r.minX);
  const nz = Math.ceil(r.maxZ - r.minZ);
  for (let i = 0; i <= nx; i++) {
    for (let j = 0; j <= nz; j++) {
      out.push({
        x: r.minX + ((r.maxX - r.minX) * i) / nx,
        z: r.minZ + ((r.maxZ - r.minZ) * j) / nz,
      });
    }
  }
  return out;
}

describe('airfields', () => {
  it('home: Jelenia Góra (EPJG) runway 29R – 850 m × 50 m grass, take-off to 289°, ground start at the origin', () => {
    expect(HOME_AIRFIELD.originX).toBe(0);
    expect(HOME_AIRFIELD.originZ).toBe(0);
    expect(HOME_AIRFIELD.headingDeg).toBe(289);
    expect(HOME_AIRFIELD.runway.lengthM).toBe(850);
    expect(HOME_AIRFIELD.runway.widthM).toBe(50);
    // the start point lies on the strip, near its threshold
    expect(HOME_AIRFIELD.runway.nearEndZ).toBeGreaterThan(0);
    expect(HOME_AIRFIELD.runway.nearEndZ).toBeLessThan(100);
  });

  it('the farm strip is a short cross-country flight away: 8–15 km from home', () => {
    const d = Math.hypot(FARM_AIRFIELD.originX, FARM_AIRFIELD.originZ);
    expect(d).toBeGreaterThan(8000);
    expect(d).toBeLessThan(15000);
  });

  it('the farm strip lies in the valley west of home, where the real ground is near y = 0', () => {
    expect([FARM_AIRFIELD.originX, FARM_AIRFIELD.originZ]).toEqual([-8250, 2500]);
  });

  it('the farm strip looks different: other heading, size, mowing and markings', () => {
    const home = HOME_AIRFIELD;
    const farm = FARM_AIRFIELD;
    expect(farm.headingDeg % 180).not.toBe(home.headingDeg % 180);
    expect(farm.runway.lengthM).toBeLessThan(home.runway.lengthM);
    expect(farm.runway.widthM).toBeLessThan(home.runway.widthM);
    expect(farm.look.band.direction).not.toBe(home.look.band.direction);
    expect(farm.look.surfaceColour).not.toBe(home.look.surfaceColour);
    expect(farm.look.landingT).toBe(false);
    const kinds = (a: typeof home) => new Set(a.buildings.map((b) => b.kind));
    expect(kinds(farm).has('windsock')).toBe(true);
    expect(kinds(farm).has('canvas_hangar')).toBe(false);
  });

  it('toWorld: local −Z points to the heading (clockwise from north, world −Z); toLocal undoes it', () => {
    const a = FARM_AIRFIELD;
    const h = (a.headingDeg * Math.PI) / 180;
    const p = toWorld(a, 0, -100);
    expect(p.x - a.originX).toBeCloseTo(100 * Math.sin(h), 9);
    expect(p.z - a.originZ).toBeCloseTo(-100 * Math.cos(h), 9);
    // local +X is to the right of the take-off direction
    const r = toWorld(a, 100, 0);
    expect(r.x - a.originX).toBeCloseTo(100 * Math.cos(h), 9);
    expect(r.z - a.originZ).toBeCloseTo(100 * Math.sin(h), 9);
    const back = toLocal(a, 6123, 7890);
    const again = toWorld(a, back.x, back.z);
    expect(again.x).toBeCloseTo(6123, 9);
    expect(again.z).toBeCloseTo(7890, 9);
  });

  it('obstacleLimitAt: the lowest of every airfield’s surfaces (0 on each strip)', () => {
    for (const a of AIRFIELDS) {
      const centre = toWorld(a, 0, a.runway.nearEndZ - a.runway.lengthM / 2);
      expect(obstacleLimitAt(AIRFIELDS, centre.x, centre.z)).toBe(0);
    }
    const p = toWorld(FARM_AIRFIELD, 90, 0);
    expect(obstacleLimitAt(AIRFIELDS, p.x, p.z)).toBeCloseTo(
      obstacleLimitM(FARM_AIRFIELD.runway, FARM_AIRFIELD.surfaces, 90, 0),
      9,
    );
  });

  for (const a of AIRFIELDS) {
    describe(`${a.id}: buildings`, () => {
      it('every building, at its full height, stays under the obstacle surfaces', () => {
        for (const b of a.buildings) {
          const top = BUILDING_TYPES[b.kind].ridgeM;
          for (const p of samples(buildingFootprint(b))) {
            expect(
              obstacleLimitM(a.runway, a.surfaces, p.x, p.z),
              `${b.kind}`,
            ).toBeGreaterThanOrEqual(top);
          }
        }
      });

      it('no two buildings overlap', () => {
        const f = a.buildings.map(buildingFootprint);
        f.forEach((r, i) => {
          f.forEach((s, j) => {
            if (j > i) {
              expect(overlap(r, s)).toBe(false);
            }
          });
        });
      });

      it('every building fronts the strip', () => {
        for (const b of a.buildings) {
          expect(Math.sign(b.centerX)).toBe(-b.facing);
        }
      });

      it('the aprons lie beside the strip, off it', () => {
        for (const r of a.aprons) {
          expect(Math.min(Math.abs(r.minX), Math.abs(r.maxX))).toBeGreaterThan(a.runway.widthM / 2);
        }
      });
    });
  }
});
