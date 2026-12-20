import { createSyntheticTileset } from '@usf/terrain';
import { describe, expect, it } from 'vitest';
import { chooseTerrainSource, TERRAIN_URL } from './terrain-source.js';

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
      return bytes(JSON.stringify(manifest));
    });
    expect(asked).toEqual([`${BASE}${TERRAIN_URL}tileset.json`]);
    expect(source.real).toBe(true);
    expect(source.baseUrl).toBe(`${BASE}${TERRAIN_URL}`);
    expect(source.tileset.bounds).toEqual(manifest.bounds);
    expect(source.credits).toEqual(['© someone']);
    expect(source.summary).toMatch(/Copernicus.*WorldCover/);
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

  it('a damaged manifest is an error, not a silent fallback', async () => {
    await expect(
      chooseTerrainSource(BASE, async () => bytes('{"format":"usf-terrain-tileset"}')),
    ).rejects.toThrow();
  });
});
