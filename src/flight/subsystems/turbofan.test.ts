import { describe, expect, it } from 'vitest';
import type { TurbofanData } from '../aircraft-data.js';
import { loadAirframe } from '../airframes.test-helpers.js';
import { isa } from '../atmosphere.js';
import { type CockpitControls, initialCockpit } from '../cockpit.js';
import type { SubsystemContext } from './subsystem.js';
import { createTurbofan, intakeRecovery, leverTargets, type TurbofanState } from './turbofan.js';

const JET = await loadAirframe('fa50');
const DATA = JET.data.engines[0] as TurbofanData;
const engine = createTurbofan(JET, 0);
const DT = 1 / 60;

function context(cockpit: CockpitControls, mach = 0, altitudeM = 0): SubsystemContext {
  const air = isa(altitudeM);
  const speedMs = mach * air.speedOfSoundMs;
  return {
    cockpit,
    kinematics: {
      velocityBody: { x: 0, y: 0, z: -speedMs },
      omegaBody: { x: 0, y: 0, z: 0 },
      altitudeM,
    },
    air,
    airspeedMs: speedMs,
    outputs: {},
  };
}

function run(state: TurbofanState, ctx: SubsystemContext, seconds: number): TurbofanState {
  let s = state;
  for (let i = 0; i < Math.round(seconds / DT); i++) {
    s = engine.update(s, ctx, DT);
  }
  return s;
}

const controls = (lever: number, master = true, starter = false): CockpitControls => ({
  ...initialCockpit(JET, 'ground'),
  throttle: [lever],
  magnetos: [master],
  starter: [starter],
});
const steady = (lever: number, mach = 0, altitudeM = 0) => {
  const ctx = context(controls(lever), mach, altitudeM);
  return engine.steady?.(engine.init(JET), ctx) as TurbofanState;
};

describe('turbofan', () => {
  it('sea level static: the published thrust, dry and with full afterburner', () => {
    expect(steady(DATA.militaryLever).thrustN).toBeCloseTo(53_070, 0);
    expect(steady(1).thrustN).toBeCloseTo(78_700, 0);
    expect(steady(0).thrustN).toBeLessThan(0.07 * 53_070);
  });

  it('starts from a press of the starter with the master on, and settles at idle', () => {
    let s = engine.init(JET);
    s = run(s, context(controls(0, true, false)), 1);
    expect(s.mode).toBe('off');
    s = run(s, context(controls(0, true, true)), 0.1);
    expect(s.mode).toBe('cranking');
    s = run(s, context(controls(0)), 60);
    expect(s.mode).toBe('running');
    expect(s.speed).toBeCloseTo(DATA.idleSpeed, 6);
    // the master switch cuts the fuel
    s = run(s, context(controls(0, false)), DT);
    expect(s.mode).toBe('off');
    expect(s.fuelFlowKgS).toBe(0);
  });

  it('takes seconds from idle to full dry thrust; the afterburner lights only there', () => {
    const idle = steady(0);
    const early = run(idle, context(controls(1)), 1);
    expect(early.speed).toBeLessThan(0.8);
    expect(early.afterburner).toBe(0);
    const late = run(idle, context(controls(1)), 8);
    expect(late.speed).toBeCloseTo(1, 6);
    expect(late.afterburner).toBeCloseTo(1, 6);
  });

  it('thrust falls with height and grows with ram at supersonic speed', () => {
    expect(steady(1, 0.8, 9000).thrustN).toBeLessThan(0.65 * steady(1, 0.8, 0).thrustN);
    expect(steady(1, 1.4, 9000).thrustN).toBeGreaterThan(steady(1, 0.8, 9000).thrustN);
  });

  it('burns its fuel and stops when it is gone', () => {
    const s = run(steady(1), context(controls(1)), 60);
    // 78.7 kN at 1.74 lb/(lbf·h) is 3.9 kg/s
    expect(s.fuelUsedKg).toBeGreaterThan(220);
    expect(s.fuelUsedKg).toBeLessThan(240);
    const dry = run({ ...s, fuelUsedKg: DATA.fuelKg - 0.1 }, context(controls(1)), 1);
    expect(dry.mode).toBe('off');
    expect(dry.fuelUsedKg).toBe(DATA.fuelKg);
    expect(dry.thrustN).toBeLessThanOrEqual(0);
  });

  it('the intake loses total pressure only behind a shock', () => {
    expect(intakeRecovery(0.9)).toBe(1);
    // normal-shock tables: 0.9298 at M 1.5, 0.7209 at M 2
    expect(intakeRecovery(1.5)).toBeCloseTo(0.9298, 3);
    expect(intakeRecovery(2)).toBeCloseTo(0.7209, 3);
  });

  it('lever: idle to full speed up to the stop, then afterburner', () => {
    expect(leverTargets(DATA, 0)).toEqual({ speed: DATA.idleSpeed, afterburner: 0 });
    expect(leverTargets(DATA, DATA.militaryLever)).toEqual({ speed: 1, afterburner: 0 });
    expect(leverTargets(DATA, 1).afterburner).toBeCloseTo(1, 12);
  });
});
