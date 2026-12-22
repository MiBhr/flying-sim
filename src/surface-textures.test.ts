import { describe, expect, it } from 'vitest';
import { SURFACES, type SurfaceId, surfaceImage, tileNoise } from './surface-textures.js';

describe('surface textures', () => {
  it.each(Object.keys(SURFACES) as SurfaceId[])(
    '%s: every channel has a mean of one half (the class colour stays), and there is detail',
    (id) => {
      const { size, data } = surfaceImage(id);
      expect(data.length).toBe(size * size * 4);
      for (let c = 0; c < 3; c++) {
        let sum = 0;
        let squares = 0;
        for (let k = c; k < data.length; k += 4) {
          const v = data[k] as number;
          sum += v;
          squares += v * v;
        }
        const mean = sum / (size * size);
        expect(mean).toBeGreaterThan(125.5);
        expect(mean).toBeLessThan(129.5);
        expect(Math.sqrt(squares / (size * size) - mean * mean)).toBeGreaterThan(5);
      }
    },
  );

  it('the noise is seamless: across the border it changes no faster than inside', () => {
    const size = 64;
    const n = tileNoise(size, 8, 5);
    let inside = 0;
    let border = 0;
    for (let y = 0; y < size; y++) {
      for (let x = 1; x < size; x++) {
        inside = Math.max(
          inside,
          Math.abs((n[y * size + x] as number) - (n[y * size + x - 1] as number)),
        );
      }
      border = Math.max(
        border,
        Math.abs((n[y * size] as number) - (n[y * size + size - 1] as number)),
      );
    }
    expect(border).toBeLessThanOrEqual(inside);
  });
});
