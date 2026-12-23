// The pzl_los as a whole: its published performance (the manual as quoted by infolotnicze.pl,
// samolotypolskie.pl after Glass and Morgała) and how it flies on two engines, on one, and on the
// ground.

import { quatFromAxisAngle, quatRotateVec3 } from '@usf/core';
import { describe, expect, it } from 'vitest';
import { FLIGHT_DATA, NOMINAL_POWER_KW } from '../aircraft/pzl_los/flight.js';
import type { AircraftFlightData, PublishedFigure } from './aircraft-data.js';
import { loadAirframe } from './airframes.test-helpers.js';
import { flatGround } from './ground.js';
import {
  createHeadlessFlight,
  type FakeInput,
  type HeadlessFlight,
} from './harness.test-helpers.js';
import type { PistonEngineState } from './subsystems/piston-engine.js';
import { airStart, groundStart } from './system.js';
import {
  maxLevelSpeed,
  solveClimb,
  solveLevelFlight,
  stallSpeed,
  stateFromTrim,
  type TrimResult,
} from './trim.js';

const LOS = await loadAirframe('pzl_los');
const DEG = Math.PI / 180;
const NORMAL_KG = 8865;
const CLEAN = { flapsRad: 0, gearDown: false };

function figure<K extends PublishedFigure['kind']>(kind: K): PublishedFigure & { kind: K } {
  const f = FLIGHT_DATA.published.find((p) => p.kind === kind);
  if (f === undefined) {
    throw new Error(kind);
  }
  return f as PublishedFigure & { kind: K };
}

const shaftKw = (trim: TrimResult, altitudeM: number): number => {
  const { state } = stateFromTrim(LOS, trim, altitudeM);
  const e = state.subsystems.engine_1 as PistonEngineState;
  return (e.propTorqueNm * e.shaftRadS) / 1000;
};
const crankRpm = (trim: TrimResult): number => 2 * (trim.rpm[0] ?? 0);

const bestClimb = (altitudeM: number, massKg: number, throttle = 1): number =>
  Math.max(
    ...[180, 205, 230, 255].map((kmh) => {
      const c = solveClimb(LOS, { altitudeM, massKg, speedMs: kmh / 3.6, throttle });
      return c.converged ? c.rocMs : Number.NEGATIVE_INFINITY;
    }),
  );

