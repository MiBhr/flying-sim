// Flight data of the Fokker D.VII with the Mercedes D.IIIa 160 hp (spec §6.7): only what the
// geometry in `extras.fsim` cannot give. Every value names its source.

import type { AircraftFlightData } from '../../flight/aircraft-data.js';

const WIKI =
  'en.wikipedia.org/wiki/Fokker_D.VII, Specifications (D.VII with Mercedes D.III engine)';
const BOOKLET =
  'card-model booklet technical data (docs/prompts/aircraft/fokker_d7.md, reference table)';

export const FLIGHT_DATA: AircraftFlightData = {
  id: 'fokker_d7',
  airfoils: {
    Wing: {
      alpha0Deg: -4,
      clMax: 1.3,
      cd0: 0.012,
      stallWidthDeg: 5,
      cmAc: -0.08,
      source:
        'assumed: thick cambered Fokker section (spec: "thick, cambered, flat-ish underside"), typical Göttingen thick-section values at low Reynolds number (cm_ac −0.08 as Göttingen 418-type thick cambered sections)',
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
      name: 'fuselage_engine_radiator',
      point: { x: 0, y: 0, z: 0 },
      cdAM2: 0.35,
      sideCdAM2: 2.7,
      source:
        'assumed: frontal ~0.9 m² (cowl, nose radiator) × CD ~0.4; side ~4.5 m² × CD 0.6; checked against the total drag implied by vmax (calibration.cd0)',
    },
  ],
  extraDrag: [
    {
      name: 'struts_wires_cabane',
      point: { x: 0, y: 0.3, z: 0 },
      cdAM2: 0.2,
      source: 'assumed: interplane N-struts, cabane, bracing wires of the single-bay biplane',
    },
    {
      name: 'fixed_gear_and_axle_wing',
      point: { x: 0, y: -1.2, z: -0.4 },
      cdAM2: 0.14,
      source: 'assumed: two 740×89 mm wheels, V-struts, axle wing',
    },
  ],
  engines: [
    {
      powerKw: 119.3,
      rpmRated: 1400,
      altitudeLaw: 'unsupercharged',
      rotary: false,
      rotatingInertiaKgM2: 10,
      idleFraction: 0.08,
      start: { catchRpm: 250, crankTimeoutS: 6, starterTorqueNm: 250 },
      prop: { pitch: 'fixed', pitchM: 2.2 },
      source: `160 hp at ~1400 rpm: ${BOOKLET} and fokker_d7.md engine row; inertia: assumed wooden 2.78 m two-blade propeller (~15 kg) plus crankshaft; pitch 2.2 m assumed (WWI fighter propellers ~0.75–0.85 P/D)`,
    },
  ],
  gear: {
    brakes: false,
    tailWheelSteering: false,
    source: 'fokker_d7.md landing gear row: tail skid, no brakes',
  },
  rigging: {
    stabilizerIncidenceDeg: 1.4,
    wingIncidenceDifferenceDeg: 0.248,
    finOffsetDeg: -0.64,
    source:
      'assumed: tailplane set on the ground for hands-off level flight near 140 km/h (between best climb and cruise); the D.VII has no in-flight trim. Wing incidence difference and fin offset computed together for zero roll and yaw moment at that trim (engine torque reaction, slipstream swirl, P-factor)',
  },
  structure: {
    limitLoadFactor: 6,
    source:
      'assumed: 1918 Idflieg strength rules (Bauvorschriften) for single-seat fighters; to be checked against a primary source',
  },
  cruiseKmh: 160,
  published: [
    {
      kind: 'vmax',
      kmh: 189,
      altitudeM: 1000,
      massKg: 906,
      config: { gearDown: true, flapsDeg: 0 },
      source: `${WIKI}: 189 km/h, gross 906 kg; altitude not stated there, 1000 m from the Dutch D.IIIa data sheet (189 km/h at 1000 m)`,
    },
    {
      kind: 'time_to_altitude',
      altitudeM: 1000,
      seconds: 255,
      massKg: 906,
      source: `${WIKI}: 1000 m in 4 min 15 s`,
    },
    {
      kind: 'time_to_altitude',
      altitudeM: 3000,
      seconds: 829,
      massKg: 906,
      source: `${WIKI}: 3000 m in 13 min 49 s`,
    },
    {
      kind: 'ceiling',
      altitudeM: 6000,
      massKg: 906,
      source: `${WIKI}: service ceiling 6000 m (variant not stated; the booklet gives 6400 m)`,
    },
  ],
  calibration: { cd0: 1, clMax: 1, power: 1, propEfficiency: 1 },
};
