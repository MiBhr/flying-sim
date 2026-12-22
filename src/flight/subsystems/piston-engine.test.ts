import { describe, expect, it } from 'vitest';
import { type AircraftFlightData, type PistonEngineData, pistonData } from '../aircraft-data.js';
import type { Airframe } from '../airframe.js';
import { loadAirframe } from '../airframes.test-helpers.js';
import { isa } from '../atmosphere.js';
import { type CockpitControls, initialCockpit } from '../cockpit.js';
import { createPistonEngine, type PistonEngineState, rotorMomentumBody } from './piston-engine.js';
import type { Subsystem, SubsystemContext } from './subsystem.js';

const D7 = await loadAirframe('fokker_d7');
const LOS = await loadAirframe('pzl_los');
const DT = 1 / 60;
const RPM = 60 / (2 * Math.PI);

function context(cockpit: CockpitControls, speedMs: number, altitudeM = 0): SubsystemContext {
  return {
    cockpit,
    kinematics: {
      velocityBody: { x: 0, y: 0, z: -speedMs },
      omegaBody: { x: 0, y: 0, z: 0 },
      altitudeM,
    },
    air: isa(altitudeM),
    airspeedMs: speedMs,
    outputs: {},
  };
}

function run(
  engine: Subsystem<PistonEngineState>,
  state: PistonEngineState,
  ctx: SubsystemContext,
  seconds: number,
): PistonEngineState {
  let s = state;
  for (let i = 0; i < Math.round(seconds / DT); i++) {
    s = engine.update(s, ctx, DT);
  }
  return s;
}

const engineOf = (a: Airframe, i = 0) => createPistonEngine(a, i);

function withEngine(change: Partial<PistonEngineData>) {
  return (d: AircraftFlightData): AircraftFlightData => ({
    ...d,
    engines: d.engines.map((e) => ({ ...pistonData(e), ...change })),
  });
}

describe('piston engine start', () => {
  const ground = initialCockpit(D7, 'ground');
  const crank = { ...ground, magnetos: [true], starter: [true] };

  it('off → cranking → running once rpm reaches the catch rpm', () => {
    const e = engineOf(D7);
    let s = e.init(D7);
    expect(s.mode).toBe('off');
    s = e.update(s, context(crank, 0), DT);
    expect(s.mode).toBe('cranking');
    s = run(e, s, context(crank, 0), 3);
    expect(s.mode).toBe('running');
    // released starter: keeps running
    s = run(e, s, context({ ...ground, magnetos: [true] }, 0), 2);
    expect(s.mode).toBe('running');
    expect(s.shaftRadS * RPM).toBeGreaterThan(300);
  });

  it('magnetos off: the starter does nothing', () => {
    const e = engineOf(D7);
    const s = e.update(e.init(D7), context({ ...ground, starter: [true] }, 0), DT);
    expect(s.mode).toBe('off');
  });

  it('not caught within the crank timeout → off', async () => {
    const weak = await loadAirframe(
      'fokker_d7',
      withEngine({ start: { catchRpm: 250, crankTimeoutS: 2, starterTorqueNm: 5 } }),
    );
    const e = engineOf(weak);
    const s = run(e, e.init(weak), context(crank, 0), 2.5);
    expect(s.mode).toBe('off');
  });

  it('cranking from 0 rad/s: finite, the shaft speeds up in the first step (Review Focus 4)', () => {
    const e = engineOf(D7);
    const s0: PistonEngineState = { ...e.init(D7), mode: 'cranking' };
    const s1 = e.update(s0, context(crank, 0), DT);
    expect(Number.isFinite(s1.shaftRadS)).toBe(true);
    expect(s1.shaftRadS).toBeGreaterThan(0);
    for (const l of e.loads?.(s1, context(crank, 0)) ?? []) {
      expect(Number.isFinite(l.force.x + l.force.y + l.force.z)).toBe(true);
    }
  });
});

