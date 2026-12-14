import { describe, expect, it } from 'vitest';
import { loadAirframe } from '../flight/airframes.test-helpers.js';
import { initialState } from '../flight/model.js';
import { GEAR_DOWN, GEAR_UP } from '../flight/subsystems/gear.js';
import {
  altitudeReadout,
  brakesReadout,
  engineReadout,
  gearReadout,
  speedReadout,
} from './engine-readout.js';

const d7 = await loadAirframe('fokker_d7');
const los = await loadAirframe('pzl_los');

describe('engineReadout', () => {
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
        rpm: '0',
        throttle: '0 %',
        magnetos: 'OFF',
        starter: false,
        thrust: '0 N',
        propPitch: undefined,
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
      rpm: '250',
      throttle: '50 %',
      magnetos: 'ON',
      starter: true,
      thrust: '412 N',
    });
  });

  it('pzl_los: two engines, constant-speed propellers show their pitch', () => {
    const rows = engineReadout(los, initialState(los, 'air'));
    expect(rows.map((r) => r.label)).toEqual(['Engine 1', 'Engine 2']);
    expect(rows[0]?.mode).toBe('RUNNING');
    expect(rows[0]?.propPitch).toMatch(/^\d\.\d\d m$/);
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
