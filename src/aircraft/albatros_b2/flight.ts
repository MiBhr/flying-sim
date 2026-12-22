// Flight data of the Albatros B.IIa with the Mercedes D.II 120 hp (spec §6.7): only what the
// geometry in `extras.fsim` cannot give. Every value names its source.

import type { AircraftFlightData } from '../../flight/aircraft-data.js';

const BOOKLET =
  'card-model booklet technical data (docs/prompts/aircraft/albatros_b2.md, reference table)';
const AI =
  'aircraftinvestigation.info/airplanes/Albatros_B.IIa.html (B. van der Zalm: calculations from published data, "indication, not facts")';

export const FLIGHT_DATA: AircraftFlightData = {
  id: 'albatros_b2',
  airfoils: {
    Wing_Upper: {
      alpha0Deg: -2,
      clMax: 1.15,
      cd0: 0.012,
      stallWidthDeg: 5,
      cmAc: -0.07,
      source: `clMax 1.15 and stall at 12.2° from ${AI}; zero-lift angle and cm_ac assumed: thin cambered wooden-rib section of the 1914 two-spar wing (booklet: "Przekrój przez skrzydło")`,
    },
    Wing_Lower: {
      alpha0Deg: -2,
      clMax: 1.15,
      cd0: 0.012,
      stallWidthDeg: 5,
      cmAc: -0.07,
      source: 'assumed: same section as the upper wing (booklet shows one wing section)',
    },
    Stab_H: {
      alpha0Deg: 0,
      clMax: 0.9,
      cd0: 0.012,
      stallWidthDeg: 4,
      cmAc: 0,
      source: 'assumed: thin symmetric tail section',
    },
    Stab_V: {
      alpha0Deg: 0,
      clMax: 0.9,
      cd0: 0.012,
      stallWidthDeg: 4,
      cmAc: 0,
      source: 'assumed: thin symmetric tail section',
    },
  },
  bodies: [
    {
      name: 'fuselage_two_cockpits_nose',
      point: { x: 0, y: 0, z: 0 },
      cdAM2: 0.3,
      sideCdAM2: 3.2,
      source:
        'assumed: frontal ~0.8 m² (open inline engine, two cockpits) × CD ~0.4; side ~5.5 m² × CD 0.6; checked against the total drag implied by vmax (calibration.cd0)',
    },
  ],
  extraDrag: [
    {
      name: 'struts_wires_cabane_radiator',
      point: { x: 0, y: 0.5, z: 0 },
      cdAM2: 1.6,
      source:
        'assumed: two-bay interplane struts, cabane, ~75 m of 4.2 mm bracing cable (AI) and the radiator on the upper wing leading edge',
    },
    {
      name: 'fixed_gear_and_axle',
      point: { x: 0, y: -1.2, z: -0.6 },
      cdAM2: 0.2,
      source: 'assumed: two 750×99 mm wheels (AI), V-struts, axle',
    },
  ],
  engines: [
    {
      powerKw: 88.3,
      rpmRated: 1350,
      altitudeLaw: 'unsupercharged',
      rotary: false,
      rotatingInertiaKgM2: 12,
      idleFraction: 0.08,
      start: { catchRpm: 250, crankTimeoutS: 6, starterTorqueNm: 250 },
      prop: { pitch: 'fixed', pitchM: 2.4 },
      source: `Mercedes D.II 120 PS = 88.3 kW at 1350 rpm, fixed-pitch two-blade wooden propeller, pitch 2.4 m (assumed: AI gives 1.48 m, which with the model prop overspeeds the engine to 1.4× rated rpm; 2.4 m keeps rpm near rated at full-throttle level flight): ${AI}; inertia: assumed 19 kg (AI) wooden 2.7 m propeller (≈ m·d²/12) plus crankshaft`,
    },
  ],
  gear: {
    brakes: false,
    tailWheelSteering: false,
    source: 'albatros_b2.md landing gear row: tail skid, no brakes known',
  },
  rigging: {
    stabilizerIncidenceDeg: 1,
    wingIncidenceDifferenceDeg: 0,
    finOffsetDeg: 0,
    source:
      'assumed: tailplane and fin set for hands-off level flight near cruise (no in-flight trim)',
  },
  structure: {
    limitLoadFactor: 3.75,
    source: `${AI}: limit load 3.75 g (ultimate 5.6 g), a calculated figure`,
  },
  cruiseKmh: 100,
  published: [
    {
      kind: 'vmax',
      kmh: 110,
      altitudeM: 0,
      massKg: 1012,
      config: { gearDown: true, flapsDeg: 0 },
      source: `${BOOKLET}: max speed 110 km/h (AI calculates 120 km/h); altitude and mass not stated: sea level, model reference mass`,
    },
    {
      kind: 'climb_rate',
      ms: 2.77,
      altitudeM: 0,
      massKg: 947,
      source: `${AI}: 166 m/min at sea level at operational weight 947 kg (a calculation, not a measurement)`,
    },
    {
      kind: 'ceiling',
      altitudeM: 3000,
      massKg: 947,
      source: `${BOOKLET}: ceiling 3000 m`,
    },
  ],
  calibration: { cd0: 1, clMax: 1, power: 1, propEfficiency: 1 },
};
