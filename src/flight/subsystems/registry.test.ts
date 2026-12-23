import { describe, expect, it } from 'vitest';
import { loadAirframe } from '../airframes.test-helpers.js';
import { createSubsystems } from './registry.js';

describe('createSubsystems', () => {
  it('linkages first, then one engine per fsim engine', async () => {
    const ids = createSubsystems(await loadAirframe('pzl_los')).map((s) => s.id);
    expect(ids.slice(0, 6)).toEqual([
      'linkage_aileron',
      'linkage_elevator',
      'linkage_rudder',
      'linkage_flap',
      'linkage_trim_tab',
      'linkage_rudder_tab',
    ]);
    expect(ids.slice(6, 8)).toEqual(['engine_1', 'engine_2']);
  });

  it('an unknown engine kind throws', async () => {
    const a = await loadAirframe('fokker_d7');
    const jet = {
      ...a,
      engines: a.engines.map((e) => ({ ...e, fsim: { ...e.fsim, kind: 'turbojet' as never } })),
    };
    expect(() => createSubsystems(jet)).toThrow(/Unsupported engine kind/);
  });
});
