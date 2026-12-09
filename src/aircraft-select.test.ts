import { describe, expect, it } from 'vitest';
import {
  AIRCRAFT,
  aircraftFromSearch,
  DEFAULT_AIRCRAFT,
  searchWithAircraft,
} from './aircraft-select.js';

describe('aircraft selection', () => {
  it('offers the Fokker and the Albatros', () => {
    expect(AIRCRAFT.map((a) => a.id)).toEqual([
      'fokker_ev_stec',
      'albatros_b2',
      'fokker_d7',
      'bristol_f2b',
      'pzl_los',
    ]);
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
