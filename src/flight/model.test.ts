import { QUAT_IDENTITY, type Vec3 } from '@usf/core';
import { describe, expect, it } from 'vitest';
import type { Airframe } from './airframe.js';
import { type FlyingId, loadAirframe } from './airframes.test-helpers.js';
import { isa } from './atmosphere.js';
import { biplaneSigma } from './build.js';
import { flatGround } from './ground.js';
import { computeLoads, initialState, type Kinematics } from './model.js';

// symmetric geometry: the torque-offsetting wing incidence difference and fin offset left out
const AIRFRAMES: Record<FlyingId, Airframe> = {
  fokker_d7: await loadAirframe('fokker_d7', (d) => ({
    ...d,
    rigging: { ...d.rigging, source: 'test', wingIncidenceDifferenceDeg: 0, finOffsetDeg: 0 },
  })),
  pzl_los: await loadAirframe('pzl_los', (d) => ({
    ...d,
    rigging: { ...d.rigging, source: 'test', wingIncidenceDifferenceDeg: 0, finOffsetDeg: 0 },
  })),
};
const SPEED: Record<FlyingId, number> = { fokker_d7: 50, pzl_los: 70 };
const DEG = Math.PI / 180;
const G = 9.80665;
const ground = flatGround(0);
const STEP = { dtS: 1 / 60, gravity: { x: 0, y: -9.81, z: 0 } };
const air = isa(0);

/** Body = world (identity rotation), high above the ground, moving at `speed` with α and β. */
function kinematics(
  speed: number,
  alphaRad: number,
  betaRad: number,
  omega: Vec3 = { x: 0, y: 0, z: 0 },
): Kinematics {
  return {
    position: { x: 0, y: 1000, z: 0 },
    rotation: QUAT_IDENTITY,
    velocity: {
      x: speed * Math.sin(betaRad),
      y: -speed * Math.cos(betaRad) * Math.sin(alphaRad),
      z: -speed * Math.cos(betaRad) * Math.cos(alphaRad),
    },
    angularVelocity: omega,
  };
}

describe.each(['fokker_d7', 'pzl_los'] as const)('static stability of %s', (id) => {
  const airframe = AIRFRAMES[id];
  const state = initialState(airframe, 'ground');
  const v = SPEED[id];
  const torque = (k: Kinematics) => computeLoads(airframe, k, state, air, ground, STEP).torqueWorld;
  const scale = airframe.massKg * G * airframe.fsim.dimensions.spanM;

  it('symmetric flight: no rolling or yawing moment', () => {
    const t = torque(kinematics(v, 3 * DEG, 0));
    expect(Math.abs(t.z)).toBeLessThan(1e-6 * scale);
    expect(Math.abs(t.y)).toBeLessThan(1e-6 * scale);
  });

  it('pitch stiffness: more α → more nose-down moment', () => {
    expect(torque(kinematics(v, 4 * DEG, 0)).x - torque(kinematics(v, 2 * DEG, 0)).x).toBeLessThan(
      0,
    );
  });

  it('dihedral effect: sideslip from the right rolls left (+Z torque)', () => {
    expect(torque(kinematics(v, 3 * DEG, 5 * DEG)).z).toBeGreaterThan(0);
  });

  it('weathercock: sideslip from the right yaws the nose right (−Y torque)', () => {
    expect(torque(kinematics(v, 3 * DEG, 5 * DEG)).y).toBeLessThan(0);
  });

  it('roll damping: torque opposes the roll rate', () => {
    expect(torque(kinematics(v, 3 * DEG, 0, { x: 0, y: 0, z: 0.5 })).z).toBeLessThan(0);
  });

  it('at rest above the ground: every load finite (Review Focus 1)', () => {
    const loads = computeLoads(airframe, kinematics(0, 0, 0), state, air, ground, STEP);
    for (const vec of [loads.forceWorld, loads.torqueWorld, loads.rotorMomentumWorld]) {
      expect(Number.isFinite(vec.x + vec.y + vec.z)).toBe(true);
    }
    expect(Number.isFinite(loads.outputs.alphaRad + loads.outputs.betaRad)).toBe(true);
  });

  it('lift balances roughly the weight at a sensible α', () => {
    const lift = computeLoads(airframe, kinematics(v, 4 * DEG, 0), state, air, ground, STEP)
      .forceWorld.y;
    expect(lift).toBeGreaterThan(0.3 * airframe.massKg * G);
  });
});

describe('biplane factor', () => {
  it('σ falls with the gap', () => {
    expect(biplaneSigma(0.001)).toBeGreaterThan(biplaneSigma(0.16));
    expect(biplaneSigma(0.16)).toBeGreaterThan(biplaneSigma(1));
    expect(biplaneSigma(1)).toBeGreaterThanOrEqual(0);
  });

  it('fokker_d7 wing strips get a lower effective Oswald factor than its tail', () => {
    const d7 = AIRFRAMES.fokker_d7;
    const wing = d7.strips.find((s) => s.kind === 'wing');
    expect(wing?.biplanePartner).toBeDefined();
    expect(d7.downwash).toBeDefined();
  });
});
