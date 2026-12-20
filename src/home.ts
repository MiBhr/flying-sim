// The home field: Jelenia Góra (EPJG), its mapped grass runway 11/29. The runway is drawn, with the
// taxiways, hangars and everything round it, from the map (USF terrain features); here are only the
// two ends the aircraft starts from.

import type { GeoLocation } from '@usf/geo';

interface Place {
  readonly latitudeDeg: number;
  readonly longitudeDeg: number;
}

/** Runway 11/29 as OpenStreetMap has it (way 915110864: grass, 50 m wide), read 2026-12-20. */
export const HOME_RUNWAY: { readonly end29: Place; readonly end11: Place } = {
  end29: { latitudeDeg: 50.8972079, longitudeDeg: 15.7905278 },
  end11: { latitudeDeg: 50.9002491, longitudeDeg: 15.7801447 },
};

/** How far in from the end of runway 29 the aircraft starts, m. */
const START_IN_M = 30;

const RAD = Math.PI / 180;

/** East and north from runway 29's end to the other one, m (on the local sphere: exact to 0.5 %). */
const ALONG = (() => {
  const { end29, end11 } = HOME_RUNWAY;
  return {
    east: (end11.longitudeDeg - end29.longitudeDeg) * 111_320 * Math.cos(end29.latitudeDeg * RAD),
    north: (end11.latitudeDeg - end29.latitudeDeg) * 111_250,
  };
})();

export const HOME_RUNWAY_LENGTH_M = Math.hypot(ALONG.east, ALONG.north);

/** Take-off direction on runway 29, degrees clockwise from true north. */
export const HOME_HEADING_DEG = (Math.atan2(ALONG.east, ALONG.north) / RAD + 360) % 360;

/**
 * The world's origin: on the runway's centreline, `START_IN_M` from the end of runway 29, at the
 * aerodrome's published elevation (341 m). Only the frame hangs on that elevation: the ground is
 * wherever the terrain has it.
 */
export const FIELD_LOCATION: GeoLocation = (() => {
  const { end29, end11 } = HOME_RUNWAY;
  const t = START_IN_M / HOME_RUNWAY_LENGTH_M;
  return {
    latitudeDeg: end29.latitudeDeg + t * (end11.latitudeDeg - end29.latitudeDeg),
    longitudeDeg: end29.longitudeDeg + t * (end11.longitudeDeg - end29.longitudeDeg),
    altitudeM: 341,
  };
})();
