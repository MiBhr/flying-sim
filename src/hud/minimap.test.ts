import { quatFromAxisAngle } from '@usf/core';
import { describe, expect, it } from 'vitest';
import { AIRFIELDS, airfieldYawRad, FARM_AIRFIELD, HOME_AIRFIELD } from '../airfields.js';
import {
  airfieldFeatures,
  bearingDeg,
  edgeMarker,
  headingDeg,
  headingText,
  mapFrame,
  toMapPixel,
  treeMark,
  viewBlit,
} from './minimap.js';

const UP = { x: 0, y: 1, z: 0 };

describe('minimap', () => {
  it('base map: the trees’ square and 1 km round it, north up, 10 m a pixel', () => {
    const f = mapFrame(10_000);
    expect(f.sizeM).toBe(22_000);
    expect(toMapPixel(f, -11_000, -11_000)).toEqual({ px: 0, py: 0 });
    expect(toMapPixel(f, 0, 0)).toEqual({ px: 1100, py: 1100 });
    // east is right, south (+Z) is down
    expect(toMapPixel(f, 1000, 2000)).toEqual({ px: 1200, py: 1300 });
  });

  it('heading: north at rest, clockwise, from the aircraft’s turn about the vertical', () => {
    expect(headingDeg({ x: 0, y: 0, z: 0, w: 1 })).toBeCloseTo(0, 9);
    for (const deg of [45, 90, 143, 270]) {
      const q = quatFromAxisAngle(UP, (-deg * Math.PI) / 180);
      expect(headingDeg(q)).toBeCloseTo(deg, 9);
    }
    // the farm strip's frame, turned to its heading, points along it
    expect(headingDeg(quatFromAxisAngle(UP, airfieldYawRad(FARM_AIRFIELD)))).toBeCloseTo(
      FARM_AIRFIELD.headingDeg,
      9,
    );
  });

  it('heading text: three digits, 360 reads 000', () => {
    expect(headingText(7.2)).toBe('007°');
    expect(headingText(143)).toBe('143°');
    expect(headingText(359.6)).toBe('000°');
  });

  it('heading ignores pitch and bank', () => {
    const yaw = quatFromAxisAngle(UP, (-120 * Math.PI) / 180);
    const pitch = quatFromAxisAngle({ x: 1, y: 0, z: 0 }, 0.3);
    // yaw · pitch: pitched up 0.3 rad, then turned to 120°
    const q = {
      w: yaw.w * pitch.w - yaw.y * 0,
      x: yaw.w * pitch.x,
      y: yaw.y * pitch.w,
      z: -yaw.y * pitch.x,
    };
    expect(headingDeg(q)).toBeCloseTo(120, 9);
  });

  it('bearing: clockwise from north; home to the farm strip is west-south-west', () => {
    expect(bearingDeg({ x: 0, z: 0 }, { x: 0, z: -10 })).toBeCloseTo(0, 9);
    expect(bearingDeg({ x: 0, z: 0 }, { x: 10, z: 0 })).toBeCloseTo(90, 9);
    expect(bearingDeg({ x: 0, z: 0 }, { x: 0, z: 10 })).toBeCloseTo(180, 9);
    expect(bearingDeg({ x: 0, z: 0 }, { x: -10, z: 0 })).toBeCloseTo(270, 9);
    const b = bearingDeg(
      { x: HOME_AIRFIELD.originX, z: HOME_AIRFIELD.originZ },
      { x: FARM_AIRFIELD.originX, z: FARM_AIRFIELD.originZ },
    );
    expect(b).toBeGreaterThan(247);
    expect(b).toBeLessThan(259);
  });

  it('airfield features: the strip’s corners at its size, every building but the windsock', () => {
    const features = airfieldFeatures(AIRFIELDS);
    expect(features.map((f) => f.label)).toEqual(['Home', 'Farm strip']);
    AIRFIELDS.forEach((a, i) => {
      const f = features[i];
      if (f === undefined) {
        throw new Error('feature');
      }
      const [c0, c1, c2] = f.strip.corners;
      if (c0 === undefined || c1 === undefined || c2 === undefined) {
        throw new Error('corners');
      }
      expect(Math.hypot(c1.x - c0.x, c1.z - c0.z)).toBeCloseTo(a.runway.widthM, 6);
      expect(Math.hypot(c2.x - c1.x, c2.z - c1.z)).toBeCloseTo(a.runway.lengthM, 6);
      const mid = { x: (c0.x + c2.x) / 2, z: (c0.z + c2.z) / 2 };
      expect(mid.x).toBeCloseTo(f.centre.x, 6);
      expect(mid.z).toBeCloseTo(f.centre.z, 6);
      expect(f.buildings).toHaveLength(a.buildings.filter((b) => b.kind !== 'windsock').length);
    });
  });

  it('a tree is marked by its crown, never smaller than the minimum', () => {
    const f = mapFrame(10_000);
    const t = {
      kind: 'broadleaf',
      x: 0,
      y: 0,
      z: 0,
      heightM: 15,
      crownM: 10,
      yawRad: 0,
      shade: 0.5,
    } as const;
    expect(treeMark(f, t, 0.6).half).toBeCloseTo(0.6, 9);
    expect(treeMark(f, { ...t, crownM: 40 }, 0.6).half).toBeCloseTo(2, 9);
  });

  it('edge marker: none in view; otherwise on the square’s edge toward the target', () => {
    const c = { x: 100, z: 100 };
    expect(edgeMarker(c, { x: 900, z: -500 }, 1500)).toBeUndefined();
    const m = edgeMarker(c, { x: 6100, z: 8100 }, 1500);
    expect(m?.u).toBeCloseTo(0.75, 9);
    expect(m?.v).toBeCloseTo(1, 9);
    expect(m?.distanceM).toBeCloseTo(10_000, 6);
    expect(m?.bearingDeg).toBeCloseTo(bearingDeg(c, { x: 6100, z: 8100 }), 9);
  });

  it('view blit: inside the base map a straight scaled copy', () => {
    const b = viewBlit(1100, 1100, 300, 2200, 440);
    const rounded =
      b && Object.fromEntries(Object.entries(b).map(([k, v]) => [k, Math.round(v * 1e6) / 1e6]));
    expect(rounded).toEqual({
      sx: 950,
      sy: 950,
      sw: 300,
      sh: 300,
      dx: 0,
      dy: 0,
      dw: 440,
      dh: 440,
    });
  });

  it('view blit: clipped at the base map’s edge, the rest of the view left out; none off it', () => {
    const b = viewBlit(50, 2150, 300, 2200, 300);
    expect(b).toEqual({ sx: 0, sy: 2000, sw: 200, sh: 200, dx: 100, dy: 0, dw: 200, dh: 200 });
    expect(viewBlit(-500, 100, 300, 2200, 300)).toBeUndefined();
  });
});
