// Flight data of every aircraft that can fly (spec §6.7). An aircraft without an entry is shown
// but not flown.

import type { AircraftId } from '../aircraft-select.js';
import type { AircraftFlightData } from '../flight/aircraft-data.js';
import { FLIGHT_DATA as albatrosB2 } from './albatros_b2/flight.js';
import { FLIGHT_DATA as b25 } from './b25/flight.js';
import { FLIGHT_DATA as cessna172 } from './cessna172/flight.js';
import { FLIGHT_DATA as f35 } from './f35/flight.js';
import { FLIGHT_DATA as fa50 } from './fa50/flight.js';
import { FLIGHT_DATA as fokkerD7 } from './fokker_d7/flight.js';
import { FLIGHT_DATA as mig29 } from './mig29/flight.js';
import { FLIGHT_DATA as pzlLos } from './pzl_los/flight.js';

export const FLIGHT_DATA: Partial<Readonly<Record<AircraftId, AircraftFlightData>>> = {
  albatros_b2: albatrosB2,
  fokker_d7: fokkerD7,
  pzl_los: pzlLos,
  fa50,
  f35,
  mig29,
  cessna172,
  b25,
};
