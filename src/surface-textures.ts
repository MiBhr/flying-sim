// The close-up look of the ground: seamless textures of grass, bare soil, a wood's canopy from
// above, built-up ground and concrete, made in code at start-up (no image files, no dependency).
// USF's terrain multiplies a class's colour by twice the texture's value (`detailTexture`), so
// every channel is balanced to a mean of one half: a texture adds detail and leaves the colour, and
// far away, where it blurs to its mean, nothing changes.

import { createRandom } from '@usf/core';
import type { AssetManifest } from '@usf/render';

export type SurfaceId = 'grass' | 'soil' | 'canopy' | 'urban' | 'concrete';

/** Asset id of a surface's texture in the view's manifest. */
export const surfaceAsset = (id: SurfaceId): string => `surface_${id}`;

interface SurfaceSpec {
  readonly seed: number;
  /** Texels per side, a power of two. */
  readonly size: number;
  /** Ground covered by one repeat, m. */
  readonly tileM: number;
}

export const SURFACES: Readonly<Record<SurfaceId, SurfaceSpec>> = {
  grass: { seed: 11, size: 1024, tileM: 24 },
  soil: { seed: 23, size: 512, tileM: 14 },
  canopy: { seed: 37, size: 512, tileM: 72 },
  urban: { seed: 41, size: 512, tileM: 40 },
  concrete: { seed: 53, size: 512, tileM: 12 },
};

/** Seamless smooth noise in −1…1: `cells` lattice cells across the tile. */
export function tileNoise(size: number, cells: number, seed: number, cellsY = cells): Float32Array {
  const random = createRandom(seed);
  const lattice = Float32Array.from({ length: cells * cellsY }, () => random.next() * 2 - 1);
  const out = new Float32Array(size * size);
  const smooth = (t: number): number => t * t * (3 - 2 * t);
  for (let y = 0; y < size; y++) {
    const v = (y / size) * cellsY;
    const j = Math.floor(v);
    const fy = smooth(v - j);
    const row0 = j * cells;
    const row1 = ((j + 1) % cellsY) * cells;
    for (let x = 0; x < size; x++) {
      const u = (x / size) * cells;
      const i = Math.floor(u);
      const fx = smooth(u - i);
      const i1 = (i + 1) % cells;
      const a = lattice[row0 + i] as number;
      const b = lattice[row0 + i1] as number;
      const c = lattice[row1 + i] as number;
      const d = lattice[row1 + i1] as number;
      const top = a + (b - a) * fx;
      out[y * size + x] = top + (c + (d - c) * fx - top) * fy;
    }
  }
  return out;
}

/** Height 0…1 of round crowns packed over the tile, and a number 0…1 of the crown at each texel. */
function crowns(size: number, across: number, seed: number): [Float32Array, Float32Array] {
  const random = createRandom(seed);
  const cells = Array.from({ length: across * across }, () => ({
    x: 0.15 + 0.7 * random.next(),
    y: 0.15 + 0.7 * random.next(),
    r: 0.55 + 0.35 * random.next(),
    tone: random.next(),
  }));
  const height = new Float32Array(size * size);
  const tone = new Float32Array(size * size);
  for (let y = 0; y < size; y++) {
    for (let x = 0; x < size; x++) {
      const u = (x / size) * across;
      const v = (y / size) * across;
      let best = 0;
      let its = 0.5;
      for (let j = Math.floor(v) - 1; j <= Math.floor(v) + 1; j++) {
        for (let i = Math.floor(u) - 1; i <= Math.floor(u) + 1; i++) {
          const at = ((j + across) % across) * across + ((i + across) % across);
          const c = cells[at];
          if (c === undefined) {
            continue;
          }
          const d2 = ((u - i - c.x) ** 2 + (v - j - c.y) ** 2) / (c.r * c.r);
          const h = d2 < 1 ? Math.sqrt(1 - d2) * (0.7 + 0.3 * c.tone) : 0;
          if (h > best) {
            best = h;
            its = c.tone;
          }
        }
      }
      height[y * size + x] = best;
      tone[y * size + x] = its;
    }
  }
  return [height, tone];
}

