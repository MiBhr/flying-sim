// The fa50 as a whole: its published performance, and how its flight control system flies it.

import { describe, expect, it } from 'vitest';
import { loadAirframe } from './airframes.test-helpers.js';
import {
  createHeadlessFlight,
  type FakeInput,
  type HeadlessFlight,
} from './harness.test-helpers.js';
import { worldToBody } from './math.js';
import { leadingEdgeDeg } from './subsystems/flight-control.js';
import type { TurbofanState } from './subsystems/turbofan.js';
import { maxLevelSpeed, solveClimb, solveLevelFlight, stallSpeed } from './trim.js';

const JET = await loadAirframe('fa50');
const KMH = 3.6;
const DEG = Math.PI / 180;

const published = (kind: string) => {
  const p = JET.data.published.find((x) => x.kind === kind);
  if (p === undefined) {
    throw new Error(kind);
  }
  return p as unknown as { kmh: number; ms: number; altitudeM: number; massKg: number };
};

const flyAt = (kmh: number, script: (t: number) => FakeInput): Promise<HeadlessFlight> =>
  createHeadlessFlight('fa50', 'air', script, (d) => ({ ...d, cruiseKmh: kmh }));

describe('fa50 performance', () => {
  it('top speed at 9150 m within 3 % of the published Mach 1.5', () => {
    const p = published('vmax');
    const v = maxLevelSpeed(JET, p.altitudeM, p.massKg) * KMH;
    expect(Math.abs(v / p.kmh - 1)).toBeLessThan(0.03);
  }, 30_000);

  it('climb rate at take-off mass within 5 % of the published one', () => {
    const p = published('climb_rate');
    const best = Math.max(
      ...[260, 275, 290, 305].map(
        (speedMs) => solveClimb(JET, { altitudeM: 0, massKg: p.massKg, speedMs }).rocMs,
      ),
    );
    expect(Math.abs(best / p.ms - 1)).toBeLessThan(0.05);
  }, 30_000);

  it('still climbs at its service ceiling', () => {
    const p = published('ceiling');
    const best = Math.max(
      ...[260, 300, 350].map(
        (speedMs) => solveClimb(JET, { altitudeM: p.altitudeM, massKg: p.massKg, speedMs }).rocMs,
      ),
    );
    expect(best).toBeGreaterThan(0.5);
  }, 30_000);

  it('stalls between 180 and 250 km/h with gear and flaps out; needs more thrust when slow', () => {
    const vs = stallSpeed(JET, JET.massKg, 0) * KMH;
    expect(vs).toBeGreaterThan(180);
    expect(vs).toBeLessThan(250);
    const at = (speedMs: number) =>
      solveLevelFlight(JET, {
        altitudeM: 1000,
        massKg: JET.massKg,
        speedMs,
        config: { flapsRad: 0, gearDown: true },
      });
    expect(at(80).alphaRad).toBeGreaterThan(at(110).alphaRad);
  }, 30_000);
});

