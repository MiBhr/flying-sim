import { quatFromAxisAngle } from '@usf/core';
import { describe, expect, it } from 'vitest';
import {
  bearingDeg,
  edgeMarker,
  headingDeg,
  headingText,
  type MapView,
  tileTransform,
  toViewPixel,
} from './minimap.js';

const UP = { x: 0, y: 1, z: 0 };

describe('minimap', () => {
  it('heading: north at rest, clockwise, from the aircraft’s turn about the vertical', () => {
    expect(headingDeg({ x: 0, y: 0, z: 0, w: 1 })).toBeCloseTo(0, 9);
    for (const deg of [45, 90, 143, 270]) {
      const q = quatFromAxisAngle(UP, (-deg * Math.PI) / 180);
      expect(headingDeg(q)).toBeCloseTo(deg, 9);
    }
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

  it('bearing: clockwise from north', () => {
    expect(bearingDeg({ x: 0, z: 0 }, { x: 0, z: -5 })).toBeCloseTo(0, 9);
    expect(bearingDeg({ x: 0, z: 0 }, { x: 5, z: 0 })).toBeCloseTo(90, 9);
    expect(bearingDeg({ x: 10, z: 10 }, { x: 5, z: 10 })).toBeCloseTo(270, 9);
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

  const view: MapView = { centre: { x: 1000, z: -2000 }, halfSpanM: 1500, sizePx: 300 };

  it('view: the centre in the middle, north up, east right', () => {
    expect(toViewPixel(view, { x: 1000, z: -2000 })).toEqual({ px: 150, py: 150 });
    expect(toViewPixel(view, { x: 2500, z: -3500 })).toEqual({ px: 300, py: 0 });
  });

  it('a tile’s transform puts its drawn corners on their world places, turned or not', () => {
    const corners = { nw: { x: 0, z: -4000 }, ne: { x: 4900, z: -3960 }, sw: { x: -25, z: -900 } };
    const [a, b, c, d, e, f] = tileTransform(view, corners, 600, 380);
    const at = (x: number, y: number) => ({ px: a * x + c * y + e, py: b * x + d * y + f });
    for (const [x, y, corner] of [
      [0, 0, corners.nw],
      [600, 0, corners.ne],
      [0, 380, corners.sw],
    ] as const) {
      const want = toViewPixel(view, corner);
      expect(at(x, y).px).toBeCloseTo(want.px, 9);
      expect(at(x, y).py).toBeCloseTo(want.py, 9);
    }
  });
});
