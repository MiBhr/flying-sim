// Test helper: the built airframe of a shipped aircraft, optionally with changed flight data.

import { FLIGHT_DATA } from '../aircraft/flight-data.js';
import type { AircraftFlightData } from './aircraft-data.js';
import type { Airframe } from './airframe.js';
import { buildAirframe } from './build.js';
import { type LoadedAircraftFiles, parseAircraftFiles } from './load.js';
import { collidersPath, modelPath, readPublicFile } from './test-files.test-helpers.js';

export type FlyingId =
  | 'albatros_b2'
  | 'fokker_d7'
  | 'pzl_los'
  | 'fa50'
  | 'f35'
  | 'mig29'
  | 'cessna172'
  | 'b25';

const files = new Map<string, LoadedAircraftFiles>();

export async function loadFiles(id: string): Promise<LoadedAircraftFiles> {
  let f = files.get(id);
  if (f === undefined) {
    f = parseAircraftFiles(
      await readPublicFile(modelPath(id)),
      await readPublicFile(collidersPath(id)),
    );
    files.set(id, f);
  }
  return f;
}

export function flightData(id: FlyingId): AircraftFlightData {
  const data = FLIGHT_DATA[id];
  if (data === undefined) {
    throw new Error(`no flight data for ${id}`);
  }
  return data;
}

export async function loadAirframe(
  id: FlyingId,
  change: (data: AircraftFlightData) => AircraftFlightData = (d) => d,
): Promise<Airframe> {
  return buildAirframe(await loadFiles(id), change(flightData(id)));
}
