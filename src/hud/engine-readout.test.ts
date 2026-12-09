import { describe, expect, it } from 'vitest';
import { loadAirframe } from '../flight/airframes.test-helpers.js';
import { initialState } from '../flight/model.js';
import { altitudeReadout, engineReadout, speedReadout } from './engine-readout.js';

const d7 = await loadAirframe('fokker_d7');
const los = await loadAirframe('pzl_los');

describe('engineReadout', () => {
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
