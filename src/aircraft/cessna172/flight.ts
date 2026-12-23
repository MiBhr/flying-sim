// Flight data of the Cessna 172S Skyhawk SP (Lycoming IO-360-L2A, 180 hp) (spec §6.7): only what
// the geometry in `extras.fsim` cannot give. Every value names its source; the full table with
// open points is in docs/prompts/aircraft/cessna172.md (the pipeline's README has the same table).

import type { AircraftFlightData } from '../../flight/aircraft-data.js';

const POH =
  'Cessna 172S Skyhawk SP Pilot Operating Handbook / Information Manual 172SPHAUS-00 (CAP copy, kerrville.cap.gov), ';
const TCDS = 'EASA TCDS IM.A.051 Issue 11 (172R/172S), ';
const KT = 1.852; // km/h per knot
const LB = 0.45359237;
const MTOW = 2550 * LB; // 1156.7 kg, TCDS

export const FLIGHT_DATA: AircraftFlightData = {
  id: 'cessna172',
  airfoils: {
    Wing: {
      alpha0Deg: -2.0,
      clMax: 1.6,
      cd0: 0.0065,
      stallWidthDeg: 4,
      cmAc: -0.045,
      source:
        'NACA 2412-type section (Wikipedia Cessna 172 specifications: "modified NACA 2412"): α0 −2.1°, cm_ac −0.045, cd0 0.0065 from published NACA 2412 data at Re 3·10⁶ (Abbott & von Doenhoff); clMax set so that the power-off stall at 2550 lb is 53 KCAS (POH section 5), see the stall test',
    },
    Stab_H: {
      alpha0Deg: 0,
      clMax: 1.1,
      cd0: 0.007,
      stallWidthDeg: 4,
      cmAc: 0,
      source: 'assumed: symmetric NACA 0009-type tail section',
    },
    Stab_V: {
      alpha0Deg: 0,
      clMax: 1.1,
      cd0: 0.007,
      stallWidthDeg: 4,
      cmAc: 0,
      source: 'assumed: symmetric NACA 0009-type fin section',
    },
  },
  bodies: [
    {
      name: 'fuselage_cowling',
      point: { x: 0, y: 0, z: 0 },
      cdAM2: 0.17,
      sideCdAM2: 5.5,
      source:
        'assumed: cabin fuselage frontal ~1.0 m² × CD ~0.2; side ~9 m² × CD 0.6; checked against the total drag implied by vmax (calibration.cd0)',
    },
  ],
  extraDrag: [
    {
      name: 'main_gear_wheels_brakes',
      point: { x: 0, y: -1.2, z: 0.4 },
      cdAM2: 0.12,
      source:
        'assumed: two spring-steel legs and 6.00-6 tyres without fairings (6.00-6 tyre ~0.04 m² frontal × CD 0.8 each, leg ~0.025 m² × CD 1.0); the POH +2 kt speed fairings are not modelled',
    },
    {
      name: 'nose_gear_wheel',
      point: { x: 0, y: -1.1, z: -1.2 },
      cdAM2: 0.05,
      source: 'assumed: nose strut and 5.00-5 tyre in the propeller slipstream',
    },
    {
      name: 'lift_struts',
      point: { x: 0, y: 0.4, z: 0 },
      cdAM2: 0.07,
      source:
        'assumed: two streamlined lift struts, 0.115 m chord × 1.9 m long × CD 0.1 + junctions',
    },
    {
      name: 'cooling_and_interference',
      point: { x: 0, y: 0, z: -0.9 },
      cdAM2: 0.04,
      source:
        'assumed: engine cooling air through the baffles, wing-fuselage and strut interference, antennas, pitot, steps; checked against vmax (calibration.cd0)',
    },
  ],
  engines: [
    {
      powerKw: 134.2,
      rpmRated: 2700,
      altitudeLaw: 'unsupercharged',
      rotary: false,
      rotatingInertiaKgM2: 2.2,
      idleFraction: 0.06,
      start: { catchRpm: 250, crankTimeoutS: 6, starterTorqueNm: 120 },
      prop: { pitch: 'fixed', pitchM: 2.25 },
      source: `${TCDS}172S: Lycoming IO-360-L2A, 180 hp (134.2 kW) at 2700 rpm, McCauley 1A170E/JHA7660 fixed-pitch propeller 76 in diameter (the model measures 1.93 m); the nominal pitch is 60 in ("7660"), but the simulator's single-station blade model needs an effective pitch of 2.25 m for a static speed of about 2350 rpm at full throttle (typical for this propeller; not found in the references, unverified); unsupercharged altitude law; propeller and crankshaft polar moment 2.2 kg·m² estimated (12.7 kg propeller, mass mostly inboard); idle fraction and starter values assumed`,
    },
  ],
  linkages: { flapRateDegS: 3.5 },
  gear: {
    brakes: true,
    tailWheelSteering: false,
    source: `${POH}section 1 and 7: fixed tricycle gear, tubular spring-steel main legs, air/oil nose gear steered by the rudder pedals (30° each side), hydraulic disc brakes on the main wheels`,
  },
  flaps: {
    notchesDeg: [0, 10, 20, 30],
    clMaxIncrement: 0.72,
    source: `${POH}section 7 (flap lever stops at 10, 20 and 30°) and ${TCDS}flap travel 0 to 30°; single-slot flaps; ΔCLmax on the strips the flaps cover set so that the power-off stall at 2550 lb with full flap is 48 KCAS (POH section 5)`,
  },
  rigging: {
    wingIncidenceDifferenceDeg: 0.056,
    finOffsetDeg: -0.543,
    source:
      'assumed: the 172 fin is offset and the ailerons are ground-trimmed so that it flies hands-off at cruise (the POH describes a rudder trim-free airframe with a fin offset for the slipstream; the angle is not published). Wing incidence difference and fin offset computed together so that the roll and yaw rates vanish at the 100 kt, 1000 m airborne start (torque reaction, slipstream swirl, P-factor of the clockwise 76 in propeller)',
  },
  structure: {
    limitLoadFactor: 3.8,
    source: `${POH}section 2: limit load factors at the maximum weight, flaps up, normal category +3.8 g / −1.52 g; flaps down +3.0 g`,
  },
  cruiseKmh: 100 * KT,
  published: [
    {
      kind: 'vmax',
      kmh: 124 * KT,
      altitudeM: 0,
      massKg: MTOW,
      config: { gearDown: true, flapsDeg: 0 },
      source: `${POH}section 1/5: maximum speed at sea level 126 kt with the optional speed fairings, 124 kt without (the POH footnote gives +2 kt for the fairings, which are not modelled)`,
    },
    {
      kind: 'climb_rate',
      ms: (730 * 0.3048) / 60,
      altitudeM: 0,
      massKg: MTOW,
      source: `${POH}section 5, climb performance: 730 ft/min at sea level, 2550 lb, flaps up, full throttle, 74 KIAS, standard day`,
    },
    {
      kind: 'stall',
      kmh: 53 * KT,
      flapsDeg: 0,
      massKg: MTOW,
      source: `${POH}section 5, stall speeds: power off, 2550 lb, flaps up, most rearward CG, 53 KCAS (48 KIAS)`,
    },
    {
      kind: 'stall',
      kmh: 48 * KT,
      flapsDeg: 30,
      massKg: MTOW,
      source: `${POH}section 5, stall speeds: power off, 2550 lb, flaps full (30°), most rearward CG, 48 KCAS (40 KIAS)`,
    },
    {
      kind: 'ceiling',
      altitudeM: 14000 * 0.3048,
      massKg: MTOW,
      source: `${POH}section 1: service ceiling 14,000 ft`,
    },
    {
      kind: 'takeoff_roll',
      m: 960 * 0.3048,
      massKg: MTOW,
      source: `${POH}section 5, takeoff performance: ground roll 960 ft at sea level, 2550 lb, flaps up, hard dry surface, standard day, 1630 ft over a 50 ft obstacle`,
    },
  ],
  // cd0 0.91 and power 0.87 are tuned together to the two POH figures vmax (124 kt) and the
  // sea-level climb (730 ft/min): the drag areas above are estimates and the single-station blade
  // model is more efficient at the climb speed than the real fixed-pitch McCauley; one factor
  // alone cannot meet both figures (README "Flight model").
  calibration: { cd0: 0.91, clMax: 1, power: 0.87, propEfficiency: 1 },
};