describe('pzl_los performance', () => {
  it('flies 412 km/h at 2,625 m (±2 %) on about nominal power', () => {
    const p = figure('vmax');
    const top = maxLevelSpeed(LOS, p.altitudeM, p.massKg) * 3.6;
    expect(Math.abs(top / p.kmh - 1)).toBeLessThan(0.02);
    const trim = solveLevelFlight(LOS, {
      altitudeM: p.altitudeM,
      massKg: p.massKg,
      speedMs: (top - 1) / 3.6,
      config: CLEAN,
    });
    expect(Math.abs(shaftKw(trim, p.altitudeM) / NOMINAL_POWER_KW - 1)).toBeLessThan(0.06);
    expect(crankRpm(trim)).toBeGreaterThan(2200);
    expect(crankRpm(trim)).toBeLessThan(2600);
  }, 60_000);

  it('climbs 4.7 m/s at sea level within 20 % on climbing power', () => {
    // nominal power near the ground, some 500 to 550 kW: a one-speed blower gives a tenth less
    // there than at its rated height, and the throttle is not opened further (assumed)
    const p = figure('climb_rate');
    expect(Math.abs(bestClimb(0, p.massKg, 0.8) / p.ms - 1)).toBeLessThan(0.2);
    expect(bestClimb(0, p.massKg)).toBeGreaterThan(p.ms);
  }, 60_000);

  it('still climbs at the published ceilings, and tops out within 25 % above them', () => {
    const p = figure('ceiling');
    expect(bestClimb(p.altitudeM, p.massKg)).toBeGreaterThan(0.5);
    expect(bestClimb(1.25 * p.altitudeM, p.massKg)).toBeLessThan(0.5);
    // 9,250 m with the 2,200 kg of bombs gone
    expect(bestClimb(9250, p.massKg - 2200)).toBeGreaterThan(0);
  }, 60_000);

  it('least speed 122.5 km/h with slats and full flaps (±4 %); each flap setting lowers it', () => {
    const p = figure('stall');
    const vs = [0, 25, 45, 60].map((f) => stallSpeed(LOS, p.massKg, f * DEG) * 3.6);
    expect(Math.abs((vs[3] ?? 0) / p.kmh - 1)).toBeLessThan(0.04);
    expect([...vs].sort((a, b) => b - a)).toEqual(vs);
  }, 60_000);

  it('the slats lower the stalling speed by the lift they add', async () => {
    const without = await loadAirframe('pzl_los', (d) => ({
      ...d,
      slats: { ...(d.slats as NonNullable<typeof d.slats>), clMaxIncrement: 0 },
    }));
    const gain = stallSpeed(without, NORMAL_KG, 0) * 3.6 - stallSpeed(LOS, NORMAL_KG, 0) * 3.6;
    expect(gain).toBeGreaterThan(5);
    expect(gain).toBeLessThan(35);
  }, 60_000);

  it('range at 330 km/h on the 945 kg of its tanks: 1,500 km within 15 %', () => {
    const trim = solveLevelFlight(LOS, {
      altitudeM: 2600,
      massKg: NORMAL_KG - 945 / 2,
      speedMs: 330 / 3.6,
      config: CLEAN,
    });
    const kgPerHour = 2 * shaftKw(trim, 2600) * 0.3;
    expect(Math.abs(((945 / kgPerHour) * 330) / 1500 - 1)).toBeLessThan(0.15);
  }, 60_000);

  it('flies hands off at about 275 km/h with the trim wheel at zero', () => {
    const trim = solveLevelFlight(LOS, {
      altitudeM: 500,
      massKg: NORMAL_KG,
      speedMs: 275 / 3.6,
      config: CLEAN,
    });
    expect(trim.converged).toBe(true);
    expect(Math.abs(trim.trimSetting)).toBeLessThan(0.05);
  }, 60_000);
});

const clampAxis = (v: number) => Math.min(1, Math.max(-1, v));

function attitude(f: HeadlessFlight) {
  const { rotation } = f.kinematics();
  const nose = quatRotateVec3(rotation, { x: 0, y: 0, z: -1 });
  const right = quatRotateVec3(rotation, { x: 1, y: 0, z: 0 });
  return {
    headingDeg: Math.atan2(nose.x, -nose.z) / DEG,
    pitchDeg: Math.asin(nose.y) / DEG,
    bankDeg: Math.asin(-right.y) / DEG,
  };
}

const kmh = (f: HeadlessFlight) => f.state().outputs.iasMs * 3.6;

/** Flight with a pilot who sees the aircraft; `fly` is called with it from the second step on. */
async function piloted(
  start: Parameters<typeof createHeadlessFlight>[1],
  fly: (f: HeadlessFlight, t: number) => FakeInput,
  change?: (d: AircraftFlightData) => AircraftFlightData,
): Promise<HeadlessFlight> {
  let f: HeadlessFlight | undefined;
  f = await createHeadlessFlight(
    'pzl_los',
    start,
    (t) => (f === undefined ? {} : fly(f, t)),
    change,
  );
  return f;
}

/** Pedals and wheel that hold the heading and the wings level. */
const straight = (f: HeadlessFlight, headingDeg = 0) => {
  const a = attitude(f);
  const w = f.kinematics().angularVelocity;
  return {
    yaw: clampAxis(-0.12 * (a.headingDeg - headingDeg) + 3 * w.y),
    roll: clampAxis(-0.05 * a.bankDeg),
  };
};

const at800 = (a: typeof LOS) => airStart(a, flatGround(0), 0, 800);

