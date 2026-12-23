// Flight data of the B-25J Mitchell (2 × Wright R-2600-13/-29) (spec §6.7): only what the geometry
// in `extras.fsim` cannot give. Every value names its source; "assumed" marks an estimate.

import type { AircraftFlightData, PistonEngineData } from '../../flight/aircraft-data.js';

const ARTICLE =
  'C. J. Hansen, Design Analysis of the North American B-25 Mitchell, Aviation, March 1945 (legendsintheirowntime.com)';
const PTM =
  'Pilot Training Manual for the Mitchell Bomber (archive.org, PilotTrainingManualForTheMitchellBomber)';
const POI =
  "Pilot's Flight Operating Instructions B-25J, AN 01-60GE-1, revision of December 1944 (archive.org, AN_01-60GE-1)";

const MPH_KMH = 1.609344;
const LB = 0.45359237;
const FOOT_M = 0.3048;
const HP_KW = 0.7457;
const GROSS = 27000 * LB;

/** Propeller turns per turn of the crankshaft: the simulator's shaft is the propeller's. */
export const REDUCTION_GEAR = 9 / 16;

/** Normal rated power, high blower, over the full-throttle power there (tests, cockpit). */
export const NORMAL_POWER_KW = 1350 * HP_KW;

const R2600: PistonEngineData = {
  powerKw: 1700 * HP_KW,
  rpmRated: 2600 * REDUCTION_GEAR,
  reductionGear: REDUCTION_GEAR,
  altitudeLaw: {
    blowerGears: [
      { powerKw: 1700 * HP_KW, ratedAltitudeM: 5500 * FOOT_M },
      { powerKw: 1450 * HP_KW, ratedAltitudeM: 13500 * FOOT_M },
    ],
  },
  rotary: false,
  rotatingInertiaKgM2: 110,
  idleFraction: 0.05,
  start: { catchRpm: 170, crankTimeoutS: 12, starterTorqueNm: 2600 },
  // half of the 2,604 lb (434 US gal) of the weight table for each engine
  fuel: { kg: (2604 * LB) / 2, sfcKgKwh: [0.29, 0.45] },
  prop: {
    pitch: 'constant_speed',
    pitchM: 3.0,
    pitchRangeM: [2.7, 12],
    rpmRange: [1400 * REDUCTION_GEAR, 2600 * REDUCTION_GEAR],
    featherPitchM: 260,
    featherRateDegS: 8,
  },
  source: `${PTM}, p. 28, and ${ARTICLE}: military power 1,700 hp at 2,600 rpm to 5,500 ft in low blower, 1,450 hp at 13,500 ft in high blower; reduction gear 16:9; Hydromatic propeller 22° to 90° (feathered). The better blower gear is taken at every height (the pilot changed it by hand). Assumed: the pitch range from the blade angles, 1,400 rpm at the lowest governor setting, inertia of a three-blade 12 ft 7 in steel-hub propeller, idle fraction, starter torque, feathering in about 10 s, consumption 0.48 lb/hp/h in cruise and 0.74 at take-off power (typical of large radials)`,
};

