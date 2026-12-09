// Flight data of every aircraft that can fly (spec §6.7). An aircraft without an entry is shown
// but not flown.

import type { AircraftId } from '../aircraft-select.js';
import type { AircraftFlightData } from '../flight/aircraft-data.js';
import { FLIGHT_DATA as fokkerD7 } from './fokker_d7/flight.js';
import { FLIGHT_DATA as pzlLos } from './pzl_los/flight.js';

export const FLIGHT_DATA: Partial<Readonly<Record<AircraftId, AircraftFlightData>>> = {
  fokker_d7: fokkerD7,
  pzl_los: pzlLos,
};