describe('pzl_los in flight', () => {
  it('holds its cruise hands off for a minute', async () => {
    const f = await piloted(at800, () => ({}));
    f.step(60);
    expect(Math.abs(f.kinematics().position.y - 800)).toBeLessThan(30);
    expect(Math.abs(attitude(f).bankDeg)).toBeLessThan(5);
    expect(Math.abs(attitude(f).headingDeg)).toBeLessThan(5);
    expect(f.state().outputs.gearExtension).toBe(0);
    // published consumption: 945 kg for the 1,500 km range, 0.63 kg/km
    const burnt = [1, 2].reduce(
      (sum, n) =>
        sum + ((f.state().subsystems[`engine_${n}`] as PistonEngineState).fuelUsedKg ?? 0),
      0,
    );
    const km = (f.state().outputs.tasMs * 60) / 1000;
    expect(burnt / km).toBeGreaterThan(0.5);
    expect(burnt / km).toBeLessThan(0.8);
    expect(f.state().status.mode).toBe('flying');
  }, 60_000);

  it('has a propeller of two settings: fine turns the engines far over their limit at cruise', async () => {
    const f = await piloted(at800, (_f, t) => ({ axes: { rpm: t > 1 && t < 4 ? 1 : 0 } }));
    f.step(1);
    const coarse = 2 * (f.state().outputs.rpm[0] ?? 0);
    f.step(8);
    expect(f.state().cockpit.rpmLever).toEqual([1, 1]);
    const e = f.state().subsystems.engine_1 as PistonEngineState;
    expect(e.pitchM).toBe(4);
    expect(2 * (f.state().outputs.rpm[0] ?? 0)).toBeGreaterThan(1.25 * coarse);
  }, 60_000);

  /** One engine cut at 1 s, the other at full power, the speed held by the pitch. */
  const onOneEngine = (dead: 0 | 1, speedKmh: number) =>
    piloted(at800, (f, t) => {
      if (t > 1 && f.state().cockpit.magnetos[dead] === true) {
        f.mutateState((s) => ({
          ...s,
          cockpit: { ...s.cockpit, magnetos: s.cockpit.magnetos.map((m, i) => m && i !== dead) },
        }));
      }
      const pitchDeg = Math.min(20, Math.max(-12, 4 + 0.4 * (kmh(f) - speedKmh)));
      return {
        axes: {
          throttle: t < 4 ? 1 : 0,
          ...straight(f),
          pitch: clampAxis(0.06 * (pitchDeg - attitude(f).pitchDeg)),
        },
      };
    });

  it('swings towards a dead engine when nothing is done', async () => {
    const f = await piloted(at800, (g, t) => {
      if (t > 1) {
        g.mutateState((s) => ({ ...s, cockpit: { ...s.cockpit, magnetos: [false, true] } }));
      }
      return { axes: { throttle: t < 3 ? 1 : 0 } };
    });
    f.step(4);
    const early = attitude(f).headingDeg;
    f.step(5);
    expect(early).toBeLessThan(-1);
    expect(attitude(f).headingDeg).toBeLessThan(early - 1);
  }, 60_000);

  it('holds its heading on either engine at 220 km/h; the left one is the critical one', async () => {
    const pedals: number[] = [];
    for (const dead of [0, 1] as const) {
      const f = await onOneEngine(dead, 220);
      f.step(40);
      expect(Math.abs(attitude(f).headingDeg), `engine ${dead + 1}`).toBeLessThan(8);
      expect(Math.abs(kmh(f) - 220), `engine ${dead + 1}`).toBeLessThan(15);
      pedals.push(Math.abs(f.state().cockpit.pedals));
    }
    expect(pedals[0]).toBeGreaterThan(pedals[1] ?? 1);
    expect(pedals[0]).toBeLessThan(0.95);
  }, 60_000);

  it('runs out of rudder on one engine when it is slow', async () => {
    const f = await onOneEngine(0, 150);
    f.step(45);
    expect(Math.abs(f.state().cockpit.pedals)).toBeGreaterThan(0.95);
  }, 60_000);
});

