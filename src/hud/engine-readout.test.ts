import { describe, expect, it } from 'vitest';
import { loadAirframe } from '../flight/airframes.test-helpers.js';
import { initialState } from '../flight/model.js';
import { GEAR_DOWN, GEAR_UP } from '../flight/subsystems/gear.js';
import {
  airbrakeReadout,
  altitudeReadout,
  brakesReadout,
  chuteReadout,
  engineReadout,
  gearReadout,
  jetThrottleText,
  machReadout,
  speedReadout,
} from './engine-readout.js';

const d7 = await loadAirframe('fokker_d7');
const los = await loadAirframe('pzl_los');
const jet = await loadAirframe('fa50');
const b25 = await loadAirframe('b25');

describe('engineReadout', () => {
  it('b25: crankshaft rpm through the reduction gear, fuel left, a feathered propeller', () => {
    const s = initialState(b25, 'air');
    const rows = engineReadout(b25, {
      ...s,
      cockpit: { ...s.cockpit, feathered: [true, false] },
      subsystems: {
        ...s.subsystems,
        engine_2: { ...(s.subsystems.engine_2 as object), shaftRadS: 153.15, fuelUsedKg: 90 },
      },
    });
    expect(rows[0]?.rows).toContainEqual(['Prop pitch', 'feathered']);
    expect(rows[1]?.rows).toContainEqual(['RPM', '2600']);
    expect(rows[1]?.rows).toContainEqual(['Fuel', '501 kg']);
  });

  it('a propeller or engine mount broken off: the engine reads BROKEN', () => {
    const s = initialState(los, 'air');
    const rows = engineReadout(los, { ...s, damage: { ...s.damage, broken: ['Prop_2'] } });
    expect(rows.map((r) => r.mode)).toEqual([rows[0]?.mode, 'BROKEN']);
    expect(rows[0]?.mode).not.toBe('BROKEN');
  });

  it('fokker_d7 on a ground start: one engine, off, 0 rpm, throttle 0 %, magnetos off', () => {
    const rows = engineReadout(d7, initialState(d7, 'ground'));
    expect(rows).toEqual([
      {
        label: 'Engine 1',
        mode: 'OFF',
        starter: false,
        rows: [
          ['RPM', '0'],
          ['Throttle', '0 %'],
          ['Magnetos', 'OFF'],
          ['Thrust', '0 N'],
        ],
      },
    ]);
  });

  it('fokker_d7 cranking, throttle 50 %: mode, rpm from the shaft, starter shown', () => {
    const s = initialState(d7, 'ground');
    const state = {
      ...s,
      cockpit: { ...s.cockpit, throttle: [0.5], magnetos: [true], starter: [true] },
      subsystems: {
        ...s.subsystems,
        engine_1: {
          ...(s.subsystems.engine_1 as object),
          mode: 'cranking',
          shaftRadS: 26.18,
          thrustN: 412.4,
        },
      },
    };
    const [row] = engineReadout(d7, state);
    expect(row).toMatchObject({
      mode: 'CRANKING',
      starter: true,
      rows: [
        ['RPM', '250'],
        ['Throttle', '50 %'],
        ['Magnetos', 'ON'],
        ['Thrust', '412 N'],
      ],
    });
  });

  it('pzl_los: two engines, two-position propellers show their setting', () => {
    const rows = engineReadout(los, initialState(los, 'air'));
    expect(rows.map((r) => r.label)).toEqual(['Engine 1', 'Engine 2']);
    expect(rows[0]?.mode).toBe('RUNNING');
    const s = initialState(los, 'air');
    for (const [pitchM, shown] of [
      [4, 'fine'],
      [5.5, 'changing'],
      [7, 'coarse'],
    ] as const) {
      const engine = { ...(s.subsystems.engine_1 as object), pitchM };
      const [row] = engineReadout(los, {
        ...s,
        subsystems: { ...s.subsystems, engine_1: engine },
      });
      expect(new Map(row?.rows).get('Prop pitch')).toBe(shown);
    }
  });
});

