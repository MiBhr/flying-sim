// The mig29 as a whole: its textbook performance, its limits, and its brake parachute and
// undercarriage, whose outcomes come from the loads.

import { describe, expect, it } from 'vitest';
import type { Airframe } from './airframe.js';
import { loadAirframe } from './airframes.test-helpers.js';
import { touchdown } from './damage/scenarios.test-helpers.js';
import {
  createHeadlessFlight,
  type FakeInput,
  type HeadlessFlight,
} from './harness.test-helpers.js';
import { bodyToWorld, worldToBody } from './math.js';
import type { BrakeChuteState } from './subsystems/brake-chute.js';
import { GEAR_DOWN } from './subsystems/gear.js';
import type { TurbofanState } from './subsystems/turbofan.js';
import type { StartSpec } from './system.js';
import { maxLevelSpeed, solveClimb, solveLevelFlight, stateFromTrim } from './trim.js';

const JET = await loadAirframe('mig29');
const KMH = 3.6;
const DEG = Math.PI / 180;
const ENGINES = ['engine_1', 'engine_2'] as const;

const flyAt = (kmh: number, script: (t: number) => FakeInput): Promise<HeadlessFlight> =>
  createHeadlessFlight('mig29', 'air', script, (d) => ({ ...d, cruiseKmh: kmh }));

const level = (kmh: number, landing: boolean) =>
  solveLevelFlight(JET, {
    altitudeM: 0,
    massKg: 13_000,
    speedMs: kmh / KMH,
    config: { flapsRad: landing ? 25 * DEG : 0, gearDown: landing },
  });

describe('mig29 performance (textbook)', () => {
  it('top speed at 11 000 m within 2 % of 2450 km/h', () => {
    const v = maxLevelSpeed(JET, 11_000, 13_000) * KMH;
    expect(Math.abs(v / 2450 - 1)).toBeLessThan(0.02);
  }, 30_000);

  it('still climbs at 17 500 m', () => {
    const { rocMs } = solveClimb(JET, { altitudeM: 17_500, massKg: 12_725, speedMs: 531 });
    expect(rocMs).toBeGreaterThan(0.5);
  }, 30_000);

  it('angle of attack: 12° at a lift coefficient of 0.83, 24° at 1.42', () => {
    // at 13 000 kg these are 292 and 224 km/h at sea level
    expect(Math.abs(level(292, false).alphaRad / DEG - 12)).toBeLessThan(1.5);
    expect(Math.abs(level(224, false).alphaRad / DEG - 24)).toBeLessThan(2.5);
  }, 30_000);

  it('approach: the tailplane holds the nose up against the flaps, more so when slower', () => {
    const slow = level(260, true);
    const fast = level(360, true);
    expect(slow.converged && fast.converged).toBe(true);
    expect(fast.stickPitch).toBeGreaterThan(0.05);
    expect(slow.stickPitch).toBeGreaterThan(fast.stickPitch);
  }, 30_000);

  it('at 1000 m, from 600 to 1100 km/h with full afterburner in 13.5 s at 13 000 kg', async () => {
    // the lever stops at full dry power until it is let go
    const f = await flyAt(500, (t) => ({ axes: { throttle: t < 2 || t > 2.2 ? 1 : 0 } }));
    let from: number | undefined;
    let to: number | undefined;
    for (let i = 0; i < 700 && to === undefined; i++) {
      f.step(0.05);
      const v = f.state().outputs.tasMs * KMH;
      from ??= v > 600 ? i * 0.05 : undefined;
      to ??= v > 1100 ? i * 0.05 : undefined;
    }
    const seconds = (((to ?? Number.NaN) - (from ?? 0)) * 13_000) / f.massKg();
    expect(seconds / 13.5).toBeGreaterThan(0.95);
    expect(seconds / 13.5).toBeLessThan(1.2);
  }, 30_000);
});

