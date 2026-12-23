// Flight data of the PZL.37B Łoś (2 × PZL Pegaz XX) (spec §6.7): only what the geometry in
// `extras.fsim` cannot give. Every value names its source; "assumed" marks an estimate.

import type { AircraftFlightData, PistonEngineData } from '../../flight/aircraft-data.js';

const TECHNICAL =
  'PZL-37 Łoś, technical description and data table after A. Glass and J. Morgała (samolotypolskie.pl)';
const MANUAL =
  'PZL.37B Łoś, figures quoted from the Instrukcja użytkowania samolotu PZL.37 (infolotnicze.pl)';
const TUNNEL =
  'P. Kubicki, details of the PZL.37, 1986: polars of aerofoil No. 743 with a split flap, Warsaw tunnel, Re about 3·10⁵, aspect ratio 5 (airwar.ru)';
const SOVIET = 'Soviet test of a captured PZL.37 (airwar.ru)';

/** Metric horsepower (KM), kW. */
const KM_KW = 0.7355;
/** Normal and landing mass, kg. */
const NORMAL_KG = 8865;
const LANDING_KG = 8500;
/** Fuel in the tanks, kg (1,246 l). */
const FUEL_KG = 945;

/** Propeller turns per turn of the crankshaft: the simulator's shaft is the propeller's. */
export const REDUCTION_GEAR = 0.5;
/** Nominal power at 2,250 rpm, 2,600 m, kW (tests). */
export const NOMINAL_POWER_KW = 810 * KM_KW;

const PEGAZ_XX: PistonEngineData = {
  powerKw: 900 * KM_KW,
  rpmRated: 2600 * REDUCTION_GEAR,
  reductionGear: REDUCTION_GEAR,
  altitudeLaw: { ratedAltitudeM: 1850 },
  rotary: false,
  rotatingInertiaKgM2: 72,
  idleFraction: 0.05,
  start: { catchRpm: 110, crankTimeoutS: 12, starterTorqueNm: 1900 },
  fuel: { kg: FUEL_KG / 2, sfcKgKwh: [0.3, 0.36] },
  prop: { pitch: 'two_position', pitchM: 4.0, coarsePitchM: 7.0, pitchRateDegS: 5 },
  source: `${TECHNICAL}: 900 to 940 KM at 2,600 rpm, 810 to 850 KM at 2,250 rpm at 2,600 m, the lower figures taken; propeller of 3.5 m with two pitch settings, no governor. Set from them: the height to which full power is held, so that 2,250 rpm at 2,600 m gives the published nominal power. Assumed: reduction gear 0.5, both pitches (fine for 2,600 rpm at take-off, coarse for the published top speed), about 3 s to change pitch, inertia of a three-blade metal propeller, idle fraction, starter torque, consumption of the Pegasus class`,
};

