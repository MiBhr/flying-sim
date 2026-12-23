import { describe, expect, it } from 'vitest';
import { parseAircraftFiles } from './load.js';
import {
  AIRCRAFT_IDS,
  collidersPath,
  modelPath,
  readPublicFile,
} from './test-files.test-helpers.js';

describe('parseAircraftFiles', () => {
  it.each(AIRCRAFT_IDS)('loads %s: fsim, node positions, hull', async (id) => {
    const files = parseAircraftFiles(
      await readPublicFile(modelPath(id)),
      await readPublicFile(collidersPath(id)),
    );
    expect(files.fsim.id).toBe(id);
    expect(files.nodes.get('Pt_Gear_Contact_Main_L')).toBeDefined();
    expect(files.hull.length).toBeGreaterThan(50);
  });

  // Spec §6.9: the hull export scaled the hull about its centre and overshot the airframe. The two
  // Fokkers and the F-35 are exported without that bug; the others still carry the bug (flip each
  // entry once its colliders are re-exported).
  const REEXPORTED: readonly string[] = ['f35', 'fokker_d7', 'fokker_ev_stec'];
  it.each(AIRCRAFT_IDS)('hull validation of %s matches its export state', async (id) => {
    const files = parseAircraftFiles(
      await readPublicFile(modelPath(id)),
      await readPublicFile(collidersPath(id)),
    );
    expect(files.hullValid).toBe(REEXPORTED.includes(id));
  });
});
