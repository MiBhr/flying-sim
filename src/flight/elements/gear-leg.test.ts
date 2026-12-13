import { QUAT_IDENTITY } from '@usf/core';
import { describe, expect, it } from 'vitest';
import { loadAirframe } from '../airframes.test-helpers.js';
import { flatGround } from '../ground.js';
import { gearLegForce, landingLoadN } from './gear-leg.js';

const D7 = await loadAirframe('fokker_d7');
const G = 9.80665;
const ground = flatGround(0);

describe('gear legs of fokker_d7', () => {
  it('static loads sum to the weight; every leg has a positive stiffness', () => {
    const sum = D7.legs.reduce((s, l) => s + l.staticLoadN, 0);
    expect(Math.abs(sum - D7.massKg * G) / (D7.massKg * G)).toBeLessThan(1e-9);
    expect(D7.legs).toHaveLength(3);
    for (const l of D7.legs) {
      expect(l.stiffnessNm).toBeGreaterThan(0);
      expect(l.dampingNsm).toBeGreaterThan(0);
    }
    const tail = D7.legs.find((l) => l.fsim.kind === 'skid');
    const main = D7.legs.find((l) => l.fsim.kind === 'wheel');
    expect(tail?.staticLoadN).toBeLessThan(main?.staticLoadN ?? 0);
    expect(D7.legs.some((l) => l.brakes)).toBe(false);
  });

  const leg = D7.legs[0];
  if (leg === undefined) {
    throw new Error('no leg');
  }

  it('above the ground: no force', () => {
    const r = gearLegForce(
      leg,
      { x: 0, y: 0.1, z: 0 },
      QUAT_IDENTITY,
      { x: 0, y: 0, z: 0 },
      ground,
      0,
      0,
    );
    expect(Math.hypot(r.forceWorld.x, r.forceWorld.y, r.forceWorld.z)).toBe(0);
    expect(r.compressionM).toBe(0);
  });

  it('0.03 m into the ground at rest: stiffness × 0.03 along the normal', () => {
    const r = gearLegForce(
      leg,
      { x: 0, y: -0.03, z: 0 },
      QUAT_IDENTITY,
      { x: 0, y: 0, z: 0 },
      ground,
      0,
      0,
    );
    expect(r.forceWorld.y).toBeCloseTo(leg.stiffnessNm * 0.03, 6);
    expect(Math.abs(r.forceWorld.x) + Math.abs(r.forceWorld.z)).toBeLessThan(1e-9);
    expect(r.compressionM).toBeCloseTo(0.03, 12);
    expect(r.bottomed).toBe(false);
  });

  it('beyond full travel: bottomed, stiffer', () => {
    const depth = leg.travelM + 0.02;
    const r = gearLegForce(
      leg,
      { x: 0, y: -depth, z: 0 },
      QUAT_IDENTITY,
      { x: 0, y: 0, z: 0 },
      ground,
      0,
      0,
    );
    expect(r.bottomed).toBe(true);
    expect(r.forceWorld.y).toBeGreaterThan(leg.stiffnessNm * depth);
  });

  it('rolling forward: small resistance against the motion; sinking adds damping', () => {
    const r = gearLegForce(
      leg,
      { x: 0, y: -0.03, z: 0 },
      QUAT_IDENTITY,
      { x: 0, y: -1, z: -20 },
      ground,
      0,
      0,
    );
    expect(r.forceWorld.z).toBeGreaterThan(0);
    expect(r.forceWorld.z).toBeLessThan(0.05 * r.forceWorld.y);
    expect(r.forceWorld.y).toBeGreaterThan(leg.stiffnessNm * 0.03);
    expect(r.normalSpeedMs).toBeCloseTo(-1, 12);
  });

  it('sideways slide: lateral force limited by friction', () => {
    const r = gearLegForce(
      leg,
      { x: 0, y: -0.03, z: 0 },
      QUAT_IDENTITY,
      { x: 5, y: 0, z: -10 },
      ground,
      0,
      0,
    );
    expect(r.forceWorld.x).toBeLessThan(0);
    expect(Math.abs(r.forceWorld.x)).toBeLessThanOrEqual(0.8 * r.forceWorld.y + 1e-9);
  });

  it('low-speed friction stays within the gradient stable at the 1/60 s step', () => {
    for (const l of D7.legs) {
      // the leg's carried mass, stopped in no less than 4 steps
      expect(l.frictionDampingNsm).toBeCloseTo((0.25 * l.staticLoadN) / G / (1 / 60), 6);
      for (const v of [
        { x: 0.01, y: 0, z: 0 },
        { x: 0, y: 0, z: 0.01 },
      ]) {
        const r = gearLegForce(l, { x: 0, y: -0.03, z: 0 }, QUAT_IDENTITY, v, ground, 0, 0);
        const tangential = Math.hypot(r.forceWorld.x, r.forceWorld.z);
        expect(tangential).toBeLessThanOrEqual(l.frictionDampingNsm * 0.01 * (1 + 1e-9));
      }
    }
  });

  it('tail skid: drags 0.4 × load along the fuselage, grips 1.0 × load sideways', () => {
    const skid = D7.legs.find((l) => l.fsim.kind === 'skid');
    if (skid === undefined) {
      throw new Error('skid');
    }
    const at = { x: 0, y: -0.03, z: 0 };
    const along = gearLegForce(skid, at, QUAT_IDENTITY, { x: 0, y: 0, z: -2 }, ground, 0, 0);
    const across = gearLegForce(skid, at, QUAT_IDENTITY, { x: 2, y: 0, z: 0 }, ground, 0, 0);
    const n = along.forceWorld.y;
    expect(along.forceWorld.z / n).toBeCloseTo(0.4, 6);
    expect(Math.abs(along.forceWorld.x)).toBeLessThan(1e-9);
    expect(-across.forceWorld.x / across.forceWorld.y).toBeCloseTo(1.0, 6);
  });
});