/** Per texel a brightness and a tint (above 0: drier, redder; below: fresher, greener). */
function pattern(id: SurfaceId): (k: number) => readonly [number, number] {
  const { seed, size } = SURFACES[id];
  const n = (cells: number, salt: number, cellsY = cells): Float32Array =>
    tileNoise(size, cells, seed * 101 + salt, cellsY);
  const at = (a: Float32Array, k: number): number => a[k] as number;
  switch (id) {
    case 'grass': {
      const patches = n(7, 1);
      const clumps = n(38, 2);
      const tufts = n(150, 3);
      // blades: narrow one way, longer the other
      const blades = n(512, 4, 256);
      const dry = n(11, 5);
      return (k) => [
        1 +
          0.1 * at(patches, k) +
          0.16 * at(clumps, k) +
          0.26 * at(tufts, k) +
          0.34 * at(blades, k),
        0.1 * at(dry, k) + 0.06 * at(tufts, k),
      ];
    }
    case 'soil': {
      const patches = n(6, 1);
      const clods = n(60, 2);
      const crumbs = n(256, 3);
      const stalks = n(24, 4, 256);
      return (k) => [
        1 +
          0.1 * at(patches, k) +
          0.18 * at(clods, k) +
          0.22 * at(crumbs, k) +
          0.14 * at(stalks, k),
        0.05 * at(patches, k) + 0.04 * at(clods, k),
      ];
    }
    case 'canopy': {
      const [height, tone] = crowns(size, 11, seed);
      const leaves = n(128, 2);
      const stands = n(4, 3);
      return (k) => [
        (0.32 + 0.95 * at(height, k)) *
          (0.85 + 0.35 * at(tone, k)) *
          (1 + 0.22 * at(leaves, k) + 0.12 * at(stands, k)),
        0.14 * (at(tone, k) - 0.5),
      ];
    }
    case 'urban': {
      const blocks = n(9, 1);
      const yards = n(32, 2);
      const grit = n(200, 3);
      return (k) => [
        1 + 0.14 * at(blocks, k) + 0.2 * at(yards, k) + 0.14 * at(grit, k),
        -0.1 * Math.max(0, at(yards, k)) + 0.03 * at(blocks, k),
      ];
    }
    case 'concrete': {
      const stains = n(5, 1);
      const spots = n(23, 2);
      const grain = n(256, 3);
      return (k) => [
        1 + 0.09 * at(stains, k) + 0.07 * at(spots, k) + 0.12 * at(grain, k),
        0.03 * at(stains, k),
      ];
    }
  }
}

export interface SurfaceImage {
  readonly size: number;
  /** RGBA bytes; the mean of each colour channel is one half. */
  readonly data: Uint8ClampedArray<ArrayBuffer>;
}

export function surfaceImage(id: SurfaceId): SurfaceImage {
  const { size } = SURFACES[id];
  const count = size * size;
  const texel = pattern(id);
  const rgb = [new Float32Array(count), new Float32Array(count), new Float32Array(count)] as const;
  const sums = [0, 0, 0];
  for (let k = 0; k < count; k++) {
    const [bright, tint] = texel(k);
    const values = [bright * (1 + tint), bright * (1 - 0.2 * tint), bright * (1 - 0.8 * tint)];
    for (let c = 0; c < 3; c++) {
      const v = Math.max(0, values[c] as number);
      (rgb[c] as Float32Array)[k] = v;
      sums[c] = (sums[c] as number) + v;
    }
  }
  const data = new Uint8ClampedArray(count * 4);
  for (let c = 0; c < 3; c++) {
    const scale = (127.5 * count) / (sums[c] as number);
    const channel = rgb[c] as Float32Array;
    for (let k = 0; k < count; k++) {
      data[4 * k + c] = (channel[k] as number) * scale;
    }
  }
  for (let k = 0; k < count; k++) {
    data[4 * k + 3] = 255;
  }
  return { size, data };
}

/** The textures as assets of the view: images behind object URLs, which live as long as the page. */
export async function createSurfaceAssets(): Promise<AssetManifest> {
  const ids = Object.keys(SURFACES) as SurfaceId[];
  const entries = await Promise.all(
    ids.map(async (id) => {
      const { size, data } = surfaceImage(id);
      const canvas = new OffscreenCanvas(size, size);
      canvas.getContext('2d')?.putImageData(new ImageData(data, size, size), 0, 0);
      const url = URL.createObjectURL(await canvas.convertToBlob());
      return [surfaceAsset(id), { url, type: 'texture' }] as const;
    }),
  );
  return Object.fromEntries(entries);
}
