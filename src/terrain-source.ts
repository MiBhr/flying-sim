// Where the terrain's tiles come from: the real tileset generated round Jelenia Góra (Copernicus
// heights, ESA WorldCover, OpenStreetMap; made with tools/terrain, kept out of git), or, where it has not been
// generated, a seeded synthetic relief.

import {
  createHttpTileFetcher,
  createSyntheticTileset,
  parseTilesetManifest,
  type TileFetcher,
  type TilesetManifest,
} from '@usf/terrain';

export interface TerrainSource {
  /** False for the synthetic stand-in. */
  readonly real: boolean;
  readonly tileset: TilesetManifest;
  readonly baseUrl: string;
  readonly fetchTile: TileFetcher;
  /** One line naming the sources, always on screen. */
  readonly summary: string;
  /** Texts the page has to show with the terrain, in full. */
  readonly credits: readonly string[];
}

/** The generated tileset, relative to the page. */
export const TERRAIN_URL = 'terrain/jelenia-gora/';

/**
 * Seed 8: relief of about 250…380 m above sea level within 15 km of the field, no sea (ground near
 * the field ≈ 330 m, close to the real EPJG elevation).
 */
const SYNTHETIC_SEED = 8;

/** Synthetic relief over 48–54° N, 12–20° E. */
export function syntheticSource(): TerrainSource {
  const set = createSyntheticTileset({
    seed: SYNTHETIC_SEED,
    bounds: { westDeg: 12, southDeg: 48, eastDeg: 20, northDeg: 54 },
    maxLevel: 11,
    simulationLevel: 11,
  });
  return {
    real: false,
    tileset: set.manifest,
    baseUrl: set.baseUrl,
    fetchTile: set.fetchTile,
    summary: 'Terrain: synthetic relief',
    credits: ['Terrain: synthetic relief – the real tiles are not generated (see README).'],
  };
}

/** The real tileset under `pageUrl` if it is served there, else the synthetic relief. */
export async function chooseTerrainSource(
  pageUrl: string,
  fetchTile: TileFetcher = createHttpTileFetcher(),
): Promise<TerrainSource> {
  const baseUrl = new URL(TERRAIN_URL, pageUrl).href;
  const file = await fetchTile(`${baseUrl}tileset.json`);
  const text = file === undefined ? '' : new TextDecoder().decode(file);
  // Vite answers a missing file with the app's page
  if (!text.trimStart().startsWith('{')) {
    return syntheticSource();
  }
  const tileset = parseTilesetManifest(JSON.parse(text));
  return {
    real: true,
    tileset,
    baseUrl,
    fetchTile,
    summary:
      'Terrain: © DLR e.V., Airbus Defence and Space GmbH, Copernicus, ESA; © ESA WorldCover 2021' +
      (tileset.layers.features === undefined ? '' : '; © OpenStreetMap contributors'),
    credits: tileset.attribution,
  };
}
