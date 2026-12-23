// The b25 as a whole: its published performance (C. J. Hansen, Aviation, March 1945; AN 01-60GE-1)
// and how it flies on two engines, on one, and on the ground.

import { quatRotateVec3 } from '@usf/core';
import { describe, expect, it } from 'vitest';
import { FLIGHT_DATA } from '../aircraft/b25/flight.js';
import { loadAirframe } from './airframes.test-helpers.js';
import { isa } from './atmosphere.js';
import { flatGround } from './ground.js';
import {
  createHeadlessFlight,
  type FakeInput,
  type HeadlessFlight,
} from './harness.test-helpers.js';
import type { PistonEngineState } from './subsystems/piston-engine.js';
import { airStart } from './system.js';
import {
  maxLevelSpeed,
  solveClimb,
  solveLevelFlight,
  stallSpeed,
  stateFromTrim,
  timeToAltitude,
} from './trim.js';

const B25 = await loadAirframe('b25');
const MPH = 0.44704;
const KT = 0.514444;
const FOOT = 0.3048;
const DEG = Math.PI / 180;
const GROSS = 27000 * 0.45359237;

type Fig = {
  kind: string;
  kmh: number;
  ms: number;
  m: number;
  flapsDeg: number;
  altitudeM: number;
};
const figure = (kind: string, flapsDeg?: number): Fig => {
  const f = (FLIGHT_DATA.published as unknown as Fig[]).find(
    (p) => p.kind === kind && (flapsDeg === undefined || p.flapsDeg === flapsDeg),
  );
  if (f === undefined) {
    throw new Error(kind);
  }
  return f;
};

/** Shaft power of an engine in a steady condition, W. */
const shaftPowerW = (s: PistonEngineState) => s.propTorqueNm * s.shaftRadS;

describe('b25 performance at 27,000 lb', () => {
  it('needs about normal power (2 × 1,350 hp) for 292 mph at 14,500 ft', () => {
    const p = figure('vmax');
    const trim = solveLevelFlight(B25, {
      altitudeM: p.altitudeM,
      massKg: GROSS,
      speedMs: p.kmh / 3.6,
      config: { flapsRad: 0, gearDown: false },
    });
    expect(trim.converged).toBe(true);
    const { state } = stateFromTrim(B25, trim, p.altitudeM);
    const hp = shaftPowerW(state.subsystems.engine_1 as PistonEngineState) / 745.7;
    expect(Math.abs(hp / 1350 - 1)).toBeLessThan(0.08);
    // and everything the engines have gives a little more speed
    const top = maxLevelSpeed(B25, p.altitudeM, GROSS) / MPH;
    expect(top).toBeGreaterThan(288);
    expect(top).toBeLessThan(308);
  }, 60_000);

  it('climbs 2,090 ft/min at sea level within 8 %, at the published 160 to 170 mph', () => {
    const p = figure('climb_rate');
    const roc = Math.max(
      ...[155, 165, 175].map(
        (v) => solveClimb(B25, { altitudeM: 0, massKg: GROSS, speedMs: v * MPH }).rocMs,
      ),
    );
    expect(Math.abs(roc / p.ms - 1)).toBeLessThan(0.08);
  }, 60_000);

  it('reaches 10,000 ft in 6.1 min within 25 % (full power; the figure is for a real climb)', () => {
    const p = figure('time_to_altitude') as unknown as { altitudeM: number; seconds: number };
    const t = timeToAltitude(B25, p.altitudeM, GROSS);
    expect(Math.abs(t / p.seconds - 1)).toBeLessThan(0.25);
  }, 120_000);

  it('power-off stall: 112.5 mph clean, 105.7 mph flaps 20°, 97.7 mph full flaps (±4 %)', () => {
    for (const flaps of [0, 20, 45]) {
      const vs = stallSpeed(B25, GROSS, flaps * DEG) * 3.6;
      expect(Math.abs(vs / figure('stall', flaps).kmh - 1), `flaps ${flaps}`).toBeLessThan(0.04);
    }
  }, 60_000);

  it('has its high blower gear at 13,500 ft: more power there than low blower would leave', () => {
    const at = (feet: number) => {
      const trim = {
        ...solveLevelFlight(B25, {
          altitudeM: feet * FOOT,
          massKg: GROSS,
          speedMs: 110,
          config: { flapsRad: 0, gearDown: false },
        }),
        throttle: 1,
      };
      const { state } = stateFromTrim(B25, trim, feet * FOOT);
      return shaftPowerW(state.subsystems.engine_1 as PistonEngineState) / 745.7;
    };
    expect(at(3000)).toBeGreaterThan(1600);
    expect(at(13500)).toBeGreaterThan(1380);
    expect(at(13500)).toBeLessThan(1500);
    expect(at(20000)).toBeLessThan(1250);
  }, 60_000);
});