describe('fa50 flight control', () => {
  it('hands off, it holds its path for a minute', async () => {
    const f = await flyAt(800, () => ({}));
    const h0 = f.kinematics().position.y;
    f.step(60);
    expect(Math.abs(f.kinematics().position.y - h0)).toBeLessThan(40);
    expect(Math.abs(f.state().outputs.loadFactor - 1)).toBeLessThan(0.05);
    expect(Math.abs(f.state().outputs.betaRad)).toBeLessThan(0.5 * DEG);
  }, 30_000);

  it.each([
    [500, 1],
    [800, 1],
    [1100, 1],
    [800, -1],
  ])(
    'full stick at %d km/h (%d): inside its limits and in one piece',
    async (kmh, stick) => {
      const f = await flyAt(kmh, (t) => ({ axes: { pitch: t > 1 && t < 5 ? stick : 0 } }));
      let high = -Infinity;
      let low = Infinity;
      let alpha = -Infinity;
      for (let i = 0; i < 80; i++) {
        f.step(0.1);
        const o = f.state().outputs;
        high = Math.max(high, o.loadFactor);
        low = Math.min(low, o.loadFactor);
        alpha = Math.max(alpha, o.alphaRad);
      }
      expect(f.state().damage.broken).toEqual([]);
      expect(high).toBeLessThan(9);
      expect(low).toBeGreaterThan(-3.5);
      expect(alpha).toBeLessThan(28 * DEG);
      if (stick < 0) {
        expect(low).toBeLessThan(-2.5);
      } else if (kmh >= 800) {
        expect(high).toBeGreaterThan(7);
      }
    },
    30_000,
  );

  it('rolls right at about 200°/s on full stick and stops when it is let go', async () => {
    const f = await flyAt(800, (t) => ({ axes: { roll: t > 1 && t < 2.5 ? 1 : 0 } }));
    f.step(2.4);
    // right wing down: negative about z (aft)
    const rate = () => {
      const k = f.kinematics();
      return -worldToBody(k.rotation, k.angularVelocity).z;
    };
    expect(rate()).toBeGreaterThan(170 * DEG);
    expect(rate()).toBeLessThan(250 * DEG);
    f.step(1.6);
    expect(Math.abs(rate())).toBeLessThan(3 * DEG);
  }, 30_000);

  it('the right pedal puts the nose right of the flight path', async () => {
    const f = await flyAt(600, (t) => ({ axes: { yaw: t > 1 ? 1 : 0 } }));
    f.step(4);
    expect(f.state().outputs.betaRad).toBeLessThan(-1.5 * DEG);
  }, 30_000);

  it('the airbrakes slow it down', async () => {
    const press = await flyAt(800, (t) => ({
      pressed: t > 1 && t < 1 + 1.5 / 60 ? ['airbrake'] : [],
    }));
    const none = await flyAt(800, () => ({}));
    press.step(8);
    none.step(8);
    expect(press.state().cockpit.airbrake).toBe(1);
    expect(press.state().outputs.tasMs).toBeLessThan(none.state().outputs.tasMs - 8);
  }, 30_000);

  it('leading-edge flaps: down with the angle of attack, up with speed (NASA TP-1538)', () => {
    expect(leadingEdgeDeg(10, 0)).toBeCloseTo(15.25, 9);
    expect(leadingEdgeDeg(2, 0.6)).toBeLessThan(0);
  });
});

describe('fa50 on the runway', () => {
  it('starts, takes off with full afterburner and climbs away', async () => {
    const f = await createHeadlessFlight('fa50', 'ground', (t) => ({
      pressed: t === 0 ? ['magnetos'] : [],
      down: t > 0.5 && t < 1 ? ['engineStart'] : t > 38 && t < 38.2 ? ['brakes'] : [],
      // to the stop, let go, on into the afterburner
      axes: {
        throttle: (t > 35 && t < 39) || t > 39.5 ? 1 : 0,
        pitch: t > 50 ? 0.3 : 0,
      },
    }));
    f.step(34);
    const engine = f.state().subsystems.engine_1 as TurbofanState;
    expect(engine.mode).toBe('running');
    // the parking brake holds it at idle
    expect(f.state().outputs.tasMs).toBeLessThan(0.5);
    let liftOffM: number | undefined;
    const z0 = f.kinematics().position.z;
    for (let i = 0; i < 320; i++) {
      f.step(0.1);
      if (liftOffM === undefined && f.state().status.mode === 'flying') {
        liftOffM = z0 - f.kinematics().position.z;
      }
    }
    expect(f.state().damage.broken).toEqual([]);
    expect(f.state().status.mode).toBe('flying');
    expect(liftOffM).toBeGreaterThan(300);
    expect(liftOffM).toBeLessThan(1500);
    expect(f.kinematics().position.y).toBeGreaterThan(100);
    // fuel burnt is mass gone
    expect(f.massKg()).toBeLessThan(JET.massKg - 50);
  }, 60_000);
});
