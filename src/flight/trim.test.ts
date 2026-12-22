import { describe, expect, it } from 'vitest';
import { loadAirframe } from './airframes.test-helpers.js';
import { maxLevelSpeed, solveClimb, solveLevelFlight, stallSpeed, stateFromTrim } from './trim.js';

const ALB = await loadAirframe('albatros_b2');
const D7 = await loadAirframe('fokker_d7');
const LOS = await loadAirframe('pzl_los');
const G = 9.80665;
const KMH = 3.6;
const LEVEL = { flapsRad: 0, gearDown: false };

describe('level-flight trim', () => {
  it('albatros_b2 hands-off at 1000 m: converged, 80–150 km/h, within full throttle', () => {
    const t = solveLevelFlight(ALB, {
      altitudeM: 1000,
      massKg: ALB.massKg,
      config: { flapsRad: 0, gearDown: true },
    });
    expect(t.converged).toBe(true);
    expect(t.speedMs * KMH).toBeGreaterThan(80);
    expect(t.speedMs * KMH).toBeLessThan(150);
    expect(t.throttle).toBeGreaterThan(0);
    expect(t.throttle).toBeLessThanOrEqual(1);
  });

  it('fokker_d7 hands-off at 1000 m: converged, 90–180 km/h, residual < 0.5 % of weight', () => {
    const t = solveLevelFlight(D7, {
      altitudeM: 1000,
      massKg: D7.massKg,
      config: { flapsRad: 0, gearDown: true },
    });
    expect(t.converged).toBe(true);
    expect(t.speedMs * KMH).toBeGreaterThan(90);
    expect(t.speedMs * KMH).toBeLessThan(180);
    expect(t.residualN).toBeLessThan(0.005 * D7.massKg * G);
    expect(t.throttle).toBeGreaterThan(0);
    expect(t.throttle).toBeLessThanOrEqual(1);
  });

  it('pzl_los at cruise, 1000 m: converged with the stick centred and the tab within its limits', () => {
    const t = solveLevelFlight(LOS, {
      altitudeM: 1000,
      massKg: LOS.massKg,
      speedMs: LOS.data.cruiseKmh / KMH,
      config: LEVEL,
    });
    expect(t.converged).toBe(true);
    expect(t.stickPitch).toBe(0);
    expect(t.trimRad).toBeGreaterThanOrEqual(-15 * (Math.PI / 180) - 1e-9);
    expect(t.trimRad).toBeLessThanOrEqual(15 * (Math.PI / 180) + 1e-9);
  });
});

describe.each([
  ['albatros_b2', ALB, true],
  ['fokker_d7', D7, true],
  ['pzl_los', LOS, false],
] as const)('speeds of %s', (_id, airframe, gearDown) => {
  it('stall < trim speed < max level speed; positive climb between', () => {
    const vs = stallSpeed(airframe, airframe.massKg, 0);
    const trim = solveLevelFlight(airframe, {
      altitudeM: 1000,
      massKg: airframe.massKg,
      ...(airframe.fsim.controls.some((c) => c.kind === 'trim_tab')
        ? { speedMs: airframe.data.cruiseKmh / KMH }
        : {}),
      config: { flapsRad: 0, gearDown },
    });
    const vmax = maxLevelSpeed(airframe, 1000, airframe.massKg);
    expect(vs).toBeGreaterThan(10);
    expect(vs).toBeLessThan(trim.speedMs);
    expect(trim.speedMs).toBeLessThan(vmax);
    const climb = solveClimb(airframe, {
      altitudeM: 0,
      massKg: airframe.massKg,
      speedMs: 1.4 * vs,
    });
    expect(climb.converged).toBe(true);
    expect(climb.rocMs).toBeGreaterThan(0);
  }, 30_000);
});

describe('stateFromTrim', () => {
  it('builds a flying start at the trimmed speed and attitude', () => {
    const t = solveLevelFlight(D7, {
      altitudeM: 1000,
      massKg: D7.massKg,
      config: { flapsRad: 0, gearDown: true },
    });
    const { kinematics, state } = stateFromTrim(D7, t, 1000);
    expect(kinematics.position.y).toBe(1000);
    expect(
      Math.hypot(kinematics.velocity.x, kinematics.velocity.y, kinematics.velocity.z),
    ).toBeCloseTo(t.speedMs, 9);
    expect(state.status.mode).toBe('flying');
    expect(state.cockpit.throttle[0]).toBeCloseTo(t.throttle, 12);
  });
});