export const FLIGHT_DATA: AircraftFlightData = {
  id: 'b25',
  airfoils: {
    Wing: {
      alpha0Deg: -1.2,
      clMax: 1.5,
      cd0: 0.0085,
      stallWidthDeg: 5,
      cmAc: -0.01,
      source: `${ARTICLE}: NACA 23017 at the root, 4409R at the tip; assumed lift and drag of those sections at service roughness (NACA TR 824 order of magnitude), clMax checked against the power-off stall of ${POI}`,
    },
    Stab_H: {
      alpha0Deg: 0,
      clMax: 1.1,
      cd0: 0.0095,
      stallWidthDeg: 4,
      cmAc: 0,
      source: 'assumed: symmetrical section, about 12 %',
    },
    Stab_V: {
      alpha0Deg: 0,
      clMax: 1.1,
      cd0: 0.0095,
      stallWidthDeg: 4,
      cmAc: 0,
      source: 'assumed: symmetrical section, about 9 %',
    },
  },
  bodies: [
    {
      name: 'fuselage',
      point: { x: 0, y: 0.1, z: 1.2 },
      cdAM2: 0.52,
      sideCdAM2: 13,
      source:
        'assumed: 2.9 m² of frontal area with a glazed nose, open guns and blisters, CD 0.18; side about 24 m² of slab-sided fuselage, CD 0.55; checked against the published top speed (calibration.cd0)',
    },
    {
      name: 'nacelle_left',
      point: { x: -2.92, y: -0.1, z: -1 },
      cdAM2: 0.2,
      sideCdAM2: 3,
      source: 'assumed: cowled two-row radial of 1.8 m² with its cooling drag, CD 0.11',
    },
    {
      name: 'nacelle_right',
      point: { x: 2.92, y: -0.1, z: -1 },
      cdAM2: 0.2,
      sideCdAM2: 3,
      source: 'assumed: cowled two-row radial of 1.8 m² with its cooling drag, CD 0.11',
    },
    {
      name: 'turret_and_guns',
      point: { x: 0, y: 1.1, z: -0.6 },
      cdAM2: 0.09,
      sideCdAM2: 0.3,
      source: 'assumed: dorsal turret dome, waist and package guns',
    },
  ],
  extraDrag: [
    {
      name: 'main_gear',
      point: { x: 0, y: -1.7, z: 0.7 },
      cdAM2: 0.95,
      tag: 'gear',
      source: 'assumed: two legs with 47 in wheels and their open leg doors',
    },
    {
      name: 'nose_gear',
      point: { x: 0, y: -1.8, z: -4.2 },
      cdAM2: 0.3,
      tag: 'gear',
      source: 'assumed: nose leg with its 30 in wheel and door',
    },
  ],
  engines: [R2600, R2600],
  linkages: { flapRateDegS: 5, stickRateDegS: 60 },
  gear: {
    brakes: true,
    tailWheelSteering: false,
    retractTimeS: 11,
    source: `${ARTICLE}: hydraulic tricycle gear folding aft, brakes on the main wheels, steerable nose wheel; assumed retraction time`,
  },
  flaps: {
    notchesDeg: [0, 10, 20, 45],
    clMaxIncrement: 0.95,
    cmIncrement: -0.12,
    source: `${ARTICLE}: slotted flaps to 45°; increment set from the power-off stall speeds of ${POI}, fig. 29; the notches at 10° and 20° are the manual's take-off settings; assumed pitching moment of a slotted flap`,
  },
  slipstreamLift: {
    share: 0.35,
    source:
      'estimate: lift slope of a wing as wide as the propeller (3.84 m) over its chord there (3.3 m), aspect ratio 1.15, about 1.7 per radian, over the 4.8 per radian of the whole wing (after Smelt & Davies, ARC R&M 1788)',
  },
  rigging: {
    wingIncidenceDifferenceDeg: 0.19,
    finOffsetDeg: -0.43,
    source:
      'assumed: both propellers turn the same way; the aileron and rudder tabs of the ground setting hold the aeroplane straight at 180 kt, 800 m, where the airborne start is trimmed. The cockpit trim works from there',
  },
  structure: {
    limitLoadFactor: 3.67,
    source: `${ARTICLE}: ultimate load factor 5.5, taken as 1.5 times the limit`,
  },
  // 180 kt indicated at the airborne start, 800 m above Malbork
  cruiseKmh: 346.5,
  published: [
    {
      kind: 'vmax',
      kmh: 292 * MPH_KMH,
      altitudeM: 14500 * FOOT_M,
      massKg: GROSS,
      config: { gearDown: false, flapsDeg: 0 },
      source: `${ARTICLE}: 292 mph at 14,500 ft, 27,000 lb, at normal power (1,350 hp an engine)`,
    },
    {
      kind: 'climb_rate',
      ms: (2090 * FOOT_M) / 60,
      altitudeM: 0,
      massKg: GROSS,
      source: `${ARTICLE}: greatest rate of climb 2,090 ft/min at sea level, military power`,
    },
    {
      kind: 'time_to_altitude',
      altitudeM: 10000 * FOOT_M,
      seconds: 6.1 * 60,
      massKg: GROSS,
      source: `${ARTICLE}: 6.1 min to 10,000 ft at 27,000 lb`,
    },
    {
      kind: 'stall',
      kmh: 112.5 * MPH_KMH,
      flapsDeg: 0,
      massKg: GROSS,
      source: `${POI}, fig. 29: 112.5 mph indicated, power off, gear and flaps up`,
    },
    {
      kind: 'stall',
      kmh: 105.7 * MPH_KMH,
      flapsDeg: 20,
      massKg: GROSS,
      source: `${POI}, fig. 29: 105.7 mph indicated, power off, flaps 20°`,
    },
    {
      kind: 'stall',
      kmh: 97.7 * MPH_KMH,
      flapsDeg: 45,
      massKg: GROSS,
      source: `${POI}, fig. 29: 97.7 mph indicated, power off, gear and full flaps down`,
    },
    {
      kind: 'takeoff_roll',
      m: 0.7 * 2410 * FOOT_M,
      massKg: GROSS,
      source: `estimate: 70 % of the 2,410 ft over a 50 ft obstacle of ${ARTICLE}; the ground roll itself is not published there`,
    },
  ],
  calibration: { cd0: 1.07, clMax: 0.865, power: 1, propEfficiency: 0.97 },
};