describe('landing load and ultimate load', () => {
  it('the peak force of a touchdown grows with the sink speed', () => {
    for (const leg of D7.legs) {
      expect(landingLoadN(leg, 1)).toBeGreaterThan(leg.staticLoadN);
      expect(landingLoadN(leg, 2)).toBeGreaterThan(landingLoadN(leg, 1));
      expect(landingLoadN(leg, 4)).toBeGreaterThan(landingLoadN(leg, 3));
    }
  });

  it('each leg breaks at 1.5 × the load of a touchdown at the design sink speed (3 m/s)', () => {
    for (const leg of D7.legs) {
      expect(leg.ultimateLoadN).toBeCloseTo(1.5 * landingLoadN(leg, 3), 6);
    }
  });

  it('the design sink speed comes from the flight data when given', async () => {
    const soft = await loadAirframe('fokker_d7', (d) => ({ ...d, crash: { gearSinkMs: 2 } }));
    const leg = soft.legs[0];
    if (leg === undefined) {
      throw new Error('no leg');
    }
    expect(leg.ultimateLoadN).toBeCloseTo(1.5 * landingLoadN(leg, 2), 6);
  });
});

describe('travel: strut and tyre', () => {
  it('a wheel travels its strut travel plus its tyre deflection (15 % of the wheel radius)', () => {
    for (const leg of D7.legs) {
      const tyre = leg.fsim.kind === 'skid' ? 0 : 0.15 * leg.fsim.radiusM;
      expect(leg.travelM).toBeCloseTo(leg.fsim.strutTravelM + tyre, 9);
    }
  });

  it('the static load compresses each leg to half its travel', () => {
    for (const leg of D7.legs) {
      expect(leg.staticLoadN / leg.stiffnessNm).toBeCloseTo(0.5 * leg.travelM, 9);
    }
  });
});
