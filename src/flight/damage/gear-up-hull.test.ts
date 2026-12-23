// With the gear up an aircraft lies on its belly. `COL_Hull` wraps it standing on its wheels, so
// that hull alone held a belly-landed Łoś two metres above the ground on wheels it had put away.

import { quatRotateVec3 } from '@usf/core';
import { describe, expect, it } from 'vitest';
import type { Airframe } from '../airframe.js';
import { loadAirframe } from '../airframes.test-helpers.js';
import { createHeadlessFlight } from '../harness.test-helpers.js';
import type { StartSpec } from '../system.js';
import { damagedAirframe } from './damaged-airframe.js';
import { bellyTouchdown, idle } from './scenarios.test-helpers.js';

describe('contact points with the gear up', () => {
  it.each([
    ['pzl_los', 38],
    ['fa50', 70],
  ] as const)(
    '%s at %s m/s slides on what is drawn of its belly',
    async (id, speedMs) => {
      const start = (a: Airframe): StartSpec => {
        const s = bellyTouchdown(1)(a);
        const velocity = { ...s.kinematics.velocity, z: -speedMs };
        return { ...s, kinematics: { ...s.kinematics, velocity } };
      };
      const f = await createHeadlessFlight(id, start, idle);
      f.step(5);
      const { position, rotation } = f.kinematics();
      const { broken, cgShiftBody: shift } = f.state().damage;
      const heights = (await loadAirframe(id)).parts?.parts
        .filter((p) => p.kind !== 'gear' && p.kind !== 'leg' && !broken.includes(p.id))
        .flatMap((p) => p.drawn ?? [])
        .map(
          (p) =>
            position.y +
            quatRotateVec3(rotation, { x: p.x - shift.x, y: p.y - shift.y, z: p.z - shift.z }).y,
        );
      const low = Math.min(...(heights ?? []));
      expect(low).toBeGreaterThan(-0.1);
      expect(low).toBeLessThan(0.3);
    },
    30_000,
  );

  it('has no point on the gear, whole or damaged', async () => {
    const los = await loadAirframe('pzl_los');
    for (const a of [los, damagedAirframe(los, new Set(['Prop_1'])).airframe]) {
      expect(a.hullGearUp?.points.length).toBeGreaterThan(50);
      expect(a.hullGearUp?.part).toHaveLength(a.hullGearUp?.points.length ?? 0);
      const kinds = new Set(a.hullGearUp?.part.map((i) => a.parts?.parts[i]?.kind));
      expect(kinds.has('gear') || kinds.has('leg')).toBe(false);
    }
  });

  it('is left out for fixed gear', async () => {
    expect((await loadAirframe('fokker_d7')).hullGearUp).toBeUndefined();
  });
});