describe('piston engine running', () => {
  it('fokker_d7 full throttle, static, sea level: rpm settles, thrust in [0.6, 1.0] of ideal', () => {
    const e = engineOf(D7);
    const c = { ...initialCockpit(D7, 'air'), throttle: [1] };
    const ctx = context(c, 0);
    const running: PistonEngineState = { ...e.init(D7), mode: 'running', shaftRadS: 100 };
    const s = run(e, running, ctx, 10);
    const next = e.update(s, ctx, DT);
    expect(Math.abs((next.shaftRadS - s.shaftRadS) / DT)).toBeLessThan(0.1);
    const thrust = e.outputs?.(s)['thrustN:1'] ?? Number.NaN;
    const engine = D7.data.engines[0];
    const power = engine === undefined ? 0 : pistonData(engine).powerKw;
    const area = (Math.PI * 2.78 ** 2) / 4;
    const ideal = Math.cbrt(2 * 1.225 * area * (power * 1000) ** 2);
    expect(thrust / ideal).toBeGreaterThanOrEqual(0.6);
    expect(thrust / ideal).toBeLessThanOrEqual(1.0);
  });

  it('magnetos off at 50 m/s: off, windmilling, finite', () => {
    const e = engineOf(D7);
    const c = { ...initialCockpit(D7, 'air'), magnetos: [false] };
    const running: PistonEngineState = { ...e.init(D7), mode: 'running', shaftRadS: 140 };
    const s = run(e, running, context(c, 50, 1000), 20);
    expect(s.mode).toBe('off');
    expect(s.shaftRadS).toBeGreaterThan(0);
    expect(Number.isFinite(s.shaftAngleRad)).toBe(true);
  });

  it('pzl_los constant-speed: lever at 2250 rpm, 80 m/s, full throttle → within 2 %', () => {
    const e = engineOf(LOS);
    const c = { ...initialCockpit(LOS, 'air'), throttle: [1, 1], rpmLever: [1, 1] };
    const running: PistonEngineState = { ...e.init(LOS), mode: 'running', shaftRadS: 200 };
    const s = run(e, running, context(c, 80), 10);
    expect(Math.abs(s.shaftRadS * RPM - 2250) / 2250).toBeLessThan(0.02);
  });

  it('a rotary engine adds its inertia to the rotor angular momentum', async () => {
    const rotary = await loadAirframe(
      'fokker_d7',
      withEngine({ rotary: true, engineInertiaKgM2: 12 }),
    );
    const s: PistonEngineState = { ...engineOf(D7).init(D7), mode: 'running', shaftRadS: 120 };
    const plain = rotorMomentumBody(D7, 0, s);
    const turning = rotorMomentumBody(rotary, 0, s);
    expect(Math.hypot(turning.x, turning.y, turning.z)).toBeGreaterThan(
      Math.hypot(plain.x, plain.y, plain.z),
    );
  });
});

describe('P-factor (asymmetric disc loading)', () => {
  const running = { ...initialCockpit(D7, 'air'), throttle: [1], magnetos: [true] };
  const e = engineOf(D7);
  const nominal = { ...e.init(D7), mode: 'running' as const, shaftRadS: 1400 / RPM };

  function yawTorque(velocityBody: { x: number; y: number; z: number }): {
    yaw: number;
    thrust: number;
  } {
    const ctx = {
      ...context(running, 30),
      kinematics: { velocityBody, omegaBody: { x: 0, y: 0, z: 0 }, altitudeM: 0 },
    };
    const [load] = e.loads?.(nominal, ctx) ?? [];
    if (load === undefined) {
      throw new Error('no load');
    }
    const t = load.torque ?? { x: 0, y: 0, z: 0 };
    const p = load.point;
    // torque about the CG: point × force + pure torque
    const yaw = p.z * load.force.x - p.x * load.force.z + t.y;
    return { yaw, thrust: -load.force.z };
  }

  it('fokker_d7 (right-hand propeller), nose up into the airflow: the descending right blade yaws the nose left', () => {
    const level = yawTorque({ x: 0, y: 0, z: -30 });
    const noseUp = yawTorque({ x: 0, y: -5, z: -30 });
    const shaft = 1400 / RPM;
    // thrust centre moved right by the crossflow over the shaft speed: 5 / 146.6 ≈ 3.4 cm
    expect(noseUp.yaw - level.yaw).toBeGreaterThan(0);
    expect(noseUp.yaw - level.yaw).toBeCloseTo((noseUp.thrust * 5) / shaft, -1);
  });

  it('no crossflow: no P-factor yaw', () => {
    const a = yawTorque({ x: 0, y: 0, z: -30 });
    expect(Math.abs(a.yaw)).toBeLessThan(1);
  });
});