describe('pzl_los on the ground', () => {
  const started = (t: number): FakeInput => ({
    pressed: t === 0 ? ['magnetos'] : [],
    down: (t > 0.5 && t < 8 ? ['engineStart'] : []).concat(t > 13 && t < 13.1 ? ['brakes'] : []),
  });

  it('stands on both wheels and its sprung tail skid, nothing else', async () => {
    const f = await piloted('ground', () => ({}));
    f.step(5);
    expect(f.state().status.mode).toBe('on_ground');
    expect(f.state().outputs.tasMs).toBeLessThan(0.2);
    expect(f.state().outputs.gearCompressionM.every((c) => c > 0.02)).toBe(true);
    const hull = f.state().outputs.loads.find((l) => l.id === 'hull');
    expect(Math.abs(hull?.forceBodyN.y ?? 0)).toBeLessThan(100);
    expect(attitude(f).pitchDeg).toBeGreaterThan(12);
    expect(attitude(f).pitchDeg).toBeLessThan(15);
    expect(f.state().damage.broken).toEqual([]);
  }, 60_000);

  it('takes off with flaps 25° after 300 to 820 m, tail up, held straight by the rudders', async () => {
    const f = await piloted('ground', (g, t) => {
      const v = kmh(g);
      const pitchDeg = v < 135 ? 2 : 9;
      return {
        ...started(t),
        pressed: [...(started(t).pressed ?? []), ...(t > 1.99 && t < 2.01 ? ['flapsDown'] : [])],
        axes: {
          throttle: t > 8 && t < 13 ? 0.5 : 0,
          ...straight(g),
          pitch: v < 60 ? 0 : clampAxis(0.15 * (pitchDeg - attitude(g).pitchDeg)),
        },
      };
    });
    f.step(13);
    expect(f.kinematics().position.z).toBeGreaterThan(-5);
    // the propellers in fine pitch let the engines reach their take-off speed
    const z0 = f.kinematics().position.z;
    let rollM: number | undefined;
    for (let i = 0; i < 600 && rollM === undefined; i++) {
      f.step(0.1);
      if (f.state().status.mode === 'flying') {
        rollM = z0 - f.kinematics().position.z;
      }
    }
    expect(2 * (f.state().outputs.rpm[0] ?? 0)).toBeGreaterThan(2400);
    expect(2 * (f.state().outputs.rpm[0] ?? 0)).toBeLessThan(2750);
    expect(rollM).toBeGreaterThan(300);
    expect(rollM).toBeLessThan(figure('takeoff_roll').m);
    expect(Math.abs(f.kinematics().position.x)).toBeLessThan(25);
    f.step(6);
    expect(f.state().status.mode).toBe('flying');
    expect(f.state().damage.broken).toEqual([]);
  }, 60_000);

  it('lands on three points at 130 km/h and stops within 550 m on its brakes', async () => {
    const f = await piloted(
      (a) => {
        const s = groundStart(a, flatGround(0));
        return {
          ...s,
          kinematics: {
            ...s.kinematics,
            position: { ...s.kinematics.position, y: s.kinematics.position.y + 0.35 },
            rotation: quatFromAxisAngle({ x: 1, y: 0, z: 0 }, 12 * DEG),
            velocity: { x: 0, y: -0.8, z: -130 / 3.6 },
          },
          state: {
            ...s.state,
            cockpit: { ...s.state.cockpit, flapNotch: 3, brakes: 0, parkingBrake: false },
          },
        };
      },
      (g, t) => ({
        axes: { yaw: straight(g).yaw, pitch: 0.8 },
        // in short presses, as far as the tail stays down
        down: t > 3 && attitude(g).pitchDeg > 11 ? ['brakes'] : [],
      }),
    );
    let stopped: number | undefined;
    for (let i = 0; i < 600 && stopped === undefined; i++) {
      f.step(0.1);
      if (f.state().outputs.tasMs < 0.5) {
        stopped = -f.kinematics().position.z;
      }
    }
    expect(stopped).toBeGreaterThan(150);
    expect(stopped).toBeLessThan(550);
    expect(attitude(f).pitchDeg).toBeGreaterThan(5);
    expect(f.state().damage.broken).toEqual([]);
  }, 60_000);
});
