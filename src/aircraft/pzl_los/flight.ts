// Flight data of the PZL.37B Łoś (2 × Bristol Pegasus XX) (spec §6.7): only what the geometry in
// `extras.fsim` cannot give. Every value names its source.

import type { AircraftFlightData } from '../../flight/aircraft-data.js';

const PL = 'pl.wikipedia.org/wiki/PZL.37_Łoś, Dane techniczne (PZL.37B)';
const EN = 'en.wikipedia.org/wiki/PZL.37_Łoś, Specifications (PZL.37B)';

const PEGASUS = {
  powerKw: 675,
  rpmRated: 2250,
  altitudeLaw: { ratedAltitudeM: 2500 },
  rotary: false,
  rotatingInertiaKgM2: 100,
  idleFraction: 0.06,
  start: { catchRpm: 300, crankTimeoutS: 8, starterTorqueNm: 1500 },
  prop: {
    pitch: 'constant_speed',
    pitchM: 3.5,
    pitchRangeM: [2.0, 5.5],
    rpmRange: [1700, 2250],
  },
  source: `${EN}: Pegasus XX normal 905 hp (675 kW); rpm 2250 and rated altitude 2500 m assumed (single-speed supercharged Pegasus); inertia assumed for a 3.5 m three-blade metal propeller; variable-pitch propeller modelled as constant-speed (assumed governor)`,
} as const;

export const FLIGHT_DATA: AircraftFlightData = {
  id: 'pzl_los',
  airfoils: {
    Wing: {
      alpha0Deg: -2,
      clMax: 1.45,
      cd0: 0.009,
      stallWidthDeg: 5,
      cmAc: -0.015,
      source:
        'assumed: PZL laminar-type section 17.5 % root to 10 % tip (pzl_los.md wing row), typical NACA 230xx-like values (cm_ac −0.015)',
    },
    Stab_H: {
      alpha0Deg: 0,
      clMax: 1.0,
      cd0: 0.009,
      stallWidthDeg: 4,
      cmAc: 0,
      source: 'assumed: symmetric tail section',
    },
    Stab_V: {
      alpha0Deg: 0,
      clMax: 1.0,
      cd0: 0.009,
      stallWidthDeg: 4,
      cmAc: 0,
      source: 'assumed: symmetric tail section',
    },
  },
  bodies: [
    {
      name: 'fuselage',
      point: { x: 0, y: 0, z: 0 },
      cdAM2: 0.4,
      sideCdAM2: 7,
      source:
        'assumed: glazed nose, bomb-bay fuselage ~2.6 m² frontal × CD ~0.15; side ~14 m² × CD 0.5; checked against the total drag implied by vmax (calibration.cd0)',
    },
    {
      name: 'nacelle_left',
      point: { x: -2.5, y: 0, z: -1.5 },
      cdAM2: 0.13,
      sideCdAM2: 1.2,
      source: 'assumed: NACA-cowled radial nacelle ~1.4 m² frontal × CD ~0.09',
    },
    {
      name: 'nacelle_right',
      point: { x: 2.5, y: 0, z: -1.5 },
      cdAM2: 0.13,
      sideCdAM2: 1.2,
      source: 'assumed: NACA-cowled radial nacelle ~1.4 m² frontal × CD ~0.09',
    },
  ],
  extraDrag: [
    {
      name: 'main_gear',
      point: { x: 0, y: -1.8, z: -1.1 },
      cdAM2: 0.5,
      tag: 'gear',
      source: 'assumed: two twin-wheel main legs and doors, extended',
    },
  ],
  engines: [PEGASUS, PEGASUS],
  linkages: { flapRateDegS: 8 },
  gear: {
    brakes: true,
    tailWheelSteering: false,
    retractTimeS: 12,
    source:
      'pzl_los.md: retractable main gear, castering tail wheel; brakes and retraction time assumed',
  },
  flaps: {
    notchesDeg: [0, 15, 30, 60],
    clMaxIncrement: 0.8,
    source:
      'assumed: split flaps (pzl_los.md control row), typical split-flap ΔCLmax at 60°; notches assumed',
  },
  slats: {
    openAlphaDeg: [8, 12],
    clMaxIncrement: 0.5,
    source: 'assumed: automatic leading-edge slats on the outer wing (pzl_los.md control row)',
  },
  rigging: {
    wingIncidenceDifferenceDeg: 0.124,
    finOffsetDeg: -0.319,
    source:
      'assumed: both Pegasus propellers turn the same way, so their torque reaction and slipstream swirl add up; ground-adjustable aileron and rudder tabs set for hands-off flight at cruise (345 km/h, 1000 m). Wing incidence difference and fin offset computed together for zero roll and yaw moment at that trim, as for the D.VII',
  },
  structure: {
    limitLoadFactor: 3.5,
    source: 'assumed: medium bomber category; to be checked against a primary source',
  },
  cruiseKmh: 345,
  published: [
    {
      kind: 'vmax',
      kmh: 412,
      altitudeM: 2625,
      massKg: 8865,
      config: { gearDown: false, flapsDeg: 0 },
      source: `${PL}: 412 km/h at 2625 m with 1995 kg of bombs; takeoff mass 8865 kg (${EN} gives 2800 m)`,
    },
    {
      kind: 'climb_rate',
      ms: 4.7,
      altitudeM: 0,
      massKg: 8865,
      source: `${EN}: rate of climb 4.7 m/s; altitude and mass not stated, sea level and 8865 kg assumed`,
    },
    {
      kind: 'stall',
      kmh: 125,
      flapsDeg: 60,
      massKg: 8500,
      source: `${PL}: minimum speed 125 km/h; full flaps and the landing mass 8500 kg assumed`,
    },
    {
      kind: 'ceiling',
      altitudeM: 5900,
      massKg: 8580,
      source: `${PL}: service ceiling 5900 m at 8580 kg`,
    },
    {
      kind: 'takeoff_roll',
      m: 820,
      massKg: 8865,
      source: `${PL}: takeoff run up to 820 m; takeoff mass 8865 kg`,
    },
  ],
  calibration: { cd0: 1, clMax: 1, power: 1, propEfficiency: 1 },
};
