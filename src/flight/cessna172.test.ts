// The cessna172 as a whole: its published performance (POH 172SPHAUS-00, EASA TCDS IM.A.051) and
// how it flies and handles on the ground.

import { describe, expect, it } from 'vitest';
import { loadAirframe } from './airframes.test-helpers.js';
import { flatGround } from './ground.js';
import {
  createHeadlessFlight,
  type FakeInput,
  type HeadlessFlight,
} from './harness.test-helpers.js';
import { airStart } from './system.js';
import { maxLevelSpeed, solveClimb, solveLevelFlight, stallSpeed } from './trim.js';

const C172 = await loadAirframe('cessna172');
const KT = 1.852 / 3.6; // m/s per knot
const FPM = 0.3048 / 60;
const DEG = Math.PI / 180;

type Fig = {
  kmh: number;
  ms: number;
  altitudeM: number;
  massKg: number;
  m: number;
  flapsDeg: number;
};
const figures = (kind: string) =>
  C172.data.published.filter((x) => x.kind === kind) as unknown as Fig[];
const published = (kind: string) => {
  const p = figures(kind)[0];
  if (p === undefined) {
    throw new Error(kind);
  }
  return p;
};

const flyAt = (kmh: number, script: (t: number) => FakeInput): Promise<HeadlessFlight> =>
  createHeadlessFlight('cessna172', 'air', script, (d) => ({ ...d, cruiseKmh: kmh }));

describe('cessna172 performance (POH, section 5)', () => {
  it('top speed at sea level within 3 % of the published 124 kt', () => {
    const p = published('vmax');
    const v = maxLevelSpeed(C172, p.altitudeM, p.massKg) * 3.6;
    expect(Math.abs(v / p.kmh - 1)).toBeLessThan(0.03);
  }, 30_000);

  it('sea-level climb at 74 KIAS and maximum weight within 5 % of 730 ft/min', () => {
    const p = published('climb_rate');
    const roc = solveClimb(C172, { altitudeM: 0, massKg: p.massKg, speedMs: 74 * KT }).rocMs;
    expect(Math.abs(roc / p.ms - 1)).toBeLessThan(0.05);
    expect(roc / FPM).toBeGreaterThan(700);
  }, 30_000);

  it('power-off stall at maximum weight: 53 KCAS flaps up, 48 KCAS flaps full (±3 %)', () => {
    for (const p of figures('stall')) {
      const vs = stallSpeed(C172, p.massKg, p.flapsDeg * DEG) * 3.6;
      expect(Math.abs(vs / p.kmh - 1), `flaps ${p.flapsDeg}`).toBeLessThan(0.03);
    }
  }, 30_000);

  it('still climbs at the 14,000 ft service ceiling, only just (POH: service ceiling 14,000 ft)', () => {
    const p = published('ceiling');
    const best = Math.max(
      ...[55, 60, 65].map(
        (v) =>
          solveClimb(C172, { altitudeM: p.altitudeM, massKg: p.massKg, speedMs: v * KT }).rocMs,
      ),
    );
    // the POH defines the ceiling by 100 ft/min; the model keeps ~30 ft/min there (README)
    expect(best).toBeGreaterThan(0);
    expect(best / FPM).toBeLessThan(250);
  }, 30_000);

  it('at 8500 ft the full-throttle top speed is within 10 % of the POH 75 % power cruise (124 KTAS)', () => {
    const top = maxLevelSpeed(C172, 8500 * 0.3048, 1100) / KT;
    // known model limit (README): the full-throttle speed at altitude is ~5 % below the POH cruise
    expect(top).toBeGreaterThan(112);
    expect(top).toBeLessThan(135);
  }, 30_000);

  it('trims hands-off at 100 kt, 1000 m with the trim tab inside its range', () => {
    const t = solveLevelFlight(C172, {
      altitudeM: 1000,
      massKg: C172.massKg,
      speedMs: C172.data.cruiseKmh / 3.6,
      config: { flapsRad: 0, gearDown: true },
    });
    expect(t.converged).toBe(true);
    expect(t.trimRad).toBeGreaterThan(-19 * DEG);
    expect(t.trimRad).toBeLessThan(22 * DEG);
    expect(t.throttle).toBeGreaterThan(0.3);
    expect(t.throttle).toBeLessThan(0.9);
  }, 30_000);
});