export const FLIGHT_DATA: AircraftFlightData = {
  id: 'pzl_los',
  airfoils: {
    Wing: {
      alpha0Deg: -2.2,
      clMax: 1.35,
      cd0: 0.0095,
      stallWidthDeg: 5,
      cmAc: -0.055,
      source: `${TUNNEL}: least drag 0.0095, pitching moment −0.055 at zero lift, greatest lift 1.08; the greatest lift is raised to 1.35 for the flying Reynolds number of about 10⁷ (assumed), zero-lift angle from the camber of 2.4 % (thin aerofoil theory)`,
    },
    Stab_H: {
      alpha0Deg: 0,
      clMax: 1.1,
      cd0: 0.0095,
      stallWidthDeg: 4,
      cmAc: 0,
      source: 'assumed: symmetrical section, about 10 %',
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
      point: { x: 0, y: 0.3, z: 0.6 },
      cdAM2: 0.2,
      sideCdAM2: 8.5,
      source:
        'assumed: 1.9 m² of frontal area (plan) with a glazed nose, CD 0.105; side about 17 m² of oval fuselage, CD 0.5',
    },
    {
      name: 'nacelle_left',
      point: { x: -2.49, y: -0.1, z: -0.9 },
      cdAM2: 0.15,
      sideCdAM2: 1.9,
      source: 'assumed: cowled radial of 1.55 m² with its cooling drag and gills, CD 0.097',
    },
    {
      name: 'nacelle_right',
      point: { x: 2.49, y: -0.1, z: -0.9 },
      cdAM2: 0.15,
      sideCdAM2: 1.9,
      source: 'assumed: cowled radial of 1.55 m² with its cooling drag and gills, CD 0.097',
    },
    {
      name: 'guns_and_mast',
      point: { x: 0, y: 0.9, z: 2.2 },
      cdAM2: 0.05,
      sideCdAM2: 0.15,
      source: 'assumed: open dorsal gun, ventral tub, aerial mast and pitot tubes',
    },
  ],
  extraDrag: [
    {
      name: 'main_gear',
      point: { x: 0, y: -1.7, z: -0.8 },
      cdAM2: 0.85,
      tag: 'gear',
      source: 'assumed: two legs with twin 775 × 240 wheels and their open front doors',
    },
    {
      name: 'tail_skid',
      point: { x: 0, y: -0.3, z: 7.1 },
      cdAM2: 0.02,
      source: 'assumed: fixed sprung skid',
    },
  ],
  engines: [PEGAZ_XX, PEGAZ_XX],
  linkages: { flapRateDegS: 8, stickRateDegS: 60 },
  gear: {
    brakes: true,
    tailWheelSteering: false,
    retractTimeS: 12,
    source: `${TECHNICAL}: hydraulic retraction, twin wheels with brakes, sprung tail skid; assumed retraction time`,
  },
  flaps: {
    notchesDeg: [0, 25, 45, 60],
    clMaxIncrement: 0.95,
    cmIncrement: -0.12,
    source: `${MANUAL}: settings 25°, 45° and 60°; increment ${TUNNEL}: 1.08 to 1.92; assumed pitching moment of a split flap`,
  },
  slats: {
    openAlphaDeg: [8, 13],
    clMaxIncrement: 0.45,
    source:
      'assumed: automatic slats of the Handley Page kind give 0.4 to 0.6 and start to open some 5° below the stall; checked against the published least speed',
  },
  slipstreamLift: {
    share: 0.3,
    source:
      'estimate: lift slope of a wing as wide as the propeller (3.5 m) over its chord there (4.0 m), aspect ratio 0.9, about 1.35 per radian, over the 4.6 per radian of the whole wing (after Smelt & Davies, ARC R&M 1788)',
  },
  rigging: {
    stabilizerIncidenceDeg: -0.4,
    wingIncidenceDifferenceDeg: 0.2335,
    finOffsetDeg: -0.594,
    source: `${SOVIET}: it flies hands off at 270 to 280 km/h; the tailplane is set so that it does with the trim wheel at zero. Both propellers turn the same way: the aileron tab bent on the ground and the rudders hold it straight at cruise (assumed)`,
  },
  structure: {
    limitLoadFactor: 3.5,
    source: 'assumed: class of a medium bomber; the design figure was not found',
  },
  cruiseKmh: 330,
  published: [
    {
      kind: 'vmax',
      kmh: 412,
      altitudeM: 2625,
      massKg: NORMAL_KG,
      config: { gearDown: false, flapsDeg: 0 },
      source: `${TECHNICAL}: 412 km/h at 2,625 m`,
    },
    {
      kind: 'climb_rate',
      ms: 4.7,
      altitudeM: 0,
      massKg: NORMAL_KG,
      source: `${MANUAL}: 4.7 m/s; mass not given, taken as the normal one`,
    },
    {
      kind: 'ceiling',
      altitudeM: 5900,
      massKg: 8580,
      source: `${MANUAL}: 5,900 m at 8,580 kg`,
    },
    {
      kind: 'stall',
      kmh: 122.5,
      flapsDeg: 60,
      massKg: LANDING_KG,
      source: `${MANUAL}: least speed 120 to 125 km/h with slats and flaps out; mass not given, taken as the landing mass`,
    },
    {
      kind: 'takeoff_roll',
      m: 820,
      massKg: NORMAL_KG,
      source: `${MANUAL}: up to 820 m loaded; 300 to 450 m without a mass in the tables of polot.net`,
    },
  ],
  calibration: { cd0: 1.03, clMax: 1, power: 1, propEfficiency: 1 },
};