describe('mig29 limits', () => {
  it('hands off, it holds its path for a minute', async () => {
    const f = await flyAt(700, () => ({}));
    const h0 = f.kinematics().position.y;
    f.step(60);
    expect(Math.abs(f.kinematics().position.y - h0)).toBeLessThan(40);
    expect(Math.abs(f.state().outputs.betaRad)).toBeLessThan(0.5 * DEG);
  }, 30_000);

  it.each([
    [400, 1, [2, 3]],
    [600, 1, [4.5, 6.5]],
    [900, 1, [7.5, 9.7]],
    [1150, 1, [6, 7.8]],
    [800, -1, [0.9, 1.6]],
  ] as const)(
    'full stick at %d km/h (%d): inside its limits and in one piece',
    async (kmh, stick, [least, most]) => {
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
      expect(high).toBeGreaterThan(least);
      expect(high).toBeLessThan(most);
      expect(low).toBeGreaterThan(-3);
      expect(alpha).toBeLessThan(27 * DEG);
    },
    30_000,
  );

  it('rolls right on full stick, with the tailplane helping, and stops when it is let go', async () => {
    const f = await flyAt(800, (t) => ({ axes: { roll: t > 1 && t < 2.5 ? 1 : 0 } }));
    f.step(1.2);
    const at = (node: string) => f.state().outputs.deflectionsRad[node] ?? 0;
    expect(at('Aileron_R')).toBeLessThan(at('Aileron_L'));
    expect(at('Stab_H_R')).toBeLessThan(at('Stab_H_L') - 2 * DEG);
    f.step(1.2);
    const rate = () => {
      const k = f.kinematics();
      return -worldToBody(k.rotation, k.angularVelocity).z;
    };
    expect(rate()).toBeGreaterThan(130 * DEG);
    expect(rate()).toBeLessThan(190 * DEG);
    f.step(1.6);
    expect(Math.abs(rate())).toBeLessThan(6 * DEG);
  }, 30_000);

  it('leading-edge flaps: out above 9°, in below 7°; ailerons 5° up at rest', async () => {
    const f = await flyAt(700, (t) => ({ axes: { pitch: t > 1 && t < 3 ? 1 : 0 } }));
    const at = (node: string) => (f.state().outputs.deflectionsRad[node] ?? 0) / DEG;
    f.step(1);
    expect(at('LEF_Inner_L')).toBe(0);
    expect(at('Aileron_L')).toBeCloseTo(-5, 0);
    f.step(2);
    expect(at('LEF_Inner_L')).toBeCloseTo(20, 6);
    f.step(5);
    expect(at('LEF_Outer_R')).toBeCloseTo(0, 6);
  }, 30_000);

  it('the airbrakes slow it down', async () => {
    const press = await flyAt(700, (t) => ({
      pressed: Math.round(t * 60) === 60 ? ['airbrake'] : [],
    }));
    const none = await flyAt(700, () => ({}));
    press.step(8);
    none.step(8);
    expect(press.state().outputs.tasMs).toBeLessThan(none.state().outputs.tasMs - 5);
    expect(press.state().damage.broken).toEqual([]);
  }, 30_000);
});

describe('mig29 take-off', () => {
  it.each([
    ['dry', 600, [500, 720]],
    ['afterburner', 265, [220, 380]],
  ] as const)(
    'with full %s power it lifts off at 250 to 285 km/h; the textbook has %d m',
    async (power, _book, [least, most]) => {
      let alphaDeg = 0;
      const f = await createHeadlessFlight('mig29', 'ground', (t) => ({
        pressed: t === 0 ? ['magnetos'] : Math.round(t * 60) === 1200 ? ['flapsDown'] : [],
        down: t > 0.5 && t < 1 ? ['engineStart'] : t > 36 && t < 36.2 ? ['brakes'] : [],
        axes: {
          throttle: (t > 36 && t < 39) || (power === 'afterburner' && t > 39.1) ? 1 : 0,
          // the nose raised to the 12° of the textbook
          pitch: t > 41 ? Math.max(-1, Math.min(1, (12 - alphaDeg) * 0.12 + 0.2)) : 0,
        },
      }));
      f.step(36);
      for (const id of ENGINES) {
        expect((f.state().subsystems[id] as TurbofanState).mode).toBe('running');
      }
      expect(f.state().outputs.tasMs).toBeLessThan(0.5);
      const z0 = f.kinematics().position.z;
      for (let i = 0; i < 1000 && f.state().status.mode !== 'flying'; i++) {
        f.step(1 / 30);
        alphaDeg = f.state().outputs.alphaRad / DEG;
      }
      const roll = z0 - f.kinematics().position.z;
      expect(roll).toBeGreaterThan(least);
      expect(roll).toBeLessThan(most);
      const v = f.state().outputs.tasMs * KMH;
      expect(v).toBeGreaterThan(250);
      expect(v).toBeLessThan(285);
      f.step(5);
      expect(f.state().damage.broken).toEqual([]);
      expect(f.state().status.mode).toBe('flying');
    },
    60_000,
  );
});

