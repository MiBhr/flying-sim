import { describe, expect, it } from 'vitest';
import { FLIGHT_DATA } from '../aircraft/flight-data.js';
import { type AircraftFlightData, validateFlightData } from './aircraft-data.js';
import { parseAircraftFiles } from './load.js';
import { collidersPath, modelPath, readPublicFile } from './test-files.test-helpers.js';

async function fsimOf(id: string) {
  return parseAircraftFiles(
    await readPublicFile(modelPath(id)),
    await readPublicFile(collidersPath(id)),
  ).fsim;
}

const FSIM = {
  albatros_b2: await fsimOf('albatros_b2'),
  fokker_d7: await fsimOf('fokker_d7'),
  pzl_los: await fsimOf('pzl_los'),
  fa50: await fsimOf('fa50'),
  f35: await fsimOf('f35'),
  mig29: await fsimOf('mig29'),
  cessna172: await fsimOf('cessna172'),
  b25: await fsimOf('b25'),
};

function dataOf(
  id: 'albatros_b2' | 'fokker_d7' | 'pzl_los' | 'fa50' | 'f35' | 'mig29' | 'cessna172' | 'b25',
): AircraftFlightData {
  const data = FLIGHT_DATA[id];
  if (data === undefined) {
    throw new Error(`no flight data for ${id}`);
  }
  return data;
}

describe('validateFlightData', () => {
  it.each([
    'albatros_b2',
    'fokker_d7',
    'pzl_los',
    'fa50',
    'f35',
    'mig29',
    'cessna172',
    'b25',
  ] as const)('accepts the shipped data of %s', (id) => {
    expect(() => validateFlightData(dataOf(id), FSIM[id])).not.toThrow();
  });

  it('gives each flying aircraft its limit load factor', () => {
    expect(dataOf('albatros_b2').structure?.limitLoadFactor).toBe(3.75);
    expect(dataOf('fokker_d7').structure?.limitLoadFactor).toBe(6);
    expect(dataOf('pzl_los').structure?.limitLoadFactor).toBe(3.5);
    expect(dataOf('fa50').structure?.limitLoadFactor).toBe(8);
    expect(dataOf('f35').structure?.limitLoadFactor).toBe(9);
    expect(dataOf('mig29').structure?.limitLoadFactor).toBe(9);
    expect(dataOf('b25').structure?.limitLoadFactor).toBe(3.67);
  });

  it('rejects a limit load factor of 1 or less', () => {
    const data = dataOf('fokker_d7');
    const bad = { ...data, structure: { limitLoadFactor: 0.5, source: 'test' } };
    expect(() => validateFlightData(bad, FSIM.fokker_d7)).toThrow(/structure\.limitLoadFactor/);
  });

  it('rejects a calibration multiplier outside [0.7, 1.4]', () => {
    const data = dataOf('fokker_d7');
    const bad = { ...data, calibration: { ...data.calibration, cd0: 1.5 } };
    expect(() => validateFlightData(bad, FSIM.fokker_d7)).toThrow(/calibration\.cd0/);
  });

  it('requires a climb figure', () => {
    const data = dataOf('fokker_d7');
    const bad = {
      ...data,
      published: data.published.filter(
        (p) => p.kind !== 'climb_rate' && p.kind !== 'time_to_altitude',
      ),
    };
    expect(() => validateFlightData(bad, FSIM.fokker_d7)).toThrow(/published/);
  });

  it('requires one engine entry per fsim engine', () => {
    const data = dataOf('pzl_los');
    const bad = { ...data, engines: data.engines.slice(0, 1) };
    expect(() => validateFlightData(bad, FSIM.pzl_los)).toThrow(/engines/);
  });

  it('requires an airfoil for every surface', () => {
    const data = dataOf('fokker_d7');
    const { Stab_V: _removed, ...airfoils } = data.airfoils;
    expect(() => validateFlightData({ ...data, airfoils }, FSIM.fokker_d7)).toThrow(/Stab_V/);
  });

  it('requires a retract time exactly for retractable gear', () => {
    const data = dataOf('fokker_d7');
    const bad = { ...data, gear: { ...data.gear, retractTimeS: 8 } };
    expect(() => validateFlightData(bad, FSIM.fokker_d7)).toThrow(/retractTimeS/);
  });
});