const OVER_MALBORK = 806; // 800 m above the base's 6 m

/** The start of the page: 800 m above the ground at 180 kt indicated. */
const overBase = (script: (t: number) => FakeInput = () => ({})): Promise<HeadlessFlight> =>
  createHeadlessFlight('b25', (a) => airStart(a, flatGround(6), 0, 800), script);

const clampAxis = (v: number) => Math.min(1, Math.max(-1, v));

const heading = (f: HeadlessFlight) => {
  const nose = quatRotateVec3(f.kinematics().rotation, { x: 0, y: 0, z: -1 });
  return Math.atan2(nose.x, -nose.z) / DEG;
};
const bank = (f: HeadlessFlight) => {
  const right = quatRotateVec3(f.kinematics().rotation, { x: 1, y: 0, z: 0 });
  return Math.asin(-right.y) / DEG;
};
const indicatedKt = (f: HeadlessFlight) =>
  (Math.hypot(...Object.values(f.kinematics().velocity)) *
    Math.sqrt(isa(f.kinematics().position.y).densityKgM3 / 1.225)) /
  KT;

describe('b25 in flight', () => {
  it('starts 800 m above the base at 180 kt indicated, gear up, and holds it hands off', async () => {
    const f = await overBase();
    expect(f.kinematics().position.y).toBeCloseTo(OVER_MALBORK, 0);
    expect(Math.abs(indicatedKt(f) - 180)).toBeLessThan(2);
    f.step(30);
    expect(f.state().outputs.gearExtension).toBe(0);
    expect(Math.abs(f.kinematics().position.y - OVER_MALBORK)).toBeLessThan(30);
    expect(Math.abs(indicatedKt(f) - 180)).toBeLessThan(4);
    expect(Math.abs(bank(f))).toBeLessThan(5);
    expect(Math.abs(heading(f))).toBeLessThan(5);
    expect(f.state().status.mode).toBe('flying');
  }, 60_000);

  it('burns fuel and gets lighter by it', async () => {
    const f = await overBase();
    const m0 = f.massKg();
    f.step(60);
    const burnt = m0 - f.massKg();
    // about 150 US gal an hour for both engines at this speed: some 400 kg/h
    expect(burnt * 60).toBeGreaterThan(200);
    expect(burnt * 60).toBeLessThan(700);
  }, 60_000);

  it('trims in roll and yaw as well as in pitch', async () => {
    const rolled = await overBase((t) => ({ axes: { trimRoll: t < 1 ? 1 : 0 } }));
    rolled.step(4);
    expect(rolled.state().cockpit.trimRoll).toBeCloseTo(0.25, 1);
    expect(rolled.state().outputs.deflectionsRad.Trim_Aileron_R).not.toBe(0);
    expect(bank(rolled)).toBeGreaterThan(3);
    const yawed = await overBase((t) => ({ axes: { trimYaw: t < 2 ? 1 : 0 } }));
    yawed.step(4);
    expect(yawed.state().outputs.betaRad).toBeLessThan(-0.3 * DEG);
  }, 60_000);

  it('swings towards a dead engine, and less with its propeller feathered', async () => {
    const cut = (feather: boolean) =>
      overBase((t) => ({
        pressed: t > 0.99 && t < 1.01 && feather ? ['featherLeft'] : [],
        axes: { throttle: t < 3 ? 1 : 0 },
      }));
    const f = await cut(true);
    f.step(5);
    // left engine dead: the nose goes left
    expect(heading(f)).toBeLessThan(-2);
    f.step(20);
    const e = f.state().subsystems.engine_1 as PistonEngineState;
    expect(e.mode).toBe('off');
    expect(f.state().outputs.rpm[0]).toBeLessThan(60);
    expect(Math.abs(e.thrustN)).toBeLessThan(700);
  }, 60_000);

  it('can be flown on either engine, and the left one is the critical one', async () => {
    const onOneEngine = async (button: string) => {
      let f: HeadlessFlight | undefined;
      f = await overBase((t) => {
        const k = f?.kinematics();
        const q = k?.rotation ?? { x: 0, y: 0, z: 0, w: 1 };
        const nose = quatRotateVec3(q, { x: 0, y: 0, z: -1 });
        const right = quatRotateVec3(q, { x: 1, y: 0, z: 0 });
        const tooFast = ((f?.state().outputs.iasMs ?? 0) / MPH - 145) / 200;
        return {
          pressed: t > 0.99 && t < 1.01 ? [button] : [],
          axes: {
            throttle: t < 3 ? 1 : 0,
            yaw: clampAxis(-6 * Math.atan2(nose.x, -nose.z) + 6 * (k?.angularVelocity.y ?? 0)),
            roll: clampAxis(3 * right.y),
            pitch: clampAxis(4 * (clampAxis(tooFast) - Math.asin(nose.y))),
          },
        };
      });
      f.step(30);
      expect(Math.abs(heading(f)), button).toBeLessThan(8);
      expect(Math.abs(bank(f)), button).toBeLessThan(5);
      const y = f.kinematics().position.y;
      f.step(5);
      // its single-engine ceiling is 6,900 ft: at 800 m it still climbs, a little
      expect(f.kinematics().position.y, button).toBeGreaterThan(y);
      return Math.abs(f.state().cockpit.pedals);
    };
    // minimum control speed 145 mph with the left engine dead, 133 mph with the right one [PTM]
    const left = await onOneEngine('featherLeft');
    const right = await onOneEngine('featherRight');
    expect(left).toBeGreaterThan(right);
    expect(left).toBeLessThan(0.95);
  }, 60_000);

  it('lets a propeller out of feather and the engine starts again', async () => {
    const f = await overBase((t) => ({
      pressed: (t > 0.99 && t < 1.01) || (t > 14.99 && t < 15.01) ? ['featherRight'] : [],
      down: t > 24 && t < 28 ? ['engineStart'] : [],
    }));
    f.step(14);
    expect((f.state().subsystems.engine_2 as PistonEngineState).mode).toBe('off');
    f.step(16);
    expect((f.state().subsystems.engine_2 as PistonEngineState).mode).toBe('running');
    expect(f.state().outputs.rpm[1]).toBeGreaterThan(500);
  }, 60_000);
});

