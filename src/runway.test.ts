import { describe, expect, it } from 'vitest';
import { RUNWAY, type RunwayRect, runwayLayout } from './runway.js';

const layout = runwayLayout(RUNWAY);
const nearEnd = (r: RunwayRect) => r.centerZ + r.lengthM / 2;
const farEnd = (r: RunwayRect) => r.centerZ - r.lengthM / 2;
const overlap = (a: RunwayRect, b: RunwayRect) =>
  Math.abs(a.centerX - b.centerX) < (a.widthM + b.widthM) / 2 &&
  Math.abs(a.centerZ - b.centerZ) < (a.lengthM + b.lengthM) / 2;
const inside = (r: RunwayRect, s: RunwayRect) =>
  Math.abs(r.centerX - s.centerX) + r.widthM / 2 <= s.widthM / 2 &&
  nearEnd(r) <= nearEnd(s) &&
  farEnd(r) >= farEnd(s);
function noneOverlap(rects: readonly RunwayRect[]): boolean {
  return rects.every((a, i) => rects.every((b, j) => j <= i || !overlap(a, b)));
}

describe('grass strip', () => {
  it('800 m × 60 m of mown grass along −Z; the ground start (0, 0) is on the centreline, 60 m from the near end', () => {
    const s = layout.surface;
    expect(s.widthM).toBe(60);
    expect(s.lengthM).toBe(800);
    expect(s.centerX).toBe(0);
    expect(nearEnd(s)).toBe(60);
    expect(farEnd(s)).toBe(-740);
  });

  it('mowing bands: every other 5 m band across the strip, the full length, on the strip', () => {
    const { bands, surface } = layout;
    expect(bands).toHaveLength(6);
    for (const b of bands) {
      expect(b.widthM).toBe(5);
      expect(b.lengthM).toBe(800);
      expect(inside(b, surface)).toBe(true);
    }
    const x = bands.map((b) => b.centerX).sort((a, b) => a - b);
    for (let i = 1; i < x.length; i++) {
      expect((x[i] ?? 0) - (x[i - 1] ?? 0)).toBe(10);
    }
    expect(noneOverlap(bands)).toBe(true);
  });

  it('white edge markers every 50 m along both edges, on the strip', () => {
    const edge = layout.markers.filter((m) => m.kind === 'edge');
    expect(edge).toHaveLength(32);
    for (const m of edge) {
      expect(inside(m, layout.surface)).toBe(true);
      expect(Math.abs(m.centerX)).toBeGreaterThan(25);
    }
    const left = edge
      .filter((m) => m.centerX < 0)
      .map((m) => m.centerZ)
      .sort((a, b) => b - a);
    for (let i = 1; i < left.length; i++) {
      expect((left[i - 1] ?? 0) - (left[i] ?? 0)).toBe(50);
    }
  });

  it('a canvas landing T on the strip, clear of a 10 m wingspan on the centreline', () => {
    const t = layout.markers.filter((m) => m.kind === 'landing_t');
    expect(t).toHaveLength(2);
    for (const m of t) {
      expect(inside(m, layout.surface)).toBe(true);
      expect(Math.abs(m.centerX) - m.widthM / 2).toBeGreaterThan(5);
    }
  });

  it('no two markers overlap', () => {
    expect(noneOverlap(layout.markers)).toBe(true);
  });
});
