// The fields the aircraft start from: Jelenia Góra (EPJG, mapped grass runway 11/29), Liberec
// (LKLB, the Aeroklub Liberec's grass runway 16/34) and Malbork (EPMB, the fighter base with the
// concrete runway 08/26). The runway is drawn, with the taxiways,
// hangars and everything round it, from the map (USF terrain features); here are only the two ends
// of each runway and where the aircraft starts. Which field a page flies from follows from its
// aircraft (src/aircraft-select.ts), chosen once per page load like the aircraft itself.

import type { GeoLocation } from '@usf/geo';
import { type AircraftId, aircraftFromSearch } from './aircraft-select.js';

interface Place {
  readonly latitudeDeg: number;
  readonly longitudeDeg: number;
}

export type FieldId = 'jelenia_gora' | 'liberec' | 'malbork' | 'bogatynia';

/** The runway's surface, for its drawing (src/runway-surface.tsx). */
export interface RunwaySurface {
  readonly kind: 'grass' | 'concrete';
  /** As OpenStreetMap has it, m. */
  readonly widthM: number;
  /** Painted markings: the two designators, and how far in from the mapped ends the thresholds are, m. */
  readonly markings?: { readonly start: string; readonly far: string; readonly insetM: number };
}

interface FieldSpec {
  readonly label: string;
  /** ICAO code, as the minimap names the field. */
  readonly code: string;
  /** The end of the runway the aircraft starts from, and the other end (take-off is towards it). */
  readonly runway: { readonly start: Place; readonly far: Place };
  readonly surface: RunwaySurface;
  /** Published aerodrome elevation above sea level, m. */
  readonly elevationM: number;
  /**
   * A place to start in the air, with no airfield: no runway is drawn, the aircraft always starts
   * airborne, level, this high above the ground (m), on the heading from `runway.start` to `far`.
   */
  readonly airOnly?: { readonly heightAboveGroundM: number };
}

const FIELD_SPECS: Readonly<Record<FieldId, FieldSpec>> = {
  // Runway 11/29 as OpenStreetMap has it (way 915110864: grass, 50 m wide), read 2026-12-20;
  // starting from the end of runway 29, elevation 341 m.
  jelenia_gora: {
    label: 'Jelenia Góra',
    code: 'EPJG',
    runway: {
      start: { latitudeDeg: 50.8972079, longitudeDeg: 15.7905278 },
      far: { latitudeDeg: 50.9002491, longitudeDeg: 15.7801447 },
    },
    surface: { kind: 'grass', widthM: 50 },
    elevationM: 341,
  },
  // The runway's centreline as OpenStreetMap has it (aeroway=runway, 894 m of the 1020 m × 50 m
  // grass strip), read from the tileset 2026-12-20; starting from the south-east end, runway 34
  // (take-off to the north-west, down the slope); ARP elevation 405 m (Czech VFR manual, LKLB).
  liberec: {
    label: 'Liberec',
    code: 'LKLB',
    runway: {
      start: { latitudeDeg: 50.763414, longitudeDeg: 15.025717 },
      far: { latitudeDeg: 50.770723, longitudeDeg: 15.020431 },
    },
    surface: { kind: 'grass', widthM: 50 },
    elevationM: 405,
  },
  // Runway 08/26 of the 22nd Tactical Air Base as OpenStreetMap has it (aeroway=runway, concrete,
  // the paved ends included), read 2026-12-22; starting from the east end, runway 26, into the
  // prevailing west wind; elevation 6 m.
  malbork: {
    label: 'Malbork',
    code: 'EPMB',
    runway: {
      start: { latitudeDeg: 54.0289204, longitudeDeg: 19.1564802 },
      far: { latitudeDeg: 54.0242407, longitudeDeg: 19.1150924 },
    },
    // the runway proper is 2500 m of the mapped 2750 m; the paved ends are taken as equal (assumed)
    surface: {
      kind: 'concrete',
      widthM: 60,
      markings: { start: '26', far: '08', insetM: 125 },
    },
    elevationM: 6,
  },
  // Bogatynia (Poland, the Neisse valley by the Turów mine, 50.90 N 14.95 E): no airfield, the
  // Cessna 172 starts airborne above it, ground about 250 m, 750 m above it = about 1000 m above
  // sea level, heading 100° (east, along the valley towards the Jizera mountains). `runway` is only
  // the line that gives the heading (1 km); the elevation (~250 m, assumed from the map) only
  // places the frame, the ground is wherever the terrain has it.
  bogatynia: {
    label: 'Bogatynia',
    code: 'Bogatynia',
    runway: {
      start: { latitudeDeg: 50.9, longitudeDeg: 14.95 },
      far: { latitudeDeg: 50.898436, longitudeDeg: 14.964022 },
    },
    surface: { kind: 'grass', widthM: 50 },
    elevationM: 250,
    airOnly: { heightAboveGroundM: 750 },
  },
};