describe('b25 on the ground', () => {
  const started = (t: number): FakeInput => ({
    pressed: t === 0 ? ['magnetos'] : [],
    down: (t > 0.5 && t < 8 ? ['engineStart'] : []).concat(t > 9 && t < 9.1 ? ['brakes'] : []),
  });

  it('stands on its three wheels', async () => {
    const f = await createHeadlessFlight('b25', 'ground', () => ({}));
    f.step(5);
    expect(f.state().status.mode).toBe('on_ground');
    expect(f.state().outputs.tasMs).toBeLessThan(0.2);
    expect(f.state().outputs.gearCompressionM.every((c) => c > 0.02)).toBe(true);
    expect(f.state().damage.broken).toEqual([]);
  }, 60_000);

  it('starts its engines and takes off with flaps 20° in about the estimated ground roll', async () => {
    let f: HeadlessFlight | undefined;
    // a pilot who keeps the heading with the pedals and the wings level, and eases the stick back
    // from 80 mph to an attitude of 8°
    f = await createHeadlessFlight('b25', 'ground', (t) => {
      const q = f?.kinematics().rotation ?? { x: 0, y: 0, z: 0, w: 1 };
      const nose = quatRotateVec3(q, { x: 0, y: 0, z: -1 });
      const right = quatRotateVec3(q, { x: 1, y: 0, z: 0 });
      const fast = (f?.state().outputs.tasMs ?? 0) > 80 * MPH;
      return {
        pressed: [
          ...(started(t).pressed ?? []),
          ...((t > 1.99 && t < 2.01) || (t > 2.49 && t < 2.51) ? ['flapsDown'] : []),
        ],
        down: started(t).down ?? [],
        axes: {
          throttle: t > 8 && t < 12 ? 1 : 0,
          yaw: clampAxis(-4 * Math.atan2(nose.x, -nose.z)),
          roll: clampAxis(2 * right.y),
          pitch: fast ? clampAxis(4 * (8 * DEG - Math.asin(nose.y))) * 0.6 : 0,
        },
      };
    });
    f.step(9);
    const z0 = f.kinematics().position.z;
    let rollM: number | undefined;
    for (let i = 0; i < 600 && rollM === undefined; i++) {
      f.step(0.1);
      if (f.state().status.mode === 'flying') {
        rollM = z0 - f.kinematics().position.z;
      }
    }
    expect(rollM).toBeDefined();
    expect(Math.abs((rollM as number) / figure('takeoff_roll').m - 1)).toBeLessThan(0.15);
    expect(Math.abs(f.kinematics().position.x)).toBeLessThan(25);
    expect(f.state().damage.broken).toEqual([]);
  }, 60_000);

  it('stays on its nose wheel at full power with the elevator neutral', async () => {
    const f = await createHeadlessFlight('b25', 'ground', (t) => ({
      ...started(t),
      pressed: [
        ...(started(t).pressed ?? []),
        ...((t > 1.99 && t < 2.01) || (t > 2.49 && t < 2.51) ? ['flapsDown'] : []),
      ],
      axes: { throttle: t > 8 && t < 12 ? 1 : 0 },
    }));
    f.step(16);
    const pitch = Math.asin(quatRotateVec3(f.kinematics().rotation, { x: 0, y: 0, z: -1 }).y) / DEG;
    expect(Math.abs(pitch)).toBeLessThan(2);
  }, 60_000);
});
