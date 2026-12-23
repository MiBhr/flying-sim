// Where the terrain's tiles come from: the real tileset round the aircraft's field (Copernicus
// heights, ESA WorldCover, OpenStreetMap; generated, kept out of git, see README), or, where it has
// not been generated, a seeded synthetic relief.

import {
  createHttpTileFetcher,
  createSyntheticTileset,
  type GeoBounds,
  type OverlaySet,
  parseOverlaySet,
  parseTilesetManifest,
  type TileFetcher,
  type TilesetManifest,
} from '@usf/terrain';
import { FIELD, type FieldId } from './home.js';

export interface TerrainSource {
  /** False for the synthetic stand-in. */
  readonly real: boolean;
  readonly tileset: TilesetManifest;
  readonly baseUrl: string;
  readonly fetchTile: TileFetcher;
  /** Fine ground at the airfields (USF ADR 0024), where it has been generated. */
  readonly overlays: readonly OverlaySet[];
  /** One line naming the sources, always on screen. */
  readonly summary: string;
  /** Texts the page has to show with the terrain, in full. */
  readonly credits: readonly string[];
}

interface Region {
  /** The generated tileset, relative to the page. */
  readonly url: string;
  /** Seed and extent of the synthetic relief shown without it. */
  readonly seed: number;
  readonly bounds: GeoBounds;
}

/** Jelenia Góra, Liberec and Bogatynia: 14–17° E, 50–52° N. */
const SUDETES: Region = {
  url: 'terrain/jelenia-gora/',
  // relief of about 250…380 m above sea level within 15 km of the field, no sea (ground near the
  // field ≈ 330 m, close to the real EPJG elevation)
  seed: 8,
  bounds: { westDeg: 12, southDeg: 48, eastDeg: 20, northDeg: 54 },
};

const REGIONS: Readonly<Record<FieldId, Region>> = {
  jelenia_gora: SUDETES,
  liberec: SUDETES,
  // 50.90 N 14.95 E lies inside the Sudetes tileset (heights, classes and the OSM map; the
  // orthophoto only covers the Jelenia Góra field)
  bogatynia: SUDETES,
  // 18–21° E, 53–55° N
  malbork: {
    url: 'terrain/malbork/',
    // 15…104 m within 15 km of the field, no sea, the field at 37 m, level along the runway to 1 %
    seed: 1869,
    bounds: { westDeg: 15, southDeg: 51, eastDeg: 23, northDeg: 57 },
  },
};

/** Address of a field's generated tileset, relative to the page. */
export function terrainUrl(field: FieldId = FIELD.id): string {
  return REGIONS[field].url;
}

/** Synthetic relief, some hundreds of kilometres round the field. */
export function syntheticSource(field: FieldId = FIELD.id): TerrainSource {
  const { seed, bounds } = REGIONS[field];
  const set = createSyntheticTileset({ seed, bounds, maxLevel: 11, simulationLevel: 11 });
  return {
    real: false,
    tileset: set.manifest,
    baseUrl: set.baseUrl,
    fetchTile: set.fetchTile,
    overlays: [],
    summary: 'Terrain: synthetic relief',
    credits: ['Terrain: synthetic relief – the real tiles are not generated (see README).'],
  };
}

/** A JSON file, or undefined when it is not there. */
async function fetchJson(fetchTile: TileFetcher, url: string): Promise<unknown> {
  const file = await fetchTile(url);
  const text = file === undefined ? '' : new TextDecoder().decode(file);
  // Vite answers a missing file with the app's page
  return text.trimStart().startsWith('{') ? JSON.parse(text) : undefined;
}

/** The real tileset under `pageUrl` if it is served there, else the synthetic relief. */
export async function chooseTerrainSource(
  pageUrl: string,
  fetchTile: TileFetcher = createHttpTileFetcher(),
  field: FieldId = FIELD.id,
): Promise<TerrainSource> {
  const baseUrl = new URL(terrainUrl(field), pageUrl).href;
  const manifest = await fetchJson(fetchTile, `${baseUrl}tileset.json`);
  if (manifest === undefined) {
    return syntheticSource(field);
  }
  const tileset = parseTilesetManifest(manifest);
  const inserts = await fetchJson(fetchTile, `${baseUrl}inserts/inserts.json`);
  return {
    real: true,
    tileset,
    baseUrl,
    fetchTile,
    overlays: inserts === undefined ? [] : [parseOverlaySet(inserts, `${baseUrl}inserts/`)],
    summary:
      'Terrain: © DLR e.V., Airbus Defence and Space GmbH, Copernicus, ESA; © ESA WorldCover 2021' +
      (tileset.layers.features === undefined ? '' : '; © OpenStreetMap contributors') +
      (tileset.layers.imagery === undefined ? '' : '; orthophoto: GUGiK'),
    credits: tileset.attribution,
  };
}