/** How far in from the end of the runway the aircraft starts, m. */
const START_IN_M = 30;

const RAD = Math.PI / 180;

export interface Field {
  readonly id: FieldId;
  readonly label: string;
  readonly code: string;
  readonly runway: FieldSpec['runway'];
  readonly surface: RunwaySurface;
  readonly airOnly: FieldSpec['airOnly'];
  readonly runwayLengthM: number;
  /** Take-off direction, degrees clockwise from true north. */
  readonly headingDeg: number;
  /**
   * The world's origin: on the runway's centreline, `START_IN_M` from its starting end, at the
   * aerodrome's published elevation. Only the frame hangs on that elevation: the ground is
   * wherever the terrain has it.
   */
  readonly location: GeoLocation;
}

function makeField(id: FieldId): Field {
  const { label, code, runway, surface, elevationM, airOnly } = FIELD_SPECS[id];
  const { start, far } = runway;
  // east and north from the starting end to the other one, m (on the local sphere: exact to 0.5 %)
  const east =
    (far.longitudeDeg - start.longitudeDeg) * 111_320 * Math.cos(start.latitudeDeg * RAD);
  const north = (far.latitudeDeg - start.latitudeDeg) * 111_250;
  const runwayLengthM = Math.hypot(east, north);
  const t = START_IN_M / runwayLengthM;
  return {
    id,
    label,
    code,
    runway,
    surface,
    airOnly,
    runwayLengthM,
    headingDeg: (Math.atan2(east, north) / RAD + 360) % 360,
    location: {
      latitudeDeg: start.latitudeDeg + t * (far.latitudeDeg - start.latitudeDeg),
      longitudeDeg: start.longitudeDeg + t * (far.longitudeDeg - start.longitudeDeg),
      altitudeM: elevationM,
    },
  };
}

export const FIELDS: Readonly<Record<FieldId, Field>> = {
  jelenia_gora: makeField('jelenia_gora'),
  liberec: makeField('liberec'),
  malbork: makeField('malbork'),
  bogatynia: makeField('bogatynia'),
};

/**
 * The field an aircraft starts from: the Albatros from Liberec, the FA-50, the F-35A, the MiG-29
 * and the B-25 from Malbork, the Cessna 172 in the air above Bogatynia, every other from Jelenia Góra.
 */
export function fieldOf(aircraft: AircraftId): FieldId {
  switch (aircraft) {
    case 'albatros_b2':
      return 'liberec';
    case 'fa50':
    case 'f35':
    case 'mig29':
    case 'b25':
      return 'malbork';
    case 'cessna172':
      return 'bogatynia';
    default:
      return 'jelenia_gora';
  }
}

/** Height above the ground of an aircraft that starts airborne over its field unless ?start=ground, m. */
const USUAL_AIR_START_M: Partial<Readonly<Record<AircraftId, number>>> = { b25: 800 };

/** How an aircraft starts when the address does not say. `heightAboveGroundM`: its airborne start. */
export function usualStart(aircraft: AircraftId): {
  readonly kind: 'air' | 'ground';
  readonly heightAboveGroundM?: number;
} {
  const height = USUAL_AIR_START_M[aircraft];
  return height === undefined ? { kind: 'ground' } : { kind: 'air', heightAboveGroundM: height };
}

/** The field of the page: from the aircraft named in its address (Jelenia Góra outside a page). */
export const FIELD: Field = FIELDS[fieldOf(aircraftFromSearch(globalThis.location?.search ?? ''))];

export const FIELD_LOCATION: GeoLocation = FIELD.location;
export const HOME_HEADING_DEG = FIELD.headingDeg;
