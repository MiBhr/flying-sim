// The map panel's picture of one map tile (USF terrain features, about 4.9 km × 3.1 km): land cover
// underneath, then waters, buildings, roads, railways and runways, in dark muted colours. Each tile
// is drawn once, when it and the ground under it are loaded.

import {
  FEATURE_UNITS,
  type FeatureLayerId,
  type FeatureSet,
  type FeatureTile,
  LAND_COVER,
  type Terrain,
  type TileKey,
  tileAt,
  tileBounds,
} from '@usf/terrain';
import { locationToWorld, worldToLocation } from '../terrain.js';
import type { MapPoint } from './minimap.js';

/** Metres of ground per pixel of a tile's picture. */
const METRES_PER_PIXEL = 8;
/** Pictures kept, newest use first (about 0.9 MB each). */
const KEPT = 48;

/** Land cover as [r, g, b]; every other class as open ground. */
const LAND: Readonly<Record<number, readonly [number, number, number]>> = {
  [LAND_COVER.noData]: [31, 33, 36],
  [LAND_COVER.trees]: [46, 68, 42],
  [LAND_COVER.shrubland]: [52, 66, 44],
  [LAND_COVER.cropland]: [58, 56, 42],
  [LAND_COVER.builtUp]: [58, 57, 58],
  [LAND_COVER.bare]: [70, 66, 58],
  [LAND_COVER.water]: [44, 72, 98],
  [LAND_COVER.wetland]: [44, 64, 62],
};
const OPEN_GROUND = [50, 61, 43] as const;

/** Land cover class → opaque RGBA as one 32-bit word (the machine's byte order), for every byte. */
const LAND_WORD: Uint32Array = (() => {
  const littleEndian = new Uint8Array(new Uint32Array([1]).buffer)[0] === 1;
  const words = new Uint32Array(256);
  for (let c = 0; c < 256; c++) {
    const [r, g, b] = LAND[c] ?? OPEN_GROUND;
    words[c] =
      (littleEndian
        ? (255 << 24) | (b << 16) | (g << 8) | r
        : (r << 24) | (g << 16) | (b << 8) | 255) >>> 0;
  }
  return words;
})();

interface Stroke {
  readonly layer: FeatureLayerId;
  readonly colour: string;
  /** No line is thinner, px. */
  readonly minPx: number;
  /** Only these kinds (every one without it). */
  readonly kinds?: readonly string[];
}

const MAIN_ROADS = ['motorway', 'trunk', 'primary', 'secondary'];
/** In drawing order. */
const STROKES: readonly Stroke[] = [
  { layer: 'water', colour: '#2c4862', minPx: 0 },
  { layer: 'waterways', colour: '#3a5f80', minPx: 1 },
  { layer: 'buildings', colour: '#a3a6ab', minPx: 0 },
  {
    layer: 'roads',
    colour: '#6f6d68',
    minPx: 0.8,
    kinds: ['tertiary', 'unclassified', 'residential', 'service', 'track'],
  },
  { layer: 'roads', colour: '#c9a25e', minPx: 1.8, kinds: MAIN_ROADS },
  { layer: 'rail', colour: '#8f8fa3', minPx: 1.2 },
  { layer: 'aeroways', colour: '#a9bd7c', minPx: 1 },
];

/** The part of a canvas the map is drawn with. */
export type MapContext = Pick<
  CanvasRenderingContext2D,
  | 'fillStyle'
  | 'strokeStyle'
  | 'lineWidth'
  | 'lineCap'
  | 'lineJoin'
  | 'beginPath'
  | 'moveTo'
  | 'lineTo'
  | 'closePath'
  | 'fill'
  | 'stroke'
>;

/** Draws the tile's features into `width` × `height` pixels (north up), `metresPerPixel` each. */
export function drawFeatures(
  ctx: MapContext,
  tile: FeatureTile,
  width: number,
  height: number,
  metresPerPixel: number,
): void {
  ctx.lineCap = 'round';
  ctx.lineJoin = 'round';
  for (const s of STROKES) {
    const set = tile.layers[s.layer];
    if (set === undefined) {
      continue;
    }
    ctx.fillStyle = s.colour;
    ctx.strokeStyle = s.colour;
    // lines of one width in one path
    const lines = new Map<number, number[]>();
    const areas: number[] = [];
    for (let f = 0; f < set.count; f++) {
      if (s.kinds !== undefined && !s.kinds.includes(tile.kinds[set.kind[f] ?? 0] ?? '')) {
        continue;
      }
      if (set.geometry[f] === 2) {
        areas.push(f);
      } else if (set.geometry[f] === 1) {
        const px = Math.max(s.minPx, (set.sizeM[f] ?? 0) / metresPerPixel);
        const same = lines.get(px) ?? [];
        same.push(f);
        lines.set(px, same);
      }
    }
    for (const f of areas) {
      ctx.beginPath();
      trace(ctx, set, f, width, height, true);
      ctx.fill('evenodd');
    }
    for (const [px, features] of lines) {
      ctx.lineWidth = px;
      ctx.beginPath();
      for (const f of features) {
        trace(ctx, set, f, width, height, false);
      }
      ctx.stroke();
    }
  }
}