describe('cessna172 in flight', () => {
  it('the airborne start holds level flight hands-off for a minute', async () => {
    const f = await flyAt(100 * 1.852, () => ({}));
    const h0 = f.kinematics().position.y;
    f.step(60);
    expect(Math.abs(f.kinematics().position.y - h0)).toBeLessThan(60);
    expect(Math.abs(f.state().outputs.loadFactor - 1)).toBeLessThan(0.15);
    expect(f.state().damage.broken).toEqual([]);
  }, 60_000);

  it('the Bogatynia start: 750 m above a 250 m ground, level at 100 kt, holds it hands-off', async () => {
    const f = await createHeadlessFlight(
      'cessna172',
      (a) => airStart(a, flatGround(250), 0, 750),
      () => ({}),
    );
    expect(f.kinematics().position.y).toBeCloseTo(1000, 0);
    f.step(1);
    expect(f.state().outputs.tasMs / KT).toBeGreaterThan(98);
    expect(f.state().outputs.tasMs / KT).toBeLessThan(102);
    f.step(19);
    expect(Math.abs(f.kinematics().position.y - 1000)).toBeLessThan(25);
  }, 60_000);

  it('a pull of the yoke at the manoeuvring speed stays inside the structural limit', async () => {
    const f = await flyAt(105 * 1.852, (t) => ({ axes: { pitch: t > 1 && t < 4 ? 1 : 0 } }));
    let high = -Infinity;
    for (let i = 0; i < 60; i++) {
      f.step(0.1);
      high = Math.max(high, f.state().outputs.loadFactor);
    }
    expect(high).toBeGreaterThan(2);
    expect(f.state().damage.broken).toEqual([]);
  }, 60_000);

  it('the right pedal puts the nose right of the flight path', async () => {
    const f = await flyAt(180, (t) => ({ axes: { yaw: t > 1 ? 1 : 0 } }));
    f.step(4);
    expect(f.state().outputs.betaRad).toBeLessThan(-1.0 * DEG);
  }, 30_000);
});

describe('cessna172 on the ground', () => {
  it('stands on its three wheels without sinking or rolling when parked', async () => {
    const f = await createHeadlessFlight('cessna172', 'ground', () => ({}));
    f.step(5);
    expect(f.state().status.mode).not.toBe('crashed');
    expect(f.kinematics().position.y).toBeGreaterThan(0.5);
    expect(f.state().outputs.tasMs).toBeLessThan(0.5);
    expect(f.state().damage.broken).toEqual([]);
  }, 30_000);

  it('starts, rotates at about 50 kt and lifts off within 35 % of the published ground roll', async () => {
    const p = published('takeoff_roll');
    const f = await createHeadlessFlight('cessna172', 'ground', (t) => ({
      pressed: t === 0 ? ['magnetos'] : [],
      down: (t > 0.5 && t < 2.5 ? ['engineStart'] : []).concat(t > 4 && t < 4.2 ? ['brakes'] : []),
      axes: { throttle: t > 5 && t < 9 ? 1 : 0, pitch: t > 15 ? 0.5 : 0 },
    }));
    const z0 = f.kinematics().position.z;
    let liftOffM: number | undefined;
    for (let i = 0; i < 400 && liftOffM === undefined; i++) {
      f.step(0.1);
      if (f.state().status.mode === 'flying') {
        liftOffM = z0 - f.kinematics().position.z;
      }
    }
    expect(liftOffM).toBeDefined();
    // the simulator's rolling resistance and engine run-up are idealised: it rolls a little shorter
    expect(Math.abs((liftOffM as number) / p.m - 1)).toBeLessThan(0.35);
    expect(f.kinematics().position.y).toBeGreaterThan(0.5);
  }, 60_000);

  it('steers on the ground with the pedals through the nose wheel', async () => {
    const f = await createHeadlessFlight('cessna172', 'ground', (t) => ({
      pressed: t === 0 ? ['magnetos'] : [],
      down: (t > 0.5 && t < 2.5 ? ['engineStart'] : []).concat(t > 4 && t < 4.2 ? ['brakes'] : []),
      axes: { throttle: t > 5 && t < 7 ? 1 : 0, yaw: t > 12 ? 1 : 0 },
    }));
    f.step(12);
    const heading = () => {
      const q = f.kinematics().rotation;
      return Math.atan2(2 * (q.w * q.y + q.x * q.z), 1 - 2 * (q.y * q.y + q.x * q.x));
    };
    const h0 = heading();
    f.step(4);
    expect(Math.abs(heading() - h0)).toBeGreaterThan(5 * DEG);
  }, 60_000);
});
