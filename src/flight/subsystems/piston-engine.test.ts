import { describe, expect, it } from 'vitest';
import { type AircraftFlightData, type PistonEngineData, pistonData } from '../aircraft-data.js';
import type { Airframe } from '../airframe.js';
import { loadAirframe } from '../airframes.test-helpers.js';
import { isa } from '../atmosphere.js';
import { type CockpitControls, initialCockpit } from '../cockpit.js';
import {
  blowerGearAt,
  createPistonEngine,
  type PistonEngineState,
  rotorMomentumBody,
} from './piston-engine.js';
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

  it('b25 constant-speed: lever right forward, 80 m/s, full throttle → rated rpm within 2 %', async () => {
    const b25 = await loadAirframe('b25');
    const { rpmRated } = pistonData(b25.data.engines[0] as PistonEngineData);
    const e = engineOf(b25);
    const c = { ...initialCockpit(b25, 'air'), throttle: [1, 1], rpmLever: [1, 1] };
    const running: PistonEngineState = { ...e.init(b25), mode: 'running', shaftRadS: 120 };
    const s = run(e, running, context(c, 80), 10);
    expect(Math.abs(s.shaftRadS * RPM - rpmRated) / rpmRated).toBeLessThan(0.02);
  });

  it('pzl_los two-position: the blades go to the setting of the lever at 5°/s and stay there', () => {
    const e = engineOf(LOS);
    const prop = pistonData(LOS.data.engines[0] as PistonEngineData).prop;
    if (prop.pitch !== 'two_position') {
      throw new Error(prop.pitch);
    }
    const air = { ...initialCockpit(LOS, 'air'), throttle: [1, 1] };
    const coarse = run(
      e,
      { ...e.init(LOS), mode: 'running', shaftRadS: 110 },
      context(air, 80),
      10,
    );
    expect(coarse.pitchM).toBe(prop.coarsePitchM);
    const toFine = context({ ...air, rpmLever: [1, 1] }, 80);
    const turning = run(e, coarse, toFine, 0.5);
    expect(turning.pitchM).toBeLessThan(prop.coarsePitchM);
    expect(turning.pitchM).toBeGreaterThan(prop.pitchM);
    const fine = run(e, turning, toFine, 10);
    expect(fine.pitchM).toBe(prop.pitchM);
    // no governor: the fine blades let the engine race
    expect(fine.shaftRadS).toBeGreaterThan(1.2 * coarse.shaftRadS);
    // pushed less than half way the lever leaves the blades in coarse
    expect(run(e, coarse, context({ ...air, rpmLever: [0.4, 0.4] }, 80), 5).pitchM).toBe(
      prop.coarsePitchM,
    );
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

describe('two-speed blower, fuel and feathering (b25)', async () => {
  const B25 = await loadAirframe('b25');
  const data = pistonData(B25.data.engines[0] as PistonEngineData);
  const e = engineOf(B25);
  const cruise = { ...initialCockpit(B25, 'air'), throttle: [1, 1], rpmLever: [1, 1] };
  const running: PistonEngineState = { ...e.init(B25), mode: 'running', shaftRadS: 150 };

  it('uses the low gear near the ground and the high one above some 10,000 ft', () => {
    expect(blowerGearAt(data, isa(0).densityKgM3)).toBe(0);
    expect(blowerGearAt(data, isa(2000).densityKgM3)).toBe(0);
    expect(blowerGearAt(data, isa(4200).densityKgM3)).toBe(1);
    expect(blowerGearAt(pistonData(LOS.data.engines[0] as PistonEngineData), 1)).toBe(0);
  });

  it('burns fuel by the power it gives and stops when the tank is empty', () => {
    const hour = run(e, running, context(cruise, 90), 10).fuelUsedKg ?? 0;
    // take-off power: 1,268 kW at 0.45 kg/kWh
    expect(hour * 360).toBeGreaterThan(400);
    expect(hour * 360).toBeLessThan(650);
    const dry = { ...running, fuelUsedKg: data.fuel?.kg ?? 0 };
    const s = run(e, dry, context(cruise, 90), 1);
    expect(s.mode).toBe('off');
    expect(s.fuelUsedKg).toBe(data.fuel?.kg);
    expect(
      run(engineOf(D7), { ...engineOf(D7).init(D7), mode: 'running' }, context(cruise, 90), 1)
        .fuelUsedKg,
    ).toBeUndefined();
  });

  it('feathered it stops turning and hardly drags; windmilling it drags far more', () => {
    const cut = { ...cruise, magnetos: [false, false] };
    const windmill = run(e, running, context(cut, 80), 20);
    const feathered = run(e, running, context({ ...cut, feathered: [true, false] }, 80), 20);
    expect(feathered.pitchM).toBe(260);
    expect(feathered.shaftRadS * RPM).toBeLessThan(60);
    expect(windmill.shaftRadS * RPM).toBeGreaterThan(300);
    expect(windmill.thrustN).toBeLessThan(5 * feathered.thrustN);
    expect(feathered.thrustN).toBeGreaterThan(-700);
    // let out of feather the blades go back into the governor's range and it windmills again
    const out = run(e, feathered, context({ ...cut, feathered: [false, false] }, 80), 25);
    expect(out.pitchM).toBeLessThanOrEqual(12);
    expect(out.shaftRadS * RPM).toBeGreaterThan(300);
  });
});
