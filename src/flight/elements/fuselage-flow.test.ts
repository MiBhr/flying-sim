// The fuselage in a sideslip (final review follow-up 2026-12-14): the crossflow around it lifts the
// air at a high wing on the windward side and sinks it on the lee side, so a sideslip rolls the
// aircraft away from the wind.

import { quatFromAxisAngle, quatRotateVec3 } from '@usf/core';
import { describe, expect, it } from 'vitest';
import { loadAirframe } from '../airframes.test-helpers.js';
import { isa } from '../atmosphere.js';
import { flatGround } from '../ground.js';
import { computeLoads } from '../model.js';
import { airStart } from '../system.js';
import { fuselageSidewash } from './fuselage-flow.js';

const ROUND = { x: 0, y: 0, halfWidthM: 0.5, halfHeightM: 0.5 };

describe('fuselageSidewash (a 2-D dipole: the crossflow around the section)', () => {
  it('air from the right (moving −x): rising above the right side, sinking above the left', () => {
    const right = fuselageSidewash(ROUND, { x: 1, y: 1, z: 0 }, -10);
    const left = fuselageSidewash(ROUND, { x: -1, y: 1, z: 0 }, -10);
    // Δw = −2·U·c·X·Y / r⁴ with c = 0.25 m², r² = 2
    expect(right.y).toBeCloseTo((-2 * -10 * 0.25 * 1 * 1) / 4, 9);
    expect(left.y).toBeCloseTo(-right.y, 9);
  });

  it('over the top of a round section the crossflow is twice as fast', () => {
    const top = fuselageSidewash(ROUND, { x: 0, y: 0.5, z: 0 }, -10);
    expect(top.x).toBeCloseTo(-10, 9);
    expect(top.y).toBeCloseTo(0, 9);
  });
});

/** The wing's rolling moment per radian of sideslip over q·S·b (+: rolls away from the wind). */
async function wingRollDueToSideslip(id: 'fokker_d7' | 'pzl_los', fuselage: boolean) {
  const base = await loadAirframe(id);
  const { fuselage: _, ...bare } = base;
  const a = fuselage ? base : bare;
  const s = airStart(base, flatGround(0));
  const k = s.kinematics;
  const air = isa(k.position.y);
  const step = { dtS: 1 / 60, gravity: { x: 0, y: -9.80665, z: 0 } };
  const rollAt = (beta: number) => {
    // the aircraft moving a little to its left: the wind comes from the left
    const v = quatRotateVec3(quatFromAxisAngle({ x: 0, y: 1, z: 0 }, beta), k.velocity);
    const l = computeLoads(a, { ...k, velocity: v }, s.state, air, flatGround(-1000), step);
    return -(l.outputs.loads.find((x) => x.id === 'wing')?.torqueBodyNm.z ?? 0);
  };
  const d = (2 * Math.PI) / 180;
  const speed = Math.hypot(k.velocity.x, k.velocity.y, k.velocity.z);
  const q = 0.5 * air.densityKgM3 * speed * speed;
  return (rollAt(d) - rollAt(0)) / d / (q * a.fsim.dimensions.wingAreaM2 * a.fsim.dimensions.spanM);
}

describe('roll due to sideslip from the crossflow around the fuselage', () => {
  it('fokker_d7: the high upper wing gains more than the low lower wing loses', async () => {
    // no dihedral: the wings alone give none; the upper wing 0.92 m above the axis, the lower
    // 0.51 m below it nearly cancel, the upper ahead
    expect(Math.abs(await wingRollDueToSideslip('fokker_d7', false))).toBeLessThan(0.001);
    const withBody = await wingRollDueToSideslip('fokker_d7', true);
    expect(withBody).toBeGreaterThan(0.001);
    expect(withBody).toBeLessThan(0.01);
  });

  it('pzl_los: under its deep, narrow fuselage the low wing loses what its dihedral gives', async () => {
    const without = await wingRollDueToSideslip('pzl_los', false);
    const withBody = await wingRollDueToSideslip('pzl_los', true);
    expect(without).toBeGreaterThan(0.015);
    // USAF DATCOM's wing-body term, 1.2 √A · (z_w/b) · (2d/b), makes the loss 0.015 for this section;
    // the strips next to the fuselage see the whole of its crossflow, so here it is up to 2.5 times that
    expect(without - withBody).toBeGreaterThan(0.015);
    expect(without - withBody).toBeLessThan(0.038);
  }, 20_000);
});
