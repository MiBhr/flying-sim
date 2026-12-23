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

  // Spec §6.9: exports that scaled the hull about its centre overshot the airframe by up to 11 m;
  // the loader then falls back to the part primitives' corners.
  it.each(AIRCRAFT_IDS)('the hull of %s stays within the airframe', async (id) => {
    const files = parseAircraftFiles(
      await readPublicFile(modelPath(id)),
      await readPublicFile(collidersPath(id)),
    );
    expect(files.hullValid).toBe(true);
  });
});