/** Flaps and gear down, in the trim of the approach, the wheels just touching, sinking. */
function approach(kmh: number, sinkMs: number, massKg: number) {
  return (airframe: Airframe): StartSpec => {
    const trim = solveLevelFlight(airframe, {
      altitudeM: 0,
      massKg,
      speedMs: kmh / KMH,
      config: { flapsRad: 25 * DEG, gearDown: true },
    });
    const { kinematics: k, state } = stateFromTrim(airframe, trim, 0);
    const lowest = Math.min(...airframe.legs.map((l) => bodyToWorld(k.rotation, l.contact).y));
    const fuelUsedKg = (airframe.massKg - massKg) / 2;
    const subsystems: Record<string, unknown> = {
      ...state.subsystems,
      gear: GEAR_DOWN,
      linkage_flap: { deflectionsRad: { Flap_L: 25 * DEG, Flap_R: 25 * DEG } },
    };
    for (const id of ENGINES) {
      subsystems[id] = { ...(state.subsystems[id] as TurbofanState), fuelUsedKg };
    }
    return {
      ...touchdown(sinkMs)(airframe),
      kinematics: {
        ...k,
        position: { x: 0, y: 0.02 - lowest, z: 0 },
        velocity: { ...k.velocity, y: -sinkMs },
      },
      state: {
        ...state,
        cockpit: { ...state.cockpit, gearLever: 'down', flapNotch: 1 },
        subsystems,
      },
    };
  };
}

/** Touchdown, the nose let down over 4 s, parachute `chuteS` after it, brakes from 5 s. */
async function land(o: { kmh?: number; sinkMs?: number; massKg?: number; chuteS?: number }) {
  let alphaDeg = 9;
  const f = await createHeadlessFlight(
    'mig29',
    approach(o.kmh ?? 270, o.sinkMs ?? 1, o.massKg ?? 12_900),
    (t) => ({
      axes: {
        throttle: -1,
        pitch:
          t < 9 ? Math.max(-0.6, Math.min(0.6, 0.08 * (9 * Math.max(0, 1 - t / 4) - alphaDeg))) : 0,
      },
      pressed:
        o.chuteS !== undefined && Math.round(t * 60) === Math.round(o.chuteS * 60)
          ? ['brakeChute']
          : [],
      down: t > 5 ? ['brakes'] : [],
    }),
  );
  for (let i = 0; i < 60 * 60 && (i < 60 || f.state().outputs.tasMs > 1); i++) {
    f.step(1 / 60);
    alphaDeg = f.state().outputs.alphaRad / DEG;
  }
  return {
    rollM: -f.kinematics().position.z,
    broken: f.state().damage.broken,
    chute: f.state().subsystems.brake_chute as BrakeChuteState,
  };
}

describe('mig29 landing', () => {
  it('with the parachute it stops in about the textbook 750 m, without it far later', async () => {
    const chute = await land({ chuteS: 1 });
    const none = await land({});
    expect(chute.broken).toEqual([]);
    expect(none.broken).toEqual([]);
    expect(chute.chute.mode).toBe('open');
    expect(Math.abs(chute.rollM / 750 - 1)).toBeLessThan(0.1);
    // the wheel brakes of the model hold more than the 1470 m of the textbook ask of them
    expect(none.rollM).toBeGreaterThan(1.35 * chute.rollM);
    expect(none.rollM).toBeLessThan(1470);
  }, 60_000);

  it('opened at 350 km/h, the parachute’s pull parts its weak link', async () => {
    const f = await createHeadlessFlight('mig29', approach(350, 1, 12_900), (t) => ({
      axes: { throttle: -1 },
      pressed: Math.round(t * 60) === 6 ? ['brakeChute'] : [],
    }));
    f.step(2.5);
    expect((f.state().subsystems.brake_chute as BrakeChuteState).mode).toBe('gone');
  }, 30_000);

  it('takes 3 m/s at landing mass; 5 m/s breaks the undercarriage', async () => {
    expect((await land({ sinkMs: 3 })).broken).toEqual([]);
    expect((await land({ sinkMs: 5 })).broken).toEqual(expect.arrayContaining(['Leg_0', 'Leg_1']));
  }, 60_000);
});
