// A wreck lies on the ground, not in it: what is drawn of the fuselage stays above the surface
// once it has come to rest. It used to touch with the few points of the whole aircraft's convex
// hull that the fuselage owned, all near its middle, and tipped nose-down metres into the ground.

import { quatRotateVec3 } from '@usf/core';
import { describe, expect, it } from 'vitest';
import { loadAirframe } from '../airframes.test-helpers.js';
import { meshPositions, readGlb } from '../glb.js';
import { createHeadlessFlight } from '../harness.test-helpers.js';
import { modelPath, readPublicFile } from '../test-files.test-helpers.js';
import { damagedAirframe } from './damaged-airframe.js';
import { idle, threePoint, touchdown } from './scenarios.test-helpers.js';

/** Deeper than this a fuselage is visibly in the ground, m. */
const SUNK_M = 0.1;

const IDS = ['albatros_b2', 'fokker_d7', 'pzl_los'] as const;
/** Three-point approach speed, m/s. */
const APPROACH_MS = { albatros_b2: 20, fokker_d7: 22.5, pzl_los: 38 } as const;

describe.each(IDS)('the wreck of %s', (id) => {
  it('touches the ground with the whole length of its fuselage', async () => {
    const base = await loadAirframe(id);
    const root = base.parts?.parts[0];
    const lost = (base.parts?.parts ?? []).filter((p) => p.kind === 'wing' || p.kind === 'nose');
    const wreck = damagedAirframe(base, new Set(lost.map((p) => p.id)));
    const own = wreck.airframe.hull.filter((_, i) => wreck.airframe.parts?.hullPart[i] === 0);
    const mesh = meshPositions(readGlb(await readPublicFile(modelPath(id))), 'Fuselage');
    expect(root?.kind).toBe('root');
    // or further: the cowlings that stay in front of it touch as well
    const drawn = mesh.map((p) => p.z - wreck.cgShiftBody.z);
    expect(Math.min(...own.map((p) => p.z))).toBeLessThan(Math.min(...drawn) + SUNK_M);
    expect(Math.max(...own.map((p) => p.z))).toBeGreaterThan(Math.max(...drawn) - SUNK_M);
  });

  it.each([
    ['a hard two-point landing', touchdown(id === 'pzl_los' ? 4.5 : 6)],
    ['a dropped three-point landing', threePoint(APPROACH_MS[id], 8)],
  ] as const)(
    'lies on the ground after %s',
    async (_name, start) => {
      const f = await createHeadlessFlight(id, start, idle);
      f.step(25);
      const { position, rotation } = f.kinematics();
      const shift = f.state().damage.cgShiftBody;
      const mesh = meshPositions(readGlb(await readPublicFile(modelPath(id))), 'Fuselage');
      const low = Math.min(
        ...mesh.map(
          (p) =>
            position.y +
            quatRotateVec3(rotation, { x: p.x - shift.x, y: p.y - shift.y, z: p.z - shift.z }).y,
        ),
      );
      expect(f.state().damage.broken.length).toBeGreaterThan(0);
      expect(low).toBeGreaterThan(-SUNK_M);
    },
    60000,
  );
});
