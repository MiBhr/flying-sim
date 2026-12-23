import { createSyntheticTileset } from '@usf/terrain';
import { describe, expect, it } from 'vitest';
import { FIELDS } from './home.js';
import { createWorldTerrain } from './terrain.js';
import { chooseTerrainSource, terrainUrl } from './terrain-source.js';

const BASE = 'http://sim.test/';
const bytes = (text: string) => new TextEncoder().encode(text);
const set = createSyntheticTileset({
  seed: 1,
  bounds: { westDeg: 15, southDeg: 50, eastDeg: 17, northDeg: 52 },
  maxLevel: 4,
  simulationLevel: 4,
});
const manifest = { ...set.manifest, attribution: ['© someone'] };

describe('terrain source', () => {
  it('the generated tileset when it is served: its manifest, its tiles, its attributions', async () => {
    const asked: string[] = [];
    const source = await chooseTerrainSource(BASE, async (url) => {
      asked.push(url);
      return url.endsWith('tileset.json') ? bytes(JSON.stringify(manifest)) : undefined;
    });
    expect(asked).toEqual([
      `${BASE}${terrainUrl()}tileset.json`,
      `${BASE}${terrainUrl()}inserts/inserts.json`,
    ]);
    expect(source.overlays).toEqual([]);
    expect(source.real).toBe(true);
    expect(source.baseUrl).toBe(`${BASE}${terrainUrl()}`);
    expect(source.tileset.bounds).toEqual(manifest.bounds);
    expect(source.credits).toEqual(['© someone']);
    expect(source.summary).toMatch(/Copernicus.*WorldCover/);
    expect(source.summary).not.toMatch(/GUGiK/);
  });

  it('with photographs in the tileset: they are the surface, and their source is named', async () => {
    const imagery = {
      path: 'imagery/{level}/{x}/{y}.jpg',
      tileSize: 512,
      minLevel: 8,
      areas: [{ bounds: manifest.bounds, maxLevel: 15 }],
      coverage: 'imagery/coverage.usfg',
      coverageBounds: manifest.bounds,
    };
    const layers = { ...manifest.layers, imagery };
    const source = await chooseTerrainSource(BASE, async (url) =>
      url.endsWith('tileset.json') ? bytes(JSON.stringify({ ...manifest, layers })) : undefined,
    );
    expect(source.summary).toMatch(/GUGiK/);
    const terrain = createWorldTerrain(source);
    terrain.ready().catch(() => undefined);
    expect(terrain.imagery).toBeDefined();
    terrain.dispose();
  });

  it('with fine ground beside the tileset: its overlays, read from their own folder', async () => {
    const inserts = {
      format: 'usf-terrain-overlays',
      version: 1,
      id: 'fine-ground',
      overlays: [
        {
          id: 'field',
          footprint: { kind: 'raster' },
          blendM: 200,
          operations: [
            {
              op: 'height.replace',
              raster: {
                path: 'field.usfg',
                bounds: { westDeg: 15.7, southDeg: 50.8, eastDeg: 15.8, northDeg: 50.9 },
              },
            },
          ],
        },
      ],
    };
    const source = await chooseTerrainSource(BASE, async (url) =>
      bytes(JSON.stringify(url.endsWith('inserts.json') ? inserts : manifest)),
    );
    expect(source.overlays.map((o) => o.id)).toEqual(['fine-ground']);
  });

  it.each([
    ['nothing there (404)', undefined],
    ['the dev server’s fallback page', bytes('<!doctype html><html></html>')],
  ])('%s: synthetic relief, and the credits say so', async (_name, answer) => {
    const source = await chooseTerrainSource(BASE, async () => answer);
    expect(source.real).toBe(false);
    expect(source.tileset.maxLevel).toBe(11);
    expect(source.summary).toMatch(/synthetic/i);
    expect(await source.fetchTile(`${source.baseUrl}height/0/1/0.usfg`)).toBeInstanceOf(Uint8Array);
  });

  it.each([
    ['jelenia_gora', 'terrain/jelenia-gora/'],
    ['liberec', 'terrain/jelenia-gora/'],
    ['malbork', 'terrain/malbork/'],
  ] as const)('%s: its own region, inside the synthetic relief too', async (field, url) => {
    const asked: string[] = [];
    const source = await chooseTerrainSource(
      BASE,
      async (u) => {
        asked.push(u);
        return undefined;
      },
      field,
    );
    expect(asked).toEqual([`${BASE}${url}tileset.json`]);
    const { bounds } = source.tileset;
    const { latitudeDeg, longitudeDeg } = FIELDS[field].location;
    expect(latitudeDeg).toBeGreaterThan(bounds.southDeg + 1);
    expect(latitudeDeg).toBeLessThan(bounds.northDeg - 1);
    expect(longitudeDeg).toBeGreaterThan(bounds.westDeg + 1);
    expect(longitudeDeg).toBeLessThan(bounds.eastDeg - 1);
  });

  it('a damaged manifest is an error, not a silent fallback', async () => {
    await expect(
      chooseTerrainSource(BASE, async () => bytes('{"format":"usf-terrain-tileset"}')),
    ).rejects.toThrow();
  });
});
