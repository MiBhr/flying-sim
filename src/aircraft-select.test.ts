import { describe, expect, it } from 'vitest';
import {
  AIRCRAFT,
  aircraftFromSearch,
  DEFAULT_AIRCRAFT,
  searchWithAircraft,
  startFromSearch,
} from './aircraft-select.js';

describe('aircraft selection', () => {
  it('offers every aircraft, in this order', () => {
    expect(AIRCRAFT.map((a) => a.id)).toEqual([
      'fokker_ev_stec',
      'albatros_b2',
      'fokker_d7',
      'bristol_f2b',
      'pzl_los',
      'fa50',
      'f35',
      'mig29',
      'cessna172',
      'b25',
    ]);
  });

  it('the default is the Fokker D.VII, started on its wheels at the home field', () => {
    expect(DEFAULT_AIRCRAFT).toBe('fokker_d7');
    expect(startFromSearch('')).toBe('ground');
    expect(startFromSearch('?start=ground')).toBe('ground');
    expect(startFromSearch('?aircraft=albatros_b2&start=air')).toBe('air');
    expect(startFromSearch('?start=orbit')).toBe('ground');
  });

  it('an aircraft that usually starts in the air still starts on the ground when asked to', () => {
    expect(startFromSearch('?aircraft=b25', 'air')).toBe('air');
    expect(startFromSearch('?aircraft=b25&start=ground', 'air')).toBe('ground');
    expect(startFromSearch('?aircraft=b25&start=air', 'air')).toBe('air');
  });

  it('reads the aircraft from the address, falling back to the default', () => {
    expect(aircraftFromSearch('?aircraft=albatros_b2')).toBe('albatros_b2');
    expect(aircraftFromSearch('?aircraft=fokker_ev_stec')).toBe('fokker_ev_stec');
    expect(aircraftFromSearch('')).toBe(DEFAULT_AIRCRAFT);
    expect(aircraftFromSearch('?aircraft=sopwith')).toBe(DEFAULT_AIRCRAFT);
  });

  it('sets the aircraft and keeps other parameters', () => {
    expect(searchWithAircraft('?debug=1', 'albatros_b2')).toBe('?debug=1&aircraft=albatros_b2');
    expect(searchWithAircraft('?aircraft=albatros_b2', 'fokker_ev_stec')).toBe(
      '?aircraft=fokker_ev_stec',
    );
  });
});