describe('jet readouts', () => {
  it('fa50: spool speed in per cent, afterburner, fuel left; no magnetos', () => {
    const s = initialState(jet, 'air');
    const engine = {
      ...(s.subsystems.engine_1 as object),
      mode: 'running',
      speed: 1,
      afterburner: 0.5,
      thrustN: 65_400,
      fuelUsedKg: 191,
      fuelFlowKgS: 2,
    };
    const [row] = engineReadout(jet, {
      ...s,
      cockpit: { ...s.cockpit, throttle: [0.9] },
      subsystems: { ...s.subsystems, engine_1: engine },
    });
    expect(row?.mode).toBe('RUNNING');
    expect(row?.rows).toEqual([
      ['RPM', '100 %'],
      ['Throttle', 'AB 50 %'],
      ['Afterburner', '50 %'],
      ['Master', 'ON'],
      ['Thrust', '65.4 kN'],
      ['Fuel', '2000 kg'],
      ['Fuel flow', '120 kg/min'],
    ]);
  });

  it('throttle: share of dry thrust, MIL at the stop, afterburner above it', () => {
    expect(jetThrottleText(0.4, 0.8)).toBe('50 %');
    expect(jetThrottleText(0.8, 0.8)).toBe('MIL');
    expect(jetThrottleText(1, 0.8)).toBe('AB 100 %');
  });

  it('Mach number and airbrakes only where the aircraft has them', () => {
    const s = initialState(jet, 'air');
    expect(machReadout(jet, { ...s.outputs, mach: 0.876, loadFactor: 4.04 })).toBe(
      'M 0.88 · 4.0 g',
    );
    expect(machReadout(d7, initialState(d7, 'air').outputs)).toBeUndefined();
    expect(airbrakeReadout(s.cockpit)).toBe('in');
    expect(airbrakeReadout({ ...s.cockpit, airbrake: 1 })).toBe('OUT — T');
    expect(airbrakeReadout(initialState(d7, 'air').cockpit)).toBeUndefined();
  });
});

describe('chuteReadout', () => {
  it('stowed, open, dropped or torn off; nothing without a parachute', async () => {
    const s = initialState(await loadAirframe('mig29'), 'air');
    const at = (brakeChute: 'stowed' | 'streamed' | 'dropped', mode: 'stowed' | 'open' | 'gone') =>
      chuteReadout({
        ...s,
        cockpit: { ...s.cockpit, brakeChute },
        subsystems: { ...s.subsystems, brake_chute: { mode, fill: 0 } },
      });
    expect(at('stowed', 'stowed')).toBe('stowed — P');
    expect(at('streamed', 'open')).toBe('OPEN — P drops it');
    expect(at('dropped', 'gone')).toBe('dropped');
    expect(at('streamed', 'gone')).toBe('TORN OFF');
    expect(chuteReadout(initialState(d7, 'air'))).toBeUndefined();
  });
});

describe('speedReadout', () => {
  it('indicated airspeed in km/h, rounded', () => {
    const s = initialState(d7, 'ground');
    expect(speedReadout({ ...s.outputs, iasMs: 38.88 })).toBe('140 km/h');
    expect(speedReadout({ ...s.outputs, iasMs: 0 })).toBe('0 km/h');
  });
});

describe('altitudeReadout', () => {
  it('altitude in metres, rounded', () => {
    const s = initialState(d7, 'ground');
    expect(altitudeReadout({ ...s.outputs, altitudeM: 1000.4 })).toBe('1000 m');
    expect(altitudeReadout({ ...s.outputs, altitudeM: 1.64 })).toBe('2 m');
  });
});

describe('brakesReadout', () => {
  it('pzl_los on a ground start: the parking brake is set, with the key that releases it', () => {
    expect(brakesReadout(los, initialState(los, 'ground').cockpit)).toBe('PARKING — press B');
  });

  it('pzl_los: brakes held, released', () => {
    const c = initialState(los, 'ground').cockpit;
    expect(brakesReadout(los, { ...c, parkingBrake: false, brakes: 1 })).toBe('ON');
    expect(brakesReadout(los, { ...c, parkingBrake: false, brakes: 0 })).toBe('off');
  });

  it('fokker_d7 has no brakes: nothing to show', () => {
    expect(brakesReadout(d7, initialState(d7, 'ground').cockpit)).toBeUndefined();
  });
});

describe('gearReadout', () => {
  it('fixed gear: nothing to show', () => {
    expect(gearReadout(d7, initialState(d7, 'air'))).toBeUndefined();
  });

  it('pzl_los: up with the key that lowers it, down, moving with its extension', () => {
    const s = initialState(los, 'air');
    const with_ = (gear: object) => ({ ...s, subsystems: { ...s.subsystems, gear } });
    expect(gearReadout(los, with_(GEAR_UP))).toBe('UP — press G');
    expect(gearReadout(los, with_(GEAR_DOWN))).toBe('DOWN');
    expect(gearReadout(los, with_({ mode: 'extending', extension: 0.4 }))).toBe('extending 40 %');
  });
});