function trace(
  ctx: MapContext,
  set: FeatureSet,
  feature: number,
  width: number,
  height: number,
  close: boolean,
): void {
  for (let r = set.ringStart[feature] ?? 0; r < (set.ringStart[feature + 1] ?? 0); r++) {
    const from = set.pointStart[r] ?? 0;
    for (let p = from; p < (set.pointStart[r + 1] ?? 0); p++) {
      const x = ((set.x[p] ?? 0) / FEATURE_UNITS + 0.5) * width;
      const y = ((set.y[p] ?? 0) / FEATURE_UNITS + 0.5) * height;
      if (p === from) {
        ctx.moveTo(x, y);
      } else {
        ctx.lineTo(x, y);
      }
    }
    if (close) {
      ctx.closePath();
    }
  }
}

export interface MapTile {
  readonly image: HTMLCanvasElement;
  readonly corners: { readonly nw: MapPoint; readonly ne: MapPoint; readonly sw: MapPoint };
}

export interface MapTiles {
  /** The tiles drawn so far in the square of `halfSpanM` round `centre`; draws one more a call. */
  around(centre: MapPoint, halfSpanM: number): readonly MapTile[];
}

type MapTerrain = Pick<Terrain, 'tileset' | 'featureTile' | 'composedTile'>;

export function createMapTiles(terrain: MapTerrain): MapTiles {
  const layer = terrain.tileset.layers.features;
  const drawn = new Map<string, MapTile>();
  if (layer === undefined) {
    return { around: () => [] };
  }
  const { level } = layer;
  return {
    around(centre, halfSpanM) {
      const a = worldToLocation({ x: centre.x - halfSpanM, y: 0, z: centre.z - halfSpanM });
      const b = worldToLocation({ x: centre.x + halfSpanM, y: 0, z: centre.z + halfSpanM });
      const nw = tileAt(a.latitudeDeg, a.longitudeDeg, level);
      const se = tileAt(b.latitudeDeg, b.longitudeDeg, level);
      const found: MapTile[] = [];
      let made = false;
      for (let y = nw.y; y <= se.y; y++) {
        for (let x = nw.x; x <= se.x; x++) {
          const id = `${x},${y}`;
          let tile = drawn.get(id);
          if (tile === undefined && !made) {
            tile = drawTile(terrain, { level, x, y });
            made = tile !== undefined;
          }
          if (tile !== undefined) {
            // last in the map is the latest used
            drawn.delete(id);
            drawn.set(id, tile);
            found.push(tile);
          }
        }
      }
      for (const id of drawn.keys()) {
        if (drawn.size <= KEPT) {
          break;
        }
        drawn.delete(id);
      }
      return found;
    },
  };
}

function drawTile(terrain: MapTerrain, key: TileKey): MapTile | undefined {
  const features = terrain.featureTile(key);
  const shift = key.level - terrain.tileset.simulationLevel;
  const ground = terrain.composedTile({
    level: terrain.tileset.simulationLevel,
    x: key.x >> shift,
    y: key.y >> shift,
  });
  if (features === undefined || ground === undefined) {
    return undefined;
  }
  const b = tileBounds(key);
  const corners = {
    nw: locationToWorld(b.northDeg, b.westDeg),
    ne: locationToWorld(b.northDeg, b.eastDeg),
    sw: locationToWorld(b.southDeg, b.westDeg),
  };
  const side = (p: MapPoint): number => Math.hypot(p.x - corners.nw.x, p.z - corners.nw.z);
  const image = document.createElement('canvas');
  image.width = Math.round(side(corners.ne) / METRES_PER_PIXEL);
  image.height = Math.round(side(corners.sw) / METRES_PER_PIXEL);
  const ctx = image.getContext('2d');
  if (ctx === null) {
    return { image, corners };
  }
  // the feature tile's part of the land cover of the data tile over it
  const cells = ground.landCoverColumns >> shift;
  const left = (key.x & ((1 << shift) - 1)) * cells;
  const top = (key.y & ((1 << shift) - 1)) * cells;
  if (cells > 0) {
    const land = document.createElement('canvas');
    land.width = cells;
    land.height = cells;
    const landCtx = land.getContext('2d');
    const pixels = landCtx?.createImageData(cells, cells);
    if (landCtx && pixels) {
      const words = new Uint32Array(pixels.data.buffer);
      for (let j = 0; j < cells; j++) {
        const row = (top + j) * ground.landCoverColumns + left;
        for (let i = 0; i < cells; i++) {
          words[j * cells + i] = LAND_WORD[ground.landCover[row + i] ?? 0] as number;
        }
      }
      landCtx.putImageData(pixels, 0, 0);
      ctx.drawImage(land, 0, 0, image.width, image.height);
    }
  }
  drawFeatures(ctx, features, image.width, image.height, METRES_PER_PIXEL);
  return { image, corners };
}
